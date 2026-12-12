from ipod.ui.covers import placeholder
from ipod.ui.screens import cover_flow

COVERS = [placeholder(f"album {i}") for i in range(7)]


def test_placeholder_is_stable_and_distinct():
    assert placeholder("album 0").tobytes() == COVERS[0].tobytes()
    assert len({cover.tobytes() for cover in COVERS}) == len(COVERS)


def test_cover_flow_middle(assert_snapshot):
    assert_snapshot(cover_flow(COVERS[2::-1], COVERS[3], COVERS[4:]), "cover_flow_middle")


def test_cover_flow_first(assert_snapshot):
    assert_snapshot(cover_flow((), COVERS[0], COVERS[1:4]), "cover_flow_first")


def test_cover_flow_last(assert_snapshot):
    assert_snapshot(cover_flow(COVERS[5:2:-1], COVERS[6], ()), "cover_flow_last")
