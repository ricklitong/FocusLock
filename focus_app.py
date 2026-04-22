#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FocusLock v1.2.0 — 多显示器专注程序
功能：可自定义全局热键、番茄钟倒计时、目标输入、黑屏深浅调节、动态显示器选择。
技术栈：Python 标准库 + tkinter + ctypes + Pillow
环境要求：Windows + Python 3.x
"""

from __future__ import annotations

import ctypes
import sys
import tkinter as tk
from ctypes import wintypes
from pathlib import Path
from tkinter import messagebox

from PIL import Image, ImageTk


VERSION = "v1.2.0"
APP_NAME = f"FocusLock {VERSION}"
BASE_DIR = Path(__file__).resolve().parent
ICON_PATH = BASE_DIR / "assets" / "icon.png"


# -------------------- Windows API 常量与类型 --------------------
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
shell32 = ctypes.windll.shell32
gdi32 = ctypes.windll.gdi32

WM_HOTKEY = 0x0312
WM_CLOSE = 0x0010
WM_SETICON = 0x0080
WM_USER = 0x0400
WM_TRAY = WM_USER + 20
WM_LBUTTONUP = 0x0202
WM_RBUTTONUP = 0x0205

ICON_SMALL = 0
ICON_BIG = 1

GWL_WNDPROC = -4
HOTKEY_ID = 1001

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NONE = 0x0000

VK_F10 = 0x79
VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12
VK_ESCAPE = 0x1B
VK_LWIN = 0x5B
VK_RWIN = 0x5C

MONITORINFOF_PRIMARY = 1

NIM_ADD = 0
NIM_MODIFY = 1
NIM_DELETE = 2
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004

BI_RGB = 0
DIB_RGB_COLORS = 0

LONG_PTR = ctypes.c_int64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_long
LRESULT = LONG_PTR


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


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class RGBQUAD(ctypes.Structure):
    _fields_ = [
        ("rgbBlue", wintypes.BYTE),
        ("rgbGreen", wintypes.BYTE),
        ("rgbRed", wintypes.BYTE),
        ("rgbReserved", wintypes.BYTE),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", RGBQUAD * 1)]


class ICONINFO(ctypes.Structure):
    _fields_ = [
        ("fIcon", wintypes.BOOL),
        ("xHotspot", wintypes.DWORD),
        ("yHotspot", wintypes.DWORD),
        ("hbmMask", wintypes.HBITMAP),
        ("hbmColor", wintypes.HBITMAP),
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

user32.CreateIconIndirect.restype = wintypes.HICON
user32.CreateIconIndirect.argtypes = [ctypes.POINTER(ICONINFO)]

user32.DestroyIcon.restype = wintypes.BOOL
user32.DestroyIcon.argtypes = [wintypes.HICON]

user32.SendMessageW.restype = LRESULT
user32.SendMessageW.argtypes = [
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
]

user32.GetAsyncKeyState.restype = wintypes.SHORT
user32.GetAsyncKeyState.argtypes = [wintypes.INT]

shell32.Shell_NotifyIconW.restype = wintypes.BOOL
shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, wintypes.LPVOID]

gdi32.CreateDIBSection.restype = wintypes.HBITMAP
gdi32.CreateDIBSection.argtypes = [
    wintypes.HDC,
    ctypes.POINTER(BITMAPINFO),
    wintypes.UINT,
    ctypes.POINTER(ctypes.c_void_p),
    wintypes.HANDLE,
    wintypes.DWORD,
]

gdi32.CreateBitmap.restype = wintypes.HBITMAP
gdi32.CreateBitmap.argtypes = [
    wintypes.INT,
    wintypes.INT,
    wintypes.UINT,
    wintypes.UINT,
    wintypes.LPCVOID,
]

gdi32.DeleteObject.restype = wintypes.BOOL
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]


# -------------------- UI 主题 --------------------
BG_DARK = "#0b0d10"
BG_CARD = "#14171e"
BG_CARD_ALT = "#10141a"
BG_INPUT = "#1b1f27"
ACCENT = "#00d9a3"
ACCENT_DARK = "#00b386"
FG_LIGHT = "#e8eaed"
FG_MID = "#a8b0bb"
FG_DIM = "#6e7888"
BORDER_NORMAL = "#2a303a"
BORDER_SELECTED = ACCENT
WARNING = "#ffb020"

ICON_RESAMPLE = Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS

KEYSYM_TO_VK = {
    "BackSpace": 0x08,
    "Tab": 0x09,
    "Return": 0x0D,
    "Pause": 0x13,
    "Caps_Lock": 0x14,
    "Escape": 0x1B,
    "space": 0x20,
    "Prior": 0x21,
    "Next": 0x22,
    "End": 0x23,
    "Home": 0x24,
    "Left": 0x25,
    "Up": 0x26,
    "Right": 0x27,
    "Down": 0x28,
    "Insert": 0x2D,
    "Delete": 0x2E,
    "Print": 0x2C,
    "Scroll_Lock": 0x91,
    "Num_Lock": 0x90,
    "minus": 0xBD,
    "equal": 0xBB,
    "comma": 0xBC,
    "period": 0xBE,
    "slash": 0xBF,
    "backslash": 0xDC,
    "semicolon": 0xBA,
    "apostrophe": 0xDE,
    "bracketleft": 0xDB,
    "bracketright": 0xDD,
    "grave": 0xC0,
}

VK_DISPLAY_NAMES = {
    0x08: "Backspace",
    0x09: "Tab",
    0x0D: "Enter",
    0x13: "Pause",
    0x14: "Caps Lock",
    0x1B: "Esc",
    0x20: "Space",
    0x21: "Page Up",
    0x22: "Page Down",
    0x23: "End",
    0x24: "Home",
    0x25: "Left",
    0x26: "Up",
    0x27: "Right",
    0x28: "Down",
    0x2C: "Print Screen",
    0x2D: "Insert",
    0x2E: "Delete",
    0x5B: "Win",
    0x5C: "Win",
    0x90: "Num Lock",
    0x91: "Scroll Lock",
    0xBA: ";",
    0xBB: "=",
    0xBC: ",",
    0xBD: "-",
    0xBE: ".",
    0xBF: "/",
    0xC0: "`",
    0xDB: "[",
    0xDC: "\\",
    0xDD: "]",
    0xDE: "'",
}

MODIFIER_KEYSYMS = {
    "Shift_L",
    "Shift_R",
    "Control_L",
    "Control_R",
    "Alt_L",
    "Alt_R",
    "Super_L",
    "Super_R",
    "Win_L",
    "Win_R",
}


# -------------------- 显示器枚举 --------------------
def get_monitors() -> list[dict[str, int | bool]]:
    monitors: list[dict[str, int | bool]] = []

    def proc(h_monitor, _hdc_monitor, _lprc_monitor, _dw_data):
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if user32.GetMonitorInfoW(h_monitor, ctypes.byref(info)):
            monitors.append(
                {
                    "x": info.rcMonitor.left,
                    "y": info.rcMonitor.top,
                    "w": info.rcMonitor.right - info.rcMonitor.left,
                    "h": info.rcMonitor.bottom - info.rcMonitor.top,
                    "primary": bool(info.dwFlags & MONITORINFOF_PRIMARY),
                }
            )
        return True

    callback = MONITORENUMPROC_TYPE(proc)
    user32.EnumDisplayMonitors(None, None, callback, 0)
    return monitors


def pil_image_to_hicon(image: Image.Image) -> wintypes.HICON:
    image = image.convert("RGBA")
    width, height = image.size
    bitmap_info = BITMAPINFO()
    bitmap_info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bitmap_info.bmiHeader.biWidth = width
    bitmap_info.bmiHeader.biHeight = -height
    bitmap_info.bmiHeader.biPlanes = 1
    bitmap_info.bmiHeader.biBitCount = 32
    bitmap_info.bmiHeader.biCompression = BI_RGB

    bits_ptr = ctypes.c_void_p()
    color_bitmap = gdi32.CreateDIBSection(
        None,
        ctypes.byref(bitmap_info),
        DIB_RGB_COLORS,
        ctypes.byref(bits_ptr),
        None,
        0,
    )
    if not color_bitmap or not bits_ptr.value:
        raise ctypes.WinError()

    bgra_data = image.tobytes("raw", "BGRA")
    ctypes.memmove(bits_ptr.value, bgra_data, len(bgra_data))

    mask_row_bytes = ((width + 31) // 32) * 4
    mask_bits = (ctypes.c_ubyte * (mask_row_bytes * height))()
    mask_bitmap = gdi32.CreateBitmap(width, height, 1, 1, mask_bits)
    if not mask_bitmap:
        gdi32.DeleteObject(color_bitmap)
        raise ctypes.WinError()

    icon_info = ICONINFO()
    icon_info.fIcon = True
    icon_info.xHotspot = 0
    icon_info.yHotspot = 0
    icon_info.hbmMask = mask_bitmap
    icon_info.hbmColor = color_bitmap
    icon_handle = user32.CreateIconIndirect(ctypes.byref(icon_info))

    gdi32.DeleteObject(color_bitmap)
    gdi32.DeleteObject(mask_bitmap)

    if not icon_handle:
        raise ctypes.WinError()
    return icon_handle


def open_icon_image(size: tuple[int, int]) -> Image.Image:
    with Image.open(ICON_PATH) as raw:
        return raw.convert("RGBA").resize(size, ICON_RESAMPLE)


def key_is_pressed(vk_code: int) -> bool:
    return bool(user32.GetAsyncKeyState(vk_code) & 0x8000)


# -------------------- UI 组件 --------------------
class AccentButton(tk.Canvas):
    def __init__(
        self,
        parent,
        text,
        command=None,
        width=140,
        height=38,
        radius=12,
        fill=ACCENT,
        hover_fill=ACCENT_DARK,
        text_color=BG_DARK,
        outline="",
    ):
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=parent.cget("bg"),
            highlightthickness=0,
            bd=0,
        )
        self.command = command
        self.radius = radius
        self.width = width
        self.height = height
        self.fill = fill
        self.hover_fill = hover_fill
        self.text_color = text_color
        self.outline = outline
        self.text = text
        self.hover = False
        self.draw()
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<Button-1>", self._on_click)

    def _create_rounded_rect(self, x1, y1, x2, y2, radius, **kwargs):
        points = [
            x1 + radius,
            y1,
            x2 - radius,
            y1,
            x2,
            y1,
            x2,
            y1 + radius,
            x2,
            y2 - radius,
            x2,
            y2,
            x2 - radius,
            y2,
            x1 + radius,
            y2,
            x1,
            y2,
            x1,
            y2 - radius,
            x1,
            y1 + radius,
            x1,
            y1,
        ]
        return self.create_polygon(points, smooth=True, **kwargs)

    def draw(self):
        self.delete("all")
        fill = self.hover_fill if self.hover else self.fill
        self._create_rounded_rect(
            2,
            2,
            self.width - 2,
            self.height - 2,
            self.radius,
            fill=fill,
            outline=self.outline,
            width=1 if self.outline else 0,
        )
        self.create_text(
            self.width // 2,
            self.height // 2,
            text=self.text,
            fill=self.text_color,
            font=("Microsoft YaHei UI", 10, "bold"),
        )

    def _set_hover(self, state):
        self.hover = state
        self.draw()

    def _on_click(self, _event):
        if self.command:
            self.command()

    def set_text(self, text):
        self.text = text
        self.draw()


class ToggleChip(tk.Label):
    def __init__(self, parent, text, value, variable, on_change=None):
        super().__init__(
            parent,
            text=text,
            font=("Microsoft YaHei UI", 9),
            padx=14,
            pady=6,
            cursor="hand2",
        )
        self.value = value
        self.variable = variable
        self.on_change = on_change
        self.bind("<Button-1>", self._select)
        self.refresh()

    def _select(self, _event):
        self.variable.set(self.value)
        if self.on_change:
            self.on_change()

    def refresh(self):
        active = self.variable.get() == self.value
        self.config(
            bg=ACCENT if active else BG_INPUT,
            fg=BG_DARK if active else FG_MID,
            relief="flat",
            highlightthickness=1,
            highlightbackground=ACCENT if active else BORDER_NORMAL,
            highlightcolor=ACCENT,
        )


# -------------------- 专注应用 --------------------
class FocusLockApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("620x700")
        self.root.configure(bg=BG_DARK)
        # 允许调整大小和最大化
        self.root.resizable(True, True)
        self.root.minsize(500, 600)

        self.focus_mode = False
        self.overlays: list[tk.Toplevel] = []
        self.monitors: list[dict[str, int | bool]] = []
        self.selected: set[int] = set()
        self._monitor_items: list[dict[str, int]] = []
        self._monitor_signature = None
        self._overlay_alpha_cache = None

        self.timer_minutes = tk.IntVar(value=15)
        self.timer_remaining = 0
        self.timer_id = None

        self.alpha = tk.DoubleVar(value=0.82)
        self.alpha_trace_id = None

        self.monitor_summary_var = tk.StringVar(value="正在检测显示器…")
        self.hotkey_display_var = tk.StringVar(value="F10")
        self.status_var = tk.StringVar(value="")
        self.alpha_percent_var = tk.StringVar(value="82%")

        self.tray_icon_added = False
        self._quitting = False

        self.hotkey_config = {"modifiers": MOD_NONE, "vk": VK_F10, "text": "F10"}
        self.hotkey_registered = False
        self.hotkey_capture_active = False
        self._hotkey_triggered = False
        self.hotkey_poll_id = None

        self.root.update_idletasks()
        self.hwnd = wintypes.HWND(self.root.winfo_id())
        self.old_wndproc = None
        self.new_wndproc_fn = None

        self.window_icon_photo = None
        self.header_icon_large = None
        self.header_icon_small = None
        self.window_hicons: list[wintypes.HICON] = []
        self.tray_hicon = None

        self.timer_chips: list[ToggleChip] = []

        # 设置折叠面板状态
        self.settings_expanded = tk.BooleanVar(value=False)

        self._install_window_proc()
        self._load_icons()
        self._build_ui()

        self.alpha_trace_id = self.alpha.trace_add("write", self._on_alpha_changed)
        self.timer_minutes.trace_add("write", self._on_timer_minutes_changed)

        self.refresh_monitors(preserve_selection=False)
        self._update_alpha_label()
        self._apply_hotkey(self.hotkey_config, show_error=True)
        self._poll_hotkey()
        # 关闭直接退出程序
        self.root.protocol("WM_DELETE_WINDOW", self._quit_app)
        self.refresh_ui()

    # ========== 初始化 ==========
    def _install_window_proc(self):
        self.new_wndproc_fn = WNDPROC(self._wndproc)
        self.old_wndproc = user32.SetWindowLongPtrW(
            self.hwnd,
            GWL_WNDPROC,
            ctypes.cast(self.new_wndproc_fn, ctypes.c_void_p),
        )

    def _load_icons(self):
        if not ICON_PATH.exists():
            return
        try:
            self.header_icon_large = ImageTk.PhotoImage(open_icon_image((56, 56)))
            self.header_icon_small = ImageTk.PhotoImage(open_icon_image((18, 18)))
            self.window_icon_photo = ImageTk.PhotoImage(open_icon_image((64, 64)))
            self.root.iconphoto(True, self.window_icon_photo)

            big_hicon = pil_image_to_hicon(open_icon_image((64, 64)))
            small_hicon = pil_image_to_hicon(open_icon_image((32, 32)))
            tray_hicon = pil_image_to_hicon(open_icon_image((32, 32)))
            self.window_hicons = [big_hicon, small_hicon]
            self.tray_hicon = tray_hicon

            user32.SendMessageW(self.hwnd, WM_SETICON, ICON_BIG, big_hicon)
            user32.SendMessageW(self.hwnd, WM_SETICON, ICON_SMALL, small_hicon)
        except Exception:
            self.window_icon_photo = None
            self.header_icon_large = None
            self.header_icon_small = None
            self.window_hicons = []
            self.tray_hicon = None

    # ========== UI ==========
    def _make_card(self, parent):
        card = tk.Frame(
            parent,
            bg=BG_CARD,
            highlightthickness=1,
            highlightbackground=BORDER_NORMAL,
            highlightcolor=ACCENT,
            bd=0,
        )
        return card

    def _build_ui(self):
        container = tk.Frame(self.root, bg=BG_DARK)
        container.pack(fill="both", expand=True, padx=20, pady=18)

        # 顶部折叠设置面板
        settings_header = tk.Frame(container, bg=BG_DARK)
        settings_header.pack(fill="x", pady=(0, 8))
        
        self.settings_toggle_btn = AccentButton(
            settings_header,
            text="⚙ 设置 ▼",
            command=self._toggle_settings,
            width=100,
            height=32,
            radius=8,
            fill=BG_INPUT,
            hover_fill="#232a34",
            text_color=FG_MID,
            outline=BORDER_NORMAL,
        )
        self.settings_toggle_btn.pack(side="left")

        # 设置面板（可折叠）
        self.settings_frame = tk.Frame(container, bg=BG_DARK)
        # 初始不展开，由 _toggle_settings 控制
        
        settings_card = self._make_card(self.settings_frame)
        settings_card.pack(fill="x", pady=(0, 12))
        
        # 热键设置
        hotkey_row = tk.Frame(settings_card, bg=BG_CARD)
        hotkey_row.pack(fill="x", padx=16, pady=(14, 8))
        tk.Label(
            hotkey_row,
            text="全局热键",
            bg=BG_CARD,
            fg=FG_LIGHT,
            font=("Microsoft YaHei UI", 11, "bold"),
        ).pack(side="left")
        tk.Label(
            hotkey_row,
            textvariable=self.hotkey_display_var,
            bg=BG_CARD,
            fg=ACCENT,
            font=("Consolas", 14, "bold"),
        ).pack(side="left", padx=(12, 0))
        
        hotkey_btn_frame = tk.Frame(settings_card, bg=BG_CARD)
        hotkey_btn_frame.pack(fill="x", padx=16, pady=(0, 8))
        tk.Label(
            hotkey_btn_frame,
            text="点击按钮后按下新的组合键（支持 Ctrl / Alt / Shift / Win）",
            bg=BG_CARD,
            fg=FG_DIM,
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w")
        self.hotkey_button = AccentButton(
            hotkey_btn_frame,
            text="点击设置热键",
            command=self.toggle_hotkey_capture,
            width=140,
            height=36,
            radius=10,
        )
        self.hotkey_button.pack(anchor="w", pady=(8, 0))

        # 专注参数设置
        params_frame = tk.Frame(settings_card, bg=BG_CARD)
        params_frame.pack(fill="x", padx=16, pady=(8, 14))
        
        # 番茄钟时长
        tk.Label(
            params_frame,
            text="番茄钟时长",
            bg=BG_CARD,
            fg=FG_DIM,
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w", pady=(0, 6))
        chips = tk.Frame(params_frame, bg=BG_CARD)
        chips.pack(anchor="w")
        for minutes, label in ((1, "1 分钟"), (15, "15 分钟"), (30, "30 分钟")):
            chip = ToggleChip(chips, label, minutes, self.timer_minutes, self.refresh_ui)
            chip.pack(side="left", padx=(0, 8))
            self.timer_chips.append(chip)

        # 黑屏深浅
        tk.Label(
            params_frame,
            text="黑屏深浅",
            bg=BG_CARD,
            fg=FG_DIM,
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w", pady=(12, 6))
        slider_row = tk.Frame(params_frame, bg=BG_CARD)
        slider_row.pack(fill="x")
        self.alpha_scale = tk.Scale(
            slider_row,
            from_=0.30,
            to=0.95,
            resolution=0.01,
            orient="horizontal",
            length=280,
            showvalue=False,
            troughcolor=BG_INPUT,
            bg=BG_CARD,
            fg=FG_LIGHT,
            highlightthickness=0,
            activebackground=ACCENT,
            variable=self.alpha,
            bd=0,
            command=lambda _v: self._update_alpha_label(),
        )
        self.alpha_scale.pack(side="left")
        tk.Label(
            slider_row,
            textvariable=self.alpha_percent_var,
            bg=BG_CARD,
            fg=FG_LIGHT,
            font=("Microsoft YaHei UI", 10, "bold"),
            width=5,
        ).pack(side="left", padx=(10, 0))

        # 主内容区域
        header = self._make_card(container)
        header.pack(fill="x", pady=(0, 14))

        header_inner = tk.Frame(header, bg=BG_CARD)
        header_inner.pack(fill="x", padx=18, pady=18)

        icon_wrap = tk.Frame(header_inner, bg=BG_CARD)
        icon_wrap.pack(side="left")
        if self.header_icon_large:
            tk.Label(icon_wrap, image=self.header_icon_large, bg=BG_CARD).pack()
        else:
            fallback = tk.Canvas(
                icon_wrap,
                width=56,
                height=56,
                bg=BG_CARD,
                highlightthickness=0,
            )
            fallback.pack()
            self._draw_lock_icon(fallback, 28, 28, 1.0)

        title_wrap = tk.Frame(header_inner, bg=BG_CARD)
        title_wrap.pack(side="left", padx=(16, 0), fill="x", expand=True)
        tk.Label(
            title_wrap,
            text="FocusLock",
            bg=BG_CARD,
            fg=FG_LIGHT,
            font=("Microsoft YaHei UI", 22, "bold"),
        ).pack(anchor="w")

        badge = tk.Frame(
            title_wrap,
            bg=BG_CARD_ALT,
            highlightthickness=1,
            highlightbackground="#20323a",
            bd=0,
        )
        badge.pack(anchor="w", pady=(6, 0))
        if self.header_icon_small:
            tk.Label(badge, image=self.header_icon_small, bg=BG_CARD_ALT).pack(
                side="left", padx=(8, 4), pady=4
            )
        tk.Label(
            badge,
            text=f"{VERSION} · 多显示器专注锁定",
            bg=BG_CARD_ALT,
            fg=FG_MID,
            font=("Microsoft YaHei UI", 9),
        ).pack(side="left", padx=(0, 10), pady=4)

        monitor_card = self._make_card(container)
        monitor_card.pack(fill="x", pady=(0, 12))
        tk.Label(
            monitor_card,
            text="显示器",
            bg=BG_CARD,
            fg=FG_LIGHT,
            font=("Microsoft YaHei UI", 12, "bold"),
        ).pack(anchor="w", padx=16, pady=(14, 2))
        tk.Label(
            monitor_card,
            textvariable=self.monitor_summary_var,
            bg=BG_CARD,
            fg=FG_DIM,
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w", padx=16)

        monitor_actions = tk.Frame(monitor_card, bg=BG_CARD)
        monitor_actions.pack(fill="x", padx=16, pady=(10, 8))
        AccentButton(
            monitor_actions,
            text="全选",
            command=self.select_all_monitors,
            width=82,
            height=34,
            radius=10,
            fill=BG_INPUT,
            hover_fill="#232a34",
            text_color=FG_LIGHT,
            outline=BORDER_NORMAL,
        ).pack(side="left", padx=(0, 8))
        AccentButton(
            monitor_actions,
            text="反选",
            command=self.invert_monitor_selection,
            width=82,
            height=34,
            radius=10,
            fill=BG_INPUT,
            hover_fill="#232a34",
            text_color=FG_LIGHT,
            outline=BORDER_NORMAL,
        ).pack(side="left", padx=(0, 8))
        AccentButton(
            monitor_actions,
            text="刷新",
            command=self.refresh_monitors,
            width=82,
            height=34,
            radius=10,
            fill=BG_INPUT,
            hover_fill="#232a34",
            text_color=FG_LIGHT,
            outline=BORDER_NORMAL,
        ).pack(side="left")

        self.canvas = tk.Canvas(
            monitor_card,
            width=560,
            height=210,
            bg=BG_CARD,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(padx=14, pady=(0, 14))

        goal_card = self._make_card(container)
        goal_card.pack(fill="x", pady=(0, 12))
        tk.Label(
            goal_card,
            text="当前专注目标",
            bg=BG_CARD,
            fg=FG_LIGHT,
            font=("Microsoft YaHei UI", 12, "bold"),
        ).pack(anchor="w", padx=16, pady=(14, 4))
        tk.Label(
            goal_card,
            text="写下你此刻最重要的一件事。",
            bg=BG_CARD,
            fg=FG_DIM,
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w", padx=16)
        self.goal_entry = tk.Entry(
            goal_card,
            bg=BG_INPUT,
            fg=FG_LIGHT,
            insertbackground=ACCENT,
            relief="flat",
            font=("Microsoft YaHei UI", 11),
            highlightthickness=1,
            highlightbackground=BORDER_NORMAL,
            highlightcolor=ACCENT,
        )
        self.goal_entry.pack(fill="x", padx=16, pady=(10, 16), ipady=8)

        status_card = self._make_card(container)
        status_card.pack(fill="x", pady=(0, 12))
        tk.Label(
            status_card,
            text="状态",
            bg=BG_CARD,
            fg=FG_LIGHT,
            font=("Microsoft YaHei UI", 12, "bold"),
        ).pack(anchor="w", padx=16, pady=(14, 6))
        tk.Label(
            status_card,
            textvariable=self.status_var,
            bg=BG_CARD,
            fg=FG_MID,
            font=("Microsoft YaHei UI", 10),
            justify="left",
            wraplength=560,
        ).pack(anchor="w", padx=16, pady=(0, 14))

        self.action_btn = AccentButton(
            container,
            text="开始专注",
            command=self.toggle_focus,
            width=260,
            height=52,
            radius=14,
        )
        self.action_btn.pack(pady=(4, 8))

        tk.Label(
            container,
            text="关闭窗口直接退出程序 · Esc 可退出当前专注",
            bg=BG_DARK,
            fg="#4a5260",
            font=("Microsoft YaHei UI", 8),
        ).pack(pady=(4, 0))

    def _toggle_settings(self):
        if self.settings_expanded.get():
            self.settings_frame.pack_forget()
            self.settings_expanded.set(False)
            self.settings_toggle_btn.set_text("⚙ 设置 ▼")
        else:
            self.settings_frame.pack(fill="x", pady=(0, 12), after=self.settings_toggle_btn.master)
            self.settings_expanded.set(True)
            self.settings_toggle_btn.set_text("⚙ 设置 ▲")

    def _draw_lock_icon(self, canvas: tk.Canvas, cx: int, cy: int, scale: float = 1.0):
        arc_r = 14 * scale
        body_w = 26 * scale
        body_h = 22 * scale
        canvas.create_arc(
            cx - arc_r,
            cy - arc_r - (8 * scale),
            cx + arc_r,
            cy + arc_r - (8 * scale),
            start=0,
            extent=180,
            style="arc",
            outline=ACCENT,
            width=max(2, int(3 * scale)),
        )
        canvas.create_rectangle(
            cx - body_w / 2,
            cy - 2 * scale,
            cx + body_w / 2,
            cy + body_h - 2 * scale,
            fill=ACCENT,
            outline="",
        )
        canvas.create_oval(
            cx - 3 * scale,
            cy + 5 * scale,
            cx + 3 * scale,
            cy + 12 * scale,
            fill=BG_DARK,
            outline="",
        )

    def _update_alpha_label(self):
        self.alpha_percent_var.set(f"{int(self.alpha.get() * 100)}%")

    def _on_alpha_changed(self, *_args):
        self._update_alpha_label()
        self._sync_overlay_alpha()

    def _on_timer_minutes_changed(self, *_args):
        for chip in self.timer_chips:
            chip.refresh()
        self.refresh_ui()

    # ========== 显示器 ==========
    def refresh_monitors(self, preserve_selection: bool = True):
        previous_selection = set(self.selected)
        self.monitors = get_monitors()
        count = len(self.monitors)

        if preserve_selection:
            self.selected = {idx for idx in previous_selection if idx < count}
        else:
            self.selected = set()

        if not self.selected and count:
            self.selected = {idx for idx, monitor in enumerate(self.monitors) if monitor.get("primary")}

        signature = tuple(
            (m["x"], m["y"], m["w"], m["h"], m["primary"]) for m in self.monitors
        )
        if signature != self._monitor_signature:
            self._monitor_signature = signature
            self._draw_monitors()
        else:
            self._update_monitor_visuals()
        self._update_monitor_summary()
        self.refresh_ui()

    def select_all_monitors(self):
        self.selected = set(range(len(self.monitors)))
        self._update_monitor_visuals()
        self._update_monitor_summary()

    def invert_monitor_selection(self):
        self.selected = {idx for idx in range(len(self.monitors)) if idx not in self.selected}
        self._update_monitor_visuals()
        self._update_monitor_summary()

    def _toggle_selection(self, idx: int):
        if idx in self.selected:
            self.selected.remove(idx)
        else:
            self.selected.add(idx)
        self._update_monitor_visuals()
        self._update_monitor_summary()

    def _draw_monitors(self):
        self.canvas.delete("all")
        self._monitor_items = []

        if not self.monitors:
            self.canvas.create_text(
                280,
                105,
                text="未检测到显示器",
                fill=FG_DIM,
                font=("Microsoft YaHei UI", 14),
            )
            return

        min_x = min(m["x"] for m in self.monitors)
        min_y = min(m["y"] for m in self.monitors)
        max_x = max(m["x"] + m["w"] for m in self.monitors)
        max_y = max(m["y"] + m["h"] for m in self.monitors)
        total_w = max_x - min_x or 1
        total_h = max_y - min_y or 1

        pad = 20
        avail_w = 560 - pad * 2
        avail_h = 210 - pad * 2
        scale = min(avail_w / total_w, avail_h / total_h)

        def to_canvas(monitor):
            x = pad + (monitor["x"] - min_x) * scale
            y = pad + (monitor["y"] - min_y) * scale
            w = monitor["w"] * scale
            h = monitor["h"] * scale
            return x, y, w, h

        for idx, monitor in enumerate(self.monitors):
            x, y, width, height = to_canvas(monitor)
            bg_id = self.canvas.create_rectangle(
                x,
                y,
                x + width,
                y + height,
                fill=BG_INPUT,
                outline="",
                tags=(f"monitor_{idx}", "monitor"),
            )
            border_id = self.canvas.create_rectangle(
                x,
                y,
                x + width,
                y + height,
                fill="",
                outline=BORDER_NORMAL,
                width=2,
                tags=(f"monitor_{idx}", "monitor"),
            )
            text_id = self.canvas.create_text(
                x + width / 2,
                y + height / 2 - 12,
                text=f"屏幕 {idx + 1}",
                fill=FG_LIGHT,
                font=("Microsoft YaHei UI", 13, "bold"),
                tags=(f"monitor_{idx}", "monitor"),
            )
            info_id = self.canvas.create_text(
                x + width / 2,
                y + height / 2 + 12,
                text=f"{monitor['w']} × {monitor['h']}",
                fill=FG_DIM,
                font=("Microsoft YaHei UI", 9),
                tags=(f"monitor_{idx}", "monitor"),
            )
            badge_id = None
            if monitor.get("primary"):
                badge_id = self.canvas.create_text(
                    x + width / 2,
                    y + height - 16,
                    text="主屏",
                    fill=ACCENT,
                    font=("Microsoft YaHei UI", 8, "bold"),
                    tags=(f"monitor_{idx}", "monitor"),
                )

            self.canvas.tag_bind(
                f"monitor_{idx}",
                "<Button-1>",
                lambda _event, index=idx: self._toggle_selection(index),
            )
            self._monitor_items.append(
                {
                    "background": bg_id,
                    "border": border_id,
                    "title": text_id,
                    "info": info_id,
                    "badge": badge_id,
                }
            )

        self.canvas.create_text(
            280,
            196,
            text="点击显示器卡片切换是否保持亮屏",
            fill="#55606f",
            font=("Microsoft YaHei UI", 8),
        )
        self._update_monitor_visuals()

    def _update_monitor_visuals(self):
        for idx, item in enumerate(self._monitor_items):
            selected = idx in self.selected
            self.canvas.itemconfig(
                item["background"],
                fill="#17342e" if selected else BG_INPUT,
            )
            self.canvas.itemconfig(
                item["border"],
                outline=BORDER_SELECTED if selected else BORDER_NORMAL,
                width=3 if selected else 2,
            )
            self.canvas.itemconfig(
                item["title"],
                fill=FG_LIGHT if selected else FG_MID,
            )
            self.canvas.itemconfig(
                item["info"],
                fill=ACCENT if selected else FG_DIM,
            )

    def _update_monitor_summary(self):
        count = len(self.monitors)
        selected_count = len(self.selected)
        if count == 0:
            self.monitor_summary_var.set("未检测到显示器")
            return
        if selected_count == 0:
            suffix = "未选择亮屏显示器"
        else:
            suffix = f"已选择 {selected_count} 台保持亮屏"
        self.monitor_summary_var.set(f"检测到 {count} 台显示器 · {suffix}")

    # ========== 热键 ==========
    def _wndproc(self, hwnd, msg, wparam, lparam):
        if msg == WM_HOTKEY and int(wparam) == HOTKEY_ID:
            self._hotkey_triggered = True
            return 0
        if msg == WM_CLOSE:
            self._quit_app()
            return 0
        if msg == WM_TRAY:
            if lparam == WM_LBUTTONUP:
                self.show_from_tray()
            elif lparam == WM_RBUTTONUP:
                self._show_tray_menu()
            return 0
        return user32.CallWindowProcW(self.old_wndproc, hwnd, msg, wparam, lparam)

    def _poll_hotkey(self):
        self.hotkey_poll_id = None
        if self._hotkey_triggered:
            self._hotkey_triggered = False
            self.toggle_focus()
        self.hotkey_poll_id = self.root.after(60, self._poll_hotkey)

    def _register_hotkey(self, modifiers: int, vk_code: int) -> bool:
        if self.hotkey_registered:
            user32.UnregisterHotKey(self.hwnd, HOTKEY_ID)
            self.hotkey_registered = False
        if user32.RegisterHotKey(self.hwnd, HOTKEY_ID, modifiers, vk_code):
            self.hotkey_registered = True
            return True
        return False

    def _apply_hotkey(self, config: dict[str, int | str], show_error: bool = False) -> bool:
        old_config = dict(self.hotkey_config)
        old_registered = self.hotkey_registered

        success = self._register_hotkey(int(config["modifiers"]), int(config["vk"]))
        if success:
            self.hotkey_config = dict(config)
            self.hotkey_display_var.set(str(config["text"]))
            self.refresh_ui()
            return True

        if old_registered:
            self._register_hotkey(int(old_config["modifiers"]), int(old_config["vk"]))

        if show_error:
            messagebox.showwarning(
                "热键注册失败",
                "该热键可能已被其他程序占用，请换一个组合键。",
            )
        return False

    def toggle_hotkey_capture(self):
        if self.hotkey_capture_active:
            self._stop_hotkey_capture(cancelled=True)
            return
        self.hotkey_capture_active = True
        self.hotkey_button.set_text("取消录制")
        self.status_var.set("热键录制中：请直接按下新的组合键。")
        self.root.bind("<KeyPress>", self._on_hotkey_capture_keypress)
        self.root.after(20, self.root.focus_force)

    def _stop_hotkey_capture(self, cancelled: bool = False):
        self.hotkey_capture_active = False
        self.root.unbind("<KeyPress>")
        self.hotkey_button.set_text("点击设置热键")
        if cancelled:
            self.refresh_ui()

    def _on_hotkey_capture_keypress(self, event):
        keysym = event.keysym
        if keysym in MODIFIER_KEYSYMS:
            return "break"

        vk_code = self._event_to_vk(event)
        if vk_code is None:
            return "break"

        modifiers, modifier_labels = self._get_current_modifier_state()
        display_name = self._vk_to_display_name(vk_code, event)
        combo_text = " + ".join(modifier_labels + [display_name]) if modifier_labels else display_name
        new_config = {"modifiers": modifiers, "vk": vk_code, "text": combo_text}

        applied = self._apply_hotkey(new_config, show_error=True)
        self._stop_hotkey_capture(cancelled=not applied)
        if applied:
            self.status_var.set(f"全局热键已更新为 {combo_text}。")
        return "break"

    def _event_to_vk(self, event) -> int | None:
        keysym = event.keysym
        if keysym in KEYSYM_TO_VK:
            return KEYSYM_TO_VK[keysym]
        if keysym.startswith("F") and keysym[1:].isdigit():
            f_index = int(keysym[1:])
            if 1 <= f_index <= 24:
                return 0x6F + f_index
        if len(keysym) == 1 and keysym.isalnum():
            return ord(keysym.upper())
        if 1 <= int(event.keycode) <= 255:
            return int(event.keycode)
        return None

    def _get_current_modifier_state(self) -> tuple[int, list[str]]:
        modifiers = MOD_NONE
        labels: list[str] = []
        if key_is_pressed(VK_CONTROL):
            modifiers |= MOD_CONTROL
            labels.append("Ctrl")
        if key_is_pressed(VK_MENU):
            modifiers |= MOD_ALT
            labels.append("Alt")
        if key_is_pressed(VK_SHIFT):
            modifiers |= MOD_SHIFT
            labels.append("Shift")
        if key_is_pressed(VK_LWIN) or key_is_pressed(VK_RWIN):
            modifiers |= MOD_WIN
            labels.append("Win")
        return modifiers, labels

    def _vk_to_display_name(self, vk_code: int, event=None) -> str:
        if 0x70 <= vk_code <= 0x87:
            return f"F{vk_code - 0x6F}"
        if 0x30 <= vk_code <= 0x39 or 0x41 <= vk_code <= 0x5A:
            return chr(vk_code)
        if vk_code in VK_DISPLAY_NAMES:
            return VK_DISPLAY_NAMES[vk_code]
        if event is not None and event.keysym and event.keysym not in MODIFIER_KEYSYMS:
            name = event.keysym.replace("_", " ")
            if len(name) == 1:
                return name.upper()
            return name.title()
        return f"VK {vk_code}"

    # ========== 托盘 ==========
    def _build_notify_icon(self, flags: int) -> NOTIFYICONDATA:
        data = NOTIFYICONDATA()
        data.cbSize = ctypes.sizeof(NOTIFYICONDATA)
        data.hWnd = self.hwnd
        data.uID = 1
        data.uFlags = flags
        data.uCallbackMessage = WM_TRAY
        data.hIcon = self.tray_hicon or (self.window_hicons[1] if len(self.window_hicons) > 1 else None)
        data.szTip = APP_NAME
        return data

    def _add_tray_icon(self):
        if self.tray_icon_added:
            return
        icon_data = self._build_notify_icon(NIF_MESSAGE | NIF_ICON | NIF_TIP)
        if shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(icon_data)):
            self.tray_icon_added = True

    def _remove_tray_icon(self):
        if not self.tray_icon_added:
            return
        icon_data = self._build_notify_icon(0)
        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(icon_data))
        self.tray_icon_added = False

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
            relief="flat",
        )
        menu.add_command(label=f"显示 {APP_NAME}", command=self.show_from_tray)
        menu.add_command(label="开始 / 退出专注", command=self.toggle_focus)
        menu.add_separator()
        menu.add_command(label="退出", command=self._quit_app)
        try:
            menu.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())
        finally:
            menu.grab_release()

    def _destroy_icons(self):
        for icon_handle in self.window_hicons:
            if icon_handle:
                user32.DestroyIcon(icon_handle)
        self.window_hicons = []
        if self.tray_hicon:
            user32.DestroyIcon(self.tray_hicon)
            self.tray_hicon = None

    def _quit_app(self):
        self._quitting = True
        self._stop_hotkey_capture(cancelled=True)
        self._cancel_timer()
        self._cancel_hotkey_poll()
        self.exit_focus(show_window=False)
        self._remove_tray_icon()
        if self.hotkey_registered:
            user32.UnregisterHotKey(self.hwnd, HOTKEY_ID)
            self.hotkey_registered = False
        if self.old_wndproc:
            user32.SetWindowLongPtrW(self.hwnd, GWL_WNDPROC, ctypes.c_void_p(self.old_wndproc))
            self.old_wndproc = None
        self._destroy_icons()
        self.root.destroy()

    # ========== 专注逻辑 ==========
    def toggle_focus(self):
        if self.focus_mode:
            self.exit_focus()
        else:
            self.enter_focus()

    def enter_focus(self):
        if not self.monitors:
            messagebox.showwarning("未检测到显示器", "当前没有检测到可用显示器。")
            return
        if not self.selected:
            messagebox.showwarning("未选择显示器", "请至少选择 1 台要保持亮屏的显示器。")
            return

        self.exit_focus(show_window=False)
        alpha_value = self.alpha.get()
        self._overlay_alpha_cache = alpha_value

        for idx, monitor in enumerate(self.monitors):
            if idx in self.selected:
                continue
            overlay = tk.Toplevel(self.root)
            overlay.overrideredirect(True)
            overlay.geometry(f"{monitor['w']}x{monitor['h']}+{monitor['x']}+{monitor['y']}")
            overlay.configure(bg="black")
            overlay.wm_attributes("-topmost", True)
            overlay.wm_attributes("-alpha", alpha_value)
            overlay.bind("<Escape>", lambda _event: self.exit_focus())
            overlay.lift()
            self.overlays.append(overlay)

        self.focus_mode = True
        self.root.withdraw()
        self._start_timer()
        self.refresh_ui()

    def exit_focus(self, show_window: bool = True):
        self._cancel_timer()
        for overlay in self.overlays:
            try:
                overlay.destroy()
            except tk.TclError:
                pass
        self.overlays.clear()
        self.focus_mode = False
        self._overlay_alpha_cache = None
        if show_window and not self._quitting:
            self.root.deiconify()
        self.refresh_ui()

    def _sync_overlay_alpha(self):
        if not self.focus_mode or not self.overlays:
            return
        alpha_value = self.alpha.get()
        if self._overlay_alpha_cache == alpha_value:
            return
        for overlay in self.overlays:
            try:
                overlay.wm_attributes("-alpha", alpha_value)
            except tk.TclError:
                pass
        self._overlay_alpha_cache = alpha_value

    def _start_timer(self):
        self._cancel_timer()
        self.timer_remaining = self.timer_minutes.get() * 60
        self.refresh_ui()
        self.timer_id = self.root.after(1000, self._tick_timer)

    def _tick_timer(self):
        self.timer_id = None
        if not self.focus_mode:
            return
        self.timer_remaining -= 1
        if self.timer_remaining <= 0:
            self.exit_focus()
            messagebox.showinfo("时间到", "倒计时结束，起来喝水走动一下吧！")
            return
        self.refresh_ui()
        self.timer_id = self.root.after(1000, self._tick_timer)

    def _cancel_timer(self):
        if self.timer_id is not None:
            try:
                self.root.after_cancel(self.timer_id)
            except tk.TclError:
                pass
            self.timer_id = None
        self.timer_remaining = 0

    def _cancel_hotkey_poll(self):
        if self.hotkey_poll_id is not None:
            try:
                self.root.after_cancel(self.hotkey_poll_id)
            except tk.TclError:
                pass
            self.hotkey_poll_id = None

    def refresh_ui(self):
        hotkey_text = self.hotkey_display_var.get()
        minutes = self.timer_minutes.get()
        if self.hotkey_capture_active:
            self.status_var.set("热键录制中：按下新的组合键，或再次点击按钮取消。")
            self.action_btn.set_text("开始专注")
            return

        if self.focus_mode:
            if self.timer_remaining > 0:
                mm, ss = divmod(self.timer_remaining, 60)
                self.status_var.set(
                    f"专注中 · 剩余 {mm:02d}:{ss:02d} · 按 {hotkey_text} 或 Esc 退出专注"
                )
            else:
                self.status_var.set(f"专注中 · 按 {hotkey_text} 或 Esc 退出专注")
            self.action_btn.set_text("退出专注")
            return

        if not self.monitors:
            self.status_var.set("未检测到显示器，请检查系统显示设置后点击“刷新”。")
        elif not self.selected:
            self.status_var.set(
                f"请先选择至少 1 台要保持亮屏的显示器，然后按 {hotkey_text} 或点击按钮开始专注。"
            )
        else:
            selected_count = len(self.selected)
            self.status_var.set(
                f"已选择 {selected_count} 台亮屏显示器 · 按 {hotkey_text} 开始专注，Esc 退出专注。"
            )
        self.action_btn.set_text(f"开始专注（{minutes} 分钟）")


# -------------------- 入口 --------------------
if __name__ == "__main__":
    if sys.platform != "win32":
        print("当前程序仅支持 Windows 平台。")
        sys.exit(1)

    root = tk.Tk()
    app = FocusLockApp(root)
    root.mainloop()
