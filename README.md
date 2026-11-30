# HumanCOIN-Collect

<p align="center">
  <img src="assets/cover.jpg" alt="HumanCOIN: three measurement tiers, proxy signals and scene coverage" width="100%">
</p>

**The collection pipeline for the HumanCOIN dataset** — one workstation records the ego headband, multi-view RGB/depth cameras, eye tracking, EEG, EMG, MANUS gloves and VIVE Trackers on a shared clock, runs automatic QC, and packs the result into HumanCOIN's multi-frequency LeRobot format.

<p align="center">
  <a href="https://github.com/FlagOpen/HumanCOIN">Main repository</a> ·
  <a href="https://flagopen.github.io/HumanCOIN/">Project page</a> ·
  <a href="https://arxiv.org/abs/2611.26434">Technical report</a> ·
  <a href="https://flagopen.github.io/HumanCOIN-Doc/">Documentation</a> ·
  <a href="https://flagopen.github.io/HumanCOIN-DataManager/">Data portal</a> ·
  <a href="https://github.com/FlagOpen/HumanCOIN#community">Community</a>
</p>

> 中文版：[README_zh-CN.md](README_zh-CN.md)

<p align="center">
  <img src="assets/wecom-group.png" alt="HumanCOIN WeCom group QR code" width="150">
  <br>
  <sub>Questions? Ideas? Come join the group.</sub>
</p>

---

## What is HumanCOIN?

HumanCOIN is a **12,500-hour egocentric manipulation dataset** that records the signals behind the action — **gaze, surface EMG and EEG** — at three measurement depths, on one task ontology and one time base. The dataset, its format and its training interfaces are documented in the [main repository](https://github.com/FlagOpen/HumanCOIN) and the [documentation](https://flagopen.github.io/HumanCOIN-Doc/).

This repository is the **collection side** of that project. It does not download or read the released dataset; it owns the workstation, the recorders, the session clock, QC and the packing that produces the dataset. Data download and reading are handled by the `humancoin` package and the [data portal](https://flagopen.github.io/HumanCOIN-DataManager/).

| | |
|---|---|
| Role | Collection program for HumanCOIN |
| Input | ego headband, cameras, eye tracker, EEG, EMG, MANUS gloves, VIVE Trackers, markers |
| Output | one raw session per take (`npz` / `mp4` / `wav` + QC), then a multi-frequency LeRobot dataset |
| Host | one Windows or Linux workstation; one process per sensor; no daisy chain |

## Architecture

- **One launcher, one process per sensor.** Each device owns its SDK and its local clock; a slow device cannot block the others.
- **Two-phase startup.** The launcher opens every device, starts a pre-roll, and waits until every stream has produced data. Only then does it broadcast `commit`: pre-roll data is dropped and the session clock starts at zero.
- **Fail-fast.** A dead link, a stalled stream or an invalid tracker pose stops the take; the other recorders finish normally and save what they have.
- **QC and packing.** Every take gets `qc_report.json` and a self-contained `qc.html`; packing crops to the marker window and writes the multi-frequency LeRobot layout.

```mermaid
flowchart LR
  H["Headband / cameras"] --> L["launcher<br/>one process per sensor"]
  B["EEG / EMG"] --> L
  P["Gloves / trackers<br/>eye / marker"] --> L
  L --> D[("session directory<br/>npz / mp4 / wav + QC")]
```

The full design, station setup and operator workflow are in the [Collection chapter](https://flagopen.github.io/HumanCOIN-Doc/collection.html).

## Quick start

Requirements: Python 3.10+, `ffmpeg` with libx265, and the `third_party` bundle from the repository [Releases](https://github.com/FlagOpen/HumanCOIN-Collect/releases).

```bash
git clone https://github.com/FlagOpen/HumanCOIN-Collect.git
cd HumanCOIN-Collect

conda create -n collect python=3.10
conda activate collect
python -m pip install -r requirements.txt
python -m pip install -e .

# extract third_party.zip from Releases into the repository root
python -m pip install -e third_party/manus_glove

# generate the station configs once, then edit configs/recorders.yaml
cp -n configs/templates/*.yaml configs/

# open every enabled recorder and confirm data is flowing
python scripts/preflight.py

# record one drawing-mode session
python scripts/run_session_env.py --session-dir data/session-day

# on the packing machine: install the dataset package and pack the day
python -m pip install "humancoin>=0.1.1"
python scripts/pack_daily.py --date 2026-10-15
```

Use `python -m pip`, not bare `pip`: bare `pip` may point at the system interpreter and fail with `externally-managed-environment`.

The shortest path above assumes an already configured station. For hardware installation, vendor software (SteamVR/VIVE, Curry, Manus Core, Neon), per-site recorder settings and the operator flow, follow the [Installation](https://flagopen.github.io/HumanCOIN-Doc/collection-install.html), [Collection configuration](https://flagopen.github.io/HumanCOIN-Doc/collection-config.html) and [Collection workflow](https://flagopen.github.io/HumanCOIN-Doc/collection-workflow.html) pages.

## Supported modalities

| Modality | Recorder | Device examples |
|---|---|---|
| Ego headband | `net_ego_headband` | Ego Headband V1.5 (multi-view video + microphone, TCP) |
| Cameras | `opencv_camera` / `realsense_camera` / `depthai_camera` | USB UVC cameras, Intel RealSense D455f, OAK-D |
| Eye tracking | `neon_eye_async` | Pupil Labs Neon |
| EEG | `curry_eeg` / `brainco_eeg` / `intan_eeg` / `blackrock_eeg` | Neuroscan SynAmps2, BrainCo BCIGo, Intan, Blackrock |
| EMG | `weili_emg` | WAVELETECH WLEMGUV2A ×2 |
| Hand pose | `manus_hand_pose` | MANUS Metaglove Pro Haptics |
| Position | `openvr_position` | HTC VIVE Tracker 3.0 ×3 |
| Markers | `udp_marker` | ParallelBox TTL + UDP |

Each recorder has a `dummy` counterpart for running the full pipeline without hardware; optional SDKs are lazily imported, so a station only needs the SDKs for its own devices.

## Documentation

| I want to… | Read |
|---|---|
| Install the station and vendor software | [Installation](https://flagopen.github.io/HumanCOIN-Doc/collection-install.html) |
| Understand the hardware and native rates | [Hardware configuration](https://flagopen.github.io/HumanCOIN-Doc/collection.html) |
| Prepare OS, drivers, network and accounts | [Environment preparation](https://flagopen.github.io/HumanCOIN-Doc/collection-environment.html) |
| Configure recorders, displays and session defaults | [Collection configuration](https://flagopen.github.io/HumanCOIN-Doc/collection-config.html) |
| Run the drawing/task workflow and n/r/f/q | [Collection workflow](https://flagopen.github.io/HumanCOIN-Doc/collection-workflow.html) |
| Read QC and pack a dataset | [Quality check and packing](https://flagopen.github.io/HumanCOIN-Doc/collection-qc-packing.html) |
| Work with the released dataset | [On-disk format](https://flagopen.github.io/HumanCOIN-Doc/format.html), [Reading and alignment](https://flagopen.github.io/HumanCOIN-Doc/reading.html), [Using the data](https://flagopen.github.io/HumanCOIN-Doc/usage.html) |
| See version changes | [CHANGELOG.md](CHANGELOG.md) |

## Repository layout

```text
src/embodied_brain_collect/
  recorders/        # per-modality recorders (+ dummy; optional SDKs lazy-loaded)
  session/          # launcher, config loading, drawing environment
  checkers/         # composable QC
  stim/             # stimulus programs (base_stim, paradigm1, sync_test, ...)
  visualizers/      # self-contained qc.html
scripts/            # preflight, run_session_*, qc_*, pack_*
configs/templates/  # baseline station configs (site configs are not in git)
docs/               # hardware setup guides
tests/              # pytest + hardware GUI tests
third_party/        # vendored binaries, git-ignored Release attachment
data/               # recordings and packed datasets, git-ignored
```

## Tests

```bash
pytest tests/checkers tests/visualizers tests/packaging
pytest tests/test_recorder_errors.py
pytest tests/session
pytest tests/eeg
python -m tests.eye.test_neon_eye_async    # hardware GUI test
```

## Version and license

Current version **v1.5.3**; history in [CHANGELOG.md](CHANGELOG.md).

The collection program is released under the [Apache License 2.0](LICENSE). The HumanCOIN dataset is released under CC BY-NC 4.0; see the [main repository](https://github.com/FlagOpen/HumanCOIN) for the data license and citation.

## Community

Questions about hardware, configuration or a first frame that will not decode? Join the [HumanCOIN community](https://github.com/FlagOpen/HumanCOIN#community).
