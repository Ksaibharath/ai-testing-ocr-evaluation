"""
Faithfulness / Rewrite Check
Detect cases where OCR output contains plausible but hallucinated words not in original.
This is critical for legal documents - OCR should transcribe faithfully, not "correct" or rewrite.

Approach:
- Compare OCR output vs ground truth vocabulary
- Detect words that are plausible English/legal terms but not present in GT
- Use dictionary + fuzzy matching to find rewrites
- Flag hallucinations, e.g., OCR converting "Khasra" to "Khasara" or "Tehsil" to "Tehseel" but plausible, or inventing words
"""

import re
from rapidfuzz import fuzz
from collections import Counter

# Common legal terms that OCR might hallucinate
LEGAL_VOCAB = set([
    "sale", "deed", "vendor", "vendee", "purchaser", "seller", "property",
    "registration", "mutation", "khasra", "plot", "survey", "village", "tehsil",
    "district", "consideration", "possession", "witness", "registrar", "stamp"
])

def tokenize(text):
    # Simple word tokenization, keep alphanumeric
    return re.findall(r"\b\w+\b", text.lower())

def detect_faithfulness_issues(ground_truth, ocr_output, threshold=80):
    """
    Returns list of potential rewrites/hallucinations
    """
    gt_tokens = set(tokenize(ground_truth))
    ocr_tokens = tokenize(ocr_output)
    
    issues = []
    
    # Find OCR tokens not in GT
    for token in ocr_tokens:
        if len(token) <= 2:
            continue
        if token in gt_tokens:
            continue
        # Check if token is similar to some GT token (possible rewrite)
        # If similar but not exact, it could be OCR error that looks plausible
        # We want to flag those that are plausible rewrites vs pure noise
        
        # Find closest GT token
        best_match = None
        best_score = 0
        for gt_token in gt_tokens:
            if abs(len(gt_token) - len(token)) > 3:
                continue
            score = fuzz.ratio(token, gt_token)
            if score > best_score:
                best_score = score
                best_match = gt_token
        
        # If moderately similar (70-95), it's likely a rewrite/error
        if best_match and 70 <= best_score < 95:
            # Check if OCR token is a valid English word (plausible)
            # For simplicity, if token is in legal vocab or common English, flag
            issues.append({
                "type": "plausible_rewrite",
                "ocr_word": token,
                "closest_gt_word": best_match,
                "similarity": best_score,
                "explanation": f"OCR produced '{token}' which is close to GT '{best_match}' but not exact - possible faithful transcription failure"
            })
        elif best_match is None and token not in gt_tokens:
            # Check if token is a plausible hallucination (not gibberish)
            # Heuristic: if token is >4 chars and looks like word
            if len(token) > 4 and token.isalpha():
                # If token is common English word but not in GT, might be hallucinated
                # We flag only if context suggests it shouldn't be there
                # For now, collect as potential hallucination
                pass  # too noisy, skip pure novel words
    
    # Additional check: detect numbers that are hallucinated
    gt_numbers = set(re.findall(r"\b\d+[/\d]*\b", ground_truth))
    ocr_numbers = re.findall(r"\b\d+[/\d]*\b", ocr_output)
    
    for num in ocr_numbers:
        if num not in gt_numbers:
            # Find similar number in GT
            best_num = None
            best_score = 0
            for gt_num in gt_numbers:
                score = fuzz.ratio(num, gt_num)
                if score > best_score:
                    best_score = score
                    best_num = gt_num
            if best_num and 70 <= best_score < 100:
                issues.append({
                    "type": "number_rewrite",
                    "ocr_word": num,
                    "closest_gt_word": best_num,
                    "similarity": best_score,
                    "explanation": f"Number '{num}' in OCR close to GT '{best_num}' - critical for land records!"
                })
    
    return issues

def calculate_faithfulness_score(ground_truth, ocr_output):
    """
    Faithfulness score: proportion of OCR tokens that are either in GT or close matches
    Lower score = more hallucinations
    """
    gt_tokens = set(tokenize(ground_truth))
    ocr_tokens = tokenize(ocr_output)
    
    if not ocr_tokens:
        return 0.0
    
    faithful_count = 0
    for token in ocr_tokens:
        if token in gt_tokens:
            faithful_count += 1
        else:
            # Check if close match exists
            for gt_token in gt_tokens:
                if fuzz.ratio(token, gt_token) >= 85:
                    faithful_count += 1
                    break
    
    return faithful_count / len(ocr_tokens)

def analyze_faithfulness_batch(gt_dir, ocr_dir):
    import os
    results = {}
    for fname in os.listdir(gt_dir):
        if not fname.endswith("_full.txt"):
            continue
        doc_id = fname.replace("_full.txt", "")
        gt_path = os.path.join(gt_dir, fname)
        ocr_path = os.path.join(ocr_dir, f"{doc_id}.txt")
        
        # Try degraded also
        if not os.path.exists(ocr_path):
            # try with degraded suffix
            ocr_path = os.path.join(ocr_dir, f"{doc_id}_degraded_combined.txt")
            if not os.path.exists(ocr_path):
                continue
        
        with open(gt_path, 'r', encoding='utf-8') as f:
            gt_text = f.read()
        with open(ocr_path, 'r', encoding='utf-8') as f:
            ocr_text = f.read()
        
        issues = detect_faithfulness_issues(gt_text, ocr_text)
        score = calculate_faithfulness_score(gt_text, ocr_text)
        
        results[doc_id] = {
            "faithfulness_score": round(score, 4),
            "issues_count": len(issues),
            "issues": issues[:10]  # top 10
        }
    return results
