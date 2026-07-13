#!/usr/bin/env python3
"""Детерминированная проверка каста главы против bible/characters.md.

Использование: python3 tools/cast_check.py chapters/ch03.md

Конвенции:
- Frontmatter главы содержит список "персонажи:" (YAML-список имён).
- bible/characters.md: карточка входа = заголовок "## Имя" (алиасы — в строке
  "алиасы:" под заголовком, через запятую).
- Статус "статус: мёртв (chNN)" в карточке — персонаж не может значиться в
  "персонажи:" глав позже chNN (флешбеки оформляются в "упоминания:", не проверяются).
Проверки: (1) каждый персонаж главы имеет карточку; (2) новых именованных
(не встречавшихся в предыдущих главах) не больше 2; (3) мёртвые не ходят.
Выход: exit 1 при нарушении.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHARACTERS = ROOT / "bible" / "characters.md"
MAX_NEW = 2


def frontmatter_list(text: str, key: str) -> list:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return []
    fm = m.group(1)
    block = re.search(rf"^{key}:\s*\n((?:\s+-\s+.+\n?)+)", fm, re.MULTILINE)
    if block:
        return [re.sub(r"^\s+-\s+", "", l).strip() for l in block.group(1).splitlines() if l.strip()]
    inline = re.search(rf"^{key}:\s*\[(.+)\]", fm, re.MULTILINE)
    if inline:
        return [x.strip() for x in inline.group(1).split(",")]
    return []


def load_cards():
    cards, dead = {}, {}
    if not CHARACTERS.exists():
        return cards, dead
    text = CHARACTERS.read_text(encoding="utf-8")
    for section in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        # заголовок карточки: "Имя — описание" (описание опционально)
        name = section.splitlines()[0].split(" — ")[0].strip()
        names = {name}
        al = re.search(r"алиасы:\s*(.+)", section)
        if al:
            names |= {a.strip() for a in al.group(1).split(",")}
        for n in names:
            cards[n] = name
        d = re.search(r"статус:\s*мёртв\s*\(ch(\d+)\)", section)
        if d:
            dead[name] = int(d.group(1))
    return cards, dead


def chapter_num(path: Path):
    m = re.search(r"ch(\d+)", path.name)
    return int(m.group(1)) if m else None


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = Path(sys.argv[1])
    if not path.is_absolute():
        path = ROOT / path
    num = chapter_num(path)
    cast = frontmatter_list(path.read_text(encoding="utf-8"), "персонажи")
    if not cast:
        print(f"FAIL: {path.name} — нет frontmatter-списка «персонажи:»")
        return 1
    cards, dead = load_cards()

    seen_before = set()
    for prev in sorted((ROOT / "chapters").glob("ch*.md")):
        pnum = chapter_num(prev)
        if num is not None and pnum is not None and pnum < num:
            seen_before |= {cards.get(n, n) for n in
                            frontmatter_list(prev.read_text(encoding="utf-8"), "персонажи")}

    errors = []
    canonical = []
    for name in cast:
        if name not in cards:
            errors.append(f"«{name}» без карточки входа в bible/characters.md — заблокирован")
        else:
            canonical.append(cards[name])
    new = [n for n in dict.fromkeys(canonical) if n not in seen_before]
    if len(new) > MAX_NEW:
        errors.append(f"новых именованных персонажей {len(new)} (лимит {MAX_NEW}): {', '.join(new)}")
    for n in dict.fromkeys(canonical):
        if n in dead and num is not None and num > dead[n]:
            errors.append(f"«{n}» мёртв с ch{dead[n]:02d}, но значится в персонажах ch{num:02d}")

    if errors:
        print("FAIL:")
        print("\n".join("  " + e for e in errors))
        return 1
    print(f"OK — каст ch{num}: {len(canonical)} персонажей, новых {len(new)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
