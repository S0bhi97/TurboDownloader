"""Turbo Downloader - مدير تحميلات زي IDM + تحميل من يوتيوب"""
import sys
import urllib.parse
import urllib.request


def forward_to_running_instance():
    """لو البرنامج مفتوح بالفعل، ابعتله الرابط بدل ما نفتح نسخة تانية"""
    from turbo.engine import Settings
    port = Settings()["browser_port"]
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/ping", timeout=1) as r:
            if r.read() != b"turbo-downloader":
                return False
    except Exception:
        return False
    for a in sys.argv[1:]:
        if a.startswith("http"):
            urllib.request.urlopen(
                f"http://127.0.0.1:{port}/add?url=" + urllib.parse.quote(a, safe=""), timeout=2)
    return True


def redirect_output_if_no_console():
    """pythonw مالوش console - نحوّل أي رسائل لملف log بدل ما البرنامج يقع"""
    import os
    if sys.stdout is not None and sys.stderr is not None:
        return
    from turbo.engine import APP_DIR
    os.makedirs(APP_DIR, exist_ok=True)
    log = open(os.path.join(APP_DIR, "log.txt"), "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or log
    sys.stderr = sys.stderr or log


if __name__ == "__main__":
    redirect_output_if_no_console()
    if forward_to_running_instance():
        sys.exit(0)
    from turbo.gui import run
    run()
