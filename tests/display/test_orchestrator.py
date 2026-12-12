from PIL import Image

from ipod.display.orchestrator import Orchestrator


class Screen:
    def __init__(self):
        self.frames = []

    def show(self, frame):
        self.frames.append(frame)


def frame(colour):
    return Image.new("1", (160, 128), colour)


def test_draws_only_when_the_key_changes():
    orchestrator = Orchestrator(Screen())
    drawn = []

    def draw():
        drawn.append(True)
        return frame(1)

    for key in ("a", "a", "b"):
        orchestrator.update(key, draw)

    assert len(drawn) == 2


def test_shows_only_changed_pixels_on_every_display():
    first, second = Screen(), Screen()
    orchestrator = Orchestrator(first, second)

    orchestrator.update("a", lambda: frame(1))
    orchestrator.update("b", lambda: frame(1))
    orchestrator.update("c", lambda: frame(0))

    assert len(first.frames) == 2
    assert first.frames == second.frames
