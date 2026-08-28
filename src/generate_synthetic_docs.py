"""
Generate synthetic Indian Sale Deed documents for testing.
Creates 3 realistic documents with ground truth.
"""
from PIL import Image, ImageDraw, ImageFont
import os
import json
import textwrap

# Define ground truth data for 3 documents
DOCS = [
    {
        "id": "doc_01",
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
        "mutation_number": "MUT/RJ/2023/1122",
        "full_text": """SALE DEED

This Sale Deed is executed on this 15th day of March, 2023 at Jaipur, Rajasthan.

BETWEEN

Shri Ramesh Kumar Sharma S/o Shri Shyam Lal Sharma, aged about 45 years, residing at Village Rampur, Tehsil Jaipur, District Jaipur, Rajasthan - 302001 (hereinafter called the VENDOR, which expression shall mean and include his heirs, executors, administrators and assigns)

AND

Shri Amit Patel S/o Shri Harish Patel, aged about 38 years, residing at 12, Civil Lines, Jaipur, Rajasthan (hereinafter called the VENDEE)

WHEREAS the Vendor is the absolute owner and in possession of agricultural land bearing Khasra No. 123/45 measuring 2.5 Bigha (approx 1500 Sq. Yards) situated at Village Rampur, Tehsil Jaipur, District Jaipur, Rajasthan.

Boundaries:
East: Land of Mohan Lal
West: Road 20 ft wide
North: Land of Suresh Kumar
South: Land of Ramlal

The Vendor has agreed to sell the said property for a total sale consideration of Rs. 25,00,000/- (Rupees Twenty Five Lakhs Only).

The possession of the said property has been handed over to the Vendee.

Registration No: RJ/JPR/2023/4567
Date: 15-03-2023
Mutation No: MUT/RJ/2023/1122

Witnesses:
1. Mohan Lal S/o Ram Kishan
2. Suresh Chand S/o Bhagwan Das

Sd/- Vendor
Sd/- Vendee

Registrar Office, Jaipur
Stamp Duty Paid: Rs. 1,50,000/-
Seal and Signature of Sub-Registrar

Note: This document is subject to verification at Sub-Registrar Office, Jaipur.
"""
    },
    {
        "id": "doc_02",
        "owner_names": ["Sunita Devi"],
        "father_husband_name": "Rajesh Singh (Husband)",
        "survey_plot_khasra": "Plot No. 78/9, Khewat No. 45",
        "area": "1200 Sq. Ft. (111.48 Sq. Mtr)",
        "village": "Kheri",
        "tehsil": "Sohna",
        "district": "Gurugram",
        "state": "Haryana",
        "registration_number": "HR/GGN/2022/8910",
        "registration_date": "22-07-2022",
        "mutation_number": "MUT/HR/2022/3345",
        "full_text": """DEED OF SALE - HARYANA

This Deed of Sale is made on 22nd July 2022 at Sohna, Gurugram.

SELLER: Smt. Sunita Devi W/o Shri Rajesh Singh, D/o Shri Ram Avtar, aged 42 years, R/o Village Kheri, Tehsil Sohna, District Gurugram, Haryana - 122103

PURCHASER: Shri Vikram Yadav S/o Shri Dharam Singh, R/o House No. 45, Sector 15, Gurugram, Haryana.

PROPERTY DETAILS:
All that piece and parcel of residential plot bearing Plot No. 78/9, Khewat No. 45, Khatauni No. 112, measuring 1200 Sq. Ft. (111.48 Sq. Mtr), situated in Village Kheri, Tehsil Sohna, District Gurugram, Haryana.

Bounded as:
East: Plot No. 78/10
West: 24 ft wide road
North: Plot No. 77
South: Plot No. 79

Consideration: Rs. 18,50,000/- (Rupees Eighteen Lakh Fifty Thousand Only)

The Seller hereby declares that the said property is free from all encumbrances.

Registration Number: HR/GGN/2022/8910
Registration Date: 22-07-2022
Mutation Number: MUT/HR/2022/3345

In presence of witnesses:
1. Ram Avtar S/o Chander Singh
2. Poonam Devi W/o Suresh Kumar

Signatures:
Seller: Sunita Devi
Purchaser: Vikram Yadav

Sub-Registrar, Sohna
Stamp: GOVT OF HARYANA - REGISTRATION DEPARTMENT
E-Stamp No: IN-HR12345678901234J

Conditions: As per Haryana Registration Act.
"""
    },
    {
        "id": "doc_03",
        "owner_names": ["Abdul Karim", "Fatima Begum"],
        "father_husband_name": "Mohammed Yusuf (Father of Abdul Karim)",
        "survey_plot_khasra": "Survey No. 56/B, Plot No. 45",
        "area": "2500 Sq. Yards (2090 Sq. Mtr)",
        "village": "Alwal",
        "tehsil": "Malkajgiri",
        "district": "Medchal-Malkajgiri",
        "state": "Telangana",
        "registration_number": "TG/MED/2023/1245",
        "registration_date": "10-11-2023",
        "mutation_number": "MUT/TG/2023/9876",
        "full_text": """SALE DEED - TELANGANA STATE

Document No: TG/MED/2023/1245
Date: 10-11-2023
SRO: Malkajgiri

This Sale Deed executed between:

VENDORS:
1. Mr. Abdul Karim S/o Mohammed Yusuf, aged 50 years
2. Mrs. Fatima Begum W/o Abdul Karim, aged 45 years
Both residing at H.No. 12-34, Alwal, Malkajgiri, Medchal-Malkajgiri District, Telangana - 500010

And

VENDEE: Mr. Ravi Kumar Reddy S/o Krishna Reddy, aged 40 years, R/o Plot No. 12, Jubilee Hills, Hyderabad, Telangana.

Property Schedule:
All that the piece and parcel of land bearing Survey No. 56/B, Plot No. 45, admeasuring 2500 Sq. Yards (2090 Sq. Mtr), situated at Alwal Village, Malkajgiri Mandal, Medchal-Malkajgiri District, Telangana State.

Boundaries:
East: Plot No. 46
West: 30 ft Road
North: Plot No. 44
South: Plot No. 40 ft Road

Market Value: Rs. 75,00,000/- (Rupees Seventy Five Lakhs Only)
Sale Consideration: Rs. 75,00,000/-

The Vendors have handed over vacant possession.

Registration No: TG/MED/2023/1245
Date of Registration: 10-11-2023
Mutation No: MUT/TG/2023/9876
E-Challan No: TG-2023-456789

Witnesses:
1. Mohammed Ali S/o Ahmed Ali
2. Lakshmi Reddy D/o Venkat Reddy

Executed by Vendors and Vendee

Seal: SUB REGISTRAR OFFICE MALKAJGIRI
Stamp Duty: Rs. 4,50,000/- Paid
Registration Fee: Rs. 75,000/-

Note: Document contains Telugu and English mixed - Village Name in Telugu: అల్వాల్
"""
    }
]

def get_font(size=24):
    # Try to find a good font
    possible_fonts = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSerif.ttf"
    ]
    for fp in possible_fonts:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except:
                pass
    return ImageFont.load_default()

def create_document_image(doc, output_path, width=2480, height=3508):
    """Create a high-res image resembling scanned document"""
    # A4 at 300 dpi ~ 2480x3508
    img = Image.new('RGB', (width, height), color='white')
    draw = ImageDraw.Draw(img)
    
    # Fonts
    title_font = get_font(42)
    body_font = get_font(28)
    small_font = get_font(22)
    
    # Draw border
    draw.rectangle([(40, 40), (width-40, height-40)], outline='black', width=3)
    draw.rectangle([(50, 50), (width-50, height-50)], outline='black', width=1)
    
    # Title
    y = 80
    draw.text((width//2, y), "GOVERNMENT OF INDIA", font=small_font, fill='black', anchor='mt')
    y += 50
    draw.text((width//2, y), f"STATE: {doc['state'].upper()}", font=small_font, fill='black', anchor='mt')
    y += 70
    
    # Main title SALE DEED
    draw.text((width//2, y), "SALE DEED", font=title_font, fill='black', anchor='mt')
    y += 80
    
    # Registration info top right
    draw.text((width-200, 180), f"Doc No: {doc['registration_number']}", font=small_font, fill='black', anchor='rt')
    draw.text((width-200, 210), f"Date: {doc['registration_date']}", font=small_font, fill='black', anchor='rt')
    
    # Body text wrapped
    margin = 120
    max_width_chars = 90
    lines = doc['full_text'].split('\n')
    y += 20
    for line in lines:
        if not line.strip():
            y += 30
            continue
        # Wrap long lines
        wrapped = textwrap.wrap(line, width=max_width_chars) if len(line) > max_width_chars else [line]
        for wline in wrapped:
            if y > height - 200:
                break
            draw.text((margin, y), wline, font=body_font, fill='black')
            y += 38
    
    # Simulate stamp - red circle
    stamp_x, stamp_y = width - 600, height - 600
    # Red stamp
    draw.ellipse([(stamp_x, stamp_y), (stamp_x+350, stamp_y+350)], outline='red', width=4)
    draw.ellipse([(stamp_x+10, stamp_y+10), (stamp_x+340, stamp_y+340)], outline='red', width=2)
    draw.text((stamp_x+175, stamp_y+120), "REGISTERED", font=get_font(24), fill='red', anchor='mm')
    draw.text((stamp_x+175, stamp_y+160), f"{doc['district'].upper()}", font=get_font(20), fill='red', anchor='mm')
    draw.text((stamp_x+175, stamp_y+200), f"{doc['registration_date']}", font=get_font(18), fill='red', anchor='mm')
    draw.text((stamp_x+175, stamp_y+240), "GOVT SEAL", font=get_font(16), fill='red', anchor='mm')
    
    # Simulate signature lines
    draw.line([(margin, height-400), (margin+400, height-400)], fill='black', width=2)
    draw.text((margin, height-380), "Vendor Signature", font=small_font, fill='black')
    
    draw.line([(width-margin-400, height-400), (width-margin, height-400)], fill='black', width=2)
    draw.text((width-margin-300, height-380), "Sub-Registrar", font=small_font, fill='black')
    
    # Add some noise to simulate scan - light gray dots
    # (skip for original, will add in degraded)
    
    img.save(output_path, dpi=(300,300))
    print(f"Created {output_path}")

def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    original_dir = os.path.join(base_dir, "data", "original")
    gt_dir = os.path.join(base_dir, "data", "ground_truth")
    os.makedirs(original_dir, exist_ok=True)
    os.makedirs(gt_dir, exist_ok=True)
    
    for doc in DOCS:
        img_path = os.path.join(original_dir, f"{doc['id']}.png")
        create_document_image(doc, img_path)
        
        # Save ground truth full text
        txt_path = os.path.join(gt_dir, f"{doc['id']}_full.txt")
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(doc['full_text'])
        
        # Save structured JSON
        structured = {
            "document_id": doc['id'],
            "owner_names": doc['owner_names'],
            "father_husband_name": doc['father_husband_name'],
            "survey_plot_khasra": doc['survey_plot_khasra'],
            "area": doc['area'],
            "village": doc['village'],
            "tehsil": doc['tehsil'],
            "district": doc['district'],
            "state": doc['state'],
            "registration_number": doc['registration_number'],
            "registration_date": doc['registration_date'],
            "mutation_number": doc['mutation_number']
        }
        json_path = os.path.join(gt_dir, f"{doc['id']}_fields.json")
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(structured, f, indent=2, ensure_ascii=False)
        
        print(f"Ground truth saved for {doc['id']}")

if __name__ == "__main__":
    main()
