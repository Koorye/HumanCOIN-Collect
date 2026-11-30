"""MANUS Quantum Metaglove recorder via manus_glove SDK."""

import time

import numpy as np

from .base_hand_pose_recorder import BaseHandPoseRecorder
from .hand_pose_recorder_config import HandPoseRecorderConfig


class ManusHandPoseRecorder(BaseHandPoseRecorder):
    """Real MANUS Quantum Metaglove / Metaglove Pro.

    Connects to Manus Core via the SDK and records per-hand ergonomics
    (40-ch finger joint angles) plus a 50-node skeleton (25 nodes/hand,
    left 0-24, right 25-49).
    """

    config: HandPoseRecorderConfig

    def __init__(self, config: HandPoseRecorderConfig):
        super().__init__(config)
        self._pub = None          # ManusDataPublisher
        self._glove_ids: list[int] = []
        self._glove_seen: set[int] = set()   # 出过数据的手套(断开判定基线)
        self._glove_sides: dict[int, str] = {}   # glove_id → Side 枚举值
        # 去重基线:SDK 只保留最后一帧快照,录制循环却以 1 kHz 轮询,
        # 不比对就会把同一帧重复写 5~10 次(旧数据实测 82% 连续帧完全相同)
        self._last_skel: tuple[np.ndarray, np.ndarray] | None = None
        self._last_ergo: np.ndarray | None = None
        self._last_emit_ts = 0.0

    def __setstate__(self, state: dict) -> None:
        super().__setstate__(state)
        # Windows spawn: the child re-imports this module but never runs
        # __init__ — it is rebuilt from the parent's pickled state alone.  If
        # the parent still holds a pre-upgrade module (e.g. a session runner
        # that was already open when the code was pulled), that state has no
        # de-dup baselines and the first _poll() crashes.  Guarantee them so a
        # parent/child version skew cannot break recording.
        self.__dict__.setdefault("_pub", None)
        self.__dict__.setdefault("_glove_ids", [])
        self.__dict__.setdefault("_glove_seen", set())
        self.__dict__.setdefault("_glove_sides", {})
        self.__dict__.setdefault("_last_skel", None)
        self.__dict__.setdefault("_last_ergo", None)
        self.__dict__.setdefault("_last_emit_ts", 0.0)

    # ---- lifecycle ----------------------------------------------------------

    def _open(self) -> bool:
        from manus_glove import ManusDataPublisher, HandMotion

        hm = getattr(HandMotion, self.config.hand_motion, HandMotion.NoMotion)
        kwargs = dict(
            hand_motion=hm,
            debug=False,
        )
        if self.config.lib_path:
            kwargs["lib_path"] = self.config.lib_path
        if self.config.calibration_dir:
            kwargs["calibration_dir"] = self.config.calibration_dir
        if self.config.left_calibration:
            kwargs["left_calibration_file"] = self.config.left_calibration
        if self.config.right_calibration:
            kwargs["right_calibration_file"] = self.config.right_calibration

        self._pub = ManusDataPublisher(**kwargs)
        self._pub.Initialize()
        self._log("[hand_pose:manus] SDK initialized, connecting to Manus Core ...")
        self._pub.Connect()

        # Wait for initial landscape
        t0 = time.time()
        while self._pub.GetLandscape() is None:
            if time.time() - t0 > 15:
                self._open_error = "timed out waiting for landscape (15 s)"
                self._log(f"[hand_pose:manus] open failed — {self._open_error}")
                return False
            time.sleep(0.1)

        # Both gloves must be paired before recording starts — the recorder
        # records a fixed two-hand layout and does not track devices that
        # connect/disconnect later.
        self._log("[hand_pose:manus] waiting for BOTH gloves (2/2) ...")
        deadline = time.time() + float(self.config.open_timeout or 30.0)
        last_count = -1
        while len(self._glove_ids) < 2:
            if time.time() > deadline:
                self._open_error = (
                    f"only {len(self._glove_ids)}/2 gloves found after "
                    f"{self.config.open_timeout:g}s — pair both gloves in "
                    "Manus Core and retry")
                self._log(f"[hand_pose:manus] open failed — {self._open_error}")
                return False
            self._refresh_gloves()
            if len(self._glove_ids) != last_count:
                last_count = len(self._glove_ids)
                self._log(f"[hand_pose:manus] gloves detected: "
                          f"{last_count}/2 (ids={self._glove_ids})")
            time.sleep(0.5)

        self._pub.LoadCalibrationFiles()
        self._log(f"[hand_pose:manus] both gloves connected: "
                  f"ids={self._glove_ids}")
        # 骨骼列序固定为 left 0-24 / right 25-49(打包端按 50 节点切);
        # 把布局写进 npz 常量字段,后处理不必再靠猜。
        self._static.update({
            "skeleton_sides": np.asarray(["Left", "Right"], dtype=np.str_),
            "skeleton_nodes_per_hand": np.asarray(
                _NODES_PER_HAND, dtype=np.int32),
        })
        # 不读首帧:手套是否真的在出数据由 launcher 的确认阶段判断
        return True

    def _poll(self, ts) -> None:
        if self._pub is None:
            return

        # One combined frame per emitted sample: left hand fills ergo 0-19 and
        # skeleton nodes 0-24, right hand fills 20-39 / 25-49.  Appending one
        # row per glove would interleave left/right rows and make per-channel
        # time series sawtooth between value and zero.
        # The glove list is fixed at open time (both gloves required).
        ergo_flat = np.zeros(40, dtype=np.float32)
        have_ergo = False
        # Skeleton is laid out by side, not by the order GetLandscape() happens
        # to enumerate the gloves in: left 0-24, right 25-49.  Without this the
        # halves flip between sessions whenever the dongle reports right first.
        skel_pos = np.full((2, _NODES_PER_HAND, 3), np.nan, dtype=np.float32)
        skel_rot = np.full((2, _NODES_PER_HAND, 4), np.nan, dtype=np.float32)
        have_skel = [False, False]
        halves: set[int] = set()

        for gid in self._glove_ids:
            data = self._pub.GetGloveData(gid)
            ergo = data.get("ergonomics") if data else None
            nodes = data.get("raw_nodes") if data else None
            if ergo or nodes:
                self._glove_seen.add(gid)
            elif gid in self._glove_seen:
                # 手套断开后 SDK 不抛错:dict 变空/None 还可能返回旧快照。
                # 出过数据的手套一旦停发就是断开 —— 原地抛错终止录制
                # (旧写法 continue,一只手套掉了录制毫无反应)
                raise RuntimeError(
                    f"Manus 手套 {gid} 停止出数据(GetGloveData → "
                    f"{'None' if data is None else '空'})— 可能已断开")
            if data is None:
                continue

            # ---- ergonomics (finger joint angles) ----
            if ergo:
                have_ergo = True
                # entry["type"] is side-agnostic (e.g. "ThumbMCPSpread"),
                # and the snapshot only holds this glove's own side — use
                # the glove side to place left at 0-19, right at 20-39.
                offset = _ERGO_SIDE_OFFSET.get(data.get("side", "Left"), 0)
                for entry in ergo:
                    idx = _ERGO_INDEX.get(entry["type"], -1)
                    if idx >= 0:
                        ergo_flat[offset + idx] = entry["value"]

            # ---- skeleton ----
            if nodes:
                side = data.get("side")
                half = _SKELETON_HALF.get(side)
                if half is None:
                    raise RuntimeError(
                        f"Manus 手套 {gid} 的 side={side!r} 不是 Left/Right "
                        "— 无法确定骨架左右半区")
                if half in halves:
                    raise RuntimeError(
                        f"两只手套都报告 {side} — 左右手识别错误,拒绝写入"
                        "左右错位的骨架")
                halves.add(half)
                if len(nodes) != _NODES_PER_HAND:
                    raise RuntimeError(
                        f"Manus 手套 {gid} 骨骼节点数 {len(nodes)},期望 "
                        f"{_NODES_PER_HAND}/手 — 节点布局变化,拒绝写入"
                        "错位数据")
                skel_pos[half] = np.asarray(
                    [n["position"] for n in nodes], dtype=np.float32)
                skel_rot[half] = np.asarray(
                    [n["rotation"] for n in nodes], dtype=np.float32)
                have_skel[half] = True

        pos_flat = skel_pos.reshape(-1, 3)      # (50, 3): 左 0-24,右 25-49
        rot_flat = skel_rot.reshape(-1, 4)
        has_skel = any(have_skel)

        # The SDK keeps its last snapshot until the next callback, while the
        # record loop polls at up to 1 kHz and the gloves publish at ~100 Hz.
        # Appending on every poll therefore writes the same frame 5-10 times
        # under fresh PC timestamps (real session: 927 Hz, 82% identical
        # frames).  Only a changed skeleton snapshot is a new frame; ergo is
        # published with it, so a row is emitted for that frame only.  While
        # the hand is still, a sample-and-hold keeps the native cadence
        # instead of leaving a hole in the timeline.
        skel_changed = self._last_skel is None or not (
            np.array_equal(pos_flat, self._last_skel[0], equal_nan=True)
            and np.array_equal(rot_flat, self._last_skel[1], equal_nan=True))
        ergo_changed = self._last_ergo is None or not np.array_equal(
            ergo_flat, self._last_ergo)
        if has_skel:
            emit = skel_changed
        elif have_ergo:                 # ergo without skeleton is not expected
            emit = ergo_changed
        else:
            emit = False
        emit = emit or ((has_skel or have_ergo)
                        and (ts - self._last_emit_ts) >= _SKELETON_HOLD_S)

        if emit:
            if have_ergo:
                self._acc("ergo_timestamps", ts)
                self._acc_arr("ergo_data", ergo_flat)
                self._last_ergo = ergo_flat.copy()
            if has_skel:
                self._acc("skeleton_timestamps", ts)
                self._acc_arr("skeleton_positions", pos_flat)
                self._acc_arr("skeleton_rotations", rot_flat)
                self._last_skel = (pos_flat.copy(), rot_flat.copy())
            self._last_emit_ts = ts

    def _reset_stream_state(self) -> None:
        """commit 丢弃预热段后,别把预热最后一帧当成"已记录"而跳过。"""
        self._last_skel = None
        self._last_ergo = None
        self._last_emit_ts = 0.0

    def _refresh_gloves(self) -> None:
        """Refresh glove list from landscape (handles late connections)."""
        landscape = self._pub.GetLandscape()
        if landscape is None:
            return
        gloves = landscape.get("gloves", [])
        new_ids = [g["id"] for g in gloves]

        # Log newly connected / disconnected gloves
        added = set(new_ids) - set(self._glove_ids)
        removed = set(self._glove_ids) - set(new_ids)
        for gid in added:
            side = next((g.get("side", "?") for g in gloves if g["id"] == gid), "?")
            bat = next((g.get("batteryPercentage", "?") for g in gloves if g["id"] == gid), "?")
            self._log(f"[hand_pose:manus] glove connected: id={gid} side={side} battery={bat}%")
            self._pub.LoadCalibrationFiles()
        for gid in removed:
            self._log(f"[hand_pose:manus] glove disconnected: id={gid}")

        self._glove_ids = new_ids
        self._glove_sides = {g["id"]: g.get("side", "?") for g in gloves}

    def _close(self) -> None:
        if self._pub is not None:
            self._pub.ShutDown()
            self._pub = None
            self._log("[hand_pose:manus] SDK shut down")


# MANUS raw skeleton: 25 nodes per hand.  The saved 50-node layout is
# side-pinned (left 0-24, right 25-49), matching pack_daily's reshape(-1,50,3).
_NODES_PER_HAND = 25
_SKELETON_HALF = {"Left": 0, "Right": 1}
# Static hand: keep one sample per this window so the timeline stays continuous
# even though every poll returns the same cached snapshot (gloves update ~100 Hz).
_SKELETON_HOLD_S = 0.01


# Map ErgonomicsDataType string (side-agnostic, as returned by
# GetGloveData) → base index within one hand's 20 channels.
_ERGO_INDEX = {
    "ThumbMCPSpread":  0,  "ThumbMCPStretch":  1,
    "ThumbPIPStretch": 2,  "ThumbDIPStretch":  3,
    "IndexSpread":     4,  "IndexMCPStretch":  5,
    "IndexPIPStretch": 6,  "IndexDIPStretch":  7,
    "MiddleSpread":    8,  "MiddleMCPStretch": 9,
    "MiddlePIPStretch":10, "MiddleDIPStretch":11,
    "RingSpread":     12,  "RingMCPStretch":  13,
    "RingPIPStretch": 14,  "RingDIPStretch":  15,
    "PinkySpread":    16,  "PinkyMCPStretch": 17,
    "PinkyPIPStretch":18,  "PinkyDIPStretch": 19,
}
# Side → flat 40-ch offset (left hand occupies 0-19, right 20-39).
_ERGO_SIDE_OFFSET = {"Left": 0, "Right": 20}
