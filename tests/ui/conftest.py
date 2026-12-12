import os
from collections.abc import Callable
from pathlib import Path

import pytest
from PIL import Image, ImageChops

SNAPSHOTS = Path(__file__).parent / "snapshots"


@pytest.fixture
def assert_snapshot() -> Callable[[Image.Image, str], None]:
    def check(image: Image.Image, name: str) -> None:
        path = SNAPSHOTS / f"{name}.png"
        if os.environ.get("UPDATE_SNAPSHOTS") == "1":
            image.save(path)
        assert path.exists(), f"missing snapshot {path.name}, run with UPDATE_SNAPSHOTS=1"
        with Image.open(path) as stored:
            expected = stored.convert("1")
        assert image.mode == "1"
        assert image.size == expected.size
        assert ImageChops.difference(image.convert("L"), expected.convert("L")).getbbox() is None

    return check
