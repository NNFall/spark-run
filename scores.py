"""Личные рекорды игроков в локальной базе SQLite."""

import sqlite3
from contextlib import closing
from pathlib import Path


class ScoreBoard:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS scores (
                    name_key TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    score INTEGER NOT NULL CHECK (score >= 0)
                )
            """)
            db.commit()

    def save(self, name: str, score: int) -> None:
        """Добавить игрока или обновить его рекорд, если результат лучше."""
        name = name.strip()
        if not name:
            raise ValueError("Введите имя игрока")
        if type(score) is not int or score < 0:
            raise ValueError("Очки должны быть целым неотрицательным числом")

        # Ключ объединяет «Искра» и «искра», а для показа сохраняем сам ник.
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("""
                INSERT INTO scores (name_key, name, score) VALUES (?, ?, ?)
                ON CONFLICT(name_key) DO UPDATE SET
                    name = excluded.name,
                    score = excluded.score
                WHERE excluded.score > scores.score
            """, (name.casefold(), name, score))
            db.commit()

    def top(self) -> list[tuple[str, int]]:
        """Вернуть до пяти лидеров. При равных очках сортируем по нику."""
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("""
                SELECT name, score FROM scores
                ORDER BY score DESC, name_key ASC
                LIMIT 5
            """).fetchall()
