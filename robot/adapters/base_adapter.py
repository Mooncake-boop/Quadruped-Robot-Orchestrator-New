#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用适配器接口 - Base Adapter

所有机器人适配器必须实现此接口，确保统一的控制方式。
"""

from abc import ABC, abstractmethod
from typing import Tuple, List, Dict, Any


class BaseAdapter(ABC):
    """
    四足机器人通用适配器基类
    
    所有厂商的适配器都必须继承此类并实现所有抽象方法。
    这样前端可以使用统一的命令控制不同品牌的机器人。
    """
    
    # ==================== 基本信息 ====================
    
    @property
    @abstractmethod
    def name(self) -> str:
        """适配器名称，如 'Unitree Go2'"""
        pass
    
    @property
    @abstractmethod
    def manufacturer(self) -> str:
        """厂商名称，如 '宇树科技'"""
        pass
    
    @property
    @abstractmethod
    def version(self) -> str:
        """适配器版本"""
        pass
    
    # ==================== 连接管理 ====================
    
    @abstractmethod
    def connect(self, config: Dict[str, Any] = None) -> Tuple[bool, str]:
        """
        连接机器人
        
        Args:
            config: 连接配置（可选），如 {"ip": "192.168.1.1"}
            
        Returns:
            (成功标志, 消息/错误信息)
        """
        pass
    
    @abstractmethod
    def disconnect(self) -> Tuple[bool, str]:
        """
        断开连接
        
        Returns:
            (成功标志, 消息/错误信息)
        """
        pass
    
    @abstractmethod
    def is_connected(self) -> bool:
        """检查是否已连接"""
        pass
    
    # ==================== 通用动作 ====================
    
    @abstractmethod
    def stand(self) -> Tuple[bool, str]:
        """
        站立
        
        Returns:
            (成功标志, 错误信息)
        """
        pass
    
    @abstractmethod
    def lie_down(self) -> Tuple[bool, str]:
        """
        趴下/卧倒
        
        Returns:
            (成功标志, 错误信息)
        """
        pass
    
    @abstractmethod
    def sit(self) -> Tuple[bool, str]:
        """
        坐下
        
        Returns:
            (成功标志, 错误信息)
        """
        pass
    
    @abstractmethod
    def emergency_stop(self) -> Tuple[bool, str]:
        """
        紧急停止/阻尼模式
        
        Returns:
            (成功标志, 错误信息)
        """
        pass
    
    # ==================== 运动控制 ====================
    
    @abstractmethod
    def move(self, x: float, y: float, speed: float = 0.5) -> Tuple[bool, str]:
        """
        移动控制
        
        Args:
            x: 左右方向 (-1.0 到 1.0，负值左转，正值右转)
            y: 前后方向 (-1.0 到 1.0，负值后退，正值前进)
            speed: 速度系数 (0.0 到 1.0)
            
        Returns:
            (成功标志, 错误信息)
        """
        pass
    
    @abstractmethod
    def stop_move(self) -> Tuple[bool, str]:
        """
        停止移动
        
        Returns:
            (成功标志, 错误信息)
        """
        pass
    
    # ==================== 扩展功能 ====================
    
    def get_supported_actions(self) -> List[str]:
        """
        获取支持的动作列表
        
        Returns:
            动作名称列表
        """
        return ["stand", "lie_down", "sit", "emergency_stop"]
    
    def execute_action(self, action: str, params: Dict = None) -> Tuple[bool, str]:
        """
        执行指定动作（统一入口）
        
        Args:
            action: 动作名称
            params: 动作参数（可选）
            
        Returns:
            (成功标志, 错误信息)
        """
        action_map = {
            "stand": self.stand,
            "lie_down": self.lie_down,
            "sit": self.sit,
            "emergency_stop": self.emergency_stop,
        }
        
        if action not in action_map:
            return False, "不支持的动作: {}".format(action)
        
        return action_map[action]()
    
    def get_status(self) -> Dict[str, Any]:
        """
        获取机器人状态
        
        Returns:
            状态字典
        """
        return {
            "connected": self.is_connected(),
            "adapter": self.name,
            "manufacturer": self.manufacturer,
        }
