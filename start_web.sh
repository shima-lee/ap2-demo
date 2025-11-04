#!/bin/bash

# AP2 Demo Web 启动脚本

echo "🚀 启动 AP2 Demo Web 应用..."
echo ""

# 检查 Python 版本
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python 版本: $python_version"

# 检查依赖
echo ""
echo "📦 检查依赖..."
if ! python3 -c "import fastapi" 2>/dev/null; then
    echo "⚠️  正在安装依赖..."
    pip3 install -q -r requirements.txt
fi

echo ""
echo "✅ 依赖检查完成"
echo ""

# 获取项目目录
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

# 启动 API 服务器
echo "🌐 启动 API 服务器 (端口 8000)..."
python3 api_server.py &
API_PID=$!

# 等待 API 服务器启动
sleep 3

# 启动前端 HTTP 服务器
echo "📱 启动前端 HTTP 服务器 (端口 8080)..."
cd frontend
python3 -m http.server 8080 > /dev/null 2>&1 &
FRONTEND_PID=$!
cd ..

# 等待前端服务器启动
sleep 1

echo ""
echo "✅ 服务启动成功！"
echo ""
echo "访问地址:"
echo "  🌐 前端界面: http://localhost:8080"
echo "  📚 API 文档: http://localhost:8000/docs"
echo "  🔌 API 根路径: http://localhost:8000"
echo ""
echo "按 Ctrl+C 停止所有服务"
echo ""

# 尝试打开浏览器
if [[ "$OSTYPE" == "darwin"* ]]; then
    open "http://localhost:8080" 2>/dev/null
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    xdg-open "http://localhost:8080" 2>/dev/null
fi

# 清理函数
cleanup() {
    echo ""
    echo "正在停止服务..."
    kill $API_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    echo "服务已停止"
    exit 0
}

# 捕获 Ctrl+C
trap cleanup SIGINT SIGTERM

# 等待后台进程
wait

