"""
Create degraded versions for robustness testing.
Implements:
- Slight skew / rotation
- Reduced contrast / brightness
- Mild blur / noise
- JPEG compression artifacts
"""
import cv2
import numpy as np
import os
import random
from PIL import Image

def degrade_skew(image, angle=2.5):
    """Slight skew / rotation"""
    (h, w) = image.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return rotated

def degrade_contrast_brightness(image, alpha=0.7, beta=-20):
    """Reduced contrast (alpha <1) and brightness (beta negative)"""
    # alpha = contrast, beta = brightness
    adjusted = cv2.convertScaleAbs(image, alpha=alpha, beta=beta)
    return adjusted

def degrade_blur(image, ksize=3):
    """Mild Gaussian blur"""
    blurred = cv2.GaussianBlur(image, (ksize, ksize), 0)
    return blurred

def degrade_noise(image, var=10):
    """Add Gaussian noise"""
    row, col, ch = image.shape
    mean = 0
    sigma = var**0.5
    gauss = np.random.normal(mean, sigma, (row, col, ch))
    gauss = gauss.reshape(row, col, ch)
    noisy = image.astype(np.float32) + gauss
    noisy = np.clip(noisy, 0, 255).astype(np.uint8)
    return noisy

def degrade_jpeg_compression(image, quality=30):
    """Simulate JPEG compression"""
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
    _, encimg = cv2.imencode('.jpg', image, encode_param)
    decimg = cv2.imdecode(encimg, 1)
    return decimg

def create_degraded_version(input_path, output_path, degradation_type="combined"):
    img = cv2.imread(input_path)
    if img is None:
        raise ValueError(f"Cannot read {input_path}")
    
    if degradation_type == "skew":
        out = degrade_skew(img, angle=random.uniform(1.5, 3.5))
    elif degradation_type == "contrast":
        out = degrade_contrast_brightness(img, alpha=random.uniform(0.6, 0.8), beta=random.uniform(-30, -10))
    elif degradation_type == "blur":
        out = degrade_blur(img, ksize=3)
    elif degradation_type == "noise":
        out = degrade_noise(img, var=15)
    elif degradation_type == "jpeg":
        out = degrade_jpeg_compression(img, quality=random.randint(20, 50))
    elif degradation_type == "combined":
        # Apply sequence: skew + contrast reduction + blur + jpeg + noise
        out = degrade_skew(img, angle=2.0)
        out = degrade_contrast_brightness(out, alpha=0.7, beta=-15)
        out = degrade_blur(out, ksize=3)
        out = degrade_noise(out, var=8)
        out = degrade_jpeg_compression(out, quality=40)
    else:
        out = img
    
    cv2.imwrite(output_path, out)
    print(f"Created degraded {degradation_type}: {output_path}")
    return out

def batch_degrade(input_dir, output_dir, types=None):
    if types is None:
        types = ["combined"]  # at least one as per requirement
        # For thoroughness we also create individual types for analysis
        # but requirement is at least one per doc, we do combined
    
    os.makedirs(output_dir, exist_ok=True)
    for fname in sorted(os.listdir(input_dir)):
        if not fname.lower().endswith(('.png','.jpg','.jpeg')):
            continue
        in_path = os.path.join(input_dir, fname)
        name, ext = os.path.splitext(fname)
        
        # Requirement: at least one degraded version per document
        # We create combined as primary
        out_path = os.path.join(output_dir, f"{name}_degraded_combined{ext}")
        create_degraded_version(in_path, out_path, "combined")
        
        # Additional degradations for deeper analysis (optional, good for report)
        for deg_type in ["skew", "contrast", "blur", "jpeg"]:
            out_path_extra = os.path.join(output_dir, f"{name}_degraded_{deg_type}{ext}")
            create_degraded_version(in_path, out_path_extra, deg_type)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    batch_degrade(args.input, args.output)
