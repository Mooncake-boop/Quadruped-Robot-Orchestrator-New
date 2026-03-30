#!/usr/bin/env python3
"""最简单的 SDK 测试"""
import time

print("1. Importing SDK...")
from unitree_sdk2py.core.channel import ChannelFactoryInitialize
from unitree_sdk2py.go2.sport.sport_client import SportClient

print("2. Initializing channel...")
ChannelFactoryInitialize(0)

print("3. Creating SportClient...")
client = SportClient()
client.SetTimeout(10.0)
client.Init()

print("4. Ready! Press Enter to test StandUp...")
input()

print("5. Calling StandUp()...")
ret = client.StandUp()
print(f"   StandUp returned: {ret}")

print("6. Waiting 2 seconds...")
time.sleep(2)

print("7. Press Enter to test StandDown...")
input()

print("8. Calling StandDown()...")
ret = client.StandDown()
print(f"   StandDown returned: {ret}")

print("Done!")
