import random
import sqlite3
from pathlib import Path

import pygame


FIELD = pygame.Rect(10, 55, 620, 415)
TIME_LIMIT = 20
COIN_COUNT = 10


class Player:
    def __init__(self):
        self.rect = pygame.Rect(0, 0, 30, 30)
        self.rect.center = FIELD.center

    def move(self, keys):
        if keys[pygame.K_LEFT]:
            self.rect.x -= 4
        if keys[pygame.K_RIGHT]:
            self.rect.x += 4
        if keys[pygame.K_UP]:
            self.rect.y -= 4
        if keys[pygame.K_DOWN]:
            self.rect.y += 4
        self.rect.clamp_ip(FIELD)


class Database:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.execute("CREATE TABLE IF NOT EXISTS scores (name TEXT, score INTEGER)")

    def save(self, name, score):
        self.conn.execute("INSERT INTO scores VALUES (?, ?)", (name, score))
        self.conn.commit()

    def top(self):
        # Для каждого игрока берём только его лучший результат.
        return self.conn.execute("""
            SELECT name, MAX(score) AS best FROM scores
            GROUP BY name ORDER BY best DESC, name LIMIT 5
        """).fetchall()

    def close(self):
        self.conn.close()


def create_coins():
    # Выбираем разные клетки, чтобы монеты не накладывались друг на друга.
    cells = [(x, y) for x in range(58, 600, 100) for y in range(100, 410, 100)]
    return [pygame.Rect(x, y, 24, 24) for x, y in random.sample(cells, COIN_COUNT)]


def main():
    pygame.init()
    screen = pygame.display.set_mode((640, 480))
    pygame.display.set_caption("Собери монеты")
    pygame.key.start_text_input()
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial,dejavusans,liberationsans", 23)
    title = pygame.font.SysFont("arial,dejavusans,liberationsans", 34, bold=True)
    db = Database(Path.home() / "spark_run_coins.db")

    def text(message, x, y, style=font):
        image = style.render(message, True, (30, 35, 45))
        screen.blit(image, image.get_rect(center=(x, y)))

    name = ""
    state = "start"
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.TEXTINPUT and state == "start":
                name = (name + event.text).lstrip()[:12]
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif state == "start" and event.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if state == "start" and name.strip():
                        name = name.strip()
                        player = Player()
                        coins = create_coins()
                        score = 0
                        start = pygame.time.get_ticks()
                        state = "play"
                    elif state == "end":
                        state = "start"

        screen.fill((239, 242, 247))
        if state == "start":
            text("Собери монеты", 320, 80, title)
            text(f"Собери все {COIN_COUNT} монет за {TIME_LIMIT} секунд.", 320, 150)
            text("Управляй синим квадратом с помощью стрелок.", 320, 185)
            text("Введи ник", 320, 250)
            pygame.draw.rect(screen, "white", (145, 275, 350, 45))
            text(name + "_", 320, 297)
            text("Enter — начать игру", 320, 375)
            text("Esc — выход", 320, 415)

        elif state == "play":
            elapsed = (pygame.time.get_ticks() - start) // 1000
            seconds = max(0, TIME_LIMIT - elapsed)
            player.move(pygame.key.get_pressed())
            if seconds > 0:
                for coin in coins[:]:
                    if player.rect.colliderect(coin):
                        coins.remove(coin)
                        score += 1

            text(f"Очки: {score} / {COIN_COUNT}", 105, 28)
            text(f"Время: {seconds} с", 540, 28)
            pygame.draw.rect(screen, "white", FIELD)
            for coin in coins:
                pygame.draw.circle(screen, (205, 137, 12), coin.center, 12)
                pygame.draw.circle(screen, (255, 207, 48), coin.center, 10)
            pygame.draw.rect(screen, (42, 105, 220), player.rect)

            if not coins or seconds <= 0:
                if not coins:
                    score += seconds
                db.save(name, score)
                leaders = db.top()
                state = "end"

        elif state == "end":
            text("Победа!" if not coins else "Время вышло!", 320, 48, title)
            text(f"{name}, твои очки: {score}", 320, 98)
            if not coins:
                text(f"Бонус за скорость: +{seconds}", 320, 132)
            text("Топ-5 игроков", 320, 190, title)
            for i, (nick, points) in enumerate(leaders, 1):
                text(f"{i}. {nick} — {points}", 320, 200 + i * 32)
            text("Enter — в меню       Esc — выход", 320, 425)

        pygame.display.flip()
        clock.tick(60)

    db.close()
    pygame.quit()


if __name__ == "__main__":
    main()
