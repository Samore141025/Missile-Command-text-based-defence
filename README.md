# 🚀 Missile Command: Terminal Edition

A complete, production-ready classic **Missile Command** defense game built for the terminal using Python and `curses`. Defend Earth from incoming ballistic threats with precision targeting, strategic ammo types, and chain-reaction explosions!

![Game Preview](https://img.shields.io/badge/Status-100%25%20WORKING-brightgreen)
![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 🎮 Features

- **Authentic Arcade Gameplay**: Falling ballistic tracks, city/base defense, and infinite wave progression.
- **Physics-Based Mechanics**: Constant velocity trajectories and smooth collision detection.
- **Bonus Targets**: Intercept high-altitude horizontal **Satellites** (`🛰️`) for massive point bonuses.
- **Advanced UI**:
  - Stylized **Intro Screen** with ASCII art.
  - Professional **Pause Menu** overlay.
  - High-score system with local persistence (`highscore.txt`).
- **Visual Effects**: Screen shake, multi-phase particle explosions, and movement trails.
- **Customizable Difficulty**: Smart tracking mode and multiple ammo types (Normal, Fast, Slow).

---

## 🕹️ Controls (Keyboard Only)

| Key | Action |
|-----|--------|
| **H / J / K / L** | Move Targeting Crosshair (Vim-style) |
| **Arrow Keys** | Move Targeting Crosshair |
| **SPACE** | Fire Missile from nearest base (Hold for Fast-Fire) |
| **TAB** | Cycle Ammo Types (Normal, Fast, Slow) |
| **T** | Toggle Smart Track Mode (Auto-Intercept) |
| **R** | Reload all bases (10s Cooldown) |
| **P** | Pause / Resume Game |
| **Q** | Quit Mission |

---

## 🛠️ Installation

### 1. Requirements
Ensure you have Python 3.8+ installed.

### 2. Install Dependencies
If you are on **Windows**, you must install `windows-curses`:
```bash
pip install -r requirements.txt
```

### 3. Run the Game
```bash
python missile.py
```

---

## 📈 Gameplay Mechanics

- **Cities**: 6 cities to defend. If all are destroyed, the mission fails.
- **Bases**: 3 defensive bases that supply ammo. Bases can be disabled if hit by an enemy!
- **Fuel**: Limited missiles per wave. Use them strategically.
- **Chain Reactions**: Explosions can destroy multiple enemy missiles simultaneously.
- **Prediction**: Use the **T key** to enable a smart interceptor mode that calculates leading targets.

---

## 📝 High Scores
The game automatically saves your top 10 performances in `highscore.txt`. Can you become the Ultimate Defender?

---

### *Good luck, Commander. Earth’s survival is in your hands.* 🛡️🌍
