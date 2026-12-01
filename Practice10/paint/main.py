import sys

import pygame


# Here is the Paint window and drawing canvas configuration.
pygame.init()
WIDTH, HEIGHT = 1000, 700
TOOLBAR_HEIGHT = 90
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Practice 10 - Paint")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 19, bold=True)

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (210, 210, 210)
DARK_GRAY = (70, 70, 70)
RED = (230, 50, 50)
GREEN = (40, 180, 70)
BLUE = (50, 100, 230)
YELLOW = (245, 210, 40)
PURPLE = (155, 70, 200)
ORANGE = (245, 135, 35)

canvas = pygame.Surface((WIDTH, HEIGHT - TOOLBAR_HEIGHT))
canvas.fill(WHITE)

colors = [BLACK, RED, GREEN, BLUE, YELLOW, PURPLE, ORANGE]
color_names = ["Black", "Red", "Green", "Blue", "Yellow", "Purple", "Orange"]
tools = ["Brush", "Rectangle", "Circle", "Eraser"]
selected_tool = "Brush"
selected_color = BLACK
brush_size = 8
start_position = None
drawing = False


def toolbar_buttons():
    """Here are rectangles for all tool and color buttons."""
    tool_rects = {}
    x = 10
    for tool in tools:
        width = 110 if tool != "Rectangle" else 130
        tool_rects[tool] = pygame.Rect(x, 12, width, 38)
        x += width + 8

    color_rects = []
    x = 550
    for color in colors:
        color_rects.append((pygame.Rect(x, 15, 32, 32), color))
        x += 42
    return tool_rects, color_rects


def draw_toolbar():
    """Here is the toolbar with tools, colors and current brush size."""
    pygame.draw.rect(screen, GRAY, (0, 0, WIDTH, TOOLBAR_HEIGHT))
    tool_rects, color_rects = toolbar_buttons()

    for tool, rect in tool_rects.items():
        fill = (140, 190, 240) if tool == selected_tool else WHITE
        pygame.draw.rect(screen, fill, rect, border_radius=6)
        pygame.draw.rect(screen, DARK_GRAY, rect, 2, border_radius=6)
        label = font.render(tool, True, BLACK)
        screen.blit(label, label.get_rect(center=rect.center))

    for rect, color in color_rects:
        pygame.draw.rect(screen, color, rect, border_radius=4)
        border_width = 4 if color == selected_color else 2
        pygame.draw.rect(screen, WHITE if color == BLACK else BLACK, rect, border_width, border_radius=4)

    info = font.render(f"Size: {brush_size}   [- / +]", True, BLACK)
    screen.blit(info, (10, 60))
    clear_text = font.render("C = Clear", True, BLACK)
    screen.blit(clear_text, (170, 60))


def draw_line(previous, current, color, size):
    """Here is smooth freehand drawing between two mouse positions."""
    previous_canvas = (previous[0], previous[1] - TOOLBAR_HEIGHT)
    current_canvas = (current[0], current[1] - TOOLBAR_HEIGHT)
    pygame.draw.line(canvas, color, previous_canvas, current_canvas, size)
    pygame.draw.circle(canvas, color, current_canvas, size // 2)


def canvas_position(position):
    """Here is conversion from window coordinates to canvas coordinates."""
    return position[0], position[1] - TOOLBAR_HEIGHT


def draw_preview(start, current):
    """Here is a temporary rectangle or circle preview before release."""
    if start is None:
        return
    start_canvas = (start[0], start[1])
    current_canvas = canvas_position(current)
    rect = pygame.Rect(start_canvas, (current_canvas[0] - start_canvas[0], current_canvas[1] - start_canvas[1]))
    rect.normalize()
    preview_color = selected_color
    if selected_tool == "Rectangle":
        pygame.draw.rect(screen, preview_color, rect.move(0, TOOLBAR_HEIGHT), brush_size)
    elif selected_tool == "Circle":
        radius = max(1, int(((current_canvas[0] - start_canvas[0]) ** 2 +
                             (current_canvas[1] - start_canvas[1]) ** 2) ** 0.5))
        pygame.draw.circle(screen, preview_color,
                           (start_canvas[0], start_canvas[1] + TOOLBAR_HEIGHT),
                           radius, brush_size)


previous_mouse = None
running = True
while running:
    mouse_position = pygame.mouse.get_pos()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_c:
                # Here is clearing the complete canvas.
                canvas.fill(WHITE)
            elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                brush_size = min(40, brush_size + 1)
            elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                brush_size = max(1, brush_size - 1)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            tool_rects, color_rects = toolbar_buttons()
            if event.pos[1] < TOOLBAR_HEIGHT:
                for tool, rect in tool_rects.items():
                    if rect.collidepoint(event.pos):
                        selected_tool = tool
                for rect, color in color_rects:
                    if rect.collidepoint(event.pos):
                        selected_color = color
            else:
                drawing = True
                previous_mouse = event.pos
                start_position = canvas_position(event.pos)

        elif event.type == pygame.MOUSEMOTION and drawing:
            if event.pos[1] >= TOOLBAR_HEIGHT and selected_tool in ("Brush", "Eraser"):
                # Here is the eraser: it draws with the white canvas color.
                active_color = WHITE if selected_tool == "Eraser" else selected_color
                active_size = brush_size * 2 if selected_tool == "Eraser" else brush_size
                draw_line(previous_mouse, event.pos, active_color, active_size)
                previous_mouse = event.pos

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and drawing:
            drawing = False
            end_position = canvas_position(event.pos)
            if selected_tool == "Rectangle":
                shape = pygame.Rect(
                    start_position,
                    (end_position[0] - start_position[0], end_position[1] - start_position[1]),
                )
                shape.normalize()
                pygame.draw.rect(canvas, selected_color, shape, brush_size)
            elif selected_tool == "Circle":
                radius = max(1, int(((end_position[0] - start_position[0]) ** 2 +
                                     (end_position[1] - start_position[1]) ** 2) ** 0.5))
                pygame.draw.circle(canvas, selected_color, start_position, radius, brush_size)
            start_position = None

    screen.fill(WHITE)
    screen.blit(canvas, (0, TOOLBAR_HEIGHT))
    draw_toolbar()
    if drawing and selected_tool in ("Rectangle", "Circle"):
        draw_preview(start_position, mouse_position)
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()
