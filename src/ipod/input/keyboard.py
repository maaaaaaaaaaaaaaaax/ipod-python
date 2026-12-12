import os
import select
import sys
import termios
import tty
from types import TracebackType
from typing import Self

from ipod.input.actions import Action

ESC = "\x1b"

KEYMAP: dict[str, Action] = {
    f"{ESC}[A": Action.UP,
    f"{ESC}OA": Action.UP,
    f"{ESC}[B": Action.DOWN,
    f"{ESC}OB": Action.DOWN,
    f"{ESC}[C": Action.NEXT,
    f"{ESC}OC": Action.NEXT,
    "\r": Action.SELECT,
    "\n": Action.SELECT,
    f"{ESC}[D": Action.BACK,
    f"{ESC}OD": Action.BACK,
    ESC: Action.MENU,
    " ": Action.PLAY_PAUSE,
}


def parse_keys(data: str) -> list[Action]:
    actions: list[Action] = []
    i = 0
    while i < len(data):
        if data.startswith((f"{ESC}[", f"{ESC}O"), i):
            end = i + 2
            while end < len(data) and not "@" <= data[end] <= "~":
                end += 1
            key = data[i : end + 1]
            i = end + 1
        else:
            key = data[i]
            i += 1
        if (action := KEYMAP.get(key)) is not None:
            actions.append(action)
    return actions


class KeyboardInput:
    def __init__(self, fd: int | None = None) -> None:
        self._fd = sys.stdin.fileno() if fd is None else fd
        self._saved: list | None = None

    def __enter__(self) -> Self:
        self._saved = termios.tcgetattr(self._fd)
        tty.setcbreak(self._fd)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._saved is not None:
            termios.tcsetattr(self._fd, termios.TCSADRAIN, self._saved)
            self._saved = None

    def poll(self) -> list[Action]:
        data = b""
        while select.select([self._fd], [], [], 0)[0]:
            chunk = os.read(self._fd, 1024)
            if not chunk:
                break
            data += chunk
        return parse_keys(data.decode(errors="ignore"))
