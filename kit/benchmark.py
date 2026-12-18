"""Run isolated, single-request Basalt comparisons without editing the installation."""
import http.client
import itertools
import json
import os
from pathlib import Path
import re
import secrets
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = os.name == "nt"
HOST = "127.0.0.1"
PROFILES = list(itertools.product(("k8v4", "int8"), ("auto", "mtp", "dflash2", "dmtp")))
TASKS = (
    "Explain how to isolate a slow database query and verify the fix.",
    "Write Python code to group these records by category and calculate percentiles.",
    "Return a JSON array of the records sorted by descending value with a rank field.",
)


def settings(launcher=None):
    saved = {}
    if launcher:
        text = Path(launcher).read_text("utf-8-sig", errors="replace")
        for key, value in re.findall(
                r'(?im)^\s*(?:if not defined MAX_CONTEXT )?set "?(PORT|PLE_IO|MAX_CONTEXT)=([a-z0-9]+)"?', text):
            saved[key.upper()] = value
    else:
        saved = os.environ
    ctx = int(os.getenv("MAX_CONTEXT") or saved.get("MAX_CONTEXT", 32768))
    ple = saved.get("PLE_IO", "ram")
    if not 8192 <= ctx <= 1048576 or ple not in ("ram", "direct"):
        raise ValueError("Check MAX_CONTEXT and PLE_IO.")
    return ctx, ple, int(saved.get("PORT", 8080))


def api(port, key, endpoint, body=None):
    conn = http.client.HTTPConnection(HOST, port, timeout=300 if body else 3)
    try:
        conn.request("POST" if body else "GET", "/v1/" + endpoint,
                     json.dumps(body) if body else None,
                     {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}")
        data = json.loads(response.read())
        if "error" in data and data["error"]:
            raise RuntimeError("API returned an error")
        return data
    finally:
        conn.close()


def wait_ready(proc, port, key):
    deadline = time.monotonic() + 240
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"server exited ({proc.returncode})")
        try:
            return api(port, key, "models")["data"][0]["id"]
        except (OSError, http.client.HTTPException, IndexError, RuntimeError):
            time.sleep(.5)
    raise RuntimeError("startup timed out")


def metrics(reply, elapsed):
    t = reply.get("timings") or {}
    n = (reply.get("usage") or {}).get("completion_tokens") or t.get("predicted_n")
    if not reply.get("choices") or not n:
        raise RuntimeError("missing completion or token count")
    offered = t.get("draft_n") or 0
    return dict(tokens=n, pp=t.get("prompt_per_second"), tg=t.get("predicted_per_second"),
                acc=100*t["draft_n_accepted"]/offered if offered and "draft_n_accepted" in t else None,
                cached=t.get("cache_n"), seconds=round(elapsed, 6), end_to_end=n/elapsed if elapsed > 0 else None)


def summarize(samples):
    result = {}
    for field in ("pp", "tg", "acc", "end_to_end"):
        values = [s[field] for s in samples if s[field] is not None]
        result[field] = round(statistics.median(values), 2) if len(values) == len(samples) else None
    return result


def gpu_info():
    try:
        return subprocess.check_output(
            ["nvidia-smi", "-i", "0", "--query-gpu=name,memory.used", "--format=csv,noheader,nounits"],
            timeout=4, stderr=subprocess.DEVNULL, text=True).strip().rsplit(", ", 1)
    except (OSError, subprocess.SubprocessError):
        return ["unknown", ""]


def monitor(stop, peaks):
    import psutil
    while not stop.is_set():
        mem = psutil.virtual_memory()
        peaks["ram_mib"] = max(peaks.get("ram_mib", 0), (mem.total - mem.available) // 1048576)
        used = gpu_info()[-1]
        if used.isdigit():
            peaks["vram_mib"] = max(peaks.get("vram_mib", 0), int(used))
        stop.wait(1)


def stop_server(proc):
    import psutil
    try:
        parent = psutil.Process(proc.pid)
        children = parent.children(recursive=True)
        parent.terminate()
    except psutil.NoSuchProcess:
        return
    _, alive = psutil.wait_procs([parent, *children], timeout=5)
    for p in alive:
        try:
            p.kill()
        except psutil.NoSuchProcess:
            pass
    _, alive = psutil.wait_procs(alive, timeout=5)
    if alive:
        raise SystemExit("Benchmark stopped: could not close the temporary server.")
    proc.wait()


def trial(command, kv, drafter):
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        port = sock.getsockname()[1]
    key = secrets.token_hex(24)
    args = command + ["--host", HOST, "--port", str(port), "--api-key", key, "--kv", kv]
    if drafter != "auto":
        args.extend(["--drafter", drafter])
    stop = threading.Event()
    peaks = {}
    worker = threading.Thread(target=monitor, args=(stop, peaks), daemon=True)
    with tempfile.TemporaryFile() as log:
        proc = subprocess.Popen(args, cwd=ROOT, stdout=log, stderr=log, stdin=subprocess.DEVNULL)
        try:
            worker.start()
            model = wait_ready(proc, port, key)
            samples = []
            for i, task in enumerate(("Count from one to twenty.", *TASKS)):
                prompt = task
                if i:
                    prompt += "\n" + "\n".join(f"Record {j}: category {j%7}, value {(j*37+i)%101}" for j in range(64))
                body = dict(model=model, messages=[dict(role="user", content=prompt)],
                            temperature=0, max_tokens=192 if i else 32, stream=False)
                start = time.perf_counter()
                reply = api(port, key, "chat/completions", body)
                if i:
                    samples.append(metrics(reply, time.perf_counter()-start))
            return dict(samples=samples, **summarize(samples), **peaks)
        except (RuntimeError, OSError, http.client.HTTPException, KeyError, ValueError) as exc:
            log.seek(max(0, log.tell()-16384))
            tail = log.read().lower()
            if b"out of memory" in tail or b"outofmemory" in tail:
                raise RuntimeError("out of memory") from None
            if any(word in tail for word in (b"unsupported", b"unknown argument", b"does not support",
                                              b"not supported", b"no dflash", b"unknown option")):
                raise RuntimeError("unsupported engine/model option") from None
            raise RuntimeError(str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__) from None
        finally:
            stop.set()
            stop_server(proc)
            worker.join(timeout=5)


def main():
    try:
        import psutil
    except ImportError:
        raise SystemExit("Benchmark requires psutil in the Basalt environment. Repair the installation.")
    ctx, ple, port = settings(sys.argv[1] if WINDOWS else None)
    exe = ROOT / "bin" / ("basalt.exe" if WINDOWS else "basalt")
    if not exe.is_file() or not (ROOT/"serve/server.py").is_file():
        raise SystemExit("Install Basalt first.")
    with socket.socket() as sock:
        if sock.connect_ex((HOST, port)) == 0:
            raise SystemExit(f"Port {port} is busy. Stop Basalt before benchmarking.")
    for p in psutil.process_iter(["name", "exe"]):
        if p.info["exe"] and Path(p.info["exe"]) == exe:
            raise SystemExit("Basalt is running. Stop it before benchmarking.")
    models = sorted(p for p in (ROOT/"models").glob("*.basalt" if WINDOWS else "**/*.basalt")
                    if p.is_file() and p.stat().st_size and len(p.relative_to(ROOT/"models").parts) <= 2)
    if not models:
        raise SystemExit("No .basalt model found.")
    model = models[0]
    command = [sys.executable, "-B", "serve/server.py", "--engine-bin", str(exe), "--model", str(model),
               "--max-context", str(ctx), "--ple-io", ple, "--max-running", "1"]
    if WINDOWS:
        command += ["--vision", "dynamic"]
    report = dict(gpu=gpu_info()[0], model=model.name, context=ctx, ple=ple, results=[])
    folder = ROOT / "benchmarks"
    folder.mkdir(exist_ok=True)
    path = folder / time.strftime("benchmark-%Y%m%d-%H%M%S.json")
    print(f"{report['gpu']} | {model.name} | ctx={ctx} | ple={ple} | 1 request at a time")
    print(f"Report: {path}", flush=True)
    print("              | PP tok/s | TG tok/s | ACC % | E2E tok/s | VRAM MiB | RAM MiB")
    for index, (kv, drafter) in enumerate(PROFILES, 1):
        print(f"{index} {kv:5} {drafter:7}", end="", flush=True)
        row = dict(kv=kv, drafter=drafter)
        try:
            row.update(trial(command, kv, drafter))
            print(" | ".join([""] + [str(row.get(k) if row.get(k) is not None else "-").rjust(w)
                                     for k,w in zip(("pp","tg","acc","end_to_end","vram_mib","ram_mib"),
                                                    (8,8,5,9,8,7))]), flush=True)
        except RuntimeError as exc:
            row["error"] = str(exc)
            print(f" | skipped: {exc}", flush=True)
        report["results"].append(row)
        path.write_text(json.dumps(report, indent=2), encoding="utf8")
    valid = [r for r in report["results"] if r.get("tg")]
    if valid:
        best = max(valid, key=lambda r:r["tg"])
        print(f"Best measured median TG: {best['kv']} / {best['drafter']} ({best['tg']} tok/s)")
    elif not any(r.get("samples") for r in report["results"]):
        raise SystemExit("No profile completed. Check the installed engine, model and available memory.")
    else:
        print("No decode timings available. E2E includes prompt processing.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Benchmark cancelled.")
