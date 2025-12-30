# Franka Easy Handeye2 - ROS2 Hand-Eye Calibration

[English](#english) | [中文](#中文)

> 📖 **For complete documentation, see the main [README](../README.md)**
>
> 📖 **完整文档请查看主 [README](../README.md)**

---

<a name="english"></a>
## English

ROS2 hand-eye calibration package based on [easy_handeye2](https://github.com/marcoesposito1988/easy_handeye2), pre-configured for **Franka FR3** robot arm and **Intel RealSense L515** depth camera, using **ArUco** markers for calibration.

<a name="中文"></a>
## 中文

基于 [easy_handeye2](https://github.com/marcoesposito1988/easy_handeye2) 的 ROS2 手眼标定包，专门为 **Franka FR3** 机械臂和 **RealSense L515** 深度相机配置，使用 **ArUco** 标记码进行标定。

---

## Quick Start / 快速开始

```bash
# Eye-on-Base calibration / Eye-on-Base 标定
ros2 launch franka_easy_handeye2 calibrate.launch.py calibration_type:=eye_on_base

# Eye-in-Hand calibration / Eye-in-Hand 标定
ros2 launch franka_easy_handeye2 calibrate.launch.py calibration_type:=eye_in_hand
```

---

## Table of Contents / 目录

- [前置条件](#前置条件)
- [安装](#安装)
- [使用方法](#使用方法)
  - [Eye-on-Base 标定（相机固定在基座）](#eye-on-base-标定)
  - [Eye-in-Hand 标定（相机安装在末端执行器）](#eye-in-hand-标定)
- [标定步骤详解](#标定步骤详解)
- [发布标定结果](#发布标定结果)
- [配置参数](#配置参数)
- [故障排除](#故障排除)

## 前置条件

### 硬件
- Franka FR3 机械臂
- Intel Realsense L515 深度相机
- ArUco 标记码（使用 5x5_250 字典，ID 250，尺寸 5cm x 5cm）

### 软件依赖
确保已安装以下 ROS2 包：

```bash
# Realsense 相机驱动
sudo apt install ros-${ROS_DISTRO}-realsense2-camera

# ArUco 检测包 (ros2_aruco)
# 需要从源码安装
cd ~/your_ws/src
git clone https://github.com/JMU-ROBOTICS-VIVA/ros2_aruco.git

# easy_handeye2 (已在本workspace中)
# 确保 easy_handeye2 和 easy_handeye2_msgs 已在 workspace 中

# 其他依赖
sudo apt install ros-${ROS_DISTRO}-tf2-ros
sudo apt install ros-${ROS_DISTRO}-rqt-image-view
pip3 install transforms3d opencv-python
```

## 安装

```bash
# 进入工作空间
cd ~/yanrihong_ws/manipulation/instant-policy/ip_deploy/handeye/handeye_ws

# 安装依赖
rosdep install -iyr --from-paths src

# 编译
colcon build --packages-select easy_handeye2_msgs easy_handeye2 franka_easy_handeye2

# Source 工作空间
source install/setup.bash
```

## 使用方法

### ArUco 标记码规格

本配置使用的 ArUco 标记码规格：

1. **标记规格**：
   - 字典类型：`DICT_5X5_250`
   - 标记 ID：`250`
   - 尺寸：**5cm x 5cm**（务必精确测量打印后的实际尺寸）

2. **在线生成（如需重新打印）**：
   - 访问 https://chev.me/arucogen/
   - 选择 Dictionary: 5x5 (250)
   - 输入 Marker ID: 250
   - 设置 Marker size: 50 mm
   - 下载并打印

### Eye-on-Base 标定

**场景**：相机固定在机器人基座附近（不随机器人运动），ArUco 标记码固定在机械臂末端执行器上。

#### 步骤 1：启动 Franka 机械臂

首先确保机器人控制器已启动，并且机器人的 TF 正在发布：

```bash
# 启动你的 Franka FR3 控制器（根据你的实际配置调整）
# 例如使用 franka_ros2：
ros2 launch franka_bringup franka.launch.py robot_ip:=<ROBOT_IP>
```

#### 步骤 2：将 ArUco 标记码固定到末端执行器

将打印的 ArUco 标记码牢固地固定到机械臂末端执行器上，确保标记平整且朝向相机。

#### 步骤 3：启动标定程序

```bash
ros2 launch franka_easy_handeye2 calibrate.launch.py calibration_type:=eye_on_base
```

**可选参数**：
```bash
ros2 launch franka_easy_handeye2 calibrate.launch.py \
    calibration_type:=eye_on_base \
    name:=my_calibration \
    robot_base_frame:=fr3_link0 \
    robot_effector_frame:=fr3_link8 \
    marker_size:=0.133 \
    marker_id:=0
```

### Eye-in-Hand 标定

**场景**：相机安装在机械臂末端执行器上（随机器人运动），ArUco 标记码固定在工作台上。

```bash
ros2 launch franka_easy_handeye2 calibrate.launch.py calibration_type:=eye_in_hand
```

## 标定步骤详解

### 1. 检查 TF 树

启动标定程序后，使用 RViz 或命令行检查 TF 树是否正确：

```bash
# 查看 TF 树
ros2 run tf2_tools view_frames

# 检查特定变换
ros2 run tf2_ros tf2_echo fr3_link0 fr3_link8
ros2 run tf2_ros tf2_echo camera_color_optical_frame aruco_marker
```

确保以下帧存在：
- `fr3_link0` (机器人基座)
- `fr3_link8` (末端执行器)
- `camera_color_optical_frame` (相机光学帧)
- `aruco_marker` (ArUco 标记帧)

### 2. 使用 GUI 采集样本

启动后会弹出 RQt 标定界面：

1. **检查绿色指示**：确保 "robot pose" 和 "tracking" 两个指示灯都是绿色，表示可以检测到机器人位姿和标记。

2. **移动机器人**：手动或通过控制器移动机器人到不同位姿。建议：
   - 采集 **15-25** 个样本点
   - 每次移动时**旋转末端执行器**（绕 X、Y、Z 轴各方向旋转，最大可达 90°）
   - 保持标记始终在相机视野中
   - 尽量覆盖工作空间的不同区域

3. **点击 "Take sample"**：在每个位姿稳定后点击采集样本。

4. **计算标定**：采集足够样本后，点击 "Compute" 计算标定矩阵。

5. **保存标定**：如果结果满意，点击 "Save" 保存标定结果。

### 3. 标定技巧

为获得更高精度，请注意：

- **最大化旋转**：每个位姿间的旋转角度要尽量大
- **最小化距离**：标记尽量靠近相机
- **冗余样本**：采集更多样本可以提高精度
- **相机内参**：确保相机已正确标定（Realsense 出厂已标定）
- **避免快速移动**：在采样时确保机器人完全静止

## 发布标定结果

标定完成后，在其他程序中使用标定结果：

```bash
ros2 launch franka_easy_handeye2 publish.launch.py name:=fr3_l515_calib
```

这将持续发布标定的 TF 变换。

### 在其他 Launch 文件中使用

```python
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    # 包含标定发布
    publish_calibration = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('franka_easy_handeye2'),
                        'launch', 'publish.launch.py')
        ),
        launch_arguments={'name': 'fr3_l515_calib'}.items()
    )
    
    return LaunchDescription([
        publish_calibration,
        # ... 其他节点
    ])
```

## 配置参数

### calibrate.launch.py 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `calibration_type` | `eye_on_base` | 标定类型：`eye_on_base` 或 `eye_in_hand` |
| `name` | `fr3_l515_calib` | 标定名称，用于保存和加载结果 |
| `robot_base_frame` | `fr3_link0` | 机器人基座坐标系 |
| `robot_effector_frame` | `fr3_link8` | 末端执行器坐标系 |
| `tracking_base_frame` | `camera_color_optical_frame` | 相机光学坐标系 |
| `tracking_marker_frame` | `aruco_marker` | ArUco 标记坐标系 |
| `marker_size` | `0.05` | ArUco 标记尺寸（米，5cm） |
| `aruco_dictionary` | `DICT_5X5_250` | ArUco 字典类型（5x5） |
| `marker_id` | `250` | 要检测的 ArUco 标记 ID |
| `launch_camera` | `true` | 是否启动相机节点 |
| `launch_aruco` | `true` | 是否启动 ArUco 检测节点 |

### 标定结果存储位置

标定结果保存在：
```
~/.ros/easy_handeye2/<calibration_name>.yaml
```

## 故障排除

### 问题 1：看不到 ArUco 标记

**症状**：`tracking` 指示灯为红色

**解决方案**：
1. 检查相机是否正常工作：
   ```bash
   ros2 topic echo /camera/color/image_raw
   ```
2. 检查 ArUco 检测：
   ```bash
   ros2 topic echo /aruco/markers
   ```
3. 确保标记在相机视野中且光照充足
4. 检查 `marker_size` 参数是否与实际打印尺寸一致

### 问题 2：看不到机器人位姿

**症状**：`robot pose` 指示灯为红色

**解决方案**：
1. 确保机器人控制器已启动
2. 检查 TF：
   ```bash
   ros2 run tf2_ros tf2_echo fr3_link0 fr3_link8
   ```
3. 确认 `robot_base_frame` 和 `robot_effector_frame` 参数正确

### 问题 3：标定结果不准确

**解决方案**：
1. 增加样本数量（至少 15 个）
2. 增加样本间的旋转角度
3. 确保采样时机器人完全静止
4. 检查 ArUco 标记是否平整
5. 验证标记尺寸测量的精确性

### 问题 4：找不到 ros2_aruco 包

**解决方案**：
```bash
cd ~/your_ws/src
git clone https://github.com/JMU-ROBOTICS-VIVA/ros2_aruco.git
cd ..
colcon build
```

## 测试相机和 ArUco 检测

在正式标定前，可以先测试相机和 ArUco 检测是否正常：

```bash
ros2 launch franka_easy_handeye2 camera_aruco.launch.py
```

这会启动相机和 ArUco 检测节点，并打开图像查看器显示检测结果。

## 文件结构

```
franka_easy_handeye2/
├── CMakeLists.txt
├── package.xml
├── README.md
├── config/
│   ├── aruco_parameters.yaml    # ArUco 检测参数
│   └── handeye_config.yaml      # 手眼标定配置
├── launch/
│   ├── calibrate.launch.py      # 主标定 launch 文件
│   ├── camera_aruco.launch.py   # 相机+ArUco 测试 launch
│   └── publish.launch.py        # 发布标定结果 launch
└── scripts/
    └── aruco_to_tf.py           # ArUco 位姿转 TF 节点
```

## 参考资料

- [easy_handeye2 GitHub](https://github.com/marcoesposito1988/easy_handeye2)
- [ros2_aruco GitHub](https://github.com/JMU-ROBOTICS-VIVA/ros2_aruco)
- [Realsense ROS2](https://github.com/IntelRealSense/realsense-ros)
- [Hand-Eye Calibration (Tsai-Lenz 1989)](https://ieeexplore.ieee.org/document/34770)

