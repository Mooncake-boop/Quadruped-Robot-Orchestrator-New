#!/usr/bin/env python3
"""
Go2 Web Control - 纯同步版本
完全模仿官方示例的同步模式
"""

import socket
import json
import hashlib
import base64
import time
import sys

print("=" * 50)
print("  Go2 Web Control Server (Sync)")
print("=" * 50)

# ============== SDK 初始化（程序启动时只执行一次）==============
SDK_AVAILABLE = False
sport_client = None

try:
    from unitree_sdk2py.core.channel import ChannelFactoryInitialize
    from unitree_sdk2py.go2.sport.sport_client import SportClient
    SDK_AVAILABLE = True
    print("SDK: OK")
except ImportError as e:
    print(f"SDK: Not available ({e})")

if SDK_AVAILABLE:
    print("Initializing DDS channel...")
    ChannelFactoryInitialize(0)
    print("DDS channel initialized")
    
    print("Initializing SportClient...")
    sport_client = SportClient()
    sport_client.SetTimeout(10.0)
    sport_client.Init()
    print("SportClient initialized")
else:
    print("Running in SIMULATION mode")

print("=" * 50)

# ============== 状态 ==============
robot_status = {"connected": True, "mode": "idle", "battery": 85, "sdk_available": SDK_AVAILABLE}

def execute_action(action):
    """执行动作（同步）"""
    print(f"[ACTION] {action}")
    
    if not SDK_AVAILABLE:
        modes = {"standUp": "standing", "standDown": "lying", "sit": "sitting",
                 "recoveryStand": "standing", "balanceStand": "balance", "damp": "damp"}
        robot_status["mode"] = modes.get(action, robot_status["mode"])
        time.sleep(0.2)
        return True, ""
    
    try:
        ret = 0
        if action == "standUp":
            ret = sport_client.StandUp()
        elif action == "standDown":
            ret = sport_client.StandDown()
        elif action == "sit":
            ret = sport_client.Sit()
        elif action == "balanceStand":
            ret = sport_client.BalanceStand()
        elif action == "recoveryStand":
            ret = sport_client.RecoveryStand()
        elif action == "damp":
            ret = sport_client.Damp()
        elif action == "stopMove":
            ret = sport_client.StopMove()
        
        print(f"[ACTION] {action} returned: {ret}")
        time.sleep(1)  # 官方示例也有这个等待
        
        if ret == 0:
            modes = {"standUp": "standing", "standDown": "lying", "sit": "sitting",
                     "recoveryStand": "standing", "balanceStand": "balance", "damp": "damp"}
            robot_status["mode"] = modes.get(action, robot_status["mode"])
            return True, ""
        else:
            return False, f"ret={ret}"
    except Exception as e:
        print(f"[ERROR] {e}")
        return False, str(e)


# ============== WebSocket 服务器（纯同步）==============
def ws_handshake(client):
    """WebSocket 握手"""
    req = client.recv(4096).decode('utf-8', errors='ignore')
    if 'Upgrade: websocket' not in req:
        client.send(b"HTTP/1.1 200 OK\r\n\r\nGo2 Server OK")
        return False
    
    key = None
    for line in req.split('\r\n'):
        if line.startswith('Sec-WebSocket-Key:'):
            key = line.split(':')[1].strip()
            break
    
    if not key:
        return False
    
    accept = base64.b64encode(
        hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()
    ).decode()
    
    response = (
        "HTTP/1.1 101 Switching Protocols\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
    )
    client.send(response.encode())
    return True

def ws_decode(frame):
    """解码 WebSocket 帧"""
    if len(frame) < 6:
        return None
    try:
        plen = frame[1] & 127
        ms = 2 if plen < 126 else (4 if plen == 126 else 10)
        mask = frame[ms:ms+4]
        data = bytearray(frame[ms+4:ms+4+plen])
        for i in range(len(data)):
            data[i] ^= mask[i % 4]
        return data.decode('utf-8')
    except:
        return None

def ws_encode(data):
    """编码 WebSocket 帧"""
    msg = json.dumps(data).encode()
    frame = bytearray([0x81])
    if len(msg) < 126:
        frame.append(len(msg))
    else:
        frame.extend([126] + list(len(msg).to_bytes(2, 'big')))
    frame.extend(msg)
    return bytes(frame)


def handle_client(client, addr):
    """处理客户端连接（同步）"""
    print(f"[CONN] New connection: {addr}")
    
    if not ws_handshake(client):
        client.close()
        return
    
    print(f"[CONN] WebSocket connected: {addr}")
    
    # 发送初始状态
    client.send(ws_encode({"type": "status", "data": robot_status}))
    
    try:
        while True:
            frame = client.recv(1024)
            if not frame:
                break
            
            msg = ws_decode(frame)
            if not msg:
                continue
            
            try:
                cmd = json.loads(msg)
                action = cmd.get("action", "")
                print(f"[CMD] {action}")
                
                success, error = False, ""
                
                if action == "connect":
                    robot_status["connected"] = True
                    success = True
                elif action == "disconnect":
                    robot_status["connected"] = False
                    robot_status["mode"] = "disconnected"
                    success = True
                elif action in ["standUp", "standDown", "sit", "balanceStand", "recoveryStand", "damp", "stopMove"]:
                    success, error = execute_action(action)
                else:
                    success = True
                
                # 发送响应
                client.send(ws_encode({"type": "response", "action": action, "success": success, "error": error}))
                client.send(ws_encode({"type": "status", "data": robot_status}))
                
            except json.JSONDecodeError:
                pass
    except Exception as e:
        print(f"[ERROR] {e}")
    finally:
        print(f"[CONN] Disconnected: {addr}")
        client.close()


def main():
    """主函数"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 8080))
    server.listen(5)
    
    print(f"Server started: ws://0.0.0.0:8080")
    print("IMPORTANT: Make sure no App or remote controller is connected!")
    print("Press Ctrl+C to stop\n")
    
    try:
        while True:
            client, addr = server.accept()
            # 同步处理，一次只处理一个客户端
            handle_client(client, addr)
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        server.close()

if __name__ == "__main__":
    main()
