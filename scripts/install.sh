#!/bin/bash
#
# Full Installation Script for Mortal Agent
# Run this after pip installing the package
#
# This script:
# 1. Initializes the agent environment
# 2. Downloads the Qwen3.5-9B model (~4GB)
# 3. Sets up systemd services for production use
#

set -e

echo "================================================"
echo "  MORTAL AGENT - Full Installation"
echo "================================================"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
USER=$(whoami)
HOME=$(eval echo ~$USER)
PYTHON=$(which python3)
BASE_DIR="$HOME/.mortal_agent"
MODELS_DIR="$BASE_DIR/models"
MODEL_URL="https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/resolve/main/Qwen3.5-9B-UD-Q3_K_XL.gguf"
MODEL_NAME="Qwen3.5-9B-UD-Q3_K_XL.gguf"
MODEL_PATH="$MODELS_DIR/$MODEL_NAME"

# Check if mortal-agent is installed
if ! command -v mortal-agent &> /dev/null; then
    echo -e "${RED}ERROR: mortal-agent not found in PATH${NC}"
    echo ""
    echo "Please install it first:"
    echo "  pip install git+https://github.com/YOUR_USERNAME/mortal-agent.git"
    echo ""
    echo "Or from source:"
    echo "  git clone https://github.com/YOUR_USERNAME/mortal-agent.git"
    echo "  cd mortal-agent"
    echo "  pip install -e ."
    exit 1
fi

echo -e "${YELLOW}Configuration:${NC}"
echo "  User: $USER"
echo "  Home: $HOME"
echo "  Python: $PYTHON"
echo "  Base directory: $BASE_DIR"
echo "  Model: $MODEL_NAME (~4GB)"
echo ""

# Ask for confirmation
read -p "Continue with installation? (y/n): " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Aborted."
    exit 1
fi

# ============================================
# Step 1: Environment Setup
# ============================================
echo ""
echo -e "${GREEN}>>> Step 1: Environment Setup${NC}"
echo "================================================"

# Create directories
mkdir -p "$BASE_DIR"
mkdir -p "$MODELS_DIR"
mkdir -p "$BASE_DIR/tools"

# Initialize via CLI
mortal-agent setup --force

echo -e "${GREEN}✓ Environment initialized${NC}"

# ============================================
# Step 2: Model Download
# ============================================
echo ""
echo -e "${GREEN}>>> Step 2: Model Download${NC}"
echo "================================================"

if [ -f "$MODEL_PATH" ]; then
    SIZE=$(stat -c%s "$MODEL_PATH" 2>/dev/null || stat -f%z "$MODEL_PATH" 2>/dev/null)
    SIZE_GB=$((SIZE / 1024 / 1024 / 1024))
    echo -e "${YELLOW}Model already exists: $MODEL_PATH${NC}"
    echo "Size: ${SIZE_GB}GB"
    read -p "Re-download? (y/n): " -n 1 -r
    echo ""
fi

if [ ! -f "$MODEL_PATH" ] || [[ $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}Downloading model (~4GB, this may take 10-30 minutes)...${NC}"
    echo "URL: $MODEL_URL"
    echo ""
    
    # Try wget first
    if command -v wget &> /dev/null; then
        wget --progress=bar:force -c -O "$MODEL_PATH" "$MODEL_URL"
    elif command -v curl &> /dev/null; then
        curl -L -C - --progress-bar -o "$MODEL_PATH" "$MODEL_URL"
    else
        echo -e "${RED}ERROR: Neither wget nor curl found!${NC}"
        echo "Install with: sudo apt install wget"
        exit 1
    fi
    
    echo -e "${GREEN}✓ Model downloaded${NC}"
fi

# Verify model
if [ -f "$MODEL_PATH" ]; then
    SIZE=$(stat -c%s "$MODEL_PATH" 2>/dev/null || stat -f%z "$MODEL_PATH" 2>/dev/null)
    if [ $SIZE -lt 1000000000 ]; then
        echo -e "${RED}WARNING: Model file seems too small. Download may have failed.${NC}"
    else
        echo -e "${GREEN}✓ Model verified ($(echo "scale=2; $SIZE/1024/1024/1024" | bc)GB)${NC}"
    fi
fi

# ============================================
# Step 3: Update Config
# ============================================
echo ""
echo -e "${GREEN}>>> Step 3: Update Configuration${NC}"
echo "================================================"

CONFIG_FILE="$BASE_DIR/config.yaml"

# Update model path in config
if [ -f "$CONFIG_FILE" ]; then
    sed -i "s|model_path:.*|model_path: \"$MODEL_PATH\"|g" "$CONFIG_FILE"
    echo -e "${GREEN}✓ Config updated with model path${NC}"
fi

# ============================================
# Step 4: Install llama-cpp-python
# ============================================
echo ""
echo -e "${GREEN}>>> Step 4: Install llama-cpp-python${NC}"
echo "================================================"

# Check if installed with server support
if ! python3 -c "import llama_cpp.server" 2>/dev/null; then
    echo -e "${YELLOW}llama-cpp-python not installed or missing server support.${NC}"
    echo ""
    read -p "Install with GPU support? (y) or CPU only? (n): " -n 1 -r
    echo ""
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "Installing with CUDA GPU support..."
        CMAKE_ARGS="-DGGML_CUDA=on" pip install llama-cpp-python[server]
    else
        echo "Installing CPU-only version..."
        pip install llama-cpp-python[server]
    fi
else
    echo -e "${GREEN}✓ llama-cpp-python already installed${NC}"
fi

# ============================================
# Step 5: Systemd Services (Optional)
# ============================================
echo ""
echo -e "${GREEN}>>> Step 5: Systemd Services (Optional)${NC}"
echo "================================================"

read -p "Install systemd services for production? (y/n): " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    SYSTEMD_DIR="$HOME/.config/systemd/user"
    mkdir -p "$SYSTEMD_DIR"
    
    # Brain service
    cat > "$SYSTEMD_DIR/mortal-brain.service" << EOF
[Unit]
Description=Mortal Agent Brain (llama.cpp server)
After=network.target

[Service]
Type=simple
ExecStart=$PYTHON -m llama_cpp.server \\
    --model $MODEL_PATH \\
    --host 127.0.0.1 \\
    --port 8000 \\
    --n_ctx 4096 \\
    --n_gpu_layers -1
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
EOF

    # Agent service
    cat > "$SYSTEMD_DIR/mortal-agent.service" << EOF
[Unit]
Description=Mortal Agent Wake Cycle
After=mortal-brain.service

[Service]
Type=oneshot
ExecStart=$(which mortal-agent) run
TimeoutStartSec=120

[Install]
WantedBy=default.target
EOF

    # Agent timer
    cat > "$SYSTEMD_DIR/mortal-agent.timer" << EOF
[Unit]
Description=Mortal Agent Wake Timer

[Timer]
OnCalendar=*:0/5
Persistent=true
RandomizedDelaySec=60

[Install]
WantedBy=timers.target
EOF

    # Reload systemd
    systemctl --user daemon-reload
    
    # Enable brain service
    systemctl --user enable mortal-brain.service
    
    # Enable agent timer
    systemctl --user enable mortal-agent.timer
    
    echo -e "${GREEN}✓ Systemd services installed${NC}"
    
    # Enable lingering
    read -p "Enable lingering (run without login)? (y/n): " -n 1 -r
    echo ""
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        sudo loginctl enable-linger $USER
        echo -e "${GREEN}✓ Lingering enabled${NC}"
    fi
fi

# ============================================
# Final Summary
# ============================================
echo ""
echo "================================================"
echo -e "${GREEN}  INSTALLATION COMPLETE!${NC}"
echo "================================================"
echo ""
echo "Quick Start:"
echo ""
echo "  # Start the brain (in a terminal/tmux)"
echo "  mortal-agent brain start"
echo ""
echo "  # In another terminal, test the agent"
echo "  mortal-agent run --task 'What time is it?'"
echo ""
echo "  # Check status"
echo "  mortal-agent status"
echo ""

if [ -d "$HOME/.config/systemd/user" ]; then
    echo "Systemd Commands:"
    echo ""
    echo "  systemctl --user start mortal-brain     # Start brain"
    echo "  systemctl --user status mortal-brain    # Check brain status"
    echo "  systemctl --user start mortal-agent.timer  # Start timer"
    echo "  journalctl --user -u mortal-agent -f    # Follow logs"
    echo ""
fi

echo "Model Management:"
echo ""
echo "  mortal-agent model list                 # List models"
echo "  mortal-agent model download             # Download another model"
echo ""
