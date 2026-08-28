"""
Metrics for OCR evaluation:
- Character Error Rate (CER)
- Word Error Rate (WER)
- Field-level Exact Match
"""
import jiwer
import difflib
from rapidfuzz.distance import Levenshtein

def calculate_cer(ground_truth, hypothesis):
    """Character Error Rate using Levenshtein distance"""
    if not ground_truth:
        return 0.0 if not hypothesis else 1.0
    # Using jiwer for CER
    # jiwer.cer expects normalized? We'll use our own Levenshtein
    # CER = (S+D+I)/N where N = len ground truth chars
    distance = Levenshtein.distance(ground_truth, hypothesis)
    cer = distance / max(1, len(ground_truth))
    return cer

def calculate_wer(ground_truth, hypothesis):
    """Word Error Rate"""
    if not ground_truth.strip():
        return 0.0 if not hypothesis.strip() else 1.0
    try:
        # jiwer.wer does word level
        wer = jiwer.wer(ground_truth, hypothesis)
        return wer
    except:
        # fallback
        gt_words = ground_truth.split()
        hyp_words = hypothesis.split()
        if not gt_words:
            return 0.0
        # Levenshtein on word list
        # Simple implementation using difflib
        # Use jiwer's internal if fails, approximate
        import itertools
        # Use edit distance on words
        # For simplicity use Levenshtein on joined with space? No.
        # We'll compute using dynamic programming
        m = len(gt_words)
        n = len(hyp_words)
        dp = [[0]*(n+1) for _ in range(m+1)]
        for i in range(m+1):
            dp[i][0]=i
        for j in range(n+1):
            dp[0][j]=j
        for i in range(1,m+1):
            for j in range(1,n+1):
                if gt_words[i-1]==hyp_words[j-1]:
                    dp[i][j]=dp[i-1][j-1]
                else:
                    dp[i][j]=1+min(dp[i-1][j], dp[i][j-1], dp[i-1][j-1])
        return dp[m][n]/max(1,m)

def calculate_exact_match(ground_truth_field, predicted_field):
    """Exact match after normalization"""
    def normalize(s):
        if not s:
            return ""
        return s.strip().lower().replace("  "," ")
    return 1.0 if normalize(ground_truth_field) == normalize(predicted_field) else 0.0

def calculate_field_accuracy(ground_truth_dict, predicted_dict):
    """Overall field-level accuracy"""
    if not ground_truth_dict:
        return 0.0
    total = len(ground_truth_dict)
    correct = 0
    details = {}
    for key, gt_val in ground_truth_dict.items():
        # gt_val could be list (owner_names)
        pred_val = predicted_dict.get(key, "")
        # For list fields, join or compare
        if isinstance(gt_val, list):
            gt_str = ", ".join(gt_val)
        else:
            gt_str = str(gt_val)
        if isinstance(pred_val, list):
            pred_str = ", ".join(pred_val)
        else:
            pred_str = str(pred_val)
        is_match = calculate_exact_match(gt_str, pred_str)
        details[key] = is_match
        correct += is_match
    accuracy = correct / max(1, total)
    return accuracy, details

def get_diff_examples(ground_truth, hypothesis, max_examples=5):
    """Get side-by-side error examples using difflib"""
    gt_lines = ground_truth.splitlines()
    hyp_lines = hypothesis.splitlines()
    diff = difflib.unified_diff(gt_lines, hyp_lines, lineterm='', n=2)
    # For word-level examples, find mismatched words
    gt_words = ground_truth.split()
    hyp_words = hypothesis.split()
    sm = difflib.SequenceMatcher(None, gt_words, hyp_words)
    examples = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != 'equal' and len(examples) < max_examples:
            examples.append({
                "type": tag,
                "ground_truth": " ".join(gt_words[i1:i2]),
                "prediction": " ".join(hyp_words[j1:j2]),
                "gt_index": i1,
                "pred_index": j1
            })
    return list(diff)[:100], examples
