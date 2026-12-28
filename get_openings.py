import csv, io, json, os
from urllib.request import urlopen

BASE = "https://raw.githubusercontent.com/lichess-org/chess-openings/master/"

FAMILY = "Philidor Defense"   # название дебюта на английском
START = "e4 e5 Nf3 d6"        # с каких ходов он начинается
MAX_BRANCHES = 5              # сколько вариантов взять

def pgn_to_moves(pgn):
    # "1. e4 e5 2. Nf3" -> ["e4", "e5", "Nf3"]
    return [t for t in pgn.split() if not t.endswith(".")]

start = START.split()
lines = []

for letter in "abcde":
    text = urlopen(f"{BASE}{letter}.tsv").read().decode("utf-8")
    for row in csv.DictReader(io.StringIO(text), delimiter="\t"):
        moves = pgn_to_moves(row["pgn"])
        if row["name"].startswith(FAMILY) and moves[:len(start)] == start:
            lines.append((row["name"], moves))

# убираем короткие линии, которые целиком входят в более длинные
lines = [
    (name, m) for name, m in lines
    if not any(len(o) > len(m) and o[:len(m)] == m for _, o in lines)
]

if not lines:
    raise SystemExit("Ничего не найдено, проверьте FAMILY и START")

# берём самые длинные варианты
lines.sort(key=lambda x: len(x[1]), reverse=True)
lines = lines[:MAX_BRANCHES]

if len(lines) == 1:
    result = lines[0][1]
else:
    common = os.path.commonprefix([m for _, m in lines])
    result = common + [{
        "branchChoices": [
            {"name": name, "moves": m[len(common):]} for name, m in lines
        ]
    }]

print(json.dumps(result, ensure_ascii=False))