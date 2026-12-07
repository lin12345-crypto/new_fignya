"""Pygame text/buttons and the Snake arena renderer."""
import pygame
from game import CELL, COLS, ROWS, BOARD_Y, FOOD_COLORS, FOOD_LIFETIME, POWER_LIFETIME

WIDTH, HEIGHT = 720, 800
BG, INK, ACCENT = (16, 23, 35), (240, 245, 255), (70, 225, 165)


def text(screen, message, position, size=22, color=INK, center=False):
    image = pygame.font.SysFont("arial", size, bold=True).render(str(message), True, color)
    rect = image.get_rect(center=position) if center else image.get_rect(topleft=position)
    screen.blit(image, rect)


class Button:
    def __init__(self, label, y, action):
        self.label, self.action = label, action
        self.rect = pygame.Rect(185, y, 350, 46)

    def draw(self, screen):
        color = (40, 80, 80) if self.rect.collidepoint(pygame.mouse.get_pos()) else (30, 46, 62)
        pygame.draw.rect(screen, color, self.rect, border_radius=8)
        pygame.draw.rect(screen, ACCENT, self.rect, 2, border_radius=8)
        text(screen, self.label, self.rect.center, center=True)

    def clicked(self, event):
        return event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos)


def cell_rect(cell):
    return pygame.Rect(cell[0] * CELL, BOARD_Y + cell[1] * CELL, CELL, CELL)


def draw_game(screen, game, settings, best, now):
    screen.fill(BG)
    board = pygame.Rect(0, BOARD_Y, COLS * CELL, ROWS * CELL)
    pygame.draw.rect(screen, (27, 37, 47), board)
    if settings["grid"]:
        for x in range(COLS + 1):
            pygame.draw.line(screen, (38, 49, 59), (x * CELL, BOARD_Y), (x * CELL, board.bottom))
        for y in range(ROWS + 1):
            pygame.draw.line(screen, (38, 49, 59), (0, BOARD_Y + y * CELL), (WIDTH, BOARD_Y + y * CELL))
    walls = ([(x, 0) for x in range(COLS)] + [(x, ROWS - 1) for x in range(COLS)]
             + [(0, y) for y in range(ROWS)] + [(COLS - 1, y) for y in range(ROWS)])
    for cell in walls:
        pygame.draw.rect(screen, (100, 120, 140), cell_rect(cell))
    for cell in game.blocks:
        pygame.draw.rect(screen, (185, 150, 100), cell_rect(cell).inflate(-2, -2), border_radius=3)
    if game.food:
        rect = cell_rect(game.food["position"])
        pygame.draw.circle(screen, FOOD_COLORS[game.food["weight"]], rect.center, 11)
        text(screen, game.food["weight"], rect.center, 16, center=True)
    if game.poison:
        rect = cell_rect(game.poison["position"])
        pygame.draw.rect(screen, (120, 20, 35), rect.inflate(-2, -2), border_radius=4)
        text(screen, "X", rect.center, 18, center=True)
    if game.power:
        rect = cell_rect(game.power["position"])
        pygame.draw.rect(screen, (35, 150, 200), rect.inflate(-2, -2), border_radius=4)
        symbol = {"Speed": ">", "Slow": "<", "Shield": "S"}[game.power["kind"]]
        text(screen, symbol, rect.center, 18, center=True)
    color = settings["snake_color"]
    for index, cell in enumerate(game.snake):
        pygame.draw.rect(screen, color if index == 0 else tuple(int(c * 0.65) for c in color),
                         cell_rect(cell).inflate(-2, -2), border_radius=5)
    if game.snake and game.effect == "Shield":
        pygame.draw.rect(screen, (100, 200, 255), cell_rect(game.snake[0]).inflate(4, 4), 2, border_radius=5)
    text(screen, f"Score: {game.score}   Level: {game.level}", (15, 12), 24)
    text(screen, f"Personal best: {best if best is not None else '-- (DB unavailable/loading)'}", (15, 45), 20)
    label = game.effect or "None"
    if game.effect in ("Speed", "Slow"):
        label += f" {max(0, game.effect_until - now) / 1000:.1f}s"
    elif game.effect == "Shield":
        label += " (1 collision)"
    text(screen, f"Effect: {label} | Speed: {game.speed:.1f}", (15, 76), 18, ACCENT)
    remaining = max(0, FOOD_LIFETIME - (now - game.food["created_at"])) / 1000 if game.food else 0
    text(screen, f"Food: {remaining:.1f}s | Next level: {game.eaten % 4}/4 foods | P: pause", (15, 722), 18)
    if game.power:
        left = max(0, POWER_LIFETIME - (now - game.power["created_at"])) / 1000
        text(screen, f"Pickup: {game.power['kind']} - disappears in {left:.1f}s", (15, 750), 18)
    else:
        text(screen, game.message, (15, 750), 18)
