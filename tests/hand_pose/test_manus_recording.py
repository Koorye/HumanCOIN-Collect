"""MANUS recorder layout / de-duplication — no hardware needed.

The SDK hands out its last snapshot on every ``GetGloveData`` call.  The
record loop polls at up to 1 kHz while the gloves publish at ~100 Hz, so
without de-duplication the NPZ contains the same frame 5-10 times.  A real
session (2026-08-25) saved 17 860 skeleton frames in 19.3 s (927 Hz), of
which 82% were byte-identical to the previous one.
"""

import numpy as np
import pytest

from embodied_brain_collect.recorders.hand_pose import (
    HandPoseRecorderConfig,
    ManusHandPoseRecorder,
)


class _FakePub:
    def __init__(self, nodes_per_hand: int = 25):
        self.frame = 0
        self.nodes_per_hand = nodes_per_hand
        self.drop = False

    def GetGloveData(self, gid):
        if self.drop:
            return None
        side = "Left" if gid == 1 else "Right"
        base = 1.0 if side == "Left" else 2.0
        return {
            "side": side,
            "raw_nodes": [
                {"position": [base + self.frame * 0.01, 0.0, 0.0],
                 "rotation": [0.0, 0.0, 0.0, 1.0]}
                for _ in range(self.nodes_per_hand)
            ],
            "ergonomics": [
                {"type": "ThumbMCPSpread",
                 "value": (1.0 if side == "Left" else 2.0) + self.frame},
            ],
        }


def _make(tmp_path, glove_ids=(1, 2)) -> tuple[ManusHandPoseRecorder, _FakePub]:
    rec = ManusHandPoseRecorder(HandPoseRecorderConfig(
        session_dir=str(tmp_path / "hand_pose")))
    pub = _FakePub()
    rec._pub = pub
    rec._glove_ids = list(glove_ids)
    return rec, pub


def test_skeleton_layout_is_side_pinned(tmp_path):
    """Left is always nodes 0-24 and right 25-49, whatever GetLandscape's order."""
    for ids in ((1, 2), (2, 1)):
        rec, _ = _make(tmp_path, ids)
        rec._poll(100.0)
        pos = rec._arr_buf["skeleton_positions"][0]
        assert pos.shape == (50, 3)
        assert np.all(pos[:25, 0] == 1.0)    # left
        assert np.all(pos[25:, 0] == 2.0)    # right


def test_ergo_layout_matches_sides(tmp_path):
    rec, _ = _make(tmp_path, (2, 1))
    rec._poll(100.0)
    ergo = rec._arr_buf["ergo_data"][0]
    assert ergo.shape == (40,)
    assert ergo[0] == 1.0            # left ThumbMCPSpread
    assert ergo[20] == 2.0           # right ThumbMCPSpread


def test_cached_snapshot_is_not_recorded_twice(tmp_path):
    rec, pub = _make(tmp_path)
    for _ in range(5):           # same snapshot, 1 ms apart
        rec._poll(100.0)
        rec._poll(100.001)
    assert len(rec._arr_buf["skeleton_positions"]) == 1
    assert len(rec._arr_buf["skeleton_rotations"]) == 1
    assert len(rec._arr_buf["ergo_data"]) == 1
    assert len(rec._buf["skeleton_timestamps"]) == 1

    pub.frame = 1                # glove published a new frame
    rec._poll(100.010)
    assert len(rec._arr_buf["skeleton_positions"]) == 2
    assert len(rec._arr_buf["ergo_data"]) == 2


def test_still_hand_keeps_native_cadence(tmp_path):
    rec, _ = _make(tmp_path)
    rec._poll(100.000)
    rec._poll(100.005)           # same snapshot, inside the hold window
    assert len(rec._arr_buf["skeleton_positions"]) == 1
    rec._poll(100.011)           # hold elapsed → one sample-and-hold row
    assert len(rec._arr_buf["skeleton_positions"]) == 2


def test_reset_after_commit_does_not_skip_first_frame(tmp_path):
    rec, _ = _make(tmp_path)
    rec._poll(100.000)
    assert len(rec._arr_buf["skeleton_positions"]) == 1
    rec._reset_stream_state()    # commit drops the warm-up buffers
    rec._poll(100.001)           # same payload, but must be recorded
    assert len(rec._arr_buf["skeleton_positions"]) == 2


def test_unexpected_node_count_is_rejected(tmp_path):
    rec, pub = _make(tmp_path)
    pub.nodes_per_hand = 24
    with pytest.raises(RuntimeError, match="25"):
        rec._poll(100.0)


def test_duplicate_side_is_rejected(tmp_path):
    rec, pub = _make(tmp_path)
    pub.GetGloveData = lambda gid: {        # both gloves claim to be left
        "side": "Left",
        "raw_nodes": [{"position": [0, 0, 0], "rotation": [0, 0, 0, 1]}
                      for _ in range(25)],
        "ergonomics": [],
    }
    with pytest.raises(RuntimeError, match="左右手"):
        rec._poll(100.0)


def test_unknown_side_is_rejected(tmp_path):
    rec, pub = _make(tmp_path)
    pub.GetGloveData = lambda gid: {
        "side": "Center",
        "raw_nodes": [{"position": [0, 0, 0], "rotation": [0, 0, 0, 1]}
                      for _ in range(25)],
        "ergonomics": [],
    }
    with pytest.raises(RuntimeError, match="Center"):
        rec._poll(100.0)


def test_pre_upgrade_pickled_state_gets_dedup_baselines(tmp_path):
    """Windows spawn: a parent still holding the old module pickles a state
    without the new de-dup baselines; the child (new code) must not crash on
    its first poll."""
    rec, _ = _make(tmp_path)
    state = rec.__getstate__()
    for key in ("_pub", "_glove_ids", "_glove_seen", "_glove_sides",
                "_last_skel", "_last_ergo", "_last_emit_ts"):
        state.pop(key, None)

    child = ManusHandPoseRecorder.__new__(ManusHandPoseRecorder)
    child.__setstate__(state)
    assert child._last_skel is None
    assert child._last_ergo is None
    assert child._last_emit_ts == 0.0

    child._pub = _FakePub()
    child._glove_ids = [1, 2]
    child._poll(100.0)
    assert len(child._arr_buf["skeleton_positions"]) == 1
