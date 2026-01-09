#!/bin/bash
# Go2 Web Control Demo - 启动脚本

echo "=========================================="
echo "  Go2 Web Control Demo"
echo "=========================================="

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo "检查依赖..."
pip install -r requirements.txt -q

# 启动服务
echo "启动服务器..."
python main.py
