from collections.abc import Iterable
from typing import Protocol

from ipod.input.actions import Action


class Input(Protocol):
    def poll(self) -> Iterable[Action]:
        """Return the actions since the last call, without blocking."""
        ...
