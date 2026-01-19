#!/bin/bash
# One-click script to convert WeChat article to PDF
# Usage: ./wechat_to_pdf.sh "<article_url>" [output_dir]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXTRACT_SCRIPT="$SCRIPT_DIR/extract_wechat_article.py"
GEN_SCRIPT="$SCRIPT_DIR/generate_pdf.py"

# Default output directory
OUTPUT_DIR="${2:-/Users/laokui/Documents/公众号文章}"

# Extract content
JSON_OUTPUT=$(python3 "$EXTRACT_SCRIPT" "$1")

# Generate PDF from JSON
echo "$JSON_OUTPUT" | python3 "$GEN_SCRIPT" /dev/stdin "$OUTPUT_DIR"
