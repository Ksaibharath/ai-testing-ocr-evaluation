"""
OCR Engine abstraction - supports Tesseract (primary), EasyOCR, PaddleOCR
Clearly mentions tool and settings used.

For this project, we use Tesseract OCR 5.5.0 with:
- OEM 3 (Default LSTM)
- PSM 6 (Assume uniform block of text)
- Language: eng
- DPI 300, with preprocessing: grayscale + threshold

Fallbacks documented for production.
WINDOWS COMPATIBLE: auto-detects Tesseract path
"""
import os
import sys
import cv2
import pytesseract
from PIL import Image
import logging
import tempfile
import platform

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def setup_tesseract_windows():
    """Auto-configure Tesseract path on Windows"""
    if platform.system() == "Windows":
        # Common Windows install paths
        possible_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            os.path.expanduser(r"~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"),
            r"C:\Tesseract-OCR\tesseract.exe",
        ]
        # Check if already in PATH
        try:
            pytesseract.get_tesseract_version()
            logger.info("Tesseract found in PATH")
            return True
        except:
            pass
        
        # Try common paths
        for path in possible_paths:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                logger.info(f"Found Tesseract at: {path}")
                try:
                    pytesseract.get_tesseract_version()
                    return True
                except Exception as e:
                    logger.warning(f"Tesseract at {path} failed: {e}")
        
        # Check env variable
        env_path = os.getenv("TESSERACT_CMD")
        if env_path and os.path.exists(env_path):
            pytesseract.pytesseract.tesseract_cmd = env_path
            logger.info(f"Using Tesseract from env TESSERACT_CMD: {env_path}")
            return True
        
        logger.warning("""
        Tesseract not found! Please install:
        1. Download installer from: https://github.com/UB-Mannheim/tesseract/wiki
        2. Install to default location: C:\\Program Files\\Tesseract-OCR\\
        3. Add to PATH or set env: set TESSERACT_CMD=C:\\Program Files\\Tesseract-OCR\\tesseract.exe
        4. Restart terminal
        """)
        return False
    else:
        # Linux/Mac - assume in PATH
        return True

class OCREngine:
    def __init__(self, engine="tesseract"):
        self.engine = engine
        self.tesseract_config = r'--oem 3 --psm 6 -l eng'
        # Setup for Windows
        setup_tesseract_windows()
        logger.info(f"Initialized OCR Engine: {engine} with config {self.tesseract_config}")
        # For temp file handling cross-platform
        self.temp_dir = tempfile.gettempdir()
    
    def preprocess_image(self, image_path):
        """Basic preprocessing to improve OCR"""
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read image {image_path}")
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        # Mild denoising and thresholding - Otsu threshold
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return thresh
    
    def run_tesseract(self, image_path, preprocess=True):
        # Cross-platform temp file
        temp_path = os.path.join(self.temp_dir, "temp_ocr.png")
        try:
            if preprocess:
                processed = self.preprocess_image(image_path)
                cv2.imwrite(temp_path, processed)
                text = pytesseract.image_to_string(Image.open(temp_path), config=self.tesseract_config)
            else:
                text = pytesseract.image_to_string(Image.open(image_path), config=self.tesseract_config)
            return text
        except Exception as e:
            logger.error(f"Tesseract failed on {image_path}: {e}")
            logger.error("Make sure Tesseract is installed and in PATH. Windows: https://github.com/UB-Mannheim/tesseract/wiki")
            raise
        finally:
            # Cleanup temp file
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except:
                    pass
    
    def run_easyocr(self, image_path):
        try:
            import easyocr
            reader = easyocr.Reader(['en'], gpu=False)
            result = reader.readtext(image_path, detail=0, paragraph=True)
            return "\n".join(result)
        except ImportError:
            logger.warning("EasyOCR not installed, falling back to Tesseract")
            return self.run_tesseract(image_path)
        except Exception as e:
            logger.error(f"EasyOCR failed: {e}, fallback to Tesseract")
            return self.run_tesseract(image_path)
    
    def run_paddleocr(self, image_path):
        try:
            from paddleocr import PaddleOCR
            ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
            result = ocr.ocr(image_path, cls=True)
            texts = []
            if result and result[0]:
                for line in result[0]:
                    texts.append(line[1][0])
            return "\n".join(texts)
        except ImportError:
            logger.warning("PaddleOCR not installed, falling back to Tesseract")
            return self.run_tesseract(image_path)
        except Exception as e:
            logger.error(f"PaddleOCR failed: {e}, fallback to Tesseract")
            return self.run_tesseract(image_path)
    
    def extract_text(self, image_path):
        if self.engine == "tesseract":
            return self.run_tesseract(image_path)
        elif self.engine == "easyocr":
            return self.run_easyocr(image_path)
        elif self.engine == "paddleocr":
            return self.run_paddleocr(image_path)
        else:
            return self.run_tesseract(image_path)
    
    def batch_process(self, input_dir, output_dir):
        os.makedirs(output_dir, exist_ok=True)
        results = {}
        for fname in sorted(os.listdir(input_dir)):
            if fname.lower().endswith(('.png','.jpg','.jpeg','.tiff','.bmp')):
                in_path = os.path.join(input_dir, fname)
                logger.info(f"Processing {fname} with {self.engine}")
                try:
                    text = self.extract_text(in_path)
                    out_path = os.path.join(output_dir, os.path.splitext(fname)[0] + ".txt")
                    with open(out_path, 'w', encoding='utf-8') as f:
                        f.write(text)
                    results[fname] = text
                except Exception as e:
                    logger.error(f"Failed on {fname}: {e}")
                    results[fname] = ""
        return results

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="OCR Engine - Tesseract/EasyOCR/PaddleOCR")
    parser.add_argument("--input", required=True, help="Input image folder")
    parser.add_argument("--output", required=True, help="Output txt folder")
    parser.add_argument("--engine", default="tesseract", choices=["tesseract","easyocr","paddleocr"])
    args = parser.parse_args()
    
    engine = OCREngine(engine=args.engine)
    engine.batch_process(args.input, args.output)
    print(f"Done. Outputs in {args.output}")
