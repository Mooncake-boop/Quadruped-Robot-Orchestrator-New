#!/usr/bin/env python3
"""
Go2 Web Control - example_1.py
基于 example.py 的升级版本，保持原有稳定逻辑不变

功能说明：
- 后端运行在机器人内部（192.168.123.18）
- 前端通过网页连接后端 WebSocket
- 支持控制机器人执行各种动作

与 example.py 的区别：
- 无变化，完全保持原有逻辑
- 这是一个经过验证可以正常工作的版本

使用方法：
1. 将此文件传送到机器人内部：scp example_1.py unitree@192.168.123.18:~/
2. SSH 连接机器人：ssh unitree@192.168.123.18
3. 运行后端：/usr/bin/python3 example_1.py
4. 在浏览器打开 example_1_index.html
"""

import asyncio
import json
import logging
import hashlib
import base64
import time

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

# ============== Unitree SDK ==============
SDK_AVAILABLE = False
sport_client = None
motion_switcher = None

try:
    from unitree_sdk2py.core.channel import ChannelFactoryInitialize
    from unitree_sdk2py.go2.sport.sport_client import SportClient
    from unitree_sdk2py.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient
    SDK_AVAILABLE = True
    logger.info("SDK loaded OK")
except ImportError as e:
    logger.warning(f"SDK not found (simulation mode): {e}")
except Exception as e:
    logger.warning(f"SDK load error (simulation mode): {e}")

# ============== Robot Status ==============
robot_status = {"connected": False, "mode": "disconnected", "battery": 85, "motion_mode": "unknown"}

def init_robot():
    """初始化机器人连接（与 example.py 完全相同）"""
    global sport_client, motion_switcher, robot_status
    
    if not SDK_AVAILABLE:
        logger.info("[SIM] Connected")
        robot_status["connected"] = True
        robot_status["mode"] = "idle"
        return True
    
    try:
        # 初始化 DDS 通道
        ChannelFactoryInitialize(0)
        logger.info("Channel initialized")
        
        # 初始化运动模式切换客户端
        motion_switcher = MotionSwitcherClient()
        motion_switcher.SetTimeout(5.0)
        motion_switcher.Init()
        logger.info("MotionSwitcher initialized")
        
        # 检查当前模式
        code, mode_info = motion_switcher.CheckMode()
        if code == 0 and mode_info:
            robot_status["motion_mode"] = mode_info.get("name", "unknown")
            logger.info(f"Current motion mode: {robot_status['motion_mode']}")
        
        # 切换到 normal 模式
        logger.info("Switching to normal mode...")
        code, _ = motion_switcher.SelectMode("normal")
        if code != 0:
            logger.warning(f"SelectMode returned: {code}")
        time.sleep(1)
        
        # 初始化运动客户端
        sport_client = SportClient()
        sport_client.SetTimeout(10.0)
        sport_client.Init()
        logger.info("SportClient initialized")
        
        robot_status["connected"] = True
        robot_status["mode"] = "idle"
        robot_status["motion_mode"] = "normal"
        logger.info("Robot connected successfully")
        return True
        
    except Exception as e:
        logger.error(f"Connect failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def execute_action(action):
    """执行动作（与 example.py 完全相同）"""
    global robot_status
    
    if not robot_status["connected"]:
        return False, "Not connected"
    
    logger.info(f"Executing action: {action}")
    
    if not SDK_AVAILABLE:
        modes = {"standUp": "standing", "standDown": "lying", "sit": "sitting", 
                 "recoveryStand": "standing", "balanceStand": "balance", "damp": "damp"}
        robot_status["mode"] = modes.get(action, robot_status["mode"])
        return True, ""
    
    try:
        ret = 0
        if action == "standUp":
            ret = sport_client.StandUp()
            if ret == 0: robot_status["mode"] = "standing"
        elif action == "standDown":
            ret = sport_client.StandDown()
            if ret == 0: robot_status["mode"] = "lying"
        elif action == "sit":
            ret = sport_client.Sit()
            if ret == 0: robot_status["mode"] = "sitting"
        elif action == "balanceStand":
            ret = sport_client.BalanceStand()
            if ret == 0: robot_status["mode"] = "balance"
        elif action == "recoveryStand":
            ret = sport_client.RecoveryStand()
            if ret == 0: robot_status["mode"] = "standing"
        elif action == "damp":
            ret = sport_client.Damp()
            if ret == 0: robot_status["mode"] = "damp"
        elif action == "stopMove":
            ret = sport_client.StopMove()
        
        logger.info(f"Action {action} returned: {ret}")
        
        if ret == 0:
            return True, ""
        else:
            return False, f"ret={ret}"
            
    except Exception as e:
        logger.error(f"Action error: {e}")
        import traceback
        traceback.print_exc()
        return False, str(e)

def disconnect_robot():
    """断开连接（与 example.py 完全相同）"""
    global robot_status, motion_switcher
    
    if SDK_AVAILABLE and motion_switcher:
        try:
            motion_switcher.ReleaseMode()
            logger.info("Released motion mode")
        except:
            pass
    
    robot_status["connected"] = False
    robot_status["mode"] = "disconnected"


# ============== WebSocket Server ==============
class WS:
    def __init__(self, host='0.0.0.0', port=8080):
        self.host, self.port = host, port

    def decode(self, frame):
        if len(frame) < 6: return None
        try:
            plen = frame[1] & 127
            ms = 2 if plen < 126 else (4 if plen == 126 else 10)
            mask = frame[ms:ms+4]
            data = bytearray(frame[ms+4:ms+4+plen])
            for i in range(len(data)): data[i] ^= mask[i % 4]
            return data.decode('utf-8')
        except: return None

    def encode(self, data):
        msg = json.dumps(data).encode()
        frame = bytearray([0x81])
        if len(msg) < 126: frame.append(len(msg))
        else: frame.extend([126] + list(len(msg).to_bytes(2, 'big')))
        frame.extend(msg)
        return bytes(frame)

    async def send(self, w, data):
        try: w.write(self.encode(data)); await w.drain()
        except: pass

    async def handle_msg(self, w, msg):
        try:
            cmd = json.loads(msg)
            action = cmd.get("action", "")
            logger.info(f"CMD: {action}")
            success, error = False, ""
            
            if action == "connect":
                success = init_robot()
                if not success:
                    error = "Connection failed"
            elif action == "disconnect":
                disconnect_robot()
                success = True
            elif action in ["standUp", "standDown", "sit", "balanceStand", "recoveryStand", "damp", "stopMove"]:
                success, error = execute_action(action)
            else:
                success = True
                
            await self.send(w, {"type": "response", "action": action, "success": success, "error": error})
            await self.send(w, {"type": "status", "data": {**robot_status, "sdk_available": SDK_AVAILABLE}})
        except Exception as e:
            logger.error(f"Error: {e}")

    async def handle(self, r, w):
        addr = w.get_extra_info('peername')
        logger.info(f"New connection: {addr}")
        req = await r.read(4096)
        txt = req.decode('utf-8', errors='ignore')
        
        if 'Upgrade: websocket' not in txt:
            w.write(b"HTTP/1.1 200 OK\r\n\r\nGo2 Server OK")
            await w.drain(); w.close(); return
            
        key = None
        for line in txt.split('\r\n'):
            if line.startswith('Sec-WebSocket-Key:'): key = line.split(':')[1].strip(); break
        if not key: w.close(); return
        
        accept = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        w.write(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {accept}\r\n\r\n".encode())
        await w.drain()
        logger.info(f"WebSocket connected: {addr}")
        
        await self.send(w, {"type": "status", "data": {**robot_status, "sdk_available": SDK_AVAILABLE}})
        
        try:
            while True:
                frame = await r.read(1024)
                if not frame: break
                msg = self.decode(frame)
                if msg: await self.handle_msg(w, msg)
        except: pass
        finally: 
            logger.info(f"Disconnected: {addr}")
            w.close()

    async def run(self):
        srv = await asyncio.start_server(self.handle, self.host, self.port)
        logger.info(f"Server started: ws://{self.host}:{self.port}")
        async with srv: await srv.serve_forever()

if __name__ == "__main__":
    print("=" * 50)
    print("  Go2 Web Control Server (example_1)")
    print("=" * 50)
    print(f"SDK: {'OK' if SDK_AVAILABLE else 'SIMULATION'}")
    print(f"URL: ws://0.0.0.0:8080")
    print("=" * 50)
    print("\n使用说明：")
    print("1. 确保手机 App 已断开连接")
    print("2. 在浏览器打开 example_1_index.html")
    print("3. 点击'连接'按钮连接机器人")
    print("\nPress Ctrl+C to stop\n")
    asyncio.run(WS().run())
