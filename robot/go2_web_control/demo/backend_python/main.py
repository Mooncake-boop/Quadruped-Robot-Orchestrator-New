"""
Go2 Web Control Demo - Python Backend
使用 FastAPI + WebSocket + Unitree SDK2 Python
"""

import asyncio
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============== Unitree SDK 导入 ==============
# 首次运行时如果 SDK 未安装，使用模拟模式
SDK_AVAILABLE = False
ChannelFactory = None
SportClient = None

try:
    from unitree_sdk2py.core.channel import ChannelFactory, ChannelFactortyInitialize
    from unitree_sdk2py.go2.sport.sport_client import SportClient
    SDK_AVAILABLE = True
    logger.info("Unitree SDK 加载成功")
except ImportError as e:
    logger.warning(f"Unitree SDK 未安装，使用模拟模式: {e}")

# ============== FastAPI 应用 ==============
app = FastAPI(title="Go2 Web Control Demo")

# CORS 配置 (允许前端跨域访问)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============== 机器人控制器 ==============
class RobotController:
    def __init__(self):
        self.connected = False
        self.robot_ip = ""
        self.mode = "disconnected"
        self.battery = 0
        self.sport_client = None
        self.last_error = ""
        self.channel_initialized = False
    
    async def connect(self, ip: str) -> bool:
        """连接机器人"""
        if not ip:
            self.last_error = "请提供机器人 IP 地址"
            return False
        
        # 如果已连接到其他机器人，先断开
        if self.connected and self.robot_ip != ip:
            logger.info(f"切换机器人: {self.robot_ip} -> {ip}")
            self.disconnect()
        
        self.robot_ip = ip
        logger.info(f"正在连接机器人: {ip}")
        
        if not SDK_AVAILABLE:
            # 模拟模式
            await asyncio.sleep(0.5)
            self.connected = True
            self.mode = "idle"
            self.battery = 85
            logger.info(f"[模拟] 连接成功: {ip}")
            return True
        
        try:
            # 真实 SDK 连接 - 远程模式
            # 使用 DDS 域 ID 0，通过网络连接机器人
            if not self.channel_initialized:
                # 不指定网络接口，让 SDK 自动发现
                ChannelFactortyInitialize(0)
                self.channel_initialized = True
                logger.info("DDS 通道初始化完成")
            
            self.sport_client = SportClient()
            self.sport_client.SetTimeout(10.0)
            self.sport_client.Init()
            
            self.connected = True
            self.mode = "idle"
            self.battery = 85
            logger.info(f"SDK 连接成功: {ip}")
            return True
        except Exception as e:
            self.last_error = str(e)
            logger.error(f"连接失败: {e}")
            return False
    
    def disconnect(self):
        """断开连接"""
        logger.info(f"断开连接: {self.robot_ip}")
        self.connected = False
        self.mode = "disconnected"
        self.robot_ip = ""
        self.sport_client = None
    
    async def stand_up(self) -> bool:
        """站立"""
        if not self.connected:
            self.last_error = "未连接"
            return False
        
        logger.info("执行: 站立")
        
        if not SDK_AVAILABLE:
            await asyncio.sleep(0.2)
            self.mode = "standing"
            return True
        
        try:
            ret = self.sport_client.StandUp()
            if ret == 0:
                self.mode = "standing"
                return True
            else:
                self.last_error = f"StandUp 返回错误码: {ret}"
                return False
        except Exception as e:
            self.last_error = str(e)
            return False
    
    async def stand_down(self) -> bool:
        """趴下"""
        if not self.connected:
            self.last_error = "未连接"
            return False
        
        logger.info("执行: 趴下")
        
        if not SDK_AVAILABLE:
            await asyncio.sleep(0.2)
            self.mode = "lying"
            return True
        
        try:
            ret = self.sport_client.StandDown()
            if ret == 0:
                self.mode = "lying"
                return True
            else:
                self.last_error = f"StandDown 返回错误码: {ret}"
                return False
        except Exception as e:
            self.last_error = str(e)
            return False
    
    async def sit(self) -> bool:
        """坐下"""
        if not self.connected:
            return False
        
        logger.info("执行: 坐下")
        
        if not SDK_AVAILABLE:
            await asyncio.sleep(0.2)
            self.mode = "sitting"
            return True
        
        try:
            ret = self.sport_client.Sit()
            self.mode = "sitting" if ret == 0 else self.mode
            return ret == 0
        except Exception as e:
            self.last_error = str(e)
            return False
    
    async def balance_stand(self) -> bool:
        """平衡站立"""
        if not self.connected:
            return False
        
        logger.info("执行: 平衡站立")
        
        if not SDK_AVAILABLE:
            await asyncio.sleep(0.2)
            self.mode = "balance_standing"
            return True
        
        try:
            ret = self.sport_client.BalanceStand()
            self.mode = "balance_standing" if ret == 0 else self.mode
            return ret == 0
        except Exception as e:
            self.last_error = str(e)
            return False
    
    async def recovery_stand(self) -> bool:
        """恢复站立"""
        if not self.connected:
            return False
        
        logger.info("执行: 恢复站立")
        
        if not SDK_AVAILABLE:
            await asyncio.sleep(0.2)
            self.mode = "standing"
            return True
        
        try:
            ret = self.sport_client.RecoveryStand()
            self.mode = "standing" if ret == 0 else self.mode
            return ret == 0
        except Exception as e:
            self.last_error = str(e)
            return False
    
    def get_status(self) -> dict:
        """获取状态"""
        return {
            "connected": self.connected,
            "mode": self.mode,
            "battery": self.battery,
            "ip": self.robot_ip,
            "sdk_available": SDK_AVAILABLE,
            "error": self.last_error
        }

# 全局机器人控制器实例
robot = RobotController()

# ============== WebSocket 连接管理 ==============
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket 连接, 当前连接数: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        logger.info(f"WebSocket 断开, 当前连接数: {len(self.active_connections)}")
    
    async def broadcast(self, message: dict):
        """广播消息给所有连接"""
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

# ============== WebSocket 端点 ==============
@app.websocket("/ws/robot")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    
    # 发送当前状态
    await websocket.send_json({
        "type": "status",
        "data": robot.get_status()
    })
    
    try:
        while True:
            data = await websocket.receive_text()
            cmd = json.loads(data)
            action = cmd.get("action", "")
            
            logger.info(f"收到指令: {action}")
            
            success = False
            
            if action == "connect":
                ip = cmd.get("ip", "192.168.123.161")
                success = await robot.connect(ip)
            elif action == "disconnect":
                robot.disconnect()
                success = True
            elif action == "standUp":
                success = await robot.stand_up()
            elif action == "standDown":
                success = await robot.stand_down()
            elif action == "sit":
                success = await robot.sit()
            elif action == "balanceStand":
                success = await robot.balance_stand()
            elif action == "recoveryStand":
                success = await robot.recovery_stand()
            elif action == "getStatus":
                pass  # 只返回状态
            else:
                logger.warning(f"未知指令: {action}")
            
            # 发送响应
            await websocket.send_json({
                "type": "response",
                "action": action,
                "success": success,
                "error": robot.last_error if not success else ""
            })
            
            # 广播状态更新
            await manager.broadcast({
                "type": "status",
                "data": robot.get_status()
            })
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# ============== REST API 端点 ==============
class ConnectRequest(BaseModel):
    ip: str

class ActionRequest(BaseModel):
    action: str

@app.get("/api/status")
async def get_status():
    """获取机器人状态"""
    return robot.get_status()

@app.post("/api/connect")
async def connect_robot(req: ConnectRequest):
    """连接机器人"""
    success = await robot.connect(req.ip)
    return {"success": success, "error": robot.last_error}

@app.post("/api/disconnect")
async def disconnect_robot():
    """断开连接"""
    robot.disconnect()
    return {"success": True}

@app.post("/api/action")
async def execute_action(req: ActionRequest):
    """执行动作"""
    action = req.action
    success = False
    
    if action == "standUp":
        success = await robot.stand_up()
    elif action == "standDown":
        success = await robot.stand_down()
    elif action == "sit":
        success = await robot.sit()
    elif action == "balanceStand":
        success = await robot.balance_stand()
    elif action == "recoveryStand":
        success = await robot.recovery_stand()
    else:
        return {"success": False, "error": f"未知动作: {action}"}
    
    return {"success": success, "action": action, "error": robot.last_error}

# ============== 启动入口 ==============
if __name__ == "__main__":
    import uvicorn
    print("=" * 50)
    print("  Go2 Web Control Demo Server")
    print("=" * 50)
    print(f"SDK 状态: {'已加载' if SDK_AVAILABLE else '模拟模式'}")
    print("服务地址: http://0.0.0.0:8080")
    print("WebSocket: ws://localhost:8080/ws/robot")
    print("=" * 50)
    
    uvicorn.run(app, host="0.0.0.0", port=8080)
