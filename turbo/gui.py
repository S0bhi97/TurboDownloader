"""واجهة Turbo Downloader"""
import os
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PySide6.QtCore import QObject, QRectF, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import (QAction, QBrush, QColor, QDesktopServices, QFont, QIcon,
                           QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF)
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog,
                               QDialogButtonBox, QFileDialog, QFormLayout, QFrame, QGridLayout,
                               QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMenu,
                               QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QSplitter,
                               QStyledItemDelegate,
                               QSystemTrayIcon, QToolBar, QTreeWidget, QTreeWidgetItem,
                               QVBoxLayout, QWidget)

from . import engine as E
from .i18n import T, LANG, set_language

ACCENT = "#1a73e8"


# ================================================================== أيقونات مرسومة
def make_app_icon(size=256):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, size, size)
    g.setColorAt(0, QColor("#22c55e"))
    g.setColorAt(1, QColor("#0e7a3a"))
    p.setBrush(QBrush(g))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRectF(size * .04, size * .04, size * .92, size * .92), size * .22, size * .22)
    p.setBrush(Qt.white)
    s = size
    arrow = QPolygonF([QPointF(s * .40, s * .18), QPointF(s * .60, s * .18), QPointF(s * .60, s * .46),
                       QPointF(s * .76, s * .46), QPointF(s * .50, s * .72), QPointF(s * .24, s * .46),
                       QPointF(s * .40, s * .46)])
    p.drawPolygon(arrow)
    p.drawRoundedRect(QRectF(s * .22, s * .77, s * .56, s * .07), s * .03, s * .03)
    p.end()
    return QIcon(pm)


def glyph_icon(kind, color="#444"):
    """أيقونات بسيطة للشريط"""
    s = 64
    pm = QPixmap(s, s)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    c = QColor(color)
    pen = QPen(c, 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    if kind == "add":
        p.setPen(QPen(QColor("#16a34a"), 8, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(32, 12, 32, 52)
        p.drawLine(12, 32, 52, 32)
    elif kind == "resume":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#16a34a"))
        p.drawPolygon(QPolygonF([QPointF(18, 10), QPointF(54, 32), QPointF(18, 54)]))
    elif kind == "pause":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ea580c"))
        p.drawRoundedRect(14, 10, 12, 44, 3, 3)
        p.drawRoundedRect(38, 10, 12, 44, 3, 3)
    elif kind == "stopall":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#dc2626"))
        p.drawRoundedRect(12, 12, 40, 40, 6, 6)
    elif kind == "resumeall":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#16a34a"))
        p.drawPolygon(QPolygonF([QPointF(6, 12), QPointF(32, 32), QPointF(6, 52)]))
        p.drawPolygon(QPolygonF([QPointF(32, 12), QPointF(58, 32), QPointF(32, 52)]))
    elif kind == "delete":
        p.setPen(QPen(QColor("#dc2626"), 7, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(16, 16, 48, 48)
        p.drawLine(48, 16, 16, 48)
    elif kind == "folder":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#f59e0b"))
        path = QPainterPath()
        path.moveTo(6, 16)
        path.lineTo(26, 16)
        path.lineTo(32, 22)
        path.lineTo(58, 22)
        path.lineTo(58, 52)
        path.lineTo(6, 52)
        path.closeSubpath()
        p.drawPath(path)
    elif kind == "settings":
        p.setPen(QPen(c, 7))
        p.drawEllipse(20, 20, 24, 24)
        for i in range(8):
            p.save()
            p.translate(32, 32)
            p.rotate(i * 45)
            p.drawLine(0, -26, 0, -18)
            p.restore()
    elif kind == "batch":
        p.setPen(QPen(QColor(ACCENT), 6, Qt.SolidLine, Qt.RoundCap))
        for y in (16, 32, 48):
            p.drawLine(10, y, 54, y)
    elif kind == "video":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#dc2626"))
        p.drawRoundedRect(4, 14, 56, 38, 10, 10)
        p.setBrush(Qt.white)
        p.drawPolygon(QPolygonF([QPointF(26, 23), QPointF(42, 33), QPointF(26, 43)]))
    p.end()
    return QIcon(pm)


def open_path(path):
    if not path:
        return
    if sys.platform.startswith("win"):
        os.startfile(path)  # noqa
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))


def open_folder(path):
    if not path:
        return
    if sys.platform.startswith("win") and os.path.exists(path):
        subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
    else:
        folder = path if os.path.isdir(path) else os.path.dirname(path)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))


# ================================================================== رسم التقدم
class ProgressDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        val = index.data(Qt.UserRole)
        if val is None:
            return super().paint(painter, option, index)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        r = QRectF(option.rect.adjusted(4, 5, -4, -5))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#e5e7eb"))
        painter.drawRoundedRect(r, 4, 4)
        status = index.data(Qt.UserRole + 1)
        color = {"completed": "#16a34a", "error": "#dc2626", "paused": "#f59e0b"}.get(status, ACCENT)
        if val >= 0:
            w = r.width() * val / 100.0
            fill = QRectF(r.right() - w, r.top(), w, r.height()) \
                if option.direction == Qt.RightToLeft else QRectF(r.left(), r.top(), w, r.height())
            painter.setBrush(QColor(color))
            painter.drawRoundedRect(fill, 4, 4)
            text = f"{val:.1f}%"
        else:
            text = "..." if status == "downloading" else "-"
        f = painter.font()
        f.setBold(True)
        painter.setFont(f)
        painter.setPen(QColor("#111"))
        painter.drawText(r, Qt.AlignCenter, text)
        if val > 0:  # الجزء اللي فوق اللون المعبأ يتكتب بالأبيض
            painter.setClipRect(fill)
            painter.setPen(QColor("white"))
            painter.drawText(r, Qt.AlignCenter, text)
        painter.restore()


class SegmentsBar(QWidget):
    """شريط يوضح الأجزاء اللي كل اتصال بيحملها - زي IDM"""

    def __init__(self):
        super().__init__()
        self.item = None
        self.setMinimumHeight(26)

    def set_item(self, item):
        self.item = item
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        r = self.rect().adjusted(1, 1, -1, -1)
        p.fillRect(r, QColor("#e5e7eb"))
        it = self.item
        if it and it.total > 0:
            if it.segments:
                for s in it.segments:
                    x1 = r.left() + r.width() * s[0] / it.total
                    x2 = r.left() + r.width() * s[2] / it.total
                    p.fillRect(QRectF(x1, r.top(), max(0, x2 - x1), r.height()), QColor(ACCENT))
                    p.setPen(QColor("#0b3d91"))
                    p.drawLine(QPointF(x1, r.top()), QPointF(x1, r.bottom()))
            else:
                w = r.width() * min(1, it.downloaded / it.total)
                col = "#16a34a" if it.status == "completed" else ACCENT
                p.fillRect(QRectF(r.left(), r.top(), w, r.height()), QColor(col))
        p.setPen(QColor("#9ca3af"))
        p.drawRect(r)


# ================================================================== جسور الخيوط
class Bridge(QObject):
    url_received = Signal(str, str)        # من المتصفح
    analyzed = Signal(object, object)      # (result, error)


class BrowserServer(threading.Thread):
    """سيرفر محلي يستقبل الروابط من إضافة المتصفح أو الـ Bookmarklet"""

    def __init__(self, port, bridge):
        super().__init__(daemon=True)
        self.port, self.bridge, self.httpd = port, bridge, None

    def run(self):
        bridge = self.bridge

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _ok(self, body=b"OK", ctype="text/plain"):
                self.send_response(200)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Private-Network", "true")
                self.send_header("Content-Type", ctype + "; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)

            def do_OPTIONS(self):
                self.send_response(204)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST")
                self.send_header("Access-Control-Allow-Headers", "*")
                self.send_header("Access-Control-Allow-Private-Network", "true")
                self.end_headers()

            def do_GET(self):
                u = urllib.parse.urlparse(self.path)
                q = urllib.parse.parse_qs(u.query)
                if u.path == "/ping":
                    return self._ok(b"turbo-downloader")
                if u.path == "/add" and q.get("url"):
                    bridge.url_received.emit(q["url"][0], (q.get("referer") or [""])[0])
                    if q.get("close"):
                        return self._ok(T("<script>window.close()</script>تمت الإضافة إلى Turbo Downloader")
                                        .encode(), "text/html")
                    return self._ok()
                self.send_response(404)
                self.end_headers()

        try:
            self.httpd = ThreadingHTTPServer(("127.0.0.1", self.port), H)
            self.httpd.serve_forever()
        except OSError:
            pass


# ================================================================== نافذة الإضافة
class AddDialog(QDialog):
    def __init__(self, parent, settings, url="", referer=""):
        super().__init__(parent)
        self.settings = settings
        self.referer = referer
        self.result_info = None
        self.bridge = Bridge()
        self.bridge.analyzed.connect(self._on_analyzed)
        self.setWindowTitle(T("إضافة تحميل جديد"))
        self.setMinimumWidth(620)

        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        self.url_edit = QLineEdit(url)
        self.url_edit.setPlaceholderText(T("الصق الرابط هنا (يوتيوب، فيسبوك، تيك توك، أو أي رابط ملف)"))
        self.url_edit.setLayoutDirection(Qt.LeftToRight)
        self.url_edit.returnPressed.connect(self.analyze)
        self.analyze_btn = QPushButton(T("تحليل الرابط"))
        self.analyze_btn.clicked.connect(self.analyze)
        row.addWidget(QLabel(T("الرابط:")))
        row.addWidget(self.url_edit, 1)
        row.addWidget(self.analyze_btn)
        lay.addLayout(row)

        self.info_frame = QFrame()
        self.info_frame.setObjectName("card")
        g = QGridLayout(self.info_frame)
        self.thumb = QLabel()
        self.thumb.setFixedSize(176, 99)
        self.thumb.setAlignment(Qt.AlignCenter)
        self.thumb.setStyleSheet("background:#111;border-radius:6px;color:#bbb")
        self.title_lbl = QLabel("—")
        self.title_lbl.setWordWrap(True)
        f = self.title_lbl.font()
        f.setPointSize(f.pointSize() + 2)
        f.setBold(True)
        self.title_lbl.setFont(f)
        self.meta_lbl = QLabel("")
        self.meta_lbl.setStyleSheet("color:#555")
        self.meta_lbl.setWordWrap(True)
        g.addWidget(self.thumb, 0, 0, 3, 1)
        g.addWidget(self.title_lbl, 0, 1)
        g.addWidget(self.meta_lbl, 1, 1)
        lay.addWidget(self.info_frame)

        form = QFormLayout()
        self.name_edit = QLineEdit()
        form.addRow(T("اسم الملف:"), self.name_edit)
        self.quality = QComboBox()
        form.addRow(T("الجودة:"), self.quality)
        self.quality_row_lbl = form.labelForField(self.quality)
        drow = QHBoxLayout()
        self.dir_edit = QLineEdit()
        self.dir_edit.setPlaceholderText(settings['save_dir'] + T("  (تلقائي حسب نوع الملف)"))
        b = QPushButton(T("استعراض..."))
        b.clicked.connect(self._browse)
        drow.addWidget(self.dir_edit, 1)
        drow.addWidget(b)
        form.addRow(T("حفظ في:"), drow)
        self.playlist_cb = QCheckBox(T("تحميل قائمة التشغيل كاملة"))
        self.subs_cb = QCheckBox(T("تحميل الترجمة (عربي / إنجليزي) لو موجودة"))
        form.addRow("", self.playlist_cb)
        form.addRow("", self.subs_cb)
        lay.addLayout(form)

        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        lay.addWidget(self.status_lbl)

        btns = QHBoxLayout()
        self.start_btn = QPushButton(T("ابدأ التحميل"))
        self.start_btn.setObjectName("primary")
        self.later_btn = QPushButton(T("تحميل لاحقًا"))
        cancel = QPushButton(T("إلغاء"))
        self.start_btn.clicked.connect(lambda: self._accept(True))
        self.later_btn.clicked.connect(lambda: self._accept(False))
        cancel.clicked.connect(self.reject)
        btns.addStretch()
        btns.addWidget(self.start_btn)
        btns.addWidget(self.later_btn)
        btns.addWidget(cancel)
        lay.addLayout(btns)

        self._set_media_mode(False)
        self.start_btn.setEnabled(False)
        self.later_btn.setEnabled(False)
        self.info_frame.hide()
        if url:
            QTimer.singleShot(50, self.analyze)

    def _set_media_mode(self, media):
        self.quality.setVisible(media)
        if self.quality_row_lbl:
            self.quality_row_lbl.setVisible(media)
        self.subs_cb.setVisible(media)
        self.playlist_cb.setVisible(False)

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, T("اختار فولدر الحفظ"),
                                             self.dir_edit.text() or self.settings["save_dir"])
        if d:
            self.dir_edit.setText(d)

    def analyze(self):
        url = self.url_edit.text().strip()
        if not url:
            return
        self.analyze_btn.setEnabled(False)
        self.start_btn.setEnabled(False)
        self.later_btn.setEnabled(False)
        self.status_lbl.setStyleSheet("color:#1a73e8")
        self.status_lbl.setText(T("⏳ جاري تحليل الرابط..."))

        def work():
            try:
                res = E.analyze_url(url, self.settings)
                self.bridge.analyzed.emit(res, None)
            except Exception as e:  # noqa
                self.bridge.analyzed.emit(None, E.friendly_error(e))

        threading.Thread(target=work, daemon=True).start()

    def _on_analyzed(self, res, err):
        self.analyze_btn.setEnabled(True)
        if err:
            self.status_lbl.setStyleSheet("color:#dc2626")
            self.status_lbl.setText("❌ " + err + T("\n(تقدر تضغط «ابدأ التحميل» وهيحاول يحمله كملف عادي)"))
            self.result_info = {"kind": "auto"}
            self.start_btn.setEnabled(True)
            self.later_btn.setEnabled(True)
            return
        self.result_info = res
        self.info_frame.show()
        self.status_lbl.setText("")
        if res.get("thumb_bytes"):
            pm = QPixmap()
            pm.loadFromData(res["thumb_bytes"])
            self.thumb.setPixmap(pm.scaled(self.thumb.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.thumb.setText("📄" if res["kind"] == "http" else "🎬")
            self.thumb.setStyleSheet("background:#f3f4f6;border-radius:6px;font-size:40px")
        if res["kind"] == "media":
            self._set_media_mode(True)
            self.title_lbl.setText(res["title"])
            meta = []
            if res.get("site"):
                meta.append(T("الموقع: ") + res["site"])
            if res.get("uploader"):
                meta.append(T("القناة: ") + res["uploader"])
            if res.get("duration"):
                meta.append(T("المدة: ") + E.human_time(res["duration"]))
            if res.get("is_playlist"):
                meta.append(T("قائمة تشغيل: {n} فيديو", n=res['count']))
            if not res.get("has_ffmpeg"):
                meta.append(T("⚠️ FFmpeg مش موجود - الجودات العالية (1080p+) محتاجاه"))
            self.meta_lbl.setText("   •   ".join(meta))
            self.name_edit.setText(res["title"])
            self.name_edit.setEnabled(not res.get("is_playlist"))
            self.quality.clear()
            for q in res["qualities"]:
                self.quality.addItem(q[0], q)
            if self.quality.count() > 1 and not res.get("is_playlist"):
                # افتراضي: 1080p لو موجود
                for i in range(self.quality.count()):
                    if self.quality.itemText(i).startswith("1080p"):
                        self.quality.setCurrentIndex(i)
                        break
            if res.get("is_playlist") or res.get("has_playlist_param"):
                self.playlist_cb.setVisible(True)
                self.playlist_cb.setChecked(bool(res.get("is_playlist")))
                self.playlist_cb.setEnabled(not res.get("is_playlist"))
        else:
            self._set_media_mode(False)
            self.title_lbl.setText(res["filename"])
            meta = [T("الحجم: ") + (E.human_size(res["total"]) if res["total"] else T("غير معروف")),
                    T("النوع: ") + E.CATEGORIES[res["category"]][0],
                    T("الاستكمال: ") + (T("مدعوم ✅ (تحميل متعدد الاتصالات)") if res["resumable"]
                                    else T("غير مدعوم ⚠️"))]
            self.meta_lbl.setText("   •   ".join(meta))
            self.name_edit.setText(res["filename"])
        self.start_btn.setEnabled(True)
        self.later_btn.setEnabled(True)
        self.start_btn.setFocus()

    def _accept(self, start):
        self.start_now = start
        self.accept()

    def build_item(self):
        res = self.result_info or {"kind": "auto"}
        url = self.url_edit.text().strip()
        it = E.DownloadItem(url=url, save_dir=self.dir_edit.text().strip())
        if self.referer:
            it.headers = {"Referer": self.referer}
        name = self.name_edit.text().strip()
        if res["kind"] == "media":
            it.kind = "media"
            q = self.quality.currentData()
            if q:
                _, it.fmt, it.audio_only, it.category = q
            it.playlist = self.playlist_cb.isVisible() and self.playlist_cb.isChecked()
            it.subtitles = self.subs_cb.isChecked()
            it.filename = name or res.get("title", "")
        elif res["kind"] == "http":
            it.kind = "http"
            it.filename = E.sanitize_filename(name) if name else ""
            it.category = E.category_for(it.filename)
        else:
            it.kind = "auto"
            it.filename = url
        return it


class BatchDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(T("إضافة مجموعة روابط"))
        self.resize(600, 400)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(T("حط كل رابط في سطر (فيديوهات يوتيوب أو ملفات):")))
        self.text = QPlainTextEdit()
        self.text.setLayoutDirection(Qt.LeftToRight)
        lay.addWidget(self.text)
        self.quality = QComboBox()
        for lbl, h in ((T("أفضل جودة"), 0), ("1080p", 1080), ("720p", 720), ("480p", 480),
                       (T("صوت فقط MP3"), -1)):
            self.quality.addItem(lbl, h)
        row = QHBoxLayout()
        row.addWidget(QLabel(T("جودة الفيديوهات:")))
        row.addWidget(self.quality)
        row.addStretch()
        lay.addLayout(row)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(T("إضافة وبدء التحميل"))
        bb.button(QDialogButtonBox.Cancel).setText(T("إلغاء"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def items(self, has_ff):
        h = self.quality.currentData()
        out = []
        for line in self.text.toPlainText().splitlines():
            url = line.strip()
            if not url.lower().startswith(("http://", "https://", "ftp://")):
                continue
            it = E.DownloadItem(url=url, filename=url)
            if h == -1:
                it.fmt, it.audio_only, it.category = ("ba/b", True, "audio") if has_ff \
                    else ("ba[ext=m4a]/ba/b", False, "audio")
            elif h:
                it.fmt = (f"bv*[height<={h}][ext=mp4]+ba[ext=m4a]/bv*[height<={h}]+ba/b[height<={h}]/b"
                          if has_ff else f"b[height<={h}]/b")
            else:
                it.fmt = "bv*+ba/b" if has_ff else "b"
            out.append(it)
        return out


# ================================================================== الإعدادات
class SettingsDialog(QDialog):
    def __init__(self, parent, settings):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle(T("الإعدادات"))
        self.setMinimumWidth(680)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        drow = QHBoxLayout()
        self.dir_edit = QLineEdit(settings["save_dir"])
        b = QPushButton(T("استعراض..."))
        b.clicked.connect(lambda: self._pick_dir(self.dir_edit))
        drow.addWidget(self.dir_edit, 1)
        drow.addWidget(b)
        form.addRow(T("فولدر التحميل:"), drow)
        self.cat_cb = QCheckBox(T("تقسيم التحميلات في فولدرات حسب النوع (Video, Music, Programs ...)"))
        self.cat_cb.setChecked(settings["category_folders"])
        form.addRow("", self.cat_cb)
        self.conn = QSpinBox()
        self.conn.setRange(1, 32)
        self.conn.setValue(settings["connections"])
        form.addRow(T("عدد الاتصالات لكل ملف:"), self.conn)
        self.conc = QSpinBox()
        self.conc.setRange(1, 20)
        self.conc.setValue(settings["max_concurrent"])
        form.addRow(T("عدد التحميلات في نفس الوقت:"), self.conc)
        self.speed = QSpinBox()
        self.speed.setRange(0, 10_000_000)
        self.speed.setSuffix(" KB/s")
        self.speed.setSpecialValueText(T("بدون حد"))
        self.speed.setValue(settings["speed_limit_kb"])
        form.addRow(T("حد السرعة:"), self.speed)
        self.retries = QSpinBox()
        self.retries.setRange(0, 100)
        self.retries.setValue(settings["retries"])
        form.addRow(T("عدد مرات إعادة المحاولة:"), self.retries)
        self.proxy = QLineEdit(settings.get("proxy", ""))
        self.proxy.setPlaceholderText(T("مثال: http://127.0.0.1:8080  أو  socks5://127.0.0.1:1080"))
        self.proxy.setLayoutDirection(Qt.LeftToRight)
        form.addRow(T("بروكسي:"), self.proxy)
        frow = QHBoxLayout()
        self.ff = QLineEdit(settings.get("ffmpeg_path", ""))
        self.ff.setPlaceholderText(E.find_ffmpeg(settings) or T("غير موجود"))
        fb = QPushButton(T("استعراض..."))
        fb.clicked.connect(self._pick_ff)
        frow.addWidget(self.ff, 1)
        frow.addWidget(fb)
        form.addRow(T("مسار FFmpeg:"), frow)
        self.clip = QCheckBox(T("مراقبة الحافظة (يلقط أي رابط تنسخه)"))
        self.clip.setChecked(settings["clipboard_monitor"])
        form.addRow("", self.clip)
        self.notify = QCheckBox(T("إشعار لما التحميل يخلص"))
        self.notify.setChecked(settings["notify_on_complete"])
        form.addRow("", self.notify)
        self.lang = QComboBox()
        for code, name in (("ar", "العربية"), ("en", "English")):
            self.lang.addItem(name, code)
        self.lang.setCurrentIndex(0 if LANG == "ar" else 1)
        form.addRow(T("اللغة:"), self.lang)
        lay.addLayout(form)

        port = settings["browser_port"]
        bm = ("javascript:(function(){window.open('http://127.0.0.1:%d/add?close=1&url='+"
              "encodeURIComponent(location.href),'_blank','width=300,height=120')})()" % port)
        box = QFrame()
        box.setObjectName("card")
        bl = QVBoxLayout(box)
        info = QLabel(T("<b>الربط مع المتصفح</b> — الطريقة الأفضل: ثبّت الإضافة من فولدر "
                            "<code>browser_extension</code> (شوف ملف README).<br>"
                            "أو اعمل Bookmark جديد وحط فيه الكود ده كرابط، واضغط عليه في أي صفحة فيديو:"))
        info.setWordWrap(True)
        bl.addWidget(info)
        self.bm = QLineEdit(bm)
        self.bm.setReadOnly(True)
        self.bm.setLayoutDirection(Qt.LeftToRight)
        cb = QPushButton(T("نسخ الكود"))
        cb.clicked.connect(lambda: QApplication.clipboard().setText(bm))
        r = QHBoxLayout()
        r.addWidget(self.bm, 1)
        r.addWidget(cb)
        bl.addLayout(r)
        lay.addWidget(box)

        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Save).setText(T("حفظ"))
        bb.button(QDialogButtonBox.Cancel).setText(T("إلغاء"))
        bb.accepted.connect(self._save)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _pick_dir(self, edit):
        d = QFileDialog.getExistingDirectory(self, T("اختار فولدر"), edit.text())
        if d:
            edit.setText(d)

    def _pick_ff(self):
        f, _ = QFileDialog.getOpenFileName(self, T("اختار ffmpeg"), "", "ffmpeg (ffmpeg*)")
        if f:
            self.ff.setText(f)

    def _save(self):
        s = self.settings
        s["save_dir"] = self.dir_edit.text().strip() or E.DEFAULT_SETTINGS["save_dir"]
        s["category_folders"] = self.cat_cb.isChecked()
        s["connections"] = self.conn.value()
        s["max_concurrent"] = self.conc.value()
        s["speed_limit_kb"] = self.speed.value()
        s["retries"] = self.retries.value()
        s["proxy"] = self.proxy.text().strip()
        s["ffmpeg_path"] = self.ff.text().strip()
        s["clipboard_monitor"] = self.clip.isChecked()
        s["notify_on_complete"] = self.notify.isChecked()
        s.save()
        new_lang = self.lang.currentData()
        if new_lang != LANG:
            set_language(s, new_lang)
            QMessageBox.information(self, E.APP_NAME, T("اللغة الجديدة هتشتغل لما تفتح البرنامج تاني.")
                                    + "\n" + {"ar": "The new language will apply after you restart the program.",
                                              "en": "اللغة الجديدة هتشتغل لما تفتح البرنامج تاني."}[LANG])
        self.accept()


# ================================================================== النافذة الرئيسية
COLS = [T("اسم الملف"), T("الحجم"), T("التقدم"), T("السرعة"), T("الوقت المتبقي"), T("الحالة"), T("تاريخ الإضافة")]

FILTERS = [
    ("all", T("كل التحميلات")),
    ("video", T("  فيديو")), ("audio", T("  صوت")), ("compressed", T("  ملفات مضغوطة")),
    ("documents", T("  مستندات")), ("programs", T("  برامج")), ("images", T("  صور")), ("other", T("  أخرى")),
    ("active", T("جاري التحميل")), ("unfinished", T("غير مكتمل")), ("done", T("مكتمل")),
]


class MainWindow(QMainWindow):
    finished_sig = Signal(object)

    def __init__(self, settings, manager):
        super().__init__()
        self.settings = settings
        self.mgr = manager
        self.rows = {}
        self.filter = "all"
        self._last_clip = ""
        self._quitting = False
        self.setWindowTitle(E.APP_NAME + T(" — توربو داونلودر"))
        self.setWindowIcon(make_app_icon())
        self.resize(1150, 680)

        self.bridge = Bridge()
        self.bridge.url_received.connect(self.on_browser_url)
        self.finished_sig.connect(self._notify_done)
        self.mgr.on_finished = lambda it: self.finished_sig.emit(it)

        self._build_toolbar()
        self._build_body()
        self._build_tray()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(500)

        QApplication.clipboard().dataChanged.connect(self.on_clipboard)
        self._last_clip = QApplication.clipboard().text() or ""
        self.server = BrowserServer(settings["browser_port"], self.bridge)
        self.server.start()
        # تجهيز قائمة مواقع yt-dlp في الخلفية عشان أول تحليل يبقى سريع
        threading.Thread(target=lambda: E.media_extractor_for("https://example.com"),
                         daemon=True).start()
        self.refresh()

    # -------------------------------------------------------------- البناء
    def _build_toolbar(self):
        tb = QToolBar(T("الأدوات"))
        tb.setIconSize(QSize(30, 30))
        tb.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        tb.setMovable(False)
        self.addToolBar(tb)

        def act(text, icon, slot, shortcut=None):
            a = QAction(glyph_icon(icon), text, self)
            a.triggered.connect(slot)
            if shortcut:
                a.setShortcut(shortcut)
            tb.addAction(a)
            return a

        act(T("إضافة رابط"), "add", lambda: self.show_add(), "Ctrl+N")
        act(T("مجموعة روابط"), "batch", self.show_batch)
        tb.addSeparator()
        self.a_resume = act(T("استئناف"), "resume", self.resume_selected)
        self.a_pause = act(T("إيقاف"), "pause", self.pause_selected)
        act(T("إيقاف الكل"), "stopall", self.mgr.pause_all)
        act(T("استئناف الكل"), "resumeall", self.mgr.resume_all)
        tb.addSeparator()
        self.a_delete = act(T("حذف"), "delete", lambda: self.delete_selected(False), "Delete")
        act(T("فتح الفولدر"), "folder", self.open_selected_folder)
        tb.addSeparator()
        act(T("الإعدادات"), "settings", self.show_settings)

    def _build_body(self):
        split = QSplitter()
        self.side = QTreeWidget()
        self.side.setHeaderHidden(True)
        self.side.setMaximumWidth(220)
        self.side.setMinimumWidth(160)
        for key, label in FILTERS:
            w = QTreeWidgetItem([label])
            w.setData(0, Qt.UserRole, key)
            if not label.startswith("  "):
                f = w.font(0)
                f.setBold(True)
                w.setFont(0, f)
            self.side.addTopLevelItem(w)
        self.side.setCurrentItem(self.side.topLevelItem(0))
        self.side.currentItemChanged.connect(self._filter_changed)
        split.addWidget(self.side)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        self.search = QLineEdit()
        self.search.setPlaceholderText(T("🔍 بحث في التحميلات..."))
        self.search.textChanged.connect(lambda _: self.refresh())
        rl.addWidget(self.search)

        self.table = QTreeWidget()
        self.table.setColumnCount(len(COLS))
        self.table.setHeaderLabels(COLS)
        self.table.setRootIsDecorated(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setSortingEnabled(False)
        self.table.setItemDelegateForColumn(2, ProgressDelegate(self.table))
        hdr = self.table.header()
        hdr.setSectionResizeMode(0, QHeaderView.Stretch)
        for i, w in enumerate([0, 90, 150, 100, 100, 110, 130]):
            if i:
                self.table.setColumnWidth(i, w)
        hdr.setStretchLastSection(False)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._context_menu)
        self.table.itemDoubleClicked.connect(self._double_click)
        self.table.itemSelectionChanged.connect(self._update_details)
        rl.addWidget(self.table, 1)

        # لوحة التفاصيل
        self.details = QFrame()
        self.details.setObjectName("card")
        dl = QGridLayout(self.details)
        self.d_url = QLabel()
        self.d_url.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.d_url.setLayoutDirection(Qt.LeftToRight)
        self.d_path = QLabel()
        self.d_path.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.d_info = QLabel()
        self.d_info.setWordWrap(True)
        self.seg_bar = SegmentsBar()
        dl.addWidget(QLabel(T("<b>الرابط:</b>")), 0, 0)
        dl.addWidget(self.d_url, 0, 1)
        dl.addWidget(QLabel(T("<b>المسار:</b>")), 1, 0)
        dl.addWidget(self.d_path, 1, 1)
        dl.addWidget(QLabel(T("<b>التفاصيل:</b>")), 2, 0)
        dl.addWidget(self.d_info, 2, 1)
        dl.addWidget(QLabel(T("<b>الأجزاء:</b>")), 3, 0)
        dl.addWidget(self.seg_bar, 3, 1)
        dl.setColumnStretch(1, 1)
        rl.addWidget(self.details)
        split.addWidget(right)
        split.setStretchFactor(1, 1)
        self.setCentralWidget(split)

        self.sb_speed = QLabel()
        self.sb_count = QLabel()
        self.statusBar().addWidget(self.sb_count, 1)
        self.statusBar().addPermanentWidget(self.sb_speed)

    def _build_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(make_app_icon(), self)
        self.tray.setToolTip(E.APP_NAME)
        m = QMenu()
        m.addAction(T("فتح البرنامج"), self._show_from_tray)
        m.addAction(T("إضافة رابط"), lambda: (self._show_from_tray(), self.show_add()))
        m.addSeparator()
        m.addAction(T("إيقاف الكل"), self.mgr.pause_all)
        m.addAction(T("خروج"), self.quit_app)
        self.tray.setContextMenu(m)
        self.tray.activated.connect(
            lambda r: self._show_from_tray() if r == QSystemTrayIcon.Trigger else None)
        self.tray.show()

    def _show_from_tray(self):
        self.showNormal()
        self.activateWindow()
        self.raise_()

    # -------------------------------------------------------------- تحديث الجدول
    def _passes(self, it):
        f = self.filter
        q = self.search.text().strip().lower()
        if q and q not in (it.filename or "").lower() and q not in it.url.lower():
            return False
        if f == "all":
            return True
        if f == "active":
            return it.status in ("downloading", "queued")
        if f == "done":
            return it.status == "completed"
        if f == "unfinished":
            return it.status != "completed"
        return it.category == f

    def refresh(self):
        self.mgr.tick()
        seen = set()
        for it in self.mgr.items:
            seen.add(it.id)
            row = self.rows.get(it.id)
            if row is None:
                row = QTreeWidgetItem()
                row.setData(0, Qt.UserRole, it.id)
                self.table.insertTopLevelItem(0, row)
                self.rows[it.id] = row
                row.setText(6, E.LTR.format(time.strftime("%Y-%m-%d %H:%M", time.localtime(it.added))))
            name = it.filename or it.url
            if row.text(0) != name:
                row.setText(0, name)
                row.setToolTip(0, name)
            row.setText(1, E.human_size(it.total))
            row.setData(2, Qt.UserRole, it.progress)
            row.setData(2, Qt.UserRole + 1, it.status)
            row.setText(3, E.human_speed(it.speed) if it.status == "downloading" else "")
            row.setText(4, E.human_time(it.eta) if it.status == "downloading" else "")
            st = E.STATUS_AR.get(it.status, it.status)
            if it.status == "downloading" and it.connections > 1:
                st += f" ({it.connections})"
            row.setText(5, st)
            row.setToolTip(5, it.error or it.detail or st)
            color = {"completed": "#15803d", "error": "#dc2626", "paused": "#b45309",
                     "downloading": ACCENT}.get(it.status, "#555")
            row.setForeground(5, QBrush(QColor(color)))
            row.setHidden(not self._passes(it))
        for item_id in list(self.rows):
            if item_id not in seen:
                row = self.rows.pop(item_id)
                self.table.takeTopLevelItem(self.table.indexOfTopLevelItem(row))
        active = sum(1 for it in self.mgr.items if it.status == "downloading")
        done = sum(1 for it in self.mgr.items if it.status == "completed")
        self.sb_count.setText(T("  التحميلات: {n}   •   جاري: {a}   •   مكتمل: {d}", n=len(self.mgr.items), a=active, d=done))
        self.sb_speed.setText(T("السرعة الكلية: {s}  ", s=E.human_speed(self.mgr.total_speed)))
        if self.tray:
            self.tray.setToolTip(E.APP_NAME + "\n" + T("جاري: {a} — {s}", a=active, s=E.human_speed(self.mgr.total_speed)))
        self._update_details()

    def _update_details(self):
        ids = self.selected_ids()
        it = self.mgr.get(ids[0]) if ids else None
        self.details.setVisible(it is not None)
        if not it:
            return
        self.d_url.setText(it.url if len(it.url) < 140 else it.url[:137] + "...")
        self.d_path.setText(it.filepath or "-")
        parts = [T("تم تحميل {a} من {b}", a=E.human_size(it.downloaded), b=E.human_size(it.total))]
        if it.kind == "http":
            parts.append(T("الاستكمال: ") + (T("مدعوم") if it.resumable else T("غير مدعوم")))
        if it.connections:
            parts.append(T("الاتصالات: {n}", n=it.connections))
        if it.detail:
            parts.append(it.detail)
        if it.error:
            parts.append("❌ " + it.error)
        self.d_info.setText("   •   ".join(parts))
        self.seg_bar.set_item(it)

    def _filter_changed(self, cur, _prev):
        if cur:
            self.filter = cur.data(0, Qt.UserRole)
            self.refresh()

    def selected_ids(self):
        return [r.data(0, Qt.UserRole) for r in self.table.selectedItems()]

    # -------------------------------------------------------------- الأوامر
    def show_add(self, url="", referer=""):
        if not url:
            clip = (QApplication.clipboard().text() or "").strip()
            if clip.lower().startswith(("http://", "https://")) and "\n" not in clip:
                url = clip
        dlg = AddDialog(self, self.settings, url, referer)
        if dlg.exec() == QDialog.Accepted:
            it = dlg.build_item()
            self.mgr.add(it, start=dlg.start_now)
            self.refresh()

    def show_batch(self):
        dlg = BatchDialog(self)
        if dlg.exec() == QDialog.Accepted:
            has_ff = bool(E.find_ffmpeg(self.settings))
            for it in dlg.items(has_ff):
                self.mgr.add(it)
            self.refresh()

    def show_settings(self):
        dlg = SettingsDialog(self, self.settings)
        if dlg.exec() == QDialog.Accepted:
            self.mgr.apply_settings()

    def resume_selected(self):
        for i in self.selected_ids():
            self.mgr.resume(i)
        self.refresh()

    def pause_selected(self):
        for i in self.selected_ids():
            self.mgr.pause(i)
        self.refresh()

    def delete_selected(self, with_file):
        ids = self.selected_ids()
        if not ids:
            return
        msg = T("حذف {n} تحميل من القائمة؟", n=len(ids))
        if with_file:
            msg = T("حذف {n} تحميل مع الملفات من الجهاز نهائيًا؟", n=len(ids))
        if QMessageBox.question(self, T("تأكيد الحذف"), msg) != QMessageBox.Yes:
            return
        for i in ids:
            self.mgr.remove(i, delete_file=with_file)
        self.refresh()

    def open_selected_folder(self):
        ids = self.selected_ids()
        it = self.mgr.get(ids[0]) if ids else None
        if it and it.filepath:
            open_folder(it.filepath if os.path.exists(it.filepath) else os.path.dirname(it.filepath))
        else:
            os.makedirs(self.settings["save_dir"], exist_ok=True)
            open_path(self.settings["save_dir"])

    def _double_click(self, row, _col):
        it = self.mgr.get(row.data(0, Qt.UserRole))
        if not it:
            return
        if it.status == "completed" and it.filepath and os.path.exists(it.filepath):
            open_path(it.filepath)
        elif it.status in ("paused", "error"):
            self.mgr.resume(it.id)

    def _context_menu(self, pos):
        ids = self.selected_ids()
        if not ids:
            return
        it = self.mgr.get(ids[0])
        m = QMenu(self)
        if it.status == "completed":
            m.addAction(T("فتح الملف"), lambda: open_path(it.filepath))
        m.addAction(T("فتح الفولدر"), self.open_selected_folder)
        m.addSeparator()
        m.addAction(T("استئناف"), self.resume_selected)
        m.addAction(T("إيقاف"), self.pause_selected)
        m.addAction(T("إعادة التحميل من الأول"), lambda: [self.mgr.redownload(i) for i in ids])
        m.addSeparator()
        m.addAction(T("نسخ الرابط"), lambda: self._copy(it.url))
        m.addSeparator()
        m.addAction(T("حذف من القائمة"), lambda: self.delete_selected(False))
        m.addAction(T("حذف مع الملف"), lambda: self.delete_selected(True))
        m.exec(self.table.viewport().mapToGlobal(pos))

    def _copy(self, text):
        self._last_clip = text
        QApplication.clipboard().setText(text)

    # -------------------------------------------------------------- الحافظة والمتصفح
    def on_clipboard(self):
        if not self.settings.get("clipboard_monitor"):
            return
        text = (QApplication.clipboard().text() or "").strip()
        if not text or text == self._last_clip or "\n" in text:
            return
        self._last_clip = text
        if not text.lower().startswith(("http://", "https://")):
            return
        if any(it.url == text for it in self.mgr.items[-30:]):
            return
        if E.url_has_download_ext(text) or E.media_extractor_for(text):
            self._show_from_tray()
            self.show_add(text)

    def on_browser_url(self, url, referer):
        self._show_from_tray()
        self.show_add(url, referer)

    def _notify_done(self, it):
        if self.tray and self.settings.get("notify_on_complete"):
            self.tray.showMessage(T("اكتمل التحميل ✅"), it.filename or it.url,
                                  QSystemTrayIcon.Information, 5000)

    # -------------------------------------------------------------- الخروج
    def closeEvent(self, ev):
        if not self._quitting and self.tray and any(
                it.status in ("downloading", "queued") for it in self.mgr.items):
            self.hide()
            self.tray.showMessage(E.APP_NAME, T("البرنامج شغال في الخلفية والتحميلات مكملة"),
                                  QSystemTrayIcon.Information, 3000)
            ev.ignore()
            return
        self.quit_app()
        ev.accept()

    def quit_app(self):
        self._quitting = True
        self.timer.stop()
        self.mgr.shutdown()
        if self.server.httpd:
            self.server.httpd.shutdown()
        QApplication.quit()


STYLE = """
QMainWindow, QDialog { background: #f8fafc; }
QToolBar { background: white; border-bottom: 1px solid #e2e8f0; spacing: 6px; padding: 4px; }
QToolButton { padding: 4px 10px; border-radius: 6px; color: #1f2937; }
QToolButton:hover { background: #e8f0fe; }
QTreeWidget { background: white; border: 1px solid #e2e8f0; border-radius: 6px; }
QTreeWidget::item { height: 28px; }
QTreeWidget::item:selected { background: #dbeafe; color: #111; }
QHeaderView::section { background: #f1f5f9; padding: 6px; border: none;
                       border-bottom: 1px solid #e2e8f0; font-weight: bold; }
QFrame#card { background: white; border: 1px solid #e2e8f0; border-radius: 8px; }
QLineEdit, QComboBox, QSpinBox, QPlainTextEdit { padding: 6px; border: 1px solid #cbd5e1;
                       border-radius: 6px; background: white; }
QLineEdit:focus, QComboBox:focus { border-color: #1a73e8; }
QPushButton { padding: 7px 16px; border-radius: 6px; border: 1px solid #cbd5e1; background: white; }
QPushButton:hover { background: #f1f5f9; }
QPushButton#primary { background: #1a73e8; color: white; border: none; font-weight: bold; }
QPushButton#primary:hover { background: #1557b0; }
QPushButton:disabled { color: #9ca3af; background: #f3f4f6; }
QStatusBar { background: white; border-top: 1px solid #e2e8f0; }
"""


def run():
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("turbo.downloader")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(E.APP_NAME)
    app.setLayoutDirection(Qt.RightToLeft if LANG == "ar" else Qt.LeftToRight)
    app.setWindowIcon(make_app_icon())
    app.setQuitOnLastWindowClosed(False)
    f = QFont("Segoe UI", 10) if sys.platform.startswith("win") else app.font()
    app.setFont(f)
    app.setStyleSheet(STYLE)
    settings = E.Settings()
    os.makedirs(settings["save_dir"], exist_ok=True)
    mgr = E.DownloadManager(settings)
    w = MainWindow(settings, mgr)
    if "--minimized" not in sys.argv:  # التشغيل مع ويندوز يبدأ في الخلفية
        w.show()
    # رابط من سطر الأوامر
    args = [a for a in sys.argv[1:] if a.startswith("http")]
    if args:
        QTimer.singleShot(300, lambda: w.show_add(args[0]))
    sys.exit(app.exec())
