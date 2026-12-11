"""Simulation independent of the renderer, suitable for headless tests."""
from __future__ import annotations

import heapq
import math
import random
from dataclasses import dataclass, field

WIDTH, HEIGHT = 30, 22
ROUND_TIME = 120.0
BOMB_TIME = 35.0
WEAPONS = {
    'pistol': {'name': 'P9', 'price': 0, 'damage': 28, 'interval': .24, 'mag': 12, 'reserve': 48, 'reload': 1.6, 'spread': .012},
    'rifle': {'name': 'AR-4', 'price': 2700, 'damage': 35, 'interval': .11, 'mag': 30, 'reserve': 90, 'reload': 2.3, 'spread': .018},
    'smg': {'name': 'SM-9', 'price': 1500, 'damage': 23, 'interval': .085, 'mag': 30, 'reserve': 120, 'reload': 1.9, 'spread': .027},
}


def make_map():
    grid = [[0 for _ in range(WIDTH)] for _ in range(HEIGHT)]
    for z in range(HEIGHT):
        for x in range(WIDTH):
            if x in (0, WIDTH - 1) or z in (0, HEIGHT - 1):
                grid[z][x] = 1
    # A courtyard with buildings around the edges and a central warehouse.
    # Blocks are separated by broad routes, rather than full-height dividing walls.
    for x1, z1, x2, z2 in [(1, 1, 6, 4), (1, 17, 6, 20),
                            (10, 1, 15, 3), (10, 18, 15, 20),
                            (25, 1, 28, 5), (25, 16, 28, 20),
                            (13, 8, 16, 11), (23, 6, 25, 7), (23, 14, 25, 15)]:
        for z in range(z1, z2 + 1):
            for x in range(x1, x2 + 1):
                grid[z][x] = 1
    # Separate cover gives players choices without partitioning the map.
    for x, z in [(6, 7), (6, 14), (9, 9), (9, 12), (18, 5), (18, 15),
                 (20, 10), (21, 12), (21, 3), (21, 18), (26, 10)]:
        grid[z][x] = 2
    return grid

GRID = make_map()
SITES = ((23.5, 3.5), (23.5, 17.5))
T_SPAWNS = ((2.5, 9.5), (3.5, 9.5), (4.5, 9.5), (2.5, 11.5), (3.5, 11.5))
CT_SPAWNS = ((24.5, 10.5), (25.5, 10.5), (24.5, 11.5), (25.5, 11.5), (23.5, 10.5))


def solid(x, z):
    return x < 0 or z < 0 or x >= WIDTH or z >= HEIGHT or GRID[int(z)][int(x)] != 0


def can_move(x, z, radius=.22):
    return all(not solid(x + dx, z + dz) for dx in (-radius, radius) for dz in (-radius, radius))


def visible(x1, z1, x2, z2):
    distance = math.hypot(x2 - x1, z2 - z1)
    steps = max(1, int(distance / .12))
    return all(not solid(x1 + (x2 - x1) * i / steps, z1 + (z2 - z1) * i / steps)
               for i in range(1, steps))


def pathfind(start, goal):
    start = (int(start[0]), int(start[1])); goal = (int(goal[0]), int(goal[1]))
    if solid(*start) or solid(*goal):
        return []
    queue = [(0, start)]; came = {start: None}; cost = {start: 0}
    while queue:
        _, current = heapq.heappop(queue)
        if current == goal:
            result = []
            while current != start:
                result.append((current[0] + .5, current[1] + .5)); current = came[current]
            return result[::-1]
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nxt = (current[0] + dx, current[1] + dz)
            if solid(*nxt): continue
            new = cost[current] + 1
            if nxt not in cost or new < cost[nxt]:
                cost[nxt] = new; came[nxt] = current
                heapq.heappush(queue, (new + abs(nxt[0] - goal[0]) + abs(nxt[1] - goal[1]), nxt))
    return []


@dataclass
class Actor:
    name: str
    team: str
    x: float
    z: float
    player: bool = False
    health: int = 100
    armor: int = 0
    alive: bool = True
    yaw: float = 0.0
    weapon: str = 'pistol'
    ammo: int = 12
    reserve: int = 48
    cooldown: float = 0.0
    reload_left: float = 0.0
    route: list = field(default_factory=list)
    route_timer: float = 0.0
    reaction: float = 0.0
    kills: int = 0
    deaths: int = 0
    walk_phase: float = 0.0
    moving: bool = False

    def equip(self, weapon):
        self.weapon = weapon
        self.ammo = WEAPONS[weapon]['mag']
        self.reserve = WEAPONS[weapon]['reserve']
        self.reload_left = 0

    def reload(self):
        spec = WEAPONS[self.weapon]
        if self.alive and not self.reload_left and self.ammo < spec['mag'] and self.reserve:
            self.reload_left = spec['reload']
            return True
        return False

    def tick(self, dt):
        self.moving = False
        self.cooldown = max(0, self.cooldown - dt)
        if self.reload_left:
            self.reload_left = max(0, self.reload_left - dt)
            if not self.reload_left:
                n = min(WEAPONS[self.weapon]['mag'] - self.ammo, self.reserve)
                self.ammo += n; self.reserve -= n

    def move(self, dx, dz):
        old_x, old_z = self.x, self.z
        if can_move(self.x + dx, self.z): self.x += dx
        if can_move(self.x, self.z + dz): self.z += dz
        distance = math.hypot(self.x - old_x, self.z - old_z)
        if distance > 1e-5:
            self.walk_phase += distance * 8
            self.moving = True


class Game:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.money = 800
        self.score = {'CT': 0, 'T': 0}
        self.round_number = 0
        self.actors = []
        self.events = []
        self.message = ''
        self.message_time = 0.0
        self.start_round()

    @property
    def player(self): return self.actors[0]

    def notify(self, text, duration=3):
        self.message = text; self.message_time = duration

    def start_round(self):
        self.round_number += 1
        previous = {a.name: (a.kills, a.deaths) for a in self.actors}
        self.actors = []
        for team, spawns, names in [('CT', CT_SPAWNS, ['YOU', 'NOVA', 'MOSS', 'ROOK', 'VALE']),
                                    ('T', T_SPAWNS, ['ASH', 'BLADE', 'KITE', 'DUSK', 'FLINT'])]:
            for i, (x, z) in enumerate(spawns):
                a = Actor(names[i], team, x, z, player=team == 'CT' and i == 0,
                          yaw=math.pi if team == 'CT' else 0)
                a.kills, a.deaths = previous.get(a.name, (0, 0))
                if not a.player and self.round_number > 1:
                    a.equip('rifle' if i % 2 == 0 else 'smg')
                self.actors.append(a)
        self.time_left = ROUND_TIME
        self.buy_time = 20.0
        self.bomb = None
        self.bomb_timer = 0.0
        self.plant_progress = 0.0
        self.defuse_progress = 0.0
        self.target_site = self.rng.randrange(2)
        self.round_over = 0.0
        self.winner = None
        self.notify('ROUND %d  |  DEFEND THE SITES' % self.round_number, 4)
        self.events.append('round')

    def buy(self, item):
        p = self.player
        if not p.alive or self.round_over or self.buy_time <= 0 or math.hypot(p.x - CT_SPAWNS[0][0], p.z - CT_SPAWNS[0][1]) > 4:
            self.notify('BUY ONLY AT SPAWN DURING BUY TIME'); return False
        price = 650 if item == 'armor' else WEAPONS.get(item, {}).get('price', -1)
        if price < 0 or self.money < price:
            self.notify('NOT ENOUGH MONEY'); return False
        self.money -= price
        if item == 'armor': p.armor = 100
        else: p.equip(item)
        self.notify('PURCHASED ' + item.upper()); self.events.append('buy')
        return True

    def damage(self, attacker, victim, amount):
        if not victim.alive or attacker.team == victim.team: return
        if victim.armor:
            absorbed = min(victim.armor, int(amount * .5))
            victim.armor -= absorbed; amount -= absorbed
        victim.health -= amount
        if victim.health <= 0:
            victim.health = 0; victim.alive = False; victim.deaths += 1; attacker.kills += 1
            if attacker.player: self.money = min(16000, self.money + 300)
            self.notify('%s  >  %s' % (attacker.name, victim.name), 2.5)
            self.events.append('kill')

    def shoot(self, actor, yaw, pitch=0):
        if not actor.alive or self.round_over or actor.cooldown or actor.reload_left: return False
        if actor.ammo <= 0:
            actor.reload(); return False
        spec = WEAPONS[actor.weapon]
        actor.ammo -= 1; actor.cooldown = spec['interval']
        if actor.player: self.events.append('shot')
        # Ray against a 3D body sphere, then test occlusion against the level.
        yaw += self.rng.gauss(0, spec['spread'])
        pitch += self.rng.gauss(0, spec['spread'])
        vx, vy, vz = math.cos(yaw) * math.cos(pitch), math.sin(pitch), math.sin(yaw) * math.cos(pitch)
        hits = []
        for other in self.actors:
            if not other.alive or other.team == actor.team: continue
            ox, oy, oz = other.x - actor.x, 1.13 - 1.55, other.z - actor.z
            t = ox * vx + oy * vy + oz * vz
            if t <= 0 or t > 30: continue
            d2 = (ox - t * vx) ** 2 + (oy - t * vy) ** 2 + (oz - t * vz) ** 2
            if d2 < .52 ** 2 and visible(actor.x, actor.z, other.x, other.z): hits.append((t, other))
        if hits:
            victim = min(hits, key=lambda h: h[0])[1]
            self.damage(actor, victim, spec['damage'])
            if actor.player: self.events.append('hit')
        return True

    def finish(self, winner, reason):
        if self.round_over: return
        self.winner = winner
        self.score[winner] += 1
        self.money = min(16000, self.money + (3250 if winner == 'CT' else 1900))
        self.round_over = 5.0
        self.notify(reason, 5)
        self.events.append('win' if winner == 'CT' else 'lose')

    def update(self, dt, defusing=False):
        dt = min(max(dt, 0), .05)
        self.message_time = max(0, self.message_time - dt)
        for a in self.actors: a.tick(dt)
        if self.round_over:
            self.round_over -= dt
            if self.round_over <= 0: self.start_round()
            return
        self.time_left -= dt; self.buy_time = max(0, self.buy_time - dt)
        for bot in self.actors:
            if bot.alive and not bot.player: self.update_bot(bot, dt)
        if self.bomb:
            self.bomb_timer -= dt
            if self.bomb_timer <= 0:
                self.finish('T', 'TARGET DESTROYED'); return
            p = self.player
            friendly_defuser = any(a.alive and a.team == 'CT' and not a.player and
                                   math.hypot(a.x - self.bomb[0], a.z - self.bomb[1]) < 1.1 for a in self.actors)
            player_defuser = p.alive and defusing and math.hypot(p.x - self.bomb[0], p.z - self.bomb[1]) < 1.5
            if friendly_defuser or player_defuser:
                self.defuse_progress += dt
                if self.defuse_progress >= 5:
                    self.finish('CT', 'BOMB DEFUSED'); return
            else: self.defuse_progress = 0
        elif self.time_left <= 0:
            self.finish('CT', 'TIME EXPIRED'); return
        alive_ct = any(a.alive and a.team == 'CT' for a in self.actors)
        alive_t = any(a.alive and a.team == 'T' for a in self.actors)
        if not alive_ct: self.finish('T', 'TERRORISTS WIN')
        elif not alive_t and not self.bomb: self.finish('CT', 'COUNTER-TERRORISTS WIN')

    def update_bot(self, bot, dt):
        enemies = [a for a in self.actors if a.alive and a.team != bot.team]
        seen = [a for a in enemies if math.hypot(a.x - bot.x, a.z - bot.z) < 13 and visible(bot.x, bot.z, a.x, a.z)]
        if seen:
            target = min(seen, key=lambda a: math.hypot(a.x - bot.x, a.z - bot.z))
            bot.yaw = math.atan2(target.z - bot.z, target.x - bot.x)
            bot.reaction += dt
            if bot.reaction > .4:
                if not bot.ammo: bot.reload()
                # Deliberate imperfect aim for fair, readable firefights.
                if self.rng.random() < .38:
                    self.shoot(bot, bot.yaw + self.rng.gauss(0, .055), -.035)
                else:
                    if not bot.cooldown and not bot.reload_left and bot.ammo:
                        bot.ammo -= 1; bot.cooldown = WEAPONS[bot.weapon]['interval']
            return
        bot.reaction = 0
        goal = self.bomb if bot.team == 'CT' and self.bomb else SITES[self.target_site]
        if bot.team == 'T' and self.bomb: return
        if bot.team == 'T' and math.hypot(bot.x-goal[0], bot.z-goal[1]) < 1.0:
            self.plant_progress += dt
            if self.plant_progress >= 3:
                self.bomb = goal; self.bomb_timer = BOMB_TIME
                self.notify('BOMB PLANTED'); self.events.append('plant')
            return
        if bot.team == 'CT' and self.bomb and math.hypot(bot.x-goal[0], bot.z-goal[1]) < .9: return
        bot.route_timer -= dt
        if bot.route_timer <= 0:
            bot.route = pathfind((bot.x, bot.z), goal); bot.route_timer = 1.0 + self.rng.random() * .4
        if bot.route:
            tx, tz = bot.route[0]; dx, dz = tx-bot.x, tz-bot.z; dist = math.hypot(dx, dz)
            if dist < .12: bot.route.pop(0)
            elif dist:
                bot.yaw = math.atan2(dz, dx)
                speed = min(dist, 2.15 * dt); bot.move(dx / dist * speed, dz / dist * speed)
