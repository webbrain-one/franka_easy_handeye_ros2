#!/bin/bash
# RGB点云可视化启动脚本
# 在conda环境ip_env中运行点云可视化

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CALIBRATION_FILE="${SCRIPT_DIR}/../result-12-29.yaml"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   RGB点云可视化工具 - 手眼标定应用   ${NC}"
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

# 检查依赖
echo -e "${YELLOW}[INFO] 检查依赖...${NC}"
python -c "import open3d" 2>/dev/null || {
    echo -e "${RED}[ERROR] open3d 未安装${NC}"
    echo -e "${YELLOW}安装: pip install open3d${NC}"
    exit 1
}

python -c "import pyrealsense2" 2>/dev/null || {
    echo -e "${RED}[ERROR] pyrealsense2 未安装${NC}"
    echo -e "${YELLOW}安装: pip install pyrealsense2${NC}"
    exit 1
}

python -c "import scipy" 2>/dev/null || {
    echo -e "${RED}[ERROR] scipy 未安装${NC}"
    echo -e "${YELLOW}安装: pip install scipy${NC}"
    exit 1
}

echo -e "${GREEN}[OK] 所有依赖已安装${NC}"

# 检查标定文件
if [ -f "${CALIBRATION_FILE}" ]; then
    echo -e "${GREEN}[OK] 标定文件: ${CALIBRATION_FILE}${NC}"
else
    echo -e "${YELLOW}[WARN] 标定文件不存在: ${CALIBRATION_FILE}${NC}"
    echo -e "${YELLOW}       将使用单位变换矩阵${NC}"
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
    echo "  --width WIDTH         图像宽度 [默认: 640]"
    echo "  --height HEIGHT       图像高度 [默认: 480]"
    echo "  --fps FPS             帧率 [默认: 30]"
    echo "  --depth-min MIN       最小深度 (m) [默认: 0.1]"
    echo "  --depth-max MAX       最大深度 (m) [默认: 3.0]"
    echo "  -h, --help            显示帮助信息"
    echo ""
    echo -e "${BLUE}示例:${NC}"
    echo "  $0                              # 静态单帧可视化"
    echo "  $0 -m realtime                  # 实时可视化"
    echo "  $0 -m save -o scene.ply         # 保存点云到文件"
    echo "  $0 --no-transform               # 不应用标定变换"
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
python "${SCRIPT_DIR}/visualize_pointcloud.py" \
    --calibration "${CALIBRATION_FILE}" \
    --mode "${MODE}" \
    ${EXTRA_ARGS}

echo ""
echo -e "${GREEN}[INFO] 可视化完成${NC}"

