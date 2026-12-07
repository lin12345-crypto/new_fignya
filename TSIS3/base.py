"""Practice 11 classes reused by TSIS3, without a second game loop."""
import random
import pygame

WIDTH, HEIGHT = 600, 800
BLUE = (35, 120, 230)
RED = (225, 45, 45)
BLACK = (20, 20, 20)
COIN_COLORS = {1: (255, 210, 0), 2: (255, 145, 20), 3: (190, 80, 230)}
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
