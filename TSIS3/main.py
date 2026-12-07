"""Run this file: python main.py. All screens are implemented in Pygame."""
from array import array
import math

import pygame

from persistence import COLORS, DIFFICULTIES, load_settings, save_settings, load_scores, add_score
from racer import Race
from ui import BG, ACCENT, Button, text


def make_sound():
    # Here is a tiny generated tone; no downloaded audio assets are required.
    try:
        pygame.mixer.init(frequency=22050, size=-16, channels=1)
        samples = array("h", [int(4500 * math.sin(2 * math.pi * 650 * i / 22050)
                                  * (1 - i / 1764)) for i in range(1764)])
        return pygame.mixer.Sound(buffer=samples)
    except pygame.error:
        return None


class App:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1)
        pygame.init()
        self.screen = pygame.display.set_mode((600, 800))
        pygame.display.set_caption("TSIS 3 - Arcade Racer")
        self.clock = pygame.time.Clock()
        self.sound = make_sound()
        self.settings = load_settings()
        self.scores = load_scores()
        self.state = "menu"
        self.username = ""
        self.race = None
        self.running = True
        self.error = ""
        self.accumulator = 0.0

    def start(self):
        pygame.key.stop_text_input()
        self.race = Race(self.settings, self.username.strip() or "Player", self.sound)
        self.accumulator = 0.0
        self.state = "race"

    def save_preferences(self):
        try:
            save_settings(self.settings)
            self.error = ""
        except OSError:
            self.error = "Cannot save settings: check folder permissions."

    def finish(self):
        # Here is a single save per completed run (not once per display frame).
        try:
            add_score(self.race.name, self.race.score, self.race.distance)
            self.scores = load_scores()
            self.error = ""
        except OSError:
            self.error = "Cannot save score: check folder permissions."
        self.state = "over"

    def buttons(self):
        if self.state == "menu":
            return [Button("Play", 290, "name"), Button("Leaderboard", 355, "board"),
                    Button("Settings", 420, "settings"), Button("Quit", 485, "quit")]
        if self.state == "name":
            return [Button("Start race", 420, "start"), Button("Back", 485, "menu")]
        if self.state == "settings":
            return [Button(f"Sound: {'On' if self.settings['sound'] else 'Off'}", 260, "sound"),
                    Button(f"Car color: {self.settings['car_color']}", 330, "color"),
                    Button(f"Difficulty: {self.settings['difficulty']}", 400, "difficulty"),
                    Button("Back", 530, "menu")]
        if self.state == "over":
            return [Button("Retry", 465, "start"), Button("Main Menu", 535, "menu")]
        if self.state == "board":
            return [Button("Back", 690, "menu")]
        return []

    def action(self, action):
        if action == "quit":
            self.running = False
        elif action == "start":
            self.start()
        elif action == "sound":
            self.settings["sound"] = not self.settings["sound"]
            self.save_preferences()
            if self.settings["sound"] and self.sound:
                self.sound.play()
        elif action in ("color", "difficulty"):
            key = "car_color" if action == "color" else "difficulty"
            choices = list(COLORS) if action == "color" else list(DIFFICULTIES)
            self.settings[key] = choices[(choices.index(self.settings[key]) + 1) % len(choices)]
            self.save_preferences()
        else:
            self.state = action
            if action == "name":
                pygame.key.start_text_input()
            else:
                pygame.key.stop_text_input()
            if action == "board":
                self.scores = load_scores()

    def event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.state == "menu":
                self.running = False
            else:
                self.action("menu")
            return
        if self.state == "name":
            if event.type == pygame.TEXTINPUT:
                self.username = (self.username + "".join(c for c in event.text if c.isprintable()))[:16]
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_BACKSPACE:
                    self.username = self.username[:-1]
                elif event.key == pygame.K_RETURN:
                    self.start()
                    return
        for button in self.buttons():
            if button.clicked(event):
                self.action(button.action)
                break

    def draw(self):
        if self.state == "race":
            self.race.draw(self.screen)
            return
        self.screen.fill(BG)
        titles = {"menu": "ARCADE RACER", "name": "DRIVER NAME", "board": "TOP 10",
                  "settings": "SETTINGS", "over": "FINISH!" if self.race and self.race.finished else "GAME OVER"}
        text(self.screen, titles[self.state], (300, 120), 40, ACCENT, center=True)
        if self.state == "menu":
            text(self.screen, "TSIS 3 | Practice 10 + 11 extended", (300, 180), 20, center=True)
            text(self.screen, "Arrows: drive | Esc: leave run", (300, 625), 22, center=True)
            text(self.screen, "N: Nitro   S: Shield   +: Repair pickups", (300, 660), 18, center=True)
        elif self.state == "name":
            text(self.screen, "Type your name (up to 16 characters)", (300, 250), 22, center=True)
            pygame.draw.rect(self.screen, (40, 57, 78), (90, 310, 420, 65), border_radius=8)
            text(self.screen, self.username + "|", (300, 342), 30, center=True)
            text(self.screen, "Enter to start; blank name = Player", (300, 590), 20, center=True)
        elif self.state == "settings":
            pygame.draw.rect(self.screen, COLORS[self.settings["car_color"]], (270, 185, 60, 40), border_radius=8)
            text(self.screen, "Click each option to change it. Saved immediately.", (300, 480), 18, center=True)
            if self.sound is None:
                text(self.screen, "Audio unavailable on this computer.", (300, 615), 18, center=True)
        elif self.state == "over":
            r = self.race
            for i, message in enumerate((f"Driver: {r.name}", f"Score: {r.score}",
                    f"Distance: {int(r.distance)} m", f"Coin value: {r.coin_score} | Picked: {r.coin_count}")):
                text(self.screen, message, (300, 235 + i * 45), 26, center=True)
        elif self.state == "board":
            text(self.screen, "Rank    Driver                 Score       Distance", (50, 195), 20)
            if not self.scores:
                text(self.screen, "No scores yet. Play your first race!", (300, 320), 22, center=True)
            for i, row in enumerate(self.scores):
                y = 240 + i * 40
                text(self.screen, str(i + 1), (55, y), 20)
                text(self.screen, row["name"], (115, y), 20)
                text(self.screen, row["score"], (335, y), 20)
                text(self.screen, f"{row['distance']} m", (450, y), 20)
        for button in self.buttons():
            button.draw(self.screen)
        if self.error:
            text(self.screen, self.error, (300, 750), 17, (255, 140, 120), center=True)

    def run(self):
        while self.running:
            elapsed = min(self.clock.tick(60) / 1000, 0.1)
            for event in pygame.event.get():
                self.event(event)
            if self.state == "race":
                # Here is a fixed timestep retaining the original car movement.
                self.accumulator += elapsed
                while self.accumulator >= 1 / 60 and self.state == "race":
                    self.race.update(1 / 60)
                    self.accumulator -= 1 / 60
                    if self.race.done:
                        self.finish()
            self.draw()
            pygame.display.flip()
        pygame.quit()


if __name__ == "__main__":
    App().run()
