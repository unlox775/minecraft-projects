from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

from .fabric import PRISM_INSTANCE_DIR, install_prism_fabric_client
from .instance import RCON_PASSWORD
from .paths import instance_dir
from .player_state import capture_player_state, restore_player_state
from .rcon import RconClient, RconError
from .server import _read_pid, start_server

PRISM_BIN = "/Applications/Prism Launcher.app/Contents/MacOS/prismlauncher"
PRISM_INSTANCE = "26.4.1"
PRISM_GLOBAL_CFG = Path.home() / "Library" / "Application Support" / "PrismLauncher" / "prismlauncher.cfg"
DEFAULT_PLAYER = "unlox775"
RIDGE_STAND = (1119.5, 80.0, 143.5)
CLIENT_WIN_WIDTH = 2352
CLIENT_WIN_HEIGHT = 1570
WINDOW_SETTINGS = {
    "OverrideWindow": "true",
    "LaunchMaximized": "false",
    "MinecraftWinWidth": str(CLIENT_WIN_WIDTH),
    "MinecraftWinHeight": str(CLIENT_WIN_HEIGHT),
}
GLOBAL_WINDOW_SETTINGS = {
    "LaunchMaximized": "false",
    "MinecraftWinWidth": str(CLIENT_WIN_WIDTH),
    "MinecraftWinHeight": str(CLIENT_WIN_HEIGHT),
}


def _meta(name: str) -> dict:
    path = instance_dir(name) / "lab-instance.json"
    if not path.is_file():
        raise SystemExit(f"Unknown instance: {name}")
    return json.loads(path.read_text(encoding="utf-8"))


def _ensure_server(name: str) -> dict:
    dest = instance_dir(name)
    if not dest.is_dir():
        raise SystemExit(f"Unknown instance: {name}")
    if _read_pid(dest) is None:
        start_server(name, wait=True)
    return _meta(name)


def _rcon(host: str, port: int) -> RconClient:
    return RconClient(host, port, RCON_PASSWORD, timeout=8.0)


def _player_online(host: str, port: int, player: str) -> bool:
    with _rcon(host, port) as rcon:
        reply = rcon.command("list")
    return player in reply


def _write_ini_settings(cfg_path: Path, settings: dict[str, str]) -> None:
    if not cfg_path.is_file():
        raise SystemExit(f"Prism config is missing at {cfg_path}")
    lines = cfg_path.read_text(encoding="utf-8").splitlines()
    seen: set[str] = set()
    updated: list[str] = []
    in_general = False
    inserted = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if in_general and not inserted:
                for key, value in settings.items():
                    if key not in seen:
                        updated.append(f"{key}={value}")
                        seen.add(key)
                inserted = True
            in_general = stripped == "[General]"
            updated.append(line)
            continue
        if in_general and "=" in line and not stripped.startswith("#"):
            key = line.split("=", 1)[0]
            if key in settings:
                updated.append(f"{key}={settings[key]}")
                seen.add(key)
                continue
        updated.append(line)
    if in_general and not inserted:
        for key, value in settings.items():
            if key not in seen:
                updated.append(f"{key}={value}")
    elif not in_general and not inserted:
        updated.append("[General]")
        for key, value in settings.items():
            updated.append(f"{key}={value}")
    cfg_path.write_text("\n".join(updated) + "\n", encoding="utf-8")


def _prism_launcher_pids() -> list[str]:
    proc = subprocess.run(
        ["pgrep", "-f", "Prism Launcher.app/Contents/MacOS/prismlauncher"],
        check=False,
        capture_output=True,
        text=True,
    )
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def _minecraft_client_pids() -> list[str]:
    proc = subprocess.run(
        ["pgrep", "-f", "org.prismlauncher.EntryPoint"],
        check=False,
        capture_output=True,
        text=True,
    )
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def restart_prism_launcher_for_settings() -> None:
    pids = _prism_launcher_pids()
    if not pids:
        return
    for pid in pids:
        subprocess.run(["kill", "-TERM", pid], check=False)
    deadline = time.time() + 10
    while time.time() < deadline:
        if not _prism_launcher_pids():
            break
        time.sleep(0.2)
    else:
        for pid in _prism_launcher_pids():
            subprocess.run(["kill", "-KILL", pid], check=False)
        time.sleep(0.3)
    # Prism writes its in-memory 854x480 defaults on exit. Wait, then overwrite.
    time.sleep(0.4)


def apply_prism_window_size() -> Path:
    cfg_path = PRISM_INSTANCE_DIR / "instance.cfg"
    _write_ini_settings(cfg_path, WINDOW_SETTINGS)
    if PRISM_GLOBAL_CFG.is_file():
        _write_ini_settings(PRISM_GLOBAL_CFG, GLOBAL_WINDOW_SETTINGS)
    return cfg_path


def _visit_ridge(host: str, rcon_port: int, player: str) -> None:
    x, y, z = RIDGE_STAND
    with _rcon(host, rcon_port) as rcon:
        print(rcon.command("forceload add 1119 143"))
        print(rcon.command(f"gamemode spectator {player}"))
        print(rcon.command(f"tp {player} {x} {y} {z} 0 25"))
        print(rcon.command(f"data get entity {player} Pos"))
        print(rcon.command(f"execute as {player} at @s run locate biome lab:ridge_hills"))


def launch_client(
    instance: str = "ridge-hills",
    player: str = DEFAULT_PLAYER,
    visit_ridge: bool = True,
    wait_join: float = 180.0,
) -> None:
    if not Path(PRISM_BIN).is_file():
        raise SystemExit("Prism Launcher is not installed at /Applications/Prism Launcher.app")
    meta = _ensure_server(instance)
    host = "127.0.0.1"
    game_port = int(meta.get("port") or 25565)
    rcon_port = int(meta.get("rcon_port") or 25575)
    if meta.get("loader") == "fabric":
        mods = install_prism_fabric_client()
        print(f"Installed Fabric Loader 0.20.1, Fabric API 0.170.0+26.4.1, and dave-mod into {mods}")
    restart_prism_launcher_for_settings()
    cfg_path = apply_prism_window_size()
    print(f"Prism window size {CLIENT_WIN_WIDTH}x{CLIENT_WIN_HEIGHT} written to {cfg_path}")
    print(
        "Reloaded Prism window settings after quitting any running launcher "
        f"so the client opens at {CLIENT_WIN_WIDTH}x{CLIENT_WIN_HEIGHT}"
    )

    already = False
    try:
        already = _player_online(host, rcon_port, player)
    except RconError:
        already = False
    if already:
        capture_player_state(instance, player)

    if already:
        print(f"{player} is already on {instance}")
    else:
        log_path = instance_dir(instance) / "logs" / "client-launch.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_handle = log_path.open("ab")
        proc = subprocess.Popen(
            [
                PRISM_BIN,
                "--launch",
                PRISM_INSTANCE,
                "--server",
                f"{host}:{game_port}",
                "--profile",
                player,
            ],
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        print(f"Launched Prism instance {PRISM_INSTANCE} joining {host}:{game_port} (pid {proc.pid})")
        print(f"Client launch log: {log_path}")
        deadline = time.time() + wait_join
        while time.time() < deadline:
            try:
                if _player_online(host, rcon_port, player):
                    break
            except RconError:
                pass
            time.sleep(1.0)
        else:
            raise SystemExit(f"{player} did not join {instance} within {int(wait_join)}s")
        print(f"{player} joined {instance}")

    if visit_ridge and instance in {"ridge-hills", "dave-mod"}:
        if not restore_player_state(instance, player):
            _visit_ridge(host, rcon_port, player)


def stop_client(instance: str = "dave-mod", player: str = DEFAULT_PLAYER) -> None:
    capture_player_state(instance, player)
    pids = _minecraft_client_pids()
    if not pids:
        print("Minecraft client is not running")
        return
    for pid in pids:
        subprocess.run(["kill", "-TERM", pid], check=False)
    print("Stopped Minecraft client")
