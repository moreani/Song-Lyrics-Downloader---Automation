#!/bin/bash
# Setup script: Install dependencies and Playwright browsers

set -e

echo "📦 Installing Python dependencies..."
pip install -r requirements.txt

echo "🌐 Installing Playwright browsers..."
python -m playwright install chromium

echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Run: python src/genius_url_finder.py --max-rows 5"
echo "  2. Or use: ./scripts/smoke.sh"

