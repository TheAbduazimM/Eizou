"""Crisp vector SVG icons rendered for HiDPI Windows 11 screens."""

from __future__ import annotations

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer


APP_ICON_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FF3B4E"/>
      <stop offset="100%" stop-color="#C8102E"/>
    </linearGradient>
    <linearGradient id="tab" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FF6B78"/>
      <stop offset="100%" stop-color="#E11D3B"/>
    </linearGradient>
  </defs>
  <path d="M8 14 C8 10.5 10.5 8 14 8 L25 8 L31 14 L50 14 C53.5 14 56 16.5 56 20 L56 24 L8 24 Z" fill="url(#tab)"/>
  <rect x="6" y="18" width="52" height="38" rx="9" fill="url(#bg)"/>
  <path d="M26 28.5 L42 37 L26 45.5 Z" fill="#FFFFFF"/>
</svg>
"""

FOLDER_BUTTON_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <path d="M4 4.5C4 3.67 4.67 3 5.5 3H10.1C10.55 3 10.97 3.2 11.26 3.54L12.6 5.15H18.5C19.33 5.15 20 5.82 20 6.65V18.5C20 19.33 19.33 20 18.5 20H5.5C4.67 20 4 19.33 4 18.5V4.5Z" fill="#F2F2F2"/>
</svg>
"""

UPDATE_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">
  <line x1="12" y1="4" x2="12" y2="15.5"/>
  <polyline points="7.5 11.5 12 16 16.5 11.5"/>
  <line x1="6" y1="20" x2="18" y2="20"/>
</svg>
"""

GEAR_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round">
  <circle cx="12" cy="12" r="3.2"/>
  <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>
</svg>
"""

BACK_ARROW_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">
  <line x1="19" y1="12" x2="5" y2="12"/>
  <polyline points="11 6 5 12 11 18"/>
</svg>
"""

CHEVRON_DOWN_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
  <polyline points="5 7.5 10 12.5 15 7.5"/>
</svg>
"""

CHEVRON_UP_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
  <polyline points="5 12.5 10 7.5 15 12.5"/>
</svg>
"""

WEBSITE_CIRCLE_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="webGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#A855F7"/>
      <stop offset="100%" stop-color="#6366F1"/>
    </linearGradient>
  </defs>
  <circle cx="32" cy="32" r="30" fill="url(#webGrad)"/>
  <circle cx="32" cy="32" r="15" fill="none" stroke="#FFFFFF" stroke-width="2.6"/>
  <ellipse cx="32" cy="32" rx="7.5" ry="15" fill="none" stroke="#FFFFFF" stroke-width="2.3"/>
  <line x1="17" y1="32" x2="47" y2="32" stroke="#FFFFFF" stroke-width="2.3"/>
  <path d="M19.5 24.5 Q32 27.5 44.5 24.5" fill="none" stroke="#FFFFFF" stroke-width="2.0"/>
  <path d="M19.5 39.5 Q32 36.5 44.5 39.5" fill="none" stroke="#FFFFFF" stroke-width="2.0"/>
</svg>
"""

YOUTUBE_CIRCLE_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <circle cx="32" cy="32" r="30" fill="#FF0000"/>
  <rect x="16" y="21" width="32" height="22" rx="6" fill="#FFFFFF"/>
  <polygon points="29,26.5 39,32 29,37.5" fill="#FF0000"/>
</svg>
"""

GITHUB_CIRCLE_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <circle cx="32" cy="32" r="30" fill="#1E96D8"/>
  <path d="M32 16C23.16 16 16 23.16 16 32c0 7.07 4.58 13.06 10.94 15.18.8.15 1.1-.35 1.1-.77 0-.38-.02-1.64-.02-2.98-4.45.97-5.39-1.89-5.39-1.89-.73-1.85-1.78-2.34-1.78-2.34-1.45-.99.11-.97.11-.97 1.61.11 2.45 1.65 2.45 1.65 1.43 2.45 3.74 1.74 4.66 1.33.14-1.03.56-1.74 1.02-2.14-3.55-.4-7.29-1.78-7.29-7.91 0-1.75.62-3.18 1.65-4.3-.17-.4-.72-2.03.16-4.24 0 0 1.34-.43 4.4 1.64a15.3 15.3 0 0 1 8.02 0c3.06-2.07 4.4-1.64 4.4-1.64.88 2.21.33 3.84.16 4.24 1.03 1.12 1.65 2.55 1.65 4.3 0 6.15-3.75 7.5-7.31 7.9.57.5 1.09 1.47 1.09 2.96 0 2.14-.02 3.86-.02 4.39 0 .43.29.93 1.1.77C43.42 45.06 48 39.07 48 32c0-8.84-7.16-16-16-16z" fill="#FFFFFF"/>
</svg>
"""

FOLDER_CIRCLE_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <circle cx="32" cy="32" r="30" fill="#0A66C2"/>
  <path d="M18 22.5C18 20.57 19.57 19 21.5 19H28.3C29.15 19 29.96 19.38 30.5 20.03L32.6 22.5H42.5C44.43 22.5 46 24.07 46 26V41.5C46 43.43 44.43 45 42.5 45H21.5C19.57 45 18 43.43 18 41.5V22.5Z" fill="#FFFFFF"/>
</svg>
"""


def svg_to_pixmap(svg_text: str, size: int, color: str = "#EAEAEA", dpr: float = 2.0) -> QPixmap:
    rendered_svg = svg_text.replace("{color}", color)
    px_size = int(round(size * dpr))
    pixmap = QPixmap(px_size, px_size)
    pixmap.fill(Qt.GlobalColor.transparent)
    renderer = QSvgRenderer(QByteArray(rendered_svg.encode("utf-8")))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(dpr)
    return pixmap


def svg_to_icon(svg_text: str, size: int = 20, color: str = "#EAEAEA") -> QIcon:
    return QIcon(svg_to_pixmap(svg_text, size=size, color=color))
