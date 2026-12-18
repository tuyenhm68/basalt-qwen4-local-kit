"""Run isolated, single-request Basalt comparisons without editing the installation."""
import http.client
import itertools
import json
import math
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
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = os.name == "nt"
HOST = "127.0.0.1"
PROFILE = ROOT / ".basalt-performance.json"
PROFILES = list(itertools.product(("k8v4", "int8"), ("auto", "mtp", "dflash2", "dmtp")))
TASKS = (
    "Explain how to isolate a slow database query and verify the fix.",
    "Write Python code to group these records by category and calculate percentiles.",
    "Return a JSON array of the records sorted by descending value with a rank field.",
)


def save_profile(data):
    with tempfile.NamedTemporaryFile(dir=PROFILE.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_text(json.dumps(data, indent=2), encoding="utf8")
        os.replace(tmp, PROFILE)
    finally:
        tmp.unlink(missing_ok=True)
    PROFILE.with_suffix(".disabled").unlink(missing_ok=True)
    print("Saved. The context and other settings are unchanged.")


def identity(model, exe, gpu):
    return dict(model=model.relative_to(ROOT).as_posix(), size=model.stat().st_size,
                engine=exe.stat().st_mtime_ns, gpu=gpu, model_time=model.stat().st_mtime_ns)


def winner(rows):
    if not isinstance(rows, list):
        return None
    valid = [r for r in rows if isinstance(r, dict) and not r.get("error") and not r.get("cleanup_error")
             and (r.get("kv"), r.get("drafter")) in PROFILES
             and type(r.get("tg")) in (int, float) and 0 < r["tg"] < math.inf]
    return max(valid, key=lambda r: r["tg"], default=None)


def matches(data, machine):
    # Older saved profiles did not include the model modification time.
    return isinstance(data, dict) and all(data.get(k, v if k == "model_time" else None) == v
                                          for k, v in machine.items())


def previous_result(machine):
    for path in sorted((ROOT / "benchmarks").glob("benchmark-*.json"), reverse=True):
        try:
            report = json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(report, dict):
                continue
            if "identity" in report:
                if not matches(report["identity"], machine):
                    continue
            elif (report.get("gpu") != machine["gpu"] or
                  report.get("model") != Path(machine["model"]).name or
                  path.stat().st_mtime_ns < max(machine["engine"], machine["model_time"])):
                continue
            rows = report.get("results")
            best = winner(rows)
            if best:
                print(f"Using {path.name} ({len(rows)}/{len(PROFILES)} profiles recorded).", flush=True)
                return best
        except (OSError, ValueError, RecursionError):
            continue


def select_profile(machine, launcher):
    if PROFILE.with_suffix(".disabled").exists():
        return None
    if PROFILE.exists():
        try:
            data = json.loads(PROFILE.read_text(encoding="utf8"))
            if matches(data, machine) and (data.get("kv"), data.get("drafter")) in PROFILES:
                return data
        except (OSError, ValueError, RecursionError):
            pass
    best = previous_result(machine)
    if not best:
        print("No compatible results. Starting automatic benchmark...", flush=True)
        best = benchmark(launcher)
        if not best:
            print("No usable timing data. Starting with launcher defaults.", flush=True)
            return None
    try:
        save_profile(dict(machine, kv=best["kv"], drafter=best["drafter"]))
    except OSError:
        print("Could not save profile. Using it for this launch only.", flush=True)
    return best


def profile_flags(data):
    kv, drafter = data["kv"], data["drafter"]
    print(f"Benchmark settings: KV={kv}, drafter={drafter}", flush=True)
    return ["--kv", kv] + ([] if drafter == "auto" else ["--drafter", drafter])


def duration(seconds):
    minutes, seconds = divmod(round(seconds), 60)
    return f"{minutes}m {seconds:02d}s"


@contextmanager
def stage(label):
    started = time.monotonic()
    done = threading.Event()

    def heartbeat():
        while not done.wait(10):
            print(f"    {label}... {duration(time.monotonic()-started)} elapsed", flush=True)

    print(f"  {label}...", flush=True)
    thread = threading.Thread(target=heartbeat, daemon=True)
    thread.start()
    try:
        yield
        print(f"    OK ({time.monotonic()-started:.1f}s)", flush=True)
    finally:
        done.set()
        thread.join()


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


class CleanupError(RuntimeError):
    pass


def stop_server(proc):
    import psutil
    if proc.poll() is not None:
        return
    try:
        children = psutil.Process(proc.pid).children(recursive=True)
    except psutil.NoSuchProcess:
        proc.wait(timeout=10)
        return
    # Wait on Popen's own handle. A terminated Windows PID can outlive the process.
    proc.terminate()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
    for child in children:
        try:
            if child.is_running() and child.status() != psutil.STATUS_ZOMBIE:
                child.terminate()
        except psutil.NoSuchProcess:
            pass
    proc.wait(timeout=15)
    for attempt in range(2):
        deadline = time.monotonic() + 15
        while children:
            active = set(psutil.pids())
            remaining = []
            for child in children:
                try:
                    if child.pid in active and child.is_running() and child.status() != psutil.STATUS_ZOMBIE:
                        remaining.append(child)
                except psutil.NoSuchProcess:
                    pass
            children = remaining
            if time.monotonic() >= deadline:
                break
            if children:
                time.sleep(.25)
        if not children:
            return
        if not attempt:
            for child in children:
                try:
                    child.kill()
                except psutil.NoSuchProcess:
                    pass
    raise CleanupError("Still running: " + ", ".join(str(p.pid) for p in children))


def trial(command, kv, drafter, row):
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
            with stage("Starting local API"):
                model = wait_ready(proc, port, key)
            labels = ("Loading model and warming up", "Testing conversation",
                      "Testing code generation", "Testing JSON output")
            samples = []
            for i, task in enumerate(("Count from one to twenty.", *TASKS)):
                prompt = task
                if i:
                    prompt += "\n" + "\n".join(f"Record {j}: category {j%7}, value {(j*37+i)%101}" for j in range(64))
                body = dict(model=model, messages=[dict(role="user", content=prompt)],
                            temperature=0, max_tokens=192 if i else 32, stream=False)
                with stage(labels[i]):
                    start = time.perf_counter()
                    try:
                        reply = api(port, key, "chat/completions", body)
                    except RuntimeError as exc:
                        if i or str(exc) != "HTTP 503" or proc.poll() is not None:
                            raise
                        print("    HTTP 503 during warm-up. Retrying once in 5s...", flush=True)
                        time.sleep(5)
                        reply = api(port, key, "chat/completions", body)
                    if i:
                        samples.append(metrics(reply, time.perf_counter()-start))
            row.update(samples=samples, **summarize(samples), **peaks)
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
            import psutil
            try:
                with stage("Stopping temporary server"):
                    stop_server(proc)
            except (OSError, psutil.Error, subprocess.TimeoutExpired, CleanupError) as exc:
                row["cleanup_error"] = f"server PID {proc.pid}: {exc}"
            finally:
                worker.join(timeout=5)


def model_files():
    patterns = ("*.basalt",) if WINDOWS else ("*.basalt", "*/*.basalt")
    return sorted(
        p for pattern in patterns for p in (ROOT/"models").glob(pattern)
        if p.is_file() and p.stat().st_size)


def generation_flags(ctx):
    """Probe the installed server, including forks with table-driven CLI flags."""
    budget = min(ctx // 8, 8192)
    try:
        help_text = subprocess.check_output(
            [sys.executable, "-B", "serve/server.py", "--help"], cwd=ROOT,
            stderr=subprocess.STDOUT, timeout=20, text=True, errors="replace")
    except (OSError, subprocess.SubprocessError):
        help_text = ""
    supported = set(re.findall(r"--[a-z][a-z0-9-]*", help_text))
    flags = []
    if "--reasoning-budget-tokens" in supported:
        flags.extend(["--reasoning-budget-tokens", str(budget)])
    if "--fit-max-tokens" in supported:
        flags.append("--fit-max-tokens")
    reasoning = f"{budget} tokens (auto)" if "--reasoning-budget-tokens" in flags else "unavailable"
    fit = "enabled" if "--fit-max-tokens" in flags else "unavailable"
    print(f"Reasoning Budget : {reasoning}\nFit Max Tokens   : {fit}", file=sys.stderr, flush=True)
    return flags


def tuned_command(launcher, key, port):
    """Apply token limits also to older stock launchers without a tuning profile."""
    exe = ROOT / "bin" / ("basalt.exe" if WINDOWS else "basalt")
    models = model_files()
    if not models or not key or not exe.is_file():
        return None
    text = Path(launcher).read_text("utf-8-sig", errors="replace")
    if "--host 0.0.0.0" not in text or "--kv k8v4" not in text:
        print("Custom launcher detected. Keeping its settings.", flush=True)
        return None
    data = None
    gpu = gpu_info()[0]
    if gpu == "unknown":
        print("GPU unavailable for tuning. Keeping launcher defaults.", flush=True)
    else:
        try:
            data = select_profile(identity(models[0], exe, gpu), launcher)
        except (OSError, ValueError, ImportError, subprocess.SubprocessError) as exc:
            print(f"Auto benchmark unavailable ({type(exc).__name__}). Using launcher defaults.", flush=True)
    if not data and "--limits" in text:
        return None
    ctx, ple, _ = settings(launcher if WINDOWS else None)
    limits = generation_flags(ctx)
    if not data and not limits:
        return None
    flags = profile_flags(data) if data else ["--kv", "k8v4"]
    print(f"Max Context      : {ctx} tokens", flush=True)
    if WINDOWS:
        os.environ["BASALT_PLE_CACHED"] = "1"
    return [str(exe), "serve", str(models[0]), "--python", sys.executable,
            "--host", "0.0.0.0", "--port", str(port), "--api-key", key,
            "--max-context", str(ctx), "--ple-io", ple, *flags, *limits,
            *(["--vision", "dynamic"] if "--vision dynamic" in text else [])]


def benchmark(launcher=None):
    import psutil
    ctx, ple, port = settings(launcher if WINDOWS else None)
    exe = ROOT / "bin" / ("basalt.exe" if WINDOWS else "basalt")
    if not exe.is_file() or not (ROOT/"serve/server.py").is_file():
        raise FileNotFoundError("Install Basalt first.")
    with socket.socket() as sock:
        if sock.connect_ex((HOST, port)) == 0:
            raise SystemExit(f"Port {port} is busy. Stop Basalt before benchmarking.")
    for p in psutil.process_iter(["name", "exe"]):
        if p.info["exe"] and Path(p.info["exe"]) == exe:
            raise SystemExit("Basalt is running. Stop it before benchmarking.")
    models = model_files()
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
    started = time.monotonic()
    machine = identity(model, exe, report["gpu"])
    report["identity"] = machine
    for index, (kv, drafter) in enumerate(PROFILES, 1):
        print(f"\n[{index}/{len(PROFILES)}] KV={kv} | Drafter={drafter}", flush=True)
        row = dict(kv=kv, drafter=drafter)
        try:
            trial(command, kv, drafter, row)
            print(f"  Median TG: {row['tg'] or '-'} tok/s", flush=True)
        except RuntimeError as exc:
            row["error"] = str(exc)
            print(f"  Skipped: {exc}", flush=True)
        report["results"].append(row)
        path.write_text(json.dumps(report, indent=2), encoding="utf8")
        if "cleanup_error" in row:
            raise SystemExit(f"Benchmark stopped: {row['cleanup_error']}. Partial report: {path}")
        elapsed = time.monotonic() - started
        left = elapsed * (len(PROFILES) - index) / index
        print(f"  Progress: {index/len(PROFILES):.1%} | Elapsed: {duration(elapsed)} | ETA: {duration(left)}", flush=True)
    print("\nKV    Drafter | PP tok/s | TG tok/s | ACC % | E2E tok/s | VRAM MiB | RAM MiB")
    for row in report["results"]:
        values = [str(row[k] if row.get(k) is not None else "-").rjust(w)
                  for k,w in zip(("pp","tg","acc","end_to_end","vram_mib","ram_mib"), (8,8,5,9,8,7))]
        print(f"{row['kv']:5} {row['drafter']:7} | " + row.get("error", " | ".join(values)))
    print(f"Report: {path}")
    best = winner(report["results"])
    if best:
        print(f"Best measured median TG: {best['kv']} / {best['drafter']} ({best['tg']} tok/s)")
        return dict(machine, kv=best["kv"], drafter=best["drafter"])


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--limits"]:
            print(" ".join(generation_flags(int(sys.argv[2]))))
        elif sys.argv[1:] == ["--reset"]:
            PROFILE.with_suffix(".disabled").touch()
            PROFILE.unlink(missing_ok=True)
            print("Using launcher defaults until the next successful manual benchmark.")
        else:
            result = benchmark(sys.argv[1] if WINDOWS else None)
            if not result:
                sys.exit("No usable timings. Previous settings unchanged.")
            save_profile(result)
            print("Start Basalt with " + ("start.bat" if WINDOWS else "bash start.sh"))
    except (ImportError, OSError, ValueError) as exc:
        sys.exit(f"Benchmark unavailable: {exc}")
    except KeyboardInterrupt:
        sys.exit("Benchmark cancelled.")
