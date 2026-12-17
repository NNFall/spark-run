"""Отрисовка игрового поля и меню. Игровая логика находится в level.py."""

from math import sin
from pathlib import Path

import pygame as pg

from level import BATTERIES, BEACON, HEIGHT, PLATFORMS, ROUND_TIME, WIDTH

ASSETS = Path(__file__).parent / "assets"
SIZE = WIDTH * 3, HEIGHT * 3
WHITE = "#fff8e9"
INK = "#14132e"
MINT = "#6bffde"
GOLD = "#ffcf4e"
PALE = "#c9c8e7"
PANEL = "#1c1c40"


class View:
    def __init__(self):
        self.canvas = pg.Surface(SIZE)
        self.images = {}
        for file in ASSETS.glob("*.png"):
            original = pg.image.load(file).convert_alpha()
            self.images[file.stem] = pg.transform.scale_by(original, 3)
        for key in ("hero", "hero_closed"):
            image = pg.transform.flip(self.images[key], True, False)
            self.images[key] = pg.transform.scale_by(image, 2)
        for i in range(4):
            self.images[f"left{i}"] = pg.transform.flip(self.images[f"bot{i}"], True, False)
        self.fonts = {}
        self.buttons = []
        self.effects = []
        self.shade = pg.Surface(SIZE, pg.SRCALPHA)
        self.shade.fill((12, 9, 36, 155))

    def text(self, value, x, y, size=24, color=WHITE, align="midleft", shadow=False):
        if size not in self.fonts:
            self.fonts[size] = pg.font.Font(ASSETS / "Play-Bold.ttf", size)
        font = self.fonts[size]
        surface = font.render(str(value), True, color)
        rect = surface.get_rect(**{align: (x, y)})
        if shadow:
            self.canvas.blit(font.render(str(value), True, INK), rect.move(0, 3))
        self.canvas.blit(surface, rect)
        return rect

    def sprite(self, key, x, y):
        self.canvas.blit(self.images[key], (round(x) * 3, round(y) * 3))

    def box(self, rect, fill, border=None, cut=7):
        """Прямоугольник со срезанными углами в стиле пиксельной графики."""
        x, y, w, h = rect
        points = [(x+cut,y), (x+w-cut,y), (x+w,y+cut), (x+w,y+h-cut),
                  (x+w-cut,y+h), (x+cut,y+h), (x,y+h-cut), (x,y+cut)]
        pg.draw.polygon(self.canvas, fill, points)
        if border:
            pg.draw.polygon(self.canvas, border, points, 3)

    def bind(self, rect, key):
        self.buttons.append((pg.Rect(rect), key))
        return pg.Rect(rect).collidepoint(self.cursor)

    def primary(self, x, y, w, title):
        hover = self.bind((x, y, w, 62), pg.K_RETURN)
        self.box((x, y + 6, w, 58), "#b44731")
        self.box((x, y, w, 56), "#ffde77" if hover else GOLD, "#fff396")
        pg.draw.polygon(self.canvas, INK, [(x+24,y+18), (x+24,y+38), (x+39,y+28)])
        self.text(title, x+58, y+28, 29, INK)
        self.box((x+w-91,y+11,76,34), "#efaa37", cut=4)
        self.text("Enter", x+w-53, y+28, 21, INK, "center")

    def audio(self, game, x, y):
        hover = self.bind((x, y, 92, 40), pg.K_F2)
        self.box((x,y,92,40), "#36345e" if hover else PANEL, cut=6)
        c = GOLD if not game.muted else PALE
        self.text("F2", x+51, y+20, 19, PALE)
        pg.draw.polygon(self.canvas, c, [(x+12,y+16),(x+18,y+16),(x+25,y+10),
                                        (x+25,y+30),(x+18,y+24),(x+12,y+24)])
        if game.muted:
            for d in (-1, 1):
                pg.draw.line(self.canvas, c, (x+30,y+20+d*4), (x+38,y+20-d*4), 2)
        else:
            for r in (8, 14):
                pg.draw.arc(self.canvas, c, (x+25-r,y+20-r,2*r,2*r), -0.8, 0.8, 2)

    def controls(self):
        pg.draw.rect(self.canvas, "#11112c", (0, 579, SIZE[0], 69))
        for x, label, keys in [(95, "Бег", "LR"), (325, "Прыжок", "U"),
                               (595, "Спуск", "D"), (838, "Пауза", "E")]:
            for key in keys:
                if key == "E":
                    self.box((x,596,61,34), PANEL, "#776e9e", 4)
                    self.text("Esc", x+31, 613, 20, WHITE, "center")
                    x += 68
                else:
                    self.box((x,596,36,34), PANEL, "#776e9e", 4)
                    dx, dy = {"L": (-1, 0), "R": (1, 0), "U": (0, -1), "D": (0, 1)}[key]
                    end = x+18+dx*7, 613+dy*7
                    pg.draw.line(self.canvas, WHITE, (x+18-dx*7,613-dy*7), end, 3)
                    for side in (-6, 6):
                        pg.draw.line(self.canvas, WHITE, end,
                                     (x+18+side*dy,613+side*dx), 3)
                    x += 42
            self.text(label, x+7, 613, 23, PALE)

    def menu(self, game):
        self.sprite("cover", 0, 0)
        t = game.time
        self.sprite("hero_closed" if t % 3.8 > 3.65 else "hero", 236, 49)
        self.sprite("title", 25, 16)
        for i in range(10):
            # Искры над обрывом.
            x = 660 + (i*153) % 481 + int(13*sin(t+i))
            y = 500 - int((t*28 + i*55) % 340)
            pg.draw.rect(self.canvas, "#ffe088", (x, y, 4, 4))
        self.audio(game, 1035, 23)
        self.text(f"Собери {len(BATTERIES)} батареек и зажги маяк.", 91, 230, 29, shadow=True)
        self.text(f"Избегай дронов. У тебя {ROUND_TIME} секунд.", 91, 267, 24, PALE, shadow=True)
        self.box((90,314,480,63), INK, "#ff766a" if game.error else MINT)
        if game.name:
            entry = self.text(game.name, 110, 345, 27)
        else:
            entry = self.text(game.error or "Введи свой ник", 110, 345, 25,
                              "#ff9381" if game.error else "#a5a2c5")
        if t % 1.1 < 0.64:
            caret = entry.right + 4 if game.name else 104
            pg.draw.rect(self.canvas, MINT, (caret,332,3,26))
        self.text(f"{len(game.name)}/14", 551, 346, 18, PALE, "midright")
        self.primary(90, 399, 480, "Играть")
        hover = self.bind((90, 485, 279, 54), pg.K_TAB)
        self.canvas.blit(pg.transform.scale(self.images["trophy"], (40,34)), (91,495))
        self.text("Топ-5 игроков", 141, 511, 24, GOLD if hover else WHITE)
        self.box((317,497,49,28), PANEL, "#69628c", 4)
        self.text("Tab", 342, 511, 17, PALE, "center")
        self.controls()

    def world(self, game):
        level = game.level
        player = level.player
        t = ROUND_TIME - level.time_left
        self.sprite("coast", 0, 0)
        for x, y, w in PLATFORMS:
            self.sprite(f"ledge{w}", x, y)
        bx, by = BEACON
        self.sprite("beacon" if level.batteries else "lit", bx-16, by-43)
        if not level.batteries and game.screen == "play":
            y = round(106 + sin(t*6)*5)
            self.text("СЮДА", 931, y, 21, MINT, "center", True)
            pg.draw.polygon(self.canvas, MINT, [(972,y-7),(972,y+7),(985,y)])
        for x, y in level.batteries:
            self.sprite("battery", x-6, y-8 + 1.45*sin(t*4+x))
        for drone in level.drones:
            self.sprite("drone", drone.x-13, drone.y-8 + sin(t*5+drone.y))
        if not player.invulnerable or int(player.invulnerable*10) % 2 == 0:
            pose = 0
            if not player.grounded:
                pose = 3
            elif game.held:
                pose = (1, 0, 2, 0)[int(t*12) % 4]
            key = "bot" if player.facing > 0 else "left"
            self.sprite(key + str(pose), player.x - (16 if key == "bot" else 12), player.y - 24)
        if game.screen == "play":
            self.draw_effects(t)
            self.hud(game)

    def flash(self, level, effect):
        if effect in ("pickup", "hit"):
            p = level.player
            self.effects.append((p.x, p.y, ROUND_TIME - level.time_left, effect))

    def draw_effects(self, t):
        self.effects = [item for item in self.effects if t - item[2] < 0.55]
        for x, y, start, effect in self.effects:
            age = (t - start) / 0.55
            value, color = ("+100", GOLD) if effect == "pickup" else ("−1", "#ff667a")
            cx, cy = int(x * 3), int((y - 18 - 12 * age) * 3)
            for dx, dy in ((-1, 0), (1, 0), (-0.6, -1), (0.6, -1)):
                offset = 19 + 35 * age
                pg.draw.rect(self.canvas, color, (cx + offset*dx, cy + offset*dy, 4, 4))
            self.text(value, cx, cy - 14, 22, color, "center", True)

    def hud(self, game):
        level = game.level
        pg.draw.rect(self.canvas, INK, (0,0,SIZE[0],57))
        for i in range(3):
            pg.draw.circle(self.canvas, "#363055", (39+i*46,29), 14)
            if i < level.player.lives:
                self.sprite("heart", 7 + i*15, 4)
        self.canvas.blit(pg.transform.scale(self.images["battery"], (28,37)), (177, 11))
        total = len(BATTERIES)
        self.text(f"{total-len(level.batteries)} / {total}", 218, 29, 26, GOLD)
        self.text("ОЧКИ", 426, 29, 19, PALE)
        self.text(str(level.score), 497, 29, 31)
        seconds = level.seconds_left
        self.text("ВРЕМЯ", 673, 29, 19, PALE)
        self.text(f"{seconds//60:02}:{seconds%60:02}", 755, 28, 30,
                  "#ff746d" if seconds <= 10 else WHITE)
        self.audio(game, 936, 8)
        hover = self.bind((1040,8,95,40), pg.K_ESCAPE)
        self.box((1040,8,95,40), "#393561" if hover else PANEL)
        for x in (1056, 1066):
            pg.draw.rect(self.canvas, WHITE, (x, 20, 5, 17))
        self.text("Esc", 1083, 28, 20, PALE)
        pg.draw.rect(self.canvas, INK, (0, 595, SIZE[0], 53))
        if not level.batteries:
            hint = "Все батарейки собраны! Доберись до маяка справа вверху."
        elif level.at_beacon:
            hint = f"Маяку не хватает батареек. Осталось собрать {len(level.batteries)}."
        else:
            hint = "Собери батарейки и доберись до маяка. Берегись дронов!"
        self.text(hint, 24, 620, 22, MINT)
        self.text(game.name, 1128, 620, 21, PALE, "midright")

    def overlay(self, game):
        self.canvas.blit(self.shade, (0, 0))
        self.buttons.clear()
        if game.screen == "pause":
            self.box((305,176,542,296), INK, "#72649a", 16)
            self.text("Пауза", 576, 232, 46, WHITE, "center")
            self.text("Время остановлено", 576, 280, 23, PALE, "center")
            self.primary(365, 320, 422, "Продолжить")
            self.bind((380,394,392,51), pg.K_TAB)
            self.text("Tab   В меню без сохранения", 576, 421, 22, PALE, "center")
            return

        result = game.screen == "result"
        self.box((287,32,578,584), INK, "#716496", 16)
        if result:
            titles = {"win": "Маяк зажжён!", "hit": "Жизни закончились", "timeout": "Время вышло"}
            self.text(titles[game.level.result], 576, 90, 40,
                      MINT if game.level.result == "win" else "#ff9178", "center")
            self.text(f"{game.name}   •   {game.level.score} очков",
                      576, 132, 21 if len(game.name) > 11 else 24, WHITE, "center")
            count = len(BATTERIES) - len(game.level.batteries)
            detail = f"Батарейки   {count} × 100"
            if game.level.result == "win":
                detail += f"      Бонус   +{game.level.score - count * 100}"
            self.text(detail, 576, 160, 18, PALE, "center")
        else:
            self.sprite("trophy", 182, 24)
        self.text("ТОП-5 ИГРОКОВ", 576, 199, 26, GOLD, "center")
        for i in range(5):
            name, score = game.ranking[i] if i < len(game.ranking) else ("—", "—")
            mine = result and name.casefold() == game.name.casefold()
            y = 247 + i*45
            self.box((337,y-19,478,39), "#203f51" if mine else PANEL, cut=4)
            self.text(i+1, 365, y, 21, GOLD if i == 0 else PALE, "center")
            self.text(name, 405, y, 23, MINT if mine else WHITE)
            self.text(score, 790, y, 23, MINT if mine else WHITE, "midright")
        if game.error:
            self.text(game.error, 576, 468, 18, "#ff9381", "center")
        self.primary(362, 488, 428, "Ещё раз" if result else "В меню")
        self.bind((379,558,394,45), pg.K_ESCAPE)
        self.text("Esc   Сменить игрока" if result else "Esc   Назад",
                  576, 578, 22, PALE, "center")

    def draw(self, game, cursor):
        self.cursor = cursor
        self.buttons.clear()
        if game.screen == "menu":
            self.menu(game)
        elif game.screen == "records":
            self.sprite("coast", 0, 0)
        else:
            self.world(game)
        if game.screen in ("result", "records", "pause"):
            self.overlay(game)
