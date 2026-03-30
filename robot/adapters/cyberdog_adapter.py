#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小米 CyberDog 2 适配器 - CyberDog Adapter

实现 BaseAdapter 接口，将通用命令转换为 ROS2 服务调用。
"""

import logging
import subprocess
from typing import Tuple, List, Dict, Any

from base_adapter import BaseAdapter

logger = logging.getLogger(__name__)

# 动作 ID 映射
MOTION_IDS = {
    "estop": 0,           # 紧急停止
    "getdown": 101,       # 趴下
    "recoverystand": 111, # 恢复站立
    "stand": 112,         # 站立
}


class CyberDogAdapter(BaseAdapter):
    """小米 CyberDog 2 适配器"""
    
    def __init__(self):
        self._connected = False
        self._namespace = None
    
    # ==================== 基本信息 ====================
    
    @property
    def name(self) -> str:
        return "CyberDog 2"
    
    @property
    def manufacturer(self) -> str:
        return "小米科技"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    # ==================== 连接管理 ====================
    
    def connect(self, config: Dict[str, Any] = None) -> Tuple[bool, str]:
        """连接 CyberDog（发现 ROS2 命名空间）"""
        try:
            # 获取 ROS2 话题列表
            result = subprocess.run(
                ["ros2", "topic", "list"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=10
            )
            output = result.stdout.decode('utf-8')
            
            # 查找命名空间
            for line in output.split('\n'):
                if line.startswith('/mi_'):
                    parts = line.strip().split('/')
                    if len(parts) >= 2:
                        self._namespace = '/' + parts[1]
                        self._connected = True
                        logger.info("[CyberDog] 发现命名空间: {}".format(self._namespace))
                        return True, "已连接"
            
            return False, "未找到 CyberDog ROS2 命名空间"
            
        except Exception as e:
            logger.error("[CyberDog] 连接失败: {}".format(e))
            return False, str(e)
    
    def disconnect(self) -> Tuple[bool, str]:
        """断开连接"""
        self._connected = False
        self._namespace = None
        return True, "已断开"
    
    def is_connected(self) -> bool:
        return self._connected
    
    # ==================== 通用动作 ====================
    
    def stand(self) -> Tuple[bool, str]:
        """站立"""
        return self._execute_motion(MOTION_IDS["recoverystand"])
    
    def lie_down(self) -> Tuple[bool, str]:
        """趴下"""
        return self._execute_motion(MOTION_IDS["getdown"])
    
    def sit(self) -> Tuple[bool, str]:
        """坐下（CyberDog 用趴下代替）"""
        return self._execute_motion(MOTION_IDS["getdown"])
    
    def emergency_stop(self) -> Tuple[bool, str]:
        """紧急停止"""
        return self._execute_motion(MOTION_IDS["estop"])
    
    # ==================== 运动控制 ====================
    
    def move(self, x: float, y: float, speed: float = 0.5) -> Tuple[bool, str]:
        """移动控制（通过 ROS2 cmd_vel 话题）"""
        if not self._connected or not self._namespace:
            return False, "未连接"
        
        try:
            # CyberDog 使用 cmd_vel 话题发布速度命令
            # linear.x: 前后, angular.z: 旋转
            linear_x = y * speed * 0.3  # 前后速度
            angular_z = x * speed * 0.8  # 旋转速度
            
            cmd = [
                "ros2", "topic", "pub", "--once",
                "{}/cmd_vel".format(self._namespace),
                "geometry_msgs/msg/Twist",
                "{{linear: {{x: {}, y: 0.0, z: 0.0}}, angular: {{x: 0.0, y: 0.0, z: {}}}}}".format(linear_x, angular_z)
            ]
            
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=5
            )
            
            return True, ""
            
        except Exception as e:
            logger.error("[CyberDog] Move 失败: {}".format(e))
            return False, str(e)
    
    def stop_move(self) -> Tuple[bool, str]:
        """停止移动"""
        return self.move(0, 0, 0)
    
    # ==================== 内部方法 ====================
    
    def _execute_motion(self, motion_id: int) -> Tuple[bool, str]:
        """执行 ROS2 动作"""
        if not self._connected or not self._namespace:
            return False, "未连接"
        
        try:
            service_name = "{}/motion_result_cmd".format(self._namespace)
            cmd = [
                "ros2", "service", "call",
                service_name,
                "protocol/srv/MotionResultCmd",
                "{{motion_id: {}, cmd_source: 0}}".format(motion_id)
            ]
            
            logger.info("[CyberDog] 执行: {}".format(' '.join(cmd)))
            
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=30
            )
            
            output = result.stdout.decode('utf-8') + result.stderr.decode('utf-8')
            
            if "result=True" in output:
                return True, ""
            elif "result=False" in output:
                return False, "执行失败"
            else:
                return False, "未知响应"
                
        except subprocess.TimeoutExpired:
            return False, "命令超时"
        except Exception as e:
            logger.error("[CyberDog] 执行失败: {}".format(e))
            return False, str(e)
