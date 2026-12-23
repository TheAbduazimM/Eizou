"""Minimalist Windows 11 YouTube Downloader built with PySide6 & yt-dlp."""

from __future__ import annotations

import os
import sys
import webbrowser
from pathlib import Path
from typing import Any

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPalette, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from assets import (
    APP_ICON_SVG,
    BACK_ARROW_SVG,
    FOLDER_BUTTON_SVG,
    GEAR_SVG,
    GITHUB_CIRCLE_SVG,
    UPDATE_SVG,
    WEBSITE_CIRCLE_SVG,
    YOUTUBE_CIRCLE_SVG,
    svg_to_icon,
)
from downloader import (
    DownloadWorker,
    PreviewWorker,
    UpdateWorker,
    find_ffmpeg_path,
    get_ytdlp_version,
)
from fluent_widgets import (
    AmbientHeaderBackdrop,
    AnimatedStackedWidget,
    FluentActionButton,
    FluentCheckBox,
    FluentComboBox,
    FluentLineEdit,
    FluentProgressBar,
    FluentRadioButton,
    VideoPreviewCard,
)
from i18n import LocalizationManager
from settings_manager import SettingsManager
from win11_dwm import apply_win11_window_style, get_windows_accent_color

APP_NAME = "Eizou"
APP_VERSION = "v1.1.0 (build 265)"
AUTHOR_URL = "https://theabduazimm.uz"


def _get_langs_dir() -> Path:
    """Read bundled languages strictly from inside the .exe (or source langs/)."""
    meipass = getattr(sys, "_MEIPASS", None)
    if getattr(sys, "frozen", False) and meipass:
        return Path(meipass) / "langs"
    return Path(__file__).resolve().parent / "langs"


def _get_settings_path() -> Path:
    """Store settings in %LOCALAPPDATA% when frozen so zero files are created beside the .exe."""
    if getattr(sys, "frozen", False):
        local_app_data = os.environ.get("LOCALAPPDATA")
        base = Path(local_app_data) if local_app_data else Path.home()
        return base / "Eizou" / "settings.json"
    return Path(__file__).resolve().parent / "settings.json"


LANGS_DIR = _get_langs_dir()
SETTINGS_PATH = _get_settings_path()


def _open_in_explorer(path: str | Path) -> None:
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        os.startfile(str(target))  # type: ignore[attr-defined]
    else:
        webbrowser.open(target.as_uri())


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.accent_color = get_windows_accent_color("#B44CFF")
        self.settings_mgr = SettingsManager(SETTINGS_PATH)
        self.i18n = LocalizationManager(LANGS_DIR, self.settings_mgr.settings.language)

        self._download_worker: DownloadWorker | None = None
        self._update_worker: UpdateWorker | None = None
        self._preview_worker: PreviewWorker | None = None
        self._preview_req_id: int = 0
        self._last_preview_url: str = ""
        self._last_download_dir: str = self.settings_mgr.settings.save_path
        self._active_stage: str = ""
        self._last_progress: tuple[float, str, str] = (0.0, "", "")
        self._mica_enabled: bool = False

        self._preview_debounce = QTimer(self)
        self._preview_debounce.setSingleShot(True)
        self._preview_debounce.setInterval(420)
        self._preview_debounce.timeout.connect(self._trigger_preview_fetch)

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(svg_to_icon(APP_ICON_SVG, size=64))
        self.resize(540, 700)
        self.setMinimumSize(505, 635)

        self._build_ui()
        self._apply_base_styles()
        self._load_saved_state()
        self._retranslate_ui()

        # Keep inputs unfocused initially for a clean minimalist launch look
        self.setFocus()

        # Apply native Windows 11 Dark Title Bar, Rounded Corners & Subtle Border
        self._mica_enabled = apply_win11_window_style(self, enable_mica=False)

        # Gentle entrance fade-in animation
        self.setWindowOpacity(0.0)
        self._intro_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._intro_anim.setDuration(240)
        self._intro_anim.setStartValue(0.0)
        self._intro_anim.setEndValue(1.0)
        self._intro_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        QTimer.singleShot(15, self._intro_anim.start)

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        root = QWidget(self)
        root.setObjectName("rootContainer")
        self.setCentralWidget(root)

        self._ambient_bg = AmbientHeaderBackdrop(self.accent_color, root)
        self._ambient_bg.lower()

        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.stack = AnimatedStackedWidget(root)
        self.stack.setStyleSheet("background: transparent;")
        root_layout.addWidget(self.stack)

        self.main_page = self._build_main_page()
        self.settings_page = self._build_settings_page()

        self.stack.addWidget(self.main_page)
        self.stack.addWidget(self.settings_page)

    def resizeEvent(self, event: Any) -> None:
        super().resizeEvent(event)
        if hasattr(self, "_ambient_bg") and self.centralWidget():
            self._ambient_bg.setGeometry(self.centralWidget().rect())

    def _build_main_page(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet("background: transparent;")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        content = QWidget()
        content.setStyleSheet("background: transparent;")
        body = QVBoxLayout(content)
        body.setContentsMargins(24, 22, 24, 22)
        body.setSpacing(0)

        # Centered App Title
        self.title_label = QLabel(APP_NAME)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setObjectName("heroTitle")
        body.addWidget(self.title_label)
        body.addSpacing(22)

        # Video URL
        self.url_label = QLabel()
        self.url_label.setObjectName("fieldLabel")
        body.addWidget(self.url_label)
        body.addSpacing(6)

        self.url_input = FluentLineEdit(self.accent_color)
        self.url_input.returnPressed.connect(self._on_download_button_clicked)
        self.url_input.textChanged.connect(self._on_url_text_changed)
        self.url_input.pasted.connect(self._on_url_pasted)
        body.addWidget(self.url_input)
        body.addSpacing(14)

        # Save Location
        self.save_label = QLabel()
        self.save_label.setObjectName("fieldLabel")
        body.addWidget(self.save_label)
        body.addSpacing(6)

        save_row = QHBoxLayout()
        save_row.setContentsMargins(0, 0, 0, 0)
        save_row.setSpacing(8)

        self.save_input = FluentLineEdit(self.accent_color)
        self.save_input.editingFinished.connect(self._persist_settings)
        save_row.addWidget(self.save_input, 1)

        self.browse_btn = QPushButton()
        self.browse_btn.setObjectName("squareIconBtn")
        self.browse_btn.setFixedSize(40, 40)
        self.browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.browse_btn.setIcon(svg_to_icon(FOLDER_BUTTON_SVG, size=18))
        self.browse_btn.setIconSize(QSize(18, 18))
        self.browse_btn.clicked.connect(self._choose_folder)
        save_row.addWidget(self.browse_btn)

        body.addLayout(save_row)
        body.addSpacing(18)

        # Two-column section: Mode (left) & Quality (right)
        columns = QHBoxLayout()
        columns.setContentsMargins(0, 0, 0, 0)
        columns.setSpacing(18)

        # Left Column
        left_col = QVBoxLayout()
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.setSpacing(0)

        self.mode_label = QLabel()
        self.mode_label.setObjectName("fieldLabel")
        left_col.addWidget(self.mode_label)
        left_col.addSpacing(10)

        radio_row = QHBoxLayout()
        radio_row.setContentsMargins(0, 0, 0, 0)
        radio_row.setSpacing(18)

        self.radio_video = FluentRadioButton("Video", self.accent_color)
        self.radio_audio = FluentRadioButton("Audio", self.accent_color)
        self.radio_video.toggled.connect(self._on_mode_changed)

        radio_row.addWidget(self.radio_video)
        radio_row.addWidget(self.radio_audio)
        radio_row.addStretch(1)
        left_col.addLayout(radio_row)
        left_col.addStretch(1)

        columns.addLayout(left_col, 4)

        # Right Column
        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(0)

        self.quality_label = QLabel()
        self.quality_label.setObjectName("fieldLabel")
        right_col.addWidget(self.quality_label)
        right_col.addSpacing(8)

        self.quality_combo = FluentComboBox(self.accent_color)
        self.quality_combo.currentIndexChanged.connect(self._on_quality_changed)
        right_col.addWidget(self.quality_combo)
        right_col.addStretch(1)

        columns.addLayout(right_col, 6)
        body.addLayout(columns)
        body.addSpacing(18)

        # Download Settings (Checkbox)
        self.dl_settings_label = QLabel()
        self.dl_settings_label.setObjectName("fieldLabel")
        body.addWidget(self.dl_settings_label)
        body.addSpacing(8)

        self.video_only_checkbox = FluentCheckBox("", self.accent_color)
        self.video_only_checkbox.toggled.connect(self._persist_settings)
        body.addWidget(self.video_only_checkbox)
        body.addSpacing(14)

        # Animated Video Preview Card (expands smoothly with shimmer skeleton when URL is pasted!)
        self.preview_card = VideoPreviewCard(self.accent_color)
        self.preview_card.dismissed.connect(self._on_preview_dismissed)
        body.addWidget(self.preview_card)

        # Clean minimalist open space (shows compact progress/status only when active)
        body.addStretch(1)

        self.status_panel = QWidget()
        self.status_panel.setStyleSheet("background: transparent;")
        status_layout = QVBoxLayout(self.status_panel)
        status_layout.setContentsMargins(2, 8, 2, 12)
        status_layout.setSpacing(6)

        self.video_title_label = QLabel("")
        self.video_title_label.setObjectName("statusTitle")
        self.video_title_label.setWordWrap(False)
        self.video_title_label.hide()
        status_layout.addWidget(self.video_title_label)

        self.progress_bar = FluentProgressBar(self.accent_color)
        self.progress_bar.hide()
        status_layout.addWidget(self.progress_bar)

        status_row = QHBoxLayout()
        status_row.setContentsMargins(0, 0, 0, 0)
        status_row.setSpacing(8)

        self.status_label = QLabel("")
        self.status_label.setObjectName("statusText")
        self.status_label.setWordWrap(True)
        status_row.addWidget(self.status_label, 1)

        self.open_folder_link = QPushButton()
        self.open_folder_link.setObjectName("accentLinkBtn")
        self.open_folder_link.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_folder_link.clicked.connect(lambda: _open_in_explorer(self._last_download_dir))
        self.open_folder_link.hide()
        status_row.addWidget(self.open_folder_link, 0)

        status_layout.addLayout(status_row)
        self.status_panel.hide()
        body.addWidget(self.status_panel)

        # Full-width Animated Fluent Action Button ("Начать загрузку")
        self.download_btn = FluentActionButton(self.accent_color)
        self.download_btn.clicked.connect(self._on_download_button_clicked)
        body.addWidget(self.download_btn)

        outer.addWidget(content, 1)

        # Bottom Divider + Footer Bar
        divider = QFrame()
        divider.setObjectName("footerDivider")
        divider.setFixedHeight(1)
        outer.addWidget(divider)

        footer = QWidget()
        footer.setObjectName("footerBar")
        footer.setFixedHeight(48)
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(16, 0, 12, 0)
        footer_layout.setSpacing(6)

        self.version_label = QLabel(APP_VERSION)
        self.version_label.setObjectName("versionLabel")
        footer_layout.addWidget(self.version_label)

        footer_layout.addStretch(1)

        self.update_btn = QPushButton()
        self.update_btn.setObjectName("footerBtn")
        self.update_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_btn.setIcon(svg_to_icon(UPDATE_SVG, size=16, color="#E6E6E6"))
        self.update_btn.setIconSize(QSize(16, 16))
        self.update_btn.clicked.connect(self._start_update)
        footer_layout.addWidget(self.update_btn)

        self.settings_btn = QPushButton()
        self.settings_btn.setObjectName("footerBtn")
        self.settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_btn.setIcon(svg_to_icon(GEAR_SVG, size=16, color="#E6E6E6"))
        self.settings_btn.setIconSize(QSize(16, 16))
        self.settings_btn.clicked.connect(self._open_settings_page)
        footer_layout.addWidget(self.settings_btn)

        outer.addWidget(footer)
        return page

    def _build_settings_page(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet("background: transparent;")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        content = QWidget()
        content.setStyleSheet("background: transparent;")
        body = QVBoxLayout(content)
        body.setContentsMargins(24, 22, 24, 22)
        body.setSpacing(0)

        # Left-aligned bold Settings title (matches reference image 3)
        self.settings_title_label = QLabel()
        self.settings_title_label.setObjectName("settingsTitle")
        body.addWidget(self.settings_title_label)
        body.addSpacing(22)

        # Language dropdown
        self.language_label = QLabel()
        self.language_label.setObjectName("fieldLabel")
        body.addWidget(self.language_label)
        body.addSpacing(8)

        lang_row = QHBoxLayout()
        lang_row.setContentsMargins(0, 0, 0, 0)
        lang_row.setSpacing(0)

        self.lang_combo = FluentComboBox(self.accent_color)
        self.lang_combo.setFixedWidth(215)
        self.lang_combo.currentIndexChanged.connect(self._on_language_selected)
        lang_row.addWidget(self.lang_combo)
        lang_row.addStretch(1)
        body.addLayout(lang_row)
        body.addSpacing(28)

        # About / Author & Engine info block (matches Image 3 clean typographic hierarchy)
        self.about_author_label = QLabel()
        self.about_author_label.setObjectName("aboutLine")
        self.about_author_label.setWordWrap(True)
        body.addWidget(self.about_author_label)
        body.addSpacing(6)

        self.about_engine_label = QLabel()
        self.about_engine_label.setObjectName("aboutLine")
        body.addWidget(self.about_engine_label)
        body.addSpacing(6)

        self.about_ffmpeg_label = QLabel()
        self.about_ffmpeg_label.setObjectName("aboutLine")
        body.addWidget(self.about_ffmpeg_label)
        body.addSpacing(12)

        self.about_powered_label = QLabel()
        self.about_powered_label.setObjectName("aboutSubtle")
        self.about_powered_label.setWordWrap(True)
        body.addWidget(self.about_powered_label)

        body.addStretch(1)

        # Two side-by-side Fluent buttons (matches Image 3)
        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(10)

        self.open_website_btn = QPushButton()
        self.open_website_btn.setObjectName("secondaryActionBtn")
        self.open_website_btn.setFixedHeight(40)
        self.open_website_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_website_btn.clicked.connect(lambda: webbrowser.open(AUTHOR_URL))
        btn_row.addWidget(self.open_website_btn, 1)

        self.open_downloads_btn = QPushButton()
        self.open_downloads_btn.setObjectName("secondaryActionBtn")
        self.open_downloads_btn.setFixedHeight(40)
        self.open_downloads_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_downloads_btn.clicked.connect(
            lambda: _open_in_explorer(self.save_input.text().strip() or self.settings_mgr.settings.save_path)
        )
        btn_row.addWidget(self.open_downloads_btn, 1)

        body.addLayout(btn_row)
        body.addSpacing(18)

        # Circular quick-action buttons row (echoing Image 3's 3 circular icons)
        circles_row = QHBoxLayout()
        circles_row.setContentsMargins(0, 0, 0, 0)
        circles_row.setSpacing(12)

        self.web_circle_btn = self._make_circle_button(
            WEBSITE_CIRCLE_SVG, lambda: webbrowser.open(AUTHOR_URL)
        )
        self.yt_circle_btn = self._make_circle_button(
            YOUTUBE_CIRCLE_SVG, lambda: webbrowser.open("https://www.youtube.com")
        )
        self.gh_circle_btn = self._make_circle_button(
            GITHUB_CIRCLE_SVG, lambda: webbrowser.open("https://github.com/yt-dlp/yt-dlp")
        )

        circles_row.addWidget(self.web_circle_btn)
        circles_row.addWidget(self.yt_circle_btn)
        circles_row.addWidget(self.gh_circle_btn)
        circles_row.addStretch(1)
        body.addLayout(circles_row)
        body.addSpacing(18)

        self.footer_credit_btn = QPushButton(f"AbduazimM • theabduazimm.uz • {APP_VERSION}")
        self.footer_credit_btn.setObjectName("aboutFooterBtn")
        self.footer_credit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.footer_credit_btn.clicked.connect(lambda: webbrowser.open(AUTHOR_URL))
        body.addWidget(self.footer_credit_btn, 0, Qt.AlignmentFlag.AlignLeft)

        outer.addWidget(content, 1)

        # Bottom Divider + Back Footer Bar
        divider = QFrame()
        divider.setObjectName("footerDivider")
        divider.setFixedHeight(1)
        outer.addWidget(divider)

        footer = QWidget()
        footer.setObjectName("footerBar")
        footer.setFixedHeight(48)
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(14, 0, 14, 0)

        self.back_btn = QPushButton()
        self.back_btn.setObjectName("footerBtn")
        self.back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back_btn.setIcon(svg_to_icon(BACK_ARROW_SVG, size=17, color="#E6E6E6"))
        self.back_btn.setIconSize(QSize(17, 17))
        self.back_btn.clicked.connect(lambda: self.stack.slide_to_widget(self.main_page, direction=-1))
        footer_layout.addWidget(self.back_btn)
        footer_layout.addStretch(1)

        outer.addWidget(footer)
        return page

    def _make_circle_button(self, svg_data: str, callback: Any) -> QPushButton:
        btn = QPushButton()
        btn.setObjectName("circleIconBtn")
        btn.setFixedSize(54, 54)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setIcon(svg_to_icon(svg_data, size=50))
        btn.setIconSize(QSize(50, 50))
        btn.clicked.connect(callback)
        return btn

    def _apply_base_styles(self) -> None:
        self.setStyleSheet(
            f"""
            QMainWindow, #rootContainer {{
                background-color: #202020;
                color: #F3F3F3;
            }}
            QLabel {{
                background: transparent;
                color: #F3F3F3;
            }}
            #heroTitle {{
                font-size: 36px;
                font-weight: 700;
                color: #FFFFFF;
                letter-spacing: -0.4px;
            }}
            #settingsTitle {{
                font-size: 36px;
                font-weight: 700;
                color: #FFFFFF;
                letter-spacing: -0.4px;
            }}
            #fieldLabel {{
                font-size: 13.5px;
                color: #E5E5E5;
                font-weight: 400;
            }}
            #squareIconBtn {{
                background-color: rgba(255, 255, 255, 0.06);
                border: 1px solid rgba(255, 255, 255, 0.09);
                border-bottom: 1px solid rgba(255, 255, 255, 0.14);
                border-radius: 6px;
            }}
            #squareIconBtn:hover {{
                background-color: rgba(255, 255, 255, 0.10);
            }}
            #squareIconBtn:pressed {{
                background-color: rgba(255, 255, 255, 0.04);
            }}
            #primaryActionBtn {{
                background-color: rgba(255, 255, 255, 0.06);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-bottom: 1px solid rgba(255, 255, 255, 0.13);
                border-radius: 6px;
                color: #FFFFFF;
                font-size: 14px;
                font-weight: 600;
            }}
            #primaryActionBtn:hover {{
                background-color: rgba(255, 255, 255, 0.10);
            }}
            #primaryActionBtn:pressed {{
                background-color: rgba(255, 255, 255, 0.04);
            }}
            #primaryActionBtn[cancelling="true"] {{
                background-color: rgba(220, 53, 69, 0.22);
                border: 1px solid rgba(255, 107, 122, 0.35);
            }}
            #primaryActionBtn[cancelling="true"]:hover {{
                background-color: rgba(220, 53, 69, 0.32);
            }}
            #secondaryActionBtn {{
                background-color: rgba(255, 255, 255, 0.06);
                border: 1px solid rgba(255, 255, 255, 0.09);
                border-bottom: 1px solid rgba(255, 255, 255, 0.14);
                border-radius: 6px;
                color: #F2F2F2;
                font-size: 13px;
                font-weight: 400;
                padding: 0 12px;
            }}
            #secondaryActionBtn:hover {{
                background-color: rgba(255, 255, 255, 0.10);
            }}
            #secondaryActionBtn:pressed {{
                background-color: rgba(255, 255, 255, 0.04);
            }}
            #circleIconBtn {{
                background: transparent;
                border: none;
                border-radius: 27px;
            }}
            #circleIconBtn:hover {{
                background-color: rgba(255, 255, 255, 0.08);
            }}
            #footerDivider {{
                background-color: #2E2E2E;
                border: none;
            }}
            #footerBar {{
                background-color: #1C1C1C;
            }}
            #versionLabel {{
                color: #828282;
                font-size: 12px;
            }}
            #footerBtn {{
                background: transparent;
                border: none;
                border-radius: 5px;
                color: #E8E8E8;
                font-size: 12.5px;
                padding: 7px 8px;
            }}
            #footerBtn:hover {{
                background-color: rgba(255, 255, 255, 0.07);
            }}
            #footerBtn:pressed {{
                background-color: rgba(255, 255, 255, 0.04);
            }}
            #footerBtn:disabled {{
                color: #777777;
            }}
            #statusTitle {{
                color: #EDEDED;
                font-size: 12.5px;
                font-weight: 600;
            }}
            #statusText {{
                color: #BDBDBD;
                font-size: 12.5px;
            }}
            #statusText[error="true"] {{
                color: #FF8A96;
            }}
            #statusText[success="true"] {{
                color: #7EE787;
            }}
            #accentLinkBtn {{
                background: transparent;
                border: none;
                color: {self.accent_color};
                font-size: 12.5px;
                font-weight: 600;
                padding: 2px 4px;
            }}
            #accentLinkBtn:hover {{
                text-decoration: underline;
            }}
            #aboutLine {{
                font-size: 17px;
                color: #F0F0F0;
                font-weight: 400;
            }}
            #aboutSubtle {{
                font-size: 14px;
                color: #A8A8A8;
            }}
            #aboutFooterBtn {{
                background: transparent;
                border: none;
                padding: 2px 0px;
                font-size: 15px;
                color: #E2E2E2;
                text-align: left;
            }}
            #aboutFooterBtn:hover {{
                color: {self.accent_color};
                text-decoration: underline;
            }}
            """
        )

    # ------------------------------------------------------------------
    # State & Localization
    # ------------------------------------------------------------------
    def _load_saved_state(self) -> None:
        s = self.settings_mgr.settings
        self.save_input.setText(s.save_path)
        self.video_only_checkbox.setChecked(s.video_only)

        if s.mode == "audio":
            self.radio_audio.setChecked(True)
        else:
            self.radio_video.setChecked(True)

        self._populate_quality_options()
        self._populate_languages()

    def _persist_settings(self) -> None:
        s = self.settings_mgr.settings
        s.language = self.i18n.current_code
        if self.save_input.text().strip():
            s.save_path = self.save_input.text().strip()
        s.mode = "audio" if self.radio_audio.isChecked() else "video"
        q_data = self.quality_combo.currentData()
        if q_data:
            if s.mode == "audio":
                s.audio_quality = str(q_data)
            else:
                s.video_quality = str(q_data)
        s.video_only = self.video_only_checkbox.isChecked()
        self.settings_mgr.save()

    def _populate_quality_options(self) -> None:
        t = self.i18n.t
        is_audio = self.radio_audio.isChecked()
        self.video_only_checkbox.setEnabled(not is_audio)

        saved_val = (
            self.settings_mgr.settings.audio_quality
            if is_audio
            else self.settings_mgr.settings.video_quality
        )

        self.quality_combo.clear()
        if is_audio:
            options = [
                (t("quality_best"), "best"),
                (t("quality_audio_mp3_320"), "mp3_320"),
                (t("quality_audio_mp3_192"), "mp3_192"),
                (t("quality_audio_m4a"), "m4a"),
                (t("quality_audio_opus"), "opus"),
            ]
        else:
            options = [
                (t("quality_best"), "best"),
                ("4K", "2160"),
                ("1440p", "1440"),
                ("1080p", "1080"),
                ("720p", "720"),
            ]

        for label, value in options:
            self.quality_combo.addItem(label, value)

        idx = self.quality_combo.findData(saved_val)
        self.quality_combo.setCurrentIndex(idx if idx >= 0 else 0, emit_signal=False)

    def _populate_languages(self) -> None:
        langs = self.i18n.reload()
        self.lang_combo.clear()
        for info in langs:
            self.lang_combo.addItem(info.name, info.code)
        idx = self.lang_combo.findData(self.i18n.current_code)
        self.lang_combo.setCurrentIndex(idx if idx >= 0 else 0, emit_signal=False)

    def _retranslate_ui(self) -> None:
        t = self.i18n.t
        self.setWindowTitle(t("app_title"))
        self.title_label.setText(t("app_title"))
        self.url_label.setText(t("url_label"))
        self.url_input.setPlaceholderText(t("url_placeholder"))
        self.save_label.setText(t("save_path_label"))
        self.browse_btn.setToolTip(t("choose_folder_tooltip"))

        self.mode_label.setText(t("download_mode_label"))
        self.radio_video.setText(t("mode_video"))
        self.radio_audio.setText(t("mode_audio"))
        self.quality_label.setText(t("quality_label"))

        self.dl_settings_label.setText(t("download_settings_label"))
        self.video_only_checkbox.setText(t("video_only_checkbox"))

        is_downloading = self._download_worker is not None and self._download_worker.isRunning()
        self.download_btn.setText(t("cancel_download") if is_downloading else t("start_download"))

        is_updating = self._update_worker is not None and self._update_worker.isRunning()
        self.update_btn.setText(" " + (t("updating") if is_updating else t("install_update")))
        self.settings_btn.setText(" " + t("settings_about"))

        self.settings_title_label.setText(t("settings_title"))
        self.language_label.setText(t("language_label"))
        self.back_btn.setText(" " + t("back_button"))

        self.about_author_label.setText(t("about_author"))
        self.about_engine_label.setText(t("about_engine", version=get_ytdlp_version()))
        ffmpeg_ok = find_ffmpeg_path() is not None
        self.about_ffmpeg_label.setText(
            t("about_ffmpeg_ok") if ffmpeg_ok else t("about_ffmpeg_missing")
        )
        self.about_powered_label.setText(t("about_powered_by"))

        self.open_website_btn.setText(t("btn_open_website"))
        self.open_downloads_btn.setText(t("btn_open_downloads"))
        self.web_circle_btn.setToolTip(t("tooltip_website"))
        self.yt_circle_btn.setToolTip(t("tooltip_youtube"))
        self.gh_circle_btn.setToolTip(t("tooltip_ytdlp"))
        self.open_folder_link.setText(t("status_open_folder"))

        self._populate_quality_options()

    # ------------------------------------------------------------------
    # Event Handlers
    # ------------------------------------------------------------------
    def _on_mode_changed(self) -> None:
        self._populate_quality_options()
        self._persist_settings()

    def _on_quality_changed(self, _index: int) -> None:
        self._persist_settings()

    def _open_settings_page(self) -> None:
        self._populate_languages()
        self._retranslate_ui()
        self.stack.slide_to_widget(self.settings_page, direction=1)

    # ------------------------------------------------------------------
    # URL Auto-Preview Lifecycle
    # ------------------------------------------------------------------
    @staticmethod
    def _looks_like_video_url(url: str) -> bool:
        low = url.strip().lower()
        if not (low.startswith("http://") or low.startswith("https://")):
            return False
        if len(low) < 14 or "." not in low:
            return False
        return True

    def _on_url_pasted(self, _text: str) -> None:
        # Instant preview animation right after pasting a link!
        self._preview_debounce.stop()
        QTimer.singleShot(30, self._trigger_preview_fetch)

    def _on_url_text_changed(self, text: str) -> None:
        url = text.strip()
        if not url:
            self._preview_debounce.stop()
            self._cancel_preview_worker()
            self._last_preview_url = ""
            self.preview_card.collapse()
            self.download_btn.set_ready(False)
            self._ambient_bg.set_boosted(False)
            return

        if self._looks_like_video_url(url):
            if url != self._last_preview_url:
                self._preview_debounce.start()
        else:
            self._preview_debounce.stop()
            self._cancel_preview_worker()
            self._last_preview_url = ""
            self.preview_card.collapse()
            self.download_btn.set_ready(False)
            self._ambient_bg.set_boosted(False)

    def _cancel_preview_worker(self) -> None:
        if self._preview_worker is not None:
            self._preview_worker.cancel()
            self._preview_worker = None

    def _trigger_preview_fetch(self) -> None:
        url = self.url_input.text().strip()
        if not self._looks_like_video_url(url):
            return
        if url == self._last_preview_url and self.preview_card.isVisible():
            return

        self._cancel_preview_worker()
        self._last_preview_url = url
        self._preview_req_id += 1
        req_id = self._preview_req_id

        # Immediately animate open the playful shimmer skeleton card
        self.preview_card.show_loading()
        self._ambient_bg.set_boosted(True)

        worker = PreviewWorker(req_id, url, parent=self)
        worker.preview_ready.connect(self._on_preview_ready)
        worker.preview_failed.connect(self._on_preview_failed)
        self._preview_worker = worker
        worker.start()

    def _on_preview_ready(self, req_id: int, payload: dict[str, Any]) -> None:
        if req_id != self._preview_req_id:
            return
        self._preview_worker = None

        pixmap: QPixmap | None = None
        raw = payload.get("thumbnail_bytes") or b""
        if raw:
            px = QPixmap()
            if px.loadFromData(raw):
                pixmap = px

        self.preview_card.show_preview(
            title=str(payload.get("title") or ""),
            channel=str(payload.get("channel") or ""),
            duration=str(payload.get("duration") or ""),
            max_res=str(payload.get("max_res") or ""),
            views=str(payload.get("views") or ""),
            thumbnail=pixmap,
        )
        if self._download_worker is None:
            self.download_btn.set_ready(True)

    def _on_preview_failed(self, req_id: int, _error: str) -> None:
        if req_id != self._preview_req_id:
            return
        self._preview_worker = None
        self.preview_card.collapse()
        self.download_btn.set_ready(False)
        self._ambient_bg.set_boosted(False)

    def _on_preview_dismissed(self) -> None:
        self._cancel_preview_worker()
        self.download_btn.set_ready(False)
        self._ambient_bg.set_boosted(False)

    def _on_language_selected(self, _index: int) -> None:
        code = self.lang_combo.currentData()
        if code and self.i18n.set_language(str(code)):
            self._persist_settings()
            self._retranslate_ui()

    def _choose_folder(self) -> None:
        current = self.save_input.text().strip() or str(Path.home() / "Videos")
        chosen = QFileDialog.getExistingDirectory(
            self,
            self.i18n.t("choose_folder_dialog"),
            current,
        )
        if chosen:
            self.save_input.setText(os.path.normpath(chosen))
            self._persist_settings()

    # ------------------------------------------------------------------
    # Download Lifecycle
    # ------------------------------------------------------------------
    def _set_status(
        self,
        text: str,
        *,
        error: bool = False,
        success: bool = False,
        show_progress: bool = False,
        show_open_folder: bool = False,
    ) -> None:
        self.status_panel.show()
        self.status_label.setText(text)
        self.status_label.setProperty("error", "true" if error else "false")
        self.status_label.setProperty("success", "true" if success else "false")
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

        self.progress_bar.setVisible(show_progress)
        self.open_folder_link.setVisible(show_open_folder)

    def _set_inputs_enabled(self, enabled: bool) -> None:
        self.url_input.setEnabled(enabled)
        self.save_input.setEnabled(enabled)
        self.browse_btn.setEnabled(enabled)
        self.radio_video.setEnabled(enabled)
        self.radio_audio.setEnabled(enabled)
        self.quality_combo.setEnabled(enabled)
        self.video_only_checkbox.setEnabled(enabled and not self.radio_audio.isChecked())

    def _on_download_button_clicked(self) -> None:
        if self._download_worker is not None and self._download_worker.isRunning():
            self._download_worker.request_cancel()
            self.download_btn.setEnabled(False)
            return

        t = self.i18n.t
        url = self.url_input.text().strip()
        if not url:
            self.video_title_label.hide()
            self._set_status(t("error_empty_url"), error=True)
            self.url_input.setFocus()
            return

        if not (url.startswith("http://") or url.startswith("https://")):
            self.video_title_label.hide()
            self._set_status(t("error_invalid_url"), error=True)
            self.url_input.setFocus()
            return

        save_dir = self.save_input.text().strip() or self.settings_mgr.settings.save_path
        try:
            Path(save_dir).mkdir(parents=True, exist_ok=True)
        except Exception:
            self.video_title_label.hide()
            self._set_status(t("error_invalid_folder"), error=True)
            return

        self._persist_settings()
        self._last_download_dir = save_dir
        mode = "audio" if self.radio_audio.isChecked() else "video"
        quality = str(self.quality_combo.currentData() or "best")
        video_only = self.video_only_checkbox.isChecked() and mode == "video"

        self._set_inputs_enabled(False)
        self.download_btn.set_cancelling(True)
        self.download_btn.setText(t("cancel_download"))
        self._ambient_bg.set_boosted(True)

        self.video_title_label.hide()
        self.progress_bar.setIndeterminate(True)
        self._set_status(t("status_preparing"), show_progress=True)

        worker = DownloadWorker(url, save_dir, mode, quality, video_only, parent=self)
        worker.stage_changed.connect(self._on_download_stage)
        worker.title_ready.connect(self._on_video_title)
        worker.progress_changed.connect(self._on_download_progress)
        worker.finished_ok.connect(self._on_download_finished)
        worker.failed.connect(self._on_download_failed)
        worker.cancelled.connect(self._on_download_cancelled)
        self._download_worker = worker
        worker.start()

    def _on_video_title(self, title: str) -> None:
        fm = self.video_title_label.fontMetrics()
        elided = fm.elidedText(title, Qt.TextElideMode.ElideRight, max(260, self.width() - 60))
        self.video_title_label.setText(elided)
        self.video_title_label.setToolTip(title)
        self.video_title_label.show()

    def _on_download_stage(self, stage: str) -> None:
        self._active_stage = stage
        t = self.i18n.t
        if stage == "preparing":
            self.progress_bar.setIndeterminate(True)
            self._set_status(t("status_preparing"), show_progress=True)
        elif stage == "merging":
            self.progress_bar.setIndeterminate(True)
            self._set_status(t("status_merging"), show_progress=True)
        elif stage == "converting":
            self.progress_bar.setIndeterminate(True)
            self._set_status(t("status_converting"), show_progress=True)

    def _on_download_progress(self, percent: float, speed: str, eta: str) -> None:
        self._last_progress = (percent, speed, eta)
        self.progress_bar.setValue(percent)
        t = self.i18n.t
        pct_text = f"{percent:.1f}%"
        if speed and eta:
            msg = t("status_downloading", percent=pct_text, speed=speed, eta=eta)
        else:
            msg = t("status_downloading_simple", percent=pct_text)
        self._set_status(msg, show_progress=True)

    def _reset_download_button(self) -> None:
        self._set_inputs_enabled(True)
        self.download_btn.setEnabled(True)
        self.download_btn.set_cancelling(False)
        self.download_btn.setText(self.i18n.t("start_download"))
        self._download_worker = None

    def _on_download_finished(self, save_dir: str) -> None:
        self._last_download_dir = save_dir
        self.progress_bar.setSuccess()
        self._set_status(
            self.i18n.t("status_done"),
            success=True,
            show_progress=True,
            show_open_folder=True,
        )
        self._reset_download_button()

    def _on_download_failed(self, error_message: str) -> None:
        self.progress_bar.setIndeterminate(False)
        self._set_status(
            self.i18n.t("error_download", message=error_message),
            error=True,
            show_progress=False,
        )
        self._reset_download_button()

    def _on_download_cancelled(self) -> None:
        self.progress_bar.setIndeterminate(False)
        self._set_status(self.i18n.t("status_cancelled"), show_progress=False)
        self._reset_download_button()

    # ------------------------------------------------------------------
    # yt-dlp Updater
    # ------------------------------------------------------------------
    def _start_update(self) -> None:
        if self._update_worker is not None and self._update_worker.isRunning():
            return
        self.update_btn.setEnabled(False)
        self.update_btn.setText(" " + self.i18n.t("updating"))

        worker = UpdateWorker(parent=self)
        worker.finished_update.connect(self._on_update_finished)
        self._update_worker = worker
        worker.start()

    def _on_update_finished(self, success: bool, detail: str, changed: bool) -> None:
        self._update_worker = None
        self.update_btn.setEnabled(True)
        self.update_btn.setText(" " + self.i18n.t("install_update"))

        t = self.i18n.t
        if success:
            msg = t("update_success", version=detail) if changed else t("update_up_to_date", version=detail)
            self._set_status(msg, success=True)
            self.about_engine_label.setText(t("about_engine", version=detail))
        else:
            self._set_status(f"{t('update_failed')}: {detail}", error=True)

        QTimer.singleShot(6000, self._maybe_hide_update_toast)

    def _maybe_hide_update_toast(self) -> None:
        if self._download_worker is None and not self.progress_bar.isVisible():
            self.status_panel.hide()


def _configure_app_font(app: QApplication) -> None:
    font = QFont("Segoe UI Variable Text", 10)
    if not font.exactMatch():
        font = QFont("Segoe UI", 10)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)

    # Dark palette fallback for native menus & dialogs
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#202020"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#F3F3F3"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#1C1C1C"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#F3F3F3"))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#8D8D8D"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#2C2C2C"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#F3F3F3"))
    app.setPalette(palette)


def main() -> int:
    if "--self-test" in sys.argv:
        mgr = LocalizationManager(LANGS_DIR)
        report = {
            "frozen": getattr(sys, "frozen", False),
            "langs_dir": str(LANGS_DIR),
            "languages": [l.code for l in mgr.available_languages()],
            "ffmpeg": find_ffmpeg_path(),
            "yt_dlp": get_ytdlp_version(),
            "settings_path": str(SETTINGS_PATH),
        }
        out_idx = sys.argv.index("--self-test") + 1
        if out_idx < len(sys.argv):
            import json

            Path(sys.argv[out_idx]).write_text(
                json.dumps(report, indent=2), encoding="utf-8"
            )
        return 0

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    _configure_app_font(app)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
