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

    def _get_ext_dir():
        """获取可被文件管理器访问的外部存储目录（无需特殊权限）"""
        try:
            activity = autoclass('org.kivy.android.PythonActivity').mActivity
            ext = activity.getExternalFilesDir(None)
            if ext is not None:
                return ext.getAbsolutePath()
        except Exception:
            pass
        return None

    def _dir_tree(root, max_depth=4, _depth=0):
        """递归生成目录树字符串"""
        lines = []
        indent = '  ' * _depth
        try:
            entries = sorted(os.listdir(root))
        except Exception as e:
            return [f'{indent}[ERROR listing {root}: {e}]']
        for name in entries:
            full = os.path.join(root, name)
            if os.path.isdir(full):
                lines.append(f'{indent}{name}/')
                if _depth < max_depth:
                    lines.extend(_dir_tree(full, max_depth, _depth + 1))
                else:
                    lines.append(f'{indent}  ...(too deep)')
            else:
                size = ''
                try:
                    size = f'  [{os.path.getsize(full)}B]'
                except Exception:
                    pass
                lines.append(f'{indent}{name}{size}')
        return lines

    def _write_log(filename, content, user_data_dir):
        """写日志到外部存储（文件管理器可见）和内部存储（兜底）"""
        ext_dir = _get_ext_dir()
        paths = []
        if ext_dir:
            paths.append(os.path.join(ext_dir, filename))
        paths.append(os.path.join(user_data_dir, filename))
        written = []
        for p in paths:
            try:
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, 'w', encoding='utf-8') as f:
                    f.write(content)
                written.append(p)
            except Exception:
                pass
        return written

    class PoopApp(App):
        def build(self):
            os.environ['POOP_DB_DIR'] = self.user_data_dir
            self._status_label = Label(text='💩 启动中…', font_size='20sp')
            threading.Thread(target=self._start_server, daemon=True).start()
            Clock.schedule_interval(self._poll_server, 1)
            return self._status_label

        def _write_startup_diag(self):
            """写启动诊断日志（含完整文件树），保存到外部存储"""
            try:
                lines = []
                lines.append(f'=== 带薪拉屎助手启动诊断 ===')
                lines.append(f'BASE_DIR: {BASE_DIR}')
                lines.append(f'ANDROID_PRIVATE: {os.environ.get("ANDROID_PRIVATE", "NOT_SET")}')
                lines.append(f'')

                lines.append(f'=== sys.path ===')
                for p in sys.path[:20]:
                    lines.append(f'  {p}')
                lines.append(f'')

                lines.append(f'=== poopapp 检查 ===')
                lines.append(f'  poopapp/ in BASE_DIR: {os.path.isdir(os.path.join(BASE_DIR, "poopapp"))}')
                lines.append(f'  poopapp/__init__.py in BASE_DIR: {os.path.isfile(os.path.join(BASE_DIR, "poopapp", "__init__.py"))}')
                found = [d for d in sys.path if os.path.isfile(os.path.join(d, 'poopapp', '__init__.py'))]
                lines.append(f'  poopapp found in sys.path: {found}')
                lines.append(f'')

                lines.append(f'=== BASE_DIR 文件树 ({BASE_DIR}) ===')
                lines.extend(_dir_tree(BASE_DIR, max_depth=5))
                lines.append(f'')

                parent = os.path.dirname(BASE_DIR)
                lines.append(f'=== 父目录内容 ({parent}) ===')
                try:
                    for name in sorted(os.listdir(parent)):
                        lines.append(f'  {name}')
                except Exception as e:
                    lines.append(f'  [ERROR: {e}]')

                content = '\n'.join(lines)
                paths = _write_log('poopapp_startup.log', content, self.user_data_dir)
                return paths
            except Exception as e:
                return [f'diag_write_error: {e}']

        def _start_server(self):
            diag_paths = self._write_startup_diag()
            try:
                os.chdir(BASE_DIR)
                _run_server()
            except Exception:
                err = traceback.format_exc()

                # 构建屏幕显示（简短）
                parent = os.path.dirname(BASE_DIR)
                def _ls(d):
                    try: return sorted(os.listdir(d))
                    except Exception as e: return str(e)
                base_ls   = _ls(BASE_DIR)
                par_ls    = _ls(parent)
                pkg_found = [d for d in sys.path
                             if os.path.isfile(os.path.join(d, 'poopapp', '__init__.py'))]
                screen_text = (
                    f'BASE_ls={str(base_ls)[:120]}\n'
                    f'par_ls={str(par_ls)[:80]}\n'
                    f'pkg_found={pkg_found}\n'
                    f'log={str(diag_paths)[:80]}\n\n'
                    + '\n'.join(err.splitlines()[-4:])
                )

                # 写完整错误日志到外部存储
                full_log = (
                    f'=== 错误日志 ===\n'
                    f'BASE_DIR: {BASE_DIR}\n'
                    f'BASE_DIR_ls: {base_ls}\n'
                    f'par_ls: {par_ls}\n'
                    f'pkg_found: {pkg_found}\n\n'
                    f'=== 完整 TRACEBACK ===\n{err}\n'
                )
                _write_log('poopapp_error.log', full_log, self.user_data_dir)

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
