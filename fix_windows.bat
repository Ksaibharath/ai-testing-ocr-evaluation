@echo off
echo ============================================================
echo  FIX for numpy 2.x vs opencv 1.x conflict
echo  This will DELETE venv and recreate with numpy==1.26.4
echo ============================================================

E:
cd E:\AI-OCR-TESTING\ai-testing-ocr-evaluation

echo [1/6] Deleting old venv...
rmdir /s /q venv 2>nul
rmdir /s /q .venv 2>nul

echo [2/6] Creating new venv...
python -m venv venv
call venv\Scripts\activate.bat

echo [3/6] Upgrading pip...
python -m pip install --upgrade pip --no-cache-dir

echo [4/6] Installing numpy 1.26.4 FIRST (critical - must be before opencv)...
pip install numpy==1.26.4 --no-cache-dir --force-reinstall

echo [5/6] Installing OpenCV compiled for numpy 1.x...
pip install opencv-python-headless==4.9.0.80 --no-cache-dir --force-reinstall

echo [6/6] Installing rest...
pip install Pillow==10.4.0 pytesseract==0.3.13 openpyxl==3.1.5 jiwer==3.0.4 rapidfuzz==3.9.6 pypdf==4.3.1 streamlit==1.39.0 PyMuPDF==1.24.9 --no-cache-dir

echo.
echo Verifying...
python -c "import numpy; print('numpy', numpy.__version__); import cv2; print('cv2', cv2.__version__); import PIL, pytesseract, streamlit; print('✅ All OK')"

echo.
echo If you see "All OK", run:
echo   streamlit run app.py
echo.
pause
