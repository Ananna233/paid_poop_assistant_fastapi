# 带薪拉屎助手 — Android APK 打包部署文档

> 本文档记录从本地开发到打包成 Android APK 的完整流程，包括遇到的问题和解决方案。
> 技术栈：FastAPI + SQLite + Jinja2 | Buildozer + python-for-android (p4a) | Kivy WebView

---

## 目录

1. [项目结构](#1-项目结构)
2. [桌面运行（开发调试）](#2-桌面运行开发调试)
3. [Android 打包环境搭建](#3-android-打包环境搭建)
4. [关键代码改造](#4-关键代码改造)
5. [buildozer.spec 配置说明](#5-buildozerspect-配置说明)
6. [打包流程](#6-打包流程)
7. [代理配置（国内环境必读）](#7-代理配置国内环境必读)
8. [遇到的问题与解决方案](#8-遇到的问题与解决方案)
9. [日志查看方法](#9-日志查看方法)
10. [每次更新 APK 的操作步骤](#10-每次更新-apk-的操作步骤)

---

## 1. 项目结构

```
paid_poop_assistant_fastapi/
├── main.py                  # 入口，支持桌面 & Android 双模式
├── buildozer.spec           # Android 打包配置
├── pyproject.toml           # 桌面开发依赖（不打包进 APK）
├── patch_manifest.py        # 修补 AndroidManifest 模板的脚本
├── poop_release.keystore    # Release 签名 keystore（⚠️ 不要提交 git）
├── poopapp/                 # 核心业务包（原名 app/，已重命名，见问题8.1）
│   ├── __init__.py
│   ├── api/                 # FastAPI 路由
│   │   ├── pages.py         #   HTML 页面路由（含版本号读取）
│   │   ├── records.py       #   排便记录 API
│   │   ├── stats.py         #   统计图表 API
│   │   ├── achievements.py  #   成就系统 API
│   │   └── users.py         #   用户管理 API
│   ├── core/
│   │   ├── database.py      # SQLite 数据库操作
│   │   └── achievements.py  # 成就定义 & 检测逻辑
│   ├── models/
│   │   └── schemas.py       # Pydantic 数据模型
│   └── utils/
│       └── helpers.py       # 工具函数（时长格式化、带薪判断）
├── templates/               # Jinja2 HTML 模板
├── img/                     # 图片资源（含应用图标 icon.png）
└── app/                     # ⚠️ 旧包，已废弃，可删除
```

### 为什么包名是 `poopapp` 而不是 `app`？

p4a（python-for-android）在 Android 上的解压目录固定叫 `app/`。如果我们的 Python 包也叫 `app/`，p4a 会跳过打包我们的 `app/` 目录（命名冲突），导致 `No module named 'app'`。

**解决方案：将 Python 包从 `app/` 重命名为 `poopapp/`**，彻底规避命名冲突。

---

## 2. 桌面运行（开发调试）

### 环境要求

- Python 3.11+
- uv 或 pip

### 安装依赖

```bash
# 使用 uv（推荐）
uv sync

# 或使用 pip
pip install fastapi uvicorn jinja2 pydantic tomli
```

### 启动

```bash
python main.py
# 或
uv run python main.py
```

访问 `http://127.0.0.1:9527`

---

## 3. Android 打包环境搭建

> Android APK 必须在 **Linux 环境**下用 Buildozer 打包。
> Windows 用户使用 **WSL2（Windows Subsystem for Linux）**。

### 3.1 启用 WSL2 并安装 Ubuntu

```powershell
# 在 PowerShell（管理员）中执行
wsl --install
# 重启后默认安装 Ubuntu，设置用户名和密码
```
#### 3.1.1 无法正常下载wsl2或Ubuntu,通过官网或其他渠道下载

`https://wslstorestorage.blob.core.windows.net/wslblob/wsl_update_x64.msi`
`https://wslstorestorage.blob.core.windows.net/wslblob/Ubuntu2204-221101.AppxBundle`

### 3.2 安装系统依赖

```bash
sudo apt update && sudo apt upgrade -y

sudo apt install -y \
    python3 python3-pip python3-venv \
    git zip unzip openjdk-17-jdk \
    build-essential libssl-dev libffi-dev \
    libltdl-dev libsqlite3-dev \
    autoconf automake libtool \
    cmake libncurses5 libstdc++6 \
    zlib1g-dev
```

### 3.3 安装 Buildozer 和 Cython

```bash
pip3 install --user buildozer cython

# 验证安装
buildozer --version
```

如果提示找不到 buildozer，将用户 bin 加入 PATH：

```bash
echo 'export PATH=$HOME/.local/bin:$PATH' >> ~/.bashrc
source ~/.bashrc
```

### 3.4 生成 Release 签名 Keystore（只需做一次）

> **必须步骤**。用固定 keystore 签名才能覆盖安装（不丢数据）。
> keystore 丢失后必须卸载重装，数据会清空。

```bash
# 在 WSL 里生成 keystore
keytool -genkey -v \
  -keystore ~/poop_app/poop_release.keystore \
  -alias 你的别名 \
  -keyalg RSA -keysize 2048 \
  -validity 10000 \
  -dname "CN=你的别名, OU=你的别名, O=你的别名, L=CN, ST=CN, C=CN" \
  -storepass 你的密码 \
  -keypass 你的密码

# 立即备份到 Windows（防止 WSL 重装丢失）
cp ~/poop_app/poop_release.keystore /mnt/d/dongyy_project/paid_poop_assistant_fastapi/

# 配置签名密码（signing.env 不会上传 Git）
cat > /mnt/d/dongyy_project/paid_poop_assistant_fastapi/signing.env << 'EOF'
KEYSTORE_PASS=你的密码
KEY_ALIAS=你的别名
KEY_PASS=你的密码
EOF
```

### 3.5 将项目复制到 WSL Linux 文件系统

> **重要：** 必须放在 Linux 文件系统（`~/`）下，不能在 `/mnt/d/` 等挂载目录下构建。
> 原因：WSL 挂载目录的文件系统权限和大小写敏感性与 Android 工具链不兼容，
> 且 I/O 速度极慢，会导致编译时间翻倍。

```bash
rsync -av --delete \
  --exclude='.venv' --exclude='__pycache__' --exclude='.git' \
  --exclude='.idea' --exclude='cache' --exclude='logs' \
  --exclude='.buildozer' --exclude='bin' --exclude='app' \
  /mnt/d/dongyy_project/paid_poop_assistant_fastapi/ \
  ~/poop_app/

# 验证 keystore 在 WSL 目录里
ls ~/poop_app/poop_release.keystore
```

---

## 4. 关键代码改造

### 4.1 `main.py` — 双模式入口

`main.py` 通过检测是否能 `import android` 来判断运行环境：

```python
try:
    import android
    IS_ANDROID = True
except ImportError:
    IS_ANDROID = False
```

**Android 模式**下的关键逻辑：
1. **Kivy App** 作为 Android 壳子，替代直接运行 uvicorn
2. **后台线程**启动 FastAPI + uvicorn 服务
3. **轮询**等待服务就绪（`_poll_server`）
4. 就绪后用 **WebView** 加载 `http://127.0.0.1:9527`

### 4.2 数据库路径

Android 不允许在 APK 安装目录写文件，必须用应用私有目录：

```python
# poopapp/core/database.py
_db_dir = os.environ.get("POOP_DB_DIR") or os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
DB_PATH = os.path.join(_db_dir, "poop.db")
```

```python
# main.py Android 模式下设置可写路径
def build(self):
    os.environ['POOP_DB_DIR'] = self.user_data_dir  # 应用私有目录
```

> ⚠️ 应用私有目录在卸载时会被删除。只要每次用同一个 keystore 签名、直接覆盖安装，数据就不会丢失。

### 4.3 sys.path 配置

p4a 将用户源码解压到临时目录（`ANDROID_PRIVATE/app/`）运行 `main.py`，
需要手动把解压目录加入 `sys.path`：

```python
def _setup_sys_path():
    candidates = [
        BASE_DIR,                   # main.py 所在目录
        os.path.dirname(BASE_DIR),  # 上一级目录
    ]
    for _c in candidates:
        _c = os.path.normpath(_c)
        if _c and os.path.isdir(_c) and _c not in sys.path:
            sys.path.insert(0, _c)
```

### 4.4 Android 网络明文访问（HTTP）

Android 9+ 默认禁止 HTTP 明文通信。但 app 内部访问的是 `127.0.0.1`（本机），
需要在 `AndroidManifest` 里允许：

```xml
<application
    android:usesCleartextTraffic="true"
    ...>
```

通过 `patch_manifest.py` 脚本在打包前自动修改 p4a 模板（见第6节）。

### 4.5 版本号读取

`poopapp/api/pages.py` 中 `_read_version()` 从 `buildozer.spec` 里解析 `version = x.x.x`，
`buildozer.spec` 通过 `source.include_exts` 加入了 `spec` 后缀，会被打包进 APK：

```python
def _read_version() -> str:
    for spec_path in (
        os.path.join(_BASE, "buildozer.spec"),
        os.path.join(os.path.dirname(_BASE), "buildozer.spec"),
    ):
        try:
            with open(spec_path, "r", encoding="utf-8") as f:
                for line in f:
                    m = re.match(r"^\s*version\s*=\s*(\S+)", line)
                    if m:
                        return m.group(1)
        except Exception:
            pass
    return "1.0.6"
```

> ⚠️ `private.version` 是 p4a 内部用于缓存校验的 git hash，不是版本号，不要读它。

---

## 5. buildozer.spec 配置说明

> **⚠️ 安全提示**：`buildozer.spec` 包含签名密码等敏感信息，已加入 `.gitignore`，
> **不会上传到 GitHub**。项目中提供了 `buildozer.spec.example` 作为模板（密码处为占位符），
> 首次克隆项目后复制并填入真实值：
> ```bash
> cp buildozer.spec.example buildozer.spec
> # 然后编辑 buildozer.spec，替换「你的密码」「你的别名」「你的用户名」
> ```

```ini
[app]
title = 带薪拉屎助手
package.name = paidpoopassistant
package.domain = com.dyy
# 最终包名：com.dyy.paidpoopassistant

source.dir = .
source.include_exts = py,png,jpg,html,spec
# 打包这些后缀的文件
# ⚠️ 不能加 toml！加了会把 pyproject.toml 打进包，触发 p4a 的 setup.py 模式（见问题 8.3）
# spec 后缀让 buildozer.spec 进包，供运行时读取版本号

source.exclude_dirs = .venv,__pycache__,.git,.idea,cache,logs,废弃文件,.claude,app
# ⚠️ 必须排除 app/，否则旧的 app/ 包会和 p4a 的 app/ 目录冲突

version = 1.0.9
# 每次发布新版本时手动递增
# ⚠️ 版本号必须递增！否则 p4a 会用缓存的旧文件包，不会重新解包

icon.filename = %(source.dir)s/img/icon.png

requirements = python3,kivy==2.3.0,fastapi==0.99.1,pydantic==1.10.14,starlette==0.27.0,uvicorn,jinja2,markupsafe,anyio,sniffio,h11,click,python-multipart,idna,exceptiongroup,typing-extensions,tomli
# 注意：
# - kivy==2.3.0（固定版本，2.3.1+ 在 Android ARM 上有问题）
# - pydantic==1.10.14（v1 版本，v2 不支持 ARM Android）
# - fastapi==0.99.1（兼容 pydantic v1 的最后一个 fastapi 版本）
# - starlette==0.27.0（配合 fastapi==0.99.1）
# - tomli（Python 3.10 以下无内置 tomllib，Android 上需要此兼容库）

orientation = portrait
fullscreen = 0

android.permissions = INTERNET
android.api = 33        # 目标 API（Android 13）
android.minapi = 24     # 最低支持 Android 7.0
android.ndk = 25b       # NDK 版本，25b 在 ARM64 上最稳定
android.archs = arm64-v8a

android.release_artifact = apk
# ⚠️ 必须加！否则 buildozer android release 会产出 .aab（不能直接安装）

android.keystore = /home/dongyy/poop_app/poop_release.keystore
android.keyalias = 你的别名
android.keyalias_passwd = 你的密码
android.keystore_passwd = 你的密码
# keystore 配置用于自动签名。若 buildozer 签名未生效（产出 *-unsigned.apk），
# 需手动签名（见问题 8.6）

[buildozer]
log_level = 2
warn_on_root = 1
```

---

## 6. 打包流程

### 6.1 首次打包前：修补 AndroidManifest 模板

p4a 的 AndroidManifest 模板需要加 `android:usesCleartextTraffic="true"`，
否则 WebView 会报 `ERR_CLEARTEXT_NOT_PERMITTED`。

```bash
# 先运行一次让 buildozer 下载 p4a（如果还没下载过）
# cd ~/poop_app && buildozer android release 2>&1 | head -50

# 然后执行补丁脚本
python3 ~/poop_app/patch_manifest.py
```

> ⚠️ 执行 `rm -rf .buildozer/` 全量清理后需重新执行此脚本。
> 只清理 `dists/` 则不需要。

### 6.2 完整打包命令

```bash
# 1. 同步 Windows 项目到 WSL（包含 keystore）
rsync -av --delete \
  --exclude='.venv' --exclude='__pycache__' --exclude='.git' \
  --exclude='.idea' --exclude='cache' --exclude='logs' \
  --exclude='.buildozer' --exclude='bin' --exclude='app' \
  /mnt/d/dongyy_project/paid_poop_assistant_fastapi/ \
  ~/poop_app/

# 2. 修补 AndroidManifest（幂等，每次打包前都执行）
python3 ~/poop_app/patch_manifest.py

# 3. 打包
cd ~/poop_app
buildozer android release
```

打包时间：首次约 **30-60 分钟**（需下载 Android SDK/NDK），后续增量约 **5-10 分钟**。

### 6.3 手动签名（若产出 *-unsigned.apk）

若 buildozer 的自动签名未生效（`bin/` 里出现 `*-unsigned.apk`），手动签名：

```bash
# 找到 apksigner
APKSIGNER=$(find ~/.buildozer -name apksigner 2>/dev/null | head -1)
echo $APKSIGNER

# 签名
$APKSIGNER sign \
  --ks ~/poop_app/poop_release.keystore \
  --ks-key-alias 你的别名 \
  --ks-pass pass:你的密码 \
  --key-pass pass:你的密码 \
  --out ~/poop_app/bin/paidpoopassistant-release.apk \
  ~/poop_app/bin/paidpoopassistant-*-release-unsigned.apk

# 验证签名
$APKSIGNER verify --verbose ~/poop_app/bin/paidpoopassistant-release.apk | head -5
```

### 6.4 将 APK 复制回 Windows

```bash
cp ~/poop_app/bin/*.apk /mnt/d/dongyy_project/paid_poop_assistant_fastapi/bin/
```

### 6.5 安装到手机

- **覆盖安装**（推荐）：直接安装新 APK，数据保留
- **ADB 安装**（绕过手机安全限制）：`adb install -r xxx.apk`

---

## 7. 代理配置（国内环境必读）

打包过程需要下载 Android SDK、NDK、p4a 依赖等，需要代理。

### WSL 每次启动后重新设置代理(注意修改端口号)

```bash
HOST=$(cat /etc/resolv.conf | grep nameserver | awk '{print $2}')
export http_proxy="http://${HOST}:7897"
export https_proxy="http://${HOST}:7897"
export HTTP_PROXY="http://${HOST}:7897"
export HTTPS_PROXY="http://${HOST}:7897"

# 验证
curl -I https://pypi.org
```
看到返回
HTTP/1.1 200 Connection established
HTTP/2 200
即配置成功

### 永久配置（写入 ~/.bashrc）

```bash
cat >> ~/.bashrc << 'EOF'
_WIN_HOST=$(cat /etc/resolv.conf | grep nameserver | awk '{print $2}')
export http_proxy="http://${_WIN_HOST}:7897"
export https_proxy="http://${_WIN_HOST}:7897"
export HTTP_PROXY="http://${_WIN_HOST}:7897"
export HTTPS_PROXY="http://${_WIN_HOST}:7897"
EOF
source ~/.bashrc
```

### ⚠️ 代理软件必须开启「允许局域网（Allow LAN）」

Clash / V2RayN 等代理软件默认只监听 `127.0.0.1`，WSL 无法访问。
必须在代理软件设置里勾选 **「允许局域网连接」**。

---

## 8. 遇到的问题与解决方案

### 8.1 ❌ `No module named 'app'`

**原因：** p4a 解压目录固定叫 `app/`，与我们的 Python 包命名冲突，p4a 跳过打包。

**解决方案：** 将 Python 包从 `app/` 重命名为 `poopapp/`，并在 `buildozer.spec` 排除旧 `app/`：
```ini
source.exclude_dirs = ...,app
```

---

### 8.2 ❌ `No module named 'app.core'`（重命名前的中间态）

**原因：** Python 3 把 p4a 的 `app/` 目录识别为命名空间包，`import app` 成功但 `app.core` 不存在。

**解决方案：** 同上，重命名为 `poopapp/`。

---

### 8.3 ❌ 打包后 `poopapp/` 不在 APK 里（p4a setup.py 模式）

**现象：** APK 内的 `private.tar` 只有 `main.pyc`，没有 `poopapp/`。

**原因：** `source.include_exts` 包含 `toml` → `pyproject.toml` 进入暂存目录 → p4a 进入 setup.py 模式，只打包 `main.py`。

**解决方案：**
```ini
# ❌ 错误
source.include_exts = py,png,jpg,html,toml

# ✅ 正确（不加 toml）
source.include_exts = py,png,jpg,html,spec
```

清理 dists 缓存重新打包：
```bash
rm -rf ~/poop_app/.buildozer/android/platform/build-arm64-v8a/dists/
buildozer android release
```

---

### 8.4 ❌ WebView 报 `net::ERR_CLEARTEXT_NOT_PERMITTED`

**原因：** Android 9+ 默认禁止 HTTP 明文通信，包括本机 `127.0.0.1`。

**解决方案：** 用 `patch_manifest.py` 给 p4a 的 AndroidManifest 模板加 `android:usesCleartextTraffic="true"`：

```python
# patch_manifest.py
tmpl = '/home/dongyy/poop_app/.buildozer/android/platform/python-for-android/pythonforandroid/bootstraps/sdl2/build/templates/AndroidManifest.tmpl.xml'
with open(tmpl, 'r') as f:
    content = f.read()
old = 'android:allowBackup="{{ args.allow_backup }}"'
new = 'android:allowBackup="{{ args.allow_backup }}"\n                 android:usesCleartextTraffic="true"'
content = content.replace(old, new, 1)
with open(tmpl, 'w') as f:
    f.write(content)
print('OK' if 'usesCleartextTraffic' in content else 'FAILED')
```

> ⚠️ `android.extra_manifest_application_arguments` 选项**不要用**，buildozer 处理时有引号转义 bug，会导致 gradle 构建失败。

---

### 8.5 ❌ 页面返回 500 Internal Server Error（starlette API 版本不兼容）

**原因：** `pages.py` 用了 starlette 0.29+ 的新 API，而 APK 里固定 `starlette==0.27.0`：

```python
# ❌ starlette 0.29+ 写法（APK 里会 TypeError → 500）
return templates.TemplateResponse(request=request, name="index.html", context={...})

# ✅ starlette 0.27.0 兼容写法
return templates.TemplateResponse("index.html", {"request": request, ...})
```

---

### 8.6 ❌ APK 安装失败（-103 解析出错 / 未签名）

**现象：** 安装报"安装包解析出错"或"安装失败(-103)"，`bin/` 里出现 `*-unsigned.apk`。

**原因：** buildozer 自动签名未生效，产出了未签名包。

**解决方案：** 用 apksigner 手动签名（见 [6.3 手动签名](#63-手动签名若产出--unsignedapk)）。

---

### 8.7 ❌ vivo 手机报"安装包缺乏开发者证书"

**原因：** vivo 的"纯净模式"或安全策略拦截了自签名 APK。

**解决方案（按优先级）：**

1. **关闭纯净模式**：设置 → 安全 → 纯净模式 → 关闭
2. **给文件管理器开权限**：设置 → 更多设置 → 安装外部来源应用 → 打开对应 app 的开关
3. **ADB 安装**（绕过系统限制）：`adb install -r xxx.apk`

---

### 8.8 ❌ 覆盖安装失败，必须卸载重装（数据丢失）

**原因：** 每次在新 WSL 环境用 `buildozer android debug` 打包，debug key 会重新生成，与手机上旧版本签名不一致，Android 拒绝覆盖安装。

**解决方案：** 改用 release 打包 + 固定 keystore。同一个 keystore 签名的 APK 可以无限覆盖安装，数据永远保留。详见 [3.4 生成 Keystore](#34-生成-release-签名-keystore只需做一次)。

---

### 8.9 ❌ `pydantic` 版本不兼容

**现象：** 运行时 `ImportError` 或模型验证异常。

**解决方案：** `buildozer.spec` 固定：
```ini
requirements = ...,pydantic==1.10.14,...
```

---

### 8.10 ❌ 构建时下载卡住、超时

**原因：** 代理未配置或代理软件未开启「允许局域网」。

**解决方案：** 见 [第 7 节](#7-代理配置国内环境必读)。

---

## 9. 日志查看方法

### 方法一：手机文件管理器（推荐，无需 ADB）

```
手机 → 文件管理器 → 内部存储/Android/data/com.dyy.paidpoopassistant/files/
```

日志文件：
- `poopapp_startup.log` — 启动诊断（含文件树，可验证 poopapp/ 是否解包）
- `poopapp_error.log` — 运行时错误（含完整 traceback）

### 方法二：ADB

```bash
adb logcat | grep -E 'python|kivy|poop'
adb pull /data/data/com.dyy.paidpoopassistant/files/poopapp_error.log ./
```

### 方法三：屏幕显示

启动失败时，Kivy 黑屏上会直接显示关键信息（文件列表 + 错误最后4行）。

---

## 10. 每次更新 APK 的操作步骤

```bash
# 步骤 1：在 Windows 修改代码，更新 buildozer.spec 里的 version（必须递增）

# 步骤 2：同步到 WSL（keystore 在 Windows 项目目录里，rsync 会一并同步）
rsync -av --delete \
  --exclude='.venv' --exclude='__pycache__' --exclude='.git' \
  --exclude='.idea' --exclude='cache' --exclude='logs' \
  --exclude='.buildozer' --exclude='bin' --exclude='app' \
  /mnt/d/dongyy_project/paid_poop_assistant_fastapi/ \
  ~/poop_app/

# 步骤 3：修补 AndroidManifest（幂等，每次都跑）
python3 ~/poop_app/patch_manifest.py

# 步骤 4：打包
cd ~/poop_app
buildozer android release

# 步骤 5：若产出 *-unsigned.apk，手动签名，注意填写对应的版本号
APKSIGNER=$(find ~/.buildozer -name apksigner 2>/dev/null | head -1)
echo $APKSIGNER
$APKSIGNER sign \
  --ks ~/poop_app/poop_release.keystore \
  --ks-key-alias 你的别名 \
  --ks-pass pass:你的密码 \
  --key-pass pass:你的密码 \
  --out ~/poop_app/bin/paidpoopassistant-release.apk \
  ~/poop_app/bin/paidpoopassistant-*-release-unsigned.apk

# 例：
`
$APKSIGNER sign \
  --ks ~/poop_app/poop_release.keystore \
  --ks-key-alias 你的别名 \
  --ks-pass pass:你的密码 \
  --key-pass pass:你的密码 \
  --out ~/poop_app/bin/paidpoopassistant-1.0.8-arm64-v8a-release.apk \
  ~/poop_app/bin/paidpoopassistant-1.0.8-arm64-v8a-release-unsigned.apk
`

# 步骤 6：复制 APK 回 Windows
cp ~/poop_app/bin/paidpoopassistant-*-release*.apk \
   /mnt/d/dongyy_project/paid_poop_assistant_fastapi/bin/

# 步骤 7：传到手机，直接覆盖安装（不需要卸载，数据保留）
```

# 脚本一键打包

在 WSL 终端里执行：

bash /mnt/d/dongyy_project/paid_poop_assistant_fastapi/build_apk.sh
首次运行前先给它执行权限（之后可以 chmod +x 直接跑）：

chmod +x /mnt/d/dongyy_project/paid_poop_assistant_fastapi/build_apk.sh
之后就可以：

/mnt/d/dongyy_project/paid_poop_assistant_fastapi/build_apk.sh

### 只清 dists 缓存（代码有大改动时）

```bash
rm -rf ~/poop_app/.buildozer/android/platform/build-arm64-v8a/dists/
# 然后重新打包（不需要重新 patch manifest）
```

### 全量清理重建（极少用）

```bash
rm -rf ~/poop_app/.buildozer/
# ⚠️ 清理后必须重新执行 patch_manifest.py！
# 首次打包要先跑一次让 p4a 模板下载完成再 patch
```

---

## 附录：p4a Android 目录结构说明

```
/data/data/com.dyy.paidpoopassistant/   # 应用数据根目录
├── files/                               # ANDROID_PRIVATE（p4a 私有目录）
│   └── app/                             # p4a 解压目录（固定名称！）= BASE_DIR
│       ├── main.pyc
│       ├── poopapp/                     # 业务包（正确打包时应在这里）
│       ├── templates/                   # Jinja2 模板
│       ├── img/                         # 图片资源
│       ├── buildozer.spec               # 版本号来源（spec 后缀加入 include_exts）
│       ├── private.version              # p4a 内部 hash（不是版本号！）
│       └── _python_bundle/             # Python 解释器 & 依赖
│           ├── stdlib.zip
│           ├── site-packages/
│           └── modules/
└── (其他 Android 系统目录)
```

外部可访问的日志目录（文件管理器可见，无需 ADB）：
```
/sdcard/Android/data/com.dyy.paidpoopassistant/files/
├── poopapp_startup.log
└── poopapp_error.log
```

> `poop.db`（数据库）存在 `user_data_dir` = `/data/user/0/.../files/`，卸载时删除，覆盖安装保留。
