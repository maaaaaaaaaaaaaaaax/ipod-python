import argparse
import logging
from pathlib import Path

from ipod.app.loop import App, run
from ipod.display.orchestrator import Orchestrator
from ipod.player.library import load_library
from ipod.player.mixer import MixerPlayer
from ipod.sim.window import SCALE, Window, WindowClosed

MUSIC_DIR = Path(__file__).parents[2] / "music"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="ipod")
    parser.add_argument("--music", type=Path, default=MUSIC_DIR, help="folder with mp3s")
    parser.add_argument("--fullscreen", action="store_true", help="fill the screen")
    parser.add_argument("--scale", type=int, default=SCALE, help="window size, times 160x128")
    args = parser.parse_args(argv)
    if not args.music.is_dir():
        parser.error(f"no such music folder: {args.music}")
    if args.scale < 1:
        parser.error("--scale must be 1 or more")
    return args


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    logging.basicConfig(format="%(message)s")
    library = load_library(args.music.expanduser())
    window = Window(args.scale, fullscreen=args.fullscreen)
    player = MixerPlayer()
    print("Arrows, Enter, Esc, Space. Close the window or press Ctrl+C to quit.")
    try:
        run(App(library, player, Orchestrator(window)), window)
    except (KeyboardInterrupt, WindowClosed):
        pass
    finally:
        player.pause()
        window.close()


if __name__ == "__main__":
    main()
