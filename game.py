"""Practice 10–11 Snake, refactored into a model with new TSIS4 mechanics."""
import random
from collections import deque

import pygame

CELL = 24
COLS, ROWS = 30, 25
BOARD_Y = 110
FOOD_LIFETIME = 5000
FOODS_PER_LEVEL = 4
POWER_LIFETIME = 8000
EFFECT_DURATION = 5000
FOOD_COLORS = {1: (235, 70, 75), 2: (255, 160, 45), 3: (190, 90, 240)}
INNER = {(x, y) for x in range(1, COLS - 1) for y in range(1, ROWS - 1)}


def generate_food(snake):
    # Here is the Practice 11 weighted food generator, reused with blocked cells
    # included in snake by the caller. None handles a completely filled arena.
    free_cells = [(x, y) for x in range(1, COLS - 1)
                  for y in range(1, ROWS - 1) if (x, y) not in snake]
    if not free_cells:
        return None
    return {"position": random.choice(free_cells),
            "weight": random.choices([1, 2, 3], weights=[60, 30, 10])[0],
            "created_at": pygame.time.get_ticks()}


def neighbors(cell):
    x, y = cell
    return [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]


def reachable(start, allowed):
    visited, queue = {start}, deque([start])
    while queue:
        for cell in neighbors(queue.popleft()):
            if cell in allowed and cell not in visited:
                visited.add(cell)
                queue.append(cell)
    return visited


class SnakeGame:
    def __init__(self, now=None):
        now = pygame.time.get_ticks() if now is None else now
        self.snake = [(15, 12), (14, 12), (13, 12), (12, 12), (11, 12)]
        self.direction = self.next_direction = (1, 0)
        self.score, self.level, self.eaten = 0, 1, 0
        self.blocks = set()
        self.food = self.poison = self.power = None
        self.effect = None
        self.effect_until = 0
        self.next_poison = now + 3000
        self.next_power = now + 5000
        self.last_step = now
        self.done = self.won = False
        self.message = "Arrows to move | P to pause"
        self.signal = False
        self.spawn_food(now)

    @property
    def speed(self):
        base = min(18, 7 + (self.level - 1) * 2)
        return base * (1.5 if self.effect == "Speed" else 0.6 if self.effect == "Slow" else 1)

    def occupied(self):
        cells = set(self.snake) | self.blocks
        for item in (self.food, self.poison, self.power):
            if item:
                cells.add(item["position"])
        return cells

    def free_position(self):
        cells = sorted(INNER - self.occupied())
        return random.choice(cells) if cells else None

    def spawn_food(self, now):
        self.food = None
        self.food = generate_food(list(self.occupied()))
        if self.food:
            self.food["created_at"] = now
        elif len(set(self.snake) | self.blocks) == len(INNER):
            self.done = self.won = True

    def turn(self, direction):
        # Here is the original no-reverse rule, relative to the last real step.
        if direction != (-self.direction[0], -self.direction[1]):
            self.next_direction = direction

    def build_obstacles(self):
        # Here is a connected-arena check after every candidate block.
        # A 3-cell head safety radius and the next two steps are kept clear.
        if self.level < 3:
            self.blocks = set()
            return
        head = self.snake[0]
        protected = {cell for cell in INNER
                     if abs(cell[0] - head[0]) + abs(cell[1] - head[1]) <= 3}
        protected |= {(head[0] + self.direction[0] * n,
                       head[1] + self.direction[1] * n) for n in (1, 2)}
        reserved = self.occupied() - self.blocks
        candidates = sorted(INNER - reserved - protected)
        random.shuffle(candidates)
        new_blocks = set()
        target = min(36, (self.level - 2) * 5)
        for candidate in candidates:
            trial = new_blocks | {candidate}
            available = INNER - trial - set(self.snake[1:])
            # Here is a strict rule: all free cells must remain reachable now.
            if reachable(head, available) == available:
                new_blocks = trial
            if len(new_blocks) >= target:
                break
        self.blocks = new_blocks

    def timers(self, now):
        # Here are real-time food, pickup and effect timers using get_ticks().
        if self.food is None:
            self.spawn_food(now)
        if self.effect in ("Speed", "Slow") and now >= self.effect_until:
            self.effect = None
        if self.food and now - self.food["created_at"] >= FOOD_LIFETIME:
            self.spawn_food(now)
        if self.poison and now - self.poison["created_at"] >= 10000:
            self.poison = None
            self.next_poison = now + random.randint(2000, 4000)
        if not self.poison and now >= self.next_poison:
            position = self.free_position()
            if position:
                self.poison = {"position": position, "created_at": now}
        if self.power and now - self.power["created_at"] >= POWER_LIFETIME:
            self.power = None
            self.next_power = now + 4000
        if not self.power and now >= self.next_power:
            position = self.free_position()
            if position:
                self.power = {"position": position, "created_at": now,
                              "kind": random.choice(("Speed", "Slow", "Shield"))}

    def collect_power(self, kind, now):
        # Here is replacement of the old effect, so speed effects never stack.
        self.effect = kind
        self.effect_until = now + EFFECT_DURATION if kind != "Shield" else 0
        self.message = f"Collected {kind}"
        self.signal = True

    def step(self, now):
        self.direction = self.next_direction
        x, y = self.snake[0]
        new_head = (x + self.direction[0], y + self.direction[1])
        growing = self.food is not None and new_head == self.food["position"]
        body = self.snake if growing else self.snake[:-1]
        collided = new_head not in INNER or new_head in body or new_head in self.blocks
        if collided:
            if self.effect == "Shield":
                # Here is a safe shield response: cancel the illegal move,
                # consume shield, and steer toward a free neighboring cell.
                self.effect = None
                choices = [(0, -1), (0, 1), (-1, 0), (1, 0)]
                for dx, dy in choices:
                    candidate = (x + dx, y + dy)
                    if candidate in INNER and candidate not in self.blocks and candidate not in self.snake:
                        self.direction = self.next_direction = (dx, dy)
                        break
                self.message = "Shield saved you: collision cancelled"
                self.signal = True
                return
            self.done = True
            self.message = "Collision"
            self.signal = True
            return

        self.snake.insert(0, new_head)
        if growing:
            self.score += self.food["weight"]
            self.eaten += 1
            self.food = None
            self.signal = True
            new_level = self.eaten // FOODS_PER_LEVEL + 1
            if new_level != self.level:
                self.level = new_level
                self.build_obstacles()
                self.message = f"Level {self.level}"
            self.spawn_food(now)
        else:
            self.snake.pop()
        if self.poison and new_head == self.poison["position"]:
            # Here is removal of exactly two segments after normal movement.
            del self.snake[-2:]
            self.poison = None
            self.next_poison = now + 3500
            self.signal = True
            self.message = "Poison: -2 segments"
            if len(self.snake) <= 1:
                self.done = True
                self.message = "Poison: snake too short"
        if self.power and new_head == self.power["position"]:
            self.collect_power(self.power["kind"], now)
            self.power = None
            self.next_power = now + 5000

    def update(self, now=None):
        if self.done:
            return
        now = pygame.time.get_ticks() if now is None else now
        self.timers(now)
        if not self.done and now - self.last_step >= 1000 / self.speed:
            self.last_step = now
            self.step(now)

    def resume(self, elapsed):
        # Here is pausing of ALL timers, not only the snake movement.
        self.last_step += elapsed
        self.effect_until += elapsed
        self.next_poison += elapsed
        self.next_power += elapsed
        for item in (self.food, self.poison, self.power):
            if item:
                item["created_at"] += elapsed
