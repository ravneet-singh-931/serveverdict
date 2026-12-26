import argparse
import hashlib
import json
import statistics
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

QUESTIONS = [
    "What is the capital of France?",
    "Name one primary colour.",
    "What is two plus three?",
    "Name one planet in our solar system.",
    "What do bees make?",
    "Name one day of the week.",
    "What is the opposite of hot?",
    "Name one fruit that is yellow.",
    "How many legs does a spider have?",
]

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

def one_request(base_url, model, prompt, max_tokens):
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "seed": 42,
        "top_p": 1,
        "repetition_penalty": 1.0,
        "max_tokens": max_tokens,
        "min_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    req = urllib.request.Request(
        base_url.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    start = time.perf_counter()
    first_token = None
    text = ""
    usage = {}
    finish = None
    with urllib.request.urlopen(req, timeout=180) as resp:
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
                delta = choice.get("delta", {})
                content = delta.get("content") or ""
                if content:
                    if first_token is None:
                        first_token = time.perf_counter()
                    text += content
                if choice.get("finish_reason"):
                    finish = choice["finish_reason"]
    total = time.perf_counter() - start
    details = usage.get("prompt_tokens_details") or {}
    return {
        "ttft_sec": None if first_token is None else first_token - start,
        "total_sec": total,
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "cached_tokens": details.get("cached_tokens"),
        "finish_reason": finish,
        "text_preview": text[:80],
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct-AWQ")
    parser.add_argument("--prefix-file", default="prompts/rag_prefix_2k.txt")
    parser.add_argument("--cache-label", choices=["off", "on"], required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--warm-requests", type=int, default=5)
    parser.add_argument("--output-tokens", type=int, default=16)
    args = parser.parse_args()

    prefix = Path(args.prefix_file).read_text().strip()
    changed = " ".join(reversed(prefix.split()))

    result = {
        "tool": "ServeVerdict prefix_ab.py",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "cache_label": args.cache_label,
        "base_url": args.base_url,
        "model": args.model,
        "prefix_file": args.prefix_file,
        "prefix_chars": len(prefix),
        "prefix_sha256": hashlib.sha256(prefix.encode()).hexdigest(),
        "settings": {
            "temperature": 0, "seed": 42, "top_p": 1,
            "repetition_penalty": 1.0,
            "output_tokens": args.output_tokens,
            "warm_requests": args.warm_requests,
        },
        "gpu_before": gpu_snapshot(),
        "rows": [],
    }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    def save(stage):
        rows = {r["label"]: r for r in result["rows"]}
        warm = [r["ttft_sec"] for r in result["rows"]
                if r["label"].startswith("warm_shared")]
        summary = {}
        if "cold_shared" in rows:
            summary["cold_ttft_sec"] = rows["cold_shared"]["ttft_sec"]
        if warm:
            summary["warm_median_ttft_sec"] = statistics.median(warm)
        if warm and "cold_shared" in rows and rows["cold_shared"]["ttft_sec"]:
            cold = rows["cold_shared"]["ttft_sec"]
            summary["warm_drop_pct_vs_cold"] = (
                100.0 * (cold - statistics.median(warm)) / cold)
        if "changed_prefix_1" in rows:
            summary["changed_prefix_1_ttft_sec"] = (
                rows["changed_prefix_1"]["ttft_sec"])
        result["summary"] = summary
        result["partial_stage"] = stage
        result["gpu_latest"] = gpu_snapshot()
        output.write_text(json.dumps(result, indent=2))
        print("Saved partial:", stage, output, flush=True)

    def prompt_for(text, q):
        return text + "\n\nQuestion: " + q + "\nAnswer in one short sentence."

    def add(label, prompt):
        row = one_request(args.base_url, args.model, prompt,
                          args.output_tokens)
        row = {"label": label, **row}
        result["rows"].append(row)
        print(label, "TTFT", row["ttft_sec"], "total", row["total_sec"],
              "prompt_tokens", row["prompt_tokens"],
              "cached_tokens", row["cached_tokens"], flush=True)
        save(label)
        time.sleep(0.5)

    save("started")
    print("Engine warmup, not counted")
    result["warmup"] = one_request(args.base_url, args.model, "Say OK.", 4)
    print("Warmup TTFT", result["warmup"]["ttft_sec"], flush=True)
    save("warmup")

    add("cold_shared", prompt_for(prefix, QUESTIONS[0]))
    for i in range(1, args.warm_requests + 1):
        add(f"warm_shared_{i}", prompt_for(prefix, QUESTIONS[i]))
    add("changed_prefix_1",
        prompt_for(changed, QUESTIONS[args.warm_requests + 1]))
    add("changed_prefix_2",
        prompt_for(changed, QUESTIONS[args.warm_requests + 2]))

    result["gpu_after"] = gpu_snapshot()
    save("complete")
    print("SUMMARY", json.dumps(result["summary"], indent=2))

if __name__ == "__main__":
    main()
