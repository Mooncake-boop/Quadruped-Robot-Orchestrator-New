#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小米 CyberDog 2 Web 控制服务器

运行方式：
    在 CyberDog 机器人内部运行：
    source /opt/ros2/galactic/setup.bash
    source /opt/ros2/cyberdog/setup.bash
    python3 cyberdog_server.py

连接方式：
    电脑浏览器打开 cyberdog_index.html
    输入机器人 IP: 192.168.44.1
"""

import asyncio
import json
import logging
import subprocess

# WebSocket
import websockets

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== 动作 ID 定义 ====================
MOTION_IDS = {
    "estop": 0,           # 紧急停止
    "getdown": 101,       # 趴下
    "recoverystand": 111, # 恢复站立
    "stand": 112,         # 站立
    "backflip": 121,      # 后空翻
    "twolegstand": 123,   # 两腿站立
    "rollover": 124,      # 翻滚
}

# ROS2 命名空间（需要根据实际情况修改）
ROS2_NAMESPACE = None

class CyberDogController:
    """CyberDog 控制器"""
    
    def __init__(self):
        self.namespace = None
        self.connected = False
    
    def discover_namespace(self):
        """自动发现 ROS2 命名空间"""
        try:
            # 通过 topic list 获取命名空间
            result = subprocess.run(
                ["ros2", "topic", "list"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=10
            )
            output = result.stdout.decode('utf-8')
            
            for line in output.split('\n'):
                # 查找任意以 /mi_ 开头的话题来提取命名空间
                if line.startswith('/mi_'):
                    parts = line.strip().split('/')
                    if len(parts) >= 2:
                        self.namespace = '/' + parts[1]
                        logger.info("发现命名空间: {}".format(self.namespace))
                        return True
            
            logger.error("未找到 CyberDog ROS2 命名空间")
            return False
            
        except Exception as e:
            logger.error("发现命名空间失败: {}".format(e))
            return False

    def connect(self):
        """连接机器人（发现命名空间）"""
        if self.discover_namespace():
            self.connected = True
            return True
        return False
    
    def execute_motion(self, motion_id):
        """
        执行动作
        返回: (成功标志, 错误信息)
        """
        if not self.connected or not self.namespace:
            return False, "未连接到机器人"
        
        try:
            service_name = "{}/motion_result_cmd".format(self.namespace)
            cmd = [
                "ros2", "service", "call",
                service_name,
                "protocol/srv/MotionResultCmd",
                "{{motion_id: {}, cmd_source: 0}}".format(motion_id)
            ]
            
            logger.info("执行命令: {}".format(' '.join(cmd)))
            
            # Python 3.6 兼容：使用 stdout/stderr=PIPE 代替 capture_output
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=30
            )
            
            output = result.stdout.decode('utf-8') + result.stderr.decode('utf-8')
            logger.info("命令输出: {}".format(output))
            
            # 检查返回结果
            if "result=True" in output:
                return True, ""
            elif "result=False" in output:
                # 提取错误码
                import re
                match = re.search(r'code=(\d+)', output)
                code = match.group(1) if match else "unknown"
                return False, "执行失败，错误码: {}".format(code)
            else:
                return False, "未知响应: {}".format(output)
                
        except subprocess.TimeoutExpired:
            return False, "命令执行超时"
        except Exception as e:
            logger.error("执行动作异常: {}".format(e))
            return False, str(e)
    
    def stand(self):
        """站立"""
        return self.execute_motion(MOTION_IDS["recoverystand"])
    
    def get_down(self):
        """趴下"""
        return self.execute_motion(MOTION_IDS["getdown"])
    
    def estop(self):
        """紧急停止"""
        return self.execute_motion(MOTION_IDS["estop"])


# ==================== WebSocket 服务器 ====================
class WebSocketServer:
    """WebSocket 服务器"""
    
    def __init__(self, host="0.0.0.0", port=8080):
        self.host = host
        self.port = port
        self.controller = CyberDogController()
        self.clients = set()
    
    async def handle_client(self, websocket, path):
        """处理客户端连接"""
        self.clients.add(websocket)
        client_ip = websocket.remote_address[0]
        logger.info("客户端连接: {}".format(client_ip))
        
        try:
            while True:
                try:
                    # 旧版 websockets 兼容方式
                    message = await websocket.recv()
                    data = json.loads(message)
                    response = await self.handle_message(data)
                    await websocket.send(json.dumps(response))
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({
                        "success": False,
                        "error": "无效的 JSON 格式"
                    }))
        except websockets.exceptions.ConnectionClosed:
            logger.info("客户端断开: {}".format(client_ip))
        except Exception as e:
            logger.error("连接异常: {}".format(e))
        finally:
            self.clients.discard(websocket)
    
    async def handle_message(self, data):
        """处理客户端消息"""
        action = data.get("action")
        logger.info("收到消息: {}".format(data))
        
        if action == "connect":
            # 连接机器人
            success = self.controller.connect()
            if success:
                return {"success": True, "message": "已连接到 CyberDog"}
            else:
                return {"success": False, "error": "连接失败，未找到机器人"}
        
        elif action == "disconnect":
            self.controller.connected = False
            return {"success": True, "message": "已断开连接"}
        
        elif action == "execute":
            # 执行动作
            command = data.get("command", "").lower()
            
            if command in ["stand", "standup", "recoverystand"]:
                success, error = self.controller.stand()
            elif command in ["getdown", "standdown", "liedown", "lie_down"]:
                success, error = self.controller.get_down()
            elif command in ["estop", "stop", "damp"]:
                success, error = self.controller.estop()
            else:
                # 尝试直接用 motion_id
                if command in MOTION_IDS:
                    success, error = self.controller.execute_motion(MOTION_IDS[command])
                else:
                    return {"success": False, "error": "未知命令: {}".format(command)}
            
            if success:
                return {"success": True, "message": "动作 {} 执行成功".format(command)}
            else:
                return {"success": False, "error": error}
        
        else:
            return {"success": False, "error": "未知操作: {}".format(action)}
    
    def start(self):
        """启动服务器（同步方法，内部处理异步）"""
        logger.info("=" * 50)
        logger.info("  CyberDog Web Control Server")
        logger.info("=" * 50)
        logger.info("WebSocket: ws://{}:{}".format(self.host, self.port))
        logger.info("=" * 50)
        logger.info("使用说明：")
        logger.info("1. 在浏览器打开 cyberdog_index.html")
        logger.info("2. 输入机器人 IP: 192.168.44.1")
        logger.info("3. 点击连接按钮")
        logger.info("=" * 50)
        logger.info("Press Ctrl+C to stop")
        
        # Python 3.6 兼容方式启动 WebSocket 服务器
        loop = asyncio.get_event_loop()
        start_server = websockets.serve(self.handle_client, self.host, self.port)
        loop.run_until_complete(start_server)
        loop.run_forever()


# ==================== 主程序 ====================
if __name__ == "__main__":
    server = WebSocketServer()
    
    try:
        server.start()
    except KeyboardInterrupt:
        logger.info("服务器已停止")
