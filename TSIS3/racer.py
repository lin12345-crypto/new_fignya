"""Advanced course layered on the existing Practice 11 sprite classes."""
import math
import random

import pygame

from base import Player, Enemy, Coin, N, WIDTH, HEIGHT
from persistence import COLORS
from ui import text

LANES = (166, 300, 434)
ROAD = pygame.Rect(105, 110, 390, 690)
FINISH = 3000
POWER_LIFETIME = 9.0


class RoadItem(pygame.sprite.Sprite):
    """Here is an obstacle, event strip or collectible power-up."""
    def __init__(self, kind, lane, y=-90):
        super().__init__()
        self.kind, self.lane = kind, lane
        size = (90, 35) if kind in ("barrier", "moving", "bump", "nitro_strip") else (52, 42)
        self.image = pygame.Surface(size, pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(LANES[lane], y))
        self.y = float(self.rect.y)
        self.age = 0.0
        self.phase = random.uniform(0, math.tau)
        palette = {"barrier": (245, 125, 55), "moving": (250, 85, 75),
                   "oil": (25, 20, 35), "bump": (255, 205, 60),
                   "nitro_strip": (55, 215, 230), "Nitro": (55, 215, 230),
                   "Shield": (80, 155, 255), "Repair": (70, 230, 125)}
        pygame.draw.rect(self.image, palette[kind], self.image.get_rect(), border_radius=8)
        if kind in ("barrier", "moving", "bump"):
            for x in range(5, size[0] - 10, 23):
                pygame.draw.line(self.image, (35, 35, 45), (x, 5), (x + 12, size[1] - 5), 5)
        else:
            label = {"oil": "OIL", "nitro_strip": ">>>", "Nitro": "N", "Shield": "S", "Repair": "+"}[kind]
            text(self.image, label, self.image.get_rect().center, 20,
                 (245, 245, 255), center=True)


class Race:
    def __init__(self, settings, name, sound=None):
        self.settings, self.name, self.sound = settings.copy(), name, sound
        self.player = Player()
        # Here is recoloring of the inherited car, preserving its window image.
        self.player.image.fill((0, 0, 0, 0))
        pygame.draw.rect(self.player.image, COLORS[settings["car_color"]], (0, 0, 50, 90), border_radius=10)
        pygame.draw.rect(self.player.image, (175, 220, 250), (8, 14, 34, 26), border_radius=5)
        self.traffic = pygame.sprite.Group()
        self.coins = pygame.sprite.Group()
        self.hazards = pygame.sprite.Group()
        self.powers = pygame.sprite.Group()
        self.distance = 0.0
        self.coin_score = self.coin_count = self.bonus = 0
        self.active = None
        self.power_left = self.slow_left = self.invulnerable = 0.0
        self.elapsed = self.offset = 0.0
        self.next_row, self.next_coin, self.next_power = 1.0, 0.4, 3.5
        self.checkpoint = 0
        self.notice, self.notice_left = "Reach the finish - 3000 m", 3.0
        self.done, self.finished = False, False
        self.factor = {"Easy": 0.8, "Normal": 1.0, "Hard": 1.25}[settings["difficulty"]]

    @property
    def enemy_speed(self):
        # Here is the existing Practice 11 rule: +1 speed per N coin points.
        return 6 + self.coin_score // N

    @property
    def stage(self):
        return min(6, int(self.distance // 500))

    @property
    def world_speed(self):
        speed = (180 + self.stage * 12) * self.factor
        if self.active == "Nitro":
            speed *= 1.6
        if self.slow_left > 0:
            speed *= 0.55
        return speed

    @property
    def score(self):
        return self.coin_score * 100 + int(self.distance * 2) + self.bonus

    def notify(self, message):
        self.notice, self.notice_left = message, 2.5

    def beep(self):
        if self.settings["sound"] and self.sound is not None:
            self.sound.play()

    def occupied(self, rect):
        # Here is spacing against all other objects and the player.
        padded = rect.inflate(25, 95)
        objects = list(self.traffic) + list(self.hazards) + list(self.coins) + list(self.powers)
        return padded.colliderect(self.player.rect.inflate(35, 140)) or any(
            padded.colliderect(item.rect) for item in objects)

    def place(self, item, lane, y=-90):
        item.rect.center = (LANES[lane], y)
        if self.occupied(item.rect):
            return False
        item.y = float(item.rect.y)
        item.age = 0.0
        return True

    def spawn_row(self):
        # Here is a guaranteed open lane in every obstacle row.
        safe_lane = random.randrange(3)
        lanes = [lane for lane in range(3) if lane != safe_lane]
        random.shuffle(lanes)
        count = 2 if self.stage >= 2 and random.random() < 0.55 else 1
        for lane in lanes[:count]:
            if random.random() < 0.55:
                item = Enemy()
                group = self.traffic
            else:
                item = RoadItem(random.choice(("barrier", "oil", "moving", "bump")), lane)
                group = self.hazards
            if self.place(item, lane):
                group.add(item)
        if random.random() < 0.22:
            strip = RoadItem("nitro_strip", safe_lane)
            if self.place(strip, safe_lane):
                self.hazards.add(strip)

    def spawn_coin(self):
        # Here is the inherited weighted coin and its original probabilities.
        coin = Coin(self.enemy_speed)
        if self.place(coin, random.randrange(3)):
            self.coins.add(coin)

    def spawn_power(self):
        power = RoadItem(random.choice(("Nitro", "Shield", "Repair")), random.randrange(3))
        if self.place(power, power.lane):
            self.powers.add(power)

    def collect_power(self, kind):
        # Here is exclusivity: pickups cannot replace an already active effect.
        if self.active is not None:
            self.notify("One active power only")
            return False
        if kind == "Nitro":
            self.active, self.power_left = kind, 4.0
        elif kind == "Shield":
            self.active, self.power_left = kind, 0.0
        else:
            # Here is instant Repair: clear the closest hazard/traffic ahead.
            threats = [item for item in list(self.traffic) + list(self.hazards)
                       if item.rect.centery < self.player.rect.centery
                       and getattr(item, "kind", "traffic") != "nitro_strip"]
            if threats:
                min(threats, key=lambda item: pygame.Vector2(item.rect.center).distance_to(self.player.rect.center)).kill()
                self.notify("Repair: nearest danger cleared")
            else:
                self.notify("Repair: road already clear")
            self.slow_left = 0
        self.bonus += 50
        self.beep()
        return True

    def collide(self, item):
        kind = getattr(item, "kind", "traffic")
        if kind == "nitro_strip":
            self.collect_power("Nitro")
            item.kill()
            return
        if self.invulnerable > 0:
            item.kill()
            return
        if self.active == "Shield":
            self.active = None
            self.invulnerable = 1.0
            item.kill()
            self.notify("Shield absorbed the collision")
            self.beep()
        elif kind in ("oil", "bump"):
            self.slow_left = 2.0
            item.kill()
            self.notify("Slow zone - choose a clear lane")
        else:
            self.done = True
            self.beep()

    def update(self, dt):
        if self.done:
            return
        self.elapsed += dt
        self.notice_left = max(0, self.notice_left - dt)
        self.slow_left = max(0, self.slow_left - dt)
        self.invulnerable = max(0, self.invulnerable - dt)
        if self.active == "Nitro":
            self.power_left = max(0, self.power_left - dt)
            if self.power_left == 0:
                self.active = None
        # Here is inherited movement at the fixed 60 Hz simulation rate.
        self.player.speed = 4 if self.slow_left > 0 else 7
        self.player.update()
        self.player.rect.clamp_ip(ROAD)
        self.distance = min(FINISH, self.distance + self.world_speed * dt / 10)
        self.offset = (self.offset + self.world_speed * dt) % 120
        checkpoint = int(self.distance // 500)
        if checkpoint > self.checkpoint:
            self.checkpoint = checkpoint
            self.bonus += 100
            self.notify(f"CHECKPOINT {checkpoint} - {int(self.distance)} m")
            self.beep()

        self.next_row -= dt
        if self.next_row <= 0:
            self.spawn_row()
            self.next_row = max(1.15, 2.7 - self.stage * 0.22) / self.factor
        self.next_coin -= dt
        if self.next_coin <= 0:
            self.spawn_coin()
            self.next_coin = 0.9
        self.next_power -= dt
        if self.next_power <= 0:
            self.spawn_power()
            self.next_power = random.uniform(5, 8)

        for group in (self.traffic, self.hazards, self.coins, self.powers):
            for item in list(group):
                item.age += dt
                speed = self.world_speed
                if group is self.traffic:
                    speed += self.enemy_speed * 16
                item.y += speed * dt
                item.rect.y = round(item.y)
                if getattr(item, "kind", "") == "moving":
                    # Here is a barrier moving inside its own lane only.
                    item.rect.centerx = LANES[item.lane] + round(14 * math.sin(item.age * 3 + item.phase))
                if item.rect.top > HEIGHT or (group is self.powers and item.age >= POWER_LIFETIME):
                    item.kill()

        for coin in pygame.sprite.spritecollide(self.player, self.coins, True):
            self.coin_score += coin.weight
            self.coin_count += 1
            self.beep()
        for power in pygame.sprite.spritecollide(self.player, self.powers, False):
            if self.collect_power(power.kind):
                power.kill()
        for item in list(self.traffic) + list(self.hazards):
            if self.player.rect.colliderect(item.rect):
                self.collide(item)
                if self.done:
                    break
        if not self.done and self.distance >= FINISH:
            self.done = self.finished = True
            self.bonus += 1000

    def draw(self, screen):
        screen.fill((32, 92, 67))
        pygame.draw.rect(screen, (56, 62, 76), (95, 110, 410, 690))
        for x in (100, 500):
            pygame.draw.line(screen, (240, 240, 230), (x, 110), (x, HEIGHT), 5)
        for x in (233, 367):
            for y in range(-120, HEIGHT + 120, 120):
                pygame.draw.rect(screen, (215, 220, 222), (x, y + self.offset, 4, 65))
        # Here is clipping of scrolling objects to the road below the HUD.
        screen.set_clip(ROAD)
        # Here is the next visible checkpoint line, approaching with the road.
        next_mark = min(FINISH, (int(self.distance // 500) + 1) * 500)
        marker_y = self.player.rect.centery - (next_mark - self.distance) * 10
        if 110 < marker_y < HEIGHT:
            for column in range(20):
                color = (245, 245, 245) if column % 2 == 0 else (20, 25, 30)
                pygame.draw.rect(screen, color, (105 + column * 19.5, marker_y, 20, 18))
            text(screen, "FINISH" if next_mark == FINISH else f"CHECKPOINT {next_mark} m",
                 (300, marker_y - 18), 20, (255, 220, 95), center=True)
        for group in (self.hazards, self.coins, self.powers, self.traffic):
            group.draw(screen)
        screen.blit(self.player.image, self.player.rect)
        if self.active == "Shield":
            pygame.draw.ellipse(screen, (90, 190, 255), self.player.rect.inflate(18, 18), 3)
        if self.active == "Nitro":
            pygame.draw.polygon(screen, (40, 225, 240),
                                [self.player.rect.bottomleft, self.player.rect.bottomright,
                                 (self.player.rect.centerx, self.player.rect.bottom + 24)])
        screen.set_clip(None)
        pygame.draw.rect(screen, (15, 22, 36), (0, 0, WIDTH, 110))
        text(screen, f"Score {self.score}", (15, 10), 22)
        text(screen, f"Coins {self.coin_score} ({self.coin_count} picked)", (295, 10), 20)
        text(screen, f"{int(self.distance)} m / {FINISH} m", (15, 40), 20)
        text(screen, f"Left: {max(0, FINISH - int(self.distance))} m", (335, 40), 20)
        power = "None"
        if self.active == "Nitro":
            power = f"Nitro {self.power_left:.1f}s"
        elif self.active == "Shield":
            power = "Shield: 1 hit (until hit)"
        text(screen, f"Power: {power}", (15, 72), 18, (95, 225, 220))
        text(screen, f"Enemy {self.enemy_speed} | Esc: menu", (335, 74), 17)
        if self.notice_left > 0:
            pygame.draw.rect(screen, (15, 22, 36), (25, 125, 550, 38), border_radius=8)
            text(screen, self.notice, (300, 143), 20, center=True)
