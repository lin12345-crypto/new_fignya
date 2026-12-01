import math
import sys

import pygame


# Here is the Paint window configuration.
pygame.init()
WIDTH, HEIGHT = 1100, 720
TOOLBAR_HEIGHT = 105
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Practice 11 - Paint Shapes")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 17, bold=True)

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (215, 215, 215)
DARK_GRAY = (65, 65, 65)
BLUE = (50, 110, 225)
COLORS = [BLACK, (225, 45, 45), (40, 175, 70), BLUE,
          (245, 205, 35), (155, 70, 205), (245, 135, 35)]
TOOLS = ["Brush", "Square", "Right triangle", "Equilateral", "Rhombus", "Eraser"]

canvas = pygame.Surface((WIDTH, HEIGHT - TOOLBAR_HEIGHT))
canvas.fill(WHITE)
selected_tool = "Brush"
selected_color = BLACK
brush_size = 5
drawing = False
start_point = None
previous_mouse = None


def make_buttons():
    """Here are the clickable tool and color button rectangles."""
    tool_buttons = {}
    x = 8
    for tool in TOOLS:
        width = 86 if tool in ("Brush", "Square", "Eraser") else 130
        tool_buttons[tool] = pygame.Rect(x, 10, width, 36)
        x += width + 6

    color_buttons = []
    x = 680
    for color in COLORS:
        color_buttons.append((pygame.Rect(x, 62, 30, 30), color))
        x += 40
    return tool_buttons, color_buttons


def draw_toolbar():
    """Here is the toolbar with all shapes and colors."""
    pygame.draw.rect(screen, GRAY, (0, 0, WIDTH, TOOLBAR_HEIGHT))
    tool_buttons, color_buttons = make_buttons()
    for tool, rect in tool_buttons.items():
        fill = (145, 195, 245) if tool == selected_tool else WHITE
        pygame.draw.rect(screen, fill, rect, border_radius=5)
        pygame.draw.rect(screen, DARK_GRAY, rect, 2, border_radius=5)
        label = font.render(tool, True, BLACK)
        screen.blit(label, label.get_rect(center=rect.center))

    for rect, color in color_buttons:
        pygame.draw.rect(screen, color, rect, border_radius=3)
        pygame.draw.rect(screen, BLUE if color == selected_color else BLACK, rect, 4 if color == selected_color else 2)

    size_text = font.render(f"Size: {brush_size}  (+/-)     C: clear", True, BLACK)
    screen.blit(size_text, (10, 68))


def to_canvas(position):
    """Here is conversion from window coordinates to canvas coordinates."""
    return position[0], position[1] - TOOLBAR_HEIGHT


def shape_points(tool, start, end):
    """Here are the points required for all four new shapes."""
    sx, sy = start
    ex, ey = end
    dx, dy = ex - sx, ey - sy

    if tool == "Square":
        # Here is an equal side length based on the larger mouse distance.
        side = max(abs(dx), abs(dy))
        ex = sx + side * (1 if dx >= 0 else -1)
        ey = sy + side * (1 if dy >= 0 else -1)
        return [(sx, sy), (ex, sy), (ex, ey), (sx, ey)]

    if tool == "Right triangle":
        # Here is a triangle with a 90-degree angle at the start point.
        return [(sx, sy), (ex, sy), (sx, ey)]

    if tool == "Equilateral":
        # Here is an equilateral triangle built from its horizontal side.
        side = abs(dx)
        direction = 1 if dx >= 0 else -1
        vertical = 1 if dy >= 0 else -1
        height = side * math.sqrt(3) / 2
        return [(sx, sy), (sx + direction * side, sy),
                (sx + direction * side / 2, sy + vertical * height)]

    if tool == "Rhombus":
        # Here is a rhombus using the start and end as opposite corners.
        center_x = (sx + ex) / 2
        center_y = (sy + ey) / 2
        return [(center_x, sy), (ex, center_y),
                (center_x, ey), (sx, center_y)]

    return []


def draw_shape(surface, tool, start, end, color):
    """Here is the final polygon drawing function."""
    points = shape_points(tool, start, end)
    if len(points) >= 3:
        pygame.draw.polygon(surface, color, points, brush_size)


def draw_freehand(previous, current, color, size):
    """Here is smooth brush or eraser drawing."""
    p1 = to_canvas(previous)
    p2 = to_canvas(current)
    pygame.draw.line(canvas, color, p1, p2, size)
    pygame.draw.circle(canvas, color, p2, max(1, size // 2))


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
                canvas.fill(WHITE)
            elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                brush_size = min(30, brush_size + 1)
            elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                brush_size = max(1, brush_size - 1)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            tool_buttons, color_buttons = make_buttons()
            if event.pos[1] < TOOLBAR_HEIGHT:
                for tool, rect in tool_buttons.items():
                    if rect.collidepoint(event.pos):
                        selected_tool = tool
                for rect, color in color_buttons:
                    if rect.collidepoint(event.pos):
                        selected_color = color
            else:
                drawing = True
                start_point = to_canvas(event.pos)
                previous_mouse = event.pos

        elif event.type == pygame.MOUSEMOTION and drawing:
            if event.pos[1] >= TOOLBAR_HEIGHT and selected_tool in ("Brush", "Eraser"):
                color = WHITE if selected_tool == "Eraser" else selected_color
                size = brush_size * 3 if selected_tool == "Eraser" else brush_size
                draw_freehand(previous_mouse, event.pos, color, size)
                previous_mouse = event.pos

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and drawing:
            drawing = False
            if selected_tool not in ("Brush", "Eraser"):
                draw_shape(canvas, selected_tool, start_point, to_canvas(event.pos), selected_color)
            start_point = None

    screen.fill(WHITE)
    screen.blit(canvas, (0, TOOLBAR_HEIGHT))
    draw_toolbar()

    # Here is a temporary shape preview while the mouse button is held.
    if drawing and selected_tool not in ("Brush", "Eraser"):
        preview = canvas.copy()
        draw_shape(preview, selected_tool, start_point, to_canvas(mouse_position), selected_color)
        screen.blit(preview, (0, TOOLBAR_HEIGHT))
        draw_toolbar()

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()
