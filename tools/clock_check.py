#!/usr/bin/env python3
"""Детерминированная сверка дней глав против outline/CLOCK.md.

Использование: python3 tools/clock_check.py chapters/ch01.md [chapters/ch02.md ...]
               python3 tools/clock_check.py --all

Конвенции:
- Глава начинается с YAML-frontmatter между строками "---", содержащего "день: N".
- outline/CLOCK.md содержит строки таблицы или списка вида "День N — ..." (или "| N | ...").
- Упоминания «день N» / «День N» в тексте главы не могут называть день > дня главы
  (будущее герои знать не могут) и день, которого нет в CLOCK.
Выход: exit 1 при любом несоответствии.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLOCK = ROOT / "outline" / "CLOCK.md"


def clock_days() -> set:
    days = set()
    if not CLOCK.exists():
        return days
    text = CLOCK.read_text(encoding="utf-8")
    for m in re.finditer(r"(?:День|день)\s+(\d+)", text):
        days.add(int(m.group(1)))
    for m in re.finditer(r"^\|\s*(\d+)\s*\|", text, re.MULTILINE):
        days.add(int(m.group(1)))
    return days


def frontmatter_day(text: str):
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return None
    d = re.search(r"^день:\s*(\d+)", m.group(1), re.MULTILINE)
    return int(d.group(1)) if d else None


def check(path: Path, days: set) -> list:
    errors = []
    text = path.read_text(encoding="utf-8")
    day = frontmatter_day(text)
    if day is None:
        return [f"{path.name}: нет frontmatter «день: N»"]
    if days and day not in days:
        errors.append(f"{path.name}: день {day} отсутствует в CLOCK.md")
    body = re.sub(r"^---\n.*?\n---", "", text, flags=re.DOTALL)
    for m in re.finditer(r"[Дд]ень\s+(\d+)", body):
        mentioned = int(m.group(1))
        if mentioned > day:
            errors.append(
                f"{path.name}: упомянут день {mentioned} из будущего (глава — день {day})"
            )
        elif days and mentioned not in days:
            errors.append(f"{path.name}: упомянут день {mentioned}, которого нет в CLOCK.md")
    return errors


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    if args == ["--all"]:
        paths = sorted((ROOT / "chapters").glob("ch*.md"))
    else:
        paths = [ROOT / a if not Path(a).is_absolute() else Path(a) for a in args]
    days = clock_days()
    if not days:
        print(f"ВНИМАНИЕ: {CLOCK} не найден или пуст — проверяется только внутренняя логика глав")
    all_errors = []
    for p in paths:
        all_errors += check(p, days)
    if all_errors:
        print("FAIL:")
        print("\n".join("  " + e for e in all_errors))
        return 1
    print(f"OK — {len(paths)} глав(ы) сходятся с CLOCK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
