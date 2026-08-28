"""
Main evaluation pipeline:
- Full-text OCR Quality: CER, WER
- Critical Field Extraction Quality: Exact Match accuracy
- Faithfulness / Rewrite Check
- Comparison original vs degraded

Generates reports: console + Excel/CSV + HTML
"""
import os
import json
import csv
import argparse
from pathlib import Path
import logging

from metrics import calculate_cer, calculate_wer, get_diff_examples
from field_extraction import extract_with_patterns, evaluate_field_extraction
from faithfulness import detect_faithfulness_issues, calculate_faithfulness_score

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_text_file(path):
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except Exception as e:
        logger.error(f"Failed to read {path}: {e}")
        return ""

def evaluate_documents(gt_dir, ocr_original_dir, ocr_degraded_dir, report_dir):
    os.makedirs(report_dir, exist_ok=True)
    
    # Find all ground truth docs
    gt_files = [f for f in os.listdir(gt_dir) if f.endswith("_full.txt")]
    doc_ids = [f.replace("_full.txt", "") for f in gt_files]
    
    overall_results = []
    field_results = []
    faithfulness_results = []
    
    for doc_id in sorted(doc_ids):
        logger.info(f"\n=== Evaluating {doc_id} ===")
        gt_full_path = os.path.join(gt_dir, f"{doc_id}_full.txt")
        gt_fields_path = os.path.join(gt_dir, f"{doc_id}_fields.json")
        
        gt_text = load_text_file(gt_full_path)
        try:
            with open(gt_fields_path, 'r', encoding='utf-8') as f:
                gt_fields = json.load(f)
        except:
            gt_fields = {}
        
        # Original OCR
        ocr_orig_path = os.path.join(ocr_original_dir, f"{doc_id}.txt")
        ocr_orig_text = load_text_file(ocr_orig_path) if os.path.exists(ocr_orig_path) else ""
        
        # Degraded OCR - combined is primary
        ocr_deg_path = os.path.join(ocr_degraded_dir, f"{doc_id}_degraded_combined.txt")
        if not os.path.exists(ocr_deg_path):
            # fallback to first degraded file for this doc
            candidates = [f for f in os.listdir(ocr_degraded_dir) if f.startswith(doc_id)]
            if candidates:
                ocr_deg_path = os.path.join(ocr_degraded_dir, candidates[0])
                ocr_deg_text = load_text_file(ocr_deg_path)
            else:
                ocr_deg_text = ""
        else:
            ocr_deg_text = load_text_file(ocr_deg_path)
        
        # Metrics for original
        cer_orig = calculate_cer(gt_text, ocr_orig_text)
        wer_orig = calculate_wer(gt_text, ocr_orig_text)
        
        # Metrics for degraded
        cer_deg = calculate_cer(gt_text, ocr_deg_text)
        wer_deg = calculate_wer(gt_text, ocr_deg_text)
        
        # Field extraction from OCR
        pred_fields_orig = extract_with_patterns(ocr_orig_text)
        pred_fields_deg = extract_with_patterns(ocr_deg_text)
        
        field_eval_orig = evaluate_field_extraction(gt_fields, pred_fields_orig)
        field_eval_deg = evaluate_field_extraction(gt_fields, pred_fields_deg)
        
        field_acc_orig = sum([v["exact_match"] for v in field_eval_orig.values()]) / max(1, len(field_eval_orig))
        field_acc_deg = sum([v["exact_match"] for v in field_eval_deg.values()]) / max(1, len(field_eval_deg))
        
        # Faithfulness
        faith_orig = calculate_faithfulness_score(gt_text, ocr_orig_text)
        faith_deg = calculate_faithfulness_score(gt_text, ocr_deg_text)
        issues_orig = detect_faithfulness_issues(gt_text, ocr_orig_text)
        issues_deg = detect_faithfulness_issues(gt_text, ocr_deg_text)
        
        # Diff examples
        _, examples_orig = get_diff_examples(gt_text, ocr_orig_text, max_examples=3)
        _, examples_deg = get_diff_examples(gt_text, ocr_deg_text, max_examples=3)
        
        result = {
            "document_id": doc_id,
            "cer_original": round(cer_orig, 4),
            "wer_original": round(wer_orig, 4),
            "cer_degraded": round(cer_deg, 4),
            "wer_degraded": round(wer_deg, 4),
            "cer_delta": round(cer_deg - cer_orig, 4),
            "wer_delta": round(wer_deg - wer_orig, 4),
            "field_acc_original": round(field_acc_orig, 4),
            "field_acc_degraded": round(field_acc_deg, 4),
            "field_acc_delta": round(field_acc_deg - field_acc_orig, 4),
            "faithfulness_original": round(faith_orig, 4),
            "faithfulness_degraded": round(faith_deg, 4),
            "faithfulness_delta": round(faith_deg - faith_orig, 4),
            "issues_original_count": len(issues_orig),
            "issues_degraded_count": len(issues_deg),
        }
        overall_results.append(result)
        
        # Detailed field results
        for field_name, eval_data in field_eval_orig.items():
            field_results.append({
                "document_id": doc_id,
                "version": "original",
                "field": field_name,
                "ground_truth": str(eval_data["ground_truth"]),
                "predicted": str(eval_data["predicted"]),
                "exact_match": eval_data["exact_match"],
                "fuzzy_score": eval_data["fuzzy_score"]
            })
        for field_name, eval_data in field_eval_deg.items():
            field_results.append({
                "document_id": doc_id,
                "version": "degraded",
                "field": field_name,
                "ground_truth": str(eval_data["ground_truth"]),
                "predicted": str(eval_data["predicted"]),
                "exact_match": eval_data["exact_match"],
                "fuzzy_score": eval_data["fuzzy_score"]
            })
        
        # Faithfulness details
        faithfulness_results.append({
            "document_id": doc_id,
            "version": "original",
            "faithfulness_score": faith_orig,
            "issues": issues_orig[:5],
            "error_examples": examples_orig
        })
        faithfulness_results.append({
            "document_id": doc_id,
            "version": "degraded",
            "faithfulness_score": faith_deg,
            "issues": issues_deg[:5],
            "error_examples": examples_deg
        })
        
        # Console report
        print(f"\n--- {doc_id} ---")
        print(f"CER Original: {cer_orig:.4f} | Degraded: {cer_deg:.4f} | Delta: {cer_deg - cer_orig:+.4f}")
        print(f"WER Original: {wer_orig:.4f} | Degraded: {wer_deg:.4f} | Delta: {wer_deg - wer_orig:+.4f}")
        print(f"Field Acc Original: {field_acc_orig:.4f} | Degraded: {field_acc_deg:.4f}")
        print(f"Faithfulness Original: {faith_orig:.4f} | Degraded: {faith_deg:.4f}")
        print(f"Field extraction original: {pred_fields_orig}")
        print(f"Issues original: {len(issues_orig)}, degraded: {len(issues_deg)}")
        if issues_orig:
            print(f"  Sample issue original: {issues_orig[0]}")
        if issues_deg:
            print(f"  Sample issue degraded: {issues_deg[0]}")
    
    # Aggregate
    if overall_results:
        avg_cer_orig = sum([r["cer_original"] for r in overall_results]) / len(overall_results)
        avg_cer_deg = sum([r["cer_degraded"] for r in overall_results]) / len(overall_results)
        avg_wer_orig = sum([r["wer_original"] for r in overall_results]) / len(overall_results)
        avg_wer_deg = sum([r["wer_degraded"] for r in overall_results]) / len(overall_results)
        avg_field_orig = sum([r["field_acc_original"] for r in overall_results]) / len(overall_results)
        avg_field_deg = sum([r["field_acc_degraded"] for r in overall_results]) / len(overall_results)
        
        print("\n=== OVERALL AVERAGE ===")
        print(f"Avg CER Original: {avg_cer_orig:.4f} -> Degraded: {avg_cer_deg:.4f} (delta {avg_cer_deg-avg_cer_orig:+.4f})")
        print(f"Avg WER Original: {avg_wer_orig:.4f} -> Degraded: {avg_wer_deg:.4f} (delta {avg_wer_deg-avg_wer_orig:+.4f})")
        print(f"Avg Field Acc Original: {avg_field_orig:.4f} -> Degraded: {avg_field_deg:.4f}")
    
    # Save CSV reports
    csv_path = os.path.join(report_dir, "evaluation_report.csv")
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        if overall_results:
            writer = csv.DictWriter(f, fieldnames=overall_results[0].keys())
            writer.writeheader()
            writer.writerows(overall_results)
    print(f"\nSaved CSV report to {csv_path}")
    
    # Field-level CSV
    field_csv_path = os.path.join(report_dir, "field_level_report.csv")
    with open(field_csv_path, 'w', newline='', encoding='utf-8') as f:
        if field_results:
            writer = csv.DictWriter(f, fieldnames=field_results[0].keys())
            writer.writeheader()
            writer.writerows(field_results)
    print(f"Saved field report to {field_csv_path}")
    
    # Excel report
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Overall Metrics"
        if overall_results:
            headers = list(overall_results[0].keys())
            ws.append(headers)
            for row in overall_results:
                ws.append([row[h] for h in headers])
            # Style header
            for cell in ws[1]:
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color="DDDDDD", end_color="DDDDDD", fill_type="solid")
        
        ws2 = wb.create_sheet("Field Level")
        if field_results:
            headers2 = list(field_results[0].keys())
            ws2.append(headers2)
            for row in field_results:
                ws2.append([row[h] for h in headers2])
        
        ws3 = wb.create_sheet("Faithfulness")
        ws3.append(["document_id","version","faithfulness_score","issues_count","sample_issue"])
        for fr in faithfulness_results:
            sample = str(fr["issues"][0]) if fr["issues"] else ""
            ws3.append([fr["document_id"], fr["version"], fr["faithfulness_score"], len(fr["issues"]), sample])
        
        excel_path = os.path.join(report_dir, "evaluation_report.xlsx")
        wb.save(excel_path)
        print(f"Saved Excel report to {excel_path}")
    except Exception as e:
        print(f"Failed to create Excel: {e}")
    
    # HTML report
    html_path = os.path.join(report_dir, "evaluation_report.html")
    html_content = generate_html_report(overall_results, field_results, faithfulness_results)
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"Saved HTML report to {html_path}")
    
    return overall_results

def generate_html_report(overall, field_results, faithfulness_results):
    html = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>OCR Evaluation Report - Kalpit Pvt Ltd</title>
<style>
body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
.container { max-width: 1200px; margin: auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
h1 { color: #2c3e50; }
h2 { color: #34495e; border-bottom: 2px solid #eee; padding-bottom: 10px; }
table { border-collapse: collapse; width: 100%; margin: 20px 0; }
th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
th { background-color: #3498db; color: white; }
tr:nth-child(even) { background-color: #f2f2f2; }
.metric { display: inline-block; margin: 10px; padding: 15px; background: #ecf0f1; border-radius: 5px; min-width: 150px; }
.metric-value { font-size: 24px; font-weight: bold; color: #2980b9; }
.degraded { color: #c0392b; }
.improvement { color: #27ae60; }
.issue { background: #fff3cd; border-left: 4px solid #ffc107; padding: 10px; margin: 10px 0; }
.error-example { background: #f8d7da; border-left: 4px solid #dc3545; padding: 10px; margin: 10px 0; font-family: monospace; }
</style>
</head>
<body>
<div class="container">
<h1>AI Testing - OCR Evaluation Report</h1>
<p><strong>Company:</strong> Kalpit Pvt Ltd, UK | <strong>Role:</strong> AI Testing Engineer (OCR & Document AI)</p>
<p><strong>Tool:</strong> Tesseract OCR 5.5.0 (OEM 3, PSM 6, eng) | Preprocessing: Grayscale + Otsu Threshold</p>
<h2>Overall Metrics</h2>
<table>
<tr>
<th>Document</th><th>CER Orig</th><th>CER Deg</th><th>Δ CER</th>
<th>WER Orig</th><th>WER Deg</th><th>Δ WER</th>
<th>Field Acc Orig</th><th>Field Acc Deg</th><th>Faith Orig</th><th>Faith Deg</th>
</tr>
"""
    for r in overall:
        html += f"<tr><td>{r['document_id']}</td><td>{r['cer_original']}</td><td>{r['cer_degraded']}</td><td>{r['cer_delta']}</td><td>{r['wer_original']}</td><td>{r['wer_degraded']}</td><td>{r['wer_delta']}</td><td>{r['field_acc_original']}</td><td>{r['field_acc_degraded']}</td><td>{r['faithfulness_original']}</td><td>{r['faithfulness_degraded']}</td></tr>\n"
    
    if overall:
        avg_cer_orig = sum([r["cer_original"] for r in overall]) / len(overall)
        avg_cer_deg = sum([r["cer_degraded"] for r in overall]) / len(overall)
        avg_wer_orig = sum([r["wer_original"] for r in overall]) / len(overall)
        avg_wer_deg = sum([r["wer_degraded"] for r in overall]) / len(overall)
        html += f"</table><div class='metric'><div>Avg CER Original</div><div class='metric-value'>{avg_cer_orig:.4f}</div></div>"
        html += f"<div class='metric'><div>Avg CER Degraded</div><div class='metric-value degraded'>{avg_cer_deg:.4f}</div></div>"
        html += f"<div class='metric'><div>Avg WER Original</div><div class='metric-value'>{avg_wer_orig:.4f}</div></div>"
        html += f"<div class='metric'><div>Avg WER Degraded</div><div class='metric-value degraded'>{avg_wer_deg:.4f}</div></div>"
    
    html += "<h2>Field-Level Accuracy</h2><table><tr><th>Doc</th><th>Version</th><th>Field</th><th>GT</th><th>Pred</th><th>Exact</th><th>Fuzzy</th></tr>"
    for fr in field_results[:50]:  # limit
        html += f"<tr><td>{fr['document_id']}</td><td>{fr['version']}</td><td>{fr['field']}</td><td>{fr['ground_truth'][:80]}</td><td>{fr['predicted'][:80]}</td><td>{fr['exact_match']}</td><td>{fr['fuzzy_score']}</td></tr>"
    html += "</table>"
    
    html += "<h2>Faithfulness / Rewrite Check</h2>"
    for f in faithfulness_results:
        html += f"<h3>{f['document_id']} - {f['version']} (Score: {f['faithfulness_score']:.4f})</h3>"
        if f['issues']:
            for issue in f['issues'][:3]:
                html += f"<div class='issue'><strong>{issue.get('type')}</strong>: OCR '{issue.get('ocr_word')}' vs GT '{issue.get('closest_gt_word')}' (sim {issue.get('similarity')})<br>{issue.get('explanation')}</div>"
        else:
            html += "<p>No major faithfulness issues detected.</p>"
        if f['error_examples']:
            html += "<div class='error-example'><strong>Error examples (GT vs Pred):</strong><br>"
            for ex in f['error_examples'][:3]:
                html += f"{ex}<br>"
            html += "</div>"
    
    html += """
<h2>Robustness Summary</h2>
<p>Degradation applied: Combined (skew 2°, contrast 0.7, brightness -15, blur 3px, noise var 8, JPEG q40). Additional individual degradations: skew, contrast, blur, jpeg.</p>
<p>Impact: Degraded versions show increased CER/WER and reduced field accuracy, simulating real-world scans with poor quality, stamps, seals.</p>

<h2>Notes on Difficulties</h2>
<ul>
<li>Stamps/seals: Red circular seals interfere with OCR, cause false characters.</li>
<li>Mixed language: Telugu village name (అల్వాల్) not recognized by eng model - expected failure, needs multilingual model.</li>
<li>Handwriting: Signature lines cause noise.</li>
<li>Poor quality: Degraded versions simulate low contrast, blur from old scanners.</li>
<li>Layout: Multi-column boundaries and tables confuse PSM 6.</li>
</ul>
</div>
</body>
</html>
"""
    return html

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", default="../data/ground_truth")
    parser.add_argument("--orig", default="../data/ocr_outputs/original")
    parser.add_argument("--degraded", default="../data/ocr_outputs/degraded")
    parser.add_argument("--report", default="../reports")
    args = parser.parse_args()
    
    base = Path(__file__).parent
    gt_dir = (base / args.gt).resolve()
    orig_dir = (base / args.orig).resolve()
    deg_dir = (base / args.degraded).resolve()
    report_dir = (base / args.report).resolve()
    
    evaluate_documents(str(gt_dir), str(orig_dir), str(deg_dir), str(report_dir))
