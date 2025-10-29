#!/bin/bash
# ============================================
# GPU VRAM Sync - Quick Start (Linux/macOS)
# ============================================

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo ""
echo "========================================"
echo "  GPU VRAM Sync - Quick Start"
echo "========================================"
echo ""

# Check Python installation
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}[ERROR]${NC} Python 3 is not installed!"
    echo "Please install Python 3.8 or newer"
    exit 1
fi

echo -e "${GREEN}[1/5]${NC} Python detected..."
python3 --version

# Check if venv exists
if [ ! -d "venv" ]; then
    echo ""
    echo -e "${GREEN}[2/5]${NC} Creating virtual environment..."
    python3 -m venv venv
else
    echo ""
    echo -e "${GREEN}[2/5]${NC} Virtual environment already exists..."
fi

# Activate venv
echo ""
echo -e "${GREEN}[3/5]${NC} Activating virtual environment..."
source venv/bin/activate

# Install requirements
echo ""
echo -e "${GREEN}[4/5]${NC} Installing requirements..."
echo "This may take a few minutes..."
pip install -r requirements.txt

# Check NVIDIA drivers
echo ""
echo -e "${GREEN}[5/5]${NC} Checking NVIDIA drivers..."
if ! command -v nvidia-smi &> /dev/null; then
    echo -e "${YELLOW}[WARNING]${NC} NVIDIA drivers not detected!"
    echo "Please install NVIDIA drivers from: https://www.nvidia.com/Download/index.aspx"
    echo ""
    echo "The program will run in simulation mode."
    sleep 3
fi

# Done
echo ""
echo "========================================"
echo "  Setup Complete!"
echo "========================================"
echo ""
echo "What would you like to do?"
echo ""
echo "1. Run Main Program (GUI)"
echo "2. Run Sync Server (for remote GPU)"
echo "3. Start Docker Compose"
echo "4. Exit"
echo ""

read -p "Enter your choice (1-4): " choice

case $choice in
    1)
        echo ""
        echo "Starting Main Program..."
        python3 gpu_vram_sync_module.py
        ;;
    2)
        echo ""
        read -p "Enter port (default 9090): " port
        port=${port:-9090}
        echo "Starting Sync Server on port $port..."
        python3 sync_server.py --port $port
        ;;
    3)
        echo ""
        echo "Starting Docker Compose..."
        docker-compose up -d
        echo ""
        echo "Services started!"
        echo "Grafana: http://localhost:3000 (admin/admin)"
        echo "Prometheus: http://localhost:9091"
        read -p "Press Enter to continue..."
        ;;
    *)
        echo ""
        echo "Goodbye!"
        ;;
esac

echo ""
