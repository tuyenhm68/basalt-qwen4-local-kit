"""Windows Conda discovery and launcher checks without changing real shell profiles."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

source = Path(__file__).resolve().parents[1] / 'windows'
with tempfile.TemporaryDirectory(prefix='Basalt conda ') as folder:
    root = Path(folder)
    helper = root / 'Find-Conda.ps1'
    shutil.copyfile(source / helper.name, helper)
    env = os.environ.copy()
    env.pop('CONDA_EXE', None)
    env['USERPROFILE'] = str(root)
    env['PATH'] = os.pathsep.join(str(Path(env['SYSTEMROOT']) / d)
                                 for d in ('System32', 'System32/WindowsPowerShell/v1.0'))

    def run(script, *args):
        return subprocess.check_output(
            ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', script, *args],
            cwd=root, env=env, text=True, timeout=25).strip()

    exe = root / 'miniconda3/Scripts/conda.exe'
    exe.parent.mkdir(parents=True)
    exe.touch()
    assert run(helper) == str(exe)
    fake = root / 'conda.bat'
    prefix = root / 'custom envs' / 'basalt'
    prefix.mkdir(parents=True)
    (prefix / 'python.exe').touch()
    (root / 'python.exe').touch()
    fake.write_text('@echo off\nif "%1"=="init" echo %*>>"%~dp0calls.txt"\n'
                    'if "%1"=="run" exit /b 1\n'
                    'if "%1"=="info" echo {"root_prefix":"' + root.as_posix() +
                    '","envs_dirs":["' + root.as_posix() + '/empty","' +
                    prefix.parent.as_posix() + '"]}\nexit /b 0\n')
    env['CONDA_EXE'] = str(fake)
    assert run(helper) == str(fake)
    assert Path(run(helper, '-EnvName', 'basalt')) == prefix / 'python.exe'
    assert Path(run(helper, '-EnvName', 'base')) == root / 'python.exe'
    installer = (source / 'Install-Basalt-Windows.ps1').read_text(encoding='utf8')
    # Run only the initialization block with a stub, never the installation.
    block = installer[installer.index('$CondaHelper ='):installer.index('$EnvList =')]
    test = root / 'init.ps1'
    test.write_text("param([switch]$SkipCondaInit)\n" + block.replace(
        '$CondaCmd = & $CondaHelper', '$CondaCmd = $env:CONDA_EXE'))
    run(test, '-SkipCondaInit')
    assert not (root / 'calls.txt').exists()
    run(test)
    assert (root / 'calls.txt').read_text().strip() == 'init --user'
    original = fake.read_bytes()
    fake.write_text('@exit /b 1\n')
    run(test)  # a failed profile update must not block installation
    fake.write_bytes(original)
    # Capture the actual create command without contacting any channel.
    block = installer[installer.index('$EnvList ='):installer.index('$Python = & $CondaHelper -EnvName')]
    test.write_text("""param([switch]$Existing)
$CondaEnvName = 'test-env'
function Invoke-CondaChecked {
    if ($args[0] -eq 'env') {
        if ($Existing) { return '{"envs":["C:/envs/test-env"]}' }
        return '{"envs":[]}'
    }
    $args -join ' ' | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'create.txt')
}
""" + block)
    run(test, '-Existing')
    assert not (root / 'create.txt').exists()
    run(test)
    assert (root / 'create.txt').read_text().split() == (
        'create -n test-env --override-channels --channel conda-forge python=3.12 pip -y'.split())
    print('PASS conda-forge only for new environments; existing environments reused')
    # CMD runs its AutoRun hook again inside FOR /F, which can overwrite CONDA_EXE.
    # Pin the test executable in the temporary copy after testing discovery.
    helper.write_text(helper.read_text().replace(
        '$conda = Find-CondaCommand', "$conda = Join-Path $PSScriptRoot 'conda.bat'"))
    for template in (installer.split('$BatContent = @"')[1], (source / 'Start-Qwen4.bat').read_text()):
        batch = root / 'check.bat'
        block = template[template.index('set "BASALT_CONDA_ENV='):template.index('if not defined BASALT_PYTHON')]
        batch.write_text('@echo off\n' + block.replace('$CondaEnvName','basalt') + 'echo %BASALT_PYTHON%\n')
        out = subprocess.check_output(['cmd.exe', '/d', '/c', 'check.bat'], env=env, cwd=root, text=True, timeout=25)
        assert Path(out.strip()) == prefix / 'python.exe', out
    print('PASS Conda discovery, init, opt-out and both launcher templates')
