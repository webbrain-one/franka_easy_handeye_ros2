#!/bin/bash
# RGB点云可视化启动脚本 (ROS2版本)
# 通过ROS2订阅RealSense相机话题获取数据

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CALIBRATION_FILE="${SCRIPT_DIR}/../result-12-29.yaml"
WS_DIR="${SCRIPT_DIR}/../.."

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  RGB点云可视化工具 (ROS2版本)        ${NC}"
echo -e "${BLUE}========================================${NC}"

# 检查conda是否可用
if ! command -v conda &> /dev/null; then
    echo -e "${RED}[ERROR] conda 未安装或未在PATH中${NC}"
    exit 1
fi

# 初始化conda
CONDA_BASE=$(conda info --base)
source "${CONDA_BASE}/etc/profile.d/conda.sh"

# 激活conda环境
echo -e "${YELLOW}[INFO] 激活conda环境: ip_env${NC}"
conda activate ip_env

# Source ROS2
echo -e "${YELLOW}[INFO] 配置ROS2环境...${NC}"
source /opt/ros/humble/setup.bash

# 修复conda与ROS2的库冲突
# 让conda使用系统的libstdc++和libtiff而不是自带的
export LD_PRELOAD="/usr/lib/x86_64-linux-gnu/libstdc++.so.6:/usr/lib/x86_64-linux-gnu/libtiff.so.5"
echo -e "${GREEN}[OK] 已设置LD_PRELOAD解决库兼容性问题${NC}"

# Source 工作空间（如果存在）
if [ -f "${WS_DIR}/install/setup.bash" ]; then
    source "${WS_DIR}/install/setup.bash"
    echo -e "${GREEN}[OK] 已加载工作空间${NC}"
fi

# 检查依赖
echo -e "${YELLOW}[INFO] 检查依赖...${NC}"
python -c "import open3d" 2>/dev/null || {
    echo -e "${RED}[ERROR] open3d 未安装${NC}"
    echo -e "${YELLOW}安装: pip install open3d${NC}"
    exit 1
}

python -c "import rclpy" 2>/dev/null || {
    echo -e "${RED}[ERROR] rclpy 未安装${NC}"
    echo -e "${YELLOW}需要ROS2 Humble环境${NC}"
    exit 1
}

python -c "import cv_bridge" 2>/dev/null || {
    echo -e "${RED}[ERROR] cv_bridge 未安装${NC}"
    echo -e "${YELLOW}安装: sudo apt install ros-humble-cv-bridge${NC}"
    exit 1
}

echo -e "${GREEN}[OK] 所有依赖已安装${NC}"

# 检查标定文件
if [ -f "${CALIBRATION_FILE}" ]; then
    echo -e "${GREEN}[OK] 标定文件: ${CALIBRATION_FILE}${NC}"
else
    echo -e "${YELLOW}[WARN] 标定文件不存在: ${CALIBRATION_FILE}${NC}"
fi

# 检查RealSense话题
echo -e "${YELLOW}[INFO] 检查RealSense相机话题...${NC}"
CAMERA_TOPIC=$(ros2 topic list 2>/dev/null | grep -c "/camera/color/image_raw" || true)
if [ "$CAMERA_TOPIC" -eq 0 ]; then
    echo -e "${YELLOW}[WARN] 未检测到RealSense相机话题${NC}"
    echo -e "${YELLOW}       请先启动相机节点:${NC}"
    echo -e "${BLUE}       ros2 launch realsense2_camera rs_launch.py \\${NC}"
    echo -e "${BLUE}         enable_color:=true enable_depth:=true \\${NC}"
    echo -e "${BLUE}         align_depth.enable:=true${NC}"
    echo ""
    read -p "是否继续运行? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
else
    echo -e "${GREEN}[OK] 检测到RealSense相机话题${NC}"
fi

# 帮助信息
show_help() {
    echo ""
    echo -e "${BLUE}使用方法:${NC}"
    echo "  $0 [选项]"
    echo ""
    echo -e "${BLUE}选项:${NC}"
    echo "  -m, --mode MODE       可视化模式 (static/realtime/save) [默认: static]"
    echo "  -c, --calibration     标定文件路径"
    echo "  -o, --output          保存模式下的输出文件名 [默认: pointcloud.ply]"
    echo "  --no-transform        不应用标定变换"
    echo "  --depth-scale SCALE   深度缩放因子 [默认: 0.001]"
    echo "  -h, --help            显示帮助信息"
    echo ""
    echo -e "${BLUE}示例:${NC}"
    echo "  $0                              # 静态单帧可视化"
    echo "  $0 -m realtime                  # 实时可视化"
    echo "  $0 -m save -o scene.ply         # 保存点云到文件"
    echo ""
    echo -e "${BLUE}启动相机节点:${NC}"
    echo "  ros2 launch realsense2_camera rs_launch.py \\"
    echo "    enable_color:=true enable_depth:=true align_depth.enable:=true"
    echo ""
}

# 解析参数
MODE="static"
EXTRA_ARGS=""

while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        -m|--mode)
            MODE="$2"
            shift 2
            ;;
        -c|--calibration)
            CALIBRATION_FILE="$2"
            shift 2
            ;;
        *)
            EXTRA_ARGS="${EXTRA_ARGS} $1"
            shift
            ;;
    esac
done

echo ""
echo -e "${YELLOW}[INFO] 可视化模式: ${MODE}${NC}"
echo -e "${YELLOW}[INFO] 启动点云可视化...${NC}"
echo ""

# 运行Python脚本
python "${SCRIPT_DIR}/visualize_pointcloud_ros2.py" \
    --calibration "${CALIBRATION_FILE}" \
    --mode "${MODE}" \
    ${EXTRA_ARGS}

echo ""
echo -e "${GREEN}[INFO] 可视化完成${NC}"

