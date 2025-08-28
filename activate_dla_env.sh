#!/bin/bash
# Activation script for dla_env virtual environment

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"

# Activate the virtual environment
source "$SCRIPT_DIR/dla_env/bin/activate"

# Display environment info
echo "🚀 DLA Environment Activated!"
echo "📍 Location: $SCRIPT_DIR/dla_env"
echo "🐍 Python version: $(python --version)"
echo "📦 WhisperX version: $(python -c 'import whisperx; print(whisperx.__version__)' 2>/dev/null || echo 'Available')"
echo ""
echo "To deactivate, run: deactivate"
echo "To use WhisperX, you can now run Python scripts with WhisperX imported."