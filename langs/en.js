// English localization for YouTube Downloader
// To add a new language, copy this file (for example: fr.js) and translate the values.

export default {
  _meta: {
    code: "en",
    name: "English [EN]",
  },

  app_title: "Eizou",
  url_label: "Video URL:",
  url_placeholder: "https://www.youtube.com/watch?v=...",
  save_path_label: "Save location:",
  choose_folder_tooltip: "Choose folder",
  choose_folder_dialog: "Choose download folder",

  download_mode_label: "Download mode:",
  mode_video: "Video",
  mode_audio: "Audio",

  quality_label: "Quality:",
  quality_best: "Best available",
  quality_audio_mp3_320: "MP3 (320 kbps)",
  quality_audio_mp3_192: "MP3 (192 kbps)",
  quality_audio_m4a: "M4A (AAC)",
  quality_audio_opus: "OPUS",

  download_settings_label: "Download settings:",
  video_only_checkbox: "Video only (no audio)",

  start_download: "Start download",
  cancel_download: "Cancel download",

  install_update: "Install update",
  updating: "Updating...",
  update_success: "yt-dlp updated ({version})",
  update_up_to_date: "Already up to date ({version})",
  update_failed: "Failed to update yt-dlp",

  settings_about: "Settings / About",
  settings_title: "Settings",
  language_label: "Application language",
  back_button: "Back",

  about_author: "Created by: AbduazimM • theabduazimm.uz",
  about_engine: "yt-dlp engine: {version}",
  about_ffmpeg_ok: "FFmpeg: bundled (4K / MP3 supported)",
  about_ffmpeg_missing: "FFmpeg: not found",
  about_powered_by: "Eizou powered by yt-dlp | theabduazimm.uz",

  btn_open_website: "Website: theabduazimm.uz",
  btn_open_downloads: "Downloads folder",
  tooltip_website: "Open theabduazimm.uz",
  tooltip_youtube: "Open YouTube",
  tooltip_ytdlp: "yt-dlp on GitHub",

  status_preparing: "Fetching video info...",
  status_downloading: "Downloading: {percent} • {speed} • ETA {eta}",
  status_downloading_simple: "Downloading: {percent}",
  status_merging: "Merging video and audio...",
  status_converting: "Converting audio...",
  status_done: "Download complete!",
  status_cancelled: "Download cancelled",
  status_open_folder: "Open folder",

  error_empty_url: "Please enter a video URL",
  error_invalid_url: "Please enter a valid URL (http:// or https://)",
  error_invalid_folder: "Could not create save folder",
  error_download: "Download error: {message}",
};
