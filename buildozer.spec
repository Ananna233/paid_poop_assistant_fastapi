[app]
title = 带薪拉屎助手
package.name = paidpoopassistant
package.domain = com.dyy
source.dir = .
source.include_exts = py,png,jpg,html,spec
source.exclude_dirs = .venv,__pycache__,.git,.idea,cache,logs,废弃文件,.claude,app
version = 1.0.12
icon.filename = %(source.dir)s/img/icon.png

requirements = python3,kivy==2.3.0,fastapi==0.99.1,pydantic==1.10.14,starlette==0.27.0,uvicorn,jinja2,markupsafe,anyio,sniffio,h11,click,python-multipart,idna,exceptiongroup,typing-extensions,tomli

orientation = portrait
fullscreen = 0

android.permissions = INTERNET
android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a

android.release_artifact = apk
android.keystore = /home/dongyy/poop_app/poop_release.keystore
android.keyalias = poop
android.keyalias_passwd = poop1234
android.keystore_passwd = poop1234

[buildozer]
log_level = 2
warn_on_root = 1