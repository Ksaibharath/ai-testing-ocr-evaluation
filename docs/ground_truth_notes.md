# Ground Truth Notes

## Documents Overview
We generated 3 synthetic Sale Deeds representing diverse Indian states to test robustness:

### Doc 01 - Rajasthan (Jaipur)
- Owner: Ramesh Kumar Sharma
- Khasra: 123/45, Area: 2.5 Bigha
- Village Rampur, Tehsil Jaipur, District Jaipur
- Reg No RJ/JPR/2023/4567, Date 15-03-2023

### Doc 02 - Haryana (Gurugram)
- Owner: Sunita Devi (female owner - tests W/o pattern)
- Plot 78/9, Area 1200 Sq Ft
- Village Kheri, Tehsil Sohna, District Gurugram
- Reg HR/GGN/2022/8910, Date 22-07-2022

### Doc 03 - Telangana (Medchal-Malkajgiri)
- Joint owners: Abdul Karim & Fatima Begum (tests multi-owner)
- Survey 56/B, Area 2500 Sq Yards
- Village Alwal, Tehsil Malkajgiri, District Medchal-Malkajgiri
- Reg TG/MED/2023/1245, Date 10-11-2023
- Contains Telugu mixed: అల్వాల్

## Difficulties Encountered (and how handled)

### 1. Stamps, Seals
- **Issue**: Red circular "REGISTERED" seal overlaps text, causes OCR to insert random characters, breaks line segmentation.
- **Handling**: In GT, we transcribe text ignoring seal. In notes, we flag seal area as difficult. In evaluation, we expect higher WER near seal coordinates.
- **Production mitigation**: Seal detection + inpainting before OCR, or train seal-robust model.

### 2. Handwriting / Signatures
- **Issue**: Signature lines and handwritten names ("Sd/- Vendor") are cursive, not recognized by printed-text OCR.
- **Handling**: GT includes "[Signature]" placeholder? For this task, we transcribed as "Sd/- Vendor" to keep faithful. Field extraction should not rely on signatures.
- **Mitigation**: Separate HTR model for signatures, or ignore signature regions via layout analysis.

### 3. Poor Quality / Scan Artifacts
- **Issue**: Real scans have low DPI, skew, shadows.
- **Handling**: Simulated via degraded versions: skew 2-3°, contrast reduction 0.6-0.8, blur, JPEG q20-50, Gaussian noise.
- **Result**: CER increased from ~0.05 to ~0.15 in tests, showing fragility.

### 4. Mixed Language
- **Issue**: Doc 03 has Telugu village name. Tesseract eng model fails (outputs gibberish or blank).
- **Handling**: GT keeps Telugu Unicode. OCR output will have high error for that token - documented as expected failure. Need multilingual model (eng+tel).
- **Production**: Language detection per block + appropriate OCR model.

### 5. Layout Complexity
- **Issue**: Boundaries listed as East/West/North/South, tables, multi-line addresses confuse PSM 6.
- **Handling**: PSM 6 assumes uniform block, may merge columns. Alternative PSM 3 (fully automatic) or 4 (single column) could be tested. We document PSM choice.

### 6. Numbers Criticality
- **Issue**: Khasra numbers like "123/45" often misread as "123/45" vs "123/4S" (S vs 5). Area numbers critical.
- **Handling**: GT preserves exact formatting. Faithfulness check flags number rewrites as high-risk.

### 7. Owner Name Variations
- **Issue**: Prefixes Shri/Smt/Mr, suffixes S/o, W/o, D/o. Female owners use W/o.
- **Handling**: GT stores normalized owner_names list. Extraction uses multiple regex patterns to capture variants.

## Ground Truth Quality Assurance
- Full text double-checked against image generation script.
- Structured fields extracted manually from full text, cross-verified.
- For real 100-200 docs, would need:
  - Two independent annotators + adjudication
  - Inter-annotator agreement (IAA) metrics
  - Versioning (DVC or similar)

## Files
- `doc_XX_full.txt`: Full readable transcription
- `doc_XX_fields.json`: Structured JSON with 11 fields

## Example Field JSON
```json
{
  "document_id": "doc_01",
  "owner_names": ["Ramesh Kumar Sharma"],
  "father_husband_name": "Shyam Lal Sharma",
  "survey_plot_khasra": "Khasra No. 123/45",
  "area": "2.5 Bigha (approx 1500 Sq. Yards)",
  "village": "Rampur",
  "tehsil": "Jaipur",
  "district": "Jaipur",
  "state": "Rajasthan",
  "registration_number": "RJ/JPR/2023/4567",
  "registration_date": "15-03-2023",
  "mutation_number": "MUT/RJ/2023/1122"
}
```
