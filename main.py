"""Entry point: python main.py. PostgreSQL work runs outside the UI thread."""
from array import array
from concurrent.futures import ThreadPoolExecutor
import math

import pygame

from db import Database
from game import SnakeGame
from settings import load_settings, save_settings
from ui import BG, INK, ACCENT, WIDTH, HEIGHT, Button, text, draw_game


def make_sound():
    try:
        pygame.mixer.init(22050, -16, 1)
        samples = array("h", [int(4000 * math.sin(2 * math.pi * 600 * i / 22050)
                                 * (1 - i / 1764)) for i in range(1764)])
        return pygame.mixer.Sound(buffer=samples)
    except pygame.error:
        return None


class App:
    def __init__(self, database=None):
        pygame.mixer.pre_init(22050, -16, 1)
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("TSIS 4 - Snake + PostgreSQL")
        self.clock = pygame.time.Clock()
        self.sound = make_sound()
        self.settings = load_settings()
        self.database = database or Database()
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.jobs = []
        self.state, self.username = "menu", ""
        self.db_status = "Connecting to PostgreSQL..."
        self.save_status = ""
        self.settings_error = ""
        self.best = None
        self.rows = []
        self.game = None
        self.run_name = ""
        self.running = True
        self.paused = False
        self.pause_at = 0
        self.submit("init", self.database.initialize)
        pygame.key.start_text_input()

    def submit(self, kind, function, *args, owner=None):
        self.jobs.append((kind, owner, self.worker.submit(function, *args)))

    def poll_database(self):
        # Here is non-blocking polling; SQL errors never freeze the event loop.
        for kind, owner, future in self.jobs[:]:
            if not future.done():
                continue
            self.jobs.remove((kind, owner, future))
            try:
                result = future.result()
            except Exception:
                self.db_status = "DB unavailable - check PostgreSQL and config_local.py"
                if kind == "save" and owner is self.game:
                    self.save_status = "NOT saved to database (connection/query failed)"
                continue
            self.db_status = "PostgreSQL connected"
            if kind in ("best", "save") and owner is self.game:
                self.best = result
                if kind == "save":
                    self.save_status = "Result saved to PostgreSQL"
            elif kind == "board":
                self.rows = result

    def start(self):
        self.run_name = self.username.strip()[:50] or "Player"
        self.game = SnakeGame()
        self.best, self.paused = None, False
        self.state = "game"
        self.save_status = ""
        pygame.key.stop_text_input()
        self.submit("best", self.database.personal_best, self.run_name, owner=self.game)

    def finish(self):
        # Here is ONE automatic save request per finished game.
        self.state = "over"
        self.save_status = "Saving result..."
        self.submit("save", self.database.save_result, self.run_name,
                    self.game.score, self.game.level, owner=self.game)

    def buttons(self):
        if self.state == "menu":
            return [Button("Play", 330, "play"), Button("Leaderboard", 390, "board"),
                    Button("Settings", 450, "settings"), Button("Quit", 510, "quit")]
        if self.state == "settings":
            return [Button(f"Grid: {'On' if self.settings['grid'] else 'Off'}", 200, "grid"),
                    Button(f"Sound: {'On' if self.settings['sound'] else 'Off'}", 260, "sound"),
                    Button("Save & Back", 580, "save_settings")]
        if self.state == "board":
            return [Button("Back", 680, "menu")]
        if self.state == "over":
            return [Button("Retry", 480, "play"), Button("Main Menu", 545, "menu")]
        return []

    def action(self, action):
        if action == "play":
            self.start()
        elif action == "quit":
            self.running = False
        elif action in ("grid", "sound"):
            self.settings[action] = not self.settings[action]
        elif action == "save_settings":
            try:
                save_settings(self.settings)
            except OSError:
                self.settings_error = "Save failed: check folder permissions"
            else:
                self.settings_error = ""
                self.action("menu")
        else:
            self.state = action
            if action == "menu":
                pygame.key.start_text_input()
            else:
                pygame.key.stop_text_input()
            if action == "board":
                self.rows = []
                self.db_status = "Loading PostgreSQL leaderboard..."
                self.submit("board", self.database.leaderboard)

    def event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.action("quit" if self.state == "menu" else "menu")
            return
        if self.state == "menu":
            if event.type == pygame.TEXTINPUT:
                self.username = (self.username + "".join(c for c in event.text if c.isprintable()))[:50]
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_BACKSPACE:
                    self.username = self.username[:-1]
                elif event.key == pygame.K_RETURN:
                    self.start()
                    return
        elif self.state == "game" and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_p:
                now = pygame.time.get_ticks()
                if self.paused:
                    self.game.resume(now - self.pause_at)
                else:
                    self.pause_at = now
                self.paused = not self.paused
            choices = {pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1),
                       pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0)}
            if not self.paused and event.key in choices:
                self.game.turn(choices[event.key])
        elif self.state == "settings" and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Here are three RGB sliders: every value 0..255 can be chosen.
            for channel, y in enumerate((365, 425, 485)):
                if pygame.Rect(130, y - 12, 460, 30).collidepoint(event.pos):
                    self.settings["snake_color"][channel] = round(max(0, min(1, (event.pos[0] - 130) / 459)) * 255)
        for button in self.buttons():
            if button.clicked(event):
                self.action(button.action)
                break

    def draw(self):
        if self.state == "game":
            now = self.pause_at if self.paused else pygame.time.get_ticks()
            draw_game(self.screen, self.game, self.settings, self.best, now)
            if self.paused:
                pygame.draw.rect(self.screen, BG, (190, 340, 340, 100), border_radius=12)
                text(self.screen, "PAUSED - P to resume", (360, 390), 27, ACCENT, True)
            return
        self.screen.fill(BG)
        title = {"menu": "SNAKE | TSIS 4", "board": "POSTGRESQL TOP 10", "settings": "SETTINGS",
                 "over": "ARENA COMPLETE!" if self.game and self.game.won else "GAME OVER"}[self.state]
        text(self.screen, title, (360, 100), 35, ACCENT, True)
        if self.state == "menu":
            text(self.screen, "Username (type here, up to 50 characters):", (360, 200), 22, center=True)
            pygame.draw.rect(self.screen, (34, 51, 68), (100, 240, 520, 54), border_radius=7)
            text(self.screen, (self.username[-30:] or "Player") + "|", (360, 267), 24, center=True)
            text(self.screen, "Arrows: move | P: pause | Esc: menu", (360, 620), 21, center=True)
            text(self.screen, "X: poison  >: speed  <: slow  S: shield", (360, 655), 19, center=True)
        elif self.state == "settings":
            for channel, y in enumerate((365, 425, 485)):
                value = self.settings["snake_color"][channel]
                text(self.screen, f"{'RGB'[channel]}: {value}", (40, y - 10), 20)
                pygame.draw.rect(self.screen, (75, 90, 105), (130, y, 460, 8), border_radius=4)
                pygame.draw.circle(self.screen, INK, (130 + round(value / 255 * 459), y + 4), 9)
            pygame.draw.rect(self.screen, self.settings["snake_color"], (630, 400, 50, 50), border_radius=8)
            text(self.screen, "Click sliders to select any RGB color", (360, 535), 19, center=True)
            text(self.screen, self.settings_error, (360, 655), 18, (255, 150, 110), True)
        elif self.state == "board":
            for label, x in (("#", 30), ("Username", 70), ("Score", 330), ("Level", 420), ("Date", 510)):
                text(self.screen, label, (x, 190), 20, ACCENT)
            for index, row in enumerate(self.rows):
                name, score, level, date = row
                for value, x in ((index + 1, 30), (name[:19], 70), (score, 330),
                                 (level, 420), (date.strftime("%Y-%m-%d"), 510)):
                    text(self.screen, value, (x, 235 + index * 39), 19)
            if not self.rows:
                text(self.screen, "No results loaded. Check database status below.", (360, 360), 20, center=True)
        elif self.state == "over":
            best = self.best if self.best is not None else "Unavailable"
            for i, message in enumerate((f"Player: {self.run_name[:30]}", f"Score: {self.game.score}",
                                        f"Level reached: {self.game.level}", f"Personal best (DB): {best}")):
                text(self.screen, message, (360, 215 + i * 48), 25, center=True)
            text(self.screen, self.save_status, (360, 425), 19, ACCENT, True)
        for button in self.buttons():
            button.draw(self.screen)
        text(self.screen, self.db_status, (360, 760), 17, (190, 200, 215), True)

    def run(self):
        try:
            while self.running:
                self.clock.tick(60)
                for event in pygame.event.get():
                    self.event(event)
                self.poll_database()
                if self.state == "game" and not self.paused:
                    self.game.update()
                    if self.game.signal:
                        if self.settings["sound"] and self.sound:
                            self.sound.play()
                        self.game.signal = False
                    if self.game.done:
                        self.finish()
                self.draw()
                pygame.display.flip()
        finally:
            # Here is waiting for queued saves to finish, with DB timeouts.
            self.worker.shutdown(wait=True)
            pygame.quit()


if __name__ == "__main__":
    App().run()
