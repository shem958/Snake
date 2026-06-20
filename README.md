# Snake Reimagined 🐍✨

A modern, feature-rich, and premium reimagining of the classic arcade Snake game built in Python using Pygame. This project transforms the traditional single-file script into an object-oriented, highly configurable game with advanced mechanics, themes, local multiplayer, smart AI, and procedural audio.

---

## Features

### 1. Gameplay & Mechanics
- **Power-Ups & Debuffs**:
  - ⚡ *Speed Boost*: Temporarily accelerates the snake.
  - ⏳ *Slow Motion*: Decelerates the speed for easier maneuvering.
  - 🛡️ *Shield/Ghost Mode*: Grants temporary immunity, allowing you to pass through your own tail, opposing snakes, and boundaries.
  - 🟡 *Double Points*: Spawns a golden apple that doubles score gains.
- **Dynamic Obstacles**:
  - 🌀 *Portals*: Travel through matching portal pairs (Orange and Blue) to emerge on the other side.
  - 🚧 *Moving Barriers*: Obstacles that slide back and forth across the board.
- **Multiple Food Types**:
  - 🍎 *Standard Apple*: Traditional growth (+1 segment) and points (+10).
  - 🤢 *Rotten Spores*: Toxic food that shrinks the snake’s tail and penalizes score (-5).
  - 🐭 *Moving Prey*: Active mice that detect snakes and flee, rewarding high points (+25) and growth (+2) if caught.
- **Game Modes**:
  - 🏆 *Classic*: Standard growth and survival.
  - ⏱️ *Time Attack*: Start with 60 seconds. Eat food to add bonus seconds. Get the highest score before time runs out.
  - 🩺 *Survival*: Hunger bar decays over time; forced to feed continuously to stay alive.

---

### 2. Multi-player & AI
- **Single Player**: Compete against food and high scores.
- **Local Co-op**: Two players on the same screen working together without colliding.
- **Local Versus (Tron-style)**: Trap your opponent and force them to crash into your tail or walls.
- **AI Opponents**: Spawn automated enemy snakes that run BFS (Breadth-First Search) pathfinding to compete for food.

---

### 3. Visuals & Audio
- **Fluid Movement**: Linear position interpolation rendering at 60 FPS on top of a deterministic logic grid.
- **Theme Engine**:
  - 📺 *Classic Retro*: Monochrome green-screen style with scanlines and blocky retro elements.
  - 🌌 *Cyberpunk*: Glowing neon trails, particle bursts, and dark neon palettes.
  - 🎨 *Dark Mode*: Clean rounded pastel-colored shapes with a minimalist charcoal layout.
- **Procedural Sound**: Audio waveforms (Sine, Square, Sawtooth) generated in-memory to synthesize eat chirps, turn ticks, arpeggios, and crash sub-bass drops.
- **Adaptive Music**: Synthesizes looping lo-fi background tracks whose tempo scales dynamically with speed changes.

---

### 4. Code Architecture & Persistence
- **Clean OOP Separation**: Separated logic across specialized modules (`Snake`, `Food`, `Config`, `ThemeEngine`, `SoundEngine`, `Leaderboard`, `GameEngine`).
- **External Configuration**: Abstracted keys, grid size, speed, volume, and themes into `config.json`.
- **State Serialization**: Press `ESC` or `P` to pause and serialize the exact game state into `save_game.json`. Resume it anytime from the Main Menu.
- **Persistent Leaderboard**: Stores and showcases top 10 scores per game mode in `leaderboard.json`.

---

## Installation & Running

### Requirements
- Python 3.x
- Pygame (`pip install pygame`)

### Run Game
Start the launcher:
```bash
python snake.py
```

---

## Controls

| Action | Player 1 | Player 2 / AI |
|---|---|---|
| **Movement** | Arrow Keys (Up, Down, Left, Right) | WASD Keys (W, S, A, D) |
| **Pause/Resume** | `Escape` or `P` | - |
| **Menu Navigation** | Mouse Click | - |
