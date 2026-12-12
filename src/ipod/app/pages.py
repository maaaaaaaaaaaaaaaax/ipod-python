from collections.abc import Hashable

from PIL import Image

from ipod.input.actions import Action


class Page:
    """A screen of your own. It gets a Home row with its title."""

    title: str

    def draw(self, playing: bool | None) -> Image.Image:
        """Return the whole 160x128 one-bit screen."""
        raise NotImplementedError

    def handle(self, action: Action) -> None:
        """React to UP, DOWN, SELECT or NEXT. BACK and MENU leave the page."""

    def key(self) -> Hashable:
        """Change this value when the page must be redrawn."""
        return None
