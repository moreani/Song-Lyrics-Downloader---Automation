#!/bin/bash
# Smoke test: Quick sanity check on first 3 rows

set -e

echo "🧪 Running smoke test (3 rows)..."
echo ""

python src/genius_url_finder.py \
  --input "Song Lyrics Download Template.xlsx" \
  --output-dir "genius_urls_txt" \
  --timeout-ms 45000 \
  --pause-seconds 1.2 \
  --max-rows 3

echo ""
echo "✅ Smoke test complete!"
echo "   Check genius_urls_txt/ for output files"

