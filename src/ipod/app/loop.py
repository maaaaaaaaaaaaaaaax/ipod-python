import time
from collections.abc import Callable, Hashable, Iterable, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, cast

from PIL import Image

from ipod.app.pages import Page
from ipod.app.reducer import TRACK_LISTS, next_track, reduce
from ipod.app.render import draw
from ipod.app.state import VOLUME_STEPS, LibraryLike, State
from ipod.display.orchestrator import Orchestrator
from ipod.input.actions import Action
from ipod.input.base import Input
from ipod.player.playback import Player

if TYPE_CHECKING:
    from ipod.player.library import Track

TICK_S = 0.05
VOLUME_SHOWN_S = 2.0
PAGE_ACTIONS = (Action.UP, Action.DOWN, Action.SELECT, Action.NEXT)


class App:
    def __init__(
        self,
        library: LibraryLike,
        player: Player,
        orchestrator: Orchestrator,
        state: State | None = None,
        *,
        pages: Sequence[Page] = (),
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.library = library
        self.player = player
        self.orchestrator = orchestrator
        self.pages = {page.title: page for page in pages}
        self.state = replace(state or State(), pages=tuple(self.pages))
        self._clock = clock
        self._volume_until = 0.0
        player.set_volume(self.state.volume / VOLUME_STEPS)
        self.refresh()

    @property
    def page(self) -> Page | None:
        screen = self.state.stack[-1]
        return self.pages[screen.key] if screen.name == "page" else None

    def frame(self) -> Image.Image:
        return draw(self.state, self.library, pages=self.pages)

    def refresh(self) -> None:
        seconds = int(self.state.position_s)
        page = self.page
        key: Hashable = (
            replace(self.state, position_s=seconds),
            page.key() if page else None,
        )
        self.orchestrator.update(key, self.frame)

    def tick(self, actions: Iterable[Action]) -> None:
        self.state = replace(self.state, position_s=self.player.position())
        for action in actions:
            self.handle(action)
        if self.player.poll_track_ended():
            self.track_ended()
        if self.state.volume_shown and self._clock() >= self._volume_until:
            self.state = replace(self.state, volume_shown=False)
        self.refresh()

    def handle(self, action: Action) -> None:
        if (page := self.page) is not None and action in PAGE_ACTIONS:
            page.handle(action)
            return
        old = self.state
        screen = old.stack[-1].name
        self.state = reduce(old, action, self.library)
        if screen == "now_playing" and action in (Action.UP, Action.DOWN):
            self._volume_until = self._clock() + VOLUME_SHOWN_S
        if self.state == old:
            return
        match action:
            case Action.SELECT | Action.NEXT if screen in TRACK_LISTS:
                self.play()
            case Action.NEXT if screen == "now_playing":
                self.follow_next(old)
            case Action.UP | Action.DOWN if screen == "now_playing":
                self.player.set_volume(self.state.volume / VOLUME_STEPS)
            case Action.BACK if screen == "now_playing":
                self.player.previous()
                if not self.state.playing:
                    self.player.pause()
            case Action.PLAY_PAUSE if self.state.playing:
                self.player.resume()
            case Action.PLAY_PAUSE:
                self.player.pause()

    def track_ended(self) -> None:
        old = self.state
        self.state = next_track(old)
        self.follow_next(old)

    def follow_next(self, old: State) -> None:
        """Bring the player in line after next_track changed the state."""
        if self.state.index != old.index:
            self.player.next()
        else:
            self.play()
        if not self.state.playing:
            self.player.pause()

    def play(self) -> None:
        self.player.play(cast("Sequence[Track]", self.state.queue), self.state.index)


def run(
    app: App,
    *inputs: Input,
    interval_s: float = TICK_S,
    sleep: Callable[[float], object] = time.sleep,
) -> None:
    while True:
        app.tick([action for source in inputs for action in source.poll()])
        sleep(interval_s)
