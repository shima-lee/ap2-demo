#!/bin/bash

# AP2 Demo 快速启动脚本

echo "🚀 启动 AP2 演示项目..."
echo ""

# 检查 Python 版本
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python 版本: $python_version"

# 检查依赖
echo ""
echo "📦 检查依赖..."
if ! python3 -c "import flask" 2>/dev/null; then
    echo "⚠️  正在安装依赖..."
    pip3 install -q -r requirements.txt
fi

echo ""
echo "✅ 依赖检查完成"
echo ""
echo "开始运行演示..."
echo ""

# 运行主程序
python3 main.py

