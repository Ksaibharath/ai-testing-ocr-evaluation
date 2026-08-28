# Windows Setup Guide - Fix for Common Errors

## Your Error Log Explained

```
ERROR: pip's dependency resolver ... numpy 2.4.6 incompatible with pandas 2.1.4, langchain, aider-chat
'sudo' is not recognized
'./run_all.sh' is not recognized
```

### Root Cause
1. **numpy 2.x conflict**: You installed latest numpy 2.4.6 but pandas, langchain, aider-chat require numpy <2
2. **Linux commands on Windows**: `sudo`, `./run_all.sh` are Linux/Mac bash commands, not Windows CMD

### Fixed in this repo
- `requirements.txt` now pins `numpy==1.26.4` (compatible)
- Added `requirements-windows.txt`
- Added `run_all.py` (cross-platform Python) and `run_all.bat` (Windows batch)
- `ocr_engine.py` now auto-detects Tesseract on Windows

---

## Step-by-Step Windows Installation

### 1. Install Tesseract OCR (Binary, not pip)

**Do NOT just `pip install pytesseract` - that is only wrapper. You need binary.**

- Go to: https://github.com/UB-Mannheim/tesseract/wiki
- Download: `tesseract-ocr-w64-setup-5.5.0.20241111.exe` (or latest 5.x)
- Run installer:
  - Install to `C:\Program Files\Tesseract-OCR\`
  - ✅ Check "Add to PATH"
  - ✅ Check "English language data"
- Restart CMD / PowerShell / VS Code
- Verify:
  ```cmd
  tesseract --version
  # Should show: tesseract 5.5.0
  ```

If still not found:
```cmd
setx TESSERACT_CMD "C:\Program Files\Tesseract-OCR\tesseract.exe"
setx PATH "%PATH%;C:\Program Files\Tesseract-OCR"
:: Restart terminal
```

### 2. Clean Old Environment (Fix numpy conflict)

If you had previous failed install:

```cmd
cd E:\AI-OCR-TESTING\ai-testing-ocr-evaluation
pip uninstall -y numpy opencv-python-headless pytesseract rapidfuzz jiwer openpyxl
pip cache purge
```

### 3. Create Fresh venv and Install

```cmd
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements-windows.txt --no-cache-dir
```

You should see:
```
Successfully installed numpy-1.26.4 opencv-python-headless-4.9.0.80 ...
```

No more dependency errors!

### 4. Run Pipeline

```cmd
REM Recommended: cross-platform Python runner
python run_all.py

REM Or batch file
run_all.bat

REM Or step-by-step
python src\generate_synthetic_docs.py
python src\degrade.py --input data\original --output data\degraded
python src\ocr_engine.py --input data\original --output data\ocr_outputs\original --engine tesseract
python src\ocr_engine.py --input data\degraded --output data\ocr_outputs\degraded --engine tesseract
python src\evaluate.py --gt "%CD%\data\ground_truth" --orig "%CD%\data\ocr_outputs\original" --degraded "%CD%\data\ocr_outputs\degraded" --report "%CD%\reports"
```

### 5. Check Reports

```cmd
dir reports\
start reports\evaluation_report.html
type reports\evaluation_report.csv
```

---

## Why `run_all.sh` Failed on Windows

| Command | Linux/Mac | Windows Equivalent |
|---------|-----------|-------------------|
| `sudo apt-get install tesseract-ocr` | Installs binary via apt | Download exe from UB-Mannheim |
| `chmod +x run_all.sh` | Make executable | Not needed on Windows |
| `./run_all.sh` | Run bash script | `python run_all.py` or `run_all.bat` |
| `$(pwd)` | Current directory | `%CD%` |

We now provide 3 runners:
- `run_all.sh` - Linux/Mac bash
- `run_all.py` - Python cross-platform (works everywhere) ✅ RECOMMENDED
- `run_all.bat` - Windows batch

---

## Still Failing?

### Tesseract not found
```python
# In src/ocr_engine.py we added auto-detect for:
# C:\Program Files\Tesseract-OCR\tesseract.exe
# C:\Program Files (x86)\Tesseract-OCR\tesseract.exe
# %LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe
# If custom path, set env:
set TESSERACT_CMD=C:\MyCustom\Path\tesseract.exe
```

### OpenCV fails
```
pip install opencv-python-headless==4.9.0.80 --force-reinstall --no-cache-dir
```

### Pillow fails
```
pip install Pillow==10.4.0
```

### Permission error
Run CMD as Administrator or use `python -m pip install --user -r requirements-windows.txt`

---

## Quick Test Script

Save as `test_setup.py` and run `python test_setup.py`:

```python
import sys, platform
print(f"Python: {sys.version}, Platform: {platform.system()}")
try:
    import numpy; print(f"numpy {numpy.__version__} OK")
    import cv2; print(f"opencv {cv2.__version__} OK")
    import PIL; print(f"Pillow {PIL.__version__} OK")
    import pytesseract; print(f"pytesseract OK, trying tesseract binary...")
    print(f"Tesseract version: {pytesseract.get_tesseract_version()}")
    print("✅ All good! Run python run_all.py")
except Exception as e:
    print(f"❌ Failed: {e}")
```

---

## Contact
If still stuck, share output of `python test_setup.py` and `tesseract --version`
