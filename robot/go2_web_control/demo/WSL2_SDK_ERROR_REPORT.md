# WSL2 环境下 Unitree SDK 安装错误报告

## 错误汇总

---

### 错误 1：externally-managed-environment
**错误信息：**
```
error: externally-managed-environment
This environment is externally managed
```

**原因：** Ubuntu 24.04 限制直接使用 pip 安装系统级包

**解决方法：** 使用 Conda 创建虚拟环境
```bash
conda create -n robot38 python=3.8 -y
conda activate robot38
```

---

### 错误 2：CycloneDDS 头文件缺失
**错误信息：**
```
fatal error: dds/ddsi/q_radmin.h: No such file or directory
```

**原因：** pip 安装 cyclonedds 时需要编译，但找不到头文件

**解决方法：** 
1. 手动下载并编译 CycloneDDS C 库
2. 设置环境变量指向编译目录
```bash
export CYCLONEDDS_HOME=~/cyclonedds/install
export CMAKE_PREFIX_PATH=~/cyclonedds/install
```

---

### 错误 3：Git 克隆失败
**错误信息：**
```
fatal: unable to access 'https://github.com/eclipse-cyclonedds/cyclonedds/': Failed to connect to github.com port 443
```

**原因：** WSL2 网络问题，无法连接 GitHub

**解决方法：** 在 Windows 上下载 zip 文件，然后复制到 WSL2
```bash
cp -r /mnt/e/Quadruped-Robot-Orchestrator/cyclonedds-releases-0.10.x ~/cyclonedds
```

---

### 错误 4：ModuleNotFoundError: setuptools
**错误信息：**
```
ModuleNotFoundError: No module named 'setuptools'
```

**原因：** 虚拟环境缺少 setuptools

**解决方法：**
```bash
pip install setuptools wheel
```

---

### 错误 5：Could not locate cyclonedds
**错误信息：**
```
Could not locate cyclonedds. Try to set CYCLONEDDS_HOME or CMAKE_PREFIX_PATH
```

**原因：** pip 安装 SDK 时找不到 CycloneDDS

**解决方法：** 设置环境变量后再安装
```bash
export CYCLONEDDS_HOME=~/cyclonedds/install
export CMAKE_PREFIX_PATH=~/cyclonedds/install
pip install -e .
```

---

### 错误 6：CycloneDDS 动态库加载失败
**错误信息：**
```
CycloneDDSLoaderException: Failed to load CycloneDDS library from /home/nobility/cyclonedds/install/lib/libddsc.so
```

**原因：** 运行时找不到动态库

**解决方法：** 设置 LD_LIBRARY_PATH
```bash
export LD_LIBRARY_PATH=~/cyclonedds/install/lib:$LD_LIBRARY_PATH
```

---

### 错误 7：undefined symbol: _Py_IsFinalizing（关键错误）
**错误信息：**
```
cyclonedds/_clayer.cpython-313-x86_64-linux-gnu.so: undefined symbol: _Py_IsFinalizing
SDK: SIMULATION
```

**原因：** Python 3.13 版本太新，与 cyclonedds 0.10.2 不兼容

**尝试过的无效方法：**
1. 设置 CYCLONEDDS_HOME 环境变量 - 无效
2. 设置 LD_LIBRARY_PATH - 无效
3. 重新编译 cyclonedds - 无效
4. pip install --no-binary :all: - 无效（仍然是 Python 版本问题）

**最终解决方法：** 使用 Python 3.8
```bash
conda create -n robot38 python=3.8 -y
conda activate robot38
# 然后重新安装所有依赖
```

---

### 错误 8：pip 使用缓存的预编译包
**错误信息：**
```
Using cached cyclonedds-0.10.2-cp313-cp313-linux_x86_64.whl
```

**原因：** pip 使用了缓存的预编译包，而不是从源码编译

**解决方法：** 清除缓存并强制从源码编译
```bash
pip cache purge
pip install cyclonedds==0.10.2 --no-binary :all: --no-cache-dir
```

---

### 错误 9：Conda 找不到 cyclonedds-python 包
**错误信息：**
```
PackagesNotFoundError: The following packages are not available from current channels:
  - cyclonedds-python
```

**原因：** conda-forge 没有 cyclonedds-python 包

**解决方法：** 放弃 conda 安装，使用 pip 从源码编译

---

## 关键经验总结

1. **Python 版本很重要**：cyclonedds 0.10.2 不支持 Python 3.13，必须使用 3.8-3.11

2. **必须从源码编译 CycloneDDS**：预编译的 wheel 包可能与系统不兼容

3. **环境变量必须正确设置**：
   - `CYCLONEDDS_HOME`：编译时需要
   - `CMAKE_PREFIX_PATH`：编译时需要
   - `LD_LIBRARY_PATH`：运行时需要

4. **网络问题用 Windows 下载绕过**：WSL2 网络不稳定时，在 Windows 下载后复制到 WSL2

5. **使用 Conda 管理 Python 版本**：比系统 Python 更灵活
