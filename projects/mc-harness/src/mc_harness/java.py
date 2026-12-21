from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


def _java_major(java_bin: str) -> int | None:
    try:
        proc = subprocess.run(
            [java_bin, "-version"],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError:
        return None
    text = (proc.stderr or "") + (proc.stdout or "")
    # Examples: 'openjdk version "25.0.1"' or 'java version "25"'
    for token in text.replace('"', " ").split():
        if token[0].isdigit():
            head = token.split(".", 1)[0]
            if head.isdigit():
                return int(head)
    return None


def find_java(required_major: int) -> tuple[str | None, str]:
    candidates: list[str] = []

    env_home = os.environ.get("JAVA_HOME")
    if env_home:
        candidates.append(str(Path(env_home) / "bin" / "java"))

    java_home_tool = Path("/usr/libexec/java_home")
    if java_home_tool.exists():
        proc = subprocess.run(
            [str(java_home_tool), "-v", str(required_major)],
            check=False,
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            home = proc.stdout.strip()
            if home:
                candidates.append(str(Path(home) / "bin" / "java"))

    which = shutil.which("java")
    if which:
        candidates.append(which)

    brew_guesses = [
        Path("/opt/homebrew/opt/openjdk@25/bin/java"),
        Path("/Library/Java/JavaVirtualMachines/temurin-25.jdk/Contents/Home/bin/java"),
        Path("/Library/Java/JavaVirtualMachines/jdk-25.jdk/Contents/Home/bin/java"),
    ]
    candidates.extend(str(path) for path in brew_guesses)

    seen: set[str] = set()
    notes: list[str] = []
    for candidate in candidates:
        if candidate in seen or not Path(candidate).exists():
            continue
        seen.add(candidate)
        major = _java_major(candidate)
        if major is None:
            notes.append(f"{candidate} (not a working runtime)")
            continue
        notes.append(f"{candidate} (major {major})")
        if major == required_major:
            return candidate, f"Java {required_major} at {candidate}"

    if notes:
        return None, "Java {0} was not found. Checked: {1}".format(
            required_major, "; ".join(notes)
        )
    return None, f"Java {required_major} was not found"
