# Orbit Wars — Kaggle Competition Bot

An AI agent for the [Orbit Wars](https://www.kaggle.com/competitions/orbit-wars) Kaggle competition — a real-time strategy game where bots conquer planets rotating around a sun.

**Competition deadline:** June 23, 2026 · **Prize pool:** $50,000 (top 10 × $5k)

---

## What is Orbit Wars?

A 1v1 (or 4-player FFA) planetary conquest game on a 100×100 board:

- Planets produce ships each turn — capture more to build a larger fleet
- Inner planets **orbit** the sun, outer ones are static
- Fleets fly in straight lines; fleets that cross the sun are destroyed
- Win by having the most total ships (planets + fleets) at turn 500

---

## Quick Start

### 1. Clone and set up the environment

```bash
git clone https://github.com/rubenalejandrocalderoncorona/Orbit-Wars.git
cd Orbit-Wars
python3.11 -m venv .venv
.venv/bin/pip install git+https://github.com/Kaggle/kaggle-environments.git
```

### 2. Run a game locally

```bash
.venv/bin/python3.11 -c "
from kaggle_environments import make
env = make('orbit_wars', configuration={'seed': 42}, debug=False)
env.run(['main.py', 'random'])
final = env.steps[-1]
for i, s in enumerate(final):
    print(f'Player {i}: reward={s.reward}, status={s.status}')
"
```

### 3. Generate a visual replay

```bash
.venv/bin/python3.11 -c "
from kaggle_environments import make
env = make('orbit_wars', configuration={'seed': 42})
env.run(['main.py', 'random'])
open('replay.html', 'w').write(env.render(mode='html', width=900, height=700))
"
open replay.html
```

Change `seed` for different maps. Replace `'random'` with `'main.py'` to watch the bot play itself.

---

## Project Structure

```
main.py          # Competition agent (submit this)
CHEATSHEET.md    # Compact game rules reference
replay.html      # Last local game replay (gitignored)
.venv/           # Local Python environment (gitignored)
```

## Agent Strategy

The current agent uses a **greedy heuristic**:

1. Scores all non-owned planets by `production × 10 − garrison × 0.5` (high production, low defence = best target)
2. Prefers neutral planets over enemy planets; deprioritizes temporary comets
3. For each source planet, sends the minimum fleet needed to capture the best affordable target
4. **Orbit intercept** — leads shots at rotating planets using angular velocity + fleet travel time
5. **Sun avoidance** — detects if the direct path crosses the sun and reroutes

## Submit to Kaggle

```bash
# Requires Kaggle CLI: pip install kaggle
kaggle competitions submit orbit-wars -f main.py -m "v1"
kaggle competitions submissions orbit-wars
```

You must accept the competition rules at kaggle.com/competitions/orbit-wars before **June 16, 2026**.

---

## Resources

- [Competition page](https://www.kaggle.com/competitions/orbit-wars)
- [Full game rules](CHEATSHEET.md)
