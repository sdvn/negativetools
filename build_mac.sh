#!/bin/bash
set -e

echo "==> Checking dependencies..."
pip install pyinstaller pillow numpy --quiet

echo "==> Building RGB Negative Combiner.app..."
pyinstaller \
  --onefile \
  --windowed \
  --name "RGB Negative Combiner" \
  --clean \
  main.py

echo ""
echo "Done! App is at: dist/RGB Negative Combiner"
echo "To create a .app bundle on macOS, the --windowed flag handles it."
