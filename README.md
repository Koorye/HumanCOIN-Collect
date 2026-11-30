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
  <a href="#community">Community</a>
</p>

> 中文版：[README_zh-CN.md](README_zh-CN.md)

<p align="center">
  <img src="assets/wecom-group.png" alt="HumanCOIN WeCom group QR code" width="150">
  <br>
  <sub>Questions? Ideas? Come join the group.</sub>
</p>

---

## What is HumanCOIN?

HumanCOIN is a **12,500-hour egocentric manipulation dataset** that records the signals behind the action — **gaze, surface EMG and EEG** — at three measurement depths, on one task ontology and one time base.

Most egocentric datasets keep only observation–action pairs. A policy trained on them learns `π(a | o)` and folds the operator's intent into its weights; when it fails, the data cannot say whether the target was wrong, the grip force was misjudged, or an error signal was missed. HumanCOIN records the middle of that pathway. Every episode carries wearable proxies for intent:

- **Gaze** — where attention lands before the hand moves;
- **Surface EMG** — how the forearm loads grip force before contact;
- **Scalp EEG** — what the cortex prepares before the motor command.

These are measurements and estimates, not ground-truth intent. The controlled L3 subset measures gaze, pose and finger kinematics directly, giving the shallower tiers a reference to be scored against.

| Axis | Value |
|------|-------|
| Scale | 12,500 hours · ~1.35 B master frames at 30 fps · 6 collection sites |
| Scenes | 38 classes in 5 zones + 1 residual |
| Tasks | 99 task verbs + 46 motion verbs |
| Objects | 635 annotated classes; 839 measured instances |
| Signals | Multi-view RGB, metric depth and point clouds, 6-DoF pose, hand kinematics, gaze, sEMG, EEG, IMU, microphone |
| Format | LeRobot-style: one Parquet per stream, a master index, MP4 video and WAV audio |
| License | Data CC BY-NC 4.0; code Apache-2.0 (see main repository) |

### Three tiers

| Tier | Hours | Added signal | Views | Setting |
|------|-------|--------------|-------|---------|
| **L1 · Attention** | 10,000 | Gaze estimated from headband video | 2–6 head cameras, depth, pose | Open, unscripted |
| **L2 · Exertion** | 2,000 | Bilateral sEMG, 8 channels per arm at 2 kHz | 4-camera headband, 2 wrist views | Open, task sheets |
| **L3 · Cognition** | 500 | EEG, 128 channels at 1 kHz (controlled) or 32/8 at 250 Hz (open) | 4 head + 2 wrist + eye + third-person | ≈350 h controlled + ≈150 h open |

## Links

| Resource | Link |
|----------|------|
| Dataset repository | [FlagOpen/HumanCOIN](https://github.com/FlagOpen/HumanCOIN) |
| Dataset Chinese README | [HumanCOIN README_zh-CN.md](https://github.com/FlagOpen/HumanCOIN/blob/main/README_zh-CN.md) |
| This repository (Chinese) | [README_zh-CN.md](README_zh-CN.md) |
| Project page | [flagopen.github.io/HumanCOIN](https://flagopen.github.io/HumanCOIN/) |
| Technical report | [arXiv:2611.26434](https://arxiv.org/abs/2611.26434) |
| Documentation (English) | [HumanCOIN-Doc](https://flagopen.github.io/HumanCOIN-Doc/) |
| Documentation (Chinese) | [HumanCOIN-Doc/zh](https://flagopen.github.io/HumanCOIN-Doc/zh/) |
| Data portal | [HumanCOIN-DataManager](https://flagopen.github.io/HumanCOIN-DataManager/) |
| Reader package | `pip install -U "humancoin>=0.1.1"` |
| Citation | [Main repository citation](https://github.com/FlagOpen/HumanCOIN#citation) |
| Community | [Main repository community](https://github.com/FlagOpen/HumanCOIN#community) |

> **Data download and reading are not in this repository.** Use the data portal to download repositories and the `humancoin` package to read them; this repository is the collection side that produces the data.

## What is this repository?

This repository is HumanCOIN's **collection program** (a multi-modal embodied data collection framework): it wires the devices on a HumanCOIN collection station into one process orchestrator, clock and on-disk contract, runs automatic QC after each take, and packs the result into a multi-frequency LeRobot dataset.

```
Preflight hardware → check cameras → draw queue (drawings/tasks) → record + QC per item → keep/retry → batch pack
   ↑                                                            ↓
   └──────────────  one command: python scripts/run_session_env.py ────┘
```

It covers these parts of the HumanCOIN collection flow:

- **Device integration**: ego headband, USB/RealSense cameras, Pupil Neon eye tracking, Curry/BrainCo/Intan/Blackrock EEG, WAVELETECH EMG, MANUS gloves, VIVE Trackers, UDP markers, etc. — all lazily imported and runnable with dummy recorders;
- **Unified recording**: one child process per sensor plus a two-phase startup; the session starts only after every device has produced its first data;
- **Failure protection**: if any device drops or stalls mid-session, the launcher stops the take immediately and the other modalities still save normally;
- **QC and packing**: automatic quality checks produce a self-contained HTML report; the take is packed into the multi-frequency LeRobot dataset used by HumanCOIN.

> The dataset tiers, scene/task ontology, annotations, format specification and training interface are defined by the [HumanCOIN main repository](https://github.com/FlagOpen/HumanCOIN) and the [documentation](https://flagopen.github.io/HumanCOIN-Doc/).

---

# Collection Program

> For deployment and operation on the collection side: hardware, installation, configuration, startup, QC, packing and troubleshooting. Full history in [CHANGELOG.md](CHANGELOG.md).

## Contents

- [Overview](#overview)
- [Hardware](#hardware)
- [Installation](#installation)
  - [First deployment: generate site configs from templates](#5-first-deployment-generate-site-configs-from-templates)
- [How it works: two-phase startup](#how-it-works-two-phase-startup)
- [Failure protection during recording (v1.5.0)](#failure-protection-during-recording-v150)
- [Collection modes: drawing mode / task-list mode](#collection-modes-drawing-mode--task-list-mode)
- [Operator guide](#operator-guide)
  - [1. Before collection](#1-before-collection)
  - [2. Record one item at a time](#2-record-one-item-at-a-time)
  - [3. Place and confirm the drawing (drawing mode only)](#3-place-and-confirm-the-drawing-drawing-mode-only)
  - [4. Keep / retry / quit](#4-keep--retry--quit)
  - [5. Packing data](#5-packing-data)
  - [6. Drawing ledger](#6-drawing-ledger)
- [Configuration](#configuration)
- [Packing details (mf-lerobot)](#packing-details-mf-lerobot)
- [Automatic QC](#automatic-qc)
- [Scripts](#scripts)
- [Directory structure](#directory-structure)
- [Data format and timestamps](#data-format-and-timestamps)
- [Stim programs](#stim-programs)
- [Tests](#tests)
- [FAQ](#faq)
- [Version](#version)
- [Community](#community)

---

## Overview

```mermaid
flowchart LR
    subgraph CFG["configs/ (site configs, copied from templates)"]
        Y1["recorders.yaml<br/>devices + parameters"]
        Y2["session.yaml<br/>mode / stim"]
        Y4["environments/<br/>drawings + ledger"]
    end

    subgraph RUN["scripts/run_session_env.py (main control, drawing mode)"]
        Q["Queue: drawings / tasks"]
    end

    subgraph PROC["one child process per sensor"]
        H["ego_headband<br/>headband video + microphone"]
        C["cam_*<br/>cameras"]
        E["eeg / emg / eye<br/>gloves / position ..."]
        M["marker<br/>UDP listener"]
    end

    S["stim child process<br/>paradigm1 / sync_test"]

    Q -->|"launch() two-phase orchestration"| PROC
    Y1 --> PROC
    Y2 --> Q
    S -->|"UDP marker"| M
    PROC --> D[("session directory<br/>npz + mp4 + meta + QC")]
```

One launcher manages all sensors in parallel (one process per sensor); recording starts only after every device has produced its first data. Video is encoded frame-accurately with libx265. After each take, quality checks run automatically and produce a self-contained HTML report. At the end of a session, one command packs the day's data into an **mf-lerobot multi-frequency dataset** (one Parquet per sensor, aligned on read by time windows).

**Since v1.5.0, recording is protected end to end**: if any device drops or stalls mid-take, the launcher stops the take immediately and the other modalities still save normally — no more sessions recorded with a dead device (see [Failure protection during recording](#failure-protection-during-recording-v150)).

## Hardware

| Modality | Device | Recorder | Active config |
|---|---|---|---|
| Ego headband | Ego Headband V1.5 (multi-view video + microphone, TCP) | `net_ego_headband` | ✅ |
| Wrist cameras ×2 | USB cameras (OpenCV) | `opencv_camera` | ✅ |
| Third-person camera | Intel RealSense D455f | `opencv_camera` | ✅ |
| Eye tracking | Pupil Neon | `neon_eye_async` | ✅ |
| EEG | Compumedics Neuroscan SynAmps2 (Curry, TCP) | `curry_eeg` | ✅ |
| EMG ×2 | WAVELETECH 8-channel armband (CP210x serial) | `weili_emg` | ✅ |
| Hand pose | MANUS Metaglove Pro Haptics | `manus_hand_pose` | ✅ |
| Position tracking | HTC VIVE Tracker 3.0 (OpenVR) | `openvr_position` | ✅ |
| Markers | ParallelBox TTL + UDP | `udp_marker` | ✅ |
| Head camera | OAK-D (DepthAI) | `depthai_camera` | Optional (commented in template) |
| Physiological wristband | THU-PULSE (BLE; pressure/PPG/IMU/temperature/SpO2) | `wristband` | Optional (commented in template) |
| EEG alternatives | BrainCo BCIGo / Intan / Blackrock | `brainco_eeg` / `intan_eeg` / `blackrock_eeg` | Optional |

Every implementation has a `dummy` counterpart (run the full pipeline without hardware). Optional dependencies (openvr / depthai / pyrealsense2 / pupil_labs / pycbsdk / serial ...) are all **lazy-loaded**: install the SDK you need and its recorder works; nothing else is affected.

Hardware setup guides (docs/: identification/configuration → sanity checks):

- [docs/vive_tracker.md](docs/vive_tracker.md) — VIVE Tracker position tracking: SteamVR Null Driver headless setup, role assignment and pose verification
- [docs/opencv_camera.md](docs/opencv_camera.md) — USB cameras: idx mechanics and drift, `map_cameras.py` manual identification, yaml configuration
- [docs/realsense_camera.md](docs/realsense_camera.md) — RealSense D455f: serial binding, `map_realsense.py` manual identification, yaml configuration
- [docs/emg.md](docs/emg.md) — EMG armbands ×2: `map_emg.py` auto-detects each armband as it is plugged in, `check_emg.py` verifies left/right correspondence
- [docs/manus.md](docs/manus.md) — MANUS gloves: Manus Core calibration, saving `.mcal` into the SDK directory
- [docs/neon_eye.md](docs/neon_eye.md) — Pupil Neon eye tracking: phone Neon app, same subnet as the computer (prerequisite for mDNS discovery)

(To be added: EEG, ego headband)

## Installation

Requirements: Python ≥ 3.10; `ffmpeg` (with libx265 — used for video encoding and packing; on Windows collection machines use the bundled exe under `third_party`, see step 2).

### 1. Python environment

```bash
conda create -n collect python=3.10
conda activate collect
pip install -r requirements.txt
pip install -e .
```

> All command-line scripts bootstrap `sys.path` themselves; `python scripts/xxx.py` works directly.
> **Use `python -m pip`, not bare `pip`** — bare `pip` may point at the system Python (the `externally-managed-environment` error comes from this).

### 2. third_party (vendored binaries, not in git)

The repository does not contain closed-source SDKs or Windows binaries. Download the `third_party.zip` attachment from the GitHub **Releases** page and extract it into the **repository root** — make sure `third_party/` ends up next to `src/` and `scripts/`.

| Content | Purpose |
|---|---|
| `ffmpeg.exe` / `ffprobe.exe` | Video writing / packing / QC decoding on Windows collection machines (Linux uses the system PATH) |
| `MANUS_Core_3.1.1_SDK/` | MANUS glove SDK (Windows dll + Linux so) |
| `manus_glove/` | Glove data publisher package, editable install (next step) |

### 3. MANUS glove package

```bash
pip install -e third_party/manus_glove
```

### 4. Data packing (optional, packing machine only)

The packing machine also needs the `mf_lerobot` package from the sibling project [Multi-Frequency-LeRobot](https://github.com/Koorye/Multi-Frequency-LeRobot). Clone it **next to this repository** and install it editable:

```bash
git clone https://github.com/Koorye/Multi-Frequency-LeRobot.git ../Multi-Frequency-LeRobot
pip install -e ../Multi-Frequency-LeRobot
python -m pip install lerobot==0.3.3
```

### 5. First deployment: generate site configs from templates

**The repository only tracks `configs/templates/` (the baseline templates); each site's actual config is not in git.** This lets every machine keep its own device configuration without `git pull` conflicts, while protocol-level changes still arrive with the code.

```bash
# Copy all templates to site configs (one-time; existing files are not overwritten)
cp -n configs/templates/*.yaml configs/
```

Then edit `configs/*.yaml` for the site — **only the keys that differ from the template need changing**. Typical site differences:

| Key | Where | Notes |
|---|---|---|
| Camera index `idx` | `recorders.yaml` | USB enumeration order differs per machine; verify with `scripts/check_cameras.py` |
| EMG serial port `port` | `recorders.yaml` | e.g. `COM31`/`COM30` (Windows); empty = auto-detect |
| Headband address `host` | `recorders.yaml` | ego headband IP |
| Tracker serial binding `role_serial_map` | `recorders.yaml` | serial ↔ role for each tracker; see `scripts/check_vive.py` |
| Screen layout | `displays.yaml` | stimulus/assist screen resolution and fullscreen/window mode |
| Collector ID `collector_id` | `session.yaml` | written into the session meta and packing info |

```mermaid
flowchart TD
    A["git clone repository"] --> B["Python env + third_party + manus_glove"]
    B --> C["cp configs/templates/*.yaml configs/"]
    C --> D["Edit configs/*.yaml for the site<br/>camera idx / COM port / IP / serials / screens"]
    D --> E["python scripts/preflight.py<br/>preflight all 11 devices + disk-space gate"]
    E -->|all green| F["Start collecting"]
    E -->|red| D2["Follow the suggested fix, then re-run"] --> E
    G["Upstream update: git pull"] -.->|"when templates change"| H["diff configs/templates/xxx.yaml configs/xxx.yaml<br/>merge new keys/defaults by hand"] -.-> E
```

Two notes:

* **Upgrades never touch your configs automatically**: `git pull` updates `configs/templates/`, but your copied `configs/*.yaml` stays untouched (so it never conflicts). After an upgrade, run `diff configs/templates/recorders.yaml configs/recorders.yaml` and merge new keys/recommended values by hand — the template comments explain "why this value".
* **The drawing pool `configs/environments/` is not in git** (it is large and the ledger keeps growing on site). Copy it from an existing collection machine for a new site; afterwards the machine maintains it locally.

The environment variable `EMBODIED_BRAIN_COLLECT_CONFIGS` can point the whole config directory elsewhere (testing/multi-deployment).

## How it works: two-phase startup

"Opened successfully" does not prove "throughput is healthy". The launcher uses a two-phase startup to guarantee that **every stream is actually producing data** before the stimulus program starts:

```mermaid
sequenceDiagram
    participant L as launcher (main process)
    participant R as recorders (one child per sensor)
    participant S as stim child process
    L->>R: spawn in parallel, each _open() (connect + configure + UTC sync)
    R-->>L: ready (any failure → abort the whole session, record nothing)
    L->>R: start recording immediately (pre-roll)
    loop confirm each stream (30s watchdog)
        R-->>L: recording confirmed (buffer keeps growing)
    end
    Note over L,S: all ready ↓
    L->>S: start the stimulus program
    L->>R: commit broadcast — drop pre-roll data, session clock starts here
    Note over R,S: real collection ... (stim exits → graceful teardown + save)
    Note over R: any mid-session failure → notify launcher immediately (next section)
```

If any stream fails confirmation (e.g. a device connects but never streams), the whole session aborts, **pre-roll data is not saved**, and the stim program never starts — no bad data with a missing modality.

## Failure protection during recording (v1.5.0)

A successful start does not mean a healthy recording — USB drops, power loss and half-open TCP connections produce no explicit exception, and older versions would "finish silently" with a missing stream. v1.5.0 applies **"any dead stream = stop the take immediately"** everywhere:

```mermaid
flowchart TD
    subgraph DETECT["per-recorder self-checks (inside the record loop)"]
        D1["Frame/packet read failure<br/>camera cap.read empty frame, RealSense unplugged"]
        D2["Stream disconnect / bad header<br/>Curry / Intan / BrainCo EEG"]
        D3["Link silence watchdog link_timeout<br/>eye / emg / ego headband: a half-open TCP<br/>connection after power loss only shows as 'no bytes for N seconds'"]
        D4["Data stops<br/>MANUS glove stops after producing data, eye stream task exits early"]
        D5["Writer pipeline failure<br/>ffmpeg died / disk write failed"]
        D6["Invalid tracker pose<br/>require_all_valid: occlusion/dropout terminates immediately"]
    end
    DETECT --> X["recorder raises in place; valid data already recorded is saved in finally"]
    X --> L["launcher sees runtime_errors<br/>stops the take: other modalities finish normally, stim terminates"]
    L --> Q["skip automatic QC (QC on incomplete data is meaningless)"]
    Q --> N["go straight to n / r / f / q<br/>press r to retry; unattended auto_keep marks it failed"]
```

* **link_timeout (link silence watchdog)**: eye / EMG / ego headband can be configured with "if no bytes arrive for N seconds, the link is dead". It arms only after the first bytes (so slow startups are not misjudged); `0` disables it. On a half-open TCP/serial link, power loss produces no exception — only the silence duration exposes it.
* **require_all_valid (tracker watchdog)**: if any tracker reports an invalid pose (occlusion/dropout/lighthouse blocked) during recording, terminate immediately; the launcher's pre-roll phase (before commit) is exempt. QC has a matching `ValidAlways` check that re-verifies the saved data, so old data is still blocked from packing even if the watchdog was off or the session was recorded standalone.
* **Responsibility boundary**: recorders only "detect and raise"; the launcher decides to stop the take. One dead stream does not kill the others — they save normally in `finally`.

## Collection modes: drawing mode / task-list mode

The entry scripts are split by mode: `run_session_env.py` (drawings) and `run_session_tasks.py` (task list) — `run_session.py` forwards by `--mode` or `configs/session.yaml` for backward compatibility. Both choose the stimulus the same way (explicit CLI wins):

```mermaid
flowchart TD
    ST[Entry script starts] --> MODE{"env / tasks"}
    MODE -->|env drawing mode| E1[Scan scene directories<br/>shuffle uncollected drawings]
    MODE -->|tasks task-list mode| T1[configs/tasks.yaml<br/>sample the task library]
    E1 --> E2["Show the drawing fullscreen → place objects as drawn<br/>press s + Enter to confirm"]
    E2 --> E3["paradigm1 instruction screen shows<br/>the scene/task from config.yaml"]
    T1 --> T3[paradigm1 instruction screen shows<br/>the task name from the library]
    E3 --> REC["launcher records + automatic QC"]
    T3 --> REC
    REC --> KEEP{"n / r / f / q"}
    KEEP -->|"n keep"| OK["env mode: mark the drawing in the scene ledger<br/>it will not be sampled again"]
    KEEP -->|"r retry"| E2
    KEEP -->|"f fail and quit"| END[Session summary]
    KEEP -->|"q quit"| END[Session summary]
    OK --> MORE{"More in the queue?"}
    MORE -->|yes| E1
    MORE -->|no| END
```

| | `run_session_env.py` (drawing mode, default) | `run_session_tasks.py` (task-list mode) |
|---|---|---|
| Queue | **Uncollected** drawings in each scene directory | `configs/tasks.yaml` task library |
| Start gate | Fullscreen drawing → place → **s + Enter** | Enter in the console |
| Stim instruction screen | Scene/task from the scene directory's `config.yaml` | Task name from tasks.yaml |
| Success bookkeeping | Drawing written to that scene directory's `used.yaml` | meta records task_id/task_name |

`--stim` can be `paradigm1` (pick & place) or `sync_test` (clock synchronization test). **In drawing mode every stim shows the drawing's scene/task on screen.** Mode and stim can also be set in `configs/session.yaml` as run defaults.

## Operator guide

> This section is the operator's step-by-step manual. Data lands on the local machine under `data/<batch-root>/` (e.g. `data/session-day`, name it as you like), one `<date>-<time>` subdirectory per take; after the session, pack the whole batch root.
>
> There are two on-site documents, used together: [采集员操作说明.md](采集员操作说明.md) (how to do it) and [采集员检查规范.md](采集员检查规范.md) (how to check, what counts as acceptable, what to do when something is wrong; 📸 items must be photographed and sent to the collection group).

### 1. Before collection

```bash
conda activate collect

# Preflight all sensors: open each one and confirm data is flowing; failures come with per-device troubleshooting advice.
# Also checks free disk space (<50GB refuses to start, <100GB warns — a multi-sensor session uses ~1GB/min)
python scripts/preflight.py

# Camera check: open a window per camera, verify the picture and index
python scripts/check_cameras.py          # --list only lists devices, --idx 2 shows one camera

# EMG left/right check: live 8-channel waveforms for both hands;
# move the left/right hand (L/R) and compare visually; press Y when the mapping is correct
python scripts/check_emg.py              # --list only lists the left/right slot config

# VIVE tracker check: live position and trail for each tracker, verify left/right binding
python scripts/check_vive.py             # --list only lists currently connected trackers
```

Start collecting only when preflight is all green. If any device fails, unplug/restart it as prompted and re-run; do not record with a sick device.

### 2. Record one item at a time

```bash
# Drawing mode (default): queue from uncollected drawings under configs/environments
python scripts/run_session_env.py --session-dir data/session-day

# Task-list mode: queue from configs/tasks.yaml
python scripts/run_session_tasks.py --session-dir data/session-day

# RLHF video rating: subset from configs/videos/<task> (see that directory's README)
python scripts/run_session_video.py --subset 盖笔盖

# Choose the stimulus / fix the queue order / unattended
python scripts/run_session_env.py --session-dir data/session-day --stim paradigm1
python scripts/run_session_env.py --seed 42 --auto-keep
```

> The batch root name is yours (`session-day` above is just an example); use a different directory per batch so data never mixes.

After the queue is printed, **press Enter to start**. In drawing mode, for each item:

1. The program opens the **target placement drawing** fullscreen (scene name and drawing ID at the top).
2. **Place the objects as drawn** (match the drawing's positions on the table).
3. Press **s, then Enter** — the drawing closes and recording starts.
   (Other keys are ignored; closing the window without confirming cancels this item and records nothing.)
4. The stimulus program runs automatically; QC runs when it finishes.

Each take gets its own directory `{batch-root}/yyyy-MM-dd-HH-mm-ss/` (re-runs get a suffix; old data is never overwritten):

```
2026-09-14-15-33-14/
├── meta.yaml            # version / task / drawing / start time / recorder names
├── ego_headband/        # headband multi-view mp4 + microphone.wav + timestamp npz
├── cam_left_wrist/      # frames.mp4 + timestamp npz (same for every camera)
├── eye/  eeg/  emg_left/  emg_right/  hand_pose/  position/  marker/
├── qc_report.json       # QC report (data)
└── qc.html              # self-contained HTML report (open in a browser)
```

> If a device fails during recording (v1.5.0), the launcher stops the take early, prints which stream died, and skips QC so you can choose n/r/f/q — **press r to retry**; the partial data remains in the original directory for diagnosis.

### 3. Place and confirm the drawing (drawing mode only)

* The drawing is scaled to fit the screen; the scene and drawing ID are shown at the top.
* There is no time limit for placing — **after pressing s there is still an Enter confirmation**, so you can keep adjusting.
* Only `s + Enter` starts collection; **all other keys are ignored** (the footer says "invalid input").
* Closing the window accidentally = cancel this item: the directory is kept but **no data was recorded**, and the drawing is not consumed; just pick it again.

### 4. Keep / retry / quit

After each take (QC has already run), enter a letter + Enter to avoid accidental input:

| Input | Meaning | Drawing-mode bookkeeping |
|---|---|---|
| `n` | **Keep the data**, go to the next item | QC clean → the drawing is written to the ledger and never appears again; QC errors → not ledgered (it will be sampled again for a retake) |
| `r` | **Collection failed**, keep the directory, retake the same item immediately | ❌ not ledgered, the drawing stays in the pool |
| `q` | **Quit** this session (the current item is kept as success) | same as `n` |

The outcome is written to that take's `meta.yaml` `status` field (three-way composition: **QC ERROR → `error`, regardless of the key; QC clean and `r` → `failed`; QC clean and `n`/`q` → `success`; a session where a recorder died mid-take is also `failed` under unattended mode and never pretends to be a success**). It travels with the data directory so packing and summaries can tell whether a take is valid; **only `success` writes the drawing ledger**. When everything is done, a batch summary is printed (throughput, clean ratio, QC issue distribution) and written to `run_summary.json`.

### 5. Packing data

After collection, pack by date with one command: search for `<date>-*` session directories under `--source` (default `data/`; also supports one level of `data/<batch-root>/<date>-*` nesting), and write to `data/lerobot/<date>-<start>-<end>/` — the range comes from the **data time span of the sessions being packed** (HH-MM-SS; marker windows first, falling back to the directory-name time when no report exists). With `--out`, the dataset also gets one level: `<out>/<date>-<start>-<end>/`. The date can be omitted (default today):

```bash
python scripts/pack_daily.py                          # pack today
python scripts/pack_daily.py --date 2026-09-16        # pack a specific date

# Specify the batch root and output directory (dataset goes to <out>/<date>-start-end/)
python scripts/pack_daily.py --date 2026-09-16     --source data/session-batch1 --out data/lerobot/batch1

# Other options
python scripts/pack_daily.py --force            # overwrite an existing output
python scripts/pack_daily.py --full             # do not crop to the marker window
python scripts/pack_daily.py --max-episodes 2   # try packing the first 2 sessions
```

* Each session becomes one episode; by default it is cropped to the **RUN_START..RUN_END** marker window (`--full` keeps the whole recording).
* Packed content: video (`observation.images.*`), headband multi-view video + microphone audio, EEG, EMG+IMU, eye gaze+IMU, hand pose+skeleton, per-tracker pose (named by **role**), marker event codes, and EEG impedance gate results (`observation.eeg_impedance`, a single-row constant stream: per-channel mean Ω + pass rate/gate verdict, produced automatically by the Curry / BrainCo start gate; sessions with the gate disabled simply omit it without affecting packing) — **every sensor keeps its native rate** and is stored independently.
* Two derived policy-training features (58 dimensions: device pose ×3 + 40 hand joints): `observation.state` and `action`.
* `info.json` keeps the standard LeRobot fields (fps/feature table, etc.) — **all extra information** goes into `meta/collect_info.jsonl` (one flat record per episode): `collect_version` (collection program version), `hardware` (the actual slot → device display name for that session), `collector_id` and other operator-maintained keys (`configs/session.yaml` top level; `run_session --collector-id / --set` can override), `status` (success/failed), `task_name` (both modes), `scene` and `objects` (drawing mode: name/color/shape/dims from the drawing's `config.yaml`, cx/cy/ang from `placements.csv`; null in tasks mode).
* `meta/qc_reports.jsonl` attaches the source session's **QC report** per episode (`session`, `level`, `qc_report` with findings/streams details), so the QC verdict travels with the dataset.

Output (standard LeRobot layout + multi-frequency extension):

```
data/lerobot/2026-09-15-100029-100521/
├── meta/info.json          # fps, feature table (standard LeRobot fields)
├── meta/tasks.jsonl        # task list
├── meta/qc_reports.jsonl   # source QC report per episode
├── meta/collect_info.jsonl # all extra info per episode (version/hardware/collect info/outcome/scene/objects)
├── data/chunk-000/         # one parquet per feature (time-indexed)
│   ├── episode_000000/observation.state.parquet
│   ├── episode_000000/observation.wristband_ppg.parquet
│   └── ...
└── videos/chunk-000/observation.images.head_rgb/episode_000000.mp4
```

Read it:

```python
from mf_lerobot import MultiFrequencyLeRobotDataset
ds = MultiFrequencyLeRobotDataset(
    repo_id="2026-09-15-100029-100521",
    root="data/lerobot/2026-09-15-100029-100521")
item = ds[100]   # dict of all sensors aligned to the time window
item["observation.state"]   # (58,) concatenated state
item["action"]              # (58,) same source as state
```

### 6. Drawing ledger

Each scene directory's `used.yaml` is the single source of truth for "drawings already collected" in that directory:

```yaml
# configs/environments/餐桌_水果放盘子/used.yaml
used:
  0001_combo006_r1.png:
    session: data/<batch-root>/2026-09-15-10-00-00
    at: '2026-09-15 10:03:21'
```

* Sampling skips drawings in the ledger automatically; **delete an entry to put that drawing back into the pool**.
* Add a drawing: drop `NNNN_comboNNN_rN.png` into the matching scene directory; it enters the pool on the next start.
* Add a scene: create a new directory under `configs/environments/` (directory name = scene name) with a `config.yaml` (`task` + `scene.name`) and drawings.
* The ledger is **local runtime state, not in git**; copy the whole directory when you need to align collection progress across stations.

## Configuration

**The repository only tracks `configs/templates/` (baseline templates); each site's actual config is a same-named yaml under `configs/`, generated from the templates at deployment, not in git, and never conflicting.** All deployment parameters live in yaml, not code:

| Template | Content | Site differences |
|---|---|---|
| `recorders.yaml` | Every sensor slot: implementation (`kind`), display name (`name`, written to meta), all parameters. Comments explain "why this value" | **Large**: camera idx, COM port, headband IP, tracker serial binding, per-stream switches |
| `displays.yaml` | Per-screen display settings (fullscreen/window, resolution); stim/drawing/assist console all follow it | **Large**: number and wiring of screens per site |
| `session.yaml` | run_session defaults: `mode` (env/tasks), `stim`, plus collection info such as `collector_id` | Medium: collector ID, etc. |
| `stim.yaml` | MarkerSender transport parameters + per-stim parameters (fullscreen, duration, time compression) | Small |
| `assist_console.yaml` | Assist console (stim mirror + third-camera preview split screen) | Small: monitor index |
| `tasks.yaml` | Task library (task_id + Chinese name), read-only; task-list mode only | None (study-wide) |
| `markers.yaml` | Marker code table (codes / hand_cue_base / video_rate sections) | None (study-wide) |
| `checker.yaml` | QC thresholds per check (missing values use code defaults) | None (study-wide) |
| `meta.yaml` | Framework version and other metadata, copied into each session directory at collection time | None (released with the version) |

`name` in `recorders.yaml` is the device display name (e.g. "Intel RealSense D455f"); it is written to that session's `meta.yaml` `recorders` field:

```yaml
recorders:
  cam_third: Intel RealSense D455f
  emg_left: WLEMGUV2A
  ego_headband: Ego Headband V1.5
```

The environment variable `EMBODIED_BRAIN_COLLECT_CONFIGS` can point to another config directory (testing/multi-deployment).

## Packing details (mf-lerobot)

> There is also **single-session packing**: `scripts/pack_episode.py <session-dir>` packs one session into a standalone dataset. The entry script with `--pack-episode` (or session.yaml `pack_episode: true`) runs it automatically after each take if QC is clean and the operator keeps it (n/q); output mirrors the save path `data/lerobot/<batch-root>/<session-name>`.

Built on the sibling project `mf_lerobot` (Multi-Frequency LeRobot): **each sensor is stored independently as a time-indexed parquet at its native rate**, and streams are dynamically aligned by time window at read time — no upsampling/downsampling, no loss of original time precision.

```mermaid
flowchart LR
    subgraph SESS["session directory (one episode per session)"]
        V1["cam_*/frames.mp4"]
        V2["ego_headband/*.mp4 + microphone.wav"]
        W1["eeg / emg / eye / hand_pose / position npz"]
    end
    subgraph PACK["scripts/pack_daily.py"]
        M["marker window<br/>RUN_START..RUN_END"]
        T["independent 30Hz master timeline<br/>RUN_START = t0"]
        A["content-anchored precise cut<br/>(CFR duplicate-frame correction)"]
    end
    subgraph OUT["mf-lerobot dataset"]
        O1["videos/*.mp4<br/>cut and aligned to the master timeline"]
        O2["data/*.parquet<br/>independent timeline per feature"]
        O3["meta/info.json"]
    end
    V1 --> A --> O1
    V2 --> A --> O1
    W1 --> O2
    M --> T
    M --> A
    T --> A
```

* **Master clock**: an independent 30Hz timeline (`t_k = RUN_START + k/30`, last frame covers RUN_END), not taken from any recorder's timestamps; the `task` feature records the task label per frame on this timeline. Without a marker window (`--full` or missing RUN_START/RUN_END), the duration falls back to the first/last camera frame and the same 30Hz grid is synthesized.
* **Video cutting**: ffmpeg cuts the episode window directly from the source mp4 and normalizes to 30fps — no per-frame decode/PNG intermediate; **content anchoring** corrects the cut offset caused by CFR duplicate frames (each video is self-checked after cutting, residual ≤ ±1 frame).
* **Timestamps**: all rebased to RUN_START (no negative values; RUN_START itself is t=0); headband uses a device-clock mapping, EEG is fitted to the PC clock with markers.
* **Impedance single-row stream**: `observation.eeg_impedance` is a single-row constant stream (timestamp fixed at 0, independent of the timeline); it is not windowed or shifted. A session missing it (gate disabled) is not dropped; the episode's dropped-feature mechanism skips it.
* Streams present in only some sessions are dropped entirely (so the meta feature set is complete in every episode).
* `--full` ignores the marker window and keeps the whole recording.

## Automatic QC

QC runs automatically after collection (all recorders saved): full console report + `qc_report.json` + self-contained `qc.html` (all sensors on one timeline, full resolution, frames inserted at problems). `--skip-qc` skips it; manual re-run:

```bash
python scripts/qc.py data/<batch-root>/2026-09-15-10-00-00
python scripts/qc_report.py data/<batch-root>/2026-09-15-10-00-00   # generate qc.html

# Refresh QC reports for a whole day
python scripts/qc_batch.py data/session-day --date 2026-09-16
```

```mermaid
flowchart LR
    subgraph DECODE["video decode (ffmpeg pipeline engine, v1.5.0)"]
        F["ffmpeg child process<br/>decode + sample + grayscale in one pipe<br/>container metadata via ffprobe"]
    end
    subgraph CHECKS["composable checks (thresholds in checker.yaml)"]
        C1["FrameCountMatch<br/>frame count == timestamp count"]
        C2["BlackFrame / Freeze<br/>black screen / freeze"]
        C3["TimestampGap / TimestampSanity<br/>time gaps and timestamp sanity"]
        C4["DeviceCount / ValidAlways / Teleport<br/>tracker count + always valid + teleport"]
        C5["ExpectedRate / DeadChannel / NanFraction<br/>signal rate / dead channel / NaN fraction"]
    end
    R[("session directory")] --> F --> CHECKS
    CHECKS --> OUT["qc_report.json + qc.html<br/>findings + streams details"]
```

QC does not change the recording result; it is for reference only (a session that failed mid-recording **skips QC** and goes straight to n/r/f/q — QC on incomplete data is meaningless and wastes time).

**v1.5.0 decode engine**: QC video checks switched from cv2 per-frame `read()` to the bundled ffmpeg pipeline — decode + window/stride sampling + grayscale in one pipe, container frame count via ffprobe packet counting (same as the packing integrity gate). Single-session QC **50.8s → 16.5s** (headband 4-view 41.4s → 11.4s); without ffmpeg it falls back to the old cv2 path with identical sample positions and metric semantics.

## Scripts

| Script | Purpose |
|---|---|
| `scripts/run_session_env.py` | **Main control, drawing mode**: uncollected drawings under configs/environments → random queue → fullscreen placement → record+QC per item → n/r/f/q → summary → success writes the scene ledger |
| `scripts/run_session_tasks.py` | **Main control, task-list mode**: sample tasks.yaml → record+QC per item → n/r/f/q → summary |
| `scripts/run_session_video.py` | **Main control, video_rate (RLHF video rating)**: select a subset (`configs/videos/<task>/`) → balance combinations from the ledger → record per item → success writes the subset ledger |
| `scripts/run_session.py` | Compatibility forwarder: dispatches to env/tasks by `--mode`/session.yaml (old commands keep working) |
| `scripts/preflight.py` | Preflight: open every recorder + probe data flow, with per-device troubleshooting advice; **disk-space gate** (<50GB refuses, <100GB warns) |
| `scripts/check_cameras.py` | Camera check: enumerate + live picture |
| `scripts/setup/map_cameras.py` | USB camera identification: enumerate all cameras with cv2-enumerate-cameras, burn a large idx into the picture, copy to yaml after manual confirmation (guide: `docs/opencv_camera.md`) |
| `scripts/setup/map_realsense.py` | RealSense identification: enumerate all devices, burn the serial suffix into the picture, copy to yaml after manual confirmation (guide: `docs/realsense_camera.md`) |
| `scripts/check_emg.py` | EMG left/right check: live 8-channel waveforms for both hands, L/R movement auto-compared |
| `scripts/setup/map_emg.py` | EMG armband identification: plug in one at a time, auto-diff the new COM port, print the yaml entry for left/right and compare with the current config (`--list` only lists ports); guide: `docs/emg.md` |
| `scripts/check_vive.py` | VIVE tracker check: real-perspective 3D live view of each tracker's position/pose/trail (+X screen-left / image left matches the scene), verify role binding (`--list` only lists devices) |
| `scripts/setup/configure_steamvr_null.py` | **SteamVR Null Driver headless setup**: point at the Steam directory to edit two default.vrsettings (`--dry-run` preview / automatic `.bak` / `--restore` rollback / idempotent); guide: `docs/vive_tracker.md` |
| `scripts/assist_console.py` | Assist console: stim screen mirror + third-camera live split screen (config `configs/assist_console.yaml`) |
| `scripts/pack_daily.py` | **Daily packing**: pack the sessions under a batch root by date into an mf-lerobot dataset |
| `scripts/pack_daily_fast.py` | Multi-process accelerated version of the above: lightweight index for pre-scan, pipelined overlap, same usage (adds `--workers N`, default 4) |
| `scripts/pack_episode.py` | Single-session packing: one session directory → one standalone dataset (handy for sending a single take to training/replay/QC); built-in fast path (lightweight pre-scan / parallel video cuts / no per-sample tqdm, `--workers N`) |
| `scripts/session_summary.py` | Summarize existing data: throughput, task coverage, quality issue statistics |
| `scripts/qc.py` / `qc_report.py` | Manual QC / generate qc.html |
| `scripts/qc_batch.py` | Batch re-run QC: refresh qc_report.json (optionally qc.html) for all sessions on a date |
| `scripts/rebuild_emg_timestamps.py` | Backfill EMG timestamps for old sessions (dry-run by default, `--write` applies) |
| `scripts/update_meta_names.py` | Backfill/update device display names in historical meta (source = `name` in recorders.yaml) |

## Directory structure

```
configs/                        # site configs (actual yaml not in git; see "Configuration")
  templates/                    # ★ baseline templates (in git) — copy to configs/ root on first deployment
    recorders.yaml session.yaml displays.yaml stim.yaml ...
  environments/                 #   drawing pool (not in git; copy from an existing machine)
    餐桌_水果放盘子/
      config.yaml               #     task + scene definition
      0001_combo006_r1.png      #     drawing
      used.yaml                 #     per-scene collection ledger (local runtime state)
  videos/                       #   RLHF video-rating materials (in git)
docs/                           # hardware setup guides (links after the hardware table)
scripts/                        # workflow scripts (table above)
  setup/                        #   hardware setup/identification tools (SteamVR headless, camera/EMG identification, MANUS calibration; guides in docs/)
src/embodied_brain_collect/
  recorders/                    # per-modality recorders (+dummy; optional SDKs lazy-loaded)
    emg/timestamp_rebuild.py    #   EMG per-frame timestamp reconstruction
  session/                      # launcher, recorder factory, drawing environment, config loading
    launcher.py                 #   two-phase startup + multiprocess orchestration + failure teardown (v1.5.0)
    environment.py              #   Environment class: drawing pool/ledger/fullscreen display
    config.py                   #   configs/ loading
    troubleshooting.py          #   per-device troubleshooting advice
  stim/                         # stimulus programs (base_stim skeleton + paradigm1/sync_test)
  checkers/                     # composable QC (including ValidAlways/v1.5.0)
  utils/media.py                # ffmpeg/ffprobe wrapper (QC decode engine lives here too)
  visualizers/                  # QC HTML rendering
tests/                          # pytest + hardware GUI tests
  test_recorder_errors.py       #   per-recorder failure termination (v1.5.0)
  session/test_crash_abort.py   #   launcher failure teardown (v1.5.0)
third_party/                    # third-party binaries (git-ignored; extract the Release attachment)
  ffmpeg.exe  ffprobe.exe       #   ffmpeg/ffprobe for Windows collection machines
  MANUS_Core_3.1.1_SDK/         #   MANUS glove SDK
  manus_glove/                  #   glove publisher package (pip install -e)
data/                           # collection output and packing results (git-ignored)
  session-<batch>/              #   batch roots (name them yourself, e.g. session-day)
  lerobot/                      #   packed datasets
```

## Data format and timestamps

### Session output (`{session_dir}/{slot}/`)

| Sensor | Files |
|---|---|
| Camera | `frames.mp4` + `<slot>.npz` (`frames_timestamps`, 1:1 with container frames) |
| Ego headband | multi-view `*.mp4` + `microphone.wav` + timestamp npz |
| Eye tracking | `eye.npz` (gaze/imu/scene) + `eye.mp4` |
| EEG (Curry/BrainCo) | `eeg.npz` (waveform + impedance gate results `eeg_impedance_*`) |
| Others | `<slot>.npz` + `<slot>.log` |

The session root also has `meta.yaml` (version/task/drawing/start time/recorder names), `qc_report.json`, and `qc.html`. Video is libx265 HEVC, `bframes=0` + a keyframe every second — container frame number and timestamp array index are strictly 1:1.

### Timestamp semantics

All timestamps are absolute Unix seconds (float64); streams align without unit conversion:

| Stream | Clock | Notes |
|---|---|---|
| Camera / marker / position / gloves | host clock | `time.time()` |
| Headband / wristband | device clock | synchronized to UTC during open; unsynchronized frames are dropped (no bad timestamps enter the dataset) |
| EEG | amplifier clock | at close, markers fit `t_pc = a·t_eeg + b` onto the host clock; if the fit is unreliable, timestamps are not saved (QC reports an error) |

### EMG timestamps (armband, important)

The armband outputs at 2000 Hz; Windows serial read buffering makes ~99% of timestamps duplicate and lag by half a batch. At teardown the recorder rebuilds per-frame timestamps from the 8-bit sequence number (unwrap → Theil–Sen robust initial estimate anchored at the batch-end frame → iterative 3σ outlier rejection): measured fit rate 1999.997 Hz (3 ppm), zero duplicates and zero regressions. Original arrival values are kept as `emg_arrival_timestamps`.

**Backfill old data** (dry-run by default; `--write` applies):

```bash
python scripts/rebuild_emg_timestamps.py data/<batch-root>/2026-08-24-18-09-17 --write
```

## Stim programs

```
base_stim.py             BaseStim — shared skeleton for all paradigms:
                         pygame window/fonts, MarkerSender (serial TTL + UDP),
                         Esc abort, SPACE wait, --environment scene display,
                         common CLI arguments
paradigm1_pickplace.py   Paradigm 1: gaze → instruction → motor imagery → pick & place
sync_test.py             Sync test: fully automatic imagery/gesture sequence + millisecond timing display
paradigm_video_rate.py   video_rate (RLHF video rating): gaze → two-part instruction → view frame (first frame
                         read from the video on the fly) → play video → rate → replay for labeling → playback QC;
                         materials passed via --trials-json (run_session_video samples combinations),
                         each trial's phase codes unique within the session (see markers.yaml video_rate)
rgb_cue.py               RGB color-block stimulus
factory.py               Build the child-process command by kind
```

`--environment` (passed automatically in drawing mode) makes **every stim** display the drawing's scene/task. A new paradigm only needs to inherit `BaseStim` and implement `run_flow()`. Marker code tables are in `markers.yaml` and `stim/marker_codes.py`; UDP packets carry the sender PC timestamp.

## Tests

```bash
pytest tests/checkers tests/visualizers       # pure software tests
pytest tests/test_recorder_errors.py          # per-recorder failure termination (v1.5.0)
pytest tests/session                          # launcher failure teardown / QC skip (v1.5.0)
pytest tests/eeg                              # impedance packing, etc.
python -m tests.eye.test_neon_eye_async       # hardware GUI test (needs a display)
```

## FAQ

* **Wristband connects but has no data / drops quickly**: it is a BLE device; after rapid reconnects the firmware may not restart the measurement stream — power-cycle the wristband. The system Bluetooth stack can also be held by the GNOME settings panel; close the Bluetooth settings page while collecting. The recorder has a confirmation gate: if it connects but never streams, the whole session aborts instead of leaving empty data.
* **"Link has had no data for X seconds / connection is dead" during recording**: the v1.5.0 link_timeout watchdog decided the device lost power/network — check power and the network/USB cable, then press r to retry.
* **"Tracker pose invalid" during recording**: the require_all_valid watchdog — a tracker is occluded or a lighthouse is blocked; restore line of sight and press r to retry (the pre-roll phase is exempt).
* **Preflight reports low disk space**: a multi-sensor session uses ~1GB/min; filling the disk corrupts everything. Free up to at least 50GB before starting.
* **EMG cannot open / has no data**: check the cable first — a loose USB cable on the armband is the most common cause.
* **EMG timestamps are mostly duplicates**: old data was not rebuilt; run `rebuild_emg_timestamps.py` once.
* **Camera idx does not match**: use `scripts/check_cameras.py` to see which camera each index really is, then edit **this machine's** `configs/recorders.yaml` (do not edit templates — those are the site-wide baseline).
* **After `git pull` the program reports a missing config key / behavior changed**: the templates were updated but the local config was not — `diff configs/templates/<name>.yaml configs/<name>.yaml` and merge new keys/defaults into the local config.
* **Drawing does not show / Chinese turns into boxes**: make sure a Chinese font is installed (Microsoft YaHei/SimHei/Noto CJK); the console prints the backend and font in use.
* **qc.html is too large**: `python scripts/qc_report.py <session> --no-frames` or lower `--fps` / `--thumb-width`.
* **Packing says "output directory already exists"**: add `--force` to overwrite, or use a different `--out`.
* **Ctrl+C does not respond on Windows**: recorder child processes use spawn; script entry points must guard with `if __name__ == "__main__":` — all scripts in the repository already do.

## Version

Current version **v1.5.3**; full history in [CHANGELOG.md](CHANGELOG.md).

| Version | Date | Topic |
|---|---|---|
| **1.5.3** | 2026-10-15 | **Root fix for leading TimestampGap**: the writer worker is warm before commit, so RUN_START never falls into a cold-start gap |
| **1.5.2** | 2026-09-30 | **QC video checks**: keyframe sampling + modality concurrency, much faster per-session QC |
| **1.5.1** | 2026-09-29 | **BrainCo start-gate impedance check**: BCIGo leadoff detection averaged into a pass-rate check; refuses to start below threshold; results saved/packed with the same schema as Curry |
| **1.5.0** | 2026-09-23 | **Field hardening**: fail-fast on recorder failure + link_timeout + tracker watchdog; QC decode moved to an ffmpeg pipeline (3× faster); template-based deployment |
| 1.4.3 | 2026-09-21 | Curry impedance gate, tracker count gate, window-edge gap check, microphone ALSA timestamp packing, assist console |
| 1.4.0–1.4.2 | 2026-09-18/20 | video_rate RLHF rating paradigm, BrainCo EEG, prod pipeline merge (single-session packing/headband microphone/multi-camera), headband serial role binding |
| 1.3.0 | 2026-09-17 | Recorder factory extraction, collect_info.jsonl as the single sidecar, three-state meta.status, RUN_START/END hard gate, ledger gating |
| 1.2.0 | 2026-09-16 | Drawing mode, physiological wristband, daily packing pack_daily |
| 1.1.0 | 2026-08-24 | EMG per-frame timestamp rebuild, QC web page |

> Details for 1.5.2 and 1.5.3 are in [CHANGELOG.md](CHANGELOG.md); the v1.5.1 overview below is kept for history.

## v1.5.1 changes at a glance

1. **BrainCo EEG start-gate impedance check**: `_open` in brainco_eeg_recorder triggers a leadoff impedance measurement via the SDK's `enable_impedance_detection_mode` (the SDK polls chip by chip, 4 chips × 8 channels = 32 channels, `set_imp_data_callback` pushes 8 impedance values per chip), averages them into a pass-rate check — same rule as Curry: edge channels (FT9/FT10/TP9/TP10/IO) are exempt, a channel passes if < `impedance_max_kohm`, and a pass rate below `impedance_pass_rate` refuses to start and names the failing channels. It always sends `disable_impedance_detection_mode` at the end (the SDK restarts the EEG stream itself; there is no Curry-style "disconnect before recovery or the driver breaks" red line); `_open` waits for the gate verdict before proceeding, so `open_timeout: 60` is recommended. Results are written to the npz with the same schema as Curry (`eeg_impedance_*`) and pass through the packer unchanged as `observation.eeg_impedance`. Thresholds/exempt channels are configured separately (recorders.yaml brainco section); the official SDK callback signature is undocumented, so parse failures log the raw repr for on-device format matching; impedance units are treated as Ω (V/I under 6nA excitation) — if the device proves to be kΩ, change `IMP_VALUE_TO_OHM` in one place. Tests: `tests/eeg/test_brainco_impedance.py`.

## v1.5.0 changes at a glance

1. **Fast failure termination (fail-fast, the core field hardening)**: every recorder changed from "log the error and keep recording silently" to **raise in place and terminate** — camera `cap.read()` empty frames/writer pipeline failures, Curry/Intan/BrainCo stream disconnects, MANUS glove stalls, eye recording loop exceptions or early stream-task exit all terminate on the spot, and valid data already recorded is saved in `finally`. When the launcher sees `runtime_errors`, it **stops the take immediately**: other modalities finish normally, stim terminates, **QC is skipped**, and the operator goes straight to n/r/f/q; under unattended `auto_keep` the session is marked `failed` and never pretends to be a success. This eliminates recordings made with a dead device.
2. **Link silence watchdog `link_timeout`** (eye / EMG / ego headband): on a half-open connection after power/network loss (no FIN), `recv/read` simply times out forever with no explicit error — only "how long since the last byte" exposes death. After the first byte, silence beyond the threshold terminates recording (it does not arm before the first byte, so slow startups are not misjudged); `0` disables it.
3. **VIVE tracker always-valid watchdog `require_all_valid`**: if any tracker reports an invalid pose (occlusion/dropout/lighthouse blocked) during recording, terminate immediately; the launcher's pre-roll phase is exempt. QC adds a **`ValidAlways`** check with the same rule to re-verify the saved data (per-device counts, subject = serial) — with the watchdog off, standalone recording, or old data, it still blocks packing.
4. **QC video decode moved to the ffmpeg pipeline**: decode + window/stride sampling + grayscale in one ffmpeg pipe, container frame count via ffprobe packet counting (same rule as the packing integrity gate), mean/frame-difference still computed in numpy with the original semantics — single-session QC **50.8s → 16.5s** (headband 4-view 41.4s → 11.4s, eye 6.4s → 2.5s). Without ffmpeg it falls back to the cv2 path with identical findings.
5. **EEG impedance gate results saved with the package**: Curry's start-gate per-channel mean (Ω) and pass rate/verdict are packed as `observation.eeg_impedance`, a single-row constant stream (timestamp fixed at 0, not windowed or shifted); sessions without it (BrainCo/gate disabled) are not dropped. pack_daily_fast supports it too.
6. **Preflight disk-space gate**: less than 50GB refuses preflight (a multi-sensor session uses ~1GB/min; a full disk means every recorder dies with Errno 28 mid-session), less than 100GB warns.
7. **Template-based deployment**: the repository only tracks `configs/templates/`; site configs (`configs/*.yaml`) and the drawing-pool ledger are not in git — a new site just copies the templates, and `git pull` never conflicts with local config (see [Installation step 5](#5-first-deployment-generate-site-configs-from-templates)).
8. **Tests**: new test groups for recorder failure termination, launcher failure teardown, tracker watchdog and impedance packing (`tests/test_recorder_errors.py`, `tests/session/test_crash_abort.py`, `tests/position/test_require_all_valid.py`, `tests/eeg/test_pack_impedance_pack.py`).

## Community

Questions about data access, the on-disk format, or a first frame that will not decode? Join the group.

<p align="center">
  <img src="assets/wecom-group.png" alt="HumanCOIN WeCom group QR code" width="150">
  <br>
  <sub>Scan with WeCom to join the group.</sub>
</p>
