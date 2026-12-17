"""Ubuntu installer and startup configuration. Never execute the file to repair it."""
import fcntl
import os
from pathlib import Path
import re
import secrets
import shlex
import sys
import tempfile

PLACEHOLDERS = {"", "CHANGE-ME-BEFORE-LAN-USE", "{MY_API_KEY}", "$MY_API_KEY", "${MY_API_KEY}"}
KEY_LINE = re.compile(r"^\s*(?:export\s+)?MY_API_KEY\s*=")


def usable(value):
    return value.strip() not in PLACEHOLDERS and not any(c in value for c in "\r\n\0")


def valid_assignment(line):
    if not re.match(r"^\s*(?:export\s+)?MY_API_KEY=", line):
        return False
    raw = line.partition("=")[2]
    raw = re.sub(r"(?<=})\s+#.*$", "", raw)
    if raw.startswith("${MY_API_KEY:-"):
        if not raw.rstrip().endswith("}"):
            return False
        raw = raw.rstrip()[len("${MY_API_KEY:-"):-1]
    elif raw[:1].isspace():
        return False
    try:
        fields = shlex.split(raw, comments=False)
    except ValueError:
        return False
    return bool(fields) and usable(fields[0]) and (len(fields) == 1 or fields[1].startswith("#"))


def assignment(name, value):
    return name + "=${" + name + ":-" + shlex.quote(value) + "}"


def configure(path, install):
    original = path.read_bytes().decode() if path.exists() else ""
    lines = original.splitlines()
    keys = [line for line in lines if KEY_LINE.match(line)]
    override = os.environ.get("BASALT_INSTALL_KEY", "") if install else ""
    saved = next((line for line in reversed(keys) if valid_assignment(line)), None)
    generated = False
    if usable(override):
        saved = assignment("MY_API_KEY", override)
    elif saved is None:
        value = "" if install else os.environ.get("MY_API_KEY", "")
        if not usable(value):
            value = secrets.token_hex(16)
            generated = True
        saved = assignment("MY_API_KEY", value)
    if keys != [saved]:
        lines = [line for line in lines if not KEY_LINE.match(line)]
        lines.append(saved)

    if install:
        port, context, ple = install
        for name, value in (("PORT", port or "8080"), ("MAX_CONTEXT", context), ("PLE_IO", ple)):
            for i, line in enumerate(lines):
                if re.match(r"^\s*(?:export\s+)?" + name + "=", line):
                    if name == "PORT" and port:
                        lines[i] = assignment(name, value)
                    break
            else:
                lines.append(assignment(name, value))

    if lines == original.splitlines() and "\r" not in original:
        if path.stat().st_mode & 0o077:
            path.chmod(0o600)
        return
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as temp:
        temp.write("\n".join(lines) + "\n")
    os.replace(temp.name, path)
    if generated and not install:
        print("Da tao API key moi. Dung Copy key trong Control Panel de cap nhat ung dung.", flush=True)


if __name__ == "__main__":
    config = Path(sys.argv[1])
    # Serialize simultaneous starts even when the config inode is replaced.
    directory = os.open(config.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        configure(config, sys.argv[2:])
    finally:
        os.close(directory)
