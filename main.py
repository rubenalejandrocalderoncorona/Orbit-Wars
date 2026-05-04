import math
from kaggle_environments.envs.orbit_wars.orbit_wars import Planet, Fleet, CENTER, ROTATION_RADIUS_LIMIT

# ---------- helpers ----------

def fleet_speed(ships, max_speed=6.0):
    if ships <= 1:
        return 1.0
    return 1.0 + (max_speed - 1.0) * (math.log(ships) / math.log(1000)) ** 1.5

def travel_turns(dist, ships):
    spd = fleet_speed(ships)
    return dist / spd if spd > 0 else float("inf")

def predict_planet_pos(p, initial_planets, angular_velocity, step_offset):
    """Return (x, y) of an orbiting planet `step_offset` turns from now."""
    if angular_velocity == 0:
        return p.x, p.y
    cx, cy = 50.0, 50.0
    ip = next((Planet(*q) for q in initial_planets if q[0] == p.id), None)
    if ip is None:
        return p.x, p.y
    r = math.hypot(ip.x - cx, ip.y - cy)
    if r == 0:
        return p.x, p.y
    cur_angle = math.atan2(p.y - cy, p.x - cx)
    future_angle = cur_angle + angular_velocity * step_offset
    return cx + r * math.cos(future_angle), cy + r * math.sin(future_angle)

def aim_at_moving_planet(src_x, src_y, tgt_planet, ships, initial_planets, angular_velocity, max_iter=20):
    """Iteratively solve for the intercept angle to a rotating planet."""
    tx, ty = tgt_planet.x, tgt_planet.y
    for _ in range(max_iter):
        dist = math.hypot(tx - src_x, ty - src_y)
        t = travel_turns(dist, ships)
        tx, ty = predict_planet_pos(tgt_planet, initial_planets, angular_velocity, round(t))
    return math.atan2(ty - src_y, tx - src_x), tx, ty

def is_orbiting(planet_id, initial_planets):
    for p in initial_planets:
        if p[0] == planet_id:
            cx, cy = 50.0, 50.0
            r = math.hypot(p[2] - cx, p[3] - cy)
            radius = p[4]
            return (r + radius) < 50.0
    return False

def path_crosses_sun(x1, y1, x2, y2, sun_r=10.0):
    """Line-segment to circle distance check."""
    cx, cy = 50.0, 50.0
    dx, dy = x2 - x1, y2 - y1
    fx, fy = x1 - cx, y1 - cy
    a = dx * dx + dy * dy
    if a == 0:
        return math.hypot(fx, fy) < sun_r
    b = 2 * (fx * dx + fy * dy)
    c = fx * fx + fy * fy - sun_r * sun_r
    disc = b * b - 4 * a * c
    if disc < 0:
        return False
    disc = math.sqrt(disc)
    t1 = (-b - disc) / (2 * a)
    t2 = (-b + disc) / (2 * a)
    return (0 <= t1 <= 1) or (0 <= t2 <= 1)

# ---------- threat estimation ----------

def incoming_enemy_ships(planet_id, fleets, player):
    total = 0
    for f in fleets:
        if f.owner != player and f.from_planet_id == planet_id:
            total += f.ships
    return total

# ---------- planet scoring ----------

def planet_value(p):
    return p.production * 10 - p.ships * 0.5

# ---------- agent ----------

DEFENSE_BUFFER = 5
EXPANSION_RATIO = 0.6
MIN_ATTACK_ADVANTAGE = 1.3

def agent(obs):
    obs_dict = obs if isinstance(obs, dict) else obs.__dict__

    player = obs_dict.get("player", 0)
    raw_planets = obs_dict.get("planets", [])
    raw_fleets = obs_dict.get("fleets", [])
    angular_velocity = obs_dict.get("angular_velocity", 0.0)
    initial_planets = obs_dict.get("initial_planets", [])
    comet_planet_ids = set(obs_dict.get("comet_planet_ids", []))

    planets = [Planet(*p) for p in raw_planets]
    fleets = [Fleet(*f) for f in raw_fleets]

    my_planets = [p for p in planets if p.owner == player]
    neutral_planets = [p for p in planets if p.owner == -1]
    enemy_planets = [p for p in planets if p.owner not in (player, -1)]
    non_owned = neutral_planets + enemy_planets

    if not my_planets or not non_owned:
        return []

    moves = []
    committed = {p.id: 0 for p in my_planets}

    def target_score(t):
        base = planet_value(t)
        if t.owner == -1:
            base += 20
        if t.id in comet_planet_ids:
            base -= 15
        return base

    sorted_targets = sorted(non_owned, key=target_score, reverse=True)

    for source in sorted(my_planets, key=lambda p: p.ships, reverse=True):
        threat = incoming_enemy_ships(source.id, fleets, player)
        available = source.ships - DEFENSE_BUFFER - threat
        if available <= 2:
            continue

        for target in sorted_targets:
            already_committed = committed.get(source.id, 0)
            if already_committed >= available:
                break

            friendly_incoming = sum(
                f.ships for f in fleets
                if f.owner == player and f.from_planet_id == target.id
            )
            target_garrison = target.ships + incoming_enemy_ships(target.id, fleets, player)

            if target.owner == -1:
                needed = target_garrison + 1 - friendly_incoming
                if needed < 1:
                    continue
                if needed > (available - already_committed):
                    continue
                ships_to_send = needed
            else:
                needed = int(target_garrison * MIN_ATTACK_ADVANTAGE) + 1
                if needed > (available - already_committed):
                    continue
                ships_to_send = min(needed, available - already_committed)

            ships_to_send = max(1, min(ships_to_send, source.ships - already_committed - DEFENSE_BUFFER))
            if ships_to_send < 1:
                continue

            tgt_orbiting = is_orbiting(target.id, initial_planets)
            if tgt_orbiting and angular_velocity != 0:
                angle, tx, ty = aim_at_moving_planet(
                    source.x, source.y, target, ships_to_send, initial_planets, angular_velocity
                )
            else:
                tx, ty = target.x, target.y
                angle = math.atan2(ty - source.y, tx - source.x)

            if path_crosses_sun(source.x, source.y, tx, ty):
                safe_angle = None
                for delta in [0.3, -0.3, 0.6, -0.6, 1.0, -1.0]:
                    alt = angle + delta
                    ex = source.x + math.cos(alt) * 100
                    ey = source.y + math.sin(alt) * 100
                    if not path_crosses_sun(source.x, source.y, ex, ey):
                        safe_angle = alt
                        break
                if safe_angle is None:
                    continue
                angle = safe_angle

            committed[source.id] = already_committed + ships_to_send
            moves.append([source.id, angle, ships_to_send])
            break

    return moves
