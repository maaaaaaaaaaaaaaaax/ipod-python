import dataclasses
from pathlib import Path

import pytest

from ipod.app.reducer import VISIBLE_ROWS, next_track, reduce, rows
from ipod.app.state import VOLUME_STEPS, Screen, State
from ipod.input.actions import Action
from ipod.player.library import Library, Playlist, Track, group_albums


def track(title, artist="Band"):
    return Track(path=Path(f"{title}.mp3"), title=title, artist=artist, album="", length_s=60.0)


SONGS = tuple(track(f"Song {i}", "Solo" if i == 0 else "Band") for i in range(8))
LIBRARY = Library(
    songs=SONGS,
    artists={"Band": SONGS[1:], "Solo": SONGS[:1]},
    playlists=(Playlist("mix", (SONGS[2], SONGS[5])), Playlist("empty", ())),
)
EMPTY = Library(songs=(), artists={}, playlists=())


def at(*screens, **fields):
    return State(stack=(Screen("home"), *screens), **fields)


def run(state, *actions, library=LIBRARY):
    for action in actions:
        state = reduce(state, action, library)
    return state


def playing(index=3, **fields):
    return at(
        Screen("songs"), Screen("now_playing"), queue=SONGS, index=index, playing=True, **fields
    )


def test_default_state_is_home_with_nothing_playing():
    state = State()

    assert state.stack == (Screen("home"),)
    assert state.selected == 0
    assert state.top == 0
    assert state.now_playing is None
    assert not state.playing
    assert state.position_s == 0.0


def test_state_is_frozen():
    with pytest.raises(dataclasses.FrozenInstanceError):
        State().playing = True  # ty: ignore[invalid-assignment]


def test_selected_and_now_playing_come_from_stack_and_queue():
    state = State(stack=(Screen("songs", selected=4, top=2),), queue=SONGS, index=1)

    assert state.selected == 4
    assert state.top == 2
    assert state.now_playing == SONGS[1]


def test_menu_rows_match_designs():
    assert rows(State(), LIBRARY) == ("Playlists", "Artists", "Songs", "Cover Flow", "Settings")
    assert rows(at(Screen("settings")), LIBRARY) == ("About",)


def test_library_rows():
    assert rows(at(Screen("songs")), LIBRARY) == tuple(song.title for song in SONGS)
    assert rows(at(Screen("playlists")), LIBRARY) == ("mix", "empty")
    assert rows(at(Screen("playlist", "mix")), LIBRARY) == ("Song 2", "Song 5")
    assert rows(at(Screen("artists")), LIBRARY) == ("Band", "Solo")
    assert rows(at(Screen("artist", "Solo")), LIBRARY) == ("Song 0",)


@pytest.mark.parametrize("name", ["about", "now_playing"])
def test_screens_without_rows(name):
    assert rows(at(Screen(name)), LIBRARY) == ()


def test_down_and_up_move_selection():
    state = run(State(), Action.DOWN, Action.DOWN, Action.UP)

    assert state.selected == 1


def test_selection_is_clamped():
    assert run(State(), Action.UP).selected == 0
    assert run(State(), *[Action.DOWN] * 10).selected == 4


def test_window_scrolls_down_to_keep_selection_visible():
    state = run(at(Screen("songs")), *[Action.DOWN] * 7)

    assert state.selected == 7
    assert state.top == 7 - (VISIBLE_ROWS - 1)


def test_window_scrolls_up_only_past_its_top():
    state = run(at(Screen("songs")), *[Action.DOWN] * 7, *[Action.UP] * 2)
    assert (state.selected, state.top) == (5, 2)

    state = run(state, *[Action.UP] * 4)
    assert (state.selected, state.top) == (1, 1)


@pytest.mark.parametrize("action", [Action.UP, Action.DOWN, Action.SELECT])
def test_empty_list_ignores_moves_and_select(action):
    state = at(Screen("songs"))

    assert reduce(state, action, EMPTY) == state


@pytest.mark.parametrize(
    ("row", "target"),
    [(0, "playlists"), (1, "artists"), (2, "songs"), (3, "cover_flow"), (4, "settings")],
)
def test_select_on_home_opens_list(row, target):
    state = run(State(stack=(Screen("home", selected=row),)), Action.SELECT)

    assert state.stack[-1] == Screen(target)
    assert state.stack[0].selected == row


def test_select_on_playlists_opens_playlist():
    state = run(at(Screen("playlists")), Action.SELECT)

    assert state.stack[-1] == Screen("playlist", "mix")


def test_select_on_artists_opens_artist():
    state = run(at(Screen("artists", selected=1)), Action.SELECT)

    assert state.stack[-1] == Screen("artist", "Solo")


def test_select_on_settings_opens_about():
    state = run(at(Screen("settings")), Action.SELECT)

    assert state.stack[-1] == Screen("about")


@pytest.mark.parametrize(
    ("screen", "queue", "index"),
    [
        (Screen("songs", selected=4), SONGS, 4),
        (Screen("playlist", "mix", selected=1), (SONGS[2], SONGS[5]), 1),
        (Screen("artist", "Band", selected=2), SONGS[1:], 2),
    ],
)
def test_select_on_track_starts_queue_and_opens_now_playing(screen, queue, index):
    state = run(at(screen, position_s=12.0), Action.SELECT)

    assert state.stack[-1] == Screen("now_playing")
    assert state.stack[-2] == screen
    assert state.queue == queue
    assert state.index == index
    assert state.playing
    assert state.position_s == 0.0


@pytest.mark.parametrize("action", [Action.BACK, Action.MENU])
def test_back_and_menu_pop_list(action):
    state = reduce(at(Screen("songs", selected=7, top=2)), action, LIBRARY)

    assert state.stack == (Screen("home"),)


def test_back_restores_parent_selection():
    state = run(State(), Action.DOWN, Action.DOWN, Action.SELECT, Action.DOWN, Action.BACK)

    assert state.stack == (Screen("home", selected=2),)
    assert state.selected == 2


@pytest.mark.parametrize("action", [Action.BACK, Action.MENU])
def test_back_and_menu_on_home_do_nothing(action):
    assert reduce(State(), action, LIBRARY) == State()


@pytest.mark.parametrize("name", ["about", "playlist", "artist"])
@pytest.mark.parametrize("action", [Action.BACK, Action.MENU])
def test_back_and_menu_pop_from_any_menu(name, action):
    state = at(Screen("settings"), Screen(name, "mix"))

    assert reduce(state, action, LIBRARY).stack == (Screen("home"), Screen("settings"))


def test_back_on_now_playing_goes_to_previous_track():
    state = run(playing(index=3, position_s=30.0), Action.BACK)

    assert state.index == 2
    assert state.position_s == 0.0
    assert state.stack[-1] == Screen("now_playing")
    assert state.playing


def test_back_on_first_track_restarts_it():
    state = run(playing(index=0, position_s=30.0), Action.BACK)

    assert state.index == 0
    assert state.position_s == 0.0


def test_back_on_now_playing_keeps_paused():
    state = run(dataclasses.replace(playing(), playing=False), Action.BACK)

    assert not state.playing


def test_menu_on_now_playing_goes_back_to_list():
    state = run(playing(), Action.MENU)

    assert state.stack == (Screen("home"), Screen("songs"))
    assert state.now_playing == SONGS[3]
    assert state.playing


@pytest.mark.parametrize(
    ("name", "action"),
    [
        ("now_playing", Action.SELECT),
        ("about", Action.UP),
        ("about", Action.DOWN),
        ("about", Action.SELECT),
        ("about", Action.NEXT),
    ],
)
def test_actions_that_do_nothing(name, action):
    state = dataclasses.replace(playing(), stack=(Screen("home"), Screen(name)))

    assert reduce(state, action, LIBRARY) == state


def test_play_pause_toggles():
    paused = run(playing(), Action.PLAY_PAUSE)
    assert not paused.playing

    assert run(paused, Action.PLAY_PAUSE).playing


def test_play_pause_without_queue_does_nothing():
    assert reduce(State(), Action.PLAY_PAUSE, LIBRARY) == State()


def test_reduce_does_not_change_input_state():
    state = playing()
    before = dataclasses.replace(state)

    run(state, *Action)

    assert state == before


SCREENS = [
    Screen("home"),
    Screen("songs"),
    Screen("playlists"),
    Screen("playlist", "mix"),
    Screen("artists"),
    Screen("artist", "Band"),
    Screen("settings"),
    Screen("about"),
    Screen("now_playing"),
]


@pytest.mark.parametrize("screen", SCREENS, ids=lambda screen: screen.name)
@pytest.mark.parametrize("action", list(Action), ids=lambda action: action.name)
def test_every_action_on_every_screen(screen, action):
    stack = (screen,) if screen.name == "home" else (Screen("home"), screen)
    state = State(stack=stack, queue=SONGS, index=2, playing=True)

    result = reduce(state, action, LIBRARY)

    assert isinstance(result, State)
    assert result.stack
    assert result.stack[0].name == "home"
    assert 0 <= result.selected < max(1, len(rows(result, LIBRARY)))
    assert result.top <= result.selected < result.top + VISIBLE_ROWS


@pytest.mark.parametrize("screen", SCREENS, ids=lambda screen: screen.name)
def test_play_pause_toggles_on_every_screen(screen):
    stack = (screen,) if screen.name == "home" else (Screen("home"), screen)
    state = State(stack=stack, queue=SONGS, index=2, playing=True)

    paused = reduce(state, Action.PLAY_PAUSE, LIBRARY)

    assert not paused.playing
    assert paused.stack == state.stack
    assert reduce(paused, Action.PLAY_PAUSE, LIBRARY).playing


def test_next_track_moves_to_the_following_track():
    state = next_track(playing(index=3, position_s=60.0))

    assert state.index == 4
    assert state.position_s == 0.0
    assert state.playing


def test_next_track_on_last_track_stops_rewound():
    state = next_track(playing(index=len(SONGS) - 1, position_s=60.0))

    assert state.index == len(SONGS) - 1
    assert state.position_s == 0.0
    assert not state.playing


def test_home_offers_now_playing_only_with_a_queue():
    home = ("Playlists", "Artists", "Songs", "Cover Flow", "Settings")

    assert rows(State(), LIBRARY) == home
    assert rows(State(queue=SONGS), LIBRARY) == (*home, "Now Playing")


@pytest.mark.parametrize("is_playing", [True, False])
def test_now_playing_row_opens_without_changing_playback(is_playing):
    state = State(queue=SONGS, index=3, playing=is_playing, position_s=12.0)
    state = run(state, *[Action.DOWN] * 5)

    result = run(state, Action.SELECT)

    assert result == dataclasses.replace(state, stack=(*state.stack, Screen("now_playing")))
    assert run(result, Action.MENU) == state


ALBUMS = dataclasses.replace(LIBRARY, albums=group_albums(SONGS))


def test_cover_flow_moves_between_albums_and_stops_at_the_ends():
    state = at(Screen("cover_flow"))

    assert run(state, Action.UP, library=ALBUMS).selected == 0
    assert run(state, Action.DOWN, Action.DOWN, library=ALBUMS).selected == 1


def test_cover_flow_select_opens_album_and_a_track_plays_it():
    state = run(at(Screen("cover_flow", selected=1)), Action.SELECT, library=ALBUMS)

    assert state.stack[-1] == Screen("album", "1")
    assert rows(state, ALBUMS) == ("Song 0",)

    state = run(state, Action.SELECT, library=ALBUMS)

    assert state.stack[-1].name == "now_playing"
    assert state.queue == SONGS[:1]
    assert state.playing


@pytest.mark.parametrize("action", [Action.BACK, Action.MENU])
def test_back_and_menu_leave_cover_flow(action):
    assert run(at(Screen("cover_flow")), action, library=ALBUMS).stack == (Screen("home"),)


def test_cover_flow_without_albums_ignores_controls():
    state = at(Screen("cover_flow"))

    assert run(state, Action.UP, Action.DOWN, Action.SELECT, library=EMPTY) == state


def test_next_on_a_menu_opens_the_row():
    assert reduce(State(), Action.NEXT, LIBRARY) == reduce(State(), Action.SELECT, LIBRARY)


def test_volume_stays_in_range():
    state = State(stack=(Screen("home"), Screen("now_playing")))

    louder = reduce(state, Action.UP, LIBRARY)
    for _ in range(VOLUME_STEPS + 3):
        state = reduce(state, Action.DOWN, LIBRARY)

    assert louder.volume == VOLUME_STEPS
    assert state.volume == 0
    assert state.volume_shown


def test_leaving_now_playing_hides_the_volume_bar():
    state = State(stack=(Screen("home"), Screen("now_playing")), volume_shown=True)

    assert not reduce(state, Action.MENU, LIBRARY).volume_shown


def test_pages_are_home_rows_before_now_playing():
    state = State(pages=("Clock",), queue=LIBRARY.songs)

    assert rows(state, LIBRARY)[-2:] == ("Clock", "Now Playing")
