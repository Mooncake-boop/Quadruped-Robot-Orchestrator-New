# WSL2 环境下 Unitree SDK 安装完整指南

## 环境信息
- 操作系统：Windows + WSL2 (Ubuntu)
- Python 版本：3.8（必须）
- 项目路径：E:\Quadruped-Robot-Orchestrator

---

## 完整安装流程

### 第一步：安装 WSL2 和 Ubuntu
在 Windows 上安装 WSL2 和 Ubuntu（假设已完成）

### 第二步：安装基础依赖
```bash
sudo apt update
sudo apt install python3-pip git cmake build-essential -y
```

### 第三步：安装 Miniconda
```bash
cd ~
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh -b -p $HOME/miniconda3
source ~/miniconda3/bin/activate
```

### 第四步：创建 Python 3.8 环境（关键！）
```bash
conda create -n robot38 python=3.8 -y
conda activate robot38
```

### 第五步：下载并编译 CycloneDDS

由于网络问题，在 Windows 上下载：
1. 浏览器访问：https://github.com/eclipse-cyclonedds/cyclonedds/archive/refs/heads/releases/0.10.x.zip
2. 下载并解压到项目目录，如：`E:\Quadruped-Robot-Orchestrator\cyclonedds-releases-0.10.x`

在 WSL2 中编译：
```bash
# 复制到 WSL2
cp -r /mnt/e/Quadruped-Robot-Orchestrator/cyclonedds-releases-0.10.x ~/cyclonedds

# 编译
cd ~/cyclonedds
mkdir build install && cd build
cmake .. -DCMAKE_INSTALL_PREFIX=../install
cmake --build . --target install
```

### 第六步：安装 CycloneDDS Python 绑定
```bash
export CYCLONEDDS_HOME=~/cyclonedds/install
export CMAKE_PREFIX_PATH=~/cyclonedds/install

pip install cyclonedds==0.10.2 --no-binary :all: --no-cache-dir
```

### 第七步：安装 Unitree SDK
```bash
# 复制 SDK 到 WSL2
cp -r /mnt/e/Quadruped-Robot-Orchestrator/robot/unitree_sdk2_python-master ~/unitree_sdk2_python

# 安装
cd ~/unitree_sdk2_python
pip install -e .
```

### 第八步：安装后端依赖
```bash
pip install fastapi uvicorn
```

### 第九步：验证安装
```bash
export LD_LIBRARY_PATH=~/cyclonedds/install/lib:$LD_LIBRARY_PATH
python -c "from unitree_sdk2py.core.channel import ChannelFactoryInitialize; print('SDK OK!')"
```

### 第十步：运行后端
```bash
cd /mnt/e/Quadruped-Robot-Orchestrator/robot/go2_web_control/demo/backend_python
export LD_LIBRARY_PATH=~/cyclonedds/install/lib:$LD_LIBRARY_PATH
python simple_server.py
```

成功标志：显示 `SDK: OK`

---

## 每次启动命令
```bash
conda activate robot38
export LD_LIBRARY_PATH=~/cyclonedds/install/lib:$LD_LIBRARY_PATH
cd /mnt/e/Quadruped-Robot-Orchestrator/robot/go2_web_control/demo/backend_python
python simple_server.py
```

---

## 前端使用
1. 在 Windows 浏览器打开：`E:\Quadruped-Robot-Orchestrator\robot\go2_web_control\demo\frontend\index.html`
2. 服务器 IP 输入：`127.0.0.1`
3. 点击「连接服务器」
4. 机器人 IP 输入：`192.168.123.161`
5. 点击「连接机器人」