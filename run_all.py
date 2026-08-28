#!/usr/bin/env python3
"""
Cross-platform runner for OCR evaluation pipeline
Works on Windows, Linux, Mac - no bash needed
Replaces run_all.sh for Windows users
"""
import os
import sys
import subprocess
from pathlib import Path

def run_command(cmd, description):
    print(f"\n{'='*60}")
    print(f"[RUNNING] {description}")
    print(f"Command: {' '.join(cmd)}")
    print(f"{'='*60}")
    try:
        result = subprocess.run(cmd, check=True, text=True)
        print(f"✅ {description} - Done")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - Failed with code {e.returncode}")
        return False
    except FileNotFoundError as e:
        print(f"❌ {description} - Command not found: {e}")
        print("   Make sure Python and required packages are installed")
        return False

def main():
    print("""
╔══════════════════════════════════════════════════════════╗
║  AI Testing - OCR Evaluation Pipeline                    ║
║  Kalpit Pvt Ltd | Tesseract 5.5.0 OEM3 PSM6 eng          ║
║  Cross-platform runner (Windows/Linux/Mac)               ║
╚══════════════════════════════════════════════════════════╝
    """)
    
    # Get project root (where this file is)
    project_root = Path(__file__).parent.resolve()
    src_dir = project_root / "src"
    data_original = project_root / "data" / "original"
    data_degraded = project_root / "data" / "degraded"
    ocr_original = project_root / "data" / "ocr_outputs" / "original"
    ocr_degraded = project_root / "data" / "ocr_outputs" / "degraded"
    gt_dir = project_root / "data" / "ground_truth"
    reports_dir = project_root / "reports"
    
    # Use same Python executable
    python_exe = sys.executable
    print(f"Using Python: {python_exe}")
    print(f"Project root: {project_root}")
    print(f"Platform: {sys.platform}")
    
    # Step 1: Generate synthetic docs if original empty
    if not data_original.exists() or not any(data_original.iterdir()):
        print("\n[1/4] Original empty - Generating synthetic documents...")
        if not run_command(
            [python_exe, str(src_dir / "generate_synthetic_docs.py")],
            "Generate synthetic documents"
        ):
            print("Failed at step 1")
            return 1
    else:
        print(f"\n[1/4] Original documents exist ({len(list(data_original.glob('*.png')))} files), skipping generation")
    
    # Step 2: Degraded versions
    print("\n[2/4] Creating degraded versions...")
    if not run_command(
        [python_exe, str(src_dir / "degrade.py"), "--input", str(data_original), "--output", str(data_degraded)],
        "Create degraded versions"
    ):
        print("Failed at step 2")
        return 1
    
    # Step 3: OCR original and degraded
    print("\n[3/4] Running OCR...")
    if not run_command(
        [python_exe, str(src_dir / "ocr_engine.py"), "--input", str(data_original), "--output", str(ocr_original), "--engine", "tesseract"],
        "OCR on original images"
    ):
        print("Failed at step 3a - Check Tesseract installation")
        print("Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki")
        print("And add to PATH or set TESSERACT_CMD env var")
        return 1
    
    if not run_command(
        [python_exe, str(src_dir / "ocr_engine.py"), "--input", str(data_degraded), "--output", str(ocr_degraded), "--engine", "tesseract"],
        "OCR on degraded images"
    ):
        print("Failed at step 3b")
        return 1
    
    # Step 4: Evaluate
    print("\n[4/4] Evaluating...")
    if not run_command(
        [python_exe, str(src_dir / "evaluate.py"), "--gt", str(gt_dir), "--orig", str(ocr_original), "--degraded", str(ocr_degraded), "--report", str(reports_dir)],
        "Evaluation and report generation"
    ):
        print("Failed at step 4")
        return 1
    
    print("""
╔══════════════════════════════════════════════════════════╗
║  ✅ PIPELINE COMPLETE                                     ║
╚══════════════════════════════════════════════════════════╝
    """)
    print(f"Reports in: {reports_dir}")
    if reports_dir.exists():
        for f in reports_dir.iterdir():
            print(f"  - {f.name} ({f.stat().st_size/1024:.1f} KB)")
    
    print("""
Next steps:
- Open reports/evaluation_report.html in browser
- Check reports/evaluation_report.csv for metrics
- See docs/strategy_document.md for production scaling
    """)
    return 0

if __name__ == "__main__":
    sys.exit(main())
