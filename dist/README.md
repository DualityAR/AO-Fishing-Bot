# Arcane Odyssey Fishing Bot + SikuliX Macro

**A complete computer-vision and OCR automation system** for fishing in Roblox: *Arcane Odyssey*.

This repository contains **both** the main Python application and the external SikuliX macro required for precise mouse actions (bait switching, fleet tasks, recover, and shipyard repair).

---

## Disclaimer

This project is for **educational purposes only**. Using automation may violate Roblox and Arcane Odyssey Terms of Service. Use at your own risk.

---

## Features

- Real-time bite detection using frame differencing (`mss` + `numpy`)
- Tesseract OCR with contrast normalization for reading fleet resources
- Smart Recover Mode (END key) and Restock (HOME key)
- Email alerts for startup, timeouts, fleet warnings, and session summaries
- Live graphs, position presets, overlay, and detailed logging
- External **SikuliX** macro for reliable coordinate-based clicks

---

## Repository Contents

- `fishing_bot.py` — Clean, well-documented source code
- `fishing_bot.exe` — Ready-to-use executable
- `macro/ArcaneOdyssey_Macro.sikuli` — Required SikuliX script
- `docs/setup-guide.md` — Full setup instructions
- `screenshots/` — GUI screenshots

---

## Quick Start

1. Install **SikuliX** (see `docs/setup-guide.md`)
2. Run the SikuliX macro **as Administrator**
3. Run `fishing_bot.exe` **as Administrator**
4. Configure detection boxes and settings in the GUI
5. Press **Page Up** to start

> The Python bot sends keyboard signals that the SikuliX macro listens for.

---

## Screenshots


### Main Interface
![Main Tab](screenshots/1-main-tab.png)

### Fleet Tasks
![Fleet Tasks](screenshots/2-fleet-tasks.png)

### Detection Settings
![Detection](screenshots/3-detection.png)

### Fleet Monitor
![Fleet Monitor](screenshots/4-fleet-monitor.png)

### Console Log
![Console](screenshots/5-console.png)

### Statistics
![Statistics](screenshots/6-statistics.png)

### Email Setup
![Console](screenshots/7-email-setup.png)

## License

MIT License