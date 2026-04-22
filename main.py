"""
main.py - 带薪拉屎助手入口
支持两种运行模式：
  - 桌面（python main.py）：直接跑 uvicorn
  - Android APK（Buildozer）：Kivy + WebView 壳子
"""

import os
import sys
import socket
import threading

PORT     = 9527
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def _setup_sys_path():
    """
    p4a 运行 main.py 时从临时目录（tmpXXX/）启动，
    poopapp/ 包在上一级（p4a 解压目录 ANDROID_PRIVATE/app/）里。
    """
    candidates = [
        BASE_DIR,
        os.path.dirname(BASE_DIR),  # 上一级目录，包含 poopapp/
    ]
    for _c in candidates:
        _c = os.path.normpath(_c)
        if _c and os.path.isdir(_c) and _c not in sys.path:
            sys.path.insert(0, _c)

_setup_sys_path()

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
    from poopapp.core import database as db
    from poopapp.api import pages, records, stats, achievements, users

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
    import socket as _socket
    import traceback
    import json as _json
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
            self._status_label = Label(text='💩 启动中…', font_size='20sp')
            threading.Thread(target=self._start_server, daemon=True).start()
            Clock.schedule_interval(self._poll_server, 1)
            return self._status_label

        def _write_diag(self):
            """启动前写诊断信息，帮助定位 sys.path 问题"""
            try:
                ap  = os.environ.get('ANDROID_PRIVATE', 'NOT_SET')
                pyb = os.path.join(BASE_DIR, '_python_bundle')
                def _ls(d):
                    try:
                        return sorted(os.listdir(d)) if os.path.isdir(d) else 'NOT_DIR'
                    except Exception as e:
                        return str(e)
                diag = {
                    'BASE_DIR': BASE_DIR,
                    'ANDROID_PRIVATE': ap,
                    'sys_path': sys.path[:20],
                    'BASE_DIR_ls': _ls(BASE_DIR),
                    '_python_bundle_ls': _ls(pyb),
                    '_python_bundle_modules_ls': _ls(os.path.join(pyb, 'modules')),
                    'app_init_in_pyb_modules': os.path.isfile(
                        os.path.join(pyb, 'modules', 'app', '__init__.py')
                    ),
                    'app_init_found_in_syspath': [
                        d for d in sys.path
                        if os.path.isfile(os.path.join(d, 'app', '__init__.py'))
                    ],
                }
                log_path = os.path.join(self.user_data_dir, 'startup_diag.log')
                with open(log_path, 'w') as f:
                    _json.dump(diag, f, indent=2, ensure_ascii=False)
            except Exception:
                pass

        def _start_server(self):
            self._write_diag()
            try:
                os.chdir(BASE_DIR)
                _run_server()
            except Exception:
                err = traceback.format_exc()
                parent = os.path.dirname(BASE_DIR)
                def _ls2(d):
                    try: return sorted(os.listdir(d)) if os.path.isdir(d) else '(none)'
                    except Exception as e: return str(e)
                parent_ls  = _ls2(parent)
                app_in_par = os.path.isfile(os.path.join(parent, 'app', '__init__.py')) or \
                             os.path.isfile(os.path.join(parent, 'app', '__init__.pyc'))
                found_app  = [d for d in sys.path
                              if os.path.isfile(os.path.join(d, 'app', '__init__.py')) or
                                 os.path.isfile(os.path.join(d, 'app', '__init__.pyc'))]
                screen_text = (
                    f'BASE={BASE_DIR}\n'
                    f'parent_ls={str(parent_ls)[:120]}\n'
                    f'app_in_parent={app_in_par}\n'
                    f'app_found={found_app}\n\n'
                    + '\n'.join(err.splitlines()[-4:])
                )
                log_path = os.path.join(self.user_data_dir, 'error.log')
                with open(log_path, 'w') as f:
                    f.write(screen_text + '\n\nFULL TRACEBACK:\n' + err)
                Clock.schedule_once(
                    lambda _dt: setattr(self._status_label, 'text', screen_text), 0
                )

        def _poll_server(self, dt):
            try:
                s = _socket.create_connection(('127.0.0.1', PORT), timeout=1)
                s.close()
                Clock.unschedule(self._poll_server)
                _show_webview()
            except OSError:
                pass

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
