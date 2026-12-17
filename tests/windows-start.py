"""Offline direct startup test."""
import sys
import shutil
import subprocess
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory(prefix="Basalt local ") as tmp:
    root = Path(tmp)
    shutil.copy(Path(__file__).resolve().parents[1] / "start.bat", root)
    shutil.copy(Path(__file__).resolve().parents[1] / "install.bat", root)
    (root / "windows").mkdir()
    (root / "kit").mkdir()
    (root / "windows/Install-Basalt-Windows.ps1").write_text("""
if ($args.Count) { exit 1 }
'installed'
Set-Content kit/Start-Qwen4.bat -Encoding ascii -Value '@echo server %BASALT_CHECK_UPDATES%', '@exit /b 0'
""")

    def run(*args, code=0, script="start.bat"):
        result = subprocess.run(["cmd", "/d", "/c", script, *args], cwd=root,
                                input="", capture_output=True, text=True, timeout=15)
        assert result.returncode == code, result
        return result.stdout.strip()

    assert "Usage: start.bat" in run("--help")
    assert "start.bat 512K" in run("512", "K", code=2)
    assert "install.bat" in run(code=1)
    assert not (root / "kit/Start-Qwen4.bat").exists()
    output = run(script="install.bat")
    assert output.startswith("installed") and "server 0" not in output
    assert (root / "kit/Start-Qwen4.bat").exists()
    assert run() == "server 0"
    assert run("start") == "server 0"
    for bad in ("7K", "1048577", "1.5M", "0", "2M"):
        assert "Invalid context size" in run(bad, code=2)
    assert "Too many arguments" in run("512K", "extra", code=2)
    assert "server" not in run("export", code=2)
    (root / "kit/Start-Qwen4.bat").rename(root / "Start-Qwen4.bat")
    assert run() == "server 0"
    repo = Path(__file__).resolve().parents[1]
    shutil.copy(repo / "windows/Upgrade-Launcher.ps1", root / "windows")
    for name in ("Start-Qwen4.bat", "run_qwen.bat", "kit/Start-Qwen4.bat"):
        server = root / name
        setting = b'set MAX_CONTEXT=204800' if name == "run_qwen.bat" else b'set "MAX_CONTEXT=204800"'
        old = b'@echo off\r\nrem \xe9\r\nset "MY_API_KEY=test-only"\r\n' + setting + b'\r\necho ctx=%MAX_CONTEXT%\r\nexit /b 0\r\n'
        server.write_bytes(old)
        assert run("512K").endswith("ctx=524288")
        assert run() == "ctx=204800"
        assert server.read_bytes() == old.replace(setting, b'if not defined MAX_CONTEXT ' + setting)
        assert [b.read_bytes() for b in server.parent.glob(server.name + ".*.bak")] == [old]
        server.unlink()
    custom = root / "Start-Qwen4.bat"
    custom.write_text('set MAX_CONTEXT=12345\nset MAX_CONTEXT=204800\n')
    original = custom.read_bytes()
    run("512K", code=2)
    assert custom.read_bytes() == original
    for name in ("local_panel.py", "local_panel.html"):
        shutil.copy(repo / "kit" / name, root / "kit")
    (root / "kit/Find-Conda.ps1").write_text("'" + sys.executable.replace("'", "''") + "'")
    (root / "kit/Start-Qwen4.bat").write_text(
        '@echo off\nset "MY_API_KEY=test-only"\nset "PORT=8892"\necho server\nexit /b 0\n')
    # Ask the OS for a free port in the temporary test copy.
    panel = root / "kit/local_panel.py"
    panel.write_bytes(panel.read_bytes().replace(b"port=8089", b"port=0"))
    result = run()
    assert "Control Panel (rieng tu)" in result and result.endswith("server") and "test-only" not in result
    assert "start.bat 512K" in run("install", code=2)
    print("PASS Windows direct startup, first install and legacy launcher")
