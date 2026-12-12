import pytest

from ipod.__main__ import MUSIC_DIR, parse_args


def test_defaults_to_the_example_music():
    args = parse_args([])

    assert args.music == MUSIC_DIR
    assert args.music.is_dir()
    assert not args.fullscreen


@pytest.mark.parametrize("argv", [["--music", "no-such-folder"], ["--scale", "0"]])
def test_rejects_bad_arguments(argv):
    with pytest.raises(SystemExit):
        parse_args(argv)
