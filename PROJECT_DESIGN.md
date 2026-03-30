# 四足机器人编排器 - 项目设计文档

## 项目概述

### 项目名称
Quadruped Robot Orchestrator（四足机器人编排器）

### 项目目标
构建一个通用的 Web 平台，让用户能够通过统一的界面连接和控制不同品牌的四足机器人（如宇树 Go2、小米 CyberDog 等），无需了解底层技术细节。

### 核心理念
**"一个平台，多种机器人"** - 用户只需要选择机器人类型，按照引导完成配置，即可控制机器人。

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                      Web 前端 (Vue.js)                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │ 机器人选择   │  │ 连接配置    │  │ 控制面板    │         │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ WebSocket
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    后端服务 (Python)                         │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              机器人适配器管理器                        │   │
│  │  ┌───────────┐ ┌───────────┐ ┌───────────┐         │   │
│  │  │ Unitree   │ │ Xiaomi    │ │ 其他品牌   │         │   │
│  │  │ Adapter   │ │ Adapter   │ │ Adapter   │         │   │
│  │  └───────────┘ └───────────┘ └───────────┘         │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
            ┌─────────────────┼─────────────────┐
            ▼                 ▼                 ▼
     ┌───────────┐     ┌───────────┐     ┌───────────┐
     │ Unitree   │     │ Xiaomi    │     │ 其他品牌   │
     │ Go2       │     │ CyberDog  │     │ 机器人     │
     └───────────┘     └───────────┘     └───────────┘
```

---

## 核心设计：适配器模式

### 统一接口定义

```python
from abc import ABC, abstractmethod

class RobotAdapter(ABC):
    """机器人适配器基类 - 所有品牌的机器人都需要实现这个接口"""
    
    @abstractmethod
    def get_name(self) -> str:
        """返回机器人品牌/型号名称"""
        pass
    
    @abstractmethod
    def get_supported_actions(self) -> list:
        """返回支持的动作列表"""
        pass
    
    @abstractmethod
    def connect(self, config: dict) -> bool:
        """连接机器人"""
        pass
    
    @abstractmethod
    def disconnect(self) -> bool:
        """断开连接"""
        pass
    
    @abstractmethod
    def execute_action(self, action: str, params: dict = None) -> tuple:
        """执行动作，返回 (成功标志, 错误信息)"""
        pass
    
    @abstractmethod
    def get_status(self) -> dict:
        """获取机器人状态"""
        pass
    
    @abstractmethod
    def get_config_schema(self) -> dict:
        """返回连接配置的 JSON Schema，前端根据此生成配置表单"""
        pass
```

### 宇树 Go2 适配器示例

```python
class UnitreeGo2Adapter(RobotAdapter):
    """宇树 Go2 机器人适配器"""
    
    def __init__(self):
        self.sport_client = None
        self.motion_switcher = None
        self.connected = False
    
    def get_name(self) -> str:
        return "Unitree Go2"
    
    def get_supported_actions(self) -> list:
        return [
            {"id": "standUp", "name": "站立", "icon": "🦮"},
            {"id": "standDown", "name": "趴下", "icon": "🐕"},
            {"id": "sit", "name": "坐下", "icon": "🐩"},
            {"id": "balanceStand", "name": "平衡站立", "icon": "⚖️"},
            {"id": "recoveryStand", "name": "恢复站立", "icon": "🔄"},
            {"id": "damp", "name": "阻尼模式", "icon": "🛑"},
        ]
    
    def get_config_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "network_interface": {
                    "type": "string",
                    "title": "网络接口",
                    "description": "可选，如 eth0",
                    "default": ""
                }
            },
            "required": []
        }
    
    def connect(self, config: dict) -> bool:
        # 使用 Unitree SDK 连接机器人
        # ... 实现代码 ...
        pass
    
    def execute_action(self, action: str, params: dict = None) -> tuple:
        if action == "standUp":
            ret = self.sport_client.StandUp()
            return (ret == 0, "" if ret == 0 else f"ret={ret}")
        # ... 其他动作 ...
```

### 小米 CyberDog 适配器示例

```python
class XiaomiCyberDogAdapter(RobotAdapter):
    """小米 CyberDog 机器人适配器"""
    
    def get_name(self) -> str:
        return "Xiaomi CyberDog"
    
    def get_supported_actions(self) -> list:
        return [
            {"id": "stand", "name": "站立", "icon": "🦮"},
            {"id": "sit", "name": "坐下", "icon": "🐩"},
            {"id": "shake_hand", "name": "握手", "icon": "🤝"},
            {"id": "dance", "name": "跳舞", "icon": "💃"},
            # CyberDog 特有的动作
        ]
    
    def get_config_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "robot_ip": {
                    "type": "string",
                    "title": "机器人 IP",
                    "description": "CyberDog 的 IP 地址",
                    "default": "192.168.55.1"
                },
                "port": {
                    "type": "integer",
                    "title": "端口",
                    "default": 8080
                }
            },
            "required": ["robot_ip"]
        }
    
    def connect(self, config: dict) -> bool:
        # 使用小米 SDK 或 API 连接机器人
        # ... 实现代码 ...
        pass
```

---

## 前端设计

### 用户流程

```
1. 选择机器人类型
   ┌─────────────────────────────────────┐
   │  请选择您的机器人类型：              │
   │  ┌─────────┐  ┌─────────┐          │
   │  │ Unitree │  │ Xiaomi  │          │
   │  │  Go2    │  │CyberDog │          │
   │  └─────────┘  └─────────┘          │
   │  ┌─────────┐  ┌─────────┐          │
   │  │  其他   │  │ 自定义  │          │
   │  │  品牌   │  │  添加   │          │
   │  └─────────┘  └─────────┘          │
   └─────────────────────────────────────┘
                    │
                    ▼
2. 配置连接参数（根据选择的机器人动态生成表单）
   ┌─────────────────────────────────────┐
   │  Unitree Go2 连接配置：              │
   │                                     │
   │  网络接口: [eth0        ] (可选)    │
   │                                     │
   │  [连接机器人]                        │
   └─────────────────────────────────────┘
                    │
                    ▼
3. 控制面板（根据机器人支持的动作动态生成按钮）
   ┌─────────────────────────────────────┐
   │  Unitree Go2 - 已连接               │
   │  ┌─────┐ ┌─────┐ ┌─────┐          │
   │  │站立 │ │趴下 │ │坐下 │          │
   │  └─────┘ └─────┘ └─────┘          │
   │  ┌─────┐ ┌─────┐ ┌─────┐          │
   │  │平衡 │ │恢复 │ │阻尼 │          │
   │  └─────┘ └─────┘ └─────┘          │
   └─────────────────────────────────────┘
```

### 前端 API 设计

```javascript
// 1. 获取支持的机器人列表
GET /api/robots
Response: [
    {
        "id": "unitree_go2",
        "name": "Unitree Go2",
        "icon": "🐕",
        "description": "宇树科技 Go2 四足机器人"
    },
    {
        "id": "xiaomi_cyberdog",
        "name": "Xiaomi CyberDog",
        "icon": "🤖",
        "description": "小米铁蛋机器狗"
    }
]

// 2. 获取机器人配置表单 Schema
GET /api/robots/{robot_id}/config-schema
Response: {
    "type": "object",
    "properties": {
        "network_interface": {
            "type": "string",
            "title": "网络接口",
            "description": "可选，如 eth0"
        }
    }
}

// 3. 获取机器人支持的动作
GET /api/robots/{robot_id}/actions
Response: [
    {"id": "standUp", "name": "站立", "icon": "🦮"},
    {"id": "standDown", "name": "趴下", "icon": "🐕"}
]

// 4. WebSocket 消息格式
// 连接机器人
{
    "action": "connect",
    "robot_type": "unitree_go2",
    "config": {"network_interface": "eth0"}
}

// 执行动作
{
    "action": "execute",
    "command": "standUp",
    "params": {}
}
```

---

## 插件系统设计

### 目录结构

```
quadruped-robot-orchestrator/
├── backend/
│   ├── core/
│   │   ├── adapter.py          # 适配器基类
│   │   ├── manager.py          # 适配器管理器
│   │   └── server.py           # WebSocket 服务器
│   ├── adapters/
│   │   ├── __init__.py
│   │   ├── unitree_go2.py      # 宇树 Go2 适配器
│   │   ├── xiaomi_cyberdog.py  # 小米 CyberDog 适配器
│   │   └── custom/             # 用户自定义适配器目录
│   └── main.py
├── frontend/
│   ├── index.html
│   ├── js/
│   │   ├── app.js
│   │   └── robot-selector.js
│   └── css/
│       └── style.css
├── plugins/                     # 插件目录
│   └── README.md               # 插件开发指南
└── docs/
    ├── user-guide.md           # 用户手册
    └── developer-guide.md      # 开发者手册
```

### 适配器自动发现

```python
# backend/core/manager.py
import importlib
import os

class AdapterManager:
    def __init__(self):
        self.adapters = {}
        self._discover_adapters()
    
    def _discover_adapters(self):
        """自动发现并加载所有适配器"""
        adapters_dir = "backend/adapters"
        for filename in os.listdir(adapters_dir):
            if filename.endswith(".py") and not filename.startswith("_"):
                module_name = filename[:-3]
                module = importlib.import_module(f"adapters.{module_name}")
                # 查找继承自 RobotAdapter 的类
                for name, obj in module.__dict__.items():
                    if isinstance(obj, type) and issubclass(obj, RobotAdapter):
                        adapter = obj()
                        self.adapters[adapter.get_id()] = adapter
    
    def get_available_robots(self):
        """获取所有可用的机器人类型"""
        return [
            {
                "id": adapter.get_id(),
                "name": adapter.get_name(),
                "icon": adapter.get_icon(),
                "description": adapter.get_description()
            }
            for adapter in self.adapters.values()
        ]
    
    def get_adapter(self, robot_id):
        """获取指定机器人的适配器"""
        return self.adapters.get(robot_id)
```

---

## 实现路线图

### 第一阶段：基础框架（当前）
- [x] 宇树 Go2 基本控制功能
- [x] WebSocket 通信
- [x] 基础前端界面
- [ ] 重构为适配器模式

### 第二阶段：多机器人支持
- [ ] 定义统一的适配器接口
- [ ] 重构宇树 Go2 为适配器
- [ ] 实现小米 CyberDog 适配器
- [ ] 前端支持机器人选择
- [ ] 动态生成配置表单

### 第三阶段：插件系统
- [ ] 实现适配器自动发现
- [ ] 编写插件开发文档
- [ ] 支持用户自定义适配器
- [ ] 适配器热加载

### 第四阶段：高级功能
- [ ] 动作序列编排
- [ ] 多机器人协同控制
- [ ] 动作录制与回放
- [ ] 远程控制（通过云服务）

---

## 小米 CyberDog 集成指南

### CyberDog SDK 信息

小米 CyberDog 使用 ROS2 (Robot Operating System 2) 作为底层通信框架。

**官方资源：**
- GitHub: https://github.com/MiRoboticsLab/cyberdog_ros2
- 文档: https://miroboticslab.github.io/blogs

**通信方式：**
- ROS2 Topics/Services
- gRPC API
- HTTP REST API（部分功能）

### CyberDog 适配器实现思路

```python
class XiaomiCyberDogAdapter(RobotAdapter):
    """
    小米 CyberDog 适配器
    
    通信方式选择：
    1. ROS2 - 需要安装 ROS2 环境，功能最完整
    2. gRPC - 需要 CyberDog 开启 gRPC 服务
    3. HTTP - 最简单，但功能有限
    """
    
    def __init__(self):
        self.connection_type = "grpc"  # 或 "ros2", "http"
        self.client = None
    
    def connect(self, config: dict) -> bool:
        robot_ip = config.get("robot_ip", "192.168.55.1")
        
        if self.connection_type == "grpc":
            # 使用 gRPC 连接
            import grpc
            channel = grpc.insecure_channel(f"{robot_ip}:50051")
            # ... 初始化 gRPC 客户端
        
        elif self.connection_type == "ros2":
            # 使用 ROS2 连接
            import rclpy
            rclpy.init()
            # ... 创建 ROS2 节点
        
        return True
    
    def execute_action(self, action: str, params: dict = None) -> tuple:
        if action == "stand":
            # 发送站立指令
            pass
        elif action == "sit":
            # 发送坐下指令
            pass
        elif action == "shake_hand":
            # CyberDog 特有动作
            pass
        return True, ""
```

### 用户添加新机器人的流程

```
用户操作流程：

1. 下载适配器文件
   - 从官方仓库或社区下载对应机器人的适配器
   - 例如: xiaomi_cyberdog_adapter.py

2. 安装依赖
   - 根据适配器要求安装必要的 SDK 或库
   - 例如: pip install cyberdog-sdk

3. 放置适配器文件
   - 将适配器文件放入 plugins/ 目录
   - 重启后端服务

4. 在 Web 界面选择新机器人
   - 刷新页面，新机器人类型会自动出现
   - 按照配置表单填写参数
   - 连接并控制
```

---

## 技术选型建议

### 后端
| 组件 | 推荐 | 备选 | 说明 |
|------|------|------|------|
| 语言 | Python 3.8+ | - | 大多数机器人 SDK 都有 Python 版本 |
| Web 框架 | FastAPI | Flask | 支持异步，性能好 |
| WebSocket | websockets | socket.io | 原生支持，轻量 |

### 前端
| 组件 | 推荐 | 备选 | 说明 |
|------|------|------|------|
| 框架 | Vue 3 | React | 轻量，易上手 |
| UI 库 | Element Plus | Vuetify | 组件丰富 |
| 表单生成 | vue-json-schema-form | - | 根据 JSON Schema 动态生成表单 |

### 通信
| 场景 | 协议 | 说明 |
|------|------|------|
| 前端-后端 | WebSocket | 实时双向通信 |
| 后端-机器人 | 取决于机器人 | DDS/ROS2/gRPC/HTTP |

---

## 安全考虑

1. **网络隔离**：机器人控制网络应与公网隔离
2. **认证授权**：添加用户登录和权限控制
3. **操作确认**：危险动作需要二次确认
4. **日志记录**：记录所有操作，便于审计
5. **紧急停止**：提供一键停止所有动作的功能

---

## 总结

本项目的核心是**适配器模式**，通过定义统一的接口，让不同品牌的机器人都能接入同一个平台。

**关键点：**
1. 统一的 `RobotAdapter` 接口
2. 动态配置表单（JSON Schema）
3. 插件式架构，支持扩展
4. 清晰的用户操作流程

**下一步行动：**
1. 先确保宇树 Go2 的控制功能稳定
2. 重构代码为适配器模式
3. 研究小米 CyberDog SDK，实现适配器
4. 完善前端，支持机器人选择和动态配置
