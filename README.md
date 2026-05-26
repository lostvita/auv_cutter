# AUV-Cutter

音视频剪辑 CLI 工具，支持 **Agent JSON 模式**和**人类友好终端模式**。

当前聚焦于视频转场合成（xfade），基于 FFmpeg 构建，提供 16 种内置/预设转场效果、实时编码进度和结构化输出。

## 特性

- **16 种转场效果** — 涵盖淡入淡出、滑动、形状、切片、缩放、切换 6 大类
- **双模式输出** — 人类模式（Rich 进度条 + 彩色终端）/ Agent 模式（JSONL 进度事件流）
- **实时进度** — 编码过程中实时显示百分比、速度、已用时间
- **自动流对齐** — 自动统一分辨率、帧率、像素格式和音频采样率
- **自定义表达式** — 支持 FFmpeg xfade 自定义表达式预设

## 安装

### 系统依赖

需要安装 [FFmpeg](https://ffmpeg.org/)（含 ffprobe）：

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg

# Windows (scoop)
scoop install ffmpeg
```

### 安装 auv-cutter

```bash
pip install git+https://github.com/lostvita/auv_cutter.git
```

或本地开发安装：

```bash
git clone https://github.com/lostvita/auv_cutter.git
cd auv_cutter
pip install -e .
```

## 快速开始

### 视频转场合成

```bash
auv video transition clip1.mp4 clip2.mp4 output.mp4 --type fade --duration 1.5
```

输出效果（人类模式）：

```
⠋ 合成中 ━━━━━━━━━━━━━━━━━━━━  45.2% 2.15x
✓ 转场合成完成 → output.mp4
```

### 查看可用转场

```bash
auv video list
```

### 查看媒体文件信息

```bash
auv probe video.mp4
```

## 转场效果

| 分类 | ID | 名称 | 模式 |
|------|----|------|------|
| dissolve | `fade` | 淡入淡出 | builtin |
| dissolve | `fadeblack` | 黑场过渡 | builtin |
| dissolve | `fadewhite` | 白场过渡 | builtin |
| dissolve | `dissolve` | 交叉溶解 | builtin |
| dissolve | `pixelize` | 像素化溶解 | builtin |
| slide | `slideleft` | 左移滑动 | builtin |
| slide | `smoothleft` | 平滑左移 | builtin |
| slide | `tri_slide` | 三屏滑入 | preset |
| shape | `circleopen` | 圆盘展开 | builtin |
| shape | `circleclose` | 圆盘收缩 | builtin |
| slice | `hlslice` | 水平左切片 | builtin |
| slice | `vuslice` | 垂直上切片 | builtin |
| zoom | `zoomin` | 放大过渡 | builtin |
| zoom | `zoom_slideleft` | 放大左移 | preset |
| switch | `app_switch` | iPhone 风格切换 | preset |

- **builtin** — FFmpeg 原生 xfade 转场
- **preset** — 自定义 xfade 表达式预设

## Agent 模式

添加 `--json` 标志启用结构化输出，适用于 AI Agent 或自动化管道：

```bash
auv video transition clip1.mp4 clip2.mp4 output.mp4 --type fade --json
```

输出为 JSONL 格式，先输出进度事件，最后输出结果：

```json
{"type": "progress", "percent": 25.0, "time": "00:00:02.50", "speed": "2.15x", "elapsed": 1.16}
{"type": "progress", "percent": 50.0, "time": "00:00:05.00", "speed": "2.10x", "elapsed": 2.38}
{"type": "result", "output": "output.mp4", "transition": "fade", "transition_name": "淡入淡出", "duration": 1.0, "offset": 4.0, "output_duration": 9.0, "elapsed_seconds": 4.76}
```

## 项目结构

```
src/auv_cutter/
├── cli.py              # CLI 入口，probe 命令
├── output.py           # 统一输出层（JSON / Rich）
├── probe.py            # ffprobe 封装
├── progress.py         # FFmpeg 进度解析
├── transitions.py      # 转场注册表 & xfade 表达式
├── engine/
│   └── video.py        # 视频合成引擎（typed-ffmpeg）
└── video/
    └── commands.py     # video 子命令（transition / list）
```

## 技术栈

| 层 | 技术 |
|----|------|
| 语言 | Python >= 3.10 |
| 视频引擎 | [typed-ffmpeg](https://github.com/livingbio/typed-ffmpeg) |
| CLI 框架 | [Typer](https://typer.tiangolo.com/) |
| 终端 UI | [Rich](https://rich.readthedocs.io/) |
| 系统依赖 | FFmpeg / ffprobe |

## 路线图

- [ ] 扩展更多 xfade 转场类型（wipe、radial、page flip 等）
- [ ] 音频交叉淡化模块
- [ ] 自定义转场导入（用户 xfade 表达式）
- [ ] 交互式 TUI（基于 Textual）
- [ ] 多段视频批量拼接

## 开源协议

[MIT License](LICENSE)
