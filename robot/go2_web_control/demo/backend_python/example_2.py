#!/usr/bin/env python3
"""
Go2 Web Control - example_2.py
基于 example_1.py，支持在虚拟机/外部电脑上运行

功能说明：
- 后端运行在虚拟机或外部电脑（如 192.168.123.100）
- 通过 DDS 网络与机器人（192.168.123.161）通信
- 前端可以配置服务器IP

与 example_1.py 的区别：
- 可以指定网络接口进行 DDS 通信
- 支持命令行参数指定网络接口

使用方法：
1. 确保虚拟机与机器人在同一网段（192.168.123.x）
2. 运行后端：python3 example_2.py [网络接口名，如 eth0]
3. 在浏览器打开 example_2_index.html
4. 输入虚拟机IP，连接服务器，然后连接机器人

网络要求：
- 虚拟机使用桥接网络模式
- 虚拟机IP在 192.168.123.x 网段
- 能 ping 通机器人 192.168.123.161
"""

import asyncio
import json
import logging
import hashlib
import base64
import time
import sys

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

# ============== Unitree SDK ==============
SDK_AVAILABLE = False
sport_client = None
motion_switcher = None
channel_initialized = False  # 防止重复初始化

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

# 网络接口（可通过命令行参数指定）
network_interface = None

def init_channel():
    """初始化 DDS 通道（只执行一次）"""
    global channel_initialized
    
    if channel_initialized:
        logger.info("Channel already initialized")
        return True
    
    if not SDK_AVAILABLE:
        channel_initialized = True
        return True
    
    try:
        # 根据是否指定网络接口来初始化
        if network_interface:
            logger.info(f"Initializing channel with interface: {network_interface}")
            ChannelFactoryInitialize(0, network_interface)
        else:
            logger.info("Initializing channel with default interface")
            ChannelFactoryInitialize(0)
        
        channel_initialized = True
        logger.info("Channel initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Channel init failed: {e}")
        return False

def init_robot():
    """初始化机器人连接"""
    global sport_client, motion_switcher, robot_status
    
    if not SDK_AVAILABLE:
        logger.info("[SIM] Connected")
        robot_status["connected"] = True
        robot_status["mode"] = "idle"
        return True
    
    # 确保通道已初始化
    if not init_channel():
        return False
    
    try:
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
    """执行动作"""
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
        
        # 等待动作完成
        time.sleep(1)
        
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
    """断开连接"""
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
                    error = "Connection failed - check network and robot status"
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
            w.write(b"HTTP/1.1 200 OK\r\n\r\nGo2 Server OK - example_2")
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
    print("=" * 60)
    print("  Go2 Web Control Server (example_2)")
    print("  运行在虚拟机/外部电脑上")
    print("=" * 60)
    
    # 解析命令行参数
    if len(sys.argv) > 1:
        network_interface = sys.argv[1]
        print(f"网络接口: {network_interface}")
    else:
        print("网络接口: 默认（自动选择）")
        print("提示: 可以指定网络接口，如: python3 example_2.py eth0")
    
    print(f"SDK: {'OK' if SDK_AVAILABLE else 'SIMULATION'}")
    print(f"URL: ws://0.0.0.0:8080")
    print("=" * 60)
    print("\n使用说明：")
    print("1. 确保虚拟机与机器人在同一网段 (192.168.123.x)")
    print("2. 确保能 ping 通机器人: ping 192.168.123.161")
    print("3. 确保手机 App 已断开连接")
    print("4. 在浏览器打开 example_2_index.html")
    print("5. 输入本机IP（虚拟机IP），连接服务器")
    print("6. 点击'连接机器人'按钮")
    print("\n常见问题：")
    print("- ret=3102: 机器人不在 normal 模式，需要先用 App 操作一下")
    print("- 连接失败: 检查网络配置，确保桥接模式正确")
    print("- Segmentation fault: SDK/DDS 通信问题，尝试重启机器人")
    print("\nPress Ctrl+C to stop\n")
    
    asyncio.run(WS().run())
