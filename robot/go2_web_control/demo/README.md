# Go2 Web Control Demo

## 功能
- 连接 Go2 机器人 (IP: 192.168.123.161)
- 控制机器人站立 (StandUp)
- 控制机器人趴下 (StandDown)
- 控制机器人坐下 (Sit)
- 平衡站立 (BalanceStand)
- 恢复站立 (RecoveryStand)

## 技术栈
- 后端: Python + FastAPI + WebSocket
- 前端: Vue 3 + Element Plus (单文件 HTML)
- SDK: unitree_sdk2_python

## 快速启动

### 1. 启动后端 (在 WSL2 Ubuntu 中)

```bash
cd backend_python
chmod +x start.sh
./start.sh
```

或手动启动：

```bash
cd backend_python
pip install -r requirements.txt
python main.py
```

服务将在 `http://0.0.0.0:8080` 启动。

### 2. 打开前端

直接用浏览器打开 `frontend/index.html`，或者用 VS Code Live Server。

### 3. 使用

1. 页面会自动连接 WebSocket
2. 输入机器人 IP (默认 192.168.123.161)
3. 点击"连接"按钮
4. 使用动作按钮控制机器人

## 文件结构

```
demo/
├── README.md              # 本文件
├── INSTALL_GUIDE.md       # 详细安装指南
├── backend_python/        # Python 后端
│   ├── main.py           # 主程序
│   ├── requirements.txt  # 依赖
│   └── start.sh          # 启动脚本
└── frontend/
    └── index.html        # 前端页面 (单文件)
```

## 模拟模式

如果 unitree_sdk2py 未安装，后端会自动进入模拟模式：
- 所有动作都会"成功"执行
- 状态会正常更新
- 方便在没有机器人的情况下测试 UI

## 网络配置

确保：
1. Windows 网卡 IP: 192.168.123.100
2. 子网掩码: 255.255.255.0
3. WSL2 使用 mirrored 网络模式
4. 能 ping 通 192.168.123.161
