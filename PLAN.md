# AUV-Cutter 实施计划

> 日期：2026-05-25
> 状态：MVP 已完成
> 版本：v3（CLI 命令 `auv`、标准 src layout、MVP 实现）

## 项目概述

`AUV-Cutter`（原 media-cut）是一个**双模式 CLI 工具**，定位为音视频剪辑工具。当前聚焦视频转场合成，架构预留音频处理及其他剪辑功能扩展。

- **Agent 模式**：接收命令行参数，`--json` 输出结构化结果，供 AI Agent 直接调用
- **TUI 模式**：终端交互界面，支持拖拽文件、层级菜单选择、参数配置（待实现）

## 项目结构

```
auv-cutter/
├── src/auv_cutter/                # Python 包（标准 src layout）
│   ├── __init__.py
│   ├── cli.py                     # Typer root app + probe 命令
│   ├── output.py                  # emit() 统一输出层（human / JSON 双模式）
│   ├── video/
│   │   ├── __init__.py
│   │   └── commands.py            # video_app: transition, list
│   ├── engine/
│   │   ├── __init__.py
│   │   └── video.py               # typed-ffmpeg xfade 滤镜链
│   ├── transitions.py             # 转场分类 & 元数据定义
│   └── probe.py                   # ffprobe 封装
├── pyproject.toml
├── RESEARCH.md                    # 调研报告
└── PLAN.md                        # 本实施计划
```

### 未来扩展预留

```
src/auv_cutter/
├── audio/
│   ├── __init__.py
│   └── commands.py                # audio_app: crossfade 等
├── engine/
│   ├── base.py                    # 引擎抽象基类
│   └── audio.py                   # 音频引擎
└── tui.py                         # Textual TUI 交互界面
```

新增功能模块只需：
1. 在 `engine/` 下新增引擎
2. 在对应目录下新增 `commands.py`，定义 `typer.Typer()` 子命令组
3. 在 `cli.py` 中 `app.add_typer()` 注册

## CLI 命令设计

### Agent 模式

```bash
# 视频转场合成
auv video transition \
  clip1.mp4 clip2.mp4 merged.mp4 \
  --type fade \
  --duration 1.5 \
  --json

# 列出所有转场效果
auv video list --json

# 查看媒体文件信息
auv probe video.mp4 --json
```

### TUI 模式（待实现）

```bash
auv tui
```

### 未来音频扩展（预留）

```bash
auv audio crossfade a.mp3 b.mp3 out.mp3 --type fade --duration 2.0 --json
```

## TUI 界面流程（待实现）

```
┌─────────────────────────────────────────────┐
│  ✂️  AUV-Cutter                              │
├─────────────────────────────────────────────┤
│                                              │
│  📁 Video A: [/path/to/clip1.mp4]           │
│  📁 Video B: [/path/to/clip2.mp4]           │
│                                              │
│  ▶ 视频转场合成                              │
│    (未来) 音频处理                           │
│    (未来) 视频裁剪                           │
│                         ↓                    │
│  Select Category: （一级菜单）               │
│  ┌──────────────────────────────────────┐   │
│  │ 🎞️  滑动类 (Slide)                   │   │
│  │ ✨ 擦除类 (Wipe)                     │   │
│  │ ⭕ 几何类 (Shape)                    │   │
│  │ 🌫️  溶解类 (Dissolve)                │   │
│  │ 🔍 缩放类 (Zoom)                    │   │
│  │ ✂️  切片类 (Slice)                   │   │
│  │ ↩️  翻页类 (Page Flip)               │   │
│  └──────────────────────────────────────┘   │
│                         ↓                    │
│  Select Effect: （二级菜单）                 │
│  ┌──────────────────────────────────────┐   │
│  │ → 左移滑动                           │   │
│  │ → 右移滑动                           │   │
│  │ → 上移滑动                           │   │
│  │ → 下移滑动                           │   │
│  └──────────────────────────────────────┘   │
│                                              │
│  Duration: [1.5] sec    Output: [out.mp4]   │
│  [▶ Start Processing]                       │
└─────────────────────────────────────────────┘
```

## 转场分类

### MVP 已实现（溶解类）

| 分类 | 转场 ID | 中文名 |
|------|---------|--------|
| 溶解类 | `fade` | 淡入淡出 |
| | `fadeblack` | 黑场过渡 |
| | `fadewhite` | 白场过渡 |
| | `dissolve` | 交叉溶解 |

### 待扩展：内置 xfade 转场

| 分类 | 图标 | 转场 ID | 中文名 |
|------|------|---------|--------|
| 滑动类 | 🎞️ | `slideleft` | 左移滑动 |
| | | `slideright` | 右移滑动 |
| | | `slideup` | 上移滑动 |
| | | `slidedown` | 下移滑动 |
| | | `smoothleft` | 平滑左移 |
| | | `smoothright` | 平滑右移 |
| | | `smoothup` | 平滑上移 |
| | | `smoothdown` | 平滑下移 |
| 擦除类 | ✨ | `wipeleft` | 左擦除 |
| | | `wiperight` | 右擦除 |
| | | `wipeup` | 上擦除 |
| | | `wipedown` | 下擦除 |
| 几何类 | ⭕ | `circleopen` | 大圆盘展开 |
| | | `circleclose` | 大圆盘收缩 |
| | | `radial` | 径向擦除 |
| | | `circlecrop` | 圆形裁剪 |
| | | `rectcrop` | 矩形裁剪 |
| 切片类 | ✂️ | `hlslice` | 水平左切片 |
| | | `hrslice` | 水平右切片 |
| | | `vuslice` | 垂直上切片 |
| | | `vdslice` | 垂直下切片 |

### 待扩展：自定义转场 (需组合滤镜链)

| 分类 | 图标 | 转场 ID | 中文名 | 实现方式 |
|------|------|---------|--------|----------|
| 缩放类 | 🔍 | `zoomin` | 放大淡出 | zoompan + xfade=fade |
| | | `zoomin_left` | 放大左移动 | zoompan + xfade=fade |
| | | `zoomout` | 缩小淡出 | zoompan + xfade=fade |
| 翻页类 | ↩️ | `page_peel_tr` | 向右翻页 | rotate + xfade=slideright |

## 架构设计

### 数据流

```
用户输入 (CLI args)
         │
         ▼
    cli.py (Typer root app, --json flag)
         │
         ├──► video/commands.py ──► engine/video.py
         │                              │
         ├──► probe.py                  ├──► typed-ffmpeg (构建滤镜图)
         │                              │         │
         │                              │         ▼
         │                              │    FFmpeg 进程 (实际编码)
         │                              │
         │                              ▼
         └──────────────────────► output.py
                                  (JSON / Rich 双模式输出)
```

### 模块职责

| 模块 | 职责 |
|------|------|
| `cli.py` | Typer root app，`--json` 全局 flag，子命令组注册（video、probe） |
| `output.py` | 统一输出层：`emit()` / `emit_table()` / `emit_error()` |
| `video/commands.py` | video 子命令组：`transition`（转场合成）、`list`（列出转场效果） |
| `engine/video.py` | typed-ffmpeg xfade 滤镜链构建 + acrossfade 音频同步 |
| `transitions.py` | 转场元数据定义：Enum 分类、中文名、参数预设 |
| `probe.py` | ffprobe 封装，读取视频/音频元信息 |

## 依赖

```toml
[build-system]
requires = ["setuptools>=68.0", "setuptools-scm"]
build-backend = "setuptools.build_meta"

[project]
name = "auv-cutter"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
    "typed-ffmpeg>=4.0.0",
    "typer>=0.12.0",
    "rich>=13.0.0",
]

[project.scripts]
auv = "auv_cutter.cli:app"

[tool.setuptools.packages.find]
where = ["src"]
```

系统依赖：FFmpeg（已安装 8.0.1）。

## 后续迭代路线

| 优先级 | 内容 |
|--------|------|
| P1 | 扩展全部 20+ 内置 xfade 转场（滑动、擦除、几何、切片类） |
| P2 | 视频流预处理（自动对齐 scale/fps/pixel format） |
| P3 | 错误处理增强（文件格式校验、FFmpeg 错误友好提示） |
| P4 | 自定义组合转场（zoompan、rotate） |
| P5 | engine/base.py 抽象基类 + audio 子命令 |
| P6 | TUI 模式（Textual） |

## 验证方案

```bash
# 1. Agent 模式 — 列出转场
auv video list --json

# 2. Agent 模式 — 执行内置转场
auv video transition a.mp4 b.mp4 out.mp4 --type fade --duration 1.0 --json

# 3. Human 模式 — 执行转场
auv video transition a.mp4 b.mp4 out.mp4 --type fadeblack

# 4. 查看媒体文件信息
auv probe video.mp4 --json
```
