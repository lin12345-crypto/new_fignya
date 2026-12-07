"""Small Pygame-only user interface; no external UI package."""
import pygame

BG = (15, 22, 36)
INK = (235, 241, 255)
ACCENT = (65, 210, 190)


def text(surface, message, position, size=24, color=INK, center=False):
    image = pygame.font.SysFont("arial", size, bold=True).render(str(message), True, color)
    rect = image.get_rect(center=position) if center else image.get_rect(topleft=position)
    surface.blit(image, rect)
    return rect


class Button:
    def __init__(self, label, y, action, width=350):
        self.label, self.action = label, action
        self.rect = pygame.Rect((600 - width) // 2, y, width, 48)

    def draw(self, surface):
        hover = self.rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(surface, (42, 79, 98) if hover else (30, 45, 65), self.rect, border_radius=10)
        pygame.draw.rect(surface, ACCENT, self.rect, 2, border_radius=10)
        text(surface, self.label, self.rect.center, center=True)

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.rect.collidepoint(event.pos))
