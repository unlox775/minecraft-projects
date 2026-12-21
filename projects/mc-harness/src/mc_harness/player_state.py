from __future__ import annotations

import json
import re
from pathlib import Path

from .instance import RCON_PASSWORD
from .paths import REPO_ROOT, instance_dir
from .rcon import RconClient, RconError

STATE_PATH = REPO_ROOT / "projects" / "mc-harness" / "player-state.json"
DEFAULT_PLAYER = "unlox775"
GAME_MODES = {
    0: "survival",
    1: "creative",
    2: "adventure",
    3: "spectator",
}
FLOATS = re.compile(r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?")


def _rcon_port(instance: str) -> int:
    meta_path = instance_dir(instance) / "lab-instance.json"
    if not meta_path.is_file():
        raise SystemExit(f"Unknown instance: {instance}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    return int(meta.get("rcon_port") or 25575)


def _entity_payload(reply: str) -> str:
    marker = "entity data:"
    if marker in reply:
        return reply.split(marker, 1)[1]
    return reply


def _parse_numbers(reply: str) -> list[float]:
    return [float(value) for value in FLOATS.findall(_entity_payload(reply))]


def capture_player_state(instance: str, player: str = DEFAULT_PLAYER) -> dict | None:
    port = _rcon_port(instance)
    try:
        with RconClient("127.0.0.1", port, RCON_PASSWORD, timeout=8.0) as rcon:
            listing = rcon.command("list")
            if player not in listing:
                return None
            pos = _parse_numbers(rcon.command(f"data get entity {player} Pos"))
            rot = _parse_numbers(rcon.command(f"data get entity {player} Rotation"))
            mode_values = _parse_numbers(rcon.command(f"data get entity {player} playerGameType"))
            dimension = rcon.command(f"data get entity {player} Dimension")
    except RconError:
        return None
    if len(pos) < 3 or len(rot) < 2 or not mode_values:
        return None
    dim_match = re.search(r'"([^"]+)"', dimension)
    state = {
        "instance": instance,
        "player": player,
        "x": pos[0],
        "y": pos[1],
        "z": pos[2],
        "yaw": rot[0],
        "pitch": rot[1],
        "gamemode": int(mode_values[0]),
        "gamemode_name": GAME_MODES.get(int(mode_values[0]), "spectator"),
        "dimension": dim_match.group(1) if dim_match else "minecraft:overworld",
    }
    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    print(
        f"Saved {player} at {state['x']} {state['y']} {state['z']} "
        f"yaw {state['yaw']} pitch {state['pitch']} {state['gamemode_name']}"
    )
    return state


def load_player_state(instance: str, player: str = DEFAULT_PLAYER) -> dict | None:
    if not STATE_PATH.is_file():
        return None
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if state.get("instance") != instance or state.get("player") != player:
        return None
    return state


def restore_player_state(instance: str, player: str = DEFAULT_PLAYER) -> bool:
    state = load_player_state(instance, player)
    if state is None:
        return False
    port = _rcon_port(instance)
    # Always restore in spectator so a mid-air saved pose does not drop the player.
    mode = "spectator"
    with RconClient("127.0.0.1", port, RCON_PASSWORD, timeout=8.0) as rcon:
        chunk_x = int(float(state["x"]))
        chunk_z = int(float(state["z"]))
        print(rcon.command(f"forceload add {chunk_x} {chunk_z}"))
        print(rcon.command(f"gamemode {mode} {player}"))
        if mode == "creative":
            print(
                rcon.command(
                    f"data merge entity {player} {{abilities:{{flying:1b,mayfly:1b}}}}"
                )
            )
        print(
            rcon.command(
                f"tp {player} {state['x']} {state['y']} {state['z']} {state['yaw']} {state['pitch']}"
            )
        )
        if mode == "creative":
            print(
                rcon.command(
                    f"data merge entity {player} {{abilities:{{flying:1b,mayfly:1b}}}}"
                )
            )
        print(rcon.command(f"data get entity {player} Pos"))
        print(rcon.command(f"data get entity {player} Rotation"))
        print(rcon.command(f"data get entity {player} playerGameType"))
        print(f"Restored {player} in {mode}")
    return True
