"""Lock the Weili BB (IMU) payload layout to the vendor manual.

The manual's example frame (wireless edition p.5; wired format verified
on-device to be identical) pins the offsets: payload bytes 1-2 are
reserved, 3-8 gyro, 9-14 accel. Reading from payload byte 1 — the old
bug — made gyro_x a reserved constant and shifted every axis by one
frame index, so this test decodes the manual frame directly.
"""

import numpy as np

from embodied_brain_collect.recorders.emg.weili_emg_recorder import (
    ACC_SCALE, GYRO_SCALE, _decode_imu)

# D2 D2 D2 | BB | SN=0x8C | 02 68 (reserved, non-zero on purpose)
# | 0001 FFFD 0002 (gyro) | CC18 F65D 2507 (accel) | 10 B padding
MANUAL_BB = bytes.fromhex(
    "D2D2D2BB8C0268"
    "0001FFFD0002"
    "CC18F65D2507"
    + "00" * 10)


def test_manual_example_frame():
    assert len(MANUAL_BB) == 29
    gyro, accel = _decode_imu(MANUAL_BB[5:])
    assert np.allclose(gyro, np.array([1, -3, 2]) * GYRO_SCALE)
    assert np.allclose(accel,
                       np.array([-13288, -2467, 9479]) * ACC_SCALE)
    assert abs(np.linalg.norm(accel) - 9.87) < 0.01


def test_reserved_bytes_are_skipped():
    # 同一帧把保留字节改成全 0,解码结果必须完全不变
    zeroed = MANUAL_BB[:6] + b"\x00\x00" + MANUAL_BB[8:]
    gyro, accel = _decode_imu(zeroed[5:])
    assert np.allclose(gyro, np.array([1, -3, 2]) * GYRO_SCALE)
    assert np.allclose(accel,
                       np.array([-13288, -2467, 9479]) * ACC_SCALE)
