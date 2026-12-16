"""Shared updater for Basalt x64 installations. Python 3.12+, no third-party imports."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import uuid
import zipfile

WINDOWS = os.name == 'nt'
EXE = 'bin/basalt.exe' if WINDOWS else 'bin/basalt'
SUFFIX = 'windows-x64.zip' if WINDOWS else 'linux-x64.tar.gz'
REPOS = {'8.6': 'dunkman/Basalt-Ampere', '8.9': 'KurrynDev13/Basalt-Ada', '12.0': 'jesdga95/basalt'}
META = '.basalt-release.json'
MANAGED = ('bin', 'serve', 'tools', 'data', 'lib', 'docs', 'requirements.txt',
           'pyproject.toml', 'uv.lock', 'LICENSE', 'THIRD_PARTY_LICENSES', META)
# Older installers did not record the fork revision. Keys are verified engine hashes.
KNOWN = {
    '2609a64d8b6042887488f6a7e3e1602391ee5265408748c7cc9ce622f7f62296':
        ('8.6', 'v0.7.2-ampere.1', '7b952d7e88fda81b3a2cc8fd3b6a21adf3052f5d067d8b1f0d11f66cadf914c6'),
    '212188dc98e155feeafd44850a2fbaaf88437a52927d0cb2582c30d1c0d8b8cd':
        ('8.6', 'v0.7.2-ampere.1', 'c989145adca815ef335e10d0fd4f8f4d51c1ccdbe79199ac00032d23e052a88d'),
    'b38955bca14d699454e1dae6d4263fbfb2664c9b0197b1bdd9b8ebd5be7eed2d':
        ('8.9', 'v0.7.3-ada.5', '755ec303807319dba768863d7afa5fb5ff1f69cb89af4b3f0fda5a0156ec43ff'),
    '0e22aad7435c03f2d725dc8483d055814ff0202593f6f86689a228b857498b77':
        ('8.9', 'v0.7.3-ada.5', '652a6680997431c723e04b92adf223da6c6fd5e2a84b17902ddae185a9549b95'),
    'b9ce4f2bd8db5d112fc70c30b2b3d4a351313f7f55e7624bebd6684b991738c9':
        ('12.0', 'v0.7.3', '7da2e73c36262bec8d7d320eea5ac13eb8257989ff031332bd4975535ab11fbb'),
    'f68650d11dade472a1214d088317205b3f1526a61160388fab43bdf06055e5ce':
        ('12.0', 'v0.7.3', '800395a6520157e02096d9397548e8da0f492077e13b4c8fbc409659132852a3'),
}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def write_json(path, obj):
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(obj, indent=2), encoding='utf8')
    temp.replace(path)


def run(args, cwd=None):
    result = subprocess.run(args, cwd=cwd, timeout=60, text=True, errors='replace',
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f'{Path(args[0]).name} exited {result.returncode}: {result.stdout[-1000:]}')
    return result.stdout


def version(tag):
    match = re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)(?:-(?:ada|ampere)\.(\d+))?', tag)
    require(match, f'Unrecognized release version: {tag}')
    return tuple(map(int, match.groups('0')))


def curl(url, output=None, *, startup=False):
    args = ['curl.exe' if WINDOWS else 'curl', '-q', '-fsSL', '--proto', '=https']
    if startup:
        args.extend(['--connect-timeout', '3', '--max-time', '5'])
    else:
        args.extend(['--connect-timeout', '10', '--retry', '2', '--max-time', '600' if output else '25'])
    if output:
        subprocess.run([*args, '-o', str(output), url], check=True)
    else:
        return json.loads(subprocess.check_output([*args, url]))


def latest(repo, *, startup=False):
    release = curl('https://api.github.com/repos/' + repo + '/releases/latest', startup=startup)
    tag = release['tag_name']
    version(tag)
    name = f'basalt-{tag}-{SUFFIX}'
    asset = next((a for a in release['assets'] if a['name'] == name), None)
    require(asset, f'Missing release asset {name}')
    checksum = asset.get('digest') or ''
    require(re.fullmatch(r'sha256:[0-9a-f]{64}', checksum), 'No trusted SHA-256 in release metadata')
    url = f'https://github.com/{repo}/releases/download/{tag}/{name}'
    require(asset['browser_download_url'] == url, 'Unexpected asset URL')
    return tag, url, checksum[7:]


def installed(root, repo, sha):
    if (root / META).is_file():
        info = json.loads((root / META).read_bytes())
        require(info['repo'] == repo, 'GPU/release mismatch. Use a separate installation.')
        if info['engine'] == sha:
            return info['tag'], info['archive']
    if sha in KNOWN:
        cap, tag, archive = KNOWN[sha]
        require(REPOS[cap] == repo, 'Installed engine is for another GPU architecture.')
        return tag, archive
    tag = run([str(root / EXE), '--version'], root).strip()
    version(tag)
    return tag, None


def unpack(archive, dest):
    dest.mkdir()
    def check(name):
        require(not name.startswith(('/', '\\')) and ':' not in name and '\\' not in name
                and '..' not in Path(name).parts, 'Unsafe archive path')
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as z:
            for f in z.infolist():
                check(f.filename)
                require(not stat.S_ISLNK(f.external_attr >> 16), 'Archive contains a link')
            z.extractall(dest)
    else:
        with tarfile.open(archive, 'r:gz') as tar:
            for f in tar:
                check(f.name)
                require(f.isfile() or f.isdir(), 'Unexpected archive entry')
            tar.extractall(dest, filter='data')
    roots = [p.parent.parent for p in dest.rglob('serve/server.py') if (p.parent.parent / EXE).is_file()]
    require(len(roots) == 1, 'Expected one complete Basalt release')
    return roots[0]


def prepare(root, stage, repo, tag, checksum):
    # Basalt puts tools on sys.path before site-packages. Keep server libraries
    # with the release so that rollback never needs to modify Conda or the venv.
    if WINDOWS:
        for dll in (root / 'bin').glob('*.dll'):
            target = stage / 'bin' / dll.name
            if not target.exists():
                shutil.copy2(dll, target)
    else:
        (stage / EXE).chmod(0o755)
    req = stage / 'requirements.txt'
    if req.is_file():
        deps = ['-r', str(req)]
    else:
        deps = tomllib.loads((stage / 'pyproject.toml').read_text('utf8'))['project']['dependencies']
    require(deps, 'Missing Python dependencies')
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check',
                    '--only-binary=:all:', '--target', str(stage / 'tools'), *deps], check=True)
    write_json(stage / META, dict(repo=repo, tag=tag, archive=checksum, engine=digest(stage / EXE)))
    validate(root, stage, tag)


def validate(root, stage, tag):
    exe = str(stage / EXE)
    actual = run([exe, '--version'], stage).strip()
    require(version(actual)[:3] == version(tag)[:3], 'Binary version differs from release')
    help_text = run([exe, '--help'], stage)
    server_help = run([sys.executable, 'serve/server.py', '--help'], stage)
    names = ('Start-Qwen4.bat', 'run_qwen.bat') if WINDOWS else ('start_qwen4.sh',)
    if (root / 'kit' / names[0]).is_file():
        names = ('kit/' + names[0],)
    for name in names:
        if not (root / name).is_file():
            continue
        text = (root / name).read_text('utf8', errors='replace')
        flags = set(re.findall(r'^\s*(--[a-z][\w-]*)\b', text, re.M))
        missing = flags.difference(re.findall(r'--[a-z][\w-]*', help_text + '\n' + server_help))
        require(not missing, f'Unsupported flags in {name}: {sorted(missing)}')
        if re.search(r'--kv\s+k8v4\b', text):
            require('k8v4' in help_text, 'Engine does not list k8v4')
            require('-' in tag or '--kv-resident' not in flags, f'Check k8v4 streaming in {name}')


def ensure_stopped(root):
    if WINDOWS:
        cmd = ['powershell.exe', '-NoProfile', '-Command',
               'Get-Process -Name basalt -ErrorAction SilentlyContinue | ForEach-Object { $_.Path }; exit 0']
        busy = any(Path(line) == root / EXE for line in run(cmd).splitlines())
    else:
        busy = False
        for proc in Path('/proc').iterdir():
            if not proc.name.isdigit():
                continue
            try:
                if (proc / 'exe').samefile(root / EXE):
                    busy = True
                    break
            except (PermissionError, FileNotFoundError, ProcessLookupError):
                # Other users' processes and short-lived tasks may not expose exe.
                continue
    require(not busy, 'Stop Basalt before updating or rolling back.')


@contextlib.contextmanager
def exclusive(folder):
    with (folder / 'lock').open('a+b') as lock:
        if WINDOWS:
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def restore(root, store):
    journal = store / 'previous.json'
    require(journal.is_file(), 'No previous release to restore')
    state = json.loads(journal.read_bytes())
    require(re.fullmatch('[0-9a-f]{32}', state['id']), 'Invalid backup id')
    backup = store / state['id']
    require(backup.is_dir() and not backup.is_symlink(), 'Missing backup')
    discarded = backup / 'replaced'
    discarded.mkdir(exist_ok=True)
    for item in MANAGED:
        old = backup / item
        live = root / item
        # An original with no copy in backup was never moved or is already restored.
        if item in state['original'] and not old.exists():
            continue
        if live.exists():
            live.rename(discarded / item)
        if old.exists():
            old.rename(live)
    require(digest(root / EXE) == state['engine'], 'Restored engine hash mismatch')
    journal.unlink()
    print('Restored previous installation.')


def activate(root, stage, store, tag):
    backup = store / uuid.uuid4().hex
    backup.mkdir()
    original = [item for item in MANAGED if (root / item).exists()]
    journal = store / 'previous.json'
    state = dict(id=backup.name, original=original, engine=digest(root / EXE), pending=True)
    write_json(journal, state)
    try:
        for item in original:
            (root / item).rename(backup / item)
        for item in MANAGED:
            if (stage / item).exists():
                (stage / item).rename(root / item)
        validate(root, root, tag)
        state['pending'] = False
        write_json(journal, state)
    except BaseException:
        restore(root, store)
        raise
    print(f'Updated to {tag}. Backup: {backup}')


def probe_release(root, startup):
    require(platform.machine().lower() in ('amd64', 'x86_64'), 'Only x64 is supported')
    cap = run(['nvidia-smi', '--query-gpu=compute_cap', '--format=csv,noheader,nounits']).splitlines()[0].strip()
    require(cap in REPOS, f'Unsupported compute capability {cap}')
    marker = root / '.basalt-compute'
    if marker.exists():
        require(marker.read_text('utf-8-sig').strip() == cap, 'GPU mismatch')
    repo = REPOS[cap]
    before = digest(root / EXE)
    current, cached = installed(root, repo, before)
    tag, url, sha = latest(repo, startup=startup)
    return repo, before, current, cached, tag, url, sha


def confirm_update(tag):
    if not (sys.stdin and sys.stdin.isatty() and sys.stdout and sys.stdout.isatty()):
        print('No interactive terminal. Skipping update.')
        return False
    try:
        answer = input(f'Update Basalt to {tag} now? [y/N] ')
    except (EOFError, OSError):
        return False
    return answer.strip().lower() in ('y', 'yes')


def update(root, preview=False, rollback=False, startup=False):
    store = root / '.basalt-updates'
    require(root.is_dir() and not store.is_symlink(), 'Invalid installation path')
    if rollback:
        require(store.is_dir(), 'No backup found')
        with exclusive(store):
            ensure_stopped(root)
            restore(root, store)
        return
    previous = store / 'previous.json'
    if previous.exists() and json.loads(previous.read_bytes())['pending']:
        raise RuntimeError('Interrupted update. Stop Basalt and run rollback first.')
    require((root / EXE).is_file() and (root / 'serve/server.py').is_file(), 'Install Basalt first')
    if startup and os.getenv('BASALT_CHECK_UPDATES') == '0':
        return
    try:
        repo, before, current, cached, tag, url, sha = probe_release(root, startup)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError) as exc:
        if not startup:
            raise
        print(f'Update check unavailable ({exc}). Starting installed Basalt.', file=sys.stderr)
        return
    print(f'{repo}: installed {current}, latest {tag}')
    if version(current) > version(tag):
        print('Installed version is newer. No downgrade.')
        return
    if cached == sha and (root / 'serve/server.py').stat().st_size:
        print('Already up to date. No download needed.')
        return
    if startup:
        if version(current) == version(tag):
            print('No newer version. Use the manual updater to compare archives.')
            return
        if not confirm_update(tag):
            print('Starting installed Basalt.')
            return
    else:
        print('Update available.' if cached else 'Untracked installation. Archive comparison required.')
    if preview:
        return
    ensure_stopped(root)
    store.mkdir(exist_ok=True)
    with exclusive(store), tempfile.TemporaryDirectory(dir=store) as tmp:
        require(digest(root / EXE) == before, 'Installation changed during check. Retry.')
        work = Path(tmp)
        archive = work / 'release'
        curl(url, archive)
        require(digest(archive) == sha, 'SHA-256 mismatch. Update cancelled.')
        stage = unpack(archive, work / 'unpack')
        if not cached and digest(stage / EXE) == digest(root / EXE) and all(
                digest(stage / part) == digest(root / part) for part in ['serve/server.py', 'serve/web/app.js']
                if (root / part).is_file() and (stage / part).is_file()):
            print('Engine and server match. No replacement needed.')
            return
        prepare(root, stage, repo, tag, sha)
        ensure_stopped(root)
        activate(root, stage, store, tag)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install-dir', required=True, type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--check-only', action='store_true')
    group.add_argument('--rollback', action='store_true')
    group.add_argument('--startup', action='store_true', help='Check briefly and ask before downloading')
    args = parser.parse_args()
    try:
        update(args.install_dir.resolve(), args.check_only, args.rollback, args.startup)
    except Exception as error:
        sys.exit(f'Basalt update failed: {error}')
