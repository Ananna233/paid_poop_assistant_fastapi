#!/bin/bash
# 一键打包脚本 — 从同步代码到签名出 APK，全自动
# 用法：在 WSL 中执行 bash /mnt/d/dongyy_project/paid_poop_assistant_fastapi/build_apk.sh
# 指定代理端口：PROXY_PORT=7890 bash build_apk.sh
set -e

# ── 代理配置（国内环境必设） ──────────────────────────
PROXY_PORT="${PROXY_PORT:-7897}"
HOST_IP=$(cat /etc/resolv.conf | grep nameserver | awk '{print $2}')
export http_proxy="http://${HOST_IP}:${PROXY_PORT}"
export https_proxy="http://${HOST_IP}:${PROXY_PORT}"
export HTTP_PROXY="http://${HOST_IP}:${PROXY_PORT}"
export HTTPS_PROXY="http://${HOST_IP}:${PROXY_PORT}"
echo "代理: ${HOST_IP}:${PROXY_PORT}"
curl -sI https://pypi.org > /dev/null && echo "代理连接 OK" || echo "代理连接失败，请检查代理软件是否开启允许局域网"

WIN_SRC="/mnt/d/dongyy_project/paid_poop_assistant_fastapi"
WSL_DIR="$HOME/poop_app"

# ── 签名配置 ──────────────────────────────────────────
if [ -f "$WIN_SRC/signing.env" ]; then
    source "$WIN_SRC/signing.env"
    echo "签名配置: $WIN_SRC/signing.env"
else
    echo "警告: 未找到 signing.env，签名步骤将跳过"
fi

echo ""
echo "========================================"
echo "  带薪拉屎助手 APK 一键打包"
echo "========================================"

# ── 步骤 1：同步代码到 WSL ──────────────────────────
echo ""
echo "[1/5] 同步代码 Windows → WSL ..."
rsync -av --delete \
  --exclude='.venv' --exclude='__pycache__' --exclude='.git' \
  --exclude='.idea' --exclude='cache' --exclude='logs' \
  --exclude='.buildozer' --exclude='bin' --exclude='app' \
  "$WIN_SRC/" "$WSL_DIR/"

# ── 步骤 2：修补 AndroidManifest ─────────────────────
echo ""
echo "[2/5] 修补 AndroidManifest ..."
python3 "$WSL_DIR/patch_manifest.py"

# ── 步骤 3：打包 ─────────────────────────────────────
echo ""
echo "[3/5] 开始打包（可能需要 5-10 分钟）..."
cd "$WSL_DIR"
buildozer android release

# ── 步骤 4：检查并签名 ───────────────────────────────
echo ""
echo "[4/5] 检查签名 ..."
cd "$WSL_DIR"

# 先从 buildozer.spec 读当前版本号
VERSION=$(grep -E '^\s*version\s*=' buildozer.spec | head -1 | sed 's/.*=\s*//' | xargs)
echo "当前版本: $VERSION"

SIGNED="bin/paidpoopassistant-${VERSION}-arm64-v8a-release.apk"
UNSIGNED="bin/paidpoopassistant-${VERSION}-arm64-v8a-release-unsigned.apk"

if [ -f "$SIGNED" ]; then
    echo "已有签名 APK: $SIGNED"
    FINAL_APK="$SIGNED"
elif [ -f "$UNSIGNED" ]; then
    APKSIGNER=$(find ~/.buildozer -name apksigner 2>/dev/null | head -1)
    if [ -z "$APKSIGNER" ]; then
        echo "错误: 未找到 apksigner，无法签名"
        exit 1
    fi
    echo "签名中: $UNSIGNED → $SIGNED"
    $APKSIGNER sign \
        --ks poop_release.keystore \
        --ks-key-alias "${KEY_ALIAS:-poop}" \
        --ks-pass pass:"${KEYSTORE_PASS:-poop1234}" \
        --key-pass pass:"${KEY_PASS:-poop1234}" \
        --out "$SIGNED" \
        "$UNSIGNED"
    $APKSIGNER verify --verbose "$SIGNED" | head -5
    FINAL_APK="$SIGNED"
else
    echo "错误: 未找到版本 ${VERSION} 的 APK"
    ls -la bin/ 2>/dev/null || echo "bin/ 目录为空"
    exit 1
fi

# ── 步骤 5：复制 APK 回 Windows ──────────────────────
echo ""
echo "[5/5] 复制 APK 回 Windows ..."
WIN_BIN="$WIN_SRC/bin"
mkdir -p "$WIN_BIN"
cp "$FINAL_APK" "$WIN_BIN/"
ls -lh "$WIN_BIN/$(basename "$FINAL_APK")"

echo ""
echo "========================================"
echo "  完成！APK 已生成："
echo "  $(ls "$WIN_BIN"/*.apk | tail -1)"
echo "========================================"