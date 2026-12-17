#!/usr/bin/env bash
# macOS 打包脚本：生成 文档脱敏工具_vX.Y.app（保留历史版本）
# 用法：在 macOS 终端执行  bash build_mac.sh
set -e
cd "$(dirname "$0")"

echo "==> 检测 Python"
PYTHON="${PYTHON:-python3}"
$PYTHON --version

echo "==> 创建/复用虚拟环境"
if [ ! -d ".venv" ]; then
  $PYTHON -m venv .venv
fi
source .venv/bin/activate

echo "==> 安装依赖"
python -m pip install --disable-pip-version-check -r requirements.txt

echo "==> 生成图标（如需更换样式可编辑 tools/make_icon.py）"
python tools/make_icon.py

echo "==> 打包为 macOS .app"
python build.py

echo "==> 完成。产物已归档到 产物/vX.Y_时间戳/ 文件夹："
echo "    - 文档脱敏工具_vX.Y.app    可运行的 macOS 应用包"
echo "    - 源码_文档脱敏工具_vX.Y.zip  完整源码"
echo ""
echo "==> 首次打开若被 Gatekeeper 拦截（未签名），参见「macOS免签名启动说明.txt」："
echo "    右键 .app → 打开；或执行 xattr -d com.apple.quarantine <.app路径>"
echo ""
echo "==> 如需分发，可压缩：ditto -c -k --sequesterRsrc --keepParent <.app路径> app.zip"
