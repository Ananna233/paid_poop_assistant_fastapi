"""
main.py - 带薪拉屎助手入口
支持两种运行模式：
  - 桌面（python main.py）：直接跑 uvicorn
  - Android APK（Buildozer）：Kivy + WebView 壳子
"""

import os
import socket
import threading

PORT    = 9527
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ── Android 环境检测 ──────────────────────────────────────────
try:
    import android  # noqa: F401
    IS_ANDROID = True
except ImportError:
    IS_ANDROID = False


# ── FastAPI 应用工厂 ──────────────────────────────────────────
def create_app():
    from fastapi import FastAPI
    from fastapi.staticfiles import StaticFiles
    from app.core import database as db
    from app.api import pages, records, stats, achievements, users

    _app = FastAPI(title="带薪拉屎助手 API", version="1.0.0")
    _app.mount("/img", StaticFiles(directory=os.path.join(BASE_DIR, "img")), name="img")
    _app.include_router(pages.router)
    _app.include_router(records.router)
    _app.include_router(stats.router)
    _app.include_router(achievements.router)
    _app.include_router(users.router)
    db.init_db()
    return _app


def _run_server():
    import uvicorn
    uvicorn.run(create_app(), host="127.0.0.1", port=PORT, log_level="error")


# ── Android 模式 ──────────────────────────────────────────────
if IS_ANDROID:
    from kivy.app import App
    from kivy.clock import Clock
    from kivy.uix.label import Label
    from android.runnable import run_on_ui_thread
    from jnius import autoclass

    @run_on_ui_thread
    def _show_webview():
        WebView       = autoclass('android.webkit.WebView')
        WebViewClient = autoclass('android.webkit.WebViewClient')
        activity      = autoclass('org.kivy.android.PythonActivity').mActivity
        wv = WebView(activity)
        wv.getSettings().setJavaScriptEnabled(True)
        wv.getSettings().setDomStorageEnabled(True)
        wv.setWebViewClient(WebViewClient())
        wv.loadUrl(f'http://127.0.0.1:{PORT}')
        activity.setContentView(wv)

    class PoopApp(App):
        def build(self):
            os.environ['POOP_DB_DIR'] = self.user_data_dir
            threading.Thread(target=_run_server, daemon=True).start()
            Clock.schedule_once(lambda dt: _show_webview(), 3)
            return Label(text='💩 启动中…', font_size='24sp')

    if __name__ == '__main__':
        PoopApp().run()


# ── 桌面模式 ──────────────────────────────────────────────────
else:
    def _get_local_ip() -> str:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return ""

    if __name__ == "__main__":
        import uvicorn
        local_ip = _get_local_ip()
        print("=" * 55)
        print("  💩  带薪拉屎助手 已启动！")
        print("=" * 55)
        print(f"  本地访问  ： http://127.0.0.1:{PORT}")
        if local_ip:
            print(f"  局域网访问 ： http://{local_ip}:{PORT}")
        print(f"  API 文档   ： http://127.0.0.1:{PORT}/docs")
        print("=" * 55)
        uvicorn.run(create_app(), host="0.0.0.0", port=PORT, reload=False)
