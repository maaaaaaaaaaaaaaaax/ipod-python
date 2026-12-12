import os

import pytest

from ipod.input.actions import Action
from ipod.input.keyboard import KeyboardInput, parse_keys


@pytest.fixture
def pipe():
    read_fd, write_fd = os.pipe()
    yield read_fd, write_fd
    os.close(read_fd)
    os.close(write_fd)


@pytest.mark.parametrize(
    ("keys", "action"),
    [
        ("\x1b[A", Action.UP),
        ("\x1bOA", Action.UP),
        ("\x1b[B", Action.DOWN),
        ("\x1bOB", Action.DOWN),
        ("\x1b[C", Action.NEXT),
        ("\x1bOC", Action.NEXT),
        ("\r", Action.SELECT),
        ("\n", Action.SELECT),
        ("\x1b[D", Action.BACK),
        ("\x1bOD", Action.BACK),
        ("\x1b", Action.MENU),
        (" ", Action.PLAY_PAUSE),
    ],
)
def test_maps_each_control(keys, action):
    assert parse_keys(keys) == [action]


def test_burst_yields_every_key():
    assert parse_keys("\x1b[B\x1b[B \x1b[D") == [
        Action.DOWN,
        Action.DOWN,
        Action.PLAY_PAUSE,
        Action.BACK,
    ]


def test_unknown_keys_are_ignored():
    assert parse_keys("xq\x1b[Z\x1b[B") == [Action.DOWN]


def test_lone_escape_before_other_keys_is_menu():
    assert parse_keys("\x1b ") == [Action.MENU, Action.PLAY_PAUSE]


def test_action_has_exactly_seven_members():
    assert {a.name for a in Action} == {
        "UP",
        "DOWN",
        "SELECT",
        "NEXT",
        "BACK",
        "MENU",
        "PLAY_PAUSE",
    }


def test_poll_returns_nothing_without_waiting_when_no_key_is_pending(pipe):
    read_fd, _ = pipe
    assert KeyboardInput(read_fd).poll() == []


def test_poll_reads_whole_backlog_without_splitting_sequences(pipe):
    read_fd, write_fd = pipe
    os.write(write_fd, b"\x1b[B" * 30)
    assert KeyboardInput(read_fd).poll() == [Action.DOWN] * 30
