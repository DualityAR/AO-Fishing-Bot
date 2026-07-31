# Setup Guide

## Prerequisites

- Windows 10 or 11
- [SikuliX](https://sikulix.com/) (required)
- Tesseract OCR (for fleet monitoring)

## 1. Install SikuliX

1. Download and install SikuliX from https://sikulix.com/
2. Open the SikuliX IDE
3. Open the file `macro/ArcaneOdyssey_Macro.sikuli`
4. Click **Run** (it will stay running in the background listening for hotkeys)

## 2. Run the Bot

### Option A: Using the EXE (Recommended)

1. Double-click `fishing_bot.exe` → **Run as Administrator**
2. Make sure the SikuliX macro is already running
3. Go to the **Fleet Tasks** tab and select your default task
4. Adjust all detection boxes to match your screen resolution
5. Press **Page Up** to start

### Option B: Running from Source

```bash
pip install -r requirements.txt
python fishing_bot.py