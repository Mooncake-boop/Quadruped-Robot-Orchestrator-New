# 适配器安装指南

本指南介绍如何在四足机器人编排器中添加新的机器人支持。

---

## 用户操作流程

### 步骤 1：获取适配器文件

从以下渠道获取适配器 zip 文件：
- 机器人官方网站
- GitHub 社区
- 开发者提供

文件格式：`{机器人名称}_adapter.zip`

例如：`xiaomi_cyberdog_adapter.zip`

### 步骤 2：启动编排器

```bash
# 在机器人内部运行
cd /path/to/backend_python
/usr/bin/python3 orchestrator_server.py
```

### 步骤 3：打开控制面板

在浏览器中访问：
```
http://机器人IP:8000/orchestrator_index.html
```

### 步骤 4：添加机器人

1. 点击 **"➕ 添加机器人"** 卡片

2. 在弹出窗口中，点击选择文件或拖放 zip 文件

3. 点击 **"安装"** 按钮

4. 等待安装完成（通常几秒钟）

### 步骤 5：使用新机器人

1. 安装完成后，新机器人会出现在选择列表中

2. 点击选择新机器人

3. 填写连接配置（IP、端口等）

4. 点击 **"连接"**

5. 使用控制按钮操作机器人

---

## 适配器包结构

标准的适配器 zip 包应包含：

```
{robot_name}_adapter.zip
├── manifest.json      # 必需：适配器元信息
├── adapter.py         # 必需：适配器代码
├── requirements.txt   # 可选：Python 依赖
├── icon.png           # 可选：显示图标
└── README.md          # 可选：使用说明
```

### manifest.json 示例

```json
{
    "id": "xiaomi_cyberdog",
    "name": "Xiaomi CyberDog",
    "version": "1.0.0",
    "description": "小米铁蛋机器狗适配器",
    "author": "Community",
    "icon": "🤖",
    "entry": "adapter.py",
    "min_platform_version": "1.0.0"
}
```

---

## 常见问题

### Q: 安装失败怎么办？

A: 检查以下几点：
- zip 文件是否完整
- 是否包含 manifest.json
- adapter.py 是否有语法错误

### Q: 安装后看不到新机器人？

A: 尝试刷新页面，或重启后端服务。

### Q: 连接机器人失败？

A: 检查：
- 机器人是否开机
- IP 地址是否正确
- 网络是否连通

---

## 开发者：创建新适配器

参考 `adapters_example/xiaomi_cyberdog/` 目录中的示例。

### 基本步骤

1. 复制示例目录
2. 修改 `manifest.json`
3. 实现 `adapter.py` 中的方法
4. 添加必要的依赖到 `requirements.txt`
5. 打包为 zip 文件

### 必须实现的方法

```python
class YourRobotAdapter(RobotAdapter):
    def get_id(self) -> str: ...
    def get_name(self) -> str: ...
    def get_icon(self) -> str: ...
    def get_description(self) -> str: ...
    def get_config_schema(self) -> dict: ...
    def get_supported_actions(self) -> list: ...
    def connect(self, config: dict) -> bool: ...
    def disconnect(self) -> bool: ...
    def execute_action(self, action: str, params: dict) -> tuple: ...
    def get_status(self) -> dict: ...
```

---

## 文件位置

| 文件 | 位置 |
|------|------|
| 后端服务 | `backend_python/orchestrator_server.py` |
| 前端页面 | `frontend/orchestrator_index.html` |
| 插件目录 | `backend_python/plugins/` |
| 适配器示例 | `backend_python/adapters_example/` |
