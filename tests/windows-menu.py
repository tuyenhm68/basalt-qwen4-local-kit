"""Offline menu smoke test with stub launchers and gateway."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory(prefix="Basalt menu ") as tmp:
    root = Path(tmp)
    shutil.copy(Path(__file__).resolve().parents[1] / "start.bat", root)
    (root / "windows").mkdir()
    (root / "kit").mkdir()
    (root / "windows/Install-Basalt-Windows.ps1").write_text("'RESULT install'")
    (root / "windows/Update-Basalt-Windows.ps1").write_text('"RESULT update $args"')
    (root / "Find-Conda.ps1").write_text("'" + sys.executable.replace("'", "''") + "'")
    (root / "kit/internet_gateway.py").write_text("import sys; print('RESULT', sys.argv[1])")

    def check(expected, selection="", args=()):
        result = subprocess.run(["cmd", "/d", "/c", "start.bat", *args], cwd=root,
                                input=selection, capture_output=True, text=True, timeout=15)
        assert result.returncode == 0 and expected in result.stdout, result

    check("RESULT install")
    (root / "Start-Qwen4.bat").write_text("@echo RESULT start\n@exit /b 0\n")
    (root / "ask.bat").write_text("@echo RESULT ask %*\n")
    check("RESULT ask --notk", args=("ask", "--notk", "hello"))
    for index, action in enumerate(("start", "localhost", "status", "stop", "check",
                                    "update -CheckOnly", "update", "install"), 1):
        check("RESULT " + action, str(index))
    check("Basalt Local Kit", "0")
    print("PASS Windows first run, ask and menu")
