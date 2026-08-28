"""
Critical Field Extraction from OCR text.
Uses regex + fuzzy matching to extract fields defined in task.
This simulates a downstream extraction step that would be tested.

Fields:
- Owner Name(s)
- Father / Husband Name
- Survey / Plot / Khasra Number
- Area (with unit)
- Village / Tehsil / District
- Registration / Mutation Number & Date
"""
import re
import json
from rapidfuzz import fuzz

def extract_with_patterns(text):
    fields = {}
    
    # Normalize text for searching
    text_lower = text.lower()
    
    # Owner Name(s) - patterns
    # Look for patterns like "Vendor", "Seller", "Shri", "Smt", owner
    owner_patterns = [
        r"(?:vendor|seller|owner)\s*[:\-]?\s*([A-Z][a-z]+\s+[A-Z][a-z]+\s+[A-Z][a-z]+)",
        r"Shri\s+([A-Z][a-z]+\s+[A-Z][a-z]+\s+[A-Z][a-z]+)\s+S/o",
        r"Smt\.\s+([A-Z][a-z]+\s+[A-Z][a-z]+)",
        r"Mr\.\s+([A-Z][a-z]+\s+[A-Z][a-z]+)",
        r"1\.\s+Mr\.\s+([A-Za-z\s]+)\s+S/o",
    ]
    owners = []
    for pat in owner_patterns:
        matches = re.findall(pat, text, re.IGNORECASE)
        for m in matches:
            if isinstance(m, tuple):
                m = m[0]
            m = m.strip()
            if len(m) > 3 and m not in owners:
                owners.append(m)
    # Deduplicate and clean
    # Try more generic: look for lines with S/o, W/o
    if not owners:
        generic_owner = re.findall(r"(?:Shri|Smt|Mr|Mrs)\.?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})", text)
        owners = list(set(generic_owner))[:2]
    fields["owner_names"] = owners if owners else ["NOT_FOUND"]
    
    # Father / Husband Name
    father_patterns = [
        r"S/o\s+(?:Shri\s+)?([A-Z][a-z]+\s+[A-Z][a-z]+\s+[A-Z][a-z]+)",
        r"S/o\s+([A-Za-z\s]+),",
        r"W/o\s+(?:Shri\s+)?([A-Z][a-z]+\s+[A-Z][a-z]+\s+[A-Z][a-z]+)",
        r"D/o\s+([A-Za-z\s]+),",
        r"Father.*?:\s*([A-Za-z\s]+)",
    ]
    father = "NOT_FOUND"
    for pat in father_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            father = m.group(1).strip().split("\n")[0]
            break
    fields["father_husband_name"] = father
    
    # Survey / Plot / Khasra Number
    survey_patterns = [
        r"(Khasra\s+No\.\s*[0-9/]+)",
        r"(Plot\s+No\.\s*[0-9/]+)",
        r"(Survey\s+No\.\s*[0-9/A-Z/]+)",
        r"(Khewat\s+No\.\s*[0-9]+)",
        r"bearing\s+([A-Za-z\s]+No\.\s*[0-9/]+)",
    ]
    survey = "NOT_FOUND"
    for pat in survey_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            survey = m.group(1).strip() if m.lastindex else m.group(0).strip()
            break
    # Try broader
    if survey == "NOT_FOUND":
        m = re.search(r"(?:Khasra|Plot|Survey|Khewat).*?([0-9/]+)", text, re.IGNORECASE)
        if m:
            survey = m.group(0).strip()
    fields["survey_plot_khasra"] = survey
    
    # Area with unit
    area_patterns = [
        r"measuring\s+([0-9\.\s]+(?:Bigha|Sq\.?\s*Yards?|Sq\.?\s*Ft\.?|Sq\.?\s*Mtr)[^,\n]*)",
        r"admeasuring\s+([0-9\.\s]+(?:Bigha|Sq\.?\s*Yards?|Sq\.?\s*Ft\.?|Sq\.?\s*Mtr)[^,\n]*)",
        r"Area\s*[:\-]?\s*([0-9\.\s]+(?:Bigha|Sq\.?\s*Yards?|Sq\.?\s*Ft\.?)[^\n]*)",
    ]
    area = "NOT_FOUND"
    for pat in area_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            area = m.group(1).strip()
            break
    fields["area"] = area
    
    # Village / Tehsil / District
    village = "NOT_FOUND"
    tehsil = "NOT_FOUND"
    district = "NOT_FOUND"
    
    vm = re.search(r"Village\s+([A-Za-z]+)", text, re.IGNORECASE)
    if vm:
        village = vm.group(1).strip()
    tm = re.search(r"Tehsil\s+([A-Za-z]+)", text, re.IGNORECASE)
    if tm:
        tehsil = tm.group(1).strip()
    dm = re.search(r"District\s+([A-Za-z\-]+)", text, re.IGNORECASE)
    if dm:
        district = dm.group(1).strip()
    
    # Try location pattern
    if village == "NOT_FOUND":
        m = re.search(r"situated at\s+([A-Za-z\s,]+)", text, re.IGNORECASE)
        if m:
            loc = m.group(1)
            # crude split
            parts = loc.split(",")
            if len(parts) >= 1:
                village = parts[0].strip()
    
    fields["village"] = village
    fields["tehsil"] = tehsil
    fields["district"] = district
    
    # Registration / Mutation Number & Date
    reg_patterns = [
        r"Registration\s+No[:\s]*([A-Z/0-9\-]+)",
        r"Registration\s+Number[:\s]*([A-Z/0-9\-]+)",
        r"Doc\s+No[:\s]*([A-Z/0-9\-]+)",
        r"Document\s+No[:\s]*([A-Z/0-9\-]+)",
    ]
    reg_no = "NOT_FOUND"
    for pat in reg_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            reg_no = m.group(1).strip()
            break
    fields["registration_number"] = reg_no
    
    date_patterns = [
        r"Date[:\s]*([0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{2,4})",
        r"Registration\s+Date[:\s]*([0-9\-/]+)",
        r"Date of Registration[:\s]*([0-9\-/]+)",
    ]
    reg_date = "NOT_FOUND"
    for pat in date_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            reg_date = m.group(1).strip()
            break
    fields["registration_date"] = reg_date
    
    mut_patterns = [
        r"Mutation\s+No[:\s]*([A-Z/0-9\-]+)",
        r"Mutation\s+Number[:\s]*([A-Z/0-9\-]+)",
    ]
    mut_no = "NOT_FOUND"
    for pat in mut_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            mut_no = m.group(1).strip()
            break
    fields["mutation_number"] = mut_no
    
    return fields

def evaluate_field_extraction(gt_fields, pred_fields):
    """Compare GT vs predicted"""
    results = {}
    for key in gt_fields:
        gt_val = gt_fields[key]
        pred_val = pred_fields.get(key, "NOT_FOUND")
        
        if isinstance(gt_val, list):
            gt_str = ", ".join(gt_val).lower()
        else:
            gt_str = str(gt_val).lower()
        
        if isinstance(pred_val, list):
            pred_str = ", ".join(pred_val).lower()
        else:
            pred_str = str(pred_val).lower()
        
        # Exact match
        exact = 1 if gt_str.strip() == pred_str.strip() else 0
        # Fuzzy partial ratio
        fuzzy = fuzz.ratio(gt_str, pred_str) / 100.0
        # Token sort ratio for names
        token_sort = fuzz.token_sort_ratio(gt_str, pred_str) / 100.0
        
        results[key] = {
            "ground_truth": gt_val,
            "predicted": pred_val,
            "exact_match": exact,
            "fuzzy_score": round(fuzzy, 3),
            "token_sort_score": round(token_sort, 3)
        }
    return results
