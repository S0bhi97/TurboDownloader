"""
محرك التحميل - Turbo Downloader
- تحميل HTTP/HTTPS متعدد الاتصالات (حتى 32 اتصال) مع تقسيم ديناميكي للأجزاء زي IDM
- استكمال التحميل بعد الإيقاف أو قفل البرنامج
- تحميل فيديوهات يوتيوب و +1000 موقع عن طريق yt-dlp
"""
import email.message
import json
import math
import mimetypes
import os
import re
import shutil
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import asdict, dataclass, field

from .i18n import T

APP_NAME = "Turbo Downloader"
APP_DIR = os.path.join(os.path.expanduser("~"), ".turbo_downloader")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
CHUNK = 64 * 1024
MIN_SPLIT = 512 * 1024        # أصغر جزء ممكن يتقسم
MIN_SEGMENT = 1024 * 1024     # أصغر حجم لجزء في التقسيم الأول

# ------------------------------------------------------------------ التصنيفات
CATEGORIES = {
    "video": (T("فيديو"), "Video", ("mp4", "mkv", "webm", "avi", "mov", "flv", "wmv", "m4v",
                                  "3gp", "ts", "mpg", "mpeg", "m2ts", "vob")),
    "audio": (T("صوت"), "Music", ("mp3", "m4a", "aac", "wav", "flac", "ogg", "opus", "wma", "amr")),
    "compressed": (T("ملفات مضغوطة"), "Compressed", ("zip", "rar", "7z", "tar", "gz", "bz2", "xz",
                                                    "tgz", "iso", "img", "cab")),
    "documents": (T("مستندات"), "Documents", ("pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx",
                                           "txt", "epub", "csv", "odt", "rtf", "srt")),
    "programs": (T("برامج"), "Programs", ("exe", "msi", "apk", "dmg", "deb", "rpm", "appimage",
                                       "bat", "jar", "xapk", "pkg")),
    "images": (T("صور"), "Images", ("jpg", "jpeg", "png", "gif", "webp", "bmp", "svg", "ico", "tiff")),
    "other": (T("أخرى"), "Other", ()),
}
DOWNLOAD_EXTS = {e for _, _, exts in CATEGORIES.values() for e in exts}


def category_for(filename):
    ext = os.path.splitext(filename or "")[1].lower().lstrip(".")
    for key, (_, _, exts) in CATEGORIES.items():
        if ext in exts:
            return key
    return "other"


def url_has_download_ext(url):
    path = urllib.parse.urlparse(url).path
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    return ext in DOWNLOAD_EXTS


# ------------------------------------------------------------------ أدوات تنسيق
LTR = "\u2066{}\u2069"   # عزل النص الإنجليزي عشان يظهر صح جوه الواجهة العربي


def human_size(n):
    return LTR.format(_human_size(n)) if n and n > 0 else "-"


def _human_size(n):
    if not n or n < 0:
        return "-"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} PB"


def human_speed(bps):
    return LTR.format(_human_size(bps) + "/s") if bps and bps > 0 else "-"


def human_time(sec):
    if sec is None or sec <= 0 or sec == float("inf"):
        return "-"
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    if h:
        return LTR.format(f"{h}:{m:02d}:{s:02d}")
    return LTR.format(f"{m}:{s:02d}")


def sanitize_filename(name):
    name = urllib.parse.unquote(name or "").strip()
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    name = name.strip(" .")
    if len(name) > 200:
        base, ext = os.path.splitext(name)
        name = base[:200 - len(ext)] + ext
    return name or "download"


_PATH_LOCK = threading.Lock()


def reserve_path(folder, name):
    """يختار اسم ملف مش مستخدم ويحجزه فورًا (عشان تحميلين ما ياخدوش نفس الاسم)"""
    with _PATH_LOCK:
        path = unique_path(folder, name)
        open(path + ".part", "ab").close()
        return path


def unique_path(folder, name):
    path = os.path.join(folder, name)
    base, ext = os.path.splitext(name)
    i = 1
    while os.path.exists(path) or os.path.exists(path + ".part"):
        path = os.path.join(folder, f"{base} ({i}){ext}")
        i += 1
    return path


def app_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def find_ffmpeg(settings=None):
    p = (settings or {}).get("ffmpeg_path") if settings else None
    if p and os.path.exists(p):
        return p
    for name in ("ffmpeg.exe", "ffmpeg"):
        cand = os.path.join(app_base_dir(), name)
        if os.path.isfile(cand):
            return cand
    w = shutil.which("ffmpeg")
    if w:
        return w
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


# ------------------------------------------------------------------ الإعدادات
DEFAULT_SETTINGS = {
    "save_dir": os.path.join(os.path.expanduser("~"), "Downloads", "Turbo Downloader"),
    "connections": 8,
    "max_concurrent": 3,
    "speed_limit_kb": 0,
    "clipboard_monitor": True,
    "category_folders": True,
    "ffmpeg_path": "",
    "browser_port": 9614,
    "notify_on_complete": True,
    "retries": 8,
    "proxy": "",
}


class Settings(dict):
    path = os.path.join(APP_DIR, "settings.json")

    def __init__(self):
        super().__init__(DEFAULT_SETTINGS)
        try:
            with open(self.path, encoding="utf-8") as f:
                self.update(json.load(f))
        except Exception:
            pass

    def save(self):
        os.makedirs(APP_DIR, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self, f, ensure_ascii=False, indent=2)


def target_dir(settings, explicit_dir, category):
    base = explicit_dir or settings["save_dir"]
    if settings.get("category_folders") and not explicit_dir:
        base = os.path.join(base, CATEGORIES.get(category, CATEGORIES["other"])[1])
    os.makedirs(base, exist_ok=True)
    return base


# ------------------------------------------------------------------ عنصر التحميل
STATUS_AR = {
    "queued": T("في الانتظار"),
    "downloading": T("جاري التحميل"),
    "paused": T("متوقف"),
    "completed": T("اكتمل"),
    "error": T("خطأ"),
}


@dataclass
class DownloadItem:
    url: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    kind: str = "auto"            # auto | http | media
    filename: str = ""
    filepath: str = ""
    save_dir: str = ""
    category: str = "other"
    total: int = 0
    downloaded: int = 0
    status: str = "queued"
    error: str = ""
    detail: str = ""
    resumable: bool = False
    segments: list = field(default_factory=list)   # [[start, end, pos], ...]
    headers: dict = field(default_factory=dict)
    # خيارات الميديا
    fmt: str = ""
    audio_only: bool = False
    playlist: bool = False
    subtitles: bool = False
    added: float = field(default_factory=time.time)
    finished_at: float = 0
    # قيم لحظية (مش بتتحفظ)
    speed: float = 0
    eta: float = 0
    connections: int = 0

    TRANSIENT = ("speed", "eta", "connections")

    def to_dict(self):
        d = asdict(self)
        for k in self.TRANSIENT:
            d.pop(k, None)
        return d

    @classmethod
    def from_dict(cls, d):
        known = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        return cls(**known)

    @property
    def progress(self):
        if self.status == "completed":
            return 100.0
        if self.total > 0:
            return min(100.0, self.downloaded * 100.0 / self.total)
        return -1


# ------------------------------------------------------------------ تحديد السرعة
class RateLimiter:
    def __init__(self):
        self.rate = 0
        self.lock = threading.Lock()
        self.allowance = 0.0
        self.last = time.monotonic()

    def set_rate_kb(self, kb):
        self.rate = max(0, int(kb or 0)) * 1024

    def consume(self, n):
        rate = self.rate
        if rate <= 0:
            return
        with self.lock:
            now = time.monotonic()
            self.allowance = min(rate, self.allowance + (now - self.last) * rate)
            self.last = now
            self.allowance -= n
            wait = -self.allowance / rate if self.allowance < 0 else 0
        if wait > 0:
            time.sleep(min(wait, 2))


# ------------------------------------------------------------------ HTTP
class NeedsMedia(Exception):
    """الرابط صفحة ويب مش ملف - نحوله لمحرك الفيديو"""


def build_opener(settings):
    handlers = []
    proxy = (settings or {}).get("proxy")
    if proxy:
        handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    return urllib.request.build_opener(*handlers)


def open_url(url, settings=None, headers=None, timeout=30):
    h = {"User-Agent": UA, "Accept": "*/*", "Accept-Encoding": "identity"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    return build_opener(settings).open(req, timeout=timeout)


def filename_from_headers(headers):
    cd = headers.get("Content-Disposition")
    if not cd:
        return None
    msg = email.message.Message()
    msg["content-disposition"] = cd
    try:
        return msg.get_filename()
    except Exception:
        m = re.search(r'filename="?([^";]+)', cd)
        return m.group(1) if m else None


def filename_from_url(url):
    path = urllib.parse.urlparse(url).path
    name = os.path.basename(path.rstrip("/"))
    return urllib.parse.unquote(name) if name else None


def probe_http(url, settings=None, headers=None):
    """يجيب معلومات الملف: الاسم والحجم وهل يدعم الاستكمال"""
    hdr = dict(headers or {})
    hdr["Range"] = "bytes=0-"
    r = open_url(url, settings, hdr)
    try:
        h = r.headers
        ctype = (h.get("Content-Type") or "").lower()
        final_url = r.geturl()
        total, resumable = 0, False
        if r.status == 206:
            m = re.search(r"/(\d+)", h.get("Content-Range") or "")
            if m:
                total = int(m.group(1))
                resumable = True
        else:
            cl = h.get("Content-Length")
            total = int(cl) if cl and cl.isdigit() else 0
        name = filename_from_headers(h) or filename_from_url(final_url) or filename_from_url(url)
        if not name:
            name = "download"
        if not os.path.splitext(name)[1]:
            ext = mimetypes.guess_extension(ctype.split(";")[0].strip()) if ctype else None
            if ext:
                name += ext
        return {
            "filename": sanitize_filename(name),
            "total": total,
            "resumable": resumable,
            "content_type": ctype,
            "is_html": "text/html" in ctype or "application/xhtml" in ctype,
        }
    finally:
        r.close()


class BaseTask(threading.Thread):
    def __init__(self, item, settings, limiter):
        super().__init__(daemon=True)
        self.item = item
        self.settings = settings
        self.limiter = limiter
        self.stop_evt = threading.Event()
        self.result = None          # completed | paused | error | needs_media
        self._last_bytes = 0
        self._last_t = time.monotonic()

    def stop(self):
        self.stop_evt.set()

    def _update_speed(self, force=False):
        now = time.monotonic()
        dt = now - self._last_t
        if dt < 0.5 and not force:
            return
        inst = (self.item.downloaded - self._last_bytes) / dt if dt > 0 else 0
        self.item.speed = inst if self.item.speed == 0 else self.item.speed * 0.6 + inst * 0.4
        self._last_bytes, self._last_t = self.item.downloaded, now
        if self.item.total and self.item.speed > 0:
            self.item.eta = (self.item.total - self.item.downloaded) / self.item.speed
        else:
            self.item.eta = 0


class HttpTask(BaseTask):
    """تحميل ملف مباشر بأكثر من اتصال في نفس الوقت"""

    def run(self):
        it = self.item
        it.status, it.error, it.speed = "downloading", "", 0
        try:
            part = it.filepath + ".part" if it.filepath else ""
            if not it.filepath or (it.segments and not os.path.exists(part)) or not it.total:
                self._probe()
            self._last_bytes = it.downloaded
            if it.resumable and it.total > 0:
                self._run_segmented()
            else:
                self._run_single()
            if self.stop_evt.is_set():
                self.result = "paused"
                return
            os.replace(it.filepath + ".part", it.filepath)
            it.downloaded = it.total = os.path.getsize(it.filepath)
            it.segments = []
            self.result = "completed"
        except NeedsMedia:
            self.result = "needs_media"
        except Exception as e:  # noqa
            if self.stop_evt.is_set():
                self.result = "paused"
            else:
                it.error = friendly_error(e)
                self.result = "error"
        finally:
            it.speed, it.eta, it.connections = 0, 0, 0

    # -------------------------------------------------------------- probe
    def _probe(self):
        it = self.item
        it.detail = T("جاري الاتصال بالسيرفر...")
        info = probe_http(it.url, self.settings, it.headers)
        if info["is_html"] and it.kind == "auto":
            raise NeedsMedia()
        it.total = info["total"]
        it.resumable = info["resumable"]
        if not it.filename:
            it.filename = info["filename"]
        it.category = category_for(it.filename)
        folder = target_dir(self.settings, it.save_dir, it.category)
        if not it.filepath:
            it.filepath = reserve_path(folder, sanitize_filename(it.filename))
            it.filename = os.path.basename(it.filepath)
        it.segments = []
        it.downloaded = 0
        it.kind = "http"
        it.detail = ""

    # -------------------------------------------------------------- single
    def _run_single(self):
        it = self.item
        it.connections = 1
        it.detail = T("اتصال واحد (السيرفر لا يدعم التقسيم)")
        it.downloaded = 0
        self._last_bytes = 0
        retries = 0
        while True:
            try:
                with open_url(it.url, self.settings, it.headers) as r, \
                        open(it.filepath + ".part", "wb") as f:
                    cl = r.headers.get("Content-Length")
                    if cl and cl.isdigit():
                        it.total = int(cl)
                    it.downloaded = 0
                    while not self.stop_evt.is_set():
                        chunk = r.read(CHUNK)
                        if not chunk:
                            break
                        f.write(chunk)
                        it.downloaded += len(chunk)
                        self.limiter.consume(len(chunk))
                        self._update_speed()
                return
            except Exception:
                retries += 1
                if self.stop_evt.is_set() or retries > self.settings.get("retries", 8):
                    raise
                time.sleep(min(2 * retries, 10))

    # -------------------------------------------------------------- segmented
    def _run_segmented(self):
        it = self.item
        part = it.filepath + ".part"
        if not os.path.exists(part) or os.path.getsize(part) != it.total:
            with open(part, "wb") as f:
                f.truncate(it.total)
            it.segments = []
        n = max(1, min(32, int(self.settings.get("connections", 8))))
        if not it.segments:
            seg_size = max(math.ceil(it.total / n), MIN_SEGMENT)
            start = 0
            while start < it.total:
                end = min(start + seg_size, it.total) - 1
                it.segments.append([start, end, start])
                start = end + 1
        self.lock = threading.Lock()
        self.workers = {}
        self.errors = []
        with self.lock:
            started = 0
            for i, s in enumerate(it.segments):
                if s[2] <= s[1] and started < n:
                    self._spawn(i)
                    started += 1
        it.detail = ""
        while True:
            with self.lock:
                alive = [t for t in self.workers.values() if t.is_alive()]
                it.connections = len(alive)
                it.downloaded = sum(s[2] - s[0] for s in it.segments)
                # تشغيل أجزاء يتيمة لو في مكان
                if not self.stop_evt.is_set() and len(alive) < n:
                    for i, s in enumerate(it.segments):
                        if len(alive) >= n:
                            break
                        w = self.workers.get(i)
                        if s[2] <= s[1] and (w is None) and not self.errors:
                            self._spawn(i)
                            alive.append(self.workers[i])
            if not alive:
                break
            self._update_speed()
            time.sleep(0.25)
        it.downloaded = sum(s[2] - s[0] for s in it.segments)
        if self.stop_evt.is_set():
            return
        if any(s[2] <= s[1] for s in it.segments):
            raise self.errors[-1] if self.errors else IOError(T("تعذر إكمال التحميل"))

    def _spawn(self, idx):
        t = threading.Thread(target=self._worker, args=(idx,), daemon=True)
        self.workers[idx] = t
        t.start()

    def _worker(self, idx):
        it = self.item
        seg = it.segments[idx]
        part = it.filepath + ".part"
        retries = 0
        max_retries = self.settings.get("retries", 8)
        while not self.stop_evt.is_set() and seg[2] <= seg[1]:
            try:
                hdr = dict(it.headers)
                hdr["Range"] = f"bytes={seg[2]}-{seg[1]}"
                with open_url(it.url, self.settings, hdr) as r, open(part, "r+b") as f:
                    if r.status != 206:
                        raise IOError(T("السيرفر رفض التحميل المقسم"))
                    f.seek(seg[2])
                    while not self.stop_evt.is_set():
                        chunk = r.read(CHUNK)
                        if not chunk:
                            break
                        with self.lock:
                            remaining = seg[1] - seg[2] + 1
                        if remaining <= 0:
                            break
                        if len(chunk) > remaining:
                            chunk = chunk[:remaining]
                        f.write(chunk)
                        with self.lock:
                            seg[2] += len(chunk)
                        self.limiter.consume(len(chunk))
                        retries = 0
                        if seg[2] > seg[1]:
                            break
            except Exception as e:  # noqa
                retries += 1
                if retries > max_retries:
                    with self.lock:
                        self.errors.append(e)
                    return
                self.stop_evt.wait(min(1.5 * retries, 10))
        if not self.stop_evt.is_set():
            self._steal_work()

    def _steal_work(self):
        """زي IDM: لما اتصال يخلص، ياخد نص أكبر جزء فاضل"""
        with self.lock:
            if self.stop_evt.is_set() or self.errors:
                return
            segs = self.item.segments
            best, best_rem = None, 0
            for i, s in enumerate(segs):
                w = self.workers.get(i)
                rem = s[1] - s[2] + 1
                if rem > best_rem and w is not None and w.is_alive():
                    best, best_rem = s, rem
            if best is None or best_rem < 2 * MIN_SPLIT:
                return
            mid = best[2] + best_rem // 2
            new = [mid, best[1], mid]
            best[1] = mid - 1
            segs.append(new)
            self._spawn(len(segs) - 1)


# ------------------------------------------------------------------ yt-dlp
_IES = None
_IES_LOCK = threading.Lock()


def media_extractor_for(url):
    """يرجع اسم الموقع لو yt-dlp يدعمه (يوتيوب، فيسبوك، تيك توك ...)"""
    global _IES
    try:
        from yt_dlp.extractor import gen_extractor_classes
    except ImportError:
        return None
    with _IES_LOCK:
        if _IES is None:
            _IES = [ie for ie in gen_extractor_classes() if ie.ie_key() != "Generic"]
    for ie in _IES:
        try:
            if ie.suitable(url):
                return ie.ie_key()
        except Exception:
            continue
    return None


def js_runtimes():
    """يوتيوب محتاج JavaScript runtime - نستخدم deno المرفق مع البرنامج لو موجود"""
    rt = {"deno": {}, "node": {}, "bun": {}}
    for name in ("deno.exe", "deno"):
        p = os.path.join(app_base_dir(), name)
        if os.path.isfile(p):
            rt["deno"] = {"path": p}
            break
    return rt


def ydl_base_opts(settings):
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "js_runtimes": js_runtimes(),
        "remote_components": ["ejs:github"],
        "socket_timeout": 30,
        "retries": settings.get("retries", 8),
        "fragment_retries": settings.get("retries", 8),
        "http_headers": {"User-Agent": UA},
    }
    if settings.get("proxy"):
        opts["proxy"] = settings["proxy"]
    ff = find_ffmpeg(settings)
    if ff:
        opts["ffmpeg_location"] = ff
    return opts


def _label_height(h):
    return {4320: "8K", 2160: "4K", 1440: "2K"}.get(h, f"{h}p")


def quality_options(info, has_ffmpeg):
    """قائمة الجودات المتاحة: [(label, format, audio_only, category)]"""
    fmts = info.get("formats") or []

    def size(f):
        return f.get("filesize") or f.get("filesize_approx") or 0

    audios = [f for f in fmts if f.get("vcodec") == "none" and f.get("acodec") not in (None, "none")]
    best_audio = max((size(f) for f in audios), default=0)
    opts = []
    if has_ffmpeg:
        heights = sorted({f["height"] for f in fmts
                          if f.get("height") and f.get("vcodec") not in (None, "none")}, reverse=True)
        opts.append((T("أفضل جودة متاحة"), "bv*+ba/b", False, "video"))
        for h in heights:
            vs = [size(f) for f in fmts if f.get("height") == h and f.get("vcodec") not in (None, "none")]
            est = (max(vs) if vs else 0) + best_audio
            lbl = _label_height(h) + (f"   (~{human_size(est)})" if est else "")
            fmt = (f"bv*[height<={h}][ext=mp4]+ba[ext=m4a]/bv*[height<={h}]+ba/"
                   f"b[height<={h}]/b")
            opts.append((lbl, fmt, False, "video"))
        opts.append((T("صوت فقط MP3") + (f"   (~{human_size(best_audio)})" if best_audio else ""),
                     "ba/b", True, "audio"))
    else:
        prog = [f for f in fmts if f.get("vcodec") not in (None, "none")
                and f.get("acodec") not in (None, "none")]
        heights = sorted({f["height"] for f in prog if f.get("height")}, reverse=True)
        opts.append((T("أفضل جودة متاحة (بدون FFmpeg)"), "b", False, "video"))
        for h in heights:
            opts.append((_label_height(h), f"b[height<={h}]/b", False, "video"))
        opts.append((T("صوت فقط (M4A)"), "ba[ext=m4a]/ba/b", False, "audio"))
    if not fmts:  # قايمة تشغيل أو موقع مش بيرجع جودات
        heights = [2160, 1440, 1080, 720, 480, 360]
        opts = opts[:1]
        for h in heights:
            fmt = (f"bv*[height<={h}][ext=mp4]+ba[ext=m4a]/bv*[height<={h}]+ba/b[height<={h}]/b"
                   if has_ffmpeg else f"b[height<={h}]/b")
            opts.append((_label_height(h), fmt, False, "video"))
        opts.append((T("صوت فقط MP3") if has_ffmpeg else T("صوت فقط (M4A)"),
                     "ba/b" if has_ffmpeg else "ba[ext=m4a]/ba/b", has_ffmpeg, "audio"))
    return opts


def analyze_url(url, settings):
    """يحلل الرابط قبل التحميل ويرجع كل المعلومات اللي محتاجها نافذة الإضافة"""
    url = url.strip()
    if not re.match(r"^(https?|ftp)://", url, re.I):
        raise ValueError(T("الرابط غير صحيح - لازم يبدأ بـ http:// أو https://"))
    if not url_has_download_ext(url) and media_extractor_for(url):
        return analyze_media(url, settings)
    try:
        info = probe_http(url, settings)
    except Exception as e:
        # جرب الفيديو لو السيرفر رفض الطلب العادي
        try:
            return analyze_media(url, settings)
        except Exception:
            raise e
    if info["is_html"]:
        try:
            return analyze_media(url, settings)
        except Exception:
            pass
    info["kind"] = "http"
    info["category"] = category_for(info["filename"])
    return info


def analyze_media(url, settings):
    import yt_dlp
    opts = ydl_base_opts(settings)
    opts.update({"skip_download": True, "noplaylist": True, "extract_flat": "in_playlist"})
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    has_ff = bool(find_ffmpeg(settings))
    is_playlist = info.get("_type") == "playlist"
    res = {
        "kind": "media",
        "title": info.get("title") or "video",
        "uploader": info.get("uploader") or info.get("channel") or "",
        "duration": info.get("duration") or 0,
        "thumbnail": info.get("thumbnail") or "",
        "site": info.get("extractor_key") or "",
        "is_playlist": is_playlist,
        "count": len(info.get("entries") or []) if is_playlist else 0,
        "has_playlist_param": ("list=" in url) and not is_playlist,
        "qualities": quality_options({} if is_playlist else info, has_ff),
        "has_ffmpeg": has_ff,
    }
    if is_playlist and not res["thumbnail"]:
        for e in info.get("entries") or []:
            th = e.get("thumbnails") or []
            if th:
                res["thumbnail"] = th[-1].get("url", "")
                break
    if res["thumbnail"]:
        try:
            with open_url(res["thumbnail"], settings, timeout=10) as r:
                res["thumb_bytes"] = r.read(2_000_000)
        except Exception:
            pass
    return res


class MediaTask(BaseTask):
    """تحميل فيديو/صوت/قائمة تشغيل عن طريق yt-dlp"""

    def run(self):
        it = self.item
        it.status, it.error, it.speed = "downloading", "", 0
        it.kind = "media"
        try:
            import yt_dlp
            from yt_dlp.utils import DownloadCancelled
        except ImportError:
            it.error = T("مكتبة yt-dlp غير مثبتة")
            self.result = "error"
            return
        try:
            has_ff = bool(find_ffmpeg(self.settings))
            if not it.category or it.category == "other":
                it.category = "audio" if it.audio_only else "video"
            folder = target_dir(self.settings, it.save_dir, it.category)
            if it.playlist:
                tmpl = "%(playlist_title,playlist_id|Playlist).100B/%(playlist_index|0)03d - %(title).150B.%(ext)s"
            else:
                tmpl = "%(title).170B.%(ext)s"
            opts = ydl_base_opts(self.settings)
            opts.update({
                "outtmpl": os.path.join(folder, tmpl),
                "format": it.fmt or ("bv*+ba/b" if has_ff else "b"),
                "noplaylist": not it.playlist,
                "ignoreerrors": "only_download" if it.playlist else False,
                "continuedl": True,
                "concurrent_fragment_downloads": max(1, min(16, int(self.settings.get("connections", 8)))),
                "progress_hooks": [self._hook],
                "postprocessor_hooks": [self._pphook],
                "windowsfilenames": True,
                "overwrites": False,
            })
            if self.limiter.rate > 0:
                opts["ratelimit"] = self.limiter.rate
            if has_ff:
                opts["merge_output_format"] = "mp4/mkv"
            pps = []
            if it.audio_only and has_ff:
                pps.append({"key": "FFmpegExtractAudio", "preferredcodec": "mp3",
                            "preferredquality": "192"})
            if it.subtitles:
                opts.update({"writesubtitles": True, "writeautomaticsub": False,
                             "subtitleslangs": ["ar", "en"], "subtitlesformat": "srt/best"})
                if has_ff:
                    pps.append({"key": "FFmpegSubtitlesConvertor", "format": "srt"})
            if pps:
                opts["postprocessors"] = pps
            it.detail = T("جاري جلب معلومات الفيديو...")
            self._file_done = 0
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(it.url, download=True)
            if self.stop_evt.is_set():
                self.result = "paused"
                return
            if info is None:
                raise RuntimeError(T("فشل التحميل"))
            if it.playlist:
                it.filepath = os.path.join(folder, sanitize_filename(info.get("title") or ""))
                if not os.path.isdir(it.filepath):
                    it.filepath = folder
            else:
                rd = info.get("requested_downloads") or []
                if rd and rd[-1].get("filepath"):
                    it.filepath = rd[-1]["filepath"]
                it.filename = os.path.basename(it.filepath) if it.filepath else it.filename
            if it.filepath and os.path.isfile(it.filepath):
                it.total = it.downloaded = os.path.getsize(it.filepath)
            it.detail = ""
            self.result = "completed"
        except DownloadCancelled:
            self.result = "paused"
        except Exception as e:  # noqa
            if self.stop_evt.is_set():
                self.result = "paused"
            else:
                it.error = friendly_error(e)
                self.result = "error"
        finally:
            it.speed, it.eta, it.connections = 0, 0, 0

    def _hook(self, d):
        from yt_dlp.utils import DownloadCancelled
        if self.stop_evt.is_set():
            raise DownloadCancelled()
        it = self.item
        info = d.get("info_dict") or {}
        st = d.get("status")
        if st == "downloading":
            it.downloaded = d.get("downloaded_bytes") or 0
            it.total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            it.speed = d.get("speed") or 0
            it.eta = d.get("eta") or 0
            it.connections = self.settings.get("connections", 8) if d.get("fragment_index") else 1
            vc = info.get("vcodec")
            part = T("صوت") if vc == "none" else T("فيديو")
            if it.playlist:
                idx = info.get("playlist_index") or "?"
                cnt = info.get("n_entries") or info.get("playlist_count") or "?"
                it.detail = f"[{idx}/{cnt}] {part}: {info.get('title', '')}"
                if not it.filename:
                    it.filename = info.get("playlist_title") or info.get("playlist") or "Playlist"
            else:
                it.detail = T("جاري تحميل {p}", p=part)
                if not it.filename or it.filename == it.url:
                    it.filename = info.get("title") or it.filename
        elif st == "finished":
            it.detail = T("جاري المعالجة...")

    def _pphook(self, d):
        if d.get("status") == "started":
            name = d.get("postprocessor", "")
            self.item.detail = {"Merger": T("جاري دمج الصوت والفيديو..."),
                                "ExtractAudio": T("جاري التحويل إلى MP3...")}.get(name, T("جاري المعالجة..."))


def friendly_error(e):
    msg = str(e)
    if isinstance(e, urllib.error.HTTPError):
        return {403: T("ممنوع الوصول (403) - الرابط ممكن يكون انتهى"), 404: T("الملف غير موجود (404)"),
                416: T("نطاق غير صالح (416)"), 429: T("طلبات كتير - حاول بعد شوية (429)")}.get(
            e.code, T("خطأ من السيرفر ({c})", c=e.code))
    if isinstance(e, urllib.error.URLError):
        return T("تعذر الاتصال: {r}", r=e.reason)
    msg = re.sub(r"\x1b\[[0-9;]*m", "", msg).replace("ERROR: ", "")
    if "Sign in to confirm" in msg:
        return T("يوتيوب طالب تسجيل دخول (جرب تحدّث yt-dlp أو استخدم بروكسي)")
    if "Private video" in msg:
        return T("الفيديو خاص")
    if "Video unavailable" in msg:
        return T("الفيديو غير متاح")
    return msg[:300] or e.__class__.__name__


# ------------------------------------------------------------------ مدير التحميلات
class DownloadManager:
    db_path = os.path.join(APP_DIR, "downloads.json")

    def __init__(self, settings):
        self.settings = settings
        self.items = []
        self.tasks = {}
        self.limiter = RateLimiter()
        self.limiter.set_rate_kb(settings.get("speed_limit_kb", 0))
        self.lock = threading.RLock()
        self.on_finished = None      # callback(item)
        self._dirty = False
        self._last_save = 0
        self.load()

    # -------------------------------------------------------------- حفظ/تحميل
    def load(self):
        try:
            with open(self.db_path, encoding="utf-8") as f:
                data = json.load(f)
            for d in data:
                it = DownloadItem.from_dict(d)
                if it.status in ("downloading", "queued"):
                    it.status = "paused"
                self.items.append(it)
        except Exception:
            pass

    def save(self):
        os.makedirs(APP_DIR, exist_ok=True)
        with self.lock:
            data = [it.to_dict() for it in self.items]
        tmp = self.db_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, self.db_path)
        self._dirty = False
        self._last_save = time.time()

    # -------------------------------------------------------------- عمليات
    def get(self, item_id):
        for it in self.items:
            if it.id == item_id:
                return it
        return None

    def add(self, item, start=True):
        with self.lock:
            item.status = "queued" if start else "paused"
            self.items.append(item)
        self._dirty = True
        self.tick()
        return item

    def resume(self, item_id):
        it = self.get(item_id)
        if it and it.status in ("paused", "error"):
            it.status, it.error = "queued", ""
            self._dirty = True

    def pause(self, item_id):
        it = self.get(item_id)
        if not it:
            return
        task = self.tasks.get(item_id)
        if task:
            task.stop()
        elif it.status == "queued":
            it.status = "paused"
        self._dirty = True

    def redownload(self, item_id):
        it = self.get(item_id)
        if not it:
            return
        self.pause(item_id)
        t = self.tasks.get(item_id)
        if t:
            t.join(5)
        self._remove_files(it)
        it.filepath, it.segments, it.downloaded, it.total = "", [], 0, 0
        it.status, it.error = "queued", ""
        self._dirty = True

    def remove(self, item_id, delete_file=False):
        it = self.get(item_id)
        if not it:
            return
        t = self.tasks.get(item_id)
        if t:
            t.stop()
            t.join(5)
            self.tasks.pop(item_id, None)
        if delete_file:
            self._remove_files(it, include_final=True)
        elif it.status != "completed" and it.kind == "http":
            self._remove_files(it)
        with self.lock:
            self.items.remove(it)
        self._dirty = True

    def _remove_files(self, it, include_final=False):
        if not it.filepath:
            return
        paths = [it.filepath + ".part"]
        if include_final or it.status != "completed":
            paths.append(it.filepath)
        for p in paths:
            try:
                if os.path.isfile(p):
                    os.remove(p)
            except OSError:
                pass

    def pause_all(self):
        for it in self.items:
            if it.status in ("downloading", "queued"):
                self.pause(it.id)

    def resume_all(self):
        for it in self.items:
            if it.status in ("paused", "error"):
                self.resume(it.id)

    def apply_settings(self):
        self.limiter.set_rate_kb(self.settings.get("speed_limit_kb", 0))

    # -------------------------------------------------------------- الجدولة
    def tick(self):
        """بتتنادى كل نص ثانية من الواجهة"""
        with self.lock:
            for item_id, task in list(self.tasks.items()):
                if task.is_alive():
                    continue
                self.tasks.pop(item_id)
                it = task.item
                res = task.result or "error"
                if res == "needs_media":
                    it.kind = "media"
                    it.status = "queued"
                elif res == "completed":
                    it.status = "completed"
                    it.finished_at = time.time()
                    it.detail = ""
                    if self.on_finished:
                        try:
                            self.on_finished(it)
                        except Exception:
                            pass
                elif res == "paused":
                    it.status = "paused"
                    it.detail = ""
                else:
                    it.status = "error"
                self._dirty = True
            active = len(self.tasks)
            limit = max(1, int(self.settings.get("max_concurrent", 3)))
            for it in self.items:
                if active >= limit:
                    break
                if it.status == "queued" and it.id not in self.tasks:
                    self._launch(it)
                    active += 1
        if self._dirty or (self.tasks and time.time() - self._last_save > 5):
            try:
                self.save()
            except Exception:
                pass

    def _launch(self, it):
        if it.kind == "media":
            cls = MediaTask
        elif it.kind == "http":
            cls = HttpTask
        else:
            if not url_has_download_ext(it.url) and media_extractor_for(it.url):
                it.kind = "media"
                cls = MediaTask
            else:
                cls = HttpTask
        task = cls(it, self.settings, self.limiter)
        it.status = "downloading"
        self.tasks[it.id] = task
        task.start()

    @property
    def total_speed(self):
        return sum(t.item.speed for t in self.tasks.values())

    def shutdown(self):
        for t in list(self.tasks.values()):
            t.stop()
        for t in list(self.tasks.values()):
            t.join(3)
        for it in self.items:
            if it.status in ("downloading", "queued"):
                it.status = "paused"
        self.save()
