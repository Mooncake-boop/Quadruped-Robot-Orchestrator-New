#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
宇树 Go2 适配器 - Go2 Adapter

实现 BaseAdapter 接口，将通用命令转换为 Go2 SDK 调用。
"""

import logging
from typing import Tuple, List, Dict, Any

from base_adapter import BaseAdapter

logger = logging.getLogger(__name__)

# 尝试导入 SDK
SDK_AVAILABLE = False
try:
    from unitree_sdk2py.core.channel import ChannelFactoryInitialize
    from unitree_sdk2py.go2.sport.sport_client import SportClient
    from unitree_sdk2py.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient
    SDK_AVAILABLE = True
except ImportError:
    logger.warning("Unitree SDK 未找到，将使用模拟模式")


class Go2Adapter(BaseAdapter):
    """宇树 Go2 适配器"""
    
    def __init__(self):
        self._connected = False
        self._sport_client = None
        self._motion_switcher = None
    
    # ==================== 基本信息 ====================
    
    @property
    def name(self) -> str:
        return "Unitree Go2"
    
    @property
    def manufacturer(self) -> str:
        return "宇树科技"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    # ==================== 连接管理 ====================
    
    def connect(self, config: Dict[str, Any] = None) -> Tuple[bool, str]:
        """连接 Go2 机器人"""
        if not SDK_AVAILABLE:
            logger.info("[Go2] 模拟模式连接")
            self._connected = True
            return True, "已连接（模拟模式）"
        
        try:
            # 初始化 DDS 通道
            ChannelFactoryInitialize(0)
            logger.info("[Go2] DDS 通道已初始化")
            
            # 初始化运动模式切换
            self._motion_switcher = MotionSwitcherClient()
            self._motion_switcher.SetTimeout(5.0)
            self._motion_switcher.Init()
            
            # 切换到 normal 模式
            import time
            self._motion_switcher.SelectMode("normal")
            time.sleep(1)
            
            # 初始化运动客户端
            self._sport_client = SportClient()
            self._sport_client.SetTimeout(10.0)
            self._sport_client.Init()
            
            self._connected = True
            logger.info("[Go2] 连接成功")
            return True, "已连接"
            
        except Exception as e:
            logger.error("[Go2] 连接失败: {}".format(e))
            return False, str(e)
    
    def disconnect(self) -> Tuple[bool, str]:
        """断开连接"""
        if self._motion_switcher:
            try:
                self._motion_switcher.ReleaseMode()
            except:
                pass
        
        self._connected = False
        self._sport_client = None
        self._motion_switcher = None
        return True, "已断开"
    
    def is_connected(self) -> bool:
        return self._connected
    
    # ==================== 通用动作 ====================
    
    def stand(self) -> Tuple[bool, str]:
        """站立"""
        return self._execute_sdk_action("StandUp")
    
    def lie_down(self) -> Tuple[bool, str]:
        """趴下"""
        return self._execute_sdk_action("StandDown")
    
    def sit(self) -> Tuple[bool, str]:
        """坐下"""
        return self._execute_sdk_action("Sit")
    
    def emergency_stop(self) -> Tuple[bool, str]:
        """阻尼模式"""
        return self._execute_sdk_action("Damp")
    
    # ==================== 运动控制 ====================
    
    def move(self, x: float, y: float, speed: float = 0.5) -> Tuple[bool, str]:
        """移动控制"""
        if not self._connected:
            return False, "未连接"
        
        if not SDK_AVAILABLE:
            logger.info("[Go2][SIM] Move: x={}, y={}, speed={}".format(x, y, speed))
            return True, ""
        
        try:
            # Go2 使用 Move 方法
            # vx: 前后速度, vy: 左右速度, vyaw: 旋转速度
            vx = y * speed * 0.5  # 前后
            vyaw = x * speed * 1.0  # 旋转
            
            ret = self._sport_client.Move(vx, 0, vyaw)
            
            if ret == 0:
                return True, ""
            else:
                return False, "返回码: {}".format(ret)
                
        except Exception as e:
            logger.error("[Go2] Move 失败: {}".format(e))
            return False, str(e)
    
    def stop_move(self) -> Tuple[bool, str]:
        """停止移动"""
        return self._execute_sdk_action("StopMove")
    
    # ==================== 扩展动作 ====================
    
    def recovery_stand(self) -> Tuple[bool, str]:
        """恢复站立"""
        return self._execute_sdk_action("RecoveryStand")
    
    def balance_stand(self) -> Tuple[bool, str]:
        """平衡站立"""
        return self._execute_sdk_action("BalanceStand")
    
    def get_supported_actions(self) -> List[str]:
        """Go2 支持的动作"""
        return ["stand", "lie_down", "sit", "emergency_stop", 
                "recovery_stand", "balance_stand"]
    
    def execute_action(self, action: str, params: Dict = None) -> Tuple[bool, str]:
        """执行动作"""
        action_map = {
            "stand": self.stand,
            "lie_down": self.lie_down,
            "sit": self.sit,
            "emergency_stop": self.emergency_stop,
            "recovery_stand": self.recovery_stand,
            "balance_stand": self.balance_stand,
        }
        
        if action not in action_map:
            return False, "不支持的动作: {}".format(action)
        
        return action_map[action]()
    
    # ==================== 内部方法 ====================
    
    def _execute_sdk_action(self, sdk_method: str) -> Tuple[bool, str]:
        """执行 SDK 方法"""
        if not self._connected:
            return False, "未连接"
        
        if not SDK_AVAILABLE:
            logger.info("[Go2][SIM] {}".format(sdk_method))
            return True, ""
        
        try:
            method = getattr(self._sport_client, sdk_method)
            ret = method()
            
            if ret == 0:
                return True, ""
            else:
                return False, "返回码: {}".format(ret)
                
        except Exception as e:
            logger.error("[Go2] {} 失败: {}".format(sdk_method, e))
            return False, str(e)
