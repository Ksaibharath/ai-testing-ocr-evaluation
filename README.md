# AI Testing - OCR & Document AI Evaluation
### Kalpit Pvt Ltd, UK | AI Testing Engineer (OCR & Document AI) Take-Home

> **Focus:** Rigorous testing thinking, automation quality, and risk awareness — not just high accuracy numbers.

[![OCR Engine](https://img.shields.io/badge/OCR-Tesseract%205.5.0-blue)]()
[![Python](https://img.shields.io/badge/Python-3.10%2B-green)]()
[![Metrics](https://img.shields.io/badge/Metrics-CER%20%7C%20WER%20%7C%20Field%20Acc%20%7C%20Faithfulness-orange)]()

---

## 1. Executive Overview

We are building an AI-powered system for digitizing **Official scanned land registry documents (Sale Deeds)**. This repo implements a **production-grade evaluation framework** that tests:

1. **Ground Truth Creation** - Full transcription + 11 critical fields
2. **OCR Execution** - Tesseract 5.5.0 (documented settings)
3. **Robustness Testing** - 5 degradation types per doc
4. **Automated Evaluation** - CER, WER, Field Exact Match, Faithfulness
5. **Reporting** - CSV, XLSX, HTML with error analysis

**Key Principle:** A 5% CER with correct Khasra number is better than 1% CER with wrong Owner Name. We prioritize legal safety.

---

## 2. System Architecture

### High-Level Architecture - Visual

![Architecture Diagram](docs/architecture_diagram.png)
*Figure 1: 4-layer architecture - Data, Core Engine, Reporting, Production*

```mermaid
graph TB
    A[📄 Input: Scanned Sale Deeds<br/>PNG 300 DPI] --> B[🎨 Preprocessing<br/>Grayscale + Otsu + Denoise]
    B --> C[🔍 OCR Engine<br/>Tesseract 5.5.0<br/>OEM 3 / PSM 6 / eng]
    C --> D[📝 Raw OCR Text<br/>original/ & degraded/]
    D --> E[⚙️ Evaluation Pipeline]
    
    F[📚 Ground Truth<br/>full.txt + fields.json] --> E
    
    E --> G1[📊 CER / WER<br/>Full-text quality]
    E --> G2[🎯 Field Extraction<br/>Regex + Fuzzy]
    E --> G3[🛡️ Faithfulness Check<br/>Hallucination Detection]
    E --> G4[📉 Robustness Delta<br/>Orig vs Degraded]
    
    G1 & G2 & G3 & G4 --> H[📑 Reports<br/>CSV / XLSX / HTML]
    H --> I[👨‍💻 Human Review<br/>Confidence-based Routing]

    J[🧪 Degradation Factory<br/>skew, blur, contrast, jpeg, noise] --> A
    J --> K[🔬 Robustness Matrix<br/>15 degraded variants]

    style A fill:#e3f2fd
    style F fill:#fff3e0
    style C fill:#e8f5e9
    style H fill:#fce4ec
```

### Component Architecture (Detailed)

```
┌─────────────────────────────────────────────────────────────────┐
│                    DATA LAYER                                   │
│  data/original/ (3 docs, 2480x3508, 300 DPI)                    │
│  data/degraded/ (15 degraded: 3 docs × 5 types)                 │
│  data/ground_truth/ (6 files: 3 full.txt + 3 fields.json)       │
│  data/ocr_outputs/original/ & degraded/ (18 OCR txt files)      │
└─────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    CORE ENGINE LAYER (src/)                     │
│                                                                 │
│  ┌─────────────────┐  ┌──────────────┐  ┌──────────────────┐    │
│  │ generate_synthetic_docs.py │ degrade.py │  ocr_engine.py │    │
│  │ • PIL Image 2480x3508     │ • OpenCV   │ • Tesseract    │    │
│  │ • DejaVuSans 28pt         │ • skew 2°  │ • OEM 3, PSM6  │    │
│  │ • Red seal simulation     │ • blur 3px │ • EasyOCR/Paddle│   │
│  │ • Signature lines         │ • contrast │   fallback     │    │
│  │ • 3 states: RJ, HR, TG    │ • jpeg q40 │ • Batch proc   │    │
│  └─────────────────┘  └──────────────┘  └──────────────────┘    │
│                                                                 │
│  ┌──────────────┐  ┌──────────────────┐  ┌──────────────────┐    │
│  │ metrics.py   │  │ field_extraction.py│ │ faithfulness.py  │    │
│  │ • CER (Levenshtein) │ • 10 regex patterns│ • Tokenize GT vs OCR││
│  │ • WER (jiwer)      │ • Owner, Father   │ • Similarity 70-95% ││
│  │ • Exact Match      │ • Khasra, Area    │ • Number rewrite    ││
│  │ • Diff examples    │ • Village/Tehsil  │ • Faithfulness score││
│  │                    │ • Reg/Mut No/Date │ • Hallucination flag││
│  └──────────────┘  └──────────────────┘  └──────────────────┘    │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ evaluate.py - ORCHESTRATOR                               │    │
│  │ • Loads GT + OCR original + OCR degraded                 │    │
│  │ • Computes all metrics per doc                           │    │
│  │ • Generates CSV, XLSX, HTML reports                      │    │
│  │ • Console summary with delta analysis                    │    │
│  └──────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    REPORTING LAYER                              │
│  reports/evaluation_report.csv (overall CER/WER/Field/Faith)    │
│  reports/field_level_report.csv (per-field exact/fuzzy)         │
│  reports/evaluation_report.xlsx (3 sheets)                      │
│  reports/evaluation_report.html (visual, error examples)        │
│  docs/strategy_document.md (production scaling)                 │
│  docs/ground_truth_notes.md (difficulties)                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. End-to-End Pipeline (Step-by-Step)

![Pipeline Flow](docs/pipeline_flow.png)
*Figure 2: 4-stage pipeline from Data Prep → Robustness → OCR → Evaluation*

```mermaid
flowchart LR
    subgraph Stage1 [Stage 1: Data Prep]
        S1A[Generate Synthetic Docs<br/>PIL 2480x3508<br/>3 sale deeds] --> S1B[Ground Truth<br/>full.txt<br/>fields.json]
        S1B --> S1C[Original Images<br/>data/original/*.png]
    end

    subgraph Stage2 [Stage 2: Robustness]
        S2A[Degradation Factory<br/>OpenCV] --> S2B[Skew 1.5-3.5°]
        S2A --> S2C[Contrast 0.6-0.8]
        S2A --> S2D[Blur 3px]
        S2A --> S2E[JPEG q20-50]
        S2A --> S2F[Noise var 8-15]
        S2B & S2C & S2D & S2E & S2F --> S2G[Combined Degradation<br/>All + Noise]
        S2G --> S2H[15 Images<br/>data/degraded/]
    end

    subgraph Stage3 [Stage 3: OCR]
        S3A[OCR Engine<br/>Tesseract 5.5.0<br/>OEM3 PSM6 eng] --> S3B[Preprocess<br/>Gray + Otsu]
        S3B --> S3C[Batch Process<br/>original/]
        S3B --> S3D[Batch Process<br/>degraded/]
        S3C --> S3E[3 OCR txt]
        S3D --> S3F[15 OCR txt]
    end

    subgraph Stage4 [Stage 4: Evaluate]
        S4A[Load GT + OCR] --> S4B[CER/WER<br/>Levenshtein]
        S4A --> S4C[Field Extraction<br/>Regex]
        S4A --> S4D[Faithfulness<br/>Fuzzy 70-95%]
        S4B & S4C & S4D --> S4E[Delta Analysis<br/>Orig vs Deg]
        S4E --> S4F[Reports<br/>CSV XLSX HTML]
    end

    Stage1 --> Stage2 --> Stage3 --> Stage4

    style Stage1 fill:#e3f2fd
    style Stage2 fill:#fff8e1
    style Stage3 fill:#e8f5e9
    style Stage4 fill:#fce4ec
```

### Pipeline Stages Explained

| Stage | Script | Input | Output | Key Logic |
|-------|--------|-------|--------|-----------|
| **1. Data Prep** | `generate_synthetic_docs.py` | None (synthetic) | `data/original/*.png` + `ground_truth/*` | PIL A4 300 DPI, DejaVuSans 28pt, red seal ellipse, signature lines, 3 states (RJ/HR/TG) with diverse patterns (female owner, joint owners, Telugu) |
| **2. Robustness** | `degrade.py` | `data/original/` | `data/degraded/` 15 images | OpenCV: `getRotationMatrix2D` skew, `convertScaleAbs` contrast, `GaussianBlur`, `imencode JPEG`, `normal noise`. Combined = skew+contrast+blur+noise+jpeg |
| **3. OCR** | `ocr_engine.py` | `data/original/` & `degraded/` | `data/ocr_outputs/` 18 txt | Tesseract config `--oem 3 --psm 6 -l eng`, preprocessing grayscale + Otsu threshold. Supports EasyOCR/PaddleOCR fallback |
| **4. Evaluate** | `evaluate.py` | GT + OCR outputs | `reports/*` 4 files | CER via RapidFuzz Levenshtein, WER via jiwer, field exact match via normalized lower, faithfulness via token similarity 70-95% flag |

---

## 4. OCR Tool - Decision & Settings

**Chosen: Tesseract OCR 5.5.0**

```bash
tesseract --version
# tesseract 5.5.0, leptonica-1.84.1, OEM 3 LSTM, PSM 6

Config: --oem 3 --psm 6 -l eng
- OEM 3 = Default (LSTM + Legacy)
- PSM 6 = Assume uniform block of text (good for sale deeds)
- Preprocess: cv2.cvtColor BGR2GRAY + cv2.threshold OTSU
```

**Why Tesseract?**
- ✅ Free, open-source, reproducible, no API quota
- ✅ Offline, deterministic, easy to version
- ✅ Good for printed English legal docs
- ✅ Confidence per word available via `image_to_data`

**Alternatives Evaluated:**
| Tool | Pros | Cons | When to use |
|------|------|------|-------------|
| **EasyOCR** | Better handwritten, 80+ langs | Heavy PyTorch, slow | If signatures/HTR needed |
| **PaddleOCR** | Strong Indic scripts (Telugu) | Setup complex | For TG mixed docs |
| **Google Vision** | Highest accuracy, table support | Paid, black-box, data privacy | Production if budget allows |
| **AWS Textract** | Forms/tables, confidence | Paid, AWS lock-in | For complex layout |

**Production Recommendation:** Ensemble Tesseract (fast baseline) + PaddleOCR (Indic) + confidence-based routing + human review for <0.95 confidence.

---

## 5. Metrics - Why These?

```mermaid
graph LR
    A[OCR Output] --> B{Critical?}
    B -->|Char level<br/>Khasra 123/45| C[CER<br/>Levenshtein / len GT<br/>Detects 5 vs S]
    B -->|Word level<br/>Tehsil broken| D[WER<br/>Word edit distance<br/>Tokenization issues]
    B -->|Business<br/>Owner Name| E[Field Exact Match<br/>Strict legal<br/>+ Fuzzy for diagnosis]
    B -->|Safety<br/>Hallucination| F[Faithfulness<br/>Plausible rewrite?<br/>Number rewrite flag]
    C & D & E & F --> G[Delta Orig vs Deg<br/>Robustness]
```

- **CER:** Sensitive to single-char errors in numbers (legal identity). `123/45 → 123/46` = land dispute.
- **WER:** Captures word break errors, important for downstream regex field extraction.
- **Field Exact Match:** End-user cares about 11 fields, not full text. Strict exact match required for compliance, fuzzy (RapidFuzz ratio, token_sort) for diagnosis.
- **Faithfulness:** Detects LLM-like rewriting (e.g., `Khasra→Khasara`, `RI/JPR` vs `RJ/JPR`). Flags number rewrites as critical risk. Score = % faithful tokens.

---

## 6. Project Structure

```
ai-testing-ocr-evaluation/
├── src/
│   ├── generate_synthetic_docs.py  # Synthetic doc generator (PIL, 3 docs)
│   ├── ocr_engine.py               # OCR abstraction (Tesseract/EasyOCR/Paddle) + Windows auto-detect
│   ├── degrade.py                  # Degradation factory (5 types)
│   ├── metrics.py                  # CER, WER, Exact Match
│   ├── field_extraction.py         # 10 regex patterns for 11 fields
│   ├── faithfulness.py             # Hallucination detection
│   └── evaluate.py                 # Orchestrator + HTML/CSV/XLSX
├── data/
│   ├── original/                   # 3 original PNGs (245K, 238K, 266K, 300 DPI)
│   ├── degraded/                   # 15 degraded (combined mandatory + 4 individual)
│   ├── ground_truth/               # 3 full.txt + 3 fields.json (11 fields each)
│   └── ocr_outputs/
│       ├── original/               # 3 OCR txt (Tesseract)
│       └── degraded/               # 15 OCR txt (shows errors: Rj, RI)
├── reports/
│   ├── evaluation_report.csv       # Overall per-doc CER/WER/Field/Faith delta
│   ├── field_level_report.csv      # Per-field exact & fuzzy (72 rows)
│   ├── evaluation_report.xlsx      # 3 sheets: Overall, Field, Faithfulness
│   └── evaluation_report.html      # Visual report with error examples
├── docs/
│   ├── architecture_diagram.png    # Visual architecture (4 layers)
│   ├── pipeline_flow.png           # Visual pipeline (4 stages)
│   ├── strategy_document.md        # 5 answers: metrics, scale 100-200, prod CI/CD, risks, robustness
│   └── ground_truth_notes.md       # Difficulties: seals, Telugu, handwriting
├── requirements.txt                # Pinned numpy==1.26.4 for compatibility
├── requirements-windows.txt        # Windows-specific pinned versions
├── run_all.sh                      # Linux/Mac one-command pipeline
├── run_all.py                      # Cross-platform runner (RECOMMENDED for Windows)
├── run_all.bat                     # Windows batch runner
└── README.md                       # This file with architecture + pipeline + Windows fix
```

---

## 7. How to Run - 3 Options: CLI, Windows, Streamlit (Upload PDF → Report)

### Option 0: Streamlit App - Upload PDF and Get Report (NEW - For You)

**Best for non-technical users and demo**

```bash
# Install
pip install -r requirements-streamlit.txt
# OR pip install streamlit PyMuPDF -r requirements-windows.txt

# Run
streamlit run app.py
# Opens browser at http://localhost:8501
```

**In browser:**
1. Upload your Sale Deed PDFs (or PNG/JPG) - up to 3 files
2. (Optional) Upload Ground Truth .txt and .json for CER/WER metrics
3. Choose OCR engine (tesseract) and degradation types (combined, skew, etc.)
4. Click **"🚀 Run Evaluation Pipeline"**
5. See:
   - Original image + OCR text side-by-side
   - Degraded images + OCR
   - Field extraction JSON (Owner, Khasra, Area, Village, Reg No, etc.)
   - Metrics: CER, WER, Faithfulness, Field Accuracy (if GT provided)
   - Faithfulness issues and error examples
6. Download reports: CSV, Excel, JSON

**Features:**
- PDF to image conversion via PyMuPDF (no poppler needed)
- Auto-detects Tesseract on Windows
- Shows degraded versions visually
- Works on Windows/Linux/Mac

---

## 7b. How to Run (Reproducible) - Windows & Linux CLI

### ⚠️ Windows Users - Read This First (Fix for your error)

Your error shows 3 issues:
1. `numpy 2.4.6 incompatible` → Fixed by pinning `numpy==1.26.4` in new `requirements.txt`
2. `sudo not recognized` → `sudo` is Linux only. Use Windows installer below
3. `./run_all.sh not recognized` → `.sh` is Linux bash. Use `run_all.py` or `run_all.bat` on Windows

**Follow Windows steps below.**

### Prerequisites

#### Linux / Mac
```bash
sudo apt-get install tesseract-ocr poppler-utils  # Tesseract 5.5.0
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

#### Windows 10/11
1. **Install Tesseract OCR (NOT via pip):**
   - Download installer: https://github.com/UB-Mannheim/tesseract/wiki
   - Choose: `tesseract-ocr-w64-setup-5.5.0.20241111.exe`
   - Install to default: `C:\Program Files\Tesseract-OCR\`
   - ✅ Check "Add to PATH" during install
   - Restart terminal / VS Code
   - Verify: open CMD and run `tesseract --version` → should show 5.5.0

   If `tesseract` not found, set env var manually:
   ```cmd
   setx TESSERACT_CMD "C:\Program Files\Tesseract-OCR\tesseract.exe"
   setx PATH "%PATH%;C:\Program Files\Tesseract-OCR"
   ```

2. **Install Python deps (fixed numpy conflict):**
   ```cmd
   cd E:\AI-OCR-TESTING\ai-testing-ocr-evaluation
   python -m venv venv
   venv\Scripts\activate
   pip install --upgrade pip
   pip install -r requirements-windows.txt
   # This uses numpy==1.26.4 which is compatible with pandas, langchain, etc.
   ```

   If you still have conflicts, clean first:
   ```cmd
   pip uninstall -y numpy opencv-python-headless
   pip cache purge
   pip install -r requirements-windows.txt --no-cache-dir
   ```

### Option A: Full Pipeline (One Command)

#### Linux / Mac
```bash
chmod +x run_all.sh
./run_all.sh
# OR python3 run_all.py
```

#### Windows (2 options)
```cmd
REM Option 1: Python cross-platform runner (RECOMMENDED)
python run_all.py

REM Option 2: Batch file
run_all.bat

REM Option 3: Double-click run_all.bat in Explorer
```

### Option B: Step-by-Step (For Debugging)

#### Linux / Mac
```bash
# 1. Generate synthetic docs (if you don't have real 3 PDFs)
python src/generate_synthetic_docs.py
# Creates data/original/*.png + data/ground_truth/*

# 2. Create degraded versions (mandatory: at least 1 per doc)
python src/degrade.py --input data/original --output data/degraded
# Creates *_degraded_combined.png + *_skew, *_contrast, *_blur, *_jpeg

# 3. Run OCR on both
python src/ocr_engine.py --input data/original --output data/ocr_outputs/original --engine tesseract
python src/ocr_engine.py --input data/degraded --output data/ocr_outputs/degraded --engine tesseract

# 4. Evaluate (use absolute paths to avoid relative bug)
python src/evaluate.py \
  --gt $(pwd)/data/ground_truth \
  --orig $(pwd)/data/ocr_outputs/original \
  --degraded $(pwd)/data/ocr_outputs/degraded \
  --report $(pwd)/reports

# Check reports
ls -lh reports/
cat reports/evaluation_report.csv
open reports/evaluation_report.html
```

#### Windows (CMD)
```cmd
REM 1. Generate synthetic docs
python src\generate_synthetic_docs.py

REM 2. Create degraded versions
python src\degrade.py --input data\original --output data\degraded

REM 3. Run OCR on both
python src\ocr_engine.py --input data\original --output data\ocr_outputs\original --engine tesseract
python src\ocr_engine.py --input data\degraded --output data\ocr_outputs\degraded --engine tesseract

REM 4. Evaluate (Windows needs full paths with quotes)
python src\evaluate.py --gt "%CD%\data\ground_truth" --orig "%CD%\data\ocr_outputs\original" --degraded "%CD%\data\ocr_outputs\degraded" --report "%CD%\reports"

REM Check reports
dir reports\
type reports\evaluation_report.csv
start reports\evaluation_report.html
```

### Troubleshooting Windows

| Error | Fix |
|-------|-----|
| `numpy 2.x incompatible with pandas/langchain` | `pip install -r requirements-windows.txt` uses `numpy==1.26.4` |
| `tesseract is not recognized` | Install from UB-Mannheim link, add to PATH, restart terminal |
| `pytesseract.pytesseract.TesseractNotFoundError` | Code auto-detects `C:\Program Files\Tesseract-OCR\tesseract.exe`. If still fails, `set TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe` |
| `./run_all.sh not recognized` | On Windows use `python run_all.py` or `run_all.bat`, not `.sh` |
| `sudo not recognized` | `sudo` is Linux. On Windows just run installer exe |
| `cv2 import error` | `pip install opencv-python-headless==4.9.0.80` (pinned version) |

### Using Real Documents (If you have the 3 PDFs from task)
```bash
# Linux: Convert PDF to PNG 300 DPI
for pdf in *.pdf; do
  pdftoppm -png -r 300 "$pdf" "data/original/${pdf%.pdf}"
done

# Windows: Use Python to convert (if poppler not installed)
# pip install pdf2image
# Then python -c "from pdf2image import convert_from_path; ..."
# Or manually export PDFs as PNG 300 DPI via Adobe/online tool

# Then manually create data/ground_truth/doc_XX_full.txt and fields.json
# Then run steps 2-4 above
```

---

## 8. Sample Results (From Current Run)

**Console:**
```
--- doc_01 ---
CER Original: 0.1155 | Degraded: 0.1162 | Delta: +0.0007
WER Original: 0.2464 | Degraded: 0.2560 | Delta: +0.0097
Field Acc Original: 0.6667 | Degraded: 0.5833
Faithfulness: 0.9732 → 0.9695

--- doc_02 ---
CER 0.1315 → 0.1348, WER 0.2543 → 0.2486
Field Acc 0.5833 (female owner Sunita Devi)

--- doc_03 ---
CER 0.1327 → 0.1416 (Telugu అల్వాల్ fails as expected)
Field Acc 0.3333 (multilingual challenge)

Overall Avg CER: 0.1266 → 0.1309 (degradation impact +0.0043)
```

**Error Examples Found:**
- `RJ/JPR/2023/4567 → RI/JPR/2023/4567` (J vs I, number rewrite critical)
- `Rj/JPR` case error under combined degradation
- `Khewat → Knewat` (h vs n)
- `Medchal-Malkajgiri → Medchal- Malkajgiri` (space insertion)
- `అల్వాల్ → QO00000 REGISTERED...` (Telugu not in eng model - expected)

**Reports Generated:**
- `evaluation_report.csv` - 3 rows, 15 cols (CER/WER/Field/Faith + deltas)
- `field_level_report.csv` - 72 rows (3 docs × 2 versions × 12 fields)
- `evaluation_report.xlsx` - 3 sheets
- `evaluation_report.html` - Visual with metrics cards, tables, issues highlighted

---

## 9. Ground Truth Details

**3 Documents Covering Diversity:**
| Doc | State | Owner Pattern | Khasra | Area | Challenge |
|-----|-------|---------------|--------|------|-----------|
| doc_01 | Rajasthan | Single male, S/o | 123/45 | 2.5 Bigha | Baseline |
| doc_02 | Haryana | Female, W/o, D/o | 78/9 + Khewat 45 | 1200 Sq Ft | Gender bias test |
| doc_03 | Telangana | Joint (2 owners) | 56/B | 2500 Sq Yards | Multilingual Telugu |

**Fields per JSON (11):**
`owner_names[]`, `father_husband_name`, `survey_plot_khasra`, `area`, `village`, `tehsil`, `district`, `state`, `registration_number`, `registration_date`, `mutation_number`

**Difficulties Documented:**
- Stamps: Red circular seal overlapping text → OCR inserts random chars
- Mixed language: Telugu village name fails eng model → needs eng+tel
- Handwriting: Signature lines cause noise
- Layout: East/West boundaries confuse PSM 6

See `docs/ground_truth_notes.md`

---

## 10. Production Scaling (Summary from Strategy Doc)

For 100-200 real docs and production:

```mermaid
flowchart TB
    Upload[Scan Upload] --> Pre[Preprocess]
    Pre --> OCR[OCR + Confidence]
    OCR --> Extract[Field Extract + Confidence]
    Extract --> Validate[Validation Rules<br/>Khasra regex, Date not future]
    Validate --> Decision{Confidence >0.95<br/>& Rules Pass?}
    Decision -->|Yes| Auto[Auto-Approve]
    Decision -->|0.7-0.95| Human[Human Review Queue<br/>Label Studio]
    Decision -->|<0.7| Reject[Reject + Manual Entry]
    
    OCR --> Log[MLflow + Grafana]
    Log --> Golden[Golden Set Eval<br/>Nightly 200 docs]
    Golden --> Alert[Slack Alert if<br/>CER degrade >2%]
    
    Human --> Feedback[Corrections → Golden Refresh<br/>Quarterly]
```

**Golden Set Management:**
- 200-500 docs, versioned DVC + Git LFS, encrypted, never used for training
- Canary 20 docs on every PR (block if regression >1%)
- Full golden nightly, trend in MLflow

**Confidence Routing:**
- Tesseract `image_to_data` gives per-word conf
- Field conf = avg OCR conf + fuzzy score + rule validation
- Human UI highlights low-conf words red

Full details in `docs/strategy_document.md`

---

## 11. Submission Checklist

- [x] All code + requirements.txt
- [x] Ground truth (full.txt + fields.json for 3 docs)
- [x] Original OCR outputs (3) + degraded OCR outputs (15)
- [x] Evaluation report (CSV, XLSX, HTML with error examples)
- [x] Strategy document (5 answers, production awareness)
- [x] README with architecture + pipeline (this file)
- [x] run_all.sh one-command pipeline

---

## 12. Author & Next Steps

**Candidate for Kalpit Pvt Ltd, UK - AI Testing Engineer**

**Next steps if shortlisted:**
- Demo live: walk through `evaluate.py` + HTML report
- Discuss scaling to 200 docs: annotation pipeline, DVC, active learning
- Show confidence-based human review mockup

**Contact:** Ready for 45-60 min technical discussion.

---

## Appendix: Tech Stack

- **OCR:** Tesseract 5.5.0 (OEM 3, PSM 6)
- **Image:** Pillow, OpenCV 4.x
- **Metrics:** jiwer (WER), RapidFuzz (Levenshtein, fuzzy)
- **Reports:** openpyxl, HTML5
- **Language:** Python 3.10+
- **OS:** Debian 13, 300 DPI

