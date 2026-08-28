@echo off
REM Windows batch runner for OCR evaluation pipeline
REM For Windows users who can't run .sh

echo ============================================================
echo  AI Testing - OCR Evaluation Pipeline (Windows)
echo  Kalpit Pvt Ltd ^| Tesseract 5.5.0
echo ============================================================

REM Check Python
python --version
if %errorlevel% neq 0 (
    echo Python not found! Please install Python 3.10+ and add to PATH
    pause
    exit /b 1
)

REM Check Tesseract (optional warning)
where tesseract >nul 2>nul
if %errorlevel% neq 0 (
    echo WARNING: Tesseract not found in PATH
    echo Please install from: https://github.com/UB-Mannheim/tesseract/wiki
    echo Default install: C:\Program Files\Tesseract-OCR\
    echo Then add to PATH or set TESSERACT_CMD env var
    echo.
)

echo [1/4] Checking original documents...
if not exist "data\original\*.png" (
    echo Generating synthetic documents...
    python src\generate_synthetic_docs.py
    if %errorlevel% neq 0 (
        echo Failed to generate docs
        pause
        exit /b 1
    )
) else (
    echo Original documents exist, skipping generation
)

echo.
echo [2/4] Creating degraded versions...
python src\degrade.py --input data\original --output data\degraded
if %errorlevel% neq 0 (
    echo Failed at degradation step
    pause
    exit /b 1
)

echo.
echo [3/4] Running OCR on original...
python src\ocr_engine.py --input data\original --output data\ocr_outputs\original --engine tesseract
if %errorlevel% neq 0 (
    echo OCR failed - check Tesseract installation
    pause
    exit /b 1
)

echo.
echo [3/4] Running OCR on degraded...
python src\ocr_engine.py --input data\degraded --output data\ocr_outputs\degraded --engine tesseract
if %errorlevel% neq 0 (
    echo OCR failed on degraded
    pause
    exit /b 1
)

echo.
echo [4/4] Evaluating...
python src\evaluate.py --gt "%CD%\data\ground_truth" --orig "%CD%\data\ocr_outputs\original" --degraded "%CD%\data\ocr_outputs\degraded" --report "%CD%\reports"
if %errorlevel% neq 0 (
    echo Evaluation failed
    pause
    exit /b 1
)

echo.
echo ============================================================
echo  PIPELINE COMPLETE
echo ============================================================
echo Reports in reports\:
dir reports\
echo.
echo Open reports\evaluation_report.html in browser
pause
