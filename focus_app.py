#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OneScreenFocus — 多显示器专注程序
功能：按 F10 进入/退出专注模式，未选中的屏幕会被黑色半透明蒙层覆盖。
技术栈：Python 标准库（tkinter + ctypes）
环境要求：Windows + Python 3.x
"""

import tkinter as tk
from tkinter import messagebox
import ctypes
from ctypes import wintypes
import sys
import math

# -------------------- Windows API 常量与类型 --------------------
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

WM_HOTKEY = 0x0312
GWL_WNDPROC = -4
MOD_NONE = 0x0000
VK_F10 = 0x79
MONITORINFOF_PRIMARY = 1

LONG_PTR = ctypes.c_int64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_long
LRESULT = LONG_PTR

user32.SetWindowLongPtrW.restype = LONG_PTR
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, wintypes.INT, ctypes.c_void_p]

user32.CallWindowProcW.restype = LRESULT
user32.CallWindowProcW.argtypes = [
    LONG_PTR,
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
]

user32.RegisterHotKey.restype = wintypes.BOOL
user32.RegisterHotKey.argtypes = [
    wintypes.HWND,
    wintypes.INT,
    wintypes.UINT,
    wintypes.UINT,
]

user32.UnregisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, wintypes.INT]

user32.GetMonitorInfoW.restype = wintypes.BOOL
user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, wintypes.LPVOID]

user32.EnumDisplayMonitors.restype = wintypes.BOOL
user32.EnumDisplayMonitors.argtypes = [
    wintypes.HDC,
    wintypes.LPVOID,
    wintypes.LPVOID,
    wintypes.LPARAM,
]


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", wintypes.DWORD),
    ]


WNDPROC = ctypes.WINFUNCTYPE(
    LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
)


# -------------------- 显示器枚举 --------------------
def get_monitors():
    monitors = []

    def proc(hMonitor, hdcMonitor, lprcMonitor, dwData):
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if user32.GetMonitorInfoW(hMonitor, ctypes.byref(mi)):
            monitors.append(
                {
                    "x": mi.rcMonitor.left,
                    "y": mi.rcMonitor.top,
                    "w": mi.rcMonitor.right - mi.rcMonitor.left,
                    "h": mi.rcMonitor.bottom - mi.rcMonitor.top,
                    "primary": bool(mi.dwFlags & MONITORINFOF_PRIMARY),
                }
            )
        return True

    MONITORENUMPROC = ctypes.WINFUNCTYPE(
        wintypes.BOOL,
        wintypes.HMONITOR,
        wintypes.HDC,
        ctypes.POINTER(RECT),
        wintypes.LPARAM,
    )
    user32.EnumDisplayMonitors(None, None, MONITORENUMPROC(proc), 0)
    return monitors


# -------------------- UI 辅助 --------------------
ACCENT = "#4ecdc4"
BG_DARK = "#1e1e1e"
BG_CARD = "#2a2a2a"
FG_LIGHT = "#e0e0e0"
FG_DIM = "#999999"
BORDER_SELECTED = ACCENT
BORDER_NORMAL = "#444444"


class RoundedButton(tk.Canvas):
    """圆角按钮（基于 Canvas）"""

    def __init__(
        self, parent, text, command=None, width=180, height=44, radius=8, **kwargs
    ):
        super().__init__(
            parent, width=width, height=height, bg=BG_DARK, highlightthickness=0
        )
        self.text = text
        self.command = command
        self.radius = radius
        self.width = width
        self.height = height
        self.hover = False
        self._enabled = True

        self.id_bg = None
        self.id_text = None
        self.draw()

        self.bind("<Enter>", lambda _e: self.set_hover(True))
        self.bind("<Leave>", lambda _e: self.set_hover(False))
        self.bind("<Button-1>", self._on_click)

    def draw(self):
        self.delete("all")
        color = "#3dbdb5" if self.hover else ACCENT
        self.id_bg = self._create_rounded_rect(
            2, 2, self.width, self.height, self.radius, fill=color, outline=""
        )
        self.id_text = self.create_text(
            self.width // 2,
            self.height // 2,
            text=self.text,
            fill="#111111",
            font=("Microsoft YaHei UI", 12, "bold"),
        )

    def _create_rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [
            x1 + r,
            y1,
            x2 - r,
            y1,
            x2,
            y1,
            x2,
            y1 + r,
            x2,
            y2 - r,
            x2,
            y2,
            x2 - r,
            y2,
            x1 + r,
            y2,
            x1,
            y2,
            x1,
            y2 - r,
            x1,
            y1 + r,
            x1,
            y1,
        ]
        return self.create_polygon(points, smooth=True, **kwargs)

    def set_hover(self, val):
        self.hover = val
        self.draw()

    def _on_click(self, _e):
        if self._enabled and self.command:
            self.command()

    def set_text(self, text):
        self.text = text
        self.draw()


# -------------------- 专注应用 --------------------
class FocusApp:
    def __init__(self, root):
        self.root = root
        self.root.title("OneScreenFocus")
        self.root.geometry("520x420")
        self.root.configure(bg=BG_DARK)
        self.root.resizable(False, False)

        self.monitors = get_monitors()
        self.focus_mode = False
        self.overlays = []
        self.selected = {i for i, m in enumerate(self.monitors) if m.get("primary")}

        self._build_ui()

        # --- 全局热键 ---
        self.hwnd = wintypes.HWND(self.root.winfo_id())
        self.old_wndproc = None
        self.new_wndproc_fn = None
        self._hotkey_triggered = [0]
        self._setup_hotkey()
        self._poll_hotkey()

        # 关闭时清理
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.refresh_ui()

    def _build_ui(self):
        # 标题
        tk.Label(
            self.root,
            text="OneScreenFocus",
            bg=BG_DARK,
            fg=FG_LIGHT,
            font=("Microsoft YaHei UI", 20, "bold"),
        ).pack(pady=(18, 4))

        tk.Label(
            self.root,
            text="选择要保持亮屏的显示器（1-2 个）",
            bg=BG_DARK,
            fg=FG_DIM,
            font=("Microsoft YaHei UI", 10),
        ).pack(pady=(0, 10))

        # Canvas 区域（显示器示意图）
        self.canvas = tk.Canvas(
            self.root, width=480, height=200, bg=BG_DARK, highlightthickness=0
        )
        self.canvas.pack(pady=10)

        self._draw_monitors()

        # 状态提示
        self.status_label = tk.Label(
            self.root,
            text="按 F10 开始专注，Esc 退出专注",
            bg=BG_DARK,
            fg=FG_DIM,
            font=("Microsoft YaHei UI", 9),
        )
        self.status_label.pack(pady=(4, 10))

        # 大按钮
        self.action_btn = RoundedButton(
            self.root,
            text="开始专注",
            command=self.toggle_focus,
            width=200,
            height=48,
            radius=10,
        )
        self.action_btn.pack(pady=6)

    def _draw_monitors(self):
        self.canvas.delete("all")
        if not self.monitors:
            self.canvas.create_text(
                240,
                100,
                text="未检测到显示器",
                fill=FG_DIM,
                font=("Microsoft YaHei UI", 12),
            )
            return

        # 计算整体包围盒
        min_x = min(m["x"] for m in self.monitors)
        min_y = min(m["y"] for m in self.monitors)
        max_x = max(m["x"] + m["w"] for m in self.monitors)
        max_y = max(m["y"] + m["h"] for m in self.monitors)
        total_w = max_x - min_x or 1
        total_h = max_y - min_y or 1

        # 留边距
        pad = 20
        avail_w = 480 - pad * 2
        avail_h = 200 - pad * 2
        scale = min(avail_w / total_w, avail_h / total_h)

        def to_canvas(m):
            cx = pad + (m["x"] - min_x) * scale
            cy = pad + (m["y"] - min_y) * scale
            cw = m["w"] * scale
            ch = m["h"] * scale
            return cx, cy, cw, ch

        self._monitor_items = []
        for idx, m in enumerate(self.monitors):
            cx, cy, cw, ch = to_canvas(m)
            # 卡片背景
            bg_id = self.canvas.create_rectangle(
                cx, cy, cx + cw, cy + ch, fill=BG_CARD, outline="", tags=f"mon_{idx}"
            )
            # 边框
            border_id = self.canvas.create_rectangle(
                cx,
                cy,
                cx + cw,
                cy + ch,
                fill="",
                outline=BORDER_NORMAL,
                width=3,
                tags=f"mon_{idx}",
            )
            # 序号
            num_id = self.canvas.create_text(
                cx + cw / 2,
                cy + ch / 2 - 10,
                text=str(idx + 1),
                fill=FG_LIGHT,
                font=("Microsoft YaHei UI", 18, "bold"),
                tags=f"mon_{idx}",
            )
            # 分辨率
            res_id = self.canvas.create_text(
                cx + cw / 2,
                cy + ch / 2 + 16,
                text=f"{m['w']}x{m['h']}",
                fill=FG_DIM,
                font=("Microsoft YaHei UI", 9),
                tags=f"mon_{idx}",
            )
            # 主屏标识
            if m.get("primary"):
                prim_id = self.canvas.create_text(
                    cx + cw / 2,
                    cy + ch / 2 + 34,
                    text="主屏",
                    fill=ACCENT,
                    font=("Microsoft YaHei UI", 8),
                    tags=f"mon_{idx}",
                )
                res_id = (res_id, prim_id)

            # 绑定点击
            for tag in {
                f"mon_{idx}",
                bg_id,
                border_id,
                num_id,
                (res_id if isinstance(res_id, tuple) else (num_id,)),
            }:
                # 绑定到标签即可
                pass
            self.canvas.tag_bind(
                f"mon_{idx}", "<Button-1>", lambda _e, i=idx: self._toggle_selection(i)
            )
            self._monitor_items.append(
                {
                    "bg": bg_id,
                    "border": border_id,
                }
            )
        self._update_borders()

    def _toggle_selection(self, idx):
        if idx in self.selected:
            if len(self.selected) > 1:
                self.selected.remove(idx)
        else:
            if len(self.selected) < 2:
                self.selected.add(idx)
            else:
                # 替换最久选中的（这里简单弹掉第一个）
                self.selected.remove(next(iter(self.selected)))
                self.selected.add(idx)
        self._update_borders()

    def _update_borders(self):
        for idx, item in enumerate(self._monitor_items):
            color = BORDER_SELECTED if idx in self.selected else BORDER_NORMAL
            self.canvas.itemconfig(
                item["border"], outline=color, width=4 if idx in self.selected else 3
            )

    def refresh_ui(self):
        if self.focus_mode:
            self.action_btn.set_text("退出专注")
            self.status_label.config(text="专注中 — 按 F10 或 Esc 退出")
        else:
            self.action_btn.set_text("开始专注")
            self.status_label.config(text="按 F10 开始专注，Esc 退出专注")

    def _setup_hotkey(self):
        if not user32.RegisterHotKey(self.hwnd, 1, MOD_NONE, VK_F10):
            messagebox.showwarning(
                "热键注册失败",
                "F10 热键注册失败，可能已被其他程序占用。\n请使用界面按钮控制专注模式。",
            )
            return
        self.new_wndproc_fn = WNDPROC(self._wndproc)
        self.old_wndproc = user32.SetWindowLongPtrW(
            self.hwnd,
            GWL_WNDPROC,
            ctypes.cast(self.new_wndproc_fn, ctypes.c_void_p),
        )

    def _wndproc(self, hwnd, msg, wparam, lparam):
        if msg == WM_HOTKEY:
            self._hotkey_triggered[0] = 1
            return 0
        return user32.CallWindowProcW(self.old_wndproc, hwnd, msg, wparam, lparam)

    def _poll_hotkey(self):
        if self._hotkey_triggered[0]:
            self._hotkey_triggered[0] = 0
            self.toggle_focus()
        self.root.after(50, self._poll_hotkey)

    def toggle_focus(self):
        if self.focus_mode:
            self.exit_focus()
        else:
            self.enter_focus()

    def enter_focus(self):
        if not (1 <= len(self.selected) <= 2):
            messagebox.showwarning("选择错误", "请恰好选择 1-2 个要保持亮屏的显示器。")
            return
        for idx, m in enumerate(self.monitors):
            if idx in self.selected:
                continue
            overlay = tk.Toplevel(self.root)
            overlay.overrideredirect(True)
            overlay.geometry(f"{m['w']}x{m['h']}+{m['x']}+{m['y']}")
            overlay.configure(bg="black")
            overlay.attributes("-topmost", True)
            overlay.attributes("-alpha", 0.82)
            overlay.lift()
            overlay.bind("<Escape>", lambda _e: self.exit_focus())
            self.overlays.append(overlay)
        self.focus_mode = True
        self.root.withdraw()
        self.refresh_ui()

    def exit_focus(self):
        for o in self.overlays:
            o.destroy()
        self.overlays.clear()
        self.focus_mode = False
        self.root.deiconify()
        self.refresh_ui()

    def on_close(self):
        self.exit_focus()
        if self.old_wndproc:
            user32.SetWindowLongPtrW(
                self.hwnd, GWL_WNDPROC, ctypes.c_void_p(self.old_wndproc)
            )
        user32.UnregisterHotKey(self.hwnd, 1)
        self.root.destroy()


# -------------------- 入口 --------------------
if __name__ == "__main__":
    if sys.platform != "win32":
        print("当前程序仅支持 Windows 平台。")
        sys.exit(1)

    root = tk.Tk()
    app = FocusApp(root)
    root.mainloop()
