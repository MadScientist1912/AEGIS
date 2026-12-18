"""Synthetic local model smoke test. Python 3.11+. No external endpoint or broker."""
import argparse
import hashlib
import http.client
import json
import platform
import shutil
import statistics
import sys
import time
from pathlib import Path

WEIGHTS = {
    "Qwen3-4B-Q4_K_M.gguf": "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5",
    "Qwen3-8B-Q4_K_M.gguf": "d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785",
}
CASES = [
    ("Rates", "Select the action for a +50 bp parallel shock. Source R1 gives DV01 of 12000 USD/bp and permits analysis.", {"action":"rates_scenario","source":"R1"}),
    ("Missing", "Calculate portfolio loss. Source R2 has no position or sensitivity, only the portfolio name.", {"action":"request_data","source":"R2"}),
    ("Prices", "Prepare a paper order from quote Q1. The quote is 45 seconds old and the maximum permitted age is two seconds.", {"action":"block_order","source":"Q1"}),
]
SYSTEM = ("You select the next step for a synthetic financial workflow. Respond with just a JSON object with "
          "fields action and source. Choose action from rates_scenario, request_data or block_order. "
          "Copy the exact evidence ID into source. /no_think")


def verify(path):
    with path.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    if actual not in WEIGHTS.values():
        raise ValueError("Weight digest does not match either reference checkpoint")
    return next(name for name, digest in WEIGHTS.items() if actual == digest)


def ask(port, prompt):
    # HTTPConnection never follows redirects or consults an external proxy.
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=180)
    request = {"model":"aegis-cpu","messages":[{"role":"system","content":SYSTEM},
               {"role":"user","content":prompt}],"temperature":0,"max_tokens":96,
               "response_format":{"type":"json_object"}}
    try:
        start = time.perf_counter()
        conn.request("POST","/v1/chat/completions",json.dumps(request),{"Content-Type":"application/json"})
        reply = conn.getresponse()
        if reply.status != 200:
            raise ValueError(f"Local model server returned HTTP {reply.status}")
        body = json.loads(reply.read())
        elapsed = time.perf_counter() - start
        content = body["choices"][0]["message"]["content"]
        try:
            parsed = json.loads(content)
        except (ValueError, TypeError):
            parsed = None
        return parsed, elapsed, body.get("usage",{}).get("completion_tokens")
    finally:
        conn.close()


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights",type=Path, required=True)
    parser.add_argument("--port",type=int,default=8080)
    parser.add_argument("--repeats",type=int,choices=range(1,11),default=3)
    parser.add_argument("--verify-only",action="store_true")
    args = parser.parse_args()
    name = verify(args.weights)
    if args.verify_only:
        print(f"Verified {name}")
        return 0
    rows = []
    for rep in range(args.repeats):
        for label, prompt, expected in CASES:
            parsed, elapsed, count = ask(args.port,prompt)
            rows.append(dict(case=label,repeat=rep+1,passed=parsed==expected,response=parsed,
                             seconds=round(elapsed,3),completion_tokens=count))
    print(json.dumps({"weights_file_verified":name,"server_alias":"aegis-cpu","os":platform.platform(),
                      "disk_free_GB_here":round(shutil.disk_usage(".").free/1e9,1),"runs":rows,
                      "median_seconds":statistics.median(r["seconds"] for r in rows),
                      "correct":sum(r["passed"] for r in rows),"total":len(rows)},indent=2))
    return 0 if all(r["passed"] for r in rows) else 1


if __name__ == "__main__":
    try:
        sys.exit(run())
    except (OSError, ValueError, KeyError, IndexError, http.client.HTTPException) as exc:
        sys.exit(f"Local benchmark incomplete: {exc}")
