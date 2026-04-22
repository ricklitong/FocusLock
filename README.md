# FocusLock

**FocusLock** is a lightweight Windows productivity tool for multi-monitor setups. It lets you dim unselected screens, run a pomodoro timer, and keep your focus goal visible — all controlled with a customizable global hotkey.

**FocusLock** 是一款适用于 Windows 多显示器环境的轻量专注工具。它可以遮蔽未选中的屏幕、运行番茄钟倒计时，并记录你的专注目标 —— 一切只需一个可自定义的全局快捷键即可控制。

---

## Features / 功能

- **Multi-monitor overlay** — dim any number of unselected screens with an adjustable black mask.  
  **多显示器遮罩** — 用可调深浅的黑色蒙层遮蔽任意数量的未选中屏幕。
- **Customizable global hotkey** — set your own shortcut (e.g. `F10`, `Ctrl+Shift+L`, `Alt+F2`).  
  **可自定义全局热键** — 自由设定快捷键（如 `F10`、`Ctrl+Shift+L`、`Alt+F2`）。
- **Pomodoro timer** — choose 1 / 15 / 30 min countdown; auto-exits and reminds you when time is up.  
  **番茄钟倒计时** — 支持 1 / 15 / 30 分钟倒计时，时间到自动退出并弹窗提醒。
- **Focus goal input** — write down your current task before locking in.  
  **专注目标输入** — 在锁屏前写下当前待办任务，随时保持目标感。
- **Select All / Invert** — quickly select or invert monitor selection.  
  **全选 / 反选** — 快速全选或反选所有显示器。
- **System tray persistence** — closing the window hides to tray; right-click tray icon to quit.  
  **系统托盘常驻** — 关闭窗口后程序继续在托盘运行，右键托盘图标可彻底退出。
- **Custom icon** — uses a dedicated lock icon for both taskbar and tray.  
  **自定义图标** — 任务栏与托盘均使用专属锁形图标。

---

## Windows Usage / Windows 使用说明

### Option 1: Run the executable (recommended) / 方式一：直接运行可执行文件（推荐）

1. Download `FocusLock_v1.1.0.exe` from the [Releases](../../releases) page.
   从 [Releases](../../releases) 页面下载 `FocusLock_v1.1.0.exe`。
2. Double-click to run. No installation is required.
   双击即可运行，无需安装。
3. Select monitors to keep bright, set your timer and dim level, then press your hotkey to lock in.
   选择要保持亮屏的显示器，设定时长与深浅，按下快捷键开始专注。

### Option 2: Run from source / 方式二：从源码运行

Requires **Python 3.8+** and **Pillow** on Windows.
需要 Windows 上安装 **Python 3.8+** 和 **Pillow**。

```bash
pip install pillow
python focus_app.py
```

### Controls / 操作说明

| Key / 按键 | Action / 动作 |
|---|---|
| Custom hotkey / 自定义热键 | Enter / exit focus mode 进入 / 退出专注模式 |
| `Esc` | Exit focus mode 退出专注模式 |
| Click monitor cards / 点击显示器卡片 | Select which screens stay bright 选择保持亮屏的显示器 |

### Tray behavior / 托盘行为

- **Close window (X)** → hides to system tray (program keeps running).  
  点击窗口关闭（X）→ 隐藏到系统托盘（程序继续运行）。
- **Left-click tray icon** → restore window.  
  左键单击托盘图标 → 恢复主窗口。
- **Right-click tray icon** → show menu (Show / Focus / Quit).  
  右键单击托盘图标 → 显示菜单（显示 / 专注 / 退出）。

---

## Download / 下载

- Latest release: [**FocusLock v1.1.0**](../../releases/tag/v1.1.0)

---

## Changelog / 更新日志

### v1.1.0 (2026-04-22)
- Added customizable global hotkey support
- Added Select All / Invert Selection for monitors
- Dynamic monitor detection (supports any number of screens)
- Fixed taskbar and tray icons (custom lock icon)
- UI improvements and performance optimizations

### v1.0.2 (2026-04-13)
- Renamed to FocusLock
- Added system tray persistence
- Added focus goal input
- New dark UI theme with lock icon

---

## License / 许可

MIT
