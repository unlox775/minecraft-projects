from __future__ import annotations

import os
import signal
import subprocess
import time
from pathlib import Path

from .java import find_java
from .paths import instance_dir, load_config


def _require_instance(name: str) -> Path:
    dest = instance_dir(name)
    if not dest.is_dir():
        raise SystemExit(f"Unknown instance: {name}")
    return dest


def _pid_path(dest: Path) -> Path:
    return dest / "server.pid"


def _log_path(dest: Path) -> Path:
    return dest / "logs" / "harness-console.log"


def _read_pid(dest: Path) -> int | None:
    path = _pid_path(dest)
    if not path.is_file():
        return None
    try:
        pid = int(path.read_text(encoding="utf-8").strip())
    except ValueError:
        return None
    try:
        os.kill(pid, 0)
    except OSError:
        return None
    return pid


def start_server(name: str, wait: bool = True, timeout: float = 120.0) -> None:
    dest = _require_instance(name)
    if _read_pid(dest):
        raise SystemExit(f"Server {name} is already running")

    config = load_config()
    java_bin, java_note = find_java(int(config["java_major"]))
    if java_bin is None:
        raise SystemExit(java_note + "\nInstall with: brew install --cask temurin@25")

    log_path = _log_path(dest)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_handle = log_path.open("ab")
    memory = config.get("server_memory", "4G")
    launch_jar = "fabric-server-launch.jar" if (dest / "fabric-server-launch.jar").is_file() else "server.jar"
    proc = subprocess.Popen(
        [java_bin, f"-Xms1G", f"-Xmx{memory}", "-jar", launch_jar, "nogui"],
        cwd=dest,
        stdin=subprocess.PIPE,
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    _pid_path(dest).write_text(str(proc.pid) + "\n", encoding="utf-8")
    print(f"Started {name} pid {proc.pid}")
    print(f"Console log: {log_path}")

    if not wait:
        return

    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            raise SystemExit(f"Server exited early. See {log_path}")
        text = log_path.read_text(encoding="utf-8", errors="replace")
        if "Done (" in text:
            print("Server reported Done.")
            return
        time.sleep(0.5)
    raise SystemExit(f"Timed out waiting for Done. See {log_path}")


def stop_server(name: str, timeout: float = 30.0) -> None:
    dest = _require_instance(name)
    pid = _read_pid(dest)
    if pid is None:
        print(f"Server {name} is not running")
        _pid_path(dest).unlink(missing_ok=True)
        return

    from .player_state import capture_player_state

    capture_player_state(name)

    os.kill(pid, signal.SIGTERM)
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            os.kill(pid, 0)
        except OSError:
            _pid_path(dest).unlink(missing_ok=True)
            print(f"Stopped {name}")
            return
        time.sleep(0.3)
    os.kill(pid, signal.SIGKILL)
    _pid_path(dest).unlink(missing_ok=True)
    print(f"Killed {name} after timeout")


def status_server(name: str) -> None:
    dest = _require_instance(name)
    pid = _read_pid(dest)
    meta_path = dest / "lab-instance.json"
    print(f"instance  {name}")
    print(f"path      {dest}")
    print(f"running   {'yes pid ' + str(pid) if pid else 'no'}")
    if meta_path.is_file():
        print(meta_path.read_text(encoding="utf-8").rstrip())


def logs_server(name: str, lines: int = 80) -> None:
    dest = _require_instance(name)
    latest = dest / "logs" / "latest.log"
    harness = _log_path(dest)
    path = latest if latest.is_file() else harness
    if not path.is_file():
        raise SystemExit(f"No logs yet for {name}")
    content = path.read_text(encoding="utf-8", errors="replace").splitlines()
    print("\n".join(content[-lines:]))
