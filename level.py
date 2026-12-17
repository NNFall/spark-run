"""Правила одного раунда. Все координаты заданы в пикселях игрового мира."""

from dataclasses import dataclass
from math import ceil

WIDTH, HEIGHT = 384, 216
ROUND_TIME = 75
BEACON = (340, 70)
# Левый край, высота поверхности, ширина. Сквозь платформы можно прыгать снизу.
PLATFORMS = (
    (0, 187, 384),
    (36, 148, 77), (152, 148, 64), (263, 148, 80),
    (0, 109, 56), (100, 109, 75), (219, 109, 67),
    (48, 70, 61), (159, 70, 62), (277, 70, 107),
)
BATTERIES = (
    (90, 175), (339, 175),
    (63, 136), (184, 136), (302, 136),
    (25, 97), (140, 97), (249, 97),
    (78, 58), (192, 58),
)


class Player:
    """x — центр робота, y — уровень подошв. Ось y направлена вниз."""

    SPEED = 96
    JUMP = 225
    GRAVITY = 520

    def __init__(self):
        self.x, self.y = 23.0, 187.0
        self.vy = 0.0
        self.grounded = True
        self.facing = 1
        self.lives = 3
        self.invulnerable = 0.0
        self.grace = 0.0

    def move(self, dt, direction, jump, drop):
        """Обновить положение и сообщить, начался ли прыжок."""
        self.invulnerable = max(0, self.invulnerable - dt)
        if direction:
            self.facing = direction
        self.x = min(WIDTH - 9, max(9, self.x + direction * self.SPEED * dt))

        # Короткий запас времени позволяет оттолкнуться у самого края.
        self.grace = 0.08 if self.grounded else max(0, self.grace - dt)
        jumped = jump and self.grace > 0
        if jumped:
            self.vy = -self.JUMP
            self.grace = 0
        elif drop and self.grounded and self.y < PLATFORMS[0][1]:
            self.y += 1
            self.vy = 35
            self.grace = 0

        old_y = self.y
        self.vy += self.GRAVITY * dt
        self.y += self.vy * dt
        self.grounded = False
        if self.y < 43:  # не заходим за верхнюю панель
            self.y, self.vy = 43, 0
        if self.vy >= 0:
            for x, top, width in PLATFORMS:
                if x - 4 < self.x < x + width + 4 and old_y <= top <= self.y:
                    self.y, self.vy = top, 0
                    self.grounded = True
                    break
        return jumped


@dataclass
class Drone:
    left: int
    right: int
    x: float
    y: int
    speed: float

    def update(self, dt):
        self.x += self.speed * dt
        if self.x >= self.right or self.x <= self.left:
            self.x = min(self.right, max(self.left, self.x))
            self.speed *= -1


class Level:
    def __init__(self):
        self.player = Player()
        self.batteries = list(BATTERIES)
        self.drones = [
            Drone(124, 287, 168, 176, 44),
            Drone(208, 326, 239, 137, 36),
            Drone(38, 156, 108, 98, -32),
        ]
        self.time_left = float(ROUND_TIME)
        self.score = 0
        self.result = None

    @property
    def at_beacon(self):
        x, y = BEACON
        return self.player.grounded and self.player.y == y and abs(self.player.x - x) < 15

    @property
    def seconds_left(self):
        # Убираем погрешность многократного вычитания 1/60 секунды.
        return ceil(round(self.time_left, 8))

    def step(self, dt, direction, jump=False, drop=False):
        """Один шаг игры. Возвращает звуки для произошедших событий."""
        if self.result:
            return []
        self.time_left = max(0, self.time_left - dt)
        if self.seconds_left == 0:
            self.time_left = 0.0
            self.result = "timeout"
            return []

        p = self.player
        sounds = []
        if p.move(dt, direction, jump, drop):
            sounds.append("jump")

        for x, y in self.batteries.copy():
            if abs(p.x - x) < 12 and abs(p.y - 11 - y) < 15:
                self.batteries.remove((x, y))
                self.score += 100
                sounds.append("pickup")

        for drone in self.drones:
            drone.update(dt)
            if (not p.invulnerable and abs(p.x - drone.x) < 15
                    and abs(p.y - 11 - drone.y) < 13):
                p.lives -= 1
                p.invulnerable = 1.8
                sounds.append("hit")
                if p.lives == 0:
                    self.result = "hit"
                    return sounds

        if not self.batteries and self.at_beacon:
            self.score += 500 + 5 * self.seconds_left + 50 * p.lives
            self.result = "win"
        return sounds
