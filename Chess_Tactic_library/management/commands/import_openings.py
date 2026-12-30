import csv, io, json, os
from urllib.request import urlopen

from django.core.management.base import BaseCommand
from django.db import models

from Chess_Tactic_library.models import ChessTactic

BASE = "https://raw.githubusercontent.com/lichess-org/chess-openings/master/"
START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

# Проверьте: имена полей должны совпадать с вашей моделью
F_NAME, F_COLOR, F_FEN, F_MOVES = "title", "color", "fen", "moves_sequence"

# (название в базе, название на сайте, цвет, первые ходы)
OPENINGS = [
    ("Philidor Defense", "Защита Филидора (Lichess)", "black"),
    ("Sicilian Defense", "Сицилианская защита", "black"),
    ("French Defense", "Французская защита", "black"),
    ("Caro-Kann Defense", "Защита Каро-Канн", "black"),
    ("Scandinavian Defense", "Скандинавская защита", "black"),
    ("Pirc Defense", "Защита Пирца", "black"),
    ("Alekhine Defense", "Защита Алехина", "black"),
    ("King's Indian Defense", "Староиндийская защита", "black"),
    ("Nimzo-Indian Defense", "Защита Нимцовича", "black"),
    ("Slav Defense", "Славянская защита", "black"),
    ("Dutch Defense", "Голландская защита", "black"),
    ("Italian Game", "Итальянская партия", "white"),
    ("Ruy Lopez", "Испанская партия", "white"),
    ("Scotch Game", "Шотландская партия", "white"),
    ("Vienna Game", "Венская партия", "white"),
    ("King's Gambit", "Королевский гамбит", "white"),
    ("Queen's Gambit", "Ферзевый гамбит", "white"),
    ("English Opening", "Английское начало", "white"),
]

MAX_BRANCHES = 5


def build_moves(lines):
    lines = [
        (n, m) for n, m in lines
        if not any(len(o) > len(m) and o[:len(m)] == m for _, o in lines)
    ]
    lines.sort(key=lambda x: len(x[1]), reverse=True)
    lines = lines[:MAX_BRANCHES]
    if len(lines) == 1:
        return lines[0][1]
    common = os.path.commonprefix([m for _, m in lines])
    return common + [{"branchChoices": [
        {"name": n, "moves": m[len(common):]} for n, m in lines
    ]}]


class Command(BaseCommand):
    help = "Импорт дебютов из базы Lichess"

    def handle(self, *args, **options):
        rows = []
        for letter in "abcde":
            text = urlopen(f"{BASE}{letter}.tsv").read().decode("utf-8")
            for row in csv.DictReader(io.StringIO(text), delimiter="\t"):
                moves = [t for t in row["pgn"].split() if not t.endswith(".")]
                rows.append((row["name"], moves))

        is_json = isinstance(ChessTactic._meta.get_field(F_MOVES), models.JSONField)

        for family, title, color in OPENINGS:
            main = [m for n, m in rows if n == family]
            if not main:
                self.stdout.write(f"Не найдено: {family}")
                continue
            start = min(main, key=len)

            lines = [(n, m) for n, m in rows
                     if n.startswith(family) and m[:len(start)] == start]

            moves = build_moves(lines)
            if not is_json:
                moves = json.dumps(moves, ensure_ascii=False)

            _, created = ChessTactic.objects.get_or_create(
                **{F_NAME: title, F_COLOR: color},
                defaults={F_FEN: START_FEN, F_MOVES: moves},
            )
            self.stdout.write(f"{'Добавлен' if created else 'Уже есть'}: {title}")