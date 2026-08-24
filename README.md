

# Franka Easy Hand-Eye Calibration (ROS2)

[English](#english) | [中文](#中文)

---

## ⚙️ System Configuration / 系统配置

<div align="center">
  <img src="scripts/fr3-L515.jpg" alt="Franka FR3 + RealSense L515" width="600"/>
  <p><em>Franka FR3 Robot Arm with Intel RealSense L515 Depth Camera</em></p>
</div>

| Component | Version / Specification |
|-----------|------------------------|
| 🤖 **Robot** | Franka FR3 |
| 💻 **OS** | Ubuntu 22.04 LTS |
| 🔧 **ROS** | ROS2 Humble Hawksbill |
| 📷 **Camera** | Intel RealSense L515 |
| 📦 **librealsense** | 2.51.x (required for L515) |

> ⚠️ **Important**: Intel RealSense L515 requires **librealsense 2.51.x**. Newer versions (2.53+) may not detect L515 correctly.
>
> ⚠️ **重要提示**: Intel RealSense L515 需要 **librealsense 2.51.x** 版本。较新版本 (2.53+) 可能无法正确检测 L515。

---

<a name="english"></a>
## English

### Overview

A complete **ROS2 Humble** hand-eye calibration toolbox specifically designed and tested for:

| Hardware | Model |
|----------|-------|
| Robot Arm | **Franka FR3** |
| Depth Camera | **Intel RealSense L515** |
| Operating System | **Ubuntu 22.04** |
| ROS Version | **ROS2 Humble** |

This package provides:

- 🎯 **Hand-Eye Calibration** - Support both eye-on-base and eye-in-hand setups using ArUco markers
- 📊 **Calibration Visualization** - Real-time RGB point cloud visualization with calibration transform applied
- 🤖 **Franka FR3 Ready** - Pre-configured for Franka FR3 robot with optimized parameters

![Calibration Visualization](scripts/calibration_visualization.gif)

### Features

| Feature | Description |
|---------|-------------|
| Eye-on-Base Calibration | Camera fixed in workspace, marker attached to end-effector |
| Eye-in-Hand Calibration | Camera mounted on end-effector, marker fixed in workspace |
| ArUco Detection | Automatic marker detection using OpenCV ArUco library |
| Point Cloud Visualization | Real-time RGB-D point cloud with calibration transform |
| ROS2 Humble Support | Full compatibility with ROS2 Humble Hawksbill on Ubuntu 22.04 |

### Tested Environment

This package has been tested on:

```
Ubuntu 22.04 LTS (Jammy Jellyfish)
├── ROS2 Humble Hawksbill
├── Franka FR3 with libfranka 0.18.x
├── Intel RealSense L515 with librealsense 2.51.1
└── Python 3.10
```

### Hardware Requirements

- **Robot**: Franka FR3 (also compatible with Franka Panda)
- **Camera**: Intel RealSense L515
  - ⚠️ **Must use librealsense 2.51.x** (newer versions do not support L515)
  - Download: [librealsense 2.51.1](https://github.com/IntelRealSense/librealsense/releases/tag/v2.51.1)
- **Marker**: ArUco marker (5x5_250 dictionary, recommended size: 5-7cm)

### Software Dependencies

```bash
# ROS2 Humble
sudo apt install ros-humble-desktop

# RealSense camera driver
sudo apt install ros-humble-realsense2-camera

# cv_bridge (required for point cloud visualization)
sudo apt install ros-humble-cv-bridge

# TF2 tools
sudo apt install ros-humble-tf2-ros ros-humble-tf2-tools

# Python dependencies
pip install open3d scipy transforms3d opencv-python

# Clone ros2_aruco (required)
cd ~/your_ws/src
git clone https://github.com/JMU-ROBOTICS-VIVA/ros2_aruco.git
```

### Installation

```bash
# Clone this repository
cd ~/your_ws/src
git clone https://github.com/yanrihong/franka_easy_handeye_ros2.git

# Clone easy_handeye2 (if not already present)
git clone https://github.com/marcoesposito1988/easy_handeye2.git

# Install dependencies
cd ~/your_ws
rosdep install -iyr --from-paths src

# Build
colcon build --packages-select easy_handeye2_msgs easy_handeye2 franka_easy_handeye2

# Source workspace
source install/setup.bash
```

### Quick Start

#### 1. Start Franka Robot

```bash
ros2 launch franka_fr3_moveit_config moveit.launch.py robot_ip:=<ROBOT_IP>
```

#### 2. Run Hand-Eye Calibration

**Eye-on-Base** (camera fixed, marker on end-effector):
```bash
ros2 launch franka_easy_handeye2 calibrate.launch.py calibration_type:=eye_on_base
```

**Eye-in-Hand** (camera on end-effector, marker fixed):
```bash
ros2 launch franka_easy_handeye2 calibrate.launch.py calibration_type:=eye_in_hand
```

#### 3. Calibration Process

1. Move robot to different poses (15-25 samples recommended)
2. Click "Take Sample" at each pose
3. Ensure large rotations between samples (up to 90°)
4. Click "Compute" to calculate calibration
5. Click "Save" to store results

#### 4. Visualize Calibration with Point Cloud

Start RealSense camera:
```bash
ros2 launch realsense2_camera rs_launch.py \
  enable_color:=true enable_depth:=true align_depth.enable:=true
```

Run visualization:
```bash
cd franka_easy_handeye_ros2/scripts
./run_pointcloud_ros2.sh -m realtime
```

### Calibration Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `calibration_type` | `eye_on_base` | `eye_on_base` or `eye_in_hand` |
| `name` | `fr3_l515_calib` | Calibration name for saving |
| `robot_base_frame` | `fr3_link0` | Robot base frame |
| `robot_effector_frame` | `fr3_link8` | End-effector frame |
| `marker_size` | `0.07` | ArUco marker size (meters) |
| `marker_id` | `0` | ArUco marker ID |

### Point Cloud Visualization Options

```bash
# Static single frame
./run_pointcloud_ros2.sh -m static

# Real-time streaming
./run_pointcloud_ros2.sh -m realtime

# Save to file
./run_pointcloud_ros2.sh -m save -o scene.ply

# Without calibration transform
./run_pointcloud_ros2.sh --no-transform
```

### Troubleshooting

| Issue | Solution |
|-------|----------|
| ArUco marker not detected | Check lighting, marker size, and camera focus |
| Robot pose not found | Verify TF tree: `ros2 run tf2_ros tf2_echo fr3_link0 fr3_link8` |
| L515 not detected | Use librealsense 2.51.x (newer versions may not support L515) |
| cv_bridge import error | Downgrade numpy: `pip install numpy==1.26.0` |

### File Structure

```
franka_easy_handeye_ros2/
├── README.md                          # This file
├── franka_easy_handeye2/              # Hand-eye calibration package
│   ├── launch/
│   │   ├── calibrate.launch.py        # Main calibration launch
│   │   ├── camera_aruco.launch.py     # Camera + ArUco test
│   │   └── publish.launch.py          # Publish calibration TF
│   ├── config/
│   │   ├── handeye_config.yaml        # Calibration config
│   │   └── aruco_parameters.yaml      # ArUco detection params
│   └── scripts/
│       └── aruco_to_tf.py             # ArUco pose to TF publisher
└── scripts/                           # Point cloud visualization
    ├── visualize_pointcloud_ros2.py   # ROS2 visualization script
    ├── run_pointcloud_ros2.sh         # Launch script
    └── visualize_pointcloud.py        # Standalone pyrealsense2 version
```

### References

- [easy_handeye2](https://github.com/marcoesposito1988/easy_handeye2)
- [ros2_aruco](https://github.com/JMU-ROBOTICS-VIVA/ros2_aruco)
- [realsense-ros](https://github.com/IntelRealSense/realsense-ros)

---

<a name="中文"></a>
## 中文

### 概述

一个完整的 **ROS2 Humble** 手眼标定工具箱，专为以下配置设计和测试：

| 硬件/软件 | 型号/版本 |
|----------|----------|
| 机械臂 | **Franka FR3** |
| 深度相机 | **Intel RealSense L515** |
| 操作系统 | **Ubuntu 22.04** |
| ROS 版本 | **ROS2 Humble** |

主要功能包括：

- 🎯 **手眼标定** - 支持 eye-on-base 和 eye-in-hand 两种标定模式，使用 ArUco 标记码
- 📊 **标定可视化** - 实时 RGB 点云可视化，应用标定变换矩阵
- 🤖 **Franka FR3 即用** - 针对 Franka FR3 机器人预配置，参数优化

![标定可视化](scripts/calibration_visualization.gif)

### 测试环境

本项目已在以下环境测试通过：

```
Ubuntu 22.04 LTS (Jammy Jellyfish)
├── ROS2 Humble Hawksbill
├── Franka FR3 + libfranka 0.18.x
├── Intel RealSense L515 + librealsense 2.51.1
└── Python 3.10
```

### 功能特性

| 功能 | 描述 |
|------|------|
| Eye-on-Base 标定 | 相机固定在工作空间，标记码安装在末端执行器 |
| Eye-in-Hand 标定 | 相机安装在末端执行器，标记码固定在工作空间 |
| ArUco 检测 | 使用 OpenCV ArUco 库自动检测标记码 |
| 点云可视化 | 实时 RGB-D 点云显示，应用标定变换 |
| ROS2 Humble 支持 | 完全兼容 Ubuntu 22.04 + ROS2 Humble Hawksbill |

### 硬件要求

- **机器人**: Franka FR3（也兼容 Franka Panda）
- **相机**: Intel RealSense L515
  - ⚠️ **必须使用 librealsense 2.51.x**（新版本不支持 L515）
  - 下载地址：[librealsense 2.51.1](https://github.com/IntelRealSense/librealsense/releases/tag/v2.51.1)
- **标记码**: ArUco 标记码（5x5_250 字典，推荐尺寸：5-7cm）

### 软件依赖

```bash
# ROS2 Humble
sudo apt install ros-humble-desktop

# RealSense 相机驱动
sudo apt install ros-humble-realsense2-camera

# TF2 工具
sudo apt install ros-humble-tf2-ros ros-humble-tf2-tools

# Python 依赖
pip install open3d scipy transforms3d opencv-python

# 克隆 ros2_aruco（必需）
cd ~/your_ws/src
git clone https://github.com/JMU-ROBOTICS-VIVA/ros2_aruco.git
```

### 安装

```bash
# 克隆本仓库
cd ~/your_ws/src
git clone https://github.com/yanrihong/franka_easy_handeye_ros2.git

# 克隆 easy_handeye2（如果尚未存在）
git clone https://github.com/marcoesposito1988/easy_handeye2.git

# 安装依赖
cd ~/your_ws
rosdep install -iyr --from-paths src

# 编译
colcon build --packages-select easy_handeye2_msgs easy_handeye2 franka_easy_handeye2

# Source 工作空间
source install/setup.bash
```

### 快速开始

#### 1. 启动 Franka 机器人

```bash
ros2 launch franka_fr3_moveit_config moveit.launch.py robot_ip:=<ROBOT_IP>
```

#### 2. 运行手眼标定

**Eye-on-Base**（相机固定，标记码在末端）：
```bash
ros2 launch franka_easy_handeye2 calibrate.launch.py calibration_type:=eye_on_base
```

**Eye-in-Hand**（相机在末端，标记码固定）：
```bash
ros2 launch franka_easy_handeye2 calibrate.launch.py calibration_type:=eye_in_hand
```

#### 3. 标定步骤

1. 移动机器人到不同位姿（建议采集 15-25 个样本）
2. 在每个位姿点击 "Take Sample" 采集样本
3. 确保样本间有大角度旋转（最大可达 90°）
4. 点击 "Compute" 计算标定结果
5. 点击 "Save" 保存标定结果

#### 4. 使用点云可视化标定结果

启动 RealSense 相机：
```bash
ros2 launch realsense2_camera rs_launch.py \
  enable_color:=true enable_depth:=true align_depth.enable:=true
```

运行可视化：
```bash
cd franka_easy_handeye_ros2/scripts
./run_pointcloud_ros2.sh -m realtime
```

### 标定参数

| 参数 | 默认值 | 描述 |
|------|--------|------|
| `calibration_type` | `eye_on_base` | `eye_on_base` 或 `eye_in_hand` |
| `name` | `fr3_l515_calib` | 标定名称，用于保存结果 |
| `robot_base_frame` | `fr3_link0` | 机器人基座坐标系 |
| `robot_effector_frame` | `fr3_link8` | 末端执行器坐标系 |
| `marker_size` | `0.07` | ArUco 标记码尺寸（米） |
| `marker_id` | `0` | ArUco 标记码 ID |

### 点云可视化选项

```bash
# 静态单帧
./run_pointcloud_ros2.sh -m static

# 实时流式
./run_pointcloud_ros2.sh -m realtime

# 保存到文件
./run_pointcloud_ros2.sh -m save -o scene.ply

# 不应用标定变换
./run_pointcloud_ros2.sh --no-transform
```

### 故障排除

| 问题 | 解决方案 |
|------|----------|
| ArUco 标记码未检测到 | 检查光照、标记码尺寸和相机对焦 |
| 找不到机器人位姿 | 验证 TF 树：`ros2 run tf2_ros tf2_echo fr3_link0 fr3_link8` |
| L515 未检测到 | 使用 librealsense 2.51.x（新版本可能不支持 L515） |
| cv_bridge 导入错误 | 降级 numpy：`pip install numpy==1.26.0` |

### 文件结构

```
franka_easy_handeye_ros2/
├── README.md                          # 本文件
├── franka_easy_handeye2/              # 手眼标定包
│   ├── launch/
│   │   ├── calibrate.launch.py        # 主标定 launch 文件
│   │   ├── camera_aruco.launch.py     # 相机 + ArUco 测试
│   │   └── publish.launch.py          # 发布标定 TF
│   ├── config/
│   │   ├── handeye_config.yaml        # 标定配置
│   │   └── aruco_parameters.yaml      # ArUco 检测参数
│   └── scripts/
│       └── aruco_to_tf.py             # ArUco 位姿转 TF 发布器
└── scripts/                           # 点云可视化脚本
    ├── visualize_pointcloud_ros2.py   # ROS2 可视化脚本
    ├── run_pointcloud_ros2.sh         # 启动脚本
    └── visualize_pointcloud.py        # 独立 pyrealsense2 版本
```

### 标定结果格式

标定结果保存在 `~/.ros/easy_handeye2/<calibration_name>.yaml`，格式如下：

```yaml
Translation
  x: 1.010910
  y: 0.107506
  z: 0.496182
Rotation
  x: -0.699191
  y: -0.588409
  z: 0.280012
  w: 0.294107
```

### 参考资料

- [easy_handeye2](https://github.com/marcoesposito1988/easy_handeye2)
- [ros2_aruco](https://github.com/JMU-ROBOTICS-VIVA/ros2_aruco)
- [realsense-ros](https://github.com/IntelRealSense/realsense-ros)
- [Hand-Eye Calibration (Tsai-Lenz 1989)](https://ieeexplore.ieee.org/document/34770)

---

## License

This project is licensed under the Apache License 2.0 - see the [LICENSE](LICENSE) file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Acknowledgments

- [easy_handeye2](https://github.com/marcoesposito1988/easy_handeye2) by Marco Esposito
- [ros2_aruco](https://github.com/JMU-ROBOTICS-VIVA/ros2_aruco) by JMU Robotics
- Intel RealSense Team for the excellent camera SDK
