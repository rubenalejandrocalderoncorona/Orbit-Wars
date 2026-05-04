# Orbit Wars — Quick Reference

## What is it?
A Kaggle bot competition. You write a Python `agent(obs)` function. Bots play 1v1 (or 4-player FFA) planetary conquest. Highest ship count at turn 500 wins.

**Prize:** Top 10 each get $5,000. Deadline: June 23, 2026.

---

## The Board
- 100×100 continuous 2D space, origin top-left
- Sun at (50, 50), radius 10 — fleets that cross it are **destroyed**
- 500 turns max per game
- 20–40 planets placed with 4-fold symmetry (fair for all starting positions)

---

## Planets
Format: `[id, owner, x, y, radius, ships, production]`

| Field | Notes |
|---|---|
| `owner` | Your player ID, or -1 for neutral |
| `production` | 1–5 ships generated per turn when you own it |
| `ships` | Current garrison |
| `radius` | `1 + ln(production)` — bigger = higher production |

**Two types:**
- **Orbiting** — inner planets rotate around the sun (0.025–0.05 rad/turn). You must lead your shots.
- **Static** — outer planets don't move.

---

## Fleets
Format: `[id, owner, x, y, angle, from_planet_id, ships]`

**Speed formula:**
```
speed = 1.0 + 5.0 * (log(ships) / log(1000))^1.5
```
| Ships | Speed (units/turn) |
|---|---|
| 1 | 1.0 |
| 50 | ~2.8 |
| 500 | ~5.1 |
| 1000 | 6.0 (max) |

Bigger fleets = faster. Consolidate before attacking far planets.

**Collision is continuous** — the full path segment each turn is checked, not just the endpoint. A fleet moving 6 units through the sun is destroyed even if it would have ended up past it.

---

## Comets
- Spawn in groups of 4 (one per quadrant) at turns: **50, 150, 250, 350, 450**
- Temporary planets — move along pre-computed elliptical paths, leave the board eventually
- Ships on a comet when it leaves the board are **lost**
- Comet removal happens **before** fleet launch each turn — don't launch from a comet on its last turn
- Production: 1 ship/turn. Low priority targets usually.

---

## Turn Order (per turn)
1. Comet expiration (remove out-of-bounds comets + their ships)
2. Comet spawning
3. **Fleet launch** (your action is processed here)
4. Production (owned planets generate ships)
5. Fleet movement + collision detection
6. Planet rotation + comet movement
7. Combat resolution

---

## Combat
When a fleet hits a planet:
1. All arriving fleets grouped by owner, ships summed per owner
2. Largest attacker fights second-largest; difference survives
3. Surviving attacker fights the garrison — if attacker > garrison, planet changes hands
4. Tie between two attackers = all attacking ships destroyed

---

## Your Action
Return a list of moves each turn:
```python
[[from_planet_id, angle_radians, num_ships], ...]
```
- `angle`: 0 = right, π/2 = down (standard math coords)
- Can launch from multiple planets in one turn
- Cannot launch more ships than the planet has
- Return `[]` to do nothing

---

## Observation Fields
| Field | Description |
|---|---|
| `player` | Your player ID (0–3) |
| `planets` | All planets including comets |
| `fleets` | All active fleets |
| `angular_velocity` | Rotation speed of inner planets (rad/turn) |
| `initial_planets` | Planet positions at game start (use for orbit prediction) |
| `comets` | Comet group data including full `paths` trajectory |
| `comet_planet_ids` | Which planet IDs are comets |
| `remainingOverageTime` | Time budget remaining (seconds) |

---

## Agent Template
```python
import math
from kaggle_environments.envs.orbit_wars.orbit_wars import Planet, Fleet

def agent(obs):
    obs_dict = obs if isinstance(obs, dict) else obs.__dict__
    player = obs_dict.get("player", 0)
    planets = [Planet(*p) for p in obs_dict.get("planets", [])]
    fleets = [Fleet(*f) for f in obs_dict.get("fleets", [])]

    my_planets = [p for p in planets if p.owner == player]
    targets = [p for p in planets if p.owner != player]

    moves = []
    for mine in my_planets:
        if not targets:
            break
        nearest = min(targets, key=lambda t: math.hypot(mine.x - t.x, mine.y - t.y))
        needed = nearest.ships + 1
        if mine.ships >= needed:
            angle = math.atan2(nearest.y - mine.y, nearest.x - mine.x)
            moves.append([mine.id, angle, needed])

    return moves
```

---

## Test Locally
```bash
pip install "kaggle-environments>=1.28.0"
```

**Script (terminal):**
```python
from kaggle_environments import make

env = make("orbit_wars", configuration={"seed": 42}, debug=True)
env.run(["main.py", "random"])

final = env.steps[-1]
for i, s in enumerate(final):
    print(f"Player {i}: reward={s.reward}, status={s.status}")
```

**Visual replay (Jupyter notebook):**
```python
env.render(mode="ipython", width=800, height=600)
```

**Visual replay (plain browser — export to HTML):**
```python
html = env.render(mode="html", width=800, height=600)
with open("replay.html", "w") as f:
    f.write(html)
# open replay.html in any browser
```

---

## Submit
```bash
# Single file
kaggle competitions submit orbit-wars -f main.py -m "v1"

# Multi-file (bundle with main.py at root)
tar -czf submission.tar.gz main.py
kaggle competitions submit orbit-wars -f submission.tar.gz -m "v1"

# Check status
kaggle competitions submissions orbit-wars
```

**You must accept rules at kaggle.com/competitions/orbit-wars before June 16, 2026.**

---

## Key Gotchas
| Gotcha | Detail |
|---|---|
| Comet last turn | Comet removed before your launch — ships vanish silently |
| Sun path collision | Continuous check — can't shoot "through" the sun |
| Orbiting planets move | Aim at where the planet *will be*, not where it is |
| Rating is win/loss only | Margin doesn't matter — 1 extra ship wins the same as 1000 extra |
| 5 subs/day, 2 tracked | Only your latest 2 submissions are active on the ladder |
| Validation episode | Bot plays itself first — if it crashes, it earns no rating |
