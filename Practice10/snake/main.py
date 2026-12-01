import random
import sys

import pygame


# Here is the game configuration.
pygame.init()
CELL_SIZE = 20
COLS, ROWS = 30, 25
WIDTH, HEIGHT = COLS * CELL_SIZE, ROWS * CELL_SIZE
INFO_HEIGHT = 55
screen = pygame.display.set_mode((WIDTH, HEIGHT + INFO_HEIGHT))
pygame.display.set_caption("Practice 10 - Snake")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 25, bold=True)
big_font = pygame.font.SysFont("arial", 46, bold=True)

BLACK = (18, 18, 18)
WHITE = (245, 245, 245)
GREEN = (45, 190, 80)
DARK_GREEN = (20, 110, 55)
RED = (230, 55, 55)
GRAY = (50, 50, 50)


def create_food(snake_body):
    """Here is safe food generation outside the wall and snake body."""
    free_cells = [
        (x, y)
        for x in range(1, COLS - 1)
        for y in range(1, ROWS - 1)
        if (x, y) not in snake_body
    ]
    return random.choice(free_cells) if free_cells else None


def draw_cell(position, color, padding=1):
    """Here is a helper that draws one grid cell."""
    x, y = position
    pygame.draw.rect(
        screen,
        color,
        (x * CELL_SIZE + padding, y * CELL_SIZE + padding,
         CELL_SIZE - padding * 2, CELL_SIZE - padding * 2),
        border_radius=4,
    )


def draw_game(snake_body, food, score, level):
    """Here is the complete snake game screen."""
    screen.fill(BLACK)
    pygame.draw.rect(screen, GRAY, (0, 0, WIDTH, HEIGHT))

    # Here are solid wall cells around the playing area.
    for x in range(COLS):
        draw_cell((x, 0), WHITE, 0)
        draw_cell((x, ROWS - 1), WHITE, 0)
    for y in range(ROWS):
        draw_cell((0, y), WHITE, 0)
        draw_cell((COLS - 1, y), WHITE, 0)

    if food is not None:
        draw_cell(food, RED, 2)
    for index, part in enumerate(snake_body):
        draw_cell(part, GREEN if index == 0 else DARK_GREEN, 1)

    score_text = font.render(f"Score: {score}", True, WHITE)
    level_text = font.render(f"Level: {level}", True, WHITE)
    speed_text = font.render(f"Speed: {7 + (level - 1) * 2}", True, WHITE)
    screen.blit(score_text, (15, HEIGHT + 13))
    screen.blit(level_text, (WIDTH // 2 - level_text.get_width() // 2, HEIGHT + 13))
    screen.blit(speed_text, (WIDTH - speed_text.get_width() - 15, HEIGHT + 13))
    pygame.display.flip()


def game_over_screen(score, level):
    """Here is the result screen and restart choice."""
    screen.fill(BLACK)
    title = big_font.render("GAME OVER", True, RED)
    result = font.render(f"Score: {score}   Level: {level}", True, WHITE)
    hint = font.render("Press R to restart or Esc to quit", True, WHITE)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 60)))
    screen.blit(result, result.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
    screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 55)))
    pygame.display.flip()


def run_game():
    """Here is the main snake loop."""
    snake = [(COLS // 2, ROWS // 2), (COLS // 2 - 1, ROWS // 2)]
    direction = (1, 0)
    next_direction = direction
    food = create_food(snake)
    score = 0
    level = 1

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                choices = {
                    pygame.K_UP: (0, -1),
                    pygame.K_DOWN: (0, 1),
                    pygame.K_LEFT: (-1, 0),
                    pygame.K_RIGHT: (1, 0),
                }
                if event.key in choices:
                    candidate = choices[event.key]
                    # Here is protection against an immediate reverse turn.
                    if candidate != (-direction[0], -direction[1]):
                        next_direction = candidate

        direction = next_direction
        head_x, head_y = snake[0]
        new_head = (head_x + direction[0], head_y + direction[1])

        # Here is wall collision checking.
        hit_wall = (
            new_head[0] <= 0
            or new_head[0] >= COLS - 1
            or new_head[1] <= 0
            or new_head[1] >= ROWS - 1
        )
        # Here is collision checking with the snake itself.
        hit_self = new_head in snake
        if hit_wall or hit_self:
            game_over_screen(score, level)
            while True:
                event = pygame.event.wait()
                if event.type == pygame.QUIT:
                    return False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r:
                        return True
                    if event.key == pygame.K_ESCAPE:
                        return False

        snake.insert(0, new_head)
        if new_head == food:
            score += 1
            # Here is a new level after every four foods.
            level = score // 4 + 1
            food = create_food(snake)
            if food is None:
                return False
        else:
            snake.pop()

        draw_game(snake, food, score, level)
        # Here is increasing speed for each new level.
        clock.tick(7 + (level - 1) * 2)


while run_game():
    pass

pygame.quit()
sys.exit()
