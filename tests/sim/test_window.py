import pygame
import pytest
from PIL import Image

from ipod.input.actions import Action
from ipod.sim.window import Window, WindowClosed

SIZE = (480, 384)
FRAME = (160, 128)


@pytest.fixture
def window():
    window = Window()
    yield window
    window.close()


def press(key):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))


@pytest.mark.parametrize(
    ("key", "action"),
    [
        (pygame.K_UP, Action.UP),
        (pygame.K_DOWN, Action.DOWN),
        (pygame.K_RIGHT, Action.NEXT),
        (pygame.K_RETURN, Action.SELECT),
        (pygame.K_KP_ENTER, Action.SELECT),
        (pygame.K_LEFT, Action.BACK),
        (pygame.K_ESCAPE, Action.MENU),
        (pygame.K_SPACE, Action.PLAY_PAUSE),
    ],
)
def test_poll_maps_keys(window, key, action):
    press(key)

    assert window.poll() == [action]


def test_poll_ignores_unknown_keys_and_keeps_order(window):
    press(pygame.K_a)
    press(pygame.K_DOWN)
    press(pygame.K_SPACE)

    assert window.poll() == [Action.DOWN, Action.PLAY_PAUSE]


def test_poll_raises_when_window_closes(window):
    pygame.event.post(pygame.event.Event(pygame.QUIT))

    with pytest.raises(WindowClosed):
        window.poll()


def test_poll_draws_newest_frame(window):
    window.show(Image.new("1", FRAME, 1))
    window.show(Image.new("1", FRAME, 0))

    window.poll()

    surface = pygame.display.get_surface()
    assert surface.get_size() == SIZE
    assert surface.get_at((0, 0))[:3] == (0, 0, 0)
    assert surface.get_at((479, 383))[:3] == (0, 0, 0)


def test_poll_without_new_frame_keeps_screen(window):
    window.show(Image.new("1", FRAME, 0))
    window.poll()
    pygame.display.get_surface().fill((255, 0, 0))

    window.poll()

    assert pygame.display.get_surface().get_at((0, 0))[:3] == (255, 0, 0)


def test_scale_sets_the_window_size():
    window = Window(2)
    assert pygame.display.get_surface().get_size() == (320, 256)
    window.close()
