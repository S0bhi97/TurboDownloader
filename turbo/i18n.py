"""Translations / الترجمة (Arabic <-> English).

The language is chosen in this order:
1. "language" in settings.json (changed from the Settings dialog)
2. language.txt next to the program (written by the installer)
3. The Windows display language (Arabic -> ar, anything else -> en)
"""
import json
import os
import sys

APP_DIR = os.path.join(os.path.expanduser("~"), ".turbo_downloader")
SETTINGS_PATH = os.path.join(APP_DIR, "settings.json")
LANGUAGES = {"ar": "العربية", "en": "English"}


def _program_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _system_language():
    try:
        if sys.platform.startswith("win"):
            import ctypes
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return "ar" if (lang_id & 0x3FF) == 0x01 else "en"
        import locale
        loc = (locale.getlocale()[0] or os.environ.get("LANG", "")).lower()
        return "ar" if loc.startswith("ar") else "en"
    except Exception:
        return "en"


def _detect():
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as f:
            settings = json.load(f)
    except Exception:
        settings = {}
    try:
        with open(os.path.join(_program_dir(), "language.txt"), encoding="utf-8") as f:
            installer_lang = f.read().strip().lower()
    except Exception:
        installer_lang = ""
    # A new choice in the installer wins over the language saved earlier
    if installer_lang in LANGUAGES and settings.get("installer_language") != installer_lang:
        settings["language"] = settings["installer_language"] = installer_lang
        try:
            os.makedirs(APP_DIR, exist_ok=True)
            with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        return installer_lang
    if settings.get("language") in LANGUAGES:
        return settings["language"]
    return _system_language()


LANG = _detect()


def set_language(settings, lang):
    """Saved in settings; takes effect the next time the program starts."""
    settings["language"] = lang
    settings.save()


def T(text, **kw):
    if LANG == "en":
        text = EN.get(text, text)
    return text.format(**kw) if kw else text


EN = {
    # ---------------------------------------------------------------- main window
    "اسم الملف": "File name",
    "الحجم": "Size",
    "التقدم": "Progress",
    "السرعة": "Speed",
    "الوقت المتبقي": "Time left",
    "الحالة": "Status",
    "تاريخ الإضافة": "Date added",
    "كل التحميلات": "All downloads",
    "  فيديو": "  Video",
    "  صوت": "  Music",
    "  ملفات مضغوطة": "  Compressed",
    "  مستندات": "  Documents",
    "  برامج": "  Programs",
    "  صور": "  Images",
    "  أخرى": "  Other",
    "جاري التحميل": "Downloading",
    "غير مكتمل": "Unfinished",
    "مكتمل": "Finished",
    "الأدوات": "Tools",
    "إضافة رابط": "Add URL",
    "مجموعة روابط": "Batch URLs",
    "استئناف": "Resume",
    "إيقاف": "Pause",
    "إيقاف الكل": "Stop all",
    "استئناف الكل": "Resume all",
    "حذف": "Delete",
    "فتح الفولدر": "Open folder",
    "الإعدادات": "Settings",
    "🔍 بحث في التحميلات...": "🔍 Search downloads...",
    "فتح البرنامج": "Open Turbo Downloader",
    "خروج": "Exit",
    "  التحميلات: {n}   •   جاري: {a}   •   مكتمل: {d}":
        "  Downloads: {n}   •   Active: {a}   •   Finished: {d}",
    "السرعة الكلية: {s}  ": "Total speed: {s}  ",
    "جاري: {a} — {s}": "Active: {a} — {s}",
    " — توربو داونلودر": "",
    "<b>الرابط:</b>": "<b>URL:</b>",
    "<b>المسار:</b>": "<b>Path:</b>",
    "<b>التفاصيل:</b>": "<b>Details:</b>",
    "<b>الأجزاء:</b>": "<b>Segments:</b>",
    "تم تحميل {a} من {b}": "Downloaded {a} of {b}",
    "الاتصالات: {n}": "Connections: {n}",
    "الاستكمال: ": "Resume: ",
    "مدعوم": "supported",
    "غير مدعوم": "not supported",
    "تأكيد الحذف": "Confirm delete",
    "حذف {n} تحميل من القائمة؟": "Remove {n} download(s) from the list?",
    "حذف {n} تحميل مع الملفات من الجهاز نهائيًا؟":
        "Permanently delete {n} download(s) and their files from disk?",
    "فتح الملف": "Open file",
    "إعادة التحميل من الأول": "Restart download",
    "نسخ الرابط": "Copy URL",
    "حذف من القائمة": "Remove from list",
    "حذف مع الملف": "Delete with file",
    "اكتمل التحميل ✅": "Download complete ✅",
    "البرنامج شغال في الخلفية والتحميلات مكملة":
        "Turbo Downloader is still running in the background",
    # ---------------------------------------------------------------- add dialog
    "إضافة تحميل جديد": "Add new download",
    "الصق الرابط هنا (يوتيوب، فيسبوك، تيك توك، أو أي رابط ملف)":
        "Paste a link here (YouTube, Facebook, TikTok, or any file URL)",
    "تحليل الرابط": "Analyze",
    "الرابط:": "URL:",
    "اسم الملف:": "File name:",
    "الجودة:": "Quality:",
    "استعراض...": "Browse...",
    "حفظ في:": "Save to:",
    "  (تلقائي حسب نوع الملف)": "  (automatic by file type)",
    "تحميل قائمة التشغيل كاملة": "Download the whole playlist",
    "تحميل الترجمة (عربي / إنجليزي) لو موجودة": "Download subtitles (Arabic / English) if available",
    "ابدأ التحميل": "Start download",
    "تحميل لاحقًا": "Download later",
    "إلغاء": "Cancel",
    "اختار فولدر الحفظ": "Choose save folder",
    "⏳ جاري تحليل الرابط...": "⏳ Analyzing link...",
    "\n(تقدر تضغط «ابدأ التحميل» وهيحاول يحمله كملف عادي)":
        "\n(You can still press “Start download” to try it as a regular file)",
    "الموقع: ": "Site: ",
    "القناة: ": "Channel: ",
    "المدة: ": "Duration: ",
    "قائمة تشغيل: {n} فيديو": "Playlist: {n} videos",
    "⚠️ FFmpeg مش موجود - الجودات العالية (1080p+) محتاجاه":
        "⚠️ FFmpeg not found - needed for 1080p and higher",
    "الحجم: ": "Size: ",
    "النوع: ": "Type: ",
    "غير معروف": "unknown",
    "مدعوم ✅ (تحميل متعدد الاتصالات)": "supported ✅ (multi-connection)",
    "غير مدعوم ⚠️": "not supported ⚠️",
    # ---------------------------------------------------------------- batch dialog
    "إضافة مجموعة روابط": "Add multiple URLs",
    "حط كل رابط في سطر (فيديوهات يوتيوب أو ملفات):": "One link per line (YouTube videos or files):",
    "أفضل جودة": "Best quality",
    "جودة الفيديوهات:": "Video quality:",
    "إضافة وبدء التحميل": "Add and start",
    # ---------------------------------------------------------------- settings
    "فولدر التحميل:": "Download folder:",
    "تقسيم التحميلات في فولدرات حسب النوع (Video, Music, Programs ...)":
        "Sort downloads into folders by type (Video, Music, Programs ...)",
    "عدد الاتصالات لكل ملف:": "Connections per file:",
    "عدد التحميلات في نفس الوقت:": "Simultaneous downloads:",
    "بدون حد": "Unlimited",
    "حد السرعة:": "Speed limit:",
    "عدد مرات إعادة المحاولة:": "Retry attempts:",
    "مثال: http://127.0.0.1:8080  أو  socks5://127.0.0.1:1080":
        "e.g. http://127.0.0.1:8080  or  socks5://127.0.0.1:1080",
    "بروكسي:": "Proxy:",
    "مسار FFmpeg:": "FFmpeg path:",
    "غير موجود": "not found",
    "مراقبة الحافظة (يلقط أي رابط تنسخه)": "Monitor clipboard (catch any link you copy)",
    "إشعار لما التحميل يخلص": "Notify when a download finishes",
    "<b>الربط مع المتصفح</b> — الطريقة الأفضل: ثبّت الإضافة من فولدر <code>browser_extension</code> "
    "(شوف ملف README).<br>أو اعمل Bookmark جديد وحط فيه الكود ده كرابط، واضغط عليه في أي صفحة فيديو:":
        "<b>Browser integration</b> — best option: install the extension from the "
        "<code>browser_extension</code> folder (see README).<br>Or create a new bookmark with this "
        "code as its URL and click it on any video page:",
    "نسخ الكود": "Copy code",
    "حفظ": "Save",
    "اختار فولدر": "Choose folder",
    "اختار ffmpeg": "Choose ffmpeg",
    "اللغة:": "Language:",
    "اللغة الجديدة هتشتغل لما تفتح البرنامج تاني.": "The new language will apply after you restart the program.",
    # ---------------------------------------------------------------- engine
    "في الانتظار": "Queued",
    "متوقف": "Paused",
    "اكتمل": "Complete",
    "خطأ": "Error",
    "فيديو": "Video",
    "صوت": "Music",
    "ملفات مضغوطة": "Compressed",
    "مستندات": "Documents",
    "برامج": "Programs",
    "صور": "Images",
    "أخرى": "Other",
    "جاري الاتصال بالسيرفر...": "Connecting to server...",
    "اتصال واحد (السيرفر لا يدعم التقسيم)": "Single connection (server doesn't support ranges)",
    "تعذر الاتصال: {r}": "Connection failed: {r}",
    "يوتيوب طالب تسجيل دخول (جرب تحدّث yt-dlp أو استخدم بروكسي)":
        "YouTube is asking to sign in (try updating yt-dlp or using a proxy)",
    "الفيديو خاص": "This video is private",
    "الفيديو غير متاح": "Video unavailable",
    "الرابط غير صحيح - لازم يبدأ بـ http:// أو https://": "Invalid link - it must start with http:// or https://",
    "جاري جلب معلومات الفيديو...": "Fetching video info...",
    "خطأ من السيرفر ({c})": "Server error ({c})",
    "أفضل جودة متاحة": "Best available quality",
    "أفضل جودة متاحة (بدون FFmpeg)": "Best available quality (no FFmpeg)",
    "صوت فقط MP3": "Audio only MP3",
    "صوت فقط (M4A)": "Audio only (M4A)",
    "مكتبة yt-dlp غير مثبتة": "yt-dlp is not installed",
    "جاري تحميل {p}": "Downloading {p}",
    "جاري المعالجة...": "Processing...",
    "تعذر إكمال التحميل": "Could not complete the download",
    "فشل التحميل": "Download failed",
    "ممنوع الوصول (403) - الرابط ممكن يكون انتهى": "Access denied (403) - the link may have expired",
    "الملف غير موجود (404)": "File not found (404)",
    "نطاق غير صالح (416)": "Invalid range (416)",
    "طلبات كتير - حاول بعد شوية (429)": "Too many requests - try again later (429)",
    "جاري دمج الصوت والفيديو...": "Merging audio and video...",
    "جاري التحويل إلى MP3...": "Converting to MP3...",
    "السيرفر رفض التحميل المقسم": "Server refused ranged download",
    "<script>window.close()</script>تمت الإضافة إلى Turbo Downloader":
        "<script>window.close()</script>Added to Turbo Downloader",
}
