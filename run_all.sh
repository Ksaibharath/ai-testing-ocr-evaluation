#!/bin/bash
set -e

echo "=== AI Testing OCR Evaluation Pipeline ==="
echo "Tool: Tesseract OCR 5.5.0, OEM 3, PSM 6, eng"

# 1. Generate synthetic docs if original empty
if [ -z "$(ls -A data/original 2>/dev/null)" ]; then
  echo "[1/4] Generating synthetic documents..."
  python3 src/generate_synthetic_docs.py
else
  echo "[1/4] Original documents exist, skipping generation"
fi

echo "[2/4] Creating degraded versions..."
python3 src/degrade.py --input data/original --output data/degraded

echo "[3/4] Running OCR on original and degraded..."
python3 src/ocr_engine.py --input data/original --output data/ocr_outputs/original --engine tesseract
python3 src/ocr_engine.py --input data/degraded --output data/ocr_outputs/degraded --engine tesseract

echo "[4/4] Evaluating..."
python3 src/evaluate.py --gt $(pwd)/data/ground_truth --orig $(pwd)/data/ocr_outputs/original --degraded $(pwd)/data/ocr_outputs/degraded --report $(pwd)/reports

echo "=== Pipeline Complete ==="
echo "Reports in reports/:"
ls -lh reports/
