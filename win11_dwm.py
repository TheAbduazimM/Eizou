"""Windows 11 DWM styling helpers (Dark Mode, Rounded Corners, Mica, Accent Color)."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QWidget

DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWA_BORDER_COLOR = 34
DWMWA_CAPTION_COLOR = 35
DWMWA_TEXT_COLOR = 36
DWMWA_SYSTEMBACKDROP_TYPE = 38

DWMWCP_ROUND = 2
DWMSBT_MAINWINDOW = 2  # Mica
DWMSBT_TABBEDWINDOW = 4  # Mica Alt


class _MARGINS(ctypes.Structure):
    _fields_ = [
        ("cxLeftWidth", ctypes.c_int),
        ("cxRightWidth", ctypes.c_int),
        ("cyTopHeight", ctypes.c_int),
        ("cyBottomHeight", ctypes.c_int),
    ]


def _colorref(hex_color: str) -> int:
    """Convert #RRGGBB to Win32 COLORREF (0x00BBGGRR)."""
    c = QColor(hex_color)
    return (c.blue() << 16) | (c.green() << 8) | c.red()


def get_windows_accent_color(default: str = "#B44CFF") -> str:
    """Read the user's Windows 11 accent color from Registry, with purple fallback."""
    if sys.platform != "win32":
        return default
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\DWM") as key:
            val, _ = winreg.QueryValueEx(key, "AccentColor")
            # DWORD format is 0xAABBGGRR
            r = val & 0xFF
            g = (val >> 8) & 0xFF
            b = (val >> 16) & 0xFF
            color = QColor(r, g, b)
            # Ensure enough lightness to pop nicely on dark Win11 surfaces
            h, s, l, _ = color.getHslF()
            if l < 0.55:
                color.setHslF(h, max(s, 0.55), 0.62)
            return color.name()
    except Exception:
        return default


def get_windows_build() -> int:
    if sys.platform != "win32":
        return 0
    try:
        return sys.getwindowsversion().build
    except Exception:
        return 0


def apply_win11_window_style(window: QWidget, enable_mica: bool = True) -> bool:
    """Apply native Windows 11 dark titlebar, rounded corners, and optional Mica."""
    if sys.platform != "win32":
        return False

    try:
        hwnd = int(window.winId())
        dwmapi = ctypes.windll.dwmapi

        # Dark mode titlebar
        dark = ctypes.c_int(1)
        dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd),
            ctypes.c_uint(DWMWA_USE_IMMERSIVE_DARK_MODE),
            ctypes.byref(dark),
            ctypes.sizeof(dark),
        )

        # Rounded corners (Win11)
        corner = ctypes.c_int(DWMWCP_ROUND)
        dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd),
            ctypes.c_uint(DWMWA_WINDOW_CORNER_PREFERENCE),
            ctypes.byref(corner),
            ctypes.sizeof(corner),
        )

        # Subtle dark border matching Win11 dark theme
        border = ctypes.c_uint(_colorref("#363636"))
        dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd),
            ctypes.c_uint(DWMWA_BORDER_COLOR),
            ctypes.byref(border),
            ctypes.sizeof(border),
        )

        build = get_windows_build()
        if enable_mica and build >= 22621:
            margins = _MARGINS(-1, -1, -1, -1)
            dwmapi.DwmExtendFrameIntoClientArea(
                wintypes.HWND(hwnd),
                ctypes.byref(margins),
            )
            backdrop = ctypes.c_int(DWMSBT_MAINWINDOW)
            res = dwmapi.DwmSetWindowAttribute(
                wintypes.HWND(hwnd),
                ctypes.c_uint(DWMWA_SYSTEMBACKDROP_TYPE),
                ctypes.byref(backdrop),
                ctypes.sizeof(backdrop),
            )
            if res == 0:
                return True

        # Fallback: seamless dark caption matching our #202020 surface
        caption = ctypes.c_uint(_colorref("#202020"))
        dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd),
            ctypes.c_uint(DWMWA_CAPTION_COLOR),
            ctypes.byref(caption),
            ctypes.sizeof(caption),
        )
        text_color = ctypes.c_uint(_colorref("#FFFFFF"))
        dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd),
            ctypes.c_uint(DWMWA_TEXT_COLOR),
            ctypes.byref(text_color),
            ctypes.sizeof(text_color),
        )
        return False
    except Exception:
        return False
