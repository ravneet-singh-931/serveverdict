import argparse
import json
import statistics
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import requests

COUNT_PROMPT = "Count from 1 to 100, separated by commas. No explanation."
LONG_PROMPT = (
    "The quick brown fox jumps over the lazy dog. " * 180
    + "\nIgnore the repeated text above. "
    + "Count from 1 to 100, separated by commas. No explanation."
)

def gpu_snapshot():
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,temperature.gpu,power.draw,power.limit,clocks.sm,utilization.gpu,memory.used,memory.total",
                "--format=csv,noheader",
            ],
            text=True,
        )
        return out.strip()
    except Exception as e:
        return f"gpu snapshot unavailable: {e}"

def build_payload(engine, model, prompt, max_tokens):
    if engine == "ollama":
        return {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": True,
            "keep_alive": "30m",
            "options": {
                "temperature": 0,
                "seed": 42,
                "top_p": 1,
                "repeat_penalty": 1.0,
                "num_ctx": 4096,
                "num_predict": max_tokens,
            },
        }
    return {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "seed": 42,
        "top_p": 1,
        "repetition_penalty": 1.0,
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
    }

def one_request(engine, base_url, model, prompt, max_tokens):
    if engine == "ollama":
        url = base_url.rstrip("/") + "/api/chat"
    else:
        url = base_url.rstrip("/") + "/v1/chat/completions"

    payload = build_payload(engine, model, prompt, max_tokens)
    start = time.time()
    ttft = None
    answer = ""
    prompt_tokens = 0
    completion_tokens = 0

    with requests.post(url, json=payload, stream=True, timeout=300) as r:
        r.raise_for_status()
        for raw in r.iter_lines():
            if not raw:
                continue
            line = raw.decode("utf-8", errors="ignore")
            if engine == "vllm":
                if not line.startswith("data:"):
                    continue
                text = line[5:].strip()
                if text == "[DONE]":
                    break
                data = json.loads(text)
                usage = data.get("usage") or {}
                prompt_tokens = usage.get("prompt_tokens", prompt_tokens)
                completion_tokens = usage.get("completion_tokens", completion_tokens)
                choices = data.get("choices") or []
                content = ""
                if choices:
                    content = choices[0].get("delta", {}).get("content") or ""
            else:
                data = json.loads(line)
                content = data.get("message", {}).get("content") or ""
                if data.get("done"):
                    prompt_tokens = data.get("prompt_eval_count", 0)
                    completion_tokens = data.get("eval_count", 0)
            if content and ttft is None:
                ttft = time.time() - start
            answer += content

    total = time.time() - start
    decode_sec = total - ttft if ttft else 0
    return {
        "ttft_sec": round(ttft, 3) if ttft else None,
        "total_sec": round(total, 2),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "decode_tok_per_sec_client": round(completion_tokens / decode_sec, 2) if decode_sec else None,
        "answer_start": answer[:80],
    }

def concurrency_test(engine, base_url, model, n):
    wall_start = time.time()
    with ThreadPoolExecutor(max_workers=n) as pool:
        results = list(
            pool.map(
                lambda _: one_request(engine, base_url, model, COUNT_PROMPT, 128),
                range(n),
            )
        )
    wall = time.time() - wall_start
    total_completion = sum(x["completion_tokens"] for x in results)
    ttfts = [x["ttft_sec"] for x in results if x["ttft_sec"] is not None]
    totals = [x["total_sec"] for x in results]
    return {
        "concurrency": n,
        "wall_sec": round(wall, 2),
        "total_completion_tokens": total_completion,
        "aggregate_tok_per_sec": round(total_completion / wall, 2),
        "median_ttft_sec": round(statistics.median(ttfts), 3),
        "max_ttft_sec": round(max(ttfts), 3),
        "median_total_sec": round(statistics.median(totals), 2),
        "max_total_sec": round(max(totals), 2),
        "requests": results,
    }

def median_of(rows, key):
    values = [x[key] for x in rows if x.get(key) is not None]
    return round(statistics.median(values), 3) if values else None

def main():
    parser = argparse.ArgumentParser(description="ServeVerdict benchmark runner")
    parser.add_argument("--engine", choices=["ollama", "vllm"], required=True)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--concurrency", default="4,8")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--output", default=None)
    parser.add_argument("--context", type=int, default=None)
    args = parser.parse_args()

    if args.engine == "ollama":
        base_url = args.base_url or "http://127.0.0.1:11434"
        model = args.model or "qwen2.5:7b-instruct-q4_K_M"
    else:
        base_url = args.base_url or "http://127.0.0.1:8000"
        model = args.model or "serveverdict-qwen-awq"

    repeats = 1 if args.quick else args.repeats
    concurrency_levels = [4] if args.quick else [int(x) for x in args.concurrency.split(",")]

    result = {
        "tool": "ServeVerdict bench.py",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "engine": args.engine,
        "base_url": base_url,
        "model": model,
        "settings": {
            "temperature": 0,
            "seed": 42,
            "context": args.context,
            "repeats": repeats,
            "concurrency_levels": concurrency_levels,
            "quick": args.quick,
        },
        "gpu_before": gpu_snapshot(),
        "tests": {},
    }

    output = args.output or f"results_{args.engine}_{int(time.time())}.json"

    def save_partial(stage):
        result["partial_stage"] = stage
        result["gpu_latest"] = gpu_snapshot()
        with open(output, "w") as f:
            json.dump(result, f, indent=2)
        print("Saved partial:", stage, output, flush=True)

    save_partial("started")
    print("Warmup, not counted")
    warm = one_request(args.engine, base_url, model, COUNT_PROMPT, 128)
    print("Warmup TTFT", warm["ttft_sec"], "total", warm["total_sec"])
    result["warmup"] = warm
    save_partial("warmup")

    print("Single short prompt, 256 tokens")
    single_rows = [
        one_request(args.engine, base_url, model, COUNT_PROMPT, 256)
        for _ in range(repeats)
    ]
    result["tests"]["single_short_256"] = {
        "runs": single_rows,
        "median_ttft_sec": median_of(single_rows, "ttft_sec"),
        "median_total_sec": median_of(single_rows, "total_sec"),
        "median_decode_tok_per_sec_client": median_of(single_rows, "decode_tok_per_sec_client"),
    }
    print(json.dumps(result["tests"]["single_short_256"], indent=2))
    save_partial("single_short_256")

    print("Single long prompt, 128 tokens, cache state depends on server history")
    long_row = one_request(args.engine, base_url, model, LONG_PROMPT, 128)
    result["tests"]["single_long_128"] = long_row
    print(json.dumps(long_row, indent=2))
    save_partial("single_long_128")

    for n in concurrency_levels:
        print(f"Concurrency {n}, 128 tokens each")
        rows = [concurrency_test(args.engine, base_url, model, n) for _ in range(repeats)]
        result["tests"][f"concurrency_{n}"] = {
            "runs": rows,
            "median_wall_sec": median_of(rows, "wall_sec"),
            "median_aggregate_tok_per_sec": median_of(rows, "aggregate_tok_per_sec"),
            "median_of_median_ttft_sec": median_of(rows, "median_ttft_sec"),
        }
        print(
            "Median wall",
            result["tests"][f"concurrency_{n}"]["median_wall_sec"],
            "median aggregate",
            result["tests"][f"concurrency_{n}"]["median_aggregate_tok_per_sec"],
        )
        save_partial(f"concurrency_{n}")

    result["gpu_after"] = gpu_snapshot()
    save_partial("complete")
    print("Saved:", output)

if __name__ == "__main__":
    main()
