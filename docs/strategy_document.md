# Testing Strategy Document - AI Testing Engineer (OCR & Document AI)

## 1. Why did you choose the metrics you implemented (CER, WER, field-level exact match, faithfulness check)?

### CER (Character Error Rate)
**Why:** Land registry documents are number-critical. A single character error in Khasra No "123/45" → "123/46" changes legal identity of land. CER captures insertions/deletions/substitutions at finest granularity. Formula: Levenshtein distance / len(GT). Sensitive to OCR confusing "0" vs "O", "5" vs "S", which WER might miss if tokenization lumps.
**Tradeoff:** CER can be inflated by whitespace differences; we normalize but keep case-sensitive for numbers.

### WER (Word Error Rate)
**Why:** Captures word-level usability. For downstream NLP (field extraction), word errors break regex. Example: "Tehsil" misread as "TehsiI" (capital I) - CER low but WER shows token broken. Also aligns with human reading effort.
**Implementation:** Using jiwer with default transforms, fallback to dynamic programming if jiwer fails. We report both CER and WER because they diverge under degradations (blur causes char errors, skew causes word merge).

### Field-level Exact Match
**Why:** End-user doesn't care about full text, they care about critical fields: Owner, Khasra, Area, Registration No. A document with CER 5% but wrong Owner Name is legally useless. Exact Match is strict - required for legal compliance. We also compute fuzzy scores (RapidFuzz ratio, token_sort_ratio) to diagnose near-misses vs complete failures.
**Example:** Owner "Ramesh Kumar Sharma" OCR'd as "Ramesh Kumar Shanna" - Exact Match 0 but fuzzy 0.92, indicating OCR confusion r/m. This helps prioritize model improvement.
**Overall field accuracy:** Average exact match across 11 fields per doc, then macro-averaged.

### Faithfulness / Rewrite Check
**Why:** Modern OCR (especially LLM-augmented like Vision LLMs) may "helpfully" rewrite text instead of faithfully transcribing. In legal docs, rewriting is dangerous: OCR might "correct" "Malkajgiri" to "Malkajgiri" (same) or hallucinate "Malkajgiri District" when GT says "Medchal-Malkajgiri". We must detect plausible hallucinations.
**How:** Tokenize GT and OCR, find OCR tokens not in GT, compute similarity to closest GT token. If similarity 70-95%, flag as plausible rewrite. Also flag number rewrites separately (critical risk). Faithfulness score = % faithful tokens.
**Real-world example:** Tesseract sometimes reads "Khasra" as "Khasara" - plausible but wrong legal term. Our check flags it.

**Combined rationale:** CER/WER = raw OCR quality, Field-level = business utility, Faithfulness = legal safety. All three needed for production gate.

---

## 2. How would you expand this evaluation system if you had 100–200 real land registry documents?

### A. Dataset Curation & Golden Set
- **Stratified sampling:** Ensure coverage across states (Rajasthan, Haryana, Telangana, etc.), years (old typed vs new printed), languages (Hindi, Telugu, Tamil mixed), quality (good scan vs faded), types (Sale Deed, Mutation, Jamabandi).
- **Golden Set Management:** 100-200 docs → split 70% test, 30% golden (locked, versioned via DVC). Golden never used for training/tuning, only final evaluation.
- **Annotation pipeline:** Use Label Studio for full transcription + field tagging. Two annotators per doc + adjudicator. Compute IAA (Cohen's Kappa for fields, CER between annotators). Store GT in standardized JSON schema with versioning.

### B. Scaled Metrics & Automation
- **Per-field CER/WER:** Not just overall, but CER for Khasra field alone.
- **Confusion matrix for characters:** Which chars confused most (e.g., 5/S, 0/O).
- **Layout-aware metrics:** Use IoU for bounding boxes if OCR returns coordinates (Textract does). Evaluate reading order.
- **Language-specific metrics:** For mixed docs, compute CER per script (Latin vs Devanagari vs Telugu).
- **Automated pipeline:** 
  - Ingest: PDF → image (300 DPI, poppler) → preprocess → OCR → extraction → metrics.
  - Orchestration: Prefect/Airflow DAG, each doc as task, parallelized.
  - Storage: Results in Postgres + S3, metrics in MLflow.

### C. Robustness at Scale
- Instead of 1 degraded per doc, create matrix: 100 docs × 5 degradations = 500 tests. Compute degradation impact curves.
- Add real-world degradations: shadow, folded paper, watermark, bleed-through.

### D. Error Analysis Dashboard
- Build Streamlit/Gradio dashboard: filter by low field accuracy, show side-by-side GT vs OCR with highlighted diffs, allow human to label error type (stamp, blur, language).
- Cluster errors via embeddings to find systematic failures.

### E. Statistical Significance
- With 100-200 docs, compute confidence intervals (bootstrap) for CER/WER, not just mean. Use paired t-test for original vs degraded.

---

## 3. How would you design continuous/automated testing for a production OCR pipeline (including golden set management and confidence-based human review)?

### Architecture

```
[Scan Upload] → [Preprocess] → [OCR Engine + Confidence] → [Field Extraction + Confidence] → [Validation Rules] → [Decision: Auto-approve / Human Review / Reject]
                                      ↓
                              [Metrics & Logging] → [MLflow + Grafana]
                                      ↓
                              [Golden Set Evaluator (Nightly)]
```

### Golden Set Management
- **Golden Set:** 200-500 docs, manually verified, locked. Versioned in DVC + Git LFS. Each doc has GT text + fields + difficulty tags.
- **Canary Set:** 20 docs subset run on every PR (CI). Fail PR if CER degrades >2% or field accuracy drops >1%.
- **Full Golden:** Nightly run on main branch, results posted to Slack, stored in MLflow. Trend over time.
- **Golden refresh:** Quarterly, add new failure modes found in production (hard negatives). Retire old docs that are too easy.
- **Access control:** Golden GT encrypted, only evaluation service can read, to prevent training leakage.

### CI/CD Integration
- **Pre-commit:** Lint, unit tests for metrics.
- **PR pipeline:** 
  1. Build Docker image with OCR engine
  2. Run canary golden set (20 docs) → metrics
  3. Compare to baseline (previous main) - if regression > threshold, block merge
  4. Generate HTML report artifact
- **Main pipeline (nightly):** Full golden set, plus robustness suite (degraded versions), publish to dashboard.

### Confidence-Based Human Review
- **OCR confidence:** Tesseract provides per-word confidence (via `image_to_data`). EasyOCR/PaddleOCR also. Use it.
- **Field confidence:** Extraction regex gives no confidence, so train simple classifier: features = OCR confidence avg for field span + fuzzy match score + rule-based validation (e.g., Khasra pattern). Output confidence 0-1.
- **Routing logic:**
  - If all critical fields confidence >0.95 and validation rules pass (e.g., Registration No pattern, Date valid) → Auto-approve
  - If any critical field confidence 0.7-0.95 or validation warning → Human review queue (Label Studio)
  - If confidence <0.7 or critical field NOT_FOUND → Reject + manual entry
- **Human review UI:** Shows original image, OCR text with low-conf words highlighted red, GT suggestion, allows correction. Corrections fed back to golden set (after verification).
- **Active learning:** Sample low-confidence docs for annotation, retrain field extraction.

### Monitoring & Alerting
- **Metrics:** Track in production: avg CER (estimated via confidence proxy), field extraction failure rate, human review rate, turnaround time.
- **Drift detection:** Compare OCR confidence distribution week-over-week; if drops, alert (maybe scanner changed).
- **Grafana dashboards:** Field accuracy over time, per-state accuracy, degradation impact.
- **Logging:** Log every doc's OCR output, confidence, decision, with trace ID.

### Versioning & Rollback
- Model registry (MLflow): each OCR engine version + preprocessing params versioned.
- Can rollback to previous version if production metrics degrade.
- A/B testing: route 10% traffic to new model, compare human review rate.

---

## 4. What are the biggest risks if OCR errors go undetected in a land registry system, and how does your testing approach help mitigate them?

### Risks

1. **Wrongful Ownership Transfer (Legal & Financial Catastrophe)**
   - Error: Owner name "Ramesh Kumar Sharma" OCR'd as "Ramesh Kumar Verma" → property transferred to wrong person.
   - Impact: Lawsuits, financial loss, loss of trust in digitization.
   - Mitigation in our approach: Field-level exact match for owner_names, faithfulness check flags plausible name rewrites, confidence-based human review for low-confidence names.

2. **Land Boundary Disputes**
   - Error: Khasra No "123/45" → "123/46" or Area "2.5 Bigha" → "2.5 Bigha" but OCR reads "25 Bigha" (decimal miss).
   - Impact: Encroachment, overlapping claims, violence in rural areas.
   - Mitigation: CER sensitive to single-char errors, number-specific faithfulness check, validation rules (e.g., Khasra format regex, area range check).

3. **Registration Fraud**
   - Error: Registration No "RJ/JPR/2023/4567" misread, allowing duplicate registration or fake verification.
   - Impact: Fraudulent sales, black money.
   - Mitigation: Exact match for reg number, cross-check with government database API if available, flag number rewrites as critical.

4. **Compliance & Audit Failure**
   - Error: Date "15-03-2023" → "15-03-2028" (future date) passes unnoticed.
   - Impact: Audit fails, system not legally admissible.
   - Mitigation: Date validation (not future, plausible range), field accuracy metrics include date.

5. **Systematic Bias Against Regional Languages / Female Owners**
   - Error: Telugu village name fails, or "W/o" (Wife of) pattern not recognized, so female owners under-extracted.
   - Impact: Exclusion, gender bias.
   - Mitigation: Our GT includes female owner (Sunita Devi) and joint owners, plus Telugu mixed doc to surface this. At scale, stratified sampling ensures coverage.

6. **Hallucinated Legal Clauses**
   - Error: LLM-based OCR adds clause "free from encumbrances" when not present.
   - Impact: Legal misrepresentation.
   - Mitigation: Faithfulness score and rewrite detection directly target this.

### How Testing Helps
- **Prevention:** Golden set catches regressions before prod.
- **Detection:** Field-level metrics show which fields are risky (e.g., Khasra accuracy 70% vs Village 95%).
- **Transparency:** HTML report with error examples makes risks visible to non-technical stakeholders.
- **Human-in-loop:** Confidence routing ensures high-risk docs go to human, not auto-approved.

---

## 5. What additional robustness tests would you recommend beyond the degradations you already performed?

### Already Done
- Skew 2-3°, contrast reduction 0.6-0.8, blur 3px, Gaussian noise var 8, JPEG q40, combined.

### Additional Recommended

1. **Geometric:**
   - Perspective distortion (photo taken at angle, not flat scan)
   - Folded paper / crease shadow
   - Page curl, border shadows from book scanning

2. **Photometric:**
   - Uneven illumination / shadow from hand or phone
   - Overexposure / glare (flash)
   - Color cast (yellowed old paper)
   - Ink bleed-through (text from back side visible)

3. **Compression & Resolution:**
   - Low DPI (150 DPI vs 300)
   - Downscale-upscale artifacts
   - Binarization threshold variations

4. **Content Interference:**
   - Stamp/seal overlay at random positions with varying opacity (we simulated one, but need random)
   - Handwritten annotations over printed text
   - Watermark ("GOVT COPY", "DRAFT")
   - Coffee stains, dirt, torn edges

5. **Linguistic & Layout:**
   - Mixed script lines (Hindi + English in same line)
   - Vertical text (marginal notes)
   - Tables with missing borders
   - Multi-column with different fonts

6. **Adversarial / Edge:**
   - Very long document (10 pages) - test memory, reading order
   - Empty pages, blank fields
   - Duplicate pages

7. **Real-World Capture Simulation:**
   - Use actual phone camera photos of printed docs under different lighting, not just synthetic degradations
   - Crowdsource 50 real photos from field officers

### Implementation
- Build degradation library as composable transforms (like Albumentations for OCR).
- For each, measure impact curve: e.g., CER vs skew angle 0°-10°.
- Prioritize by production frequency: survey field team how often they see shadows vs blur.

---

## Conclusion
This framework prioritizes legal safety over raw accuracy. By combining CER/WER (technical), field exact match (business), faithfulness (safety), and robustness (real-world), we can ship OCR that is trustworthy for land records - where errors have human consequences.

For Kalpit's system, next steps would be: expand golden set to 200 docs with real data, add multilingual OCR (Indic scripts), and implement confidence-based human review to achieve <0.1% critical field error in production.
