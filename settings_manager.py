"""Persistent user settings stored in settings.json."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


def default_download_dir() -> str:
    videos = Path.home() / "Videos" / "Eizou"
    return str(videos)


@dataclass
class AppSettings:
    language: str = "ru"
    save_path: str = ""
    mode: str = "video"          # "video" | "audio"
    video_quality: str = "best"  # "best" | "2160" | "1440" | "1080" | "720"
    audio_quality: str = "best"  # "best" | "mp3_320" | "mp3_192" | "m4a" | "opus"
    video_only: bool = False

    def __post_init__(self) -> None:
        if not self.save_path:
            self.save_path = default_download_dir()


class SettingsManager:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.settings = self._load()

    def _load(self) -> AppSettings:
        if not self.path.exists():
            return AppSettings()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            valid_fields = {f for f in AppSettings.__dataclass_fields__}
            filtered = {k: v for k, v in raw.items() if k in valid_fields}
            return AppSettings(**filtered)
        except Exception:
            return AppSettings()

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(
                json.dumps(asdict(self.settings), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as exc:
            print(f"[settings] Failed to save settings: {exc}")
