from collections.abc import Callable, Hashable

from PIL import Image

from ipod.display.base import Display


class Orchestrator:
    """Draws a frame when the key changes and sends it to every display."""

    def __init__(self, *displays: Display) -> None:
        self.displays = displays
        self._key: Hashable = None
        self._shown: bytes | None = None

    def update(self, key: Hashable, draw: Callable[[], Image.Image]) -> None:
        if self._shown is not None and key == self._key:
            return
        self._key = key
        frame = draw()
        pixels = frame.tobytes()
        if pixels == self._shown:
            return
        self._shown = pixels
        for display in self.displays:
            display.show(frame)
