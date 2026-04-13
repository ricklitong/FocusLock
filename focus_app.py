#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FocusLock v1.0.2 — 多显示器专注程序
功能：托盘常驻、F10 快速进入/退出专注模式、番茄钟倒计时、目标输入、黑屏深浅调节。
技术栈：Python 标准库（tkinter + ctypes）
环境要求：Windows + Python 3.x
"""

import tkinter as tk
from tkinter import messagebox
import ctypes
from ctypes import wintypes
import sys

# -------------------- Windows API 常量与类型 --------------------
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
shell32 = ctypes.windll.shell32

WM_HOTKEY = 0x0312
GWL_WNDPROC = -4
MOD_NONE = 0x0000
VK_F10 = 0x79
MONITORINFOF_PRIMARY = 1

WM_USER = 0x0400
WM_TRAY = WM_USER + 20
WM_LBUTTONUP = 0x0202
WM_RBUTTONUP = 0x0205
WM_CLOSE = 0x0010

NIM_ADD = 0
NIM_DELETE = 2
NIM_MODIFY = 1
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004

IDI_SHIELD = 32516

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

user32.LoadIconW.restype = wintypes.HICON
user32.LoadIconW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR]

shell32.Shell_NotifyIconW.restype = wintypes.BOOL
shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, wintypes.LPVOID]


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


class NOTIFYICONDATA(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uVersion", wintypes.UINT),
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", ctypes.c_byte * 16),
        ("hBalloonIcon", wintypes.HICON),
    ]


WNDPROC = ctypes.WINFUNCTYPE(
    LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
)
MONITORENUMPROC_TYPE = ctypes.WINFUNCTYPE(
    wintypes.BOOL,
    wintypes.HMONITOR,
    wintypes.HDC,
    ctypes.POINTER(RECT),
    wintypes.LPARAM,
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

    user32.EnumDisplayMonitors(None, None, MONITORENUMPROC_TYPE(proc), 0)
    return monitors


# -------------------- UI 辅助 --------------------
BG_DARK = "#0b0d10"
BG_CARD = "#14171e"
BG_INPUT = "#1b1f27"
ACCENT = "#00d9a3"
ACCENT_DARK = "#00b386"
FG_LIGHT = "#e8eaed"
FG_DIM = "#6e7888"
BORDER_SELECTED = ACCENT
BORDER_NORMAL = "#2a303a"


class RoundedButton(tk.Canvas):
    """圆角按钮（基于 Canvas）"""

    def __init__(self, parent, text, command=None, width=200, height=46, radius=10):
        super().__init__(
            parent, width=width, height=height, bg=BG_DARK, highlightthickness=0
        )
        self.text = text
        self.command = command
        self.radius = radius
        self.width = width
        self.height = height
        self.hover = False
        self.draw()
        self.bind("<Enter>", lambda _e: self.set_hover(True))
        self.bind("<Leave>", lambda _e: self.set_hover(False))
        self.bind("<Button-1>", self._on_click)

    def draw(self):
        self.delete("all")
        color = ACCENT_DARK if self.hover else ACCENT
        self._create_rounded_rect(
            2, 2, self.width, self.height, self.radius, fill=color, outline=""
        )
        self.create_text(
            self.width // 2,
            self.height // 2,
            text=self.text,
            fill=BG_DARK,
            font=("Microsoft YaHei UI", 11, "bold"),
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
        if self.command:
            self.command()

    def set_text(self, text):
        self.text = text
        self.draw()


class ToggleButton(tk.Label):
    """圆角标签按钮"""

    def __init__(self, parent, text, value, var, command=None):
        super().__init__(
            parent, text=text, font=("Microsoft YaHei UI", 9), padx=12, pady=3
        )
        self.value = value
        self.var = var
        self.command = command
        self.bind("<Button-1>", self._select)
        self.refresh()

    def _select(self, _e):
        self.var.set(self.value)
        if self.command:
            self.command()
        self.refresh()

    def refresh(self):
        if self.var.get() == self.value:
            self.config(bg=ACCENT, fg=BG_DARK, cursor="hand2", relief="flat")
        else:
            self.config(bg=BG_CARD, fg=FG_DIM, cursor="hand2", relief="flat")


# -------------------- 专注应用 --------------------
class FocusLockApp:
    def __init__(self, root):
        self.root = root
        self.root.title("FocusLock v1.0.2")
        self.root.geometry("520x640")
        self.root.configure(bg=BG_DARK)
        self.root.resizable(False, False)

        self.monitors = get_monitors()
        self.focus_mode = False
        self.overlays = []
        self.selected = {i for i, m in enumerate(self.monitors) if m.get("primary")}

        # 番茄钟
        self.timer_minutes = tk.IntVar(value=15)
        self.timer_remaining = 0
        self.timer_id = None

        # 黑屏深浅
        self.alpha = tk.DoubleVar(value=0.82)

        # 托盘
        self.tray_icon_added = False
        self.tray_menu = None
        self._quitting = False

        self._build_ui()

        # --- 全局热键 ---
        self.hwnd = wintypes.HWND(self.root.winfo_id())
        self.old_wndproc = None
        self.new_wndproc_fn = None
        self._hotkey_triggered = [0]
        self._setup_hotkey()
        self._poll_hotkey()

        # 关闭时隐藏到托盘
        self.root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        self.refresh_ui()

    # ========== UI ==========
    def _build_ui(self):
        # 锁图标 + 标题（Canvas 绘制）
        header = tk.Canvas(
            self.root, width=520, height=90, bg=BG_DARK, highlightthickness=0
        )
        header.pack(pady=(10, 0))
        self._draw_lock_icon(header, 260, 36)
        header.create_text(
            260,
            72,
            text="FocusLock",
            fill=FG_LIGHT,
            font=("Microsoft YaHei UI", 18, "bold"),
        )

        # 显示器图
        self.canvas = tk.Canvas(
            self.root, width=480, height=170, bg=BG_DARK, highlightthickness=0
        )
        self.canvas.pack(pady=(4, 6))
        self._draw_monitors()

        # 目标输入
        goal_frame = tk.Frame(self.root, bg=BG_DARK)
        goal_frame.pack(fill="x", padx=30, pady=(6, 8))
        tk.Label(
            goal_frame,
            text="当前专注目标",
            bg=BG_DARK,
            fg=FG_DIM,
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w")
        self.goal_entry = tk.Entry(
            goal_frame,
            bg=BG_INPUT,
            fg=FG_LIGHT,
            insertbackground=ACCENT,
            relief="flat",
            font=("Microsoft YaHei UI", 11),
            highlightthickness=1,
            highlightcolor=ACCENT,
            highlightbackground=BORDER_NORMAL,
        )
        self.goal_entry.pack(fill="x", pady=(4, 0), ipady=6)
        self.goal_entry.insert(0, "")

        # 选项区
        opts_frame = tk.Frame(self.root, bg=BG_DARK)
        opts_frame.pack(fill="x", padx=30, pady=(6, 4))

        # 番茄钟选择
        tk.Label(
            opts_frame,
            text="番茄钟时长：",
            bg=BG_DARK,
            fg=FG_DIM,
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w")
        time_frame = tk.Frame(opts_frame, bg=BG_DARK)
        time_frame.pack(anchor="w", pady=(4, 10))
        for mins, label in [(1, "1 分钟"), (15, "15 分钟"), (30, "30 分钟")]:
            btn = ToggleButton(
                time_frame, label, mins, self.timer_minutes, command=self.refresh_ui
            )
            btn.pack(side="left", padx=(0, 8))
            self.timer_minutes.trace_add("write", lambda *_a, b=btn: b.refresh())

        # 黑屏深浅滑块
        tk.Label(
            opts_frame,
            text="黑屏深浅：",
            bg=BG_DARK,
            fg=FG_DIM,
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w")
        slider_frame = tk.Frame(opts_frame, bg=BG_DARK)
        slider_frame.pack(fill="x", pady=(2, 6))
        self.alpha_scale = tk.Scale(
            slider_frame,
            from_=0.30,
            to=0.95,
            resolution=0.01,
            orient="horizontal",
            length=340,
            showvalue=False,
            troughcolor=BG_CARD,
            bg=BG_DARK,
            highlightthickness=0,
            activebackground=ACCENT,
            variable=self.alpha,
            command=lambda _v: self._update_alpha_label(),
        )
        self.alpha_scale.pack(side="left")
        self.alpha_label = tk.Label(
            slider_frame,
            text="82%",
            bg=BG_DARK,
            fg=FG_LIGHT,
            font=("Microsoft YaHei UI", 9),
            width=4,
        )
        self.alpha_label.pack(side="left", padx=(8, 0))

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
            width=220,
            height=48,
            radius=12,
        )
        self.action_btn.pack(pady=4)

        # 底部提示
        tk.Label(
            self.root,
            text="程序关闭后将隐藏到系统托盘",
            bg=BG_DARK,
            fg="#4a5260",
            font=("Microsoft YaHei UI", 8),
        ).pack(pady=(10, 0))

    def _draw_lock_icon(self, canvas, cx, cy):
        """绘制一个极简锁形图案"""
        r = 14
        # 锁钩（弧线）
        canvas.create_arc(
            cx - r,
            cy - r - 6,
            cx + r,
            cy + r - 6,
            start=0,
            extent=180,
            style="arc",
            outline=ACCENT,
            width=3,
        )
        # 锁体（圆角矩形）
        w, h = 22, 18
        canvas.create_rectangle(
            cx - w / 2, cy - 2, cx + w / 2, cy + h - 2, fill=ACCENT, outline="", width=0
        )
        # 钥匙孔
        canvas.create_oval(cx - 2, cy + 4, cx + 2, cy + 10, fill=BG_DARK, outline="")

    def _update_alpha_label(self):
        val = int(self.alpha.get() * 100)
        self.alpha_label.config(text=f"{val}%")

    def _draw_monitors(self):
        self.canvas.delete("all")
        if not self.monitors:
            self.canvas.create_text(
                240,
                85,
                text="未检测到显示器",
                fill=FG_DIM,
                font=("Microsoft YaHei UI", 12),
            )
            return

        min_x = min(m["x"] for m in self.monitors)
        min_y = min(m["y"] for m in self.monitors)
        max_x = max(m["x"] + m["w"] for m in self.monitors)
        max_y = max(m["y"] + m["h"] for m in self.monitors)
        total_w = max_x - min_x or 1
        total_h = max_y - min_y or 1

        pad = 18
        avail_w = 480 - pad * 2
        avail_h = 170 - pad * 2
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
            bg_id = self.canvas.create_rectangle(
                cx, cy, cx + cw, cy + ch, fill=BG_CARD, outline="", tags=f"mon_{idx}"
            )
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
            self.canvas.create_text(
                cx + cw / 2,
                cy + ch / 2 - 10,
                text=str(idx + 1),
                fill=FG_LIGHT,
                font=("Microsoft YaHei UI", 17, "bold"),
                tags=f"mon_{idx}",
            )
            self.canvas.create_text(
                cx + cw / 2,
                cy + ch / 2 + 13,
                text=f"{m['w']}x{m['h']}",
                fill=FG_DIM,
                font=("Microsoft YaHei UI", 9),
                tags=f"mon_{idx}",
            )
            if m.get("primary"):
                self.canvas.create_text(
                    cx + cw / 2,
                    cy + ch / 2 + 30,
                    text="主屏",
                    fill=ACCENT,
                    font=("Microsoft YaHei UI", 8),
                    tags=f"mon_{idx}",
                )
            self.canvas.tag_bind(
                f"mon_{idx}", "<Button-1>", lambda _e, i=idx: self._toggle_selection(i)
            )
            self._monitor_items.append({"bg": bg_id, "border": border_id})
        self._update_borders()

    def _toggle_selection(self, idx):
        if idx in self.selected:
            if len(self.selected) > 1:
                self.selected.remove(idx)
        else:
            if len(self.selected) < 2:
                self.selected.add(idx)
            else:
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
        mins = self.timer_minutes.get()
        if self.focus_mode:
            if self.timer_remaining > 0:
                mm, ss = divmod(self.timer_remaining, 60)
                self.status_label.config(
                    text=f"专注中 — 剩余 {mm:02d}:{ss:02d} | 按 F10 或 Esc 退出"
                )
                self.action_btn.set_text("退出专注")
            else:
                self.status_label.config(text="专注中 — 按 F10 或 Esc 退出")
                self.action_btn.set_text("退出专注")
        else:
            self.status_label.config(text="按 F10 开始专注，Esc 退出专注")
            self.action_btn.set_text(f"开始专注（{mins} 分钟）")

    # ========== 热键 ==========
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
        if msg == WM_CLOSE:
            self.hide_to_tray()
            return 0
        if msg == WM_TRAY:
            if lparam == WM_LBUTTONUP:
                self.show_from_tray()
            elif lparam == WM_RBUTTONUP:
                self._show_tray_menu()
            return 0
        return user32.CallWindowProcW(self.old_wndproc, hwnd, msg, wparam, lparam)

    def _poll_hotkey(self):
        if self._hotkey_triggered[0]:
            self._hotkey_triggered[0] = 0
            self.toggle_focus()
        self.root.after(50, self._poll_hotkey)

    # ========== 托盘 ==========
    def _add_tray_icon(self):
        if self.tray_icon_added:
            return
        nid = NOTIFYICONDATA()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATA)
        nid.hWnd = self.hwnd
        nid.uID = 1
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = WM_TRAY
        nid.hIcon = user32.LoadIconW(None, ctypes.c_wchar_p(chr(IDI_SHIELD)))
        nid.szTip = "FocusLock"
        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
        self.tray_icon_added = True

    def _remove_tray_icon(self):
        if not self.tray_icon_added:
            return
        nid = NOTIFYICONDATA()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATA)
        nid.hWnd = self.hwnd
        nid.uID = 1
        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
        self.tray_icon_added = False

    def hide_to_tray(self):
        self._add_tray_icon()
        self.root.withdraw()

    def show_from_tray(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _show_tray_menu(self):
        menu = tk.Menu(
            self.root,
            tearoff=0,
            bg=BG_CARD,
            fg=FG_LIGHT,
            activebackground=ACCENT,
            activeforeground=BG_DARK,
        )
        menu.add_command(label="显示 FocusLock", command=self.show_from_tray)
        menu.add_command(label="开始 / 退出专注", command=self.toggle_focus)
        menu.add_separator()
        menu.add_command(label="退出", command=self._quit_app)
        try:
            menu.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())
        finally:
            menu.grab_release()

    def _quit_app(self):
        self._quitting = True
        self.exit_focus()
        self._remove_tray_icon()
        if self.old_wndproc:
            user32.SetWindowLongPtrW(
                self.hwnd, GWL_WNDPROC, ctypes.c_void_p(self.old_wndproc)
            )
        user32.UnregisterHotKey(self.hwnd, 1)
        self.root.destroy()

    # ========== 专注逻辑 ==========
    def toggle_focus(self):
        if self.focus_mode:
            self.exit_focus()
        else:
            self.enter_focus()

    def enter_focus(self):
        if not (1 <= len(self.selected) <= 2):
            messagebox.showwarning("选择错误", "请恰好选择 1-2 个要保持亮屏的显示器。")
            return
        alpha_val = self.alpha.get()
        for idx, m in enumerate(self.monitors):
            if idx in self.selected:
                continue
            overlay = tk.Toplevel(self.root)
            overlay.overrideredirect(True)
            overlay.geometry(f"{m['w']}x{m['h']}+{m['x']}+{m['y']}")
            overlay.configure(bg="black")
            overlay.attributes("-topmost", True)
            overlay.attributes("-alpha", alpha_val)
            overlay.lift()
            overlay.bind("<Escape>", lambda _e: self.exit_focus())
            self.overlays.append(overlay)
        self.focus_mode = True
        self.root.withdraw()
        self._start_timer()
        self.refresh_ui()

    def exit_focus(self):
        self._cancel_timer()
        for o in self.overlays:
            o.destroy()
        self.overlays.clear()
        self.focus_mode = False
        self.root.deiconify()
        self.refresh_ui()

    def _start_timer(self):
        self.timer_remaining = self.timer_minutes.get() * 60
        self._tick_timer()

    def _tick_timer(self):
        if not self.focus_mode:
            return
        if self.timer_remaining <= 0:
            self.exit_focus()
            messagebox.showinfo("时间到", "倒计时结束，起来喝水走动一下吧！")
            return
        self.timer_remaining -= 1
        self.refresh_ui()
        self.timer_id = self.root.after(1000, self._tick_timer)

    def _cancel_timer(self):
        if self.timer_id:
            try:
                self.root.after_cancel(self.timer_id)
            except Exception:
                pass
            self.timer_id = None
        self.timer_remaining = 0


# -------------------- 入口 --------------------
if __name__ == "__main__":
    if sys.platform != "win32":
        print("当前程序仅支持 Windows 平台。")
        sys.exit(1)

    root = tk.Tk()
    app = FocusLockApp(root)
    root.mainloop()
