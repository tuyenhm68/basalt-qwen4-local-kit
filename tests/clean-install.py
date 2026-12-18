"""Offline clean-install smoke test. Run on Windows and Ubuntu from a clean checkout."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

source = Path(__file__).resolve().parents[1]
windows = os.name == "nt"


def put(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf8")
    path.chmod(0o755)


def replace(path, old, new):
    text = path.read_text(encoding="utf8")
    assert old in text, old
    put(path, text.replace(old, new))


def run(args, expected):
    result = subprocess.run(args, cwd=tmp, env=env, input="", capture_output=True,
                            text=True, errors="replace", timeout=60)
    if result.returncode or expected not in result.stdout:
        # Don't print the panel session link.
        raise AssertionError((result.returncode, result.stdout.split("Control Panel (")[0], result.stderr))
    return result.stdout


def windows_fixture():
    put(repo / "kit/basalt_update.py", """import sys
from pathlib import Path
assert sys.argv[1] == '--install-dir'
assert Path(sys.argv[2]).resolve() == Path(__file__).resolve().parents[1]
assert sys.argv[3:] == ['--check-only']
print('UPDATE_OK')
""")
    package = tmp / "test.zip"
    with zipfile.ZipFile(package, "w") as z:
        prefix = "basalt-v0.7.3-windows-x64/"
        for file in ("bin/basalt.exe", "requirements.txt"):
            z.writestr(prefix + file, "fixture")
        z.writestr(prefix + "serve/server.py", "print('--fit-max-tokens --reasoning-budget-tokens N')")
        z.writestr(prefix + "bin/probe.cmd", '@echo off\r\nif not exist "%~2" exit /b 9\r\n'
                   'if not exist "%~4" exit /b 10\r\necho ENGINE_OK %TOKEN_LIMITS%\r\nexit /b 0\r\n')
    env.update(TEST_SITE=str(tmp / "site"), TEST_ZIP=str(package), TEST_PYTHON=sys.executable)
    for dll in ("cudart64_13", "cublas64_13", "cublasLt64_13"):
        put(tmp / "site/nvidia" / (dll + ".dll"), "fixture")
    put(tmp / "conda.cmd", '@echo off\nif "%1"=="env" echo {"envs":[]}\nexit /b 0\n')
    env["TEST_CONDA"] = str(tmp / "conda.cmd")
    helper = repo / "windows/Find-Conda.ps1"
    assert helper.is_file()
    put(helper, 'param([string]$EnvName)\nif ($EnvName) { $env:TEST_PYTHON } else { $env:TEST_CONDA }\n')
    ps = repo / "windows/Install-Basalt-Windows.ps1"
    replace(ps, "# 2. Kiem tra dieu kien phan cung", """
function nvidia-smi.exe { 'RTX 5050, 8192, 12.0, 590.00' }
function nvidia-smi { nvidia-smi.exe }
function Get-CimInstance { [pscustomobject]@{ TotalVisibleMemorySize = 32MB } }
function Initialize-BasaltPrerequisites([switch]$Preview) {}
function Receive-SetupFile($url, $file) { Copy-Item -LiteralPath $env:TEST_ZIP -Destination $file }
# 2. Kiem tra dieu kien phan cung""")
    replace(ps, "7da2e73c36262bec8d7d320eea5ac13eb8257989ff031332bd4975535ab11fbb",
            hashlib.sha256(package.read_bytes()).hexdigest())
    replace(ps, "function Invoke-EnvPython {", """function Invoke-EnvPython {
    if ($args[0] -eq '-m') { return }
    if ($args[1] -like '*sysconfig*') { return $env:TEST_SITE }
""")
    replace(ps, r'bin\basalt.exe" serve', r'bin\probe.cmd" serve')


def ubuntu_fixture():
    package = tmp / "test.tar.gz"
    files = tmp / "release"
    put(files / "serve/server.py", "print('--fit-max-tokens --reasoning-budget-tokens N')")
    put(files / "pyproject.toml", '[project]\ndependencies = ["numpy==2.5.3", "jinja2==3.1.6"]\n')
    put(files / "bin/basalt", """#!/bin/bash
[[ $1 == --version ]] && exit 0
[[ $1 == serve && -s $2 && -x $4 ]] || exit 9
echo "ENGINE_OK ${@: -3}"
""")
    with tarfile.open(package, "w:gz") as archive:
        archive.add(files, arcname="release")
    env.update(TEST_PYTHON=sys.executable, TEST_TAR=str(package), SKIP_MODEL_DOWNLOAD="1")
    env["PATH"] = str(tmp / "stubs") + ":" + env["PATH"]
    for name, cmd in {"nvidia-smi": """if [[ $1 == --query-gpu=compute_cap ]]; then
    echo "$TEST_CAP"
else
    echo "RTX $TEST_GPU, 8192, $TEST_CAP, 590.00"
fi""",
                      "getconf": "echo glibc 2.39", "apt-get": "exit 1", "sudo": "exit 1",
                      "curl": """if [[ $* == *huggingface.co/*/Qwen4-35B-A3B-NVFP4.basalt ]]; then
    while [[ $# -gt 1 && $1 != --output ]]; do shift; done
    printf test > "$2"
else
    [[ $* == *"$TEST_RELEASE"* ]] || exit 1
    cp "$TEST_TAR" "${!#}"
fi"""}.items():
        put(tmp / "stubs" / name, "#!/bin/bash\n" + cmd + "\n")
    put(tmp / "stubs/python3", """#!/bin/bash
if [[ $1 == -m && $2 == venv ]]; then
    mkdir -p "$3/bin"
    cp "$0" "$3/bin/python3"
    exit 0
fi
if [[ $1 == -m && $2 == pip ]]; then
    if [[ $4 == -- ]]; then
        [[ $5 == numpy==2.5.3 && $6 == jinja2==3.1.6 ]] || exit 1
        touch "$TEST_DEPS"
    fi
    exit 0
fi
[[ $1 == -c && $2 == *sys.version_info* ]] && exit 0
exec "$TEST_PYTHON" "$@"
""")
    replace(repo / "ubuntu/install_basalt_ubuntu.sh",
            "800395a6520157e02096d9397548e8da0f492077e13b4c8fbc409659132852a3",
            hashlib.sha256(package.read_bytes()).hexdigest())
    replace(repo / "ubuntu/install_basalt_ubuntu.sh",
            "652a6680997431c723e04b92adf223da6c6fd5e2a84b17902ddae185a9549b95",
            hashlib.sha256(package.read_bytes()).hexdigest())
    replace(repo / "ubuntu/download_model.sh", "size=34384266513", "size=4")
    replace(repo / "ubuntu/download_model.sh",
            "09bc931b1a7b8e2544fcc2b9d8c567f72e778fd4b4cbad0d7c21f7a74e3d07c0",
            hashlib.sha256(b"test").hexdigest())


with tempfile.TemporaryDirectory(prefix="Basalt clean ") as folder:
    tmp = Path(folder)
    repo = tmp / "repo with spaces"
    env = dict(os.environ)
    for key in ("MAX_CONTEXT", "PORT", "API_KEY", "MY_API_KEY", "SSH_CONNECTION", "SSH_CLIENT", "SSH_TTY"):
        env.pop(key, None)
    for name, suffixes in (("windows", (".ps1", ".bat")), ("ubuntu", (".sh",)), ("kit", (".py", ".html"))):
        (repo / name).mkdir(parents=True)
        for file in (source / name).iterdir():
            if file.suffix in suffixes:
                shutil.copyfile(file, repo / name / file.name)
    for name in ("install.bat", "start.bat", "install.sh", "start.sh"):
        shutil.copyfile(source / name, repo / name)
    replace(repo / "kit/local_panel.py", "port=8089", "port=0")
    if windows:
        windows_fixture()
    else:
        ubuntu_fixture()
    page = repo / "kit/local_panel.html"
    page.rename(tmp / "held.html")
    check = (["cmd", "/d", "/c", "call", repo / "install.bat", "-SkipModelDownload"]
             if windows else ["bash", repo / "install.sh"])
    missing = subprocess.run(check, cwd=tmp, env=env, input="", capture_output=True, text=True,
                             errors="replace", timeout=20)
    assert missing.returncode and "local_panel.html" in missing.stderr and not (repo / "bin").exists()
    (tmp / "held.html").rename(page)
    print("PASS incomplete checkout rejected before installation")
    for dest in (tmp / "custom install", repo):
        if windows:
            args = ["cmd", "/d", "/c", "call", repo / "install.bat", "-SkipModelDownload"]
            updater = dest / "Update-Basalt-Windows.ps1"
            if dest != repo:
                args.extend(["-InstallDir", str(dest)])
            else:
                put(updater, "throw 'legacy updater'")
            run(args, "HOAN TAT CAI DAT")
            backups = list(dest.glob("Update-Basalt-Windows.ps1.*.bak"))
            if dest == repo:
                assert len(backups) == 1 and backups[0].read_text() == "throw 'legacy updater'"
            else:
                assert not backups
            for script in (updater, dest / "windows/Update-Basalt-Windows.ps1"):
                run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                     "-File", script, "-CheckOnly"], "UPDATE_OK")
            print("PASS updater path and -CheckOnly:", "legacy" if dest == repo else "fresh")
            launch = ["cmd", "/d", "/c", "call", dest / "start.bat"]
        else:
            ada = dest != repo
            env.update(TEST_GPU="4060" if ada else "5050", TEST_CAP="8.9" if ada else "12.0",
                       SKIP_MODEL_DOWNLOAD="0", TEST_DEPS=str(dest / "deps-ok"),
                       TEST_RELEASE=("KurrynDev13/Basalt-Ada/releases/download/v0.7.3-ada.5/basalt-v0.7.3-ada.5-linux-x64.tar.gz"
                                     if ada else "jesdga95/basalt/releases/download/v0.7.3/basalt-v0.7.3-linux-x64.tar.gz"))
            run(["bash", repo / "install.sh"] + ([dest] if dest != repo else []), "Da cai Basalt")
            assert (dest / ".basalt-compute").read_text().strip() == env["TEST_CAP"]
            assert (dest / "deps-ok").exists()
            assert (dest / "models/Qwen4-35B-A3B-NVFP4.basalt").read_bytes() == b"test"
            launch = ["bash", dest / "start.sh"]
        assert (dest / "serve/server.py").is_file()
        assert (dest / "kit/local_panel.html").is_file()
        if windows:
            put(dest / "models/dummy model.basalt", "test")
        # This fixture has no real server. Exercise the reset/default path.
        (dest / ".basalt-performance.disabled").touch()
        output = run(launch, "ENGINE_OK --reasoning-budget-tokens 4096 --fit-max-tokens")
        assert "Control Panel (rieng tu)" in output and str(dest) in output
        assert "Max Context : 32768 tokens" in output
        if windows:
            env["MAX_CONTEXT"] = "1M"
            run(launch, "Max Context : 1048576 tokens")
            assert "Max Context : 524288 tokens" in run([*launch, "512K"],
                "ENGINE_OK --reasoning-budget-tokens 8192 --fit-max-tokens")
            del env["MAX_CONTEXT"]
        print("PASS clean install and startup:", "default" if dest == repo else "custom")
