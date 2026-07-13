#!/usr/bin/env python3
"""Проверка жизненного цикла обещаний по outline/PROMISES.md.

Использование: python3 tools/promises_check.py [--final]

Конвенции: строки таблицы
  | id | обещание | статус | посадка | прогресс | выплата |
где посадка/выплата — chNN (или —), прогресс — список chNN через запятую (или —),
статус ∈ planned / planted / in-progress / paid-off.
Последняя написанная глава определяется по chapters/ch*.md.

Проверки (checkPromises + checkStoryCompletion из story-skills):
  FAIL: выплата раньше посадки; paid-off без главы выплаты; planted без главы посадки;
        --final: любой статус кроме paid-off.
  WARN: посажено ≥3 глав назад (от последней написанной) без прогресса и выплаты.
Выход: exit 1 при FAIL (WARN не валит).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMISES = ROOT / "outline" / "PROMISES.md"
CHEKHOV_GAP = 3


def ch(cell: str):
    m = re.search(r"ch(\d+)", cell)
    return int(m.group(1)) if m else None


def main() -> int:
    final = "--final" in sys.argv
    latest = 0
    for p in (ROOT / "chapters").glob("ch*.md"):
        m = re.search(r"ch(\d+)", p.name)
        if m:
            latest = max(latest, int(m.group(1)))

    errors, warnings = [], []
    rows = 0
    for line in PROMISES.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 8 or not re.match(r"P?\w?\d+$|^P\d+$", cells[1]):
            continue
        pid, status, planted, progress, payoff = cells[1], cells[3], ch(cells[4]), cells[5], ch(cells[6])
        rows += 1

        if planted is not None and payoff is not None and payoff < planted:
            errors.append(f"{pid}: выплата ch{payoff:02d} раньше посадки ch{planted:02d}")
        if status == "paid-off" and payoff is None:
            errors.append(f"{pid}: статус paid-off, но глава выплаты не указана")
        if status in ("planted", "in-progress") and planted is None:
            errors.append(f"{pid}: статус {status}, но глава посадки не указана")
        if status == "planned" and planted is not None:
            warnings.append(f"{pid}: посадка ch{planted:02d} записана, а статус всё ещё planned")
        if status == "planted" and planted is not None and ch(progress) is None \
                and latest - planted >= CHEKHOV_GAP:
            warnings.append(
                f"{pid}: посажено в ch{planted:02d}, прошло {latest - planted} глав — ни прогресса, ни выплаты (Чехов)"
            )
        if final and status != "paid-off":
            errors.append(f"{pid}: книга закончена, а обещание в статусе {status}")

    for w in warnings:
        print("WARN:", w)
    if errors:
        print("FAIL:")
        print("\n".join("  " + e for e in errors))
        return 1
    print(f"OK — {rows} обещаний, нарушений нет" + (" (финальная проверка)" if final else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
