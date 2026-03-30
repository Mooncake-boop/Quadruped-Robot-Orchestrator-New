# 四足机器人编排器 - 开发日志

> 本文档记录了项目开发过程中的所有重要讨论、决策和进展。

---

## 项目概述

**项目名称：** Quadruped Robot Orchestrator（四足机器人编排器）

**项目目标：** 构建一个通用的 Web 平台，让用户能够通过统一的界面连接和控制不同品牌的四足机器人（如宇树 Go2、小米 CyberDog 等），无需了解底层技术细节。

**GitHub 仓库：** https://github.com/Mooncake-boop/Quadruped-Robot-Orchestrator.git

**开发环境：**
- 机器人：Unitree Go2 Edu 版本
- 机器人 IP：192.168.123.161
- 机器人内部系统 IP：192.168.123.18
- SSH 登录：`ssh unitree@192.168.123.18`（密码：123）
- 机器人内 Python：`/usr/bin/python3`（不能用 conda）

---

## 开发历程

### 阶段 1：项目上传 GitHub ✅

将项目成功上传到 GitHub 仓库。

### 阶段 2：动态 IP 连接 ✅

**问题：** 原始代码使用硬编码的 IP 地址连接机器人。

**解决方案：** 修改前端和后端，支持用户输入任意 IP 地址连接机器人。

**修改的文件：**
- `robot/go2_web_control/demo/frontend/index.html`
- `robot/go2_web_control/demo/backend_python/main.py`

### 阶段 3：外部运行后端尝试 ❌ (已放弃)

**目标：** 让后端在 WSL2 或 VMware 虚拟机上运行，而不是在机器人内部运行。

**尝试的方案：**

1. **WSL2 方案**
   - 安装 Unitree SDK
   - 配置 DDS 通信
   - 结果：`Segmentation fault (core dumped)` 崩溃

2. **VMware 方案**
   - 安装 Ubuntu 虚拟机
   - 配置桥接网络
   - 结果：同样出现段错误

**问题分析：**
- 即使运行官方 SDK 示例代码也会崩溃
- 任何调用 `SportClient` 方法的代码都会导致段错误
- 问题出在 SDK/DDS 通信层，不是代码问题

**结论：** 暂时放弃外部运行方案，后端仍在机器人内部运行。原始 `example.py` 在机器人内部运行是正常的。

**相关文档：**
- `robot/go2_web_control/demo/WSL2_SDK_INSTALL_GUIDE.md`
- `robot/go2_web_control/demo/WSL2_SDK_ERROR_REPORT.md`

### 阶段 4：代码整理 ✅

创建了组织良好的示例文件：

| 文件 | 用途 |
|------|------|
| `example.py` | 原始代码，添加详细中文注释 |
| `example_1.py` | 清理版，用于机器人内部运行 |
| `example_1_index.html` | example_1 对应的前端 |
| `example_2.py` | 外部运行版本（待 SDK 问题解决后使用） |
| `example_2_index.html` | example_2 对应的前端 |

### 阶段 5：项目设计文档 ✅

创建了完整的项目设计文档 `PROJECT_DESIGN.md`，包含：
- 适配器模式架构设计
- 统一的 `RobotAdapter` 接口定义
- 宇树 Go2 适配器示例
- 小米 CyberDog 适配器示例
- 前端设计和 API 设计
- 插件系统设计
- 实现路线图

### 阶段 6：部署模式讨论 ✅

讨论了两种部署模式：

**云服务模式：**
- 后端部署在云服务器
- 用户通过互联网访问
- 优点：无需本地安装
- 缺点：需要机器人能连接互联网，延迟较高

**本地模式（推荐）：**
- 后端运行在用户电脑或机器人内部
- 通过局域网通信
- 优点：低延迟，无需互联网
- 缺点：需要本地安装

**结论：** 对于毕业设计项目，推荐使用本地模式。

### 阶段 7：一键安装包设计 ✅

为零基础用户设计了一键安装解决方案。

**核心理念：**
- 零配置：用户无需了解技术细节
- 全自动：安装、配置、启动全部自动完成
- 静默运行：后端在后台运行，用户无感知

**技术方案：**
- 启动器：Python + PyInstaller 打包为 exe
- 后端：Python + FastAPI
- 前端：HTML + Vue.js
- 安装包：Inno Setup

**创建的文档：**
- `ONE_CLICK_INSTALLER_DESIGN.md` - 技术设计文档
- `USER_MANUAL.md` - 用户使用手册

---

## 关键技术决策

### 1. 适配器模式

采用适配器模式支持多品牌机器人：

```python
class RobotAdapter(ABC):
    @abstractmethod
    def connect(self, config: dict) -> bool: pass
    
    @abstractmethod
    def execute_action(self, action: str, params: dict) -> tuple: pass
    
    @abstractmethod
    def get_supported_actions(self) -> list: pass
```

每个机器人品牌实现自己的适配器，前端通过统一接口控制。

### 2. 动态配置表单

使用 JSON Schema 定义配置表单，前端根据 Schema 动态生成：

```python
def get_config_schema(self) -> dict:
    return {
        "type": "object",
        "properties": {
            "network_interface": {
                "type": "string",
                "title": "网络接口"
            }
        }
    }
```

### 3. WebSocket 通信

前端和后端使用 WebSocket 实时通信，支持：
- 连接/断开机器人
- 执行动作
- 状态更新

---

## 遇到的问题与解决方案

### 问题 1：SDK 段错误

**现象：** 在 WSL2/VMware 中运行任何使用 `SportClient` 的代码都会崩溃。

**错误信息：**
```
Segmentation fault (core dumped)
```

**尝试的解决方案：**
- 重新编译 SDK
- 配置 DDS 环境变量
- 使用不同的网络接口
- 简化代码到最小示例

**结论：** 问题在 SDK/DDS 层，暂时无法解决。后端在机器人内部运行是可行的。

### 问题 2：前端修改导致功能异常

**现象：** 修改后的前端无法正常控制机器人。

**原因：** 前端 JavaScript 代码与后端 API 不匹配。

**解决方案：** 保留原始 `example.py` 和对应前端，创建新文件进行修改。

---

## 项目文件清单

### 文档文件

| 文件 | 说明 |
|------|------|
| `PROJECT_DESIGN.md` | 项目整体设计文档 |
| `ONE_CLICK_INSTALLER_DESIGN.md` | 一键安装包技术设计 |
| `USER_MANUAL.md` | 用户使用手册 |
| `DEVELOPMENT_LOG.md` | 开发日志（本文档） |

### 后端文件

| 文件 | 说明 |
|------|------|
| `robot/go2_web_control/demo/backend_python/example.py` | 原始代码（带详细注释） |
| `robot/go2_web_control/demo/backend_python/example_1.py` | 机器人内部运行版本 |
| `robot/go2_web_control/demo/backend_python/example_2.py` | 外部运行版本 |
| `robot/go2_web_control/demo/backend_python/main.py` | 动态 IP 版本 |
| `robot/go2_web_control/demo/backend_python/simple_server.py` | 简化服务器（调试用） |

### 前端文件

| 文件 | 说明 |
|------|------|
| `robot/go2_web_control/demo/frontend/index.html` | 主前端页面 |
| `robot/go2_web_control/demo/frontend/example_1_index.html` | example_1 对应前端 |
| `robot/go2_web_control/demo/frontend/example_2_index.html` | example_2 对应前端 |

### 安装指南

| 文件 | 说明 |
|------|------|
| `robot/go2_web_control/demo/INSTALL_GUIDE.md` | 通用安装指南 |
| `robot/go2_web_control/demo/WSL2_SDK_INSTALL_GUIDE.md` | WSL2 SDK 安装指南 |
| `robot/go2_web_control/demo/WSL2_SDK_ERROR_REPORT.md` | WSL2 错误报告 |

---

## 后续开发计划

### 短期目标（毕业设计）

1. **确保基础功能稳定**
   - 验证 `example_1.py` 在机器人内部正常运行
   - 完善前端界面

2. **重构为适配器模式**
   - 创建 `RobotAdapter` 基类
   - 将 Go2 控制代码封装为适配器

3. **完善文档**
   - 补充开题报告内容
   - 准备答辩材料

### 中期目标

1. **添加更多机器人支持**
   - 研究小米 CyberDog SDK
   - 实现 CyberDog 适配器

2. **实现一键安装包**
   - 按照设计文档实现启动器
   - 打包为 Windows 安装程序

3. **适配器商店**
   - 实现适配器在线下载
   - 支持用户自定义适配器

### 长期目标

1. **多机器人协同控制**
2. **动作序列编排**
3. **远程控制（云服务模式）**
4. **移动端支持**

---

## 重要命令备忘

### 连接机器人

```bash
# SSH 登录机器人
ssh unitree@192.168.123.18
# 密码: 123

# 运行后端
cd /path/to/backend
/usr/bin/python3 example_1.py
```

### 本地开发

```bash
# 启动前端（在电脑上）
# 直接用浏览器打开 example_1_index.html
# 或使用 Python 简单服务器
python -m http.server 8000
```

---

## 联系方式

如有问题，可以：
1. 查看项目 GitHub Issues
2. 参考相关文档
3. 重新阅读本开发日志

---

**文档版本：** 1.0  
**最后更新：** 2026年1月10日
