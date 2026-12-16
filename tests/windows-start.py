"""Offline direct startup test."""
import shutil
import subprocess
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory(prefix="Basalt local ") as tmp:
    root = Path(tmp)
    shutil.copy(Path(__file__).resolve().parents[1] / "start.bat", root)
    (root / "windows").mkdir()
    (root / "kit").mkdir()
    (root / "windows/Install-Basalt-Windows.ps1").write_text("""
param([switch]$SkipStrataIntegration)
if (!$SkipStrataIntegration) { exit 1 }
'installed'
Set-Content kit/Start-Qwen4.bat -Encoding ascii -Value '@echo server %BASALT_CHECK_UPDATES%', '@exit /b 0'
""")

    def run(*args, code=0):
        result = subprocess.run(["cmd", "/d", "/c", "start.bat", *args], cwd=root,
                                input="", capture_output=True, text=True, timeout=15)
        assert result.returncode == code, result
        return result.stdout.strip()

    assert run().splitlines() == ["installed", "server 0"]
    assert run() == "server 0"
    assert run("start") == "server 0"
    assert "server" not in run("export", code=2)
    (root / "kit/Start-Qwen4.bat").rename(root / "Start-Qwen4.bat")
    assert run() == "server 0"
    assert run("install") == "installed"
    print("PASS Windows direct startup, first install and legacy launcher")
