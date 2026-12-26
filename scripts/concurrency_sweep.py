import argparse
import json
import statistics
import subprocess
import threading
import time
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

def gpu_snapshot():
    try:
        out = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=temperature.gpu,power.draw,utilization.gpu,memory.used",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10).stdout.strip()
        temp, power, util, mem = [x.strip() for x in out.split(",")]
        return {"temp_c": float(temp), "power_w": float(power),
                "util_pct": float(util), "mem_mib": float(mem)}
    except Exception as e:
        return {"error": str(e)}

def percentile(values, pct):
    if not values:
        return None
    s = sorted(values)
    k = max(0, min(len(s) - 1, int(round((pct / 100.0) * (len(s) - 1)))))
    return s[k]

def vllm_request(base_url, model, prompt, max_tokens):
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0, "seed": 42, "top_p": 1,
        "repetition_penalty": 1.0,
        "max_tokens": max_tokens, "min_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    req = urllib.request.Request(
        base_url.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    start = time.perf_counter()
    first = None
    text = ""
    usage = {}
    finish = None
    with urllib.request.urlopen(req, timeout=300) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "ignore").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            chunk = json.loads(data)
            if chunk.get("usage"):
                usage = chunk["usage"]
            for choice in chunk.get("choices", []):
                content = choice.get("delta", {}).get("content") or ""
                if content:
                    if first is None:
                        first = time.perf_counter()
                    text += content
                if choice.get("finish_reason"):
                    finish = choice["finish_reason"]
    return {
        "ttft_sec": None if first is None else first - start,
        "total_sec": time.perf_counter() - start,
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "finish_reason": finish,
        "text_preview": text[:60],
    }

def ollama_request(base_url, model, prompt, max_tokens):
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": True,
        "options": {
            "temperature": 0, "seed": 42, "top_p": 1,
            "repeat_penalty": 1.0,
            "num_ctx": 4096, "num_predict": max_tokens,
        },
    }
    req = urllib.request.Request(
        base_url.rstrip("/") + "/api/generate",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    start = time.perf_counter()
    first = None
    text = ""
    last = {}
    with urllib.request.urlopen(req, timeout=300) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "ignore").strip()
            if not line:
                continue
            chunk = json.loads(line)
            last = chunk
            content = chunk.get("response") or ""
            if content:
                if first is None:
                    first = time.perf_counter()
                text += content
    return {
        "ttft_sec": None if first is None else first - start,
        "total_sec": time.perf_counter() - start,
        "prompt_tokens": last.get("prompt_eval_count"),
        "completion_tokens": last.get("eval_count"),
        "finish_reason": last.get("done_reason"),
        "text_preview": text[:60],
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", choices=["vllm", "ollama"], required=True)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--server-label", required=True)
    parser.add_argument("--context", type=int, default=None)
    parser.add_argument("--levels", default="1,2,4,8,16,32")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output-tokens", type=int, default=128)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    if args.engine == "vllm":
        base_url = args.base_url or "http://127.0.0.1:8000"
        model = args.model or "Qwen/Qwen2.5-7B-Instruct-AWQ"
        request_fn = vllm_request
    else:
        base_url = args.base_url or "http://127.0.0.1:11434"
        model = args.model or "qwen2.5:7b-instruct-q4_K_M"
        request_fn = ollama_request

    levels = [int(x) for x in args.levels.split(",") if x.strip()]
    result = {
        "tool": "ServeVerdict concurrency_sweep.py",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "engine": args.engine,
        "server_label": args.server_label,
        "base_url": base_url,
        "model": model,
        "context": args.context,
        "settings": {
            "temperature": 0, "seed": 42, "top_p": 1,
            "penalty": 1.0, "levels": levels,
            "repeats": args.repeats,
            "output_tokens": args.output_tokens,
        },
        "gpu_before": gpu_snapshot(),
        "blocks": [],
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    def save(stage):
        result["partial_stage"] = stage
        result["gpu_latest"] = gpu_snapshot()
        output.write_text(json.dumps(result, indent=2))
        print("Saved partial:", stage, output, flush=True)

    save("started")
    print("Warmup, not counted")
    result["warmup"] = request_fn(base_url, model, "Say OK.", 4)
    print("Warmup TTFT", result["warmup"]["ttft_sec"], flush=True)
    save("warmup")

    for n in levels:
        for rep in range(1, args.repeats + 1):
            barrier = threading.Barrier(n)

            def worker(i):
                prompt = (
                    f"Request {uuid.uuid4().hex[:10]}-{n}-{rep}-{i}: "
                    "Count from 1 to 300, one number per line, "
                    "no other words.")
                barrier.wait()
                row = request_fn(base_url, model, prompt,
                                 args.output_tokens)
                return {"index": i, **row}

            gpu_start = gpu_snapshot()
            wall_start = time.perf_counter()
            rows = []
            errors = []
            with ThreadPoolExecutor(max_workers=n) as pool:
                futures = [pool.submit(worker, i) for i in range(n)]
                for fut in as_completed(futures):
                    try:
                        rows.append(fut.result())
                    except Exception as e:
                        errors.append(str(e)[:300])
            wall = time.perf_counter() - wall_start
            rows.sort(key=lambda r: r["index"])
            completion = sum(r["completion_tokens"] or 0 for r in rows)
            ttfts = [r["ttft_sec"] for r in rows if r["ttft_sec"] is not None]
            totals = [r["total_sec"] for r in rows]
            block = {
                "concurrency": n,
                "repeat": rep,
                "wall_sec": wall,
                "success": len(rows),
                "errors": errors,
                "completion_tokens": completion,
                "aggregate_tok_per_sec": completion / wall if wall else None,
                "median_ttft_sec": statistics.median(ttfts) if ttfts else None,
                "p95_ttft_sec": percentile(ttfts, 95),
                "median_total_sec": statistics.median(totals) if totals else None,
                "p95_total_sec": percentile(totals, 95),
                "gpu_start": gpu_start,
                "gpu_end": gpu_snapshot(),
                "rows": rows,
            }
            result["blocks"].append(block)
            print(f"conc {n} rep {rep} wall {wall:.3f} "
                  f"agg {block['aggregate_tok_per_sec']:.1f} tok/s "
                  f"median_ttft {block['median_ttft_sec']:.3f} "
                  f"p95_ttft {block['p95_ttft_sec']:.3f} "
                  f"success {len(rows)}/{n} "
                  f"gpu {block['gpu_start'].get('temp_c')}->"
                  f"{block['gpu_end'].get('temp_c')}C", flush=True)
            save(f"conc_{n}_rep_{rep}")
            time.sleep(3)

    summary = {}
    for n in levels:
        blocks = [b for b in result["blocks"] if b["concurrency"] == n]
        summary[str(n)] = {
            "median_wall_sec": statistics.median(
                [b["wall_sec"] for b in blocks]),
            "median_aggregate_tok_per_sec": statistics.median(
                [b["aggregate_tok_per_sec"] for b in blocks]),
            "median_of_median_ttft_sec": statistics.median(
                [b["median_ttft_sec"] for b in blocks]),
            "median_p95_ttft_sec": statistics.median(
                [b["p95_ttft_sec"] for b in blocks]),
        }
    result["summary"] = summary
    result["gpu_after"] = gpu_snapshot()
    save("complete")
    print("SUMMARY", json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
