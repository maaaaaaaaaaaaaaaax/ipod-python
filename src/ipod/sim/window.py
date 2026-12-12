import threading

import pygame
from PIL import Image

from ipod.input.actions import Action

SIZE = (160, 128)
SCALE = 3
TITLE = "iPod"

KEYMAP: dict[int, Action] = {
    pygame.K_UP: Action.UP,
    pygame.K_DOWN: Action.DOWN,
    pygame.K_RIGHT: Action.NEXT,
    pygame.K_RETURN: Action.SELECT,
    pygame.K_KP_ENTER: Action.SELECT,
    pygame.K_LEFT: Action.BACK,
    pygame.K_ESCAPE: Action.MENU,
    pygame.K_SPACE: Action.PLAY_PAUSE,
}


class WindowClosed(Exception):
    pass


class Window:
    """A pygame window that is both a Display and an Input."""

    def __init__(self, scale: int = SCALE, *, fullscreen: bool = False) -> None:
        pygame.display.init()
        pygame.display.set_caption(TITLE)
        if fullscreen:
            self._screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            width, height = self._screen.get_size()
            scale = max(1, min(width // SIZE[0], height // SIZE[1]))
            pygame.mouse.set_visible(False)
        else:
            self._screen = pygame.display.set_mode((SIZE[0] * scale, SIZE[1] * scale))
        self._size = (SIZE[0] * scale, SIZE[1] * scale)
        self._origin = (
            (self._screen.get_width() - self._size[0]) // 2,
            (self._screen.get_height() - self._size[1]) // 2,
        )
        self._screen.fill((0, 0, 0))
        pygame.display.flip()
        self._lock = threading.Lock()
        self._latest: Image.Image | None = None

    def show(self, frame: Image.Image) -> None:
        with self._lock:
            self._latest = frame

    def poll(self) -> list[Action]:
        actions: list[Action] = []
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise WindowClosed
            if event.type == pygame.KEYDOWN and (action := KEYMAP.get(event.key)) is not None:
                actions.append(action)
        self._draw()
        return actions

    def close(self) -> None:
        pygame.display.quit()

    def _draw(self) -> None:
        with self._lock:
            frame, self._latest = self._latest, None
        if frame is None:
            return
        rgb = frame.convert("RGB").resize(self._size, Image.Resampling.NEAREST)
        self._screen.blit(pygame.image.frombytes(rgb.tobytes(), rgb.size, "RGB"), self._origin)
        pygame.display.flip()
