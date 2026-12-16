#!/usr/bin/env bash
# Ubuntu /bin/sh may be dash. Switch before parsing Bash-specific syntax.
if [ -z "${BASH_VERSION:-}" ]; then
    exec bash "$0" "$@"
fi
set -euo pipefail

here=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
source "$here/python-env.sh"
ROOT=$(basalt_default_root "$here")
CONFIG="$ROOT/.basalt-config"
export ASK_KEY="${ASK_KEY:-}"
MY_API_KEY="${MY_API_KEY:-}"
if [[ -f "$CONFIG" ]]; then
    # shellcheck source=/dev/null
    source "$CONFIG"
fi
REASONING=""
if [[ ${1:-} == --notk ]]; then
    REASONING=off
    shift
fi
if (( $# == 0 )); then
    echo 'Cach dung: ./ask.sh [--notk] "Noi dung cau hoi"'
    exit 1
fi

PROMPT_TEXT="$*"
export ASK_PROMPT="$PROMPT_TEXT"
export ASK_REASONING="$REASONING"
export ASK_URL="${ASK_URL:-http://localhost:${PORT:-8080}/v1/chat/completions}"
export LOCAL_BASALT_KEY="${MY_API_KEY:-CHANGE-ME-BEFORE-LAN-USE}"

runtime_python "$ROOT" 8
"$PY_BIN" -X utf8 - <<'PYEOF'
import json
import os
import sys
import time
import urllib.request
import urllib.parse
import urllib.error

url = os.environ["ASK_URL"]
api_key = os.environ["ASK_KEY"]
if not api_key and urllib.parse.urlsplit(url).hostname in ("localhost", "127.0.0.1", "::1"):
    api_key = os.environ["LOCAL_BASALT_KEY"]
if not api_key:
    sys.exit("Hay dat ASK_KEY cho server tu xa.")
prompt = os.environ["ASK_PROMPT"]
reasoning = os.environ["ASK_REASONING"]

payload = {
    "messages": [{"role": "user", "content": prompt}],
    "temperature": 0.6,
    "max_tokens": 16384,
    "stream": os.getenv("ASK_STREAM") != "0" and not (urllib.parse.urlsplit(url).hostname or "").endswith(".trycloudflare.com"),
}
if reasoning:
    payload["reasoning_effort"] = reasoning

data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
headers = {"Content-Type": "application/json; charset=utf-8"}
if api_key:
    headers["Authorization"] = f"Bearer {api_key}"

req = urllib.request.Request(url, data=data, method="POST")
for name, value in headers.items():
    req.add_unredirected_header(name, value)
t0 = time.perf_counter()
ttft = None
count = 0
usage_tok = None
in_think = False

print()
try:
    with urllib.request.urlopen(req, timeout=1800) as resp:
        if not payload["stream"]:
            message = json.load(resp)["choices"][0]["message"]
            if message.get("reasoning_content"):
                print(message["reasoning_content"])
            print(message.get("content") or "")
            sys.exit(0)
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line.startswith("data: "):
                continue
            chunk_str = line[6:].strip()
            if chunk_str == "[DONE]":
                break
            try:
                obj = json.loads(chunk_str)
                delta = obj["choices"][0].get("delta", {})
                rc = delta.get("reasoning_content")
                c = delta.get("content")
                if rc:
                    if ttft is None:
                        ttft = time.perf_counter() - t0
                    if not in_think:
                        sys.stdout.write("\033[90m[Thinking] ")
                        in_think = True
                    sys.stdout.write(rc)
                    sys.stdout.flush()
                    count += 1
                if c:
                    if ttft is None:
                        ttft = time.perf_counter() - t0
                    if in_think:
                        sys.stdout.write("\033[0m\n\n")
                        in_think = False
                    sys.stdout.write(c)
                    sys.stdout.flush()
                    count += 1
                if obj.get("usage") and obj["usage"].get("completion_tokens"):
                    usage_tok = obj["usage"]["completion_tokens"]
            except Exception:
                pass
except urllib.error.HTTPError as e:
    if e.code in (401, 403):
        sys.exit(f"HTTP {e.code}: Kiem tra ASK_KEY va API key cua server.")
    sys.exit(f"Loi HTTP {e.code}: {e.reason}")
except Exception as e:
    print(f"\033[91m[Loi ket noi] {e}\033[0m", file=sys.stderr)
    sys.exit(1)

if in_think:
    sys.stdout.write("\033[0m")

total = time.perf_counter() - t0
gen_time = (total - ttft) if ttft else total
tokens = usage_tok if usage_tok else count
tps = round(tokens / gen_time, 1) if gen_time > 0.05 else 0.0
ttft_ms = round(ttft * 1000) if ttft else 0

print(f"\n\n\033[96m--- ~{tokens} tokens | TTFT: {ttft_ms}ms | Tong: {total:.2f}s | Toc do decode: ~{tps} tok/s ---\033[0m")
PYEOF
