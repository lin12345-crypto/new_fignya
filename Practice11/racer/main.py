import random
import sys

import pygame


# Here is the Pygame initialization and window configuration.
pygame.init()
WIDTH, HEIGHT = 600, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Practice 11 - Racer")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 27, bold=True)
big_font = pygame.font.SysFont("arial", 48, bold=True)

WHITE = (255, 255, 255)
BLACK = (20, 20, 20)
GRAY = (70, 70, 70)
GREEN = (45, 170, 75)
BLUE = (35, 120, 230)
RED = (225, 45, 45)
COIN_COLORS = {1: (255, 210, 0), 2: (255, 145, 20), 3: (190, 80, 230)}

# Here is the number of coin points required for every speed increase.
N = 10


class Player(pygame.sprite.Sprite):
    """Here is the car controlled by the player."""

    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((50, 90), pygame.SRCALPHA)
        pygame.draw.rect(self.image, BLUE, (0, 0, 50, 90), border_radius=10)
        pygame.draw.rect(self.image, (180, 225, 255), (8, 14, 34, 26), border_radius=5)
        self.rect = self.image.get_rect(midbottom=(WIDTH // 2, HEIGHT - 20))
        self.speed = 7

    def update(self):
        # Here is continuous movement with the arrow keys.
        keys = pygame.key.get_pressed()
        self.rect.x += (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]) * self.speed
        self.rect.y += (keys[pygame.K_DOWN] - keys[pygame.K_UP]) * self.speed

        # Here is the boundary check that keeps the player on the road.
        self.rect.left = max(self.rect.left, 105)
        self.rect.right = min(self.rect.right, WIDTH - 105)
        self.rect.top = max(self.rect.top, 0)
        self.rect.bottom = min(self.rect.bottom, HEIGHT)


class Enemy(pygame.sprite.Sprite):
    """Here is the enemy car whose speed can increase."""

    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((50, 90), pygame.SRCALPHA)
        pygame.draw.rect(self.image, RED, (0, 0, 50, 90), border_radius=10)
        pygame.draw.rect(self.image, (255, 190, 190), (8, 50, 34, 25), border_radius=5)
        self.rect = self.image.get_rect()
        self.speed = 6
        self.reset()

    def reset(self):
        # Here is a new random enemy position above the screen.
        self.rect.centerx = random.randint(135, WIDTH - 135)
        self.rect.bottom = random.randint(-450, -100)

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > HEIGHT:
            self.reset()


class Coin(pygame.sprite.Sprite):
    """Here is a random coin with weight 1, 2 or 3."""

    def __init__(self, falling_speed):
        super().__init__()
        # Here is weighted random selection: small coins appear more often.
        self.weight = random.choices([1, 2, 3], weights=[60, 30, 10])[0]
        self.image = pygame.Surface((34, 34), pygame.SRCALPHA)
        pygame.draw.circle(self.image, COIN_COLORS[self.weight], (17, 17), 16)
        value_text = pygame.font.SysFont("arial", 19, bold=True).render(
            str(self.weight), True, BLACK
        )
        self.image.blit(value_text, value_text.get_rect(center=(17, 17)))
        self.rect = self.image.get_rect(
            center=(random.randint(130, WIDTH - 130), random.randint(-250, -35))
        )
        self.speed = falling_speed

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > HEIGHT:
            self.kill()


def draw_road(offset):
    """Here is the road and animated center line."""
    screen.fill(GREEN)
    pygame.draw.rect(screen, GRAY, (90, 0, WIDTH - 180, HEIGHT))
    pygame.draw.line(screen, WHITE, (100, 0), (100, HEIGHT), 6)
    pygame.draw.line(screen, WHITE, (WIDTH - 100, 0), (WIDTH - 100, HEIGHT), 6)
    for y in range(-100, HEIGHT + 100, 120):
        pygame.draw.rect(screen, WHITE, (WIDTH // 2 - 5, y + offset, 10, 65))


def show_game_over(score):
    """Here is the game-over screen."""
    screen.fill(BLACK)
    title = big_font.render("GAME OVER", True, RED)
    result = font.render(f"Coin score: {score}", True, WHITE)
    hint = font.render("R - restart    Esc - quit", True, WHITE)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 70)))
    screen.blit(result, result.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
    screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 55)))
    pygame.display.flip()


def run_game():
    """Here is the main Racer loop."""
    player = Player()
    enemy = Enemy()
    enemies = pygame.sprite.Group(enemy)
    coins = pygame.sprite.Group()
    all_sprites = pygame.sprite.Group(player, enemy)
    score = 0
    previous_speed_level = 0
    road_offset = 0
    coin_event = pygame.USEREVENT + 1
    pygame.time.set_timer(coin_event, 1000)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return False
            if event.type == coin_event:
                coin = Coin(enemy.speed)
                coins.add(coin)
                all_sprites.add(coin)

        all_sprites.update()
        road_offset = (road_offset + enemy.speed) % 120

        # Here are the collected coins. Their weights are added to the score.
        collected_coins = pygame.sprite.spritecollide(player, coins, True)
        score += sum(coin.weight for coin in collected_coins)

        # Here is an enemy speed increase after every N coin points.
        speed_level = score // N
        if speed_level > previous_speed_level:
            enemy.speed += speed_level - previous_speed_level
            previous_speed_level = speed_level

        if pygame.sprite.spritecollideany(player, enemies):
            pygame.time.set_timer(coin_event, 0)
            show_game_over(score)
            while True:
                event = pygame.event.wait()
                if event.type == pygame.QUIT:
                    return False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r:
                        return True
                    if event.key == pygame.K_ESCAPE:
                        return False

        draw_road(road_offset)
        all_sprites.draw(screen)
        score_text = font.render(f"Coins: {score}", True, (255, 220, 40))
        speed_text = font.render(f"Speed: {enemy.speed}", True, WHITE)
        screen.blit(score_text, (WIDTH - score_text.get_width() - 15, 15))
        screen.blit(speed_text, (15, 15))
        pygame.display.flip()
        clock.tick(60)


while run_game():
    pass

pygame.quit()
sys.exit()
