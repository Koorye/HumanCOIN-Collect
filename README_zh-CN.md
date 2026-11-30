# HumanCOIN-Collect

<p align="center">
  <img src="assets/cover.jpg" alt="HumanCOIN：三层测量、代理信号与场景覆盖" width="100%">
</p>

**HumanCOIN 数据集的采集程序** —— 在一台采集机上并行接入 ego 头环、多路 RGB/深度相机、眼动、EEG、EMG、MANUS 数据手套与 VIVE Tracker，统一时钟录制、自动 QC，并打包为 HumanCOIN 的多频率 LeRobot 数据集。

<p align="center">
  <a href="https://github.com/FlagOpen/HumanCOIN">主仓库</a> ·
  <a href="https://flagopen.github.io/HumanCOIN/">项目主页</a> ·
  <a href="https://arxiv.org/abs/2611.26434">技术报告</a> ·
  <a href="https://flagopen.github.io/HumanCOIN-Doc/zh/">文档</a> ·
  <a href="https://flagopen.github.io/HumanCOIN-DataManager/">数据门户</a> ·
  <a href="https://github.com/FlagOpen/HumanCOIN#community">交流群</a>
</p>

> English: [README.md](README.md)

<p align="center">
  <img src="assets/wecom-group.png" alt="HumanCOIN 企业微信交流群二维码" width="150">
  <br>
  <sub>有问题、有想法，都来群里聊。</sub>
</p>

---

## HumanCOIN 是什么

HumanCOIN 是一个 **12,500 小时的第一视角操作数据集**：在统一任务本体与统一时间轴上，按三种测量深度记录动作背后的意图信号——**注视、表面肌电与脑电**。数据集本身、格式与训练接口见 [主仓库](https://github.com/FlagOpen/HumanCOIN) 与 [文档](https://flagopen.github.io/HumanCOIN-Doc/zh/)。

本仓库是 HumanCOIN 的**采集端**：不下载或读取已发布数据集，负责工位、recorder、会话时钟、QC 与打包。数据下载和读取由 `humancoin` 包与 [数据门户](https://flagopen.github.io/HumanCOIN-DataManager/) 负责。

| | |
|---|---|
| 角色 | HumanCOIN 的采集程序 |
| 输入 | ego 头环、相机、眼动仪、EEG、EMG、MANUS 手套、VIVE Tracker、marker |
| 输出 | 每条 take 一个原始 session（`npz` / `mp4` / `wav` + QC），再打包成多频率 LeRobot 数据集 |
| 主机 | 一台 Windows 或 Linux 工作站；每传感器一个进程；设备之间不做菊花链 |

## 架构

- **一个 launcher，每传感器一个子进程。** 每个设备独占自己的 SDK 和本地时钟；慢设备不会拖住其他路。
- **两段式启动。** launcher 打开全部设备、开始预热，等每一路都产出数据后才广播 `commit`：预热数据丢弃，会话时钟从零点起算。
- **故障保护。** 链路静默、数据停发或 tracker 位姿无效会停止本条录制；其余 recorder 正常收尾并落盘。
- **QC 与打包。** 每条 take 产出 `qc_report.json` 和自包含的 `qc.html`；打包按 marker 窗口裁剪，写出多频率 LeRobot 布局。

```mermaid
flowchart LR
  H["头环 / 相机"] --> L["launcher<br/>每传感器一个子进程"]
  B["EEG / EMG"] --> L
  P["手套 / tracker<br/>眼动 / marker"] --> L
  L --> D[("session 目录<br/>npz / mp4 / wav + QC")]
```

完整设计、工位配置与采集员流程见文档的 [采集章节](https://flagopen.github.io/HumanCOIN-Doc/zh/collection.html)。

## 快速开始

要求：Python 3.10+、含 libx265 的 `ffmpeg`，以及仓库 [Releases](https://github.com/FlagOpen/HumanCOIN-Collect/releases) 里的 `third_party` 包。

```bash
git clone https://github.com/FlagOpen/HumanCOIN-Collect.git
cd HumanCOIN-Collect

conda create -n collect python=3.10
conda activate collect
python -m pip install -r requirements.txt
python -m pip install -e .

# 从 Releases 下载 third_party.zip,解压到仓库根目录
python -m pip install -e third_party/manus_glove

# 一次性生成工位配置,然后按工位修改 configs/recorders.yaml
cp -n configs/templates/*.yaml configs/

# 逐个打开启用的 recorder,确认数据在流
python scripts/preflight.py

# 录一条图纸模式 session
python scripts/run_session_env.py --session-dir data/session-day

# 打包机上:安装数据集包并打包当天数据
python -m pip install "humancoin>=0.1.1"
python scripts/pack_daily.py --date 2026-10-15
```

用 `python -m pip`，不要用裸 `pip`：裸 `pip` 可能指向系统 Python，报 `externally-managed-environment`。

以上假设工位已经配置好。硬件安装、厂商软件（SteamVR/VIVE、Curry、Manus Core、Neon）、逐工位 recorder 参数与采集员流程，分别见 [安装](https://flagopen.github.io/HumanCOIN-Doc/zh/collection-install.html)、[采集配置](https://flagopen.github.io/HumanCOIN-Doc/zh/collection-config.html) 与 [采集流程](https://flagopen.github.io/HumanCOIN-Doc/zh/collection-workflow.html)。

## 支持的模态

| 模态 | Recorder | 设备示例 |
|---|---|---|
| Ego 头环 | `net_ego_headband` | Ego Headband V1.5（多路视频 + 麦克风，TCP） |
| 相机 | `opencv_camera` / `realsense_camera` / `depthai_camera` | USB UVC 相机、Intel RealSense D455f、OAK-D |
| 眼动 | `neon_eye_async` | Pupil Labs Neon |
| EEG | `curry_eeg` / `brainco_eeg` / `intan_eeg` / `blackrock_eeg` | Neuroscan SynAmps2、BrainCo BCIGo、Intan、Blackrock |
| EMG | `weili_emg` | WAVELETECH WLEMGUV2A ×2 |
| 手部姿态 | `manus_hand_pose` | MANUS Metaglove Pro Haptics |
| 位置 | `openvr_position` | HTC VIVE Tracker 3.0 ×3 |
| Marker | `udp_marker` | ParallelBox TTL + UDP |

每个 recorder 都有 `dummy` 版本，可在没有硬件时跑通整条管线；可选 SDK 懒加载，工位只需要装自己设备的 SDK。

## 文档

| 我想…… | 读 |
|---|---|
| 安装工位与厂商软件 | [安装](https://flagopen.github.io/HumanCOIN-Doc/zh/collection-install.html) |
| 了解硬件与原生频率 | [硬件配置](https://flagopen.github.io/HumanCOIN-Doc/zh/collection.html) |
| 准备操作系统、驱动、网络与账号 | [环境准备](https://flagopen.github.io/HumanCOIN-Doc/zh/collection-environment.html) |
| 配置 recorder、屏幕与 session 默认值 | [采集配置](https://flagopen.github.io/HumanCOIN-Doc/zh/collection-config.html) |
| 跑图纸/任务流程与 n/r/f/q | [采集流程](https://flagopen.github.io/HumanCOIN-Doc/zh/collection-workflow.html) |
| 看 QC、打包数据集 | [质量检查与打包](https://flagopen.github.io/HumanCOIN-Doc/zh/collection-qc-packing.html) |
| 处理已发布数据 | [磁盘上的格式](https://flagopen.github.io/HumanCOIN-Doc/zh/format.html)、[读取与对齐](https://flagopen.github.io/HumanCOIN-Doc/zh/reading.html)、[使用数据](https://flagopen.github.io/HumanCOIN-Doc/zh/usage.html) |
| 看版本变化 | [CHANGELOG.md](CHANGELOG.md) |

## 仓库结构

```text
src/embodied_brain_collect/
  recorders/        # 逐模态 recorder(+ dummy;可选 SDK 懒加载)
  session/          # launcher、配置装载、图纸环境
  checkers/         # 组合式 QC
  stim/             # 刺激程序(base_stim、paradigm1、sync_test 等)
  visualizers/      # 自包含 qc.html
scripts/            # preflight、run_session_*、qc_*、pack_*
configs/templates/  # 基准工位配置(工位实际配置不入 git)
docs/               # 硬件安装指南
tests/              # pytest + 硬件 GUI 测试
third_party/        # 第三方二进制,git 忽略,Release 附件
data/               # 录制与打包结果,git 忽略
```

## 测试

```bash
pytest tests/checkers tests/visualizers tests/packaging
pytest tests/test_recorder_errors.py
pytest tests/session
pytest tests/eeg
python -m tests.eye.test_neon_eye_async    # 硬件 GUI 测试
```

## 版本与许可

当前版本 **v1.5.3**；历史见 [CHANGELOG.md](CHANGELOG.md)。

采集程序以 [Apache License 2.0](LICENSE) 发布。HumanCOIN 数据集以 CC BY-NC 4.0 发布；数据许可与引用见 [主仓库](https://github.com/FlagOpen/HumanCOIN)。

## 交流群

硬件、配置或第一帧跑不通，都可以来 [HumanCOIN 交流群](https://github.com/FlagOpen/HumanCOIN#community) 问。
