#!/usr/bin/env python3
"""Run the same prompts against several LLMs and compare the results."""
import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path


def ask(model: dict, prompt: str, timeout: int) -> str:
    """Send one prompt to an OpenAI-compatible chat endpoint."""
    headers = {"Content-Type": "application/json"}
    key_env = model.get("api_key_env")
    if key_env:
        key = os.environ.get(key_env)
        if not key:
            raise RuntimeError(f"environment variable {key_env} is not set")
        headers["Authorization"] = f"Bearer {key}"
    body = json.dumps({
        "model": model["model"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
    }).encode()
    url = model["base_url"].rstrip("/") + "/chat/completions"
    request = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.load(response)
    return data["choices"][0]["message"]["content"]


def check(answer: str, task: dict) -> bool:
    """Ignore <think> blocks, then apply the task's check."""
    text = re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL).strip()
    kind, expected = task["check"], task["expected"]
    if kind == "contains":
        return expected.lower() in text.lower()
    if kind == "equals":
        return text.lower().rstrip(".!") == expected.lower()
    if kind == "regex":
        return re.search(expected, text) is not None
    raise ValueError(f"unknown check: {kind}")


def run(config: dict, timeout: int) -> list:
    results = []
    for model in config["models"]:
        for task in config["tasks"]:
            entry = {"model": model["name"], "task": task["id"],
                     "passed": False, "seconds": None, "answer": "", "error": ""}
            start = time.perf_counter()
            try:
                entry["answer"] = ask(model, task["prompt"], timeout)
                entry["seconds"] = round(time.perf_counter() - start, 2)
                entry["passed"] = check(entry["answer"], task)
            except Exception as exc:  # one failing model must not stop the run
                entry["error"] = str(exc)
            status = "ERROR" if entry["error"] else ("PASS" if entry["passed"] else "FAIL")
            print(f"{status:5}  {model['name']}  {task['id']}  {entry['error']}")
            results.append(entry)
    return results


def report(results: list) -> str:
    models = list(dict.fromkeys(r["model"] for r in results))
    tasks = list(dict.fromkeys(r["task"] for r in results))
    cell = {(r["model"], r["task"]): r for r in results}
    lines = ["# Benchmark results", "",
             "| Model | Score | Avg. time | " + " | ".join(tasks) + " |",
             "|---" * (len(tasks) + 3) + "|"]
    for m in models:
        rows = [cell[m, t] for t in tasks]
        times = [r["seconds"] for r in rows if r["seconds"] is not None]
        avg = f"{sum(times) / len(times):.2f} s" if times else "-"
        marks = ["⚠️" if r["error"] else ("✅" if r["passed"] else "❌") for r in rows]
        score = f"{sum(r['passed'] for r in rows)}/{len(rows)}"
        lines.append(f"| {m} | {score} | {avg} | " + " | ".join(marks) + " |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--out", default="results")
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    results = run(config, args.timeout)

    out = Path(args.out)
    out.mkdir(exist_ok=True)
    table = report(results)
    (out / "results.md").write_text(table, encoding="utf-8")
    (out / "results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n" + (out / "results.md").read_text(encoding="utf-8"))
    if all(r["error"] for r in results):
        sys.exit("All requests failed. Is your model server running?")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # emojis on Windows consoles
    main()
