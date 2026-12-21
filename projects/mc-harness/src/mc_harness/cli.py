from __future__ import annotations

import argparse
from pathlib import Path

from .client import launch_client, stop_client
from .player_state import capture_player_state
from .doctor import run_doctor
from .fetch import fetch_server
from .instance import create_instance
from .live_view import DEFAULT_INSTANCE, DEFAULT_PLAYER, live_view_command
from .packs import build_pack
from .paths import load_config
from .review import review_instance, visual_review_status
from .scan import scan_instance
from .server import logs_server, start_server, status_server, stop_server
from .vanilla import extract_vanilla


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mc", description="Minecraft lab harness")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check machine, Java, cache, and launchers")

    fetch = sub.add_parser("fetch", help="Download the pinned dedicated server")
    fetch.add_argument("--version", help="Override config/lab.json minecraft_version")

    vanilla = sub.add_parser("vanilla", help="Vanilla data commands")
    vanilla_sub = vanilla.add_subparsers(dest="vanilla_command", required=True)
    vanilla_sub.add_parser("extract", help="Extract vanilla data from the server jar")

    pack = sub.add_parser("pack", help="Datapack commands")
    pack_sub = pack.add_subparsers(dest="pack_command", required=True)
    pack_build = pack_sub.add_parser("build", help="Zip a datapack directory")
    pack_build.add_argument("path", type=Path)

    instance = sub.add_parser("instance", help="Instance commands")
    instance_sub = instance.add_subparsers(dest="instance_command", required=True)
    create = instance_sub.add_parser("create", help="Create an isolated server instance")
    create.add_argument("name")
    create.add_argument("--pack", type=Path)
    create.add_argument("--seed", default=None)
    create.add_argument("--port", type=int)
    create.add_argument("--rcon-port", type=int)
    create.add_argument("--fabric", action="store_true", help="Install Fabric Loader for the pin")
    create.add_argument(
        "--accept-eula",
        action="store_true",
        help="Accept the Minecraft EULA and write eula.txt",
    )

    server = sub.add_parser("server", help="Dedicated server commands")
    server_sub = server.add_subparsers(dest="server_command", required=True)
    start = server_sub.add_parser("start", help="Start an instance server")
    start.add_argument("name")
    start.add_argument("--no-wait", action="store_true")
    stop = server_sub.add_parser("stop", help="Stop an instance server")
    stop.add_argument("name")
    status = server_sub.add_parser("status", help="Show instance status")
    status.add_argument("name")
    logs = server_sub.add_parser("logs", help="Show recent server logs")
    logs.add_argument("name")
    logs.add_argument("--lines", type=int, default=80)

    review = sub.add_parser("review", help="Regenerate a world and write headless preview images")
    review.add_argument("name")
    review.add_argument("--pack", type=Path, required=True)
    review.add_argument("--sample", action="append", default=[], help="Sample X,Z; repeatable")

    visual = sub.add_parser("visual-review", help="Report whether the current preview has a passing picture judgment")
    visual.add_argument("name")

    scan = sub.add_parser("scan-biomes", help="Find biome patches in generated region files")
    scan.add_argument("name")
    scan.add_argument("--biome", default="lab:ridge_hills")
    scan.add_argument("--radius", type=int, default=2000)
    scan.add_argument("--pack", type=Path, default=None)
    scan.add_argument("--top", type=int, default=15)
    scan.add_argument("--no-generate", action="store_true", help="Scan only chunks already on disk")
    scan.add_argument("--host", default="127.0.0.1")
    scan.add_argument("--port", type=int, default=25575)
    scan.add_argument("--password", default="lab-rcon")

    live = sub.add_parser("live-view", help="Render the player's current RCON camera to live-view.png")
    live.add_argument("name", nargs="?", default=DEFAULT_INSTANCE)
    live.add_argument("--player", default=DEFAULT_PLAYER)
    live.add_argument("--host", default="127.0.0.1")
    live.add_argument("--port", type=int, default=25575)
    live.add_argument("--password", default="lab-rcon")

    client = sub.add_parser("client", help="Minecraft client commands")
    client_sub = client.add_subparsers(dest="client_command", required=True)
    launch = client_sub.add_parser("launch", help="Launch the pinned client and join a lab server")
    launch.add_argument("name", nargs="?", default="ridge-hills")
    launch.add_argument("--player", default="unlox775")
    launch.add_argument("--no-visit", action="store_true", help="Join without teleporting to the ridge-hills stand")
    capture = client_sub.add_parser("capture", help="Save the player's current position, facing, and game mode")
    capture.add_argument("name", nargs="?", default="dave-mod")
    capture.add_argument("--player", default="unlox775")
    stop = client_sub.add_parser("stop", help="Save player state, then close the Minecraft client")
    stop.add_argument("name", nargs="?", default="dave-mod")
    stop.add_argument("--player", default="unlox775")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = load_config()

    if args.command == "doctor":
        return run_doctor()
    if args.command == "fetch":
        fetch_server(args.version)
        return 0
    if args.command == "vanilla" and args.vanilla_command == "extract":
        dest = extract_vanilla(config["minecraft_version"])
        print(f"Extracted vanilla data to {dest}")
        return 0
    if args.command == "pack" and args.pack_command == "build":
        zip_path = build_pack(args.path)
        print(zip_path)
        return 0
    if args.command == "instance" and args.instance_command == "create":
        create_instance(
            name=args.name,
            pack=args.pack,
            seed=args.seed or str(config["default_seed"]),
            accept_eula=args.accept_eula,
            port=args.port,
            rcon_port=args.rcon_port,
            fabric=args.fabric,
        )
        return 0
    if args.command == "server":
        if args.server_command == "start":
            start_server(args.name, wait=not args.no_wait)
            return 0
        if args.server_command == "stop":
            stop_server(args.name)
            return 0
        if args.server_command == "status":
            status_server(args.name)
            return 0
        if args.server_command == "logs":
            logs_server(args.name, lines=args.lines)
            return 0
    if args.command == "review":
        samples = []
        for item in args.sample:
            x_str, z_str = item.split(",", 1)
            samples.append((int(x_str), int(z_str)))
        review_instance(args.name, args.pack, samples or None)
        return 0
    if args.command == "visual-review":
        return visual_review_status(args.name)
    if args.command == "scan-biomes":
        scan_instance(
            args.name,
            biome=args.biome,
            radius=args.radius,
            generate=not args.no_generate,
            pack=args.pack,
            top=args.top,
            host=args.host,
            port=args.port,
            password=args.password,
        )
        return 0
    if args.command == "live-view":
        return live_view_command(
            args.name,
            player=args.player,
            host=args.host,
            port=args.port,
            password=args.password,
        )
    if args.command == "client" and args.client_command == "launch":
        launch_client(args.name, player=args.player, visit_ridge=not args.no_visit)
        return 0
    if args.command == "client" and args.client_command == "capture":
        if capture_player_state(args.name, args.player) is None:
            raise SystemExit(f"{args.player} is not online on {args.name}")
        return 0
    if args.command == "client" and args.client_command == "stop":
        stop_client(args.name, player=args.player)
        return 0
    parser.error("unknown command")
    return 2
