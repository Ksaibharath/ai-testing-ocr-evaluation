"""
Streamlit App - AI Testing OCR Evaluation
Upload your Sale Deed PDFs and get instant report
Works on Windows/Linux/Mac

Run: streamlit run app.py
"""

import streamlit as st
import os
import sys
import tempfile
import json
from pathlib import Path
import shutil
from PIL import Image
import io
import base64

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

# Lazy imports with graceful fallback
try:
    from ocr_engine import OCREngine, setup_tesseract_windows
except ImportError as e:
    OCREngine = None
    setup_tesseract_windows = lambda: False
    print(f"Warning: ocr_engine import failed: {e}")

try:
    from degrade import create_degraded_version
except ImportError:
    create_degraded_version = None

try:
    from metrics import calculate_cer, calculate_wer, get_diff_examples
except ImportError:
    calculate_cer = lambda gt, hyp: 0.0
    calculate_wer = lambda gt, hyp: 0.0
    get_diff_examples = lambda gt, hyp, max_examples=5: ([], [])

try:
    from field_extraction import extract_with_patterns, evaluate_field_extraction
except ImportError:
    extract_with_patterns = lambda text: {"error": "field_extraction not available"}
    evaluate_field_extraction = lambda gt, pred: {}

try:
    from faithfulness import detect_faithfulness_issues, calculate_faithfulness_score
except ImportError:
    detect_faithfulness_issues = lambda gt, ocr: []
    calculate_faithfulness_score = lambda gt, ocr: 0.0

# Page config
st.set_page_config(
    page_title="AI Testing - OCR Evaluation",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Dependency check
def check_dependencies():
    missing = []
    try:
        import pytesseract
    except:
        missing.append("pytesseract (pip install pytesseract) + Tesseract binary")
    try:
        import cv2
    except:
        missing.append("opencv-python-headless")
    try:
        import PIL
    except:
        missing.append("Pillow")
    try:
        import fitz
    except:
        try:
            import pdf2image
        except:
            missing.append("PyMuPDF or pdf2image for PDF support")
    return missing

missing_deps = check_dependencies()
if missing_deps:
    st.warning(f"Missing dependencies: {', '.join(missing_deps)}. Some features may not work. Install with: pip install -r requirements-streamlit.txt")
    if OCREngine is None:
        st.error("Core OCR engine not available. Please install requirements.")
        st.code("pip install -r requirements-streamlit.txt --no-cache-dir", language="bash")
        st.stop()

# Custom CSS
st.markdown("""
<style>
.metric-card { background: #f0f2f6; padding: 15px; border-radius: 10px; margin: 10px 0; }
.stAlert { margin-top: 10px; }
</style>
""", unsafe_allow_html=True)

def pdf_to_images(pdf_file, dpi=300):
    """Convert PDF to images using PyMuPDF (no external binary needed)"""
    images = []
    try:
        import fitz  # PyMuPDF
        pdf_bytes = pdf_file.read()
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        for page_num in range(len(doc)):
            page = doc[page_num]
            mat = fitz.Matrix(dpi/72, dpi/72)
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            images.append(img)
        return images
    except ImportError:
        st.warning("PyMuPDF not installed, trying pdf2image...")
        try:
            from pdf2image import convert_from_bytes
            pdf_bytes = pdf_file.read()
            pil_images = convert_from_bytes(pdf_bytes, dpi=dpi)
            return pil_images
        except Exception as e:
            st.error(f"PDF conversion failed: {e}. Please upload PNG/JPG instead or install PyMuPDF: pip install PyMuPDF")
            return []
    except Exception as e:
        st.error(f"PDF to image failed: {e}")
        return []

def save_uploaded_file(uploaded_file, temp_dir):
    """Save uploaded file to temp dir and return path"""
    file_path = os.path.join(temp_dir, uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return file_path

def image_to_base64(img):
    """Convert PIL image to base64 for display"""
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    return f"data:image/png;base64,{img_str}"

# Sidebar
with st.sidebar:
    st.title("⚙️ Settings")
    st.markdown("**Kalpit Pvt Ltd - AI Testing**")
    
    ocr_engine_choice = st.selectbox("OCR Engine", ["tesseract", "easyocr", "paddleocr"], index=0,
                                     help="Tesseract 5.5.0 recommended. EasyOCR/PaddleOCR need extra install")
    
    st.subheader("Robustness Testing")
    degradation_types = st.multiselect(
        "Degradation types",
        ["combined", "skew", "contrast", "blur", "jpeg", "noise"],
        default=["combined", "skew", "contrast"],
        help="Combined = skew+contrast+blur+noise+jpeg (mandatory)"
    )
    
    st.subheader("Tesseract Settings")
    st.code("--oem 3 --psm 6 -l eng", language="bash")
    st.caption("OEM 3 = LSTM, PSM 6 = uniform block, eng = English")
    
    # Check Tesseract
    if st.button("Check Tesseract Installation"):
        try:
            setup_tesseract_windows()
            import pytesseract
            ver = pytesseract.get_tesseract_version()
            st.success(f"Tesseract found: {ver}")
        except Exception as e:
            st.error(f"Tesseract not found: {e}")
            st.markdown("""
            **Windows:** Download from https://github.com/UB-Mannheim/tesseract/wiki
            Install to `C:\\Program Files\\Tesseract-OCR\\` and add to PATH
            """)

# Main
st.title("📄 AI Testing - OCR & Document AI Evaluation")
st.markdown("**Upload Sale Deed PDFs or Images → Get CER/WER, Field Accuracy, Faithfulness Report**")

# Architecture preview
with st.expander("🏗️ Architecture & Pipeline", expanded=False):
    col1, col2 = st.columns(2)
    with col1:
        if os.path.exists("docs/architecture_diagram.png"):
            st.image("docs/architecture_diagram.png", caption="4-Layer Architecture")
    with col2:
        if os.path.exists("docs/pipeline_flow.png"):
            st.image("docs/pipeline_flow.png", caption="4-Stage Pipeline")
    st.markdown("""
    **Pipeline:** Data Prep (PDF→PNG 300 DPI) → Robustness (5 degradations) → OCR (Tesseract) → Evaluation (CER/WER/Field/Faithfulness)
    """)

# Upload section
st.header("1️⃣ Upload Documents")

tab1, tab2, tab3 = st.tabs(["📤 Upload PDFs/Images", "📝 Ground Truth (Optional)", "📊 Sample Data"])

with tab1:
    uploaded_files = st.file_uploader(
        "Upload Sale Deed PDFs or Images (up to 3 files for full evaluation)",
        type=["pdf", "png", "jpg", "jpeg", "tiff"],
        accept_multiple_files=True,
        help="Upload 3 sample docs as per task, or 1 for quick test"
    )
    
    if uploaded_files:
        st.success(f"Uploaded {len(uploaded_files)} file(s)")
        for f in uploaded_files:
            st.write(f"- {f.name} ({f.size/1024:.1f} KB, {f.type})")

with tab2:
    st.markdown("**Optional: Upload Ground Truth for metrics calculation**")
    col1, col2 = st.columns(2)
    with col1:
        gt_text_files = st.file_uploader("Ground Truth Full Text (.txt)", type=["txt"], accept_multiple_files=True, key="gt_text")
    with col2:
        gt_json_files = st.file_uploader("Ground Truth Fields (.json)", type=["json"], accept_multiple_files=True, key="gt_json")
    
    st.caption("If no GT provided, app will show OCR output + field extraction only (no CER/WER). For full report, upload GT.")

with tab3:
    st.markdown("Use synthetic sample data from repo if you don't have real PDFs")
    if st.button("Load Sample Docs (doc_01, doc_02, doc_03)"):
        st.session_state['use_sample'] = True
        st.success("Sample docs will be used. Check data/original/ folder has 3 PNGs")
    if os.path.exists("data/original"):
        sample_count = len(list(Path("data/original").glob("*.png")))
        st.info(f"Found {sample_count} sample images in data/original/")

# Processing
st.header("2️⃣ Run OCR & Evaluation")

if st.button("🚀 Run Evaluation Pipeline", type="primary"):
    if not uploaded_files and not st.session_state.get('use_sample'):
        st.warning("Please upload files or load sample data first")
        st.stop()
    
    # Setup temp dirs
    temp_dir = tempfile.mkdtemp()
    st.write(f"Temp dir: {temp_dir}")
    
    try:
        # Initialize OCR engine
        with st.spinner("Initializing OCR Engine..."):
            ocr_engine = OCREngine(engine=ocr_engine_choice)
            st.success(f"OCR Engine {ocr_engine_choice} initialized")
        
        # Prepare images
        all_images = []  # list of (doc_id, PIL Image, original filename)
        
        if st.session_state.get('use_sample'):
            # Load from data/original
            sample_dir = Path("data/original")
            for img_path in sorted(sample_dir.glob("*.png")):
                img = Image.open(img_path)
                doc_id = img_path.stem
                all_images.append((doc_id, img, img_path.name))
        else:
            for uploaded_file in uploaded_files:
                doc_id = Path(uploaded_file.name).stem
                if uploaded_file.type == "application/pdf":
                    with st.spinner(f"Converting PDF {uploaded_file.name} to images..."):
                        # Need to reset file pointer
                        uploaded_file.seek(0)
                        pdf_images = pdf_to_images(uploaded_file)
                        for idx, img in enumerate(pdf_images):
                            all_images.append((f"{doc_id}_page{idx+1}", img, f"{doc_id}_page{idx+1}.png"))
                else:
                    # Image
                    img = Image.open(uploaded_file)
                    all_images.append((doc_id, img, uploaded_file.name))
        
        if not all_images:
            st.error("No images to process")
            st.stop()
        
        st.info(f"Total images to process: {len(all_images)}")
        
        # Process each image
        results = []
        
        progress_bar = st.progress(0)
        
        for idx, (doc_id, pil_img, orig_name) in enumerate(all_images):
            progress_bar.progress((idx)/len(all_images))
            
            with st.expander(f"📄 Document: {doc_id} ({orig_name})", expanded=True):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.image(pil_img, caption=f"Original: {orig_name}", use_column_width=True)
                
                # Save original image temp
                orig_img_path = os.path.join(temp_dir, f"{doc_id}_original.png")
                pil_img.save(orig_img_path)
                
                # Run OCR on original
                with st.spinner(f"Running OCR on {doc_id}..."):
                    try:
                        ocr_text_original = ocr_engine.extract_text(orig_img_path)
                    except Exception as e:
                        st.error(f"OCR failed: {e}")
                        ocr_text_original = ""
                
                with col2:
                    st.text_area(f"OCR Output (Original) - {doc_id}", ocr_text_original, height=300, key=f"ocr_orig_{doc_id}")
                
                # Field extraction
                fields_pred = extract_with_patterns(ocr_text_original)
                st.json(fields_pred)
                
                # Degraded versions
                degraded_results = []
                for deg_type in degradation_types:
                    deg_img_path = os.path.join(temp_dir, f"{doc_id}_degraded_{deg_type}.png")
                    try:
                        # Use OpenCV for degradation
                        import cv2
                        import numpy as np
                        # Convert PIL to CV2
                        cv_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
                        # Simple degradation for demo - combined uses existing function
                        from degrade import degrade_skew, degrade_contrast_brightness, degrade_blur, degrade_jpeg_compression, degrade_noise
                        if deg_type == "skew":
                            degraded = degrade_skew(cv_img, angle=2.0)
                        elif deg_type == "contrast":
                            degraded = degrade_contrast_brightness(cv_img, alpha=0.7, beta=-15)
                        elif deg_type == "blur":
                            degraded = degrade_blur(cv_img, ksize=3)
                        elif deg_type == "jpeg":
                            degraded = degrade_jpeg_compression(cv_img, quality=40)
                        elif deg_type == "noise":
                            degraded = degrade_noise(cv_img, var=8)
                        else:  # combined
                            degraded = degrade_skew(cv_img, angle=2.0)
                            degraded = degrade_contrast_brightness(degraded, alpha=0.7, beta=-15)
                            degraded = degrade_blur(degraded, ksize=3)
                            degraded = degrade_noise(degraded, var=8)
                            degraded = degrade_jpeg_compression(degraded, quality=40)
                        
                        cv2.imwrite(deg_img_path, degraded)
                        
                        # OCR on degraded
                        ocr_text_degraded = ocr_engine.extract_text(deg_img_path)
                        
                        degraded_results.append({
                            "type": deg_type,
                            "image_path": deg_img_path,
                            "ocr_text": ocr_text_degraded
                        })
                    except Exception as e:
                        st.warning(f"Degradation {deg_type} failed: {e}")
                
                # Show degraded results
                if degraded_results:
                    st.subheader(f"Degraded Versions for {doc_id}")
                    cols = st.columns(len(degraded_results))
                    for i, deg_res in enumerate(degraded_results):
                        with cols[i % len(cols)]:
                            if os.path.exists(deg_res["image_path"]):
                                st.image(deg_res["image_path"], caption=f"{deg_res['type']}", use_column_width=True)
                            st.text_area(f"OCR {deg_res['type']}", deg_res["ocr_text"][:500], height=150, key=f"ocr_deg_{doc_id}_{deg_res['type']}")
                
                # Ground Truth comparison if provided
                gt_text = ""
                gt_fields = {}
                
                # Try to find matching GT files
                if gt_text_files:
                    for gt_file in gt_text_files:
                        if doc_id in gt_file.name or Path(gt_file.name).stem in doc_id:
                            gt_text = gt_file.read().decode('utf-8', errors='ignore')
                            break
                
                if gt_json_files:
                    for gt_file in gt_json_files:
                        if doc_id in gt_file.name or Path(gt_file.name).stem in doc_id:
                            try:
                                gt_file.seek(0)
                                gt_fields = json.load(gt_file)
                            except:
                                pass
                            break
                
                # If using sample data, load GT from repo
                if st.session_state.get('use_sample'):
                    gt_txt_path = Path(f"data/ground_truth/{doc_id}_full.txt")
                    gt_json_path = Path(f"data/ground_truth/{doc_id}_fields.json")
                    if gt_txt_path.exists():
                        gt_text = gt_txt_path.read_text(encoding='utf-8')
                    if gt_json_path.exists():
                        gt_fields = json.loads(gt_json_path.read_text(encoding='utf-8'))
                
                # Calculate metrics if GT available
                if gt_text:
                    cer_orig = calculate_cer(gt_text, ocr_text_original)
                    wer_orig = calculate_wer(gt_text, ocr_text_original)
                    faith_orig = calculate_faithfulness_score(gt_text, ocr_text_original)
                    issues_orig = detect_faithfulness_issues(gt_text, ocr_text_original)
                    
                    st.subheader(f"📊 Metrics for {doc_id} (Original vs GT)")
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("CER", f"{cer_orig:.4f}")
                    m2.metric("WER", f"{wer_orig:.4f}")
                    m3.metric("Faithfulness", f"{faith_orig:.4f}")
                    m4.metric("Issues", len(issues_orig))
                    
                    if issues_orig:
                        with st.expander("Faithfulness Issues"):
                            for issue in issues_orig[:5]:
                                st.warning(f"{issue['type']}: OCR '{issue['ocr_word']}' vs GT '{issue['closest_gt_word']}' (sim {issue['similarity']:.1f}) - {issue['explanation']}")
                    
                    # Diff examples
                    _, examples = get_diff_examples(gt_text, ocr_text_original, max_examples=3)
                    if examples:
                        with st.expander("Error Examples"):
                            for ex in examples:
                                st.code(f"{ex}")
                    
                    # Degraded metrics
                    if degraded_results:
                        st.subheader(f"📉 Robustness Delta (Degraded vs Original)")
                        for deg_res in degraded_results:
                            cer_deg = calculate_cer(gt_text, deg_res["ocr_text"])
                            wer_deg = calculate_wer(gt_text, deg_res["ocr_text"])
                            st.write(f"**{deg_res['type']}**: CER {cer_orig:.4f} → {cer_deg:.4f} (Δ {cer_deg-cer_orig:+.4f}), WER {wer_orig:.4f} → {wer_deg:.4f} (Δ {wer_deg-wer_orig:+.4f})")
                
                if gt_fields:
                    field_eval = evaluate_field_extraction(gt_fields, fields_pred)
                    field_acc = sum([v["exact_match"] for v in field_eval.values()]) / max(1, len(field_eval))
                    
                    st.subheader(f"🎯 Field Extraction Accuracy: {field_acc:.2%}")
                    
                    # Table
                    field_data = []
                    for field_name, eval_data in field_eval.items():
                        field_data.append({
                            "Field": field_name,
                            "GT": str(eval_data["ground_truth"])[:50],
                            "Pred": str(eval_data["predicted"])[:50],
                            "Exact": "✅" if eval_data["exact_match"] else "❌",
                            "Fuzzy": eval_data["fuzzy_score"]
                        })
                    st.dataframe(field_data, use_container_width=True)
                
                # Save result for final report
                results.append({
                    "doc_id": doc_id,
                    "original_name": orig_name,
                    "ocr_original": ocr_text_original,
                    "fields_pred": fields_pred,
                    "degraded": degraded_results,
                    "gt_text": gt_text,
                    "gt_fields": gt_fields
                })
        
        progress_bar.progress(1.0)
        st.success("✅ Pipeline complete!")
        
        # Final aggregated report
        st.header("3️⃣ Final Report")
        
        if results:
            # Create downloadable reports
            import csv
            import openpyxl
            
            # CSV
            csv_path = os.path.join(temp_dir, "evaluation_report.csv")
            with open(csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["doc_id", "cer", "wer", "faithfulness", "field_acc", "issues_count"])
                for res in results:
                    if res["gt_text"]:
                        cer = calculate_cer(res["gt_text"], res["ocr_original"])
                        wer = calculate_wer(res["gt_text"], res["ocr_original"])
                        faith = calculate_faithfulness_score(res["gt_text"], res["ocr_original"])
                        issues = len(detect_faithfulness_issues(res["gt_text"], res["ocr_original"]))
                        if res["gt_fields"]:
                            field_eval = evaluate_field_extraction(res["gt_fields"], res["fields_pred"])
                            field_acc = sum([v["exact_match"] for v in field_eval.values()]) / max(1, len(field_eval))
                        else:
                            field_acc = 0
                        writer.writerow([res["doc_id"], cer, wer, faith, field_acc, issues])
                    else:
                        writer.writerow([res["doc_id"], "N/A (no GT)", "N/A", "N/A", "N/A", "N/A"])
            
            # Show download buttons
            col1, col2, col3 = st.columns(3)
            with col1:
                with open(csv_path, 'r', encoding='utf-8') as f:
                    st.download_button("📥 Download CSV Report", f.read(), file_name="evaluation_report.csv", mime="text/csv")
            
            with col2:
                # Create Excel
                excel_path = os.path.join(temp_dir, "evaluation_report.xlsx")
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = "Overall"
                ws.append(["doc_id", "ocr_text", "fields_pred"])
                for res in results:
                    ws.append([res["doc_id"], res["ocr_original"][:1000], str(res["fields_pred"])[:1000]])
                wb.save(excel_path)
                with open(excel_path, 'rb') as f:
                    st.download_button("📥 Download Excel", f.read(), file_name="evaluation_report.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            
            with col3:
                # JSON
                json_path = os.path.join(temp_dir, "full_results.json")
                with open(json_path, 'w', encoding='utf-8') as f:
                    # Convert to serializable
                    serializable = []
                    for res in results:
                        serializable.append({
                            "doc_id": res["doc_id"],
                            "ocr_original": res["ocr_original"][:2000],
                            "fields_pred": res["fields_pred"],
                            "gt_available": bool(res["gt_text"])
                        })
                    json.dump(serializable, f, indent=2, ensure_ascii=False)
                with open(json_path, 'r', encoding='utf-8') as f:
                    st.download_button("📥 Download JSON", f.read(), file_name="full_results.json", mime="application/json")
        
        # Cleanup note
        st.caption(f"Temp files in {temp_dir} will be cleaned on restart")
        
    except Exception as e:
        st.error(f"Pipeline failed: {e}")
        import traceback
        st.code(traceback.format_exc())
    finally:
        # Optional cleanup
        pass

# Footer
st.markdown("---")
st.markdown("**Kalpit Pvt Ltd, UK - AI Testing Engineer | Tesseract 5.5.0 OEM3 PSM6 eng | Streamlit App**")
st.markdown("For full repo: `pip install -r requirements-windows.txt` then `streamlit run app.py`")
