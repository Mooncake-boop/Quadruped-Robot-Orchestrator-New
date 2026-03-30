#!/usr/bin/env python3
"""
Go2 Web Control - 完整版服务器
基于官方 SDK 示例，支持运动模式切换

这个文件实现了一个 WebSocket 服务器，用于通过网页控制 Unitree Go2 机器人。
主要功能：
1. 连接/断开机器人
2. 控制机器人执行各种动作（站立、趴下、坐下等）
3. 通过 WebSocket 与前端网页通信
"""

# ============== 导入必要的库 ==============
import asyncio      # 异步IO库，用于实现异步WebSocket服务器
import json         # JSON解析库，用于处理WebSocket消息
import logging      # 日志库，用于记录运行信息
import hashlib      # 哈希库，用于WebSocket握手
import base64       # Base64编码库，用于WebSocket握手
import time         # 时间库，用于延时等待

# 配置日志格式：时间戳 - 消息内容
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)  # 获取当前模块的日志记录器

# ============== Unitree SDK 导入 ==============
SDK_AVAILABLE = False    # 标记SDK是否可用
sport_client = None      # 运动控制客户端实例
motion_switcher = None   # 运动模式切换客户端实例

# 尝试导入 Unitree SDK，如果失败则进入模拟模式
try:
    # ChannelFactoryInitialize: 初始化DDS通信通道的函数
    from unitree_sdk2py.core.channel import ChannelFactoryInitialize
    # SportClient: 运动控制客户端，用于发送运动指令（站立、趴下等）
    from unitree_sdk2py.go2.sport.sport_client import SportClient
    # MotionSwitcherClient: 运动模式切换客户端，用于切换机器人的控制模式
    from unitree_sdk2py.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient
    SDK_AVAILABLE = True  # SDK导入成功
    logger.info("SDK loaded OK")
except ImportError as e:
    # SDK未安装，进入模拟模式（不会真正控制机器人）
    logger.warning(f"SDK not found (simulation mode): {e}")
except Exception as e:
    # SDK加载出错
    logger.warning(f"SDK load error (simulation mode): {e}")

# ============== 机器人状态 ==============
# 存储机器人当前状态的字典
robot_status = {
    "connected": False,        # 是否已连接
    "mode": "disconnected",    # 当前模式（disconnected/idle/standing/lying等）
    "battery": 85,             # 电池电量（模拟值）
    "motion_mode": "unknown"   # 运动模式（normal/ai等）
}

def init_robot():
    """
    初始化机器人连接
    
    这个函数执行以下步骤：
    1. 初始化DDS通信通道
    2. 初始化运动模式切换客户端
    3. 切换到normal模式（允许SDK控制）
    4. 初始化运动控制客户端
    
    返回值：
        bool: 连接成功返回True，失败返回False
    """
    global sport_client, motion_switcher, robot_status
    
    # 如果SDK不可用，进入模拟模式
    if not SDK_AVAILABLE:
        logger.info("[SIM] Connected")
        robot_status["connected"] = True
        robot_status["mode"] = "idle"
        return True
    
    try:
        # 步骤1: 初始化DDS通信通道
        # 参数0表示使用默认的DDS域ID
        # DDS (Data Distribution Service) 是一种实时数据分发中间件
        ChannelFactoryInitialize(0)
        logger.info("Channel initialized")
        
        # 步骤2: 初始化运动模式切换客户端
        # MotionSwitcherClient用于在不同运动模式之间切换
        motion_switcher = MotionSwitcherClient()
        motion_switcher.SetTimeout(5.0)  # 设置超时时间为5秒
        motion_switcher.Init()           # 初始化客户端
        logger.info("MotionSwitcher initialized")
        
        # 步骤3: 检查当前运动模式
        # CheckMode()返回(错误码, 模式信息)
        code, mode_info = motion_switcher.CheckMode()
        if code == 0 and mode_info:  # code=0表示成功
            robot_status["motion_mode"] = mode_info.get("name", "unknown")
            logger.info(f"Current motion mode: {robot_status['motion_mode']}")
        
        # 步骤4: 切换到normal模式
        # normal模式允许SDK发送运动控制指令
        # 其他模式如"ai"模式下，机器人由AI控制，不接受SDK指令
        logger.info("Switching to normal mode...")
        code, _ = motion_switcher.SelectMode("normal")
        if code != 0:
            logger.warning(f"SelectMode returned: {code}")
        time.sleep(1)  # 等待1秒，让模式切换完成
        
        # 步骤5: 初始化运动控制客户端
        # SportClient用于发送具体的运动指令
        sport_client = SportClient()
        sport_client.SetTimeout(10.0)  # 设置超时时间为10秒
        sport_client.Init()            # 初始化客户端
        logger.info("SportClient initialized")
        
        # 更新状态
        robot_status["connected"] = True
        robot_status["mode"] = "idle"
        robot_status["motion_mode"] = "normal"
        logger.info("Robot connected successfully")
        return True
        
    except Exception as e:
        logger.error(f"Connect failed: {e}")
        import traceback
        traceback.print_exc()  # 打印详细错误信息
        return False


def execute_action(action):
    """
    执行机器人动作
    
    参数：
        action (str): 动作名称，可选值：
            - "standUp": 站立
            - "standDown": 趴下
            - "sit": 坐下
            - "balanceStand": 平衡站立（高级站立姿态）
            - "recoveryStand": 恢复站立（从任意姿态恢复到站立）
            - "damp": 阻尼模式（关节软化，可以手动摆动）
            - "stopMove": 停止移动
    
    返回值：
        tuple: (成功标志, 错误信息)
            - 成功: (True, "")
            - 失败: (False, "错误描述")
    """
    global robot_status
    
    # 检查是否已连接
    if not robot_status["connected"]:
        return False, "Not connected"
    
    logger.info(f"Executing action: {action}")
    
    # 模拟模式：不真正控制机器人，只更新状态
    if not SDK_AVAILABLE:
        # 动作名称到模式的映射
        modes = {
            "standUp": "standing",      # 站立
            "standDown": "lying",       # 趴下
            "sit": "sitting",           # 坐下
            "recoveryStand": "standing", # 恢复站立
            "balanceStand": "balance",  # 平衡站立
            "damp": "damp"              # 阻尼模式
        }
        robot_status["mode"] = modes.get(action, robot_status["mode"])
        return True, ""
    
    # 真实SDK模式：发送指令给机器人
    try:
        ret = 0  # 返回值，0表示成功
        
        if action == "standUp":
            # 站立：机器人从趴下状态站起来
            ret = sport_client.StandUp()
            if ret == 0: robot_status["mode"] = "standing"
            
        elif action == "standDown":
            # 趴下：机器人从站立状态趴下
            ret = sport_client.StandDown()
            if ret == 0: robot_status["mode"] = "lying"
            
        elif action == "sit":
            # 坐下：机器人坐下（后腿弯曲，前腿伸直）
            ret = sport_client.Sit()
            if ret == 0: robot_status["mode"] = "sitting"
            
        elif action == "balanceStand":
            # 平衡站立：高级站立姿态，可以保持平衡
            ret = sport_client.BalanceStand()
            if ret == 0: robot_status["mode"] = "balance"
            
        elif action == "recoveryStand":
            # 恢复站立：从任意姿态（包括翻倒）恢复到站立
            ret = sport_client.RecoveryStand()
            if ret == 0: robot_status["mode"] = "standing"
            
        elif action == "damp":
            # 阻尼模式：关节软化，可以手动摆动机器人
            ret = sport_client.Damp()
            if ret == 0: robot_status["mode"] = "damp"
            
        elif action == "stopMove":
            # 停止移动：停止当前的移动动作
            ret = sport_client.StopMove()
        
        logger.info(f"Action {action} returned: {ret}")
        
        # 返回值为0表示成功
        if ret == 0:
            return True, ""
        else:
            # 非0返回值表示错误，常见错误码：
            # 3102: 模式限制（机器人不在normal模式）
            return False, f"ret={ret}"
            
    except Exception as e:
        logger.error(f"Action error: {e}")
        import traceback
        traceback.print_exc()
        return False, str(e)

def disconnect_robot():
    """
    断开机器人连接，释放控制权
    
    这个函数会：
    1. 调用ReleaseMode()释放运动模式控制权
    2. 更新状态为断开连接
    """
    global robot_status, motion_switcher
    
    if SDK_AVAILABLE and motion_switcher:
        try:
            # 释放运动模式控制权
            # 这样其他程序（如手机App）可以重新控制机器人
            motion_switcher.ReleaseMode()
            logger.info("Released motion mode")
        except:
            pass  # 忽略释放时的错误
    
    # 更新状态
    robot_status["connected"] = False
    robot_status["mode"] = "disconnected"


# ============== WebSocket 服务器 ==============
class WS:
    """
    WebSocket 服务器类
    
    实现了一个简单的WebSocket服务器，用于与前端网页通信。
    WebSocket是一种全双工通信协议，允许服务器主动向客户端推送消息。
    """
    
    def __init__(self, host='0.0.0.0', port=8080):
        """
        初始化服务器
        
        参数：
            host: 监听地址，'0.0.0.0'表示监听所有网络接口
            port: 监听端口，默认8080
        """
        self.host, self.port = host, port

    def decode(self, frame):
        """
        解码WebSocket帧
        
        WebSocket协议规定客户端发送的数据必须经过掩码处理，
        这个函数负责解除掩码，还原原始数据。
        
        参数：
            frame: 原始WebSocket帧数据（bytes）
        
        返回值：
            str: 解码后的文本消息，解码失败返回None
        """
        if len(frame) < 6: return None  # 帧太短，无效
        try:
            plen = frame[1] & 127  # 获取payload长度（低7位）
            # 根据长度确定掩码的起始位置
            ms = 2 if plen < 126 else (4 if plen == 126 else 10)
            mask = frame[ms:ms+4]  # 4字节掩码
            data = bytearray(frame[ms+4:ms+4+plen])  # payload数据
            # 使用掩码解码数据（XOR操作）
            for i in range(len(data)): 
                data[i] ^= mask[i % 4]
            return data.decode('utf-8')  # 转换为字符串
        except: 
            return None

    def encode(self, data):
        """
        编码WebSocket帧
        
        将Python字典转换为WebSocket帧格式发送给客户端。
        服务器发送的数据不需要掩码。
        
        参数：
            data: 要发送的数据（dict）
        
        返回值：
            bytes: 编码后的WebSocket帧
        """
        msg = json.dumps(data).encode()  # 将字典转为JSON字符串再转为bytes
        frame = bytearray([0x81])  # 0x81表示文本帧
        # 根据消息长度添加长度字段
        if len(msg) < 126: 
            frame.append(len(msg))
        else: 
            frame.extend([126] + list(len(msg).to_bytes(2, 'big')))
        frame.extend(msg)  # 添加消息内容
        return bytes(frame)

    async def send(self, w, data):
        """
        异步发送WebSocket消息
        
        参数：
            w: asyncio StreamWriter对象
            data: 要发送的数据（dict）
        """
        try: 
            w.write(self.encode(data))  # 写入数据
            await w.drain()  # 等待数据发送完成
        except: 
            pass  # 忽略发送错误


    async def handle_msg(self, w, msg):
        """
        处理收到的WebSocket消息
        
        消息格式（JSON）：
        {
            "action": "动作名称",
            "ip": "机器人IP（仅connect时需要）"
        }
        
        支持的action：
        - "connect": 连接机器人
        - "disconnect": 断开连接
        - "standUp", "standDown", "sit", "balanceStand", "recoveryStand", "damp", "stopMove": 执行动作
        
        参数：
            w: asyncio StreamWriter对象
            msg: 收到的消息（JSON字符串）
        """
        try:
            cmd = json.loads(msg)  # 解析JSON
            action = cmd.get("action", "")  # 获取动作名称
            logger.info(f"CMD: {action}")
            success, error = False, ""
            
            if action == "connect":
                # 连接机器人
                success = init_robot()
                if not success:
                    error = "Connection failed"
                    
            elif action == "disconnect":
                # 断开连接
                disconnect_robot()
                success = True
                
            elif action in ["standUp", "standDown", "sit", "balanceStand", "recoveryStand", "damp", "stopMove"]:
                # 执行动作
                success, error = execute_action(action)
                
            else:
                # 未知动作，默认成功
                success = True
            
            # 发送响应消息
            await self.send(w, {
                "type": "response",      # 消息类型：响应
                "action": action,        # 执行的动作
                "success": success,      # 是否成功
                "error": error           # 错误信息
            })
            
            # 发送状态更新
            await self.send(w, {
                "type": "status",        # 消息类型：状态
                "data": {
                    **robot_status,      # 展开机器人状态
                    "sdk_available": SDK_AVAILABLE  # SDK是否可用
                }
            })
            
        except Exception as e:
            logger.error(f"Error: {e}")

    async def handle(self, r, w):
        """
        处理新的客户端连接
        
        这个函数负责：
        1. 完成WebSocket握手
        2. 发送初始状态
        3. 循环接收和处理消息
        
        参数：
            r: asyncio StreamReader对象（用于读取数据）
            w: asyncio StreamWriter对象（用于写入数据）
        """
        addr = w.get_extra_info('peername')  # 获取客户端地址
        logger.info(f"New connection: {addr}")
        
        # 读取HTTP请求
        req = await r.read(4096)
        txt = req.decode('utf-8', errors='ignore')
        
        # 检查是否是WebSocket升级请求
        if 'Upgrade: websocket' not in txt:
            # 不是WebSocket请求，返回普通HTTP响应
            w.write(b"HTTP/1.1 200 OK\r\n\r\nGo2 Server OK")
            await w.drain()
            w.close()
            return
        
        # 提取Sec-WebSocket-Key（用于握手）
        key = None
        for line in txt.split('\r\n'):
            if line.startswith('Sec-WebSocket-Key:'): 
                key = line.split(':')[1].strip()
                break
        if not key: 
            w.close()
            return
        
        # 计算Sec-WebSocket-Accept（WebSocket握手协议要求）
        # 将客户端的key与固定GUID拼接，计算SHA1哈希，再Base64编码
        accept = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()
        ).decode()
        
        # 发送WebSocket握手响应
        w.write(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {accept}\r\n\r\n".encode())
        await w.drain()
        logger.info(f"WebSocket connected: {addr}")
        
        # 发送初始状态
        await self.send(w, {"type": "status", "data": {**robot_status, "sdk_available": SDK_AVAILABLE}})
        
        # 消息循环：持续接收和处理消息
        try:
            while True:
                frame = await r.read(1024)  # 读取WebSocket帧
                if not frame: break  # 连接关闭
                msg = self.decode(frame)  # 解码消息
                if msg: 
                    await self.handle_msg(w, msg)  # 处理消息
        except: 
            pass  # 忽略连接错误
        finally: 
            logger.info(f"Disconnected: {addr}")
            w.close()  # 关闭连接


    async def run(self):
        """
        启动WebSocket服务器
        
        使用asyncio创建TCP服务器，监听指定端口，
        等待客户端连接。
        """
        # 创建异步TCP服务器
        srv = await asyncio.start_server(self.handle, self.host, self.port)
        logger.info(f"Server started: ws://{self.host}:{self.port}")
        # 保持服务器运行
        async with srv: 
            await srv.serve_forever()


# ============== 程序入口 ==============
if __name__ == "__main__":
    """
    程序入口点
    
    当直接运行这个脚本时（python example.py），会执行以下代码：
    1. 打印启动信息
    2. 启动WebSocket服务器
    """
    # 打印启动横幅
    print("=" * 50)
    print("  Go2 Web Control Server")
    print("=" * 50)
    print(f"SDK: {'OK' if SDK_AVAILABLE else 'SIMULATION'}")  # 显示SDK状态
    print(f"URL: ws://0.0.0.0:8080")  # 显示服务器地址
    print("=" * 50)
    print("\nIMPORTANT: Make sure no App or remote controller is connected!")
    print("Press Ctrl+C to stop\n")
    
    # 启动异步事件循环，运行WebSocket服务器
    asyncio.run(WS().run())
