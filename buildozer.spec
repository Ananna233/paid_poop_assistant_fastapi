[app]
title = 带薪拉屎助手
package.name = paidpoopassistant
package.domain = com.dyy
source.dir = .
source.include_exts = py,png,jpg,html,toml
source.exclude_dirs = .venv,__pycache__,.git,.idea,cache,logs,废弃文件,.claude
version = 1.0.0

requirements = python3,kivy==2.3.0,fastapi,starlette,uvicorn,jinja2,markupsafe,anyio,sniffio,h11,click,python-multipart,idna,exceptiongroup,typing-extensions,tomli

orientation = portrait
fullscreen = 0

android.permissions = INTERNET
android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a

[buildozer]
log_level = 2
warn_on_root = 1
