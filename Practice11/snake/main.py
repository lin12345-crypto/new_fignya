import random
import sys

import pygame


# Here is the game window and grid configuration.
pygame.init()
CELL_SIZE = 20
COLS, ROWS = 30, 25
WIDTH, PLAY_HEIGHT = COLS * CELL_SIZE, ROWS * CELL_SIZE
INFO_HEIGHT = 60
screen = pygame.display.set_mode((WIDTH, PLAY_HEIGHT + INFO_HEIGHT))
pygame.display.set_caption("Practice 11 - Snake")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 24, bold=True)
big_font = pygame.font.SysFont("arial", 46, bold=True)

BLACK = (18, 18, 18)
WHITE = (245, 245, 245)
GRAY = (55, 55, 55)
GREEN = (45, 190, 80)
DARK_GREEN = (20, 115, 55)
FOOD_COLORS = {1: (230, 55, 55), 2: (255, 155, 30), 3: (180, 70, 225)}

# Here is how many milliseconds each food stays on the screen.
FOOD_LIFETIME = 5000


def generate_food(snake):
    """Here is food generation outside the walls and snake body."""
    free_cells = [
        (x, y)
        for x in range(1, COLS - 1)
        for y in range(1, ROWS - 1)
        if (x, y) not in snake
    ]
    if not free_cells:
        return None

    return {
        "position": random.choice(free_cells),
        # Here is a random food weight. Weight 1 appears most often.
        "weight": random.choices([1, 2, 3], weights=[60, 30, 10])[0],
        "created_at": pygame.time.get_ticks(),
    }


def draw_cell(position, color, padding=1):
    """Here is a helper for drawing one grid cell."""
    x, y = position
    pygame.draw.rect(
        screen,
        color,
        (x * CELL_SIZE + padding, y * CELL_SIZE + padding,
         CELL_SIZE - padding * 2, CELL_SIZE - padding * 2),
        border_radius=4,
    )


def draw_game(snake, food, score, level):
    """Here is the complete Snake screen."""
    screen.fill(BLACK)
    pygame.draw.rect(screen, GRAY, (0, 0, WIDTH, PLAY_HEIGHT))

    # Here are the walls around the playing area.
    for x in range(COLS):
        draw_cell((x, 0), WHITE, 0)
        draw_cell((x, ROWS - 1), WHITE, 0)
    for y in range(ROWS):
        draw_cell((0, y), WHITE, 0)
        draw_cell((COLS - 1, y), WHITE, 0)

    if food:
        draw_cell(food["position"], FOOD_COLORS[food["weight"]], 1)
        value = font.render(str(food["weight"]), True, WHITE)
        x, y = food["position"]
        screen.blit(value, value.get_rect(center=(x * CELL_SIZE + 10, y * CELL_SIZE + 10)))

    for index, part in enumerate(snake):
        draw_cell(part, GREEN if index == 0 else DARK_GREEN)

    score_text = font.render(f"Score: {score}", True, WHITE)
    level_text = font.render(f"Level: {level}", True, WHITE)
    remaining = max(0, FOOD_LIFETIME - (pygame.time.get_ticks() - food["created_at"])) / 1000
    timer_text = font.render(f"Food: {remaining:.1f}s", True, WHITE)
    screen.blit(score_text, (15, PLAY_HEIGHT + 15))
    screen.blit(level_text, (WIDTH // 2 - level_text.get_width() // 2, PLAY_HEIGHT + 15))
    screen.blit(timer_text, (WIDTH - timer_text.get_width() - 15, PLAY_HEIGHT + 15))
    pygame.display.flip()


def show_game_over(score, level):
    """Here is the game-over screen."""
    screen.fill(BLACK)
    title = big_font.render("GAME OVER", True, FOOD_COLORS[1])
    result = font.render(f"Score: {score}   Level: {level}", True, WHITE)
    hint = font.render("R - restart    Esc - quit", True, WHITE)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, PLAY_HEIGHT // 2 - 55)))
    screen.blit(result, result.get_rect(center=(WIDTH // 2, PLAY_HEIGHT // 2 + 5)))
    screen.blit(hint, hint.get_rect(center=(WIDTH // 2, PLAY_HEIGHT // 2 + 60)))
    pygame.display.flip()


def run_game():
    """Here is the main Snake loop."""
    snake = [(COLS // 2, ROWS // 2), (COLS // 2 - 1, ROWS // 2)]
    direction = (1, 0)
    next_direction = direction
    food = generate_food(snake)
    score = 0
    level = 1

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                directions = {
                    pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1),
                    pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0),
                }
                if event.key in directions:
                    candidate = directions[event.key]
                    if candidate != (-direction[0], -direction[1]):
                        next_direction = candidate

        # Here is the timer: expired food is replaced by new food.
        if pygame.time.get_ticks() - food["created_at"] >= FOOD_LIFETIME:
            food = generate_food(snake)

        direction = next_direction
        head_x, head_y = snake[0]
        new_head = (head_x + direction[0], head_y + direction[1])

        hit_wall = (
            new_head[0] <= 0 or new_head[0] >= COLS - 1
            or new_head[1] <= 0 or new_head[1] >= ROWS - 1
        )
        hit_self = new_head in snake[:-1]
        if hit_wall or hit_self:
            show_game_over(score, level)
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
        if new_head == food["position"]:
            # Here is the food weight added to the score.
            score += food["weight"]
            level = score // 5 + 1
            food = generate_food(snake)
        else:
            snake.pop()

        draw_game(snake, food, score, level)
        clock.tick(7 + (level - 1) * 2)


while run_game():
    pass

pygame.quit()
sys.exit()
