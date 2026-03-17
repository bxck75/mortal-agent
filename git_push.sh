#!/bin/bash
#
# Git Push Script for Mortal Agent
# Creates a new GitHub repository and pushes the project
#
# Prerequisites:
#   1. GitHub CLI (gh) installed and authenticated
#      - Install: https://cli.github.com/
#      - Auth: gh auth login
#   OR
#   2. GitHub personal access token
#
# Usage:
#   ./git_push.sh [repository_name] [--public|--private]
#
# Examples:
#   ./git_push.sh mortal-agent --public
#   ./git_push.sh my-agent --private
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo -e "${BLUE}================================================${NC}"
echo -e "${BLUE}  MORTAL AGENT - GitHub Repository Creator${NC}"
echo -e "${BLUE}================================================${NC}"
echo ""

# Parse arguments
REPO_NAME="${1:-mortal-agent}"
VISIBILITY="${2:---public}"

if [[ "$VISIBILITY" != "--public" && "$VISIBILITY" != "--private" ]]; then
    VISIBILITY="--public"
fi

echo -e "${YELLOW}Configuration:${NC}"
echo "  Repository: $REPO_NAME"
echo "  Visibility: ${VISIBILITY#--}"
echo ""

# Check if we're already in a git repo
if [ -d ".git" ]; then
    echo -e "${YELLOW}Git repository already initialized.${NC}"
else
    echo -e "${GREEN}>>> Initializing git repository...${NC}"
    git init
    echo -e "${GREEN}✓ Git initialized${NC}"
fi

# Check for .gitignore
if [ ! -f ".gitignore" ]; then
    echo -e "${YELLOW}>>> Creating .gitignore...${NC}"
    cat > .gitignore << 'GITIGNORE'
# Byte-compiled / optimized / DLL files
__pycache__/
*.py[cod]
*$py.class

# Distribution / packaging
build/
dist/
*.egg-info/
.eggs/

# Virtual environments
.env
.venv
venv/
ENV/

# IDE
.idea/
.vscode/
*.swp
*~

# Testing
.pytest_cache/
.coverage
htmlcov/

# Mortal Agent specific
.mortal_agent/
*.jsonl
cron.log

# Model files (too large for git)
*.gguf
*.bin

# OS files
.DS_Store
Thumbs.db
GITIGNORE
    echo -e "${GREEN}✓ .gitignore created${NC}"
fi

# Add all files
echo -e "${GREEN}>>> Staging files...${NC}"
git add -A

# Show what will be committed
echo ""
echo -e "${YELLOW}Files to be committed:${NC}"
git status --short
echo ""

# Ask for confirmation
read -p "Continue with commit and push? (y/n): " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${RED}Aborted.${NC}"
    exit 1
fi

# Commit
echo -e "${GREEN}>>> Committing files...${NC}"
git commit -m "Initial commit: Mortal Agent v1.0.0

Features:
- Mortal Architecture: Ephemeral execution for minimal resource usage
- Log-Structured Memory: JSONL-based with tail/grep efficiency
- NOP Optimization: Only records meaningful actions
- ToolSmith: Self-evolving tool creation capability
- Project Management: State machine for R&D initiatives
- Model Management: Download and manage GGUF models
- Systemd Integration: Production-ready deployment
- Comprehensive CLI: 18+ commands for full control

Optimized for 8GB RAM systems with Qwen3.5-9B model support."

echo -e "${GREEN}✓ Files committed${NC}"

# Check for GitHub CLI
if command -v gh &> /dev/null; then
    echo -e "${GREEN}>>> GitHub CLI found. Creating repository...${NC}"
    
    # Check if authenticated
    if gh auth status &> /dev/null; then
        echo -e "${GREEN}✓ GitHub CLI authenticated${NC}"
        
        # Create repository
        echo -e "${GREEN}>>> Creating GitHub repository: $REPO_NAME${NC}"
        gh repo create "$REPO_NAME" $VISIBILITY --source=. --remote=origin --push
        
        echo ""
        echo -e "${GREEN}================================================${NC}"
        echo -e "${GREEN}  SUCCESS! Repository created and pushed!${NC}"
        echo -e "${GREEN}================================================${NC}"
        echo ""
        echo -e "Repository URL: $(git remote get-url origin)"
        echo ""
        echo "Users can now install with:"
        echo -e "  ${BLUE}pip install git+$(git remote get-url origin)${NC}"
        echo ""
        
    else
        echo -e "${RED}✗ GitHub CLI not authenticated.${NC}"
        echo "Run: gh auth login"
        exit 1
    fi
    
else
    echo -e "${YELLOW}GitHub CLI not found. Using manual method...${NC}"
    echo ""
    echo -e "${YELLOW}>>> Creating repository on GitHub...${NC}"
    echo ""
    echo "Please follow these steps:"
    echo ""
    echo "1. Go to: https://github.com/new"
    echo "2. Create repository: $REPO_NAME (${VISIBILITY#--})"
    echo "3. Do NOT initialize with README/gitignore/license"
    echo "4. After creation, run these commands:"
    echo ""
    echo "   git remote add origin https://github.com/YOUR_USERNAME/$REPO_NAME.git"
    echo "   git branch -M main"
    echo "   git push -u origin main"
    echo ""
    
    # Ask if they want to provide the URL now
    read -p "Have you created the repo? Enter the URL (or press Enter to skip): " REPO_URL
    
    if [ -n "$REPO_URL" ]; then
        echo -e "${GREEN}>>> Adding remote and pushing...${NC}"
        git remote add origin "$REPO_URL"
        git branch -M main
        git push -u origin main
        
        echo ""
        echo -e "${GREEN}================================================${NC}"
        echo -e "${GREEN}  SUCCESS! Code pushed to GitHub!${NC}"
        echo -e "${GREEN}================================================${NC}"
        echo ""
        echo "Users can now install with:"
        echo -e "  ${BLUE}pip install git+$REPO_URL${NC}"
        echo ""
    fi
fi

# Print summary
echo -e "${BLUE}================================================${NC}"
echo -e "${BLUE}  Installation Instructions for Users${NC}"
echo -e "${BLUE}================================================${NC}"
echo ""
echo "Install from GitHub:"
echo "  pip install git+https://github.com/USERNAME/$REPO_NAME.git"
echo ""
echo "Or clone and install:"
echo "  git clone https://github.com/USERNAME/$REPO_NAME.git"
echo "  cd $REPO_NAME"
echo "  pip install -e ."
echo ""
echo "Setup:"
echo "  mortal-agent setup --download-model"
echo "  mortal-agent brain start"
echo "  mortal-agent run"
echo ""
