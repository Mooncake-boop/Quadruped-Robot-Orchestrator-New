# Unitree Go2 Web 控制系统

## 项目概述

本项目旨在开发一个基于 Web 的控制界面，用于远程控制宇树科技 Unitree Go2 四足机器人。用户可以通过浏览器连接机器人，实时查看机器人状态和视频画面，并发送各种动作指令。

---

## 系统架构

```
┌─────────────────┐     HTTP/WebSocket     ┌─────────────────┐      DDS       ┌─────────────────┐
│   Web 前端      │ ◄──────────────────────► │   后端服务器    │ ◄─────────────► │   Go2 机器人    │
│   (浏览器)      │                          │   (C++/Python)  │                │                 │
└─────────────────┘                          └─────────────────┘                └─────────────────┘
```

- **Web 前端**: 用户交互界面，显示控制按钮、状态信息、视频流
- **后端服务器**: 桥接 Web 请求与机器人 SDK，处理 WebSocket 通信
- **Go2 机器人**: 通过 DDS 协议与后端通信

---

## 开发流程

### 第一阶段：环境准备与需求确认

#### 1.1 需要您提供的信息

| 项目 | 说明 |
|------|------|
| **网络环境** | Go2 机器人的 IP 地址，以及开发机与机器人是否在同一局域网 |
| **开发平台** | 后端服务器运行的操作系统 (Linux/Windows/Mac) |
| **技术偏好** | 后端语言偏好 (推荐 C++ 或 Python) |
| **功能需求** | 需要支持哪些动作？(见下方动作列表) |
| **视频需求** | 是否需要实时视频流显示？ |
| **安全需求** | 是否需要用户认证/权限控制？ |

#### 1.2 Go2 SDK 支持的动作列表

根据 SDK 分析，可支持以下动作：

**基础动作**
- `Damp` - 阻尼模式
- `BalanceStand` - 平衡站立
- `StopMove` - 停止移动
- `StandUp` - 站起
- `StandDown` - 趴下
- `RecoveryStand` - 恢复站立
- `Sit` - 坐下
- `RiseSit` - 从坐姿起身

**运动控制**
- `Move(vx, vy, vyaw)` - 移动控制 (前后、左右、旋转)
- `Euler(roll, pitch, yaw)` - 姿态控制
- `SpeedLevel(level)` - 速度等级设置

**特殊动作**
- `Hello` - 打招呼
- `Stretch` - 伸展
- `Dance1` / `Dance2` - 跳舞
- `Heart` - 比心
- `FrontFlip` - 前空翻
- `BackFlip` - 后空翻
- `LeftFlip` - 左空翻
- `FrontJump` - 前跳
- `FrontPounce` - 前扑
- `HandStand` - 倒立
- `Scrape` - 刨地

**步态模式**
- `StaticWalk` - 静态行走
- `TrotRun` - 小跑
- `EconomicGait` - 经济步态
- `FreeWalk` - 自由行走
- `ClassicWalk` - 经典行走
- `WalkUpright` - 直立行走
- `CrossStep` - 交叉步

---

### 第二阶段：后端开发

#### 2.1 技术选型

**方案 A: C++ 后端 (推荐)**
- 直接使用 Unitree SDK
- 性能最优，延迟最低
- 使用 Crow/Drogon 等 C++ Web 框架

**方案 B: Python 后端**
- 需要 Python 绑定或通过子进程调用 C++ 程序
- 开发速度快，使用 FastAPI/Flask
- 可能有额外延迟

#### 2.2 后端功能模块

```
后端服务器
├── WebSocket 服务 (实时通信)
│   ├── 接收前端控制指令
│   ├── 推送机器人状态
│   └── 推送视频流
├── REST API (配置管理)
│   ├── 连接/断开机器人
│   ├── 获取机器人信息
│   └── 系统配置
└── SDK 封装层
    ├── SportClient (运动控制)
    ├── RobotStateClient (状态查询)
    └── VideoClient (视频获取)
```

---

### 第三阶段：前端开发

#### 3.1 技术选型

- **框架**: Vue 3 / React (推荐 Vue 3)
- **UI 库**: Element Plus / Ant Design
- **通信**: WebSocket + Axios
- **视频**: HTML5 Video / Canvas

#### 3.2 前端功能模块

```
Web 前端
├── 连接管理
│   ├── 输入机器人 IP
│   ├── 连接状态显示
│   └── 断开连接
├── 控制面板
│   ├── 方向控制 (虚拟摇杆/方向键)
│   ├── 动作按钮 (站立、趴下、跳舞等)
│   ├── 速度调节
│   └── 紧急停止
├── 状态显示
│   ├── 电池电量
│   ├── 当前姿态
│   ├── 运动状态
│   └── 错误信息
└── 视频窗口
    └── 实时画面显示
```

---

### 第四阶段：集成测试

1. 后端与 SDK 通信测试
2. 前后端 WebSocket 通信测试
3. 各动作指令功能测试
4. 视频流传输测试
5. 异常处理与恢复测试

---

## 项目文件结构 (预计)

```
go2_web_control/
├── README.md                 # 本文档
├── backend/                  # 后端代码
│   ├── CMakeLists.txt       # C++ 构建配置
│   ├── src/
│   │   ├── main.cpp         # 入口
│   │   ├── websocket_server.cpp
│   │   ├── robot_controller.cpp
│   │   └── video_streamer.cpp
│   └── include/
├── frontend/                 # 前端代码
│   ├── package.json
│   ├── src/
│   │   ├── App.vue
│   │   ├── components/
│   │   │   ├── ControlPanel.vue
│   │   │   ├── StatusDisplay.vue
│   │   │   ├── VideoPlayer.vue
│   │   │   └── Joystick.vue
│   │   └── utils/
│   │       └── websocket.js
│   └── public/
└── docs/                     # 文档
    └── API.md
```

---

## 开发前需要确认的问题

请回答以下问题，以便我为您定制开发方案：

### 必答问题

1. **机器人网络配置**
   - Go2 机器人的 IP 地址是什么？
   - 开发机器与机器人如何连接？(WiFi/以太网)

2. **开发环境**
   - 后端服务器运行在什么系统上？(Linux/Windows/Mac)
   - 是否已安装 Unitree SDK 的编译环境？(CMake, GCC 等)

3. **功能范围**
   - 需要支持上述哪些动作？(全部/部分)
   - 是否需要视频流功能？
   - 是否需要移动端适配？

### 可选问题

4. **技术偏好**
   - 后端语言偏好？(C++/Python)
   - 前端框架偏好？(Vue/React/原生)

5. **安全需求**
   - 是否需要登录认证？
   - 是否需要操作日志记录？

6. **其他需求**
   - 是否需要多机器人支持？
   - 是否需要路径规划/自动导航功能？

---

## 下一步

请回答上述问题后，我将：

1. 确定最终技术方案
2. 创建项目基础结构
3. 开始编写后端代码
4. 开始编写前端代码
5. 进行集成测试

---

## 参考资料

- Unitree Go2 SDK 文档
- DDS (Data Distribution Service) 协议
- WebSocket 协议规范
