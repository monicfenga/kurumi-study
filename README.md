# 胡桃的自习室

七濑胡桃（Menhera-chan）主题的 Windows 桌面自习软件。无边框小窗，胡桃陪你番茄钟、打卡、聊天。

技术形态：Python 宿主（pywebview + WebView2）加载单页 `study.html`，打包为单文件 exe，免装 Python。

## 功能

- **番茄钟**：专注/休息时长可调，环形进度；另有正计时秒表模式
- **任务清单**：今日待办，勾选完成
- **打卡墙**：日历打卡 + 连续天数
- **好感度 / 相处天数**：随使用成长
- **聊天**：胡桃会说话——可接 OpenAI 兼容 API（在设置里填 endpoint / model / key），不填则走内置本地台词
- **白噪音 / 音效 / 系统通知**：专注结束提醒
- **严格模式**：专注中胡桃盯着你
- **周统计**：近 7 天专注时长
- **分享图**：一键生成「我和胡桃的自习室」纪念图，存到下载文件夹
- **窗口置顶 / 开机自启**：Alt+Space 呼出系统菜单

## 运行要求

- Windows 10 / 11（需 WebView2 Runtime，系统一般自带）
- exe 版无需安装 Python

## 从源码运行

```bash
python -m venv .venv
.venv/Scripts/pip install pywebview
.venv/Scripts/python study/kurumi_study.py
```

要求 Python 3.11+。直接运行时贴纸从仓库根 `assets/stickers/` 读取（源码里有目录回退逻辑）。

## 编译 exe

一键脚本（仓库根目录执行）：

```bash
python -m venv .venv
.venv/Scripts/pip install pywebview pyinstaller
python build.py
```

产物：`dist/胡桃的自习室.exe`（约 16 MB）。

等价的手动命令：

```bash
.venv/Scripts/pyinstaller --onefile --windowed --name "胡桃的自习室" \
  --add-data "study/study.html;." \
  --add-data "assets/stickers;assets/stickers" \
  study/kurumi_study.py
```

要点：`--onefile`（运行时解包到 `_MEI` 临时目录，退出时自动清理）；`--windowed`（无控制台黑窗）；`study.html` 与贴纸目录必须随包打入。

## 数据与配置

都在 exe 同目录（源码运行时在 `study/` 下）：

| 文件 | 说明 |
|---|---|
| `自习室存档.json` | 打卡、番茄、好感度等进度 |
| `自习室配置.json` | AI endpoint / model / **apiKey**、暗色等设置——含密钥，勿外传 |
| `.kurumi_meipass` | 上次解包目录记录，下次启动时自动清理 |

删掉存档文件即重置数据。

## 目录结构

```
├─ build.py               # 一键编译脚本
├─ assets/stickers/       # 胡桃表情贴纸（打包时随 exe 打入）
├─ study/
│  ├─ kurumi_study.py     # Python 宿主：窗口、API、聊天、进程清理
│  ├─ study.html          # 全部 UI（单页，无外部依赖）
│  └─ RESEARCH.md         # 功能调研笔记
├─ web/                   # 网页版专题站源码（浏览器可玩的阉割版，无 AI 功能）
│  ├─ index.html          # 专题页（线上：menherachanfans.eu.org/stuffs-kurumi_desktop/）
│  └─ study.html          # 纯网页体验版
└─ docs/                  # 软文及其配图素材
```

exe 为编译产物不进仓库；最新版本下载地址：<https://menherachanfans.eu.org/study-app/%E6%AB%A8%E6%A1%83%E7%9A%84%E8%87%AA%E4%B9%A0%E5%AE%A4.exe>

## 版权声明

七濑胡桃（Menhera-chan）角色形象及贴纸版权归 **JOYNET LLC.** 所有。本项目为非官方粉丝作品，仅作学习用途、非商业使用。AI 聊天功能所需的 API 服务由使用者自行提供与配置。
