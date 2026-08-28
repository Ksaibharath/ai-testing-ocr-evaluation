"""
Fix for numpy 2.x conflict - run this inside venv
python fix_numpy_issue.py
"""
import subprocess
import sys

print("Fixing numpy 2.x vs opencv 1.x conflict...")
print(f"Current Python: {sys.version}")

# Uninstall numpy 2.x and opencv
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "numpy", "opencv-python", "opencv-python-headless"], check=False)

# Install correct order: numpy 1.26.4 FIRST
subprocess.run([sys.executable, "-m", "pip", "install", "numpy==1.26.4", "--no-cache-dir", "--force-reinstall"], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "opencv-python-headless==4.9.0.80", "--no-cache-dir", "--force-reinstall"], check=True)

# Verify
import numpy, cv2
print(f"✅ Fixed: numpy {numpy.__version__}, cv2 {cv2.__version__}")
print("Now run: streamlit run app.py")
