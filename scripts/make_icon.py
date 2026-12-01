"""
Convert the generated logo JPG -> ICO (multi-size) for EXE embedding,
and produce a base64 PNG for inline use in HTML.
"""
import base64, os
from PIL import Image

SRC = r"C:\Users\comp4\.gemini\antigravity\brain\f9994973-b9ff-42cd-b9d4-9d6c18f24e29\solar_inventory_logo_1791288890249.jpg"
OUT_ICO = r"e:\.gemini\antigravity\scratch\solar_inventory\icon.ico"
OUT_PNG = r"e:\.gemini\antigravity\scratch\solar_inventory\templates\logo.png"
OUT_B64 = r"e:\.gemini\antigravity\scratch\solar_inventory\logo_b64.txt"

img = Image.open(SRC).convert("RGBA")

# Save as multi-size ICO (16, 32, 48, 64, 128, 256)
img.save(OUT_ICO, format="ICO", sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
print(f"ICO saved: {OUT_ICO}")

# Save a 64x64 PNG for inline use
img_small = img.resize((64, 64), Image.LANCZOS)
img_small.save(OUT_PNG, format="PNG")
print(f"PNG saved: {OUT_PNG}")

# Generate base64 for embedding directly in HTML (so no file needed at runtime)
with open(OUT_PNG, "rb") as f:
    b64 = base64.b64encode(f.read()).decode()
with open(OUT_B64, "w") as f:
    f.write(b64)
print(f"Base64 length: {len(b64)}")
print("Done!")
