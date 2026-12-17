"""Запуск игры: python main.py"""

import os
import sqlite3
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame as pg

from level import Level, WIDTH, HEIGHT
from scores import ScoreBoard
from view import View, SIZE, ASSETS

STEP = 1 / 60
SOUNDS = ("start", "jump", "pickup", "hit", "win", "lose")


class Game:
    def __init__(self, database):
        pg.init()
        pg.display.set_caption("Искра")
        pg.display.set_icon(pg.image.load(ASSETS / "bot0.png"))
        desktop_w, desktop_h = pg.display.get_desktop_sizes()[0]
        scale = min(3, (desktop_w - 32) / WIDTH, (desktop_h - 90) / HEIGHT)
        self.window = pg.display.set_mode((int(WIDTH * scale), int(HEIGHT * scale)), pg.RESIZABLE)
        self.view = View()
        self.sounds = {}
        if pg.mixer.get_init():
            self.sounds = {key: pg.mixer.Sound(ASSETS / f"{key}.wav") for key in SOUNDS}
        self.muted = not self.sounds
        self.board = ScoreBoard(database)
        self.ranking = self.board.top()
        self.level = None
        self.name = ""
        self.error = ""
        self.running = True
        self.clock = pg.time.Clock()
        self.time = 0.0
        self.change_screen("menu")

    def change_screen(self, screen):
        self.screen = screen
        self.held = set()
        self.jump = self.drop = False
        self.remainder = 0.0
        self.error = ""
        if screen == "menu":
            pg.key.start_text_input()
        else:
            pg.key.stop_text_input()

    def sound(self, key):
        if not self.muted:
            self.sounds[key].play()

    def start(self):
        self.name = self.name.strip()
        if not self.name:
            self.error = "Сначала введи ник"
            return
        self.level = Level()
        self.view.effects.clear()
        self.change_screen("play")
        self.sound("start")

    def finish(self):
        self.change_screen("result")
        self.sound("win" if self.level.result == "win" else "lose")
        try:
            self.board.save(self.name, self.level.score)
            self.ranking = self.board.top()
        except sqlite3.Error:
            self.error = "Не удалось записать результат в базу"

    def action(self, key):
        if key == pg.K_F2:
            if self.sounds:
                self.muted = not self.muted
                pg.mixer.stop()
            return
        enter = key in (pg.K_RETURN, pg.K_KP_ENTER)
        if self.screen == "menu":
            if enter:
                self.start()
            elif key == pg.K_BACKSPACE:
                self.name = self.name[:-1]
                self.error = ""
            elif key == pg.K_TAB:
                self.ranking = self.board.top()
                self.change_screen("records")
            elif key == pg.K_ESCAPE:
                self.running = False
        elif self.screen == "play":
            if key == pg.K_ESCAPE:
                self.change_screen("pause")
            elif key == pg.K_UP:
                self.jump = True
            elif key == pg.K_DOWN:
                self.drop = True
            elif key in (pg.K_LEFT, pg.K_RIGHT):
                self.held.add(key)
        elif self.screen == "pause":
            if enter or key == pg.K_ESCAPE:
                self.change_screen("play")
            elif key == pg.K_TAB:
                self.change_screen("menu")
        elif self.screen == "result":
            if enter:
                self.start()
            elif key == pg.K_ESCAPE:
                self.name = ""
                self.change_screen("menu")
        elif self.screen == "records" and (enter or key in (pg.K_ESCAPE, pg.K_TAB)):
            self.change_screen("menu")

    def viewport(self):
        return pg.Rect((0, 0), SIZE).fit(self.window.get_rect())

    def mouse(self, pos):
        frame = self.viewport()
        return ((pos[0] - frame.x) * SIZE[0] // max(1, frame.width),
                (pos[1] - frame.y) * SIZE[1] // max(1, frame.height))

    def event(self, event):
        if event.type == pg.QUIT:
            self.running = False
        elif event.type == pg.WINDOWFOCUSLOST and self.screen == "play":
            self.change_screen("pause")
        elif event.type == pg.KEYUP:
            self.held.discard(event.key)
        elif event.type == pg.KEYDOWN:
            self.action(event.key)
        elif event.type == pg.TEXTINPUT and self.screen == "menu":
            for ch in event.text:
                if len(self.name) < 14 and (ch.isalnum() or ch in " ._-"):
                    self.name += ch
                    self.error = ""
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            for rect, key in self.view.buttons:
                if rect.collidepoint(self.mouse(event.pos)):
                    self.action(key)
                    break

    def update(self, seconds):
        self.time += seconds
        if self.screen != "play":
            return
        # Фиксированный шаг сохраняет высоту прыжка при разной частоте кадров.
        self.remainder += seconds
        direction = int(pg.K_RIGHT in self.held) - int(pg.K_LEFT in self.held)
        while self.remainder >= STEP:
            self.remainder -= STEP
            for effect in self.level.step(STEP, direction, self.jump, self.drop):
                self.view.flash(self.level, effect)
                self.sound(effect)
            self.jump = self.drop = False
            if self.level.result:
                self.finish()
                break

    def render(self):
        frame = self.viewport()
        self.view.draw(self, self.mouse(pg.mouse.get_pos()))
        image = self.view.canvas
        if frame.size != SIZE:
            image = pg.transform.scale(image, frame.size)
        self.window.fill("#100e29")
        self.window.blit(image, frame)
        pg.display.flip()

    def run(self):
        while self.running:
            seconds = min(self.clock.tick(60) / 1000, 0.25)
            for event in pg.event.get():
                self.event(event)
            self.update(seconds)
            self.render()


if __name__ == "__main__":
    try:
        Game(Path.home() / ".spark-run" / "scores.db").run()
    finally:
        pg.quit()
