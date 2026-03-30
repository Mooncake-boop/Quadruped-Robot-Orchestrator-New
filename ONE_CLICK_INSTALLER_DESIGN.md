# 一键安装包技术设计文档

## 1. 概述

### 1.1 目标
创建一个"双击即用"的安装包，让零基础用户也能轻松控制四足机器人。

### 1.2 核心理念
- **零配置**：用户无需了解任何技术细节
- **全自动**：安装、配置、启动全部自动完成
- **静默运行**：后端在后台运行，用户无感知

### 1.3 支持平台
| 平台 | 安装包格式 | 状态 |
|------|-----------|------|
| Windows 10/11 | .exe | 主要支持 |
| macOS | .dmg | 计划支持 |
| Linux | .AppImage | 计划支持 |

---

## 2. 系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────┐
│                     一键安装包                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                    启动器 (Launcher)                 │   │
│  │  - 管理后端服务生命周期                              │   │
│  │  - 提供系统托盘图标                                  │   │
│  │  - 处理开机自启动                                    │   │
│  └─────────────────────────────────────────────────────┘   │
│                            │                                │
│              ┌─────────────┴─────────────┐                 │
│              ▼                           ▼                  │
│  ┌─────────────────────┐    ┌─────────────────────┐       │
│  │   后端服务 (Python)  │    │   前端 (HTML/JS)    │       │
│  │  - WebSocket 服务器  │    │  - 控制面板界面     │       │
│  │  - 适配器管理        │    │  - 配置向导         │       │
│  │  - 机器人通信        │    │  - 状态显示         │       │
│  └──────────┬──────────┘    └─────────────────────┘       │
│             │                                               │
│  ┌──────────┴──────────────────────────────────────┐      │
│  │                  适配器层                         │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐        │      │
│  │  │ Unitree  │ │ Xiaomi   │ │ 自定义   │        │      │
│  │  │ Adapter  │ │ Adapter  │ │ Adapter  │        │      │
│  │  └──────────┘ └──────────┘ └──────────┘        │      │
│  └─────────────────────────────────────────────────┘      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ 网络通信 (DDS/gRPC/HTTP)
                              ▼
                    ┌─────────────────┐
                    │   四足机器人     │
                    │  🐕 Go2 / 🤖 等  │
                    └─────────────────┘
```

### 2.2 目录结构

```
安装后的目录结构：

C:\Program Files\RobotOrchestrator\
├── launcher.exe                 # 启动器主程序
├── python\                      # 内嵌 Python 环境
│   ├── python.exe
│   ├── pythonw.exe
│   └── Lib\
│       └── site-packages\       # 预装的依赖包
├── backend\                     # 后端代码
│   ├── main.py                  # 主程序
│   ├── server.py                # WebSocket 服务器
│   ├── adapter_manager.py       # 适配器管理器
│   ├── adapters\                # 适配器目录
│   │   ├── __init__.py
│   │   ├── base.py              # 适配器基类
│   │   ├── unitree_go2.py       # 宇树 Go2 适配器
│   │   └── xiaomi_cyberdog.py   # 小米 CyberDog 适配器
│   └── config\                  # 配置文件
│       └── settings.json
├── frontend\                    # 前端文件
│   ├── index.html
│   ├── css\
│   └── js\
├── plugins\                     # 用户自定义适配器目录
├── logs\                        # 日志目录
└── uninstall.exe                # 卸载程序
```

---

## 3. 安装流程

### 3.1 安装向导界面

```
┌─────────────────────────────────────────────────────────────┐
│           🐕 四足机器人编排器 - 安装向导                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  欢迎使用四足机器人编排器！                                   │
│                                                             │
│  本程序将帮助您安装控制软件，安装完成后您可以：               │
│  ✓ 连接和控制宇树 Go2 机器人                                │
│  ✓ 连接和控制小米 CyberDog 机器人                           │
│  ✓ 添加更多品牌的机器人支持                                  │
│                                                             │
│  安装位置: C:\Program Files\RobotOrchestrator               │
│  [浏览...]                                                  │
│                                                             │
│  ☑ 创建桌面快捷方式                                         │
│  ☑ 开机自动启动                                             │
│  ☐ 安装完成后立即运行                                       │
│                                                             │
│                              [取消]  [下一步 >]             │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 安装步骤

```
步骤 1: 解压文件
├── 解压内嵌 Python 环境
├── 解压后端代码
├── 解压前端文件
└── 解压预置适配器

步骤 2: 配置环境
├── 设置环境变量（仅程序内部使用）
├── 注册 Windows 服务（可选）
└── 配置防火墙规则

步骤 3: 创建快捷方式
├── 桌面快捷方式
├── 开始菜单项
└── 系统托盘图标

步骤 4: 完成安装
├── 写入注册表（卸载信息）
└── 启动程序
```

---

## 4. 启动器实现

### 4.1 启动器功能

```python
# launcher.py - 启动器核心逻辑（伪代码）

class Launcher:
    def __init__(self):
        self.backend_process = None
        self.config = self.load_config()
    
    def start(self):
        """启动器主入口"""
        # 1. 检查是否已有实例运行
        if self.is_already_running():
            self.show_existing_window()
            return
        
        # 2. 启动后端服务
        self.start_backend()
        
        # 3. 等待后端就绪
        self.wait_for_backend()
        
        # 4. 打开浏览器
        self.open_browser()
        
        # 5. 显示系统托盘图标
        self.show_tray_icon()
    
    def start_backend(self):
        """启动后端 Python 服务"""
        python_path = os.path.join(APP_DIR, "python", "pythonw.exe")
        backend_script = os.path.join(APP_DIR, "backend", "main.py")
        
        self.backend_process = subprocess.Popen(
            [python_path, backend_script],
            creationflags=subprocess.CREATE_NO_WINDOW,
            cwd=os.path.join(APP_DIR, "backend")
        )
    
    def wait_for_backend(self, timeout=30):
        """等待后端服务启动完成"""
        import requests
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                response = requests.get("http://localhost:8080/health")
                if response.status_code == 200:
                    return True
            except:
                pass
            time.sleep(0.5)
        raise TimeoutError("后端服务启动超时")
    
    def open_browser(self):
        """打开默认浏览器"""
        webbrowser.open("http://localhost:8080")
```

### 4.2 系统托盘

```python
# 系统托盘菜单
托盘图标右键菜单:
├── 打开控制面板
├── ─────────────
├── 查看日志
├── 设置
│   ├── 开机自启动
│   └── 端口设置
├── ─────────────
├── 重启服务
└── 退出
```

---

## 5. 后端服务管理

### 5.1 服务架构

```python
# backend/main.py

import asyncio
from fastapi import FastAPI, WebSocket
from adapter_manager import AdapterManager

app = FastAPI()
adapter_manager = AdapterManager()

@app.get("/health")
async def health_check():
    """健康检查接口，供启动器检测服务状态"""
    return {"status": "ok", "version": "1.0.0"}

@app.get("/api/robots")
async def get_robots():
    """获取所有可用的机器人类型"""
    return adapter_manager.get_available_robots()

@app.get("/api/robots/{robot_id}/config-schema")
async def get_config_schema(robot_id: str):
    """获取机器人配置表单 Schema"""
    adapter = adapter_manager.get_adapter(robot_id)
    return adapter.get_config_schema()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 连接处理"""
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_json()
            response = await handle_message(data)
            await websocket.send_json(response)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")

async def handle_message(data: dict):
    """处理 WebSocket 消息"""
    action = data.get("action")
    
    if action == "connect":
        robot_type = data.get("robot_type")
        config = data.get("config", {})
        adapter = adapter_manager.get_adapter(robot_type)
        success = adapter.connect(config)
        return {"success": success, "message": "连接成功" if success else "连接失败"}
    
    elif action == "execute":
        command = data.get("command")
        params = data.get("params", {})
        success, error = adapter_manager.current_adapter.execute_action(command, params)
        return {"success": success, "error": error}
    
    elif action == "disconnect":
        adapter_manager.current_adapter.disconnect()
        return {"success": True}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
```

### 5.2 适配器管理器

```python
# backend/adapter_manager.py

import os
import importlib.util
from adapters.base import RobotAdapter

class AdapterManager:
    def __init__(self):
        self.adapters = {}
        self.current_adapter = None
        self._load_builtin_adapters()
        self._load_plugin_adapters()
    
    def _load_builtin_adapters(self):
        """加载内置适配器"""
        from adapters.unitree_go2 import UnitreeGo2Adapter
        self._register_adapter(UnitreeGo2Adapter())
    
    def _load_plugin_adapters(self):
        """从 plugins 目录加载用户自定义适配器"""
        plugins_dir = os.path.join(os.path.dirname(__file__), "..", "plugins")
        if not os.path.exists(plugins_dir):
            return
        
        for filename in os.listdir(plugins_dir):
            if filename.endswith("_adapter.py"):
                self._load_adapter_from_file(os.path.join(plugins_dir, filename))
    
    def _register_adapter(self, adapter: RobotAdapter):
        """注册适配器"""
        self.adapters[adapter.get_id()] = adapter
    
    def get_available_robots(self):
        """获取所有可用机器人列表"""
        return [
            {
                "id": a.get_id(),
                "name": a.get_name(),
                "icon": a.get_icon(),
                "description": a.get_description()
            }
            for a in self.adapters.values()
        ]
```

---

## 6. 适配器商店集成

### 6.1 在线适配器商店

```
┌─────────────────────────────────────────────────────────────┐
│  🏪 适配器商店                                    [刷新]    │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  已安装:                                                    │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 🐕 Unitree Go2        v1.0.0    [已安装] [卸载]     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  可用适配器:                                                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 🤖 Xiaomi CyberDog    v1.0.0    ⭐4.5   [安装]      │   │
│  │    小米铁蛋机器狗适配器                              │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 🦿 Boston Dynamics    v0.9.0    ⭐4.8   [安装]      │   │
│  │    Spot 机器狗适配器（社区版）                       │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  [从本地文件安装...]                                        │
└─────────────────────────────────────────────────────────────┘
```

### 6.2 适配器包格式

```
xiaomi_cyberdog_adapter.zip
├── manifest.json           # 适配器元信息
├── adapter.py              # 适配器代码
├── requirements.txt        # Python 依赖
├── icon.png                # 图标
└── README.md               # 说明文档

# manifest.json 示例
{
    "id": "xiaomi_cyberdog",
    "name": "Xiaomi CyberDog",
    "version": "1.0.0",
    "author": "Community",
    "description": "小米铁蛋机器狗适配器",
    "min_platform_version": "1.0.0",
    "dependencies": ["grpcio>=1.40.0"]
}
```

---

## 7. 构建流程

### 7.1 构建工具选择

| 工具 | 用途 | 说明 |
|------|------|------|
| PyInstaller | 打包 Python | 将 Python 环境和代码打包 |
| Inno Setup | 创建安装包 | Windows 安装程序制作 |
| electron-builder | 跨平台打包 | 可选，用于 macOS/Linux |

### 7.2 构建脚本

```powershell
# build.ps1 - Windows 构建脚本

# 1. 创建虚拟环境并安装依赖
python -m venv build_env
.\build_env\Scripts\activate
pip install -r requirements.txt
pip install pyinstaller

# 2. 打包启动器
pyinstaller --onefile --windowed --icon=icon.ico launcher.py

# 3. 准备分发目录
New-Item -ItemType Directory -Path dist\RobotOrchestrator
Copy-Item -Recurse python dist\RobotOrchestrator\
Copy-Item -Recurse backend dist\RobotOrchestrator\
Copy-Item -Recurse frontend dist\RobotOrchestrator\
Copy-Item dist\launcher.exe dist\RobotOrchestrator\

# 4. 使用 Inno Setup 创建安装包
iscc installer.iss
```

### 7.3 Inno Setup 配置

```ini
; installer.iss
[Setup]
AppName=四足机器人编排器
AppVersion=1.0.0
DefaultDirName={pf}\RobotOrchestrator
DefaultGroupName=RobotOrchestrator
OutputBaseFilename=RobotOrchestrator_Setup_1.0.0
Compression=lzma2
SolidCompression=yes

[Files]
Source: "dist\RobotOrchestrator\*"; DestDir: "{app}"; Flags: recursesubdirs

[Icons]
Name: "{group}\四足机器人编排器"; Filename: "{app}\launcher.exe"
Name: "{commondesktop}\四足机器人编排器"; Filename: "{app}\launcher.exe"

[Run]
Filename: "{app}\launcher.exe"; Description: "启动程序"; Flags: postinstall nowait
```

---

## 8. 首次运行向导

### 8.1 向导流程

```
┌─────────────────────────────────────────────────────────────┐
│  🎉 欢迎使用四足机器人编排器！                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  让我们开始设置您的第一个机器人：                            │
│                                                             │
│  步骤 1/3: 选择机器人类型                                   │
│                                                             │
│  ┌─────────────┐  ┌─────────────┐                          │
│  │    🐕       │  │    🤖       │                          │
│  │ Unitree Go2 │  │  CyberDog   │                          │
│  │   [选择]    │  │   [选择]    │                          │
│  └─────────────┘  └─────────────┘                          │
│                                                             │
│  没有找到您的机器人？ [浏览适配器商店]                       │
│                                                             │
│                                        [跳过] [下一步 >]    │
└─────────────────────────────────────────────────────────────┘

                              ▼

┌─────────────────────────────────────────────────────────────┐
│  步骤 2/3: 连接设置                                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  请确保您的电脑已通过网线连接到机器人                        │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  💻 ──────────────── 🐕                             │   │
│  │  电脑      网线       Go2                           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  网络接口: [自动检测 ▼]                                     │
│                                                             │
│  [测试连接]                                                 │
│                                                             │
│                                      [< 上一步] [下一步 >]  │
└─────────────────────────────────────────────────────────────┘

                              ▼

┌─────────────────────────────────────────────────────────────┐
│  步骤 3/3: 完成！                                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ✅ 设置完成！                                              │
│                                                             │
│  您现在可以：                                               │
│  • 点击动作按钮控制机器人                                   │
│  • 在设置中添加更多机器人                                   │
│  • 从适配器商店下载新的机器人支持                           │
│                                                             │
│  提示：程序会在后台运行，您可以通过系统托盘图标访问          │
│                                                             │
│                                              [开始使用]     │
└─────────────────────────────────────────────────────────────┘
```

---

## 9. 错误处理与日志

### 9.1 常见错误处理

| 错误场景 | 用户提示 | 解决方案 |
|----------|----------|----------|
| 后端启动失败 | "服务启动失败，请检查端口是否被占用" | 自动尝试其他端口 |
| 机器人连接失败 | "无法连接到机器人，请检查网线连接" | 显示网络诊断向导 |
| 适配器加载失败 | "适配器加载失败，可能缺少依赖" | 提供依赖安装指引 |
| 动作执行失败 | "动作执行失败：[具体错误]" | 显示错误详情和建议 |

### 9.2 日志系统

```
日志文件位置: C:\Users\{用户}\AppData\Local\RobotOrchestrator\logs\

日志文件:
├── launcher.log      # 启动器日志
├── backend.log       # 后端服务日志
└── adapter_{name}.log # 各适配器日志

日志级别:
- DEBUG: 详细调试信息
- INFO: 一般运行信息
- WARNING: 警告信息
- ERROR: 错误信息
```

---

## 10. 更新机制

### 10.1 自动更新检查

```python
# 启动时检查更新
async def check_for_updates():
    try:
        response = await http_client.get(
            "https://api.robot-orchestrator.com/version"
        )
        latest_version = response.json()["version"]
        if latest_version > CURRENT_VERSION:
            show_update_notification(latest_version)
    except:
        pass  # 静默失败，不影响正常使用
```

### 10.2 更新流程

```
1. 检测到新版本
2. 显示更新提示（可选择稍后提醒）
3. 用户确认更新
4. 下载更新包
5. 关闭后端服务
6. 执行更新
7. 重启程序
```

---

## 11. 技术总结

### 11.1 核心技术栈

| 组件 | 技术 | 说明 |
|------|------|------|
| 启动器 | Python + PyInstaller | 编译为独立 exe |
| 后端 | Python + FastAPI | 异步 Web 服务 |
| 前端 | HTML + Vue.js | 单页应用 |
| 安装包 | Inno Setup | Windows 安装程序 |
| 通信 | WebSocket | 实时双向通信 |

### 11.2 用户体验目标

- ✅ 双击安装，无需配置
- ✅ 自动启动后端服务
- ✅ 首次运行向导引导
- ✅ 系统托盘静默运行
- ✅ 一键添加新机器人支持
- ✅ 自动更新机制

### 11.3 开发优先级

1. **P0 - 核心功能**
   - 启动器基本功能
   - 后端服务管理
   - 宇树 Go2 适配器

2. **P1 - 用户体验**
   - 首次运行向导
   - 系统托盘
   - 错误提示优化

3. **P2 - 扩展功能**
   - 适配器商店
   - 自动更新
   - 多语言支持
