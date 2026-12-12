from pathlib import Path

import pytest
from PIL import ImageChops

from ipod.app.loop import VOLUME_SHOWN_S, App, run
from ipod.app.pages import Page
from ipod.app.render import draw
from ipod.app.state import VOLUME_STEPS, State
from ipod.display.orchestrator import Orchestrator
from ipod.input.actions import Action
from ipod.player.fake import FakePlayer
from ipod.player.library import load_library
from ipod.ui.canvas import new_canvas

LIBRARY = load_library(Path(__file__).parents[2] / "music")
SONGS = LIBRARY.songs


class Screen:
    def __init__(self):
        self.frames = []

    def show(self, frame):
        self.frames.append(frame)


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class Counter(Page):
    title = "Counter"

    def __init__(self):
        self.actions = []

    def draw(self, playing):
        image = new_canvas()
        image.paste(0, (0, 0, len(self.actions) + 1, 1))
        return image

    def handle(self, action):
        self.actions.append(action)

    def key(self):
        return len(self.actions)


def make(pages=(), clock=None):
    player = FakePlayer()
    screen = Screen()
    app = App(
        LIBRARY, player, Orchestrator(screen), State(), pages=pages, clock=clock or FakeClock()
    )
    screen.frames.clear()
    return app, player, screen


def same(a, b):
    diff = ImageChops.difference(a.convert("L"), b.convert("L"))
    return a.size == b.size and diff.getbbox() is None


def open_songs(app):
    app.tick([Action.DOWN, Action.DOWN, Action.SELECT])


def test_startup_shows_home():
    screen = Screen()
    app = App(LIBRARY, FakePlayer(), Orchestrator(screen))

    assert len(screen.frames) == 1
    assert same(screen.frames[0], draw(app.state, LIBRARY))
    assert screen.frames[0].size == (160, 128)


@pytest.mark.parametrize("action", [Action.SELECT, Action.NEXT])
def test_select_track_plays_it(action):
    app, player, screen = make()
    open_songs(app)
    app.tick([Action.DOWN, action])

    assert player.current() == SONGS[1]
    assert app.state.stack[-1].name == "now_playing"
    assert same(screen.frames[-1], draw(app.state, LIBRARY))


def test_now_playing_from_home_does_not_restart_track():
    app, player, _ = make()
    open_songs(app)
    app.tick([Action.SELECT])
    player.advance(12)
    app.tick([Action.MENU, Action.MENU, Action.DOWN, Action.DOWN, Action.DOWN])

    app.tick([Action.SELECT])

    assert app.state.stack[-1].name == "now_playing"
    assert player.position() == 12.0


def test_play_pause_pauses_and_resumes():
    app, player, _ = make()
    open_songs(app)
    app.tick([Action.SELECT])

    app.tick([Action.PLAY_PAUSE])
    player.advance(5)
    assert player.position() == 0.0

    app.tick([Action.PLAY_PAUSE])
    player.advance(5)
    assert player.position() == 5.0


@pytest.mark.parametrize(("action", "index"), [(Action.BACK, 0), (Action.NEXT, 2)])
def test_skipping_on_now_playing(action, index):
    app, player, _ = make()
    open_songs(app)
    app.tick([Action.DOWN, Action.SELECT])
    app.tick([action])

    assert app.state.index == index
    assert player.current() == SONGS[index]


@pytest.mark.parametrize(("action", "index"), [(Action.BACK, 0), (Action.NEXT, 2)])
def test_skipping_while_paused_keeps_player_paused(action, index):
    app, player, _ = make()
    open_songs(app)
    app.tick([Action.DOWN, Action.SELECT])
    app.tick([Action.PLAY_PAUSE, action])

    player.advance(5)
    assert not app.state.playing
    assert player.current() == SONGS[index]
    assert player.position() == 0.0


def test_next_on_last_track_stops_rewound():
    app, player, _ = make()
    last = len(SONGS) - 1
    open_songs(app)
    app.tick([*[Action.DOWN] * last, Action.SELECT])
    player.advance(5)

    app.tick([Action.NEXT])
    player.advance(5)

    assert not app.state.playing
    assert player.current() == SONGS[last]
    assert player.position() == 0.0


def test_volume_reaches_the_player_and_the_bar_hides_again():
    clock = FakeClock()
    app, player, screen = make(clock=clock)
    open_songs(app)
    app.tick([Action.SELECT])

    app.tick([Action.DOWN, Action.DOWN])
    assert player.volume == (VOLUME_STEPS - 2) / VOLUME_STEPS
    assert app.state.volume_shown
    with_bar = screen.frames[-1]

    clock.now += VOLUME_SHOWN_S - 0.1
    app.tick([])
    assert app.state.volume_shown

    clock.now += 0.1
    app.tick([])
    assert not app.state.volume_shown
    assert not same(screen.frames[-1], with_bar)


def test_pressing_up_at_full_volume_still_shows_the_bar():
    app, player, _ = make()
    open_songs(app)
    app.tick([Action.SELECT])

    app.tick([Action.UP])

    assert app.state.volume_shown
    assert player.volume == 1.0


def test_nothing_new_shows_nothing():
    app, _, screen = make()

    app.tick([Action.UP, Action.BACK])

    assert screen.frames == []


def test_timeline_redraws_once_a_second():
    app, player, screen = make()
    open_songs(app)
    app.tick([Action.SELECT])
    screen.frames.clear()

    for _ in range(40):
        player.advance(0.1)
        app.tick([])

    assert app.state.position_s == pytest.approx(4.0)
    assert 2 <= len(screen.frames) <= 4


def test_track_end_moves_to_next_track():
    app, player, screen = make()
    open_songs(app)
    app.tick([Action.SELECT])
    screen.frames.clear()

    player.advance(SONGS[0].length_s)
    app.tick([])

    assert app.state.index == 1
    assert app.state.playing
    assert player.current() == SONGS[1]
    assert player.position() == 0.0
    assert len(screen.frames) == 1


def test_last_track_end_stops_rewound_and_play_restarts_it():
    app, player, _ = make()
    last = len(SONGS) - 1
    open_songs(app)
    app.tick([*[Action.DOWN] * last, Action.SELECT])

    player.advance(SONGS[last].length_s)
    app.tick([])
    assert app.state.index == last
    assert not app.state.playing
    assert player.current() == SONGS[last]

    app.tick([Action.PLAY_PAUSE])
    player.advance(3)
    assert player.position() == 3.0


def test_cover_flow_shows_nothing_new_while_the_covers_are_unchanged():
    app, player, screen = make()
    app.tick([Action.DOWN, Action.DOWN, Action.DOWN, Action.SELECT])
    app.tick([Action.SELECT, Action.SELECT])
    app.tick([Action.MENU, Action.MENU])
    screen.frames.clear()

    app.tick([Action.PLAY_PAUSE])
    player.advance(1000)
    app.tick([])
    assert app.state.stack[-1].name == "cover_flow"
    assert screen.frames == []

    app.tick([Action.DOWN])
    assert len(screen.frames) == 1


def test_select_track_in_album_plays_it():
    app, player, _ = make()
    app.tick([Action.DOWN, Action.DOWN, Action.DOWN, Action.SELECT])
    app.tick([Action.SELECT, Action.SELECT])

    assert player.current() == LIBRARY.albums[0].tracks[0]


def test_page_gets_a_home_row_and_its_actions():
    page = Counter()
    app, _, screen = make(pages=[page])

    app.tick([*[Action.DOWN] * 5, Action.SELECT])
    assert app.state.stack[-1].name == "page"
    assert same(screen.frames[-1], page.draw(None))

    app.tick([Action.UP, Action.NEXT, Action.SELECT])
    assert page.actions == [Action.UP, Action.NEXT, Action.SELECT]
    assert same(screen.frames[-1], page.draw(None))

    app.tick([Action.BACK])
    assert app.state.stack[-1].name == "home"


def test_home_scrolls_with_many_pages():
    pages = [type(f"Page{i}", (Counter,), {"title": f"Page {i}"})() for i in range(3)]
    app, _, _ = make(pages=pages)

    app.tick([Action.DOWN] * 7)

    assert app.state.selected == 7
    assert app.state.top == 2
    assert not same(draw(app.state, LIBRARY), draw(State(pages=app.state.pages), LIBRARY))


def test_run_merges_inputs():
    app, _, _ = make()

    class Once:
        def __init__(self, polls):
            self.polls = iter(polls)

        def poll(self):
            return next(self.polls)

    sleeps = []
    with pytest.raises(StopIteration):
        run(app, Once([[Action.DOWN], []]), Once([[Action.DOWN], []]), sleep=sleeps.append)

    assert app.state.selected == 2
    assert len(sleeps) == 2
