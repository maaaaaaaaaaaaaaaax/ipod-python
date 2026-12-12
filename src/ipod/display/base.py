from typing import Protocol

from PIL import Image


class Display(Protocol):
    def show(self, frame: Image.Image) -> None:
        """Show a 160x128 one-bit frame. Scale it as needed and return quickly."""
        ...
