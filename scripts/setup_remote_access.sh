#!/bin/bash
#
# Remote Access Setup for Mortal Agent
# Configures the laptop for remote chat access from another machine
#
# This script:
# 1. Sets up SSH server
# 2. Configures the Brain to accept remote connections
# 3. Creates helper scripts for remote access
#

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

# Configuration
LAPTOP_USER=$(whoami)
LAPTOP_HOST=$(hostname)
LAPTOP_IP=$(hostname -I | awk '{print $1}')
BASE_DIR="$HOME/.mortal_agent"

echo -e "${CYAN}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║     MORTAL AGENT - Remote Access Setup                     ║${NC}"
echo -e "${CYAN}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${YELLOW}Current Configuration:${NC}"
echo "  User: $LAPTOP_USER"
echo "  Hostname: $LAPTOP_HOST"
echo "  IP Address: $LAPTOP_IP"
echo "  Base Directory: $BASE_DIR"
echo ""

# ============================================
# Step 1: SSH Server Setup
# ============================================
echo -e "${GREEN}>>> Step 1: SSH Server Setup${NC}"
echo "================================================"

if command -v sshd &> /dev/null; then
    echo -e "${GREEN}✓ SSH server is installed${NC}"
else
    echo -e "${YELLOW}Installing SSH server...${NC}"
    sudo apt update
    sudo apt install -y openssh-server
fi

# Enable and start SSH
if sudo systemctl is-active --quiet ssh; then
    echo -e "${GREEN}✓ SSH server is running${NC}"
else
    echo "Starting SSH server..."
    sudo systemctl enable ssh
    sudo systemctl start ssh
    echo -e "${GREEN}✓ SSH server started${NC}"
fi

# ============================================
# Step 2: Configure Brain for Remote Access
# ============================================
echo ""
echo -e "${GREEN}>>> Step 2: Configure Brain for Remote Access${NC}"
echo "================================================"

# Update config to bind to all interfaces
CONFIG_FILE="$BASE_DIR/config.yaml"
if [ -f "$CONFIG_FILE" ]; then
    echo -e "${YELLOW}Updating Brain host to 0.0.0.0 for remote access...${NC}"
    sed -i 's/host: "127.0.0.1"/host: "0.0.0.0"/g' "$CONFIG_FILE"
    echo -e "${GREEN}✓ Config updated${NC}"
else
    echo -e "${RED}Config file not found. Run 'mortal-agent setup' first.${NC}"
fi

# ============================================
# Step 3: Create tmux helper script
# ============================================
echo ""
echo -e "${GREEN}>>> Step 3: Creating Helper Scripts${NC}"
echo "================================================"

# Create brain start script with tmux
cat > "$BASE_DIR/start_brain_tmux.sh" << 'SCRIPT'
#!/bin/bash
# Start Brain in a tmux session

SESSION="mortal-brain"

# Check if session exists
if tmux has-session -t $SESSION 2>/dev/null; then
    echo "Brain session already running. Attach with: tmux attach -t $SESSION"
    exit 0
fi

# Create new session and run brain
tmux new-session -d -s $SESSION -x 200 -y 50
tmux send-keys -t $SESSION "mortal-agent brain start" C-m

echo "Brain started in tmux session '$SESSION'"
echo "Attach with: tmux attach -t $SESSION"
echo "Detach with: Ctrl+B then D"
SCRIPT

# Create chat start script with tmux
cat > "$BASE_DIR/start_chat_tmux.sh" << 'SCRIPT'
#!/bin/bash
# Start Chat in a tmux session

SESSION="mortal-chat"

# Check if session exists
if tmux has-session -t $SESSION 2>/dev/null; then
    echo "Chat session already running. Attach with: tmux attach -t $SESSION"
    exit 0
fi

# Create new session with large scrollback
tmux new-session -d -s $SESSION -x 200 -y 5000
tmux send-keys -t $SESSION "mortal-agent chat" C-m

echo "Chat started in tmux session '$SESSION'"
echo "Attach with: tmux attach -t $SESSION"
echo "Detach with: Ctrl+B then D"
SCRIPT

# Create attach script
cat > "$BASE_DIR/attach_chat.sh" << 'SCRIPT'
#!/bin/bash
# Attach to chat session

if tmux has-session -t mortal-chat 2>/dev/null; then
    tmux attach -t mortal-chat
else
    echo "No chat session found. Start with: mortal-agent chat"
    echo "Or use: ~/start_chat_tmux.sh"
fi
SCRIPT

chmod +x "$BASE_DIR"/*.sh 2>/dev/null || true

echo -e "${GREEN}✓ Created helper scripts:${NC}"
echo "  $BASE_DIR/start_brain_tmux.sh"
echo "  $BASE_DIR/start_chat_tmux.sh"
echo "  $BASE_DIR/attach_chat.sh"

# ============================================
# Step 4: Create remote access script for desktop
# ============================================
echo ""
echo -e "${GREEN}>>> Step 4: Creating Desktop Connection Script${NC}"
echo "================================================"

cat > "$BASE_DIR/connect_from_desktop.sh" << SCRIPT
#!/bin/bash
# Run this script from your main desktop to connect to the agent
# Copy this file to your desktop

LAPTOP_IP="$LAPTOP_IP"
LAPTOP_USER="$LAPTOP_USER"

echo "Connecting to Mortal Agent on \$LAPTOP_IP..."
echo ""

# Option 1: Direct SSH with chat
# ssh \$LAPTOP_USER@\$LAPTOP_IP -t "mortal-agent chat"

# Option 2: Attach to existing tmux chat session
ssh \$LAPTOP_USER@\$LAPTOP_IP -t "tmux attach -t mortal-chat 2>/dev/null || mortal-agent chat"

# Option 3: Port forward Brain and run chat locally
# ssh -L 8000:127.0.0.1:8000 \$LAPTOP_USER@\$LAPTOP_IP -N &
# Then run: mortal-agent chat (on desktop)
SCRIPT

chmod +x "$BASE_DIR/connect_from_desktop.sh" 2>/dev/null || true

echo -e "${GREEN}✓ Created desktop connection script:${NC}"
echo "  $BASE_DIR/connect_from_desktop.sh"
echo ""
echo -e "${YELLOW}Copy this to your desktop and run it to connect:${NC}"
echo "  scp $BASE_DIR/connect_from_desktop.sh ~/Desktop/"
echo "  ~/connect_from_desktop.sh"

# ============================================
# Step 5: Firewall configuration
# ============================================
echo ""
echo -e "${GREEN}>>> Step 5: Firewall Configuration${NC}"
echo "================================================"

if command -v ufw &> /dev/null; then
    if sudo ufw status | grep -q "active"; then
        echo -e "${YELLOW}UFW is active. Adding rules...${NC}"
        sudo ufw allow ssh
        sudo ufw allow 8000/tcp comment 'Mortal Brain'
        echo -e "${GREEN}✓ Firewall rules added${NC}"
    else
        echo -e "${YELLOW}UFW is installed but not active.${NC}"
        echo "To enable firewall later, run:"
        echo "  sudo ufw enable"
        echo "  sudo ufw allow ssh"
        echo "  sudo ufw allow 8000/tcp"
    fi
else
    echo -e "${YELLOW}UFW not installed. If you have another firewall, allow:${NC}"
    echo "  Port 22 (SSH)"
    echo "  Port 8000 (Brain)"
fi

# ============================================
# Final Summary
# ============================================
echo ""
echo -e "${CYAN}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║              SETUP COMPLETE!                               ║${NC}"
echo -e "${CYAN}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${BOLD}ON THE LAPTOP (Agent Host):${NC}"
echo ""
echo "  1. Start the Brain in background:"
echo -e "     ${GREEN}~/start_brain_tmux.sh${NC}"
echo ""
echo "  2. Start the chat session:"
echo -e "     ${GREEN}~/start_chat_tmux.sh${NC}"
echo ""
echo "  3. Or start both manually:"
echo "     mortal-agent brain start  # In one terminal"
echo "     mortal-agent chat         # In another terminal"
echo ""

echo -e "${BOLD}ON YOUR DESKTOP (Client):${NC}"
echo ""
echo -e "${YELLOW}Option A: Direct SSH Chat${NC}"
echo "  ssh $LAPTOP_USER@$LAPTOP_IP -t \"mortal-agent chat\""
echo ""
echo -e "${YELLOW}Option B: Attach to tmux session (persistent chat)${NC}"
echo "  ssh $LAPTOP_USER@$LAPTOP_IP -t \"tmux attach -t mortal-chat\""
echo ""
echo -e "${YELLOW}Option C: Port Forward + Local Chat${NC}"
echo "  # Forward the Brain port:"
echo "  ssh -L 8000:127.0.0.1:8000 $LAPTOP_USER@$LAPTOP_IP -N &"
echo "  # Then run chat locally:"
echo "  mortal-agent chat"
echo ""
echo -e "${YELLOW}Option D: Use the connection script${NC}"
echo "  # Copy script to desktop:"
echo "  scp $BASE_DIR/connect_from_desktop.sh ~/Desktop/"
echo "  # Run it:"
echo "  ~/Desktop/connect_from_desktop.sh"
echo ""

echo -e "${BOLD}IP Address:${NC} $LAPTOP_IP"
echo -e "${BOLD}SSH Command:${NC} ssh $LAPTOP_USER@$LAPTOP_IP"
echo ""

# Save connection info
cat > "$BASE_DIR/remote_connection_info.txt" << INFO
Mortal Agent Remote Connection Info
===================================

Laptop IP: $LAPTOP_IP
Username: $LAPTOP_USER
Brain Port: 8000

Quick Connect Commands:
-----------------------

From your desktop:

# Simple SSH chat:
ssh $LAPTOP_USER@$LAPTOP_IP -t "mortal-agent chat"

# Attach to persistent tmux session:
ssh $LAPTOP_USER@$LAPTOP_IP -t "tmux attach -t mortal-chat"

# Port forward Brain (run in background):
ssh -L 8000:127.0.0.1:8000 $LAPTOP_USER@$LAPTOP_IP -N

Tmux Commands:
--------------
Start new session:  tmux new -s mortal-chat
Detach:             Ctrl+B then D
Attach:             tmux attach -t mortal-chat
List sessions:      tmux ls
Kill session:       tmux kill-session -t mortal-chat

Chat Commands (inside mortal-agent chat):
-----------------------------------------
/help      - Show available commands
/quit      - Exit chat
/history   - View chat history
/status    - Check Brain status
/tools     - List available tools
INFO

echo -e "${GREEN}Connection info saved to: $BASE_DIR/remote_connection_info.txt${NC}"
echo ""
