import random
import sys

import pygame


# Here is the initialization of Pygame and the game window.
pygame.init()
WIDTH, HEIGHT = 600, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Practice 10 - Racer")
clock = pygame.time.Clock()

# Here are the colors used in the game.
WHITE = (255, 255, 255)
BLACK = (20, 20, 20)
GRAY = (70, 70, 70)
YELLOW = (255, 210, 0)
BLUE = (30, 120, 230)
RED = (220, 45, 45)
GREEN = (40, 180, 80)

font = pygame.font.SysFont("arial", 28, bold=True)
big_font = pygame.font.SysFont("arial", 48, bold=True)


class Player(pygame.sprite.Sprite):
    """Here is the player's car controlled with the arrow keys."""

    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((50, 90), pygame.SRCALPHA)
        pygame.draw.rect(self.image, BLUE, (0, 0, 50, 90), border_radius=10)
        pygame.draw.rect(self.image, (170, 220, 255), (8, 15, 34, 25), border_radius=5)
        pygame.draw.rect(self.image, BLACK, (4, 4, 8, 20))
        pygame.draw.rect(self.image, BLACK, (38, 4, 8, 20))
        pygame.draw.rect(self.image, BLACK, (4, 66, 8, 20))
        pygame.draw.rect(self.image, BLACK, (38, 66, 8, 20))
        self.rect = self.image.get_rect(midbottom=(WIDTH // 2, HEIGHT - 25))
        self.speed = 6

    def update(self):
        # Here is continuous movement while an arrow key is held.
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            self.rect.x -= self.speed
        if keys[pygame.K_RIGHT]:
            self.rect.x += self.speed
        if keys[pygame.K_UP]:
            self.rect.y -= self.speed
        if keys[pygame.K_DOWN]:
            self.rect.y += self.speed

        # Here is the boundary check that keeps the car on the road.
        self.rect.left = max(self.rect.left, 105)
        self.rect.right = min(self.rect.right, WIDTH - 105)
        self.rect.top = max(self.rect.top, 0)
        self.rect.bottom = min(self.rect.bottom, HEIGHT)


class Enemy(pygame.sprite.Sprite):
    """Here is an enemy car that drives down the road."""

    def __init__(self, speed):
        super().__init__()
        self.image = pygame.Surface((50, 90), pygame.SRCALPHA)
        pygame.draw.rect(self.image, RED, (0, 0, 50, 90), border_radius=10)
        pygame.draw.rect(self.image, (255, 190, 190), (8, 50, 34, 25), border_radius=5)
        self.rect = self.image.get_rect(
            midbottom=(random.randint(135, WIDTH - 135), random.randint(-400, -90))
        )
        self.speed = speed

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > HEIGHT:
            self.rect.midbottom = (random.randint(135, WIDTH - 135), random.randint(-350, -90))


class Coin(pygame.sprite.Sprite):
    """Here is a coin that appears at a random safe road position."""

    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((30, 30), pygame.SRCALPHA)
        pygame.draw.circle(self.image, YELLOW, (15, 15), 14)
        pygame.draw.circle(self.image, (255, 240, 120), (15, 15), 9, 3)
        self.rect = self.image.get_rect(center=(random.randint(130, WIDTH - 130), -30))
        self.speed = 5

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > HEIGHT:
            self.kill()


def draw_road(line_offset):
    """Here is the road and its moving lane markings."""
    screen.fill(GREEN)
    pygame.draw.rect(screen, GRAY, (90, 0, WIDTH - 180, HEIGHT))
    pygame.draw.line(screen, WHITE, (100, 0), (100, HEIGHT), 6)
    pygame.draw.line(screen, WHITE, (WIDTH - 100, 0), (WIDTH - 100, HEIGHT), 6)
    for y in range(-80, HEIGHT + 80, 120):
        pygame.draw.rect(screen, WHITE, (WIDTH // 2 - 5, y + line_offset, 10, 65))


def show_game_over(coins_collected):
    """Here is the final screen shown after a collision."""
    screen.fill(BLACK)
    title = big_font.render("GAME OVER", True, RED)
    result = font.render(f"Coins collected: {coins_collected}", True, WHITE)
    hint = font.render("Press R to restart or Esc to quit", True, WHITE)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 70)))
    screen.blit(result, result.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
    screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 60)))
    pygame.display.flip()


def run_game():
    """Here is the main racer game loop."""
    player = Player()
    enemy = Enemy(speed=6)
    all_sprites = pygame.sprite.Group(player, enemy)
    enemies = pygame.sprite.Group(enemy)
    coins = pygame.sprite.Group()
    coin_count = 0
    line_offset = 0
    coin_timer = pygame.USEREVENT + 1
    pygame.time.set_timer(coin_timer, 1200)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return False
            if event.type == coin_timer:
                # Here is a new randomly appearing coin.
                coin = Coin()
                coins.add(coin)
                all_sprites.add(coin)

        all_sprites.update()
        line_offset = (line_offset + 6) % 120

        # Here is the enemy collision check.
        if pygame.sprite.spritecollideany(player, enemies):
            pygame.time.set_timer(coin_timer, 0)
            show_game_over(coin_count)
            waiting = True
            while waiting:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        return False
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_r:
                            waiting = False
                        elif event.key == pygame.K_ESCAPE:
                            return False
                clock.tick(30)
            return True

        # Here is coin collection. True removes each collected coin.
        collected = pygame.sprite.spritecollide(player, coins, True)
        coin_count += len(collected)

        draw_road(line_offset)
        all_sprites.draw(screen)
        counter = font.render(f"Coins: {coin_count}", True, YELLOW)
        screen.blit(counter, (WIDTH - counter.get_width() - 15, 15))
        pygame.display.flip()
        clock.tick(60)


while run_game():
    pass

pygame.quit()
sys.exit()
