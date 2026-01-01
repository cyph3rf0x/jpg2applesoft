# jpg2applesoft

# Apple II Lo-Res Image Dithering Tool

Convert modern images into **Apple II AppleSoft BASIC low-resolution graphics** using **Floyd–Steinberg dithering**.

This tool takes a JPG/PNG image, scales it to the Apple II **40×40 lo-res grid**, reduces it to the **16-color Apple II palette**, and outputs a ready-to-run **AppleSoft BASIC program** that draws the image using `GR` mode.

Perfect for:
- Apple II demos
- Retro graphics experiments
- Vintage computing art
- Generating `DATA`-driven BASIC graphics

---

## Features

- Converts any image format supported by Pillow (JPG, PNG, etc.)
- Scales images to **40×40 Apple II lo-res resolution**
- **Floyd–Steinberg dithering** for better tonal detail
- Uses the **Apple II lo-res 16-color palette**
- Outputs a clean **AppleSoft BASIC** program
- Correct Apple II coordinate system:
  - `(0,0)` = upper-left
  - `(39,39)` = lower-right


---

## Requirements

- **Python 3.8+**
- **Pillow (PIL fork)**


## Installation

Install dependencies:

```bash
python -m pip install pillow
```

## Usage:
```
python a2jpg2lowres.py input.jpg output.bas
```

- This will generate an AppleSoft BASIC program (output.bas) containing:
- GR / HOME
- A nested FOR X / FOR Y loop
- DATA statements with 1,600 color values
- PLOT X,Y drawing commands


