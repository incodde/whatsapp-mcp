"""Install only app.py from a newer stable GitHub release. Run via systemd."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
from urllib.request import Request, urlopen

API = "https://api.github.com/repos/incodde/whatsapp-mcp"
REPO_ID = 1499734725
ROOT = Path.cwd()
STATE = Path("/var/lib/whatsapp-mcp-release")
APP = ROOT / "app.py"
PENDING = STATE / "pending"
BACKUP = STATE / "previous.py"
VERSION = STATE / "installed.json"
IMAGE = "python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c"


def api(path):
    req = Request(API + path, headers={"User-Agent": "whatsapp-mcp-release",
                                       "Accept": "application/vnd.github+json"})
    with urlopen(req, timeout=15) as response:
        return json.loads(response.read(2_000_000))


def version(tag):
    if not re.fullmatch(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", tag):
        raise ValueError("expected stable vMAJOR.MINOR.PATCH")
    return tuple(map(int, tag[1:].split(".")))


def eligible(release, old):
    if release["draft"] or release["prerelease"] or not release["published_at"]:
        return False
    current = version(release["tag_name"])
    return not old or (release["id"] != old["id"] and current > version(old["tag"]))


def revision(tag):
    version(tag)
    ref = api("/git/ref/tags/" + tag)["object"]
    if ref["type"] == "tag" and re.fullmatch("[a-f0-9]{40}", ref["sha"]):
        ref = api("/git/tags/" + ref["sha"])["object"]
    if ref["type"] != "commit" or not re.fullmatch("[a-f0-9]{40}", ref["sha"]):
        raise ValueError("invalid tag target")
    return ref["sha"]


def fetch(name, sha):
    item = api("/contents/" + name + "?ref=" + sha)
    if item["type"] != "file" or item["encoding"] != "base64" or item["path"] != name:
        raise ValueError("unexpected file metadata")
    data = base64.b64decode(item["content"])
    digest = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    if not data or digest != item["sha"]:
        raise ValueError("Git blob mismatch")
    return data


def write(path, data, mode=0o600):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fchmod(tmp.fileno(), mode)
        os.fsync(tmp.fileno())
    os.replace(tmp.name, path)


def verify(code, tests):
    with tempfile.TemporaryDirectory() as name:
        work = Path(name)
        write(work / "app.py", code, 0o644)
        write(work / "test_bridge.py", tests, 0o644)
        work.chmod(0o755)
        subprocess.run(["docker", "run", "--rm", "--pull=never", "--network=none",
                        "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
                        "--memory=160m", "--pids-limit=40", "--cpus=0.5", "--user=65534:65534",
                        "-v", name + ":/src:ro", "-w", "/src", IMAGE, "timeout", "45",
                        "python", "-B", "-m", "unittest", "-v", "test_bridge"],
                       timeout=65, check=True)


def healthy():
    try:
        with urlopen("http://127.0.0.1:8080/health", timeout=2) as res:
            return json.loads(res.read(1024)).get("ok") is True
    except (OSError, ValueError):
        return False


def restart():
    subprocess.run(["docker", "compose", "-p", os.environ["MCP_PROJECT"],
                    "up", "-d", "--no-deps", "--force-recreate", "--pull", "never",
                    "--no-build", "bridge"], check=True, timeout=90)
    streak = 0
    for _ in range(25):
        time.sleep(1)
        streak = streak + 1 if healthy() else 0
        if streak >= 3:
            return
    raise RuntimeError("bridge not healthy")


def rollback():
    print("Restoring previous bridge", flush=True)
    write(APP, BACKUP.read_bytes(), 0o644)
    restart()
    PENDING.unlink()


def install(code, info):
    if not healthy():
        raise RuntimeError("existing service unhealthy, no changes made")
    state = json.dumps(info).encode()
    if APP.read_bytes() != code:
        write(BACKUP, APP.read_bytes())
        write(PENDING, state)
        try:
            write(APP, code, 0o644)
            restart()
        except BaseException:
            rollback()
            raise
    else:
        print("Identical app.py, no restart")
    write(VERSION, state)
    PENDING.unlink(missing_ok=True)
    print("Verified", info)


def main():
    if PENDING.exists():
        if VERSION.exists() and PENDING.read_bytes() == VERSION.read_bytes():
            PENDING.unlink()
        else:
            rollback()
            return
    old = json.loads(VERSION.read_bytes()) if VERSION.exists() else {}
    release = api("/releases/latest")
    if not eligible(release, old):
        print("No newer stable release", old.get("tag"))
        return
    if api("")["id"] != REPO_ID:
        raise ValueError("repository identity changed")
    tag = release["tag_name"]
    sha = revision(tag)
    code = fetch("app.py", sha)
    expected = hashlib.sha256(code).hexdigest()
    if (expected + "  app.py").encode() not in fetch("SHA256SUMS", sha).splitlines():
        raise ValueError("update SHA256SUMS before releasing")
    info = dict(id=release["id"], tag=tag, commit=sha, sha256=expected)
    rejected = STATE / "rejected.json"
    if rejected.exists() and json.loads(rejected.read_bytes()) == info:
        print("Skipping previously rejected release", tag)
        return
    test_file = "test_bridge.py"
    if tag == "v1.0.0":
        # The first release used a different filename for its bridge tests.
        names = [entry["name"] for entry in api("/contents?ref=" + sha)
                 if re.fullmatch(r"test_[a-z]+[.]py", entry["name"])
                 and entry["name"] != "test_release.py"]
        if len(names) != 1:
            raise ValueError("ambiguous legacy test file")
        test_file = names[0]
    tests = fetch(test_file, sha)
    verify(code, tests)
    latest = api("/releases/latest")
    if latest["id"] != release["id"] or latest["tag_name"] != tag or revision(tag) != sha:
        raise RuntimeError("release changed during validation")
    if old and hashlib.sha256(APP.read_bytes()).hexdigest() != old["sha256"]:
        raise RuntimeError("local edits detected, refusing to overwrite")
    try:
        install(code, info)
    except Exception:
        if BACKUP.exists() and APP.read_bytes() == BACKUP.read_bytes():
            write(rejected, json.dumps(info).encode())
        raise


if __name__ == "__main__":
    main()
