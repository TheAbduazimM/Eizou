"""Background yt-dlp download engine and self-updater."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

from PySide6.QtCore import QThread, Signal


class _DownloadCancelled(Exception):
    """Internal exception used to abort an active yt-dlp download cleanly."""


def find_ffmpeg_path() -> str | None:
    """Locate bundled local ffmpeg first, falling back to system PATH."""
    try:
        import imageio_ffmpeg  # type: ignore

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and Path(exe).exists():
            return exe
    except Exception:
        pass
    return shutil.which("ffmpeg")


def get_ytdlp_version() -> str:
    try:
        import yt_dlp.version  # type: ignore

        return str(yt_dlp.version.__version__)
    except Exception:
        return "unknown"


_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _clean_ansi(text: str) -> str:
    return _ANSI_RE.sub("", text).strip()


def _format_speed(bps: float | None) -> str:
    if not bps or bps <= 0:
        return ""
    units = ("B/s", "KB/s", "MB/s", "GB/s")
    val = float(bps)
    for unit in units:
        if val < 1024.0 or unit == units[-1]:
            return f"{val:.1f} {unit}" if unit != "B/s" else f"{int(val)} {unit}"
        val /= 1024.0
    return ""


def _format_eta(seconds: float | int | None) -> str:
    if seconds is None or seconds < 0:
        return ""
    total = int(seconds)
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hrs > 0:
        return f"{hrs:d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def _format_views(count: int | None) -> str:
    if not count or count <= 0:
        return ""
    if count >= 1_000_000_000:
        return f"{count / 1_000_000_000:.1f}B"
    if count >= 1_000_000:
        return f"{count / 1_000_000:.1f}M"
    if count >= 1_000:
        return f"{count / 1_000:.1f}K"
    return str(count)


def _detect_max_resolution(info: dict[str, Any]) -> str:
    max_h = 0
    for fmt in info.get("formats") or []:
        h = fmt.get("height")
        vcodec = fmt.get("vcodec")
        if isinstance(h, int) and vcodec and vcodec != "none":
            if h > max_h:
                max_h = h
    if max_h == 0 and isinstance(info.get("height"), int):
        max_h = info["height"]
    if max_h >= 2160:
        return "4K"
    if max_h >= 1440:
        return "1440p"
    if max_h >= 1080:
        return "1080p"
    if max_h >= 720:
        return "720p"
    if max_h > 0:
        return f"{max_h}p"
    return ""


class PreviewWorker(QThread):
    """Fetches video metadata and thumbnail bytes asynchronously for instant URL preview."""

    preview_ready = Signal(int, dict)  # request_id, payload
    preview_failed = Signal(int, str)  # request_id, error

    def __init__(self, request_id: int, url: str, parent: Any = None) -> None:
        super().__init__(parent)
        self.request_id = request_id
        self.url = url.strip()
        self._cancelled = threading.Event()

    def cancel(self) -> None:
        self._cancelled.set()

    def run(self) -> None:
        try:
            import urllib.request
            import yt_dlp  # type: ignore

            opts: dict[str, Any] = {
                "quiet": True,
                "no_warnings": True,
                "nocolor": True,
                "noplaylist": True,
                "skip_download": True,
                "socket_timeout": 12,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self.url, download=False)

            if self._cancelled.is_set() or not info:
                return

            thumb_bytes = b""
            thumb_url = info.get("thumbnail")
            if not thumb_url and info.get("thumbnails"):
                thumb_url = info["thumbnails"][-1].get("url")
            if thumb_url and not self._cancelled.is_set():
                try:
                    req = urllib.request.Request(
                        str(thumb_url),
                        headers={"User-Agent": "Mozilla/5.0"},
                    )
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        thumb_bytes = resp.read()
                except Exception:
                    thumb_bytes = b""

            if self._cancelled.is_set():
                return

            payload = {
                "title": str(info.get("title") or ""),
                "channel": str(info.get("uploader") or info.get("channel") or ""),
                "duration": _format_eta(info.get("duration")),
                "views": _format_views(info.get("view_count")),
                "max_res": _detect_max_resolution(info),
                "thumbnail_bytes": thumb_bytes,
            }
            self.preview_ready.emit(self.request_id, payload)
        except Exception as exc:
            if not self._cancelled.is_set():
                self.preview_failed.emit(self.request_id, _clean_ansi(str(exc)))


class DownloadWorker(QThread):
    """Runs yt-dlp downloads off the UI thread with live progress updates."""

    stage_changed = Signal(str)  # preparing | downloading | merging | converting
    title_ready = Signal(str)
    progress_changed = Signal(float, str, str)  # percent (0..100), speed, eta
    finished_ok = Signal(str)  # output directory
    failed = Signal(str)
    cancelled = Signal()

    def __init__(
        self,
        url: str,
        save_dir: str,
        mode: str,
        quality: str,
        video_only: bool,
        parent: Any = None,
    ) -> None:
        super().__init__(parent)
        self.url = url.strip()
        self.save_dir = save_dir.strip()
        self.mode = mode  # "video" | "audio"
        self.quality = quality
        self.video_only = video_only
        self._cancel_event = threading.Event()
        self._emitted_title = False

    def request_cancel(self) -> None:
        self._cancel_event.set()

    def _check_cancel(self) -> None:
        if self._cancel_event.is_set():
            raise _DownloadCancelled()

    def _build_options(self, ffmpeg_path: str | None) -> dict[str, Any]:
        out_template = str(Path(self.save_dir) / "%(title)s.%(ext)s")
        opts: dict[str, Any] = {
            "outtmpl": out_template,
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "nocolor": True,
            "retries": 5,
            "fragment_retries": 5,
            "progress_hooks": [self._progress_hook],
            "postprocessor_hooks": [self._postprocessor_hook],
        }

        if ffmpeg_path:
            opts["ffmpeg_location"] = ffmpeg_path

        if self.mode == "audio":
            opts["format"] = "bestaudio/best"
            if ffmpeg_path:
                if self.quality == "mp3_320":
                    opts["postprocessors"] = [
                        {
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3",
                            "preferredquality": "320",
                        }
                    ]
                elif self.quality == "mp3_192":
                    opts["postprocessors"] = [
                        {
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3",
                            "preferredquality": "192",
                        }
                    ]
                elif self.quality == "m4a":
                    opts["format"] = "bestaudio[ext=m4a]/bestaudio/best"
                    opts["postprocessors"] = [
                        {
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "m4a",
                            "preferredquality": "0",
                        }
                    ]
                elif self.quality == "opus":
                    opts["postprocessors"] = [
                        {
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "opus",
                            "preferredquality": "0",
                        }
                    ]
            return opts

        # Video mode
        height = self.quality if self.quality.isdigit() else None

        if self.video_only:
            if height:
                opts["format"] = (
                    f"bestvideo[height<={height}][ext=mp4]/"
                    f"bestvideo[height<={height}]/best[height<={height}]/best"
                )
            else:
                opts["format"] = "bestvideo[ext=mp4]/bestvideo/best"
            return opts

        if ffmpeg_path:
            if height:
                opts["format"] = (
                    f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/"
                    f"bestvideo[height<={height}]+bestaudio/"
                    f"best[height<={height}]/best"
                )
            else:
                opts["format"] = (
                    "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
                    "bestvideo+bestaudio/best"
                )
            opts["merge_output_format"] = "mp4"
        else:
            if height:
                opts["format"] = f"best[height<={height}][ext=mp4]/best[height<={height}]/best"
            else:
                opts["format"] = "best[ext=mp4]/best"

        return opts

    def _progress_hook(self, data: dict[str, Any]) -> None:
        self._check_cancel()

        info = data.get("info_dict") or {}
        if not self._emitted_title and info.get("title"):
            self._emitted_title = True
            self.title_ready.emit(str(info["title"]))

        status = data.get("status")
        if status == "downloading":
            self.stage_changed.emit("downloading")
            total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
            downloaded = data.get("downloaded_bytes") or 0
            if total > 0:
                percent = max(0.0, min(100.0, (downloaded / total) * 100.0))
            else:
                pct_str = _clean_ansi(str(data.get("_percent_str", "0"))).rstrip("%")
                try:
                    percent = float(pct_str)
                except ValueError:
                    percent = 0.0

            speed = _format_speed(data.get("speed"))
            eta = _format_eta(data.get("eta"))
            self.progress_changed.emit(percent, speed, eta)
        elif status == "finished":
            self.progress_changed.emit(100.0, "", "")
            if self.mode == "audio":
                self.stage_changed.emit("converting")
            elif not self.video_only:
                self.stage_changed.emit("merging")

    def _postprocessor_hook(self, data: dict[str, Any]) -> None:
        self._check_cancel()
        if data.get("status") == "started":
            self.stage_changed.emit("converting" if self.mode == "audio" else "merging")

    def run(self) -> None:
        try:
            Path(self.save_dir).mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            self.failed.emit(str(exc))
            return

        self.stage_changed.emit("preparing")
        ffmpeg_path = find_ffmpeg_path()

        try:
            import yt_dlp  # type: ignore

            opts = self._build_options(ffmpeg_path)
            with yt_dlp.YoutubeDL(opts) as ydl:
                self._check_cancel()
                info = ydl.extract_info(self.url, download=True)
                if info and not self._emitted_title and info.get("title"):
                    self._emitted_title = True
                    self.title_ready.emit(str(info["title"]))
            self._check_cancel()
            self.finished_ok.emit(self.save_dir)
        except _DownloadCancelled:
            self.cancelled.emit()
        except Exception as exc:
            msg = _clean_ansi(str(exc))
            # Strip noisy yt-dlp prefix
            if msg.startswith("ERROR:"):
                msg = msg[len("ERROR:") :].strip()
            self.failed.emit(msg)


class UpdateWorker(QThread):
    """Updates yt-dlp via pip (source mode) or checks latest PyPI release (frozen .exe)."""

    finished_update = Signal(bool, str, bool)  # success, version_or_error, changed

    def run(self) -> None:
        old_version = get_ytdlp_version()

        if getattr(sys, "frozen", False):
            # In a standalone .exe we cannot invoke pip on sys.executable;
            # check the latest yt-dlp version online safely instead.
            try:
                import json
                import urllib.request

                req = urllib.request.Request(
                    "https://pypi.org/pypi/yt-dlp/json",
                    headers={"User-Agent": "Eizou-Win11"},
                )
                with urllib.request.urlopen(req, timeout=15) as resp:
                    info = json.loads(resp.read().decode("utf-8"))
                latest = str(info.get("info", {}).get("version") or old_version)
                # Normalize leading zeros like 2026.12.06 vs 2026.12.6
                norm = lambda v: tuple(int(x) if x.isdigit() else x for x in v.split("."))
                if norm(latest) == norm(old_version):
                    self.finished_update.emit(True, old_version, False)
                else:
                    self.finished_update.emit(True, f"{old_version} -> {latest}", True)
            except Exception as exc:
                self.finished_update.emit(False, str(exc), False)
            return

        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp"],
                capture_output=True,
                text=True,
                creationflags=creation_flags,
                timeout=120,
            )
            if proc.returncode != 0:
                err = (proc.stderr or proc.stdout or "pip error").strip().splitlines()[-1]
                self.finished_update.emit(False, err, False)
                return

            ver_proc = subprocess.run(
                [sys.executable, "-c", "import yt_dlp.version; print(yt_dlp.version.__version__)"],
                capture_output=True,
                text=True,
                creationflags=creation_flags,
                timeout=15,
            )
            new_version = ver_proc.stdout.strip() or old_version
            changed = new_version != old_version
            self.finished_update.emit(True, new_version, changed)
        except Exception as exc:
            self.finished_update.emit(False, str(exc), False)
