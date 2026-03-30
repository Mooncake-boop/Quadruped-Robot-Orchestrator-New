#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一控制服务器 - Unified Server

使用通用适配器接口，支持多种机器人。
前端发送统一命令，服务器通过适配器转换为具体实现。

使用方法：
    Go2 机器人上运行:
        cd ~/robot_control
        source venv/bin/activate
        python unified_server.py --robot go2
    
    CyberDog 机器人上运行:
        source /opt/ros2/cyberdog/setup.bash
        python3 unified_server.py --robot cyberdog
"""

import asyncio
import json
import logging
import argparse

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# WebSocket 库
try:
    import websockets
    WS_AVAILABLE = True
except ImportError:
    WS_AVAILABLE = False
    logger.warning("websockets 未安装")


class UnifiedServer:
    """统一控制服务器"""
    
    def __init__(self, adapter, host="0.0.0.0", port=8080):
        self.adapter = adapter
        self.host = host
        self.port = port
        self.clients = set()
    
    async def handle_client(self, websocket, path):
        """处理客户端连接"""
        self.clients.add(websocket)
        client_ip = websocket.remote_address[0]
        logger.info("客户端连接: {}".format(client_ip))
        
        # 发送适配器信息
        await websocket.send(json.dumps({
            "type": "info",
            "adapter": self.adapter.name,
            "manufacturer": self.adapter.manufacturer,
            "actions": self.adapter.get_supported_actions()
        }))
        
        try:
            while True:
                message = await websocket.recv()
                data = json.loads(message)
                response = self.handle_message(data)
                await websocket.send(json.dumps(response))
        except Exception as e:
            logger.info("客户端断开: {}".format(client_ip))
        finally:
            self.clients.discard(websocket)
    
    def handle_message(self, data):
        """处理消息 - 统一接口"""
        action = data.get("action")
        logger.info("收到命令: {}".format(action))
        
        # 连接
        if action == "connect":
            success, msg = self.adapter.connect()
            return {"success": success, "message": msg if success else None, "error": msg if not success else None}
        
        # 断开
        elif action == "disconnect":
            success, msg = self.adapter.disconnect()
            return {"success": success, "message": msg}
        
        # 通用动作 - 统一命令名
        elif action == "stand":
            success, error = self.adapter.stand()
            return {"success": success, "error": error}
        
        elif action == "lie_down":
            success, error = self.adapter.lie_down()
            return {"success": success, "error": error}
        
        elif action == "sit":
            success, error = self.adapter.sit()
            return {"success": success, "error": error}
        
        elif action == "emergency_stop":
            success, error = self.adapter.emergency_stop()
            return {"success": success, "error": error}
        
        # 移动控制
        elif action == "move":
            x = data.get("x", 0)
            y = data.get("y", 0)
            speed = data.get("speed", 0.5)
            success, error = self.adapter.move(x, y, speed)
            return {"success": success, "error": error}
        
        elif action == "stop_move":
            success, error = self.adapter.stop_move()
            return {"success": success, "error": error}
        
        # 扩展动作
        elif action == "execute":
            cmd = data.get("command", "")
            success, error = self.adapter.execute_action(cmd)
            return {"success": success, "error": error}
        
        # 流程执行
        elif action == "execute_flow":
            flow = data.get("flow", [])
            return self.execute_flow(flow)
        
        # 获取状态
        elif action == "status":
            return {"success": True, "status": self.adapter.get_status()}
        
        else:
            return {"success": False, "error": "未知命令: {}".format(action)}
    
    def execute_flow(self, flow):
        """执行动作流程"""
        import time
        results = []
        
        for i, action_data in enumerate(flow):
            action = action_data.get("action")
            logger.info("执行流程 {}/{}: {}".format(i+1, len(flow), action))
            
            # 等待动作
            if action == "wait":
                time.sleep(1)
                results.append({"action": action, "success": True})
                continue
            
            # 执行动作
            success, error = self.adapter.execute_action(action)
            results.append({"action": action, "success": success, "error": error})
            
            if not success:
                logger.error("流程中断: {}".format(error))
                return {"success": False, "error": "流程在第 {} 步失败: {}".format(i+1, error), "results": results}
            
            # 动作间隔
            time.sleep(1.5)
        
        return {"success": True, "message": "流程执行完成", "results": results}
    
    def start(self):
        """启动服务器"""
        logger.info("=" * 50)
        logger.info("  统一控制服务器 - Unified Server")
        logger.info("=" * 50)
        logger.info("适配器: {} ({})".format(self.adapter.name, self.adapter.manufacturer))
        logger.info("WebSocket: ws://{}:{}".format(self.host, self.port))
        logger.info("=" * 50)
        logger.info("通用命令:")
        logger.info("  - connect: 连接机器人")
        logger.info("  - stand: 站立")
        logger.info("  - lie_down: 趴下")
        logger.info("  - sit: 坐下")
        logger.info("  - emergency_stop: 紧急停止")
        logger.info("=" * 50)
        logger.info("Press Ctrl+C to stop")
        
        loop = asyncio.get_event_loop()
        start_server = websockets.serve(self.handle_client, self.host, self.port)
        loop.run_until_complete(start_server)
        loop.run_forever()


def main():
    parser = argparse.ArgumentParser(description='统一控制服务器')
    parser.add_argument('--robot', type=str, required=True, 
                        choices=['go2', 'cyberdog'],
                        help='机器人类型: go2 或 cyberdog')
    parser.add_argument('--port', type=int, default=8080, help='端口号')
    
    args = parser.parse_args()
    
    # 根据类型加载适配器
    if args.robot == 'go2':
        from go2_adapter import Go2Adapter
        adapter = Go2Adapter()
    elif args.robot == 'cyberdog':
        from cyberdog_adapter import CyberDogAdapter
        adapter = CyberDogAdapter()
    
    server = UnifiedServer(adapter, port=args.port)
    
    try:
        server.start()
    except KeyboardInterrupt:
        logger.info("服务器已停止")


if __name__ == "__main__":
    main()
