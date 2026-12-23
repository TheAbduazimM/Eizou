// Russian localization for YouTube Downloader
// To add a new language, copy this file (for example: fr.js) and translate the values.

export default {
  _meta: {
    code: "ru",
    name: "Русский [RU]",
  },

  app_title: "Eizou",
  url_label: "Ссылка на видео:",
  url_placeholder: "https://www.youtube.com/watch?v=...",
  save_path_label: "Место сохранения:",
  choose_folder_tooltip: "Выбрать папку",
  choose_folder_dialog: "Выберите папку для сохранения",

  download_mode_label: "Режим загрузки:",
  mode_video: "Видео",
  mode_audio: "Аудио",

  quality_label: "Качество:",
  quality_best: "Максимально доступное",
  quality_audio_mp3_320: "MP3 (320 кбит/с)",
  quality_audio_mp3_192: "MP3 (192 кбит/с)",
  quality_audio_m4a: "M4A (AAC)",
  quality_audio_opus: "OPUS",

  download_settings_label: "Настройки загрузки:",
  video_only_checkbox: "Только видеоряд (без звука)",

  start_download: "Начать загрузку",
  cancel_download: "Отменить загрузку",

  install_update: "Установить обновление",
  updating: "Обновление...",
  update_success: "yt-dlp обновлён ({version})",
  update_up_to_date: "Уже последняя версия ({version})",
  update_failed: "Не удалось обновить yt-dlp",

  settings_about: "Настройки / О программе",
  settings_title: "Настройки",
  language_label: "Язык программы",
  back_button: "Назад",

  about_author: "Автор и разработка: AbduazimM • theabduazimm.uz",
  about_engine: "Движок yt-dlp: {version}",
  about_ffmpeg_ok: "FFmpeg: встроенный (поддержка 4K / MP3)",
  about_ffmpeg_missing: "FFmpeg: не найден",
  about_powered_by: "Eizou на базе yt-dlp | theabduazimm.uz",

  btn_open_website: "Сайт: theabduazimm.uz",
  btn_open_downloads: "Папка загрузок",
  tooltip_website: "Открыть theabduazimm.uz",
  tooltip_youtube: "Открыть YouTube",
  tooltip_ytdlp: "GitHub yt-dlp",

  status_preparing: "Получение информации о видео...",
  status_downloading: "Загрузка: {percent} • {speed} • осталось {eta}",
  status_downloading_simple: "Загрузка: {percent}",
  status_merging: "Объединение видео и аудио...",
  status_converting: "Конвертация аудио...",
  status_done: "Загрузка завершена!",
  status_cancelled: "Загрузка отменена",
  status_open_folder: "Открыть папку",

  error_empty_url: "Введите ссылку на видео",
  error_invalid_url: "Введите корректную ссылку (http:// или https://)",
  error_invalid_folder: "Не удалось создать папку сохранения",
  error_download: "Ошибка загрузки: {message}",
};
