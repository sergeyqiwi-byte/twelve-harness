#!/usr/bin/env python3
"""Детерминированная проверка знаний против outline/KNOWLEDGE.md.

Использование: python3 tools/knowledge_check.py chapters/ch05.md
               python3 tools/knowledge_check.py --all

Конвенции:
- KNOWLEDGE.md: строки таблицы "| Fxx | носитель | факт | N | ... |";
  секция «Факты ответа»: "- раскрытие: глава N" и "- id ответа: F01, F02".
- Frontmatter главы: "факты: [F01, F03]" — какие факты глава использует.
Проверки:
  1) факт, использованный в главе N, известен носителю не позже N (узнал в ≤ N);
  2) ссылка на несуществующий id = FAIL;
  3) --all: все id ответа выданы «читателю» ДО главы раскрытия (fair play).
Выход: exit 1 при любом нарушении.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE = ROOT / "outline" / "KNOWLEDGE.md"


def parse_knowledge():
    facts = {}  # id -> list of (носитель, узнал_в)
    reveal_chapter, answer_ids = None, []
    text = KNOWLEDGE.read_text(encoding="utf-8")
    for line in text.splitlines():
        m = re.match(r"\|\s*(F\d+)\s*\|\s*([^|]+?)\s*\|[^|]*\|\s*(\d+)\s*\|", line)
        if m:
            facts.setdefault(m.group(1), []).append((m.group(2).lower(), int(m.group(3))))
    m = re.search(r"раскрытие:\s*глава\s*(\d+)", text)
    if m:
        reveal_chapter = int(m.group(1))
    m = re.search(r"id ответа:\s*(.+)", text)
    if m:
        answer_ids = re.findall(r"F\d+", m.group(1))
    return facts, reveal_chapter, answer_ids


def chapter_facts(path: Path):
    text = path.read_text(encoding="utf-8")
    fm = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not fm:
        return []
    m = re.search(r"^факты:\s*\[(.*?)\]", fm.group(1), re.MULTILINE)
    return re.findall(r"F\d+", m.group(1)) if m else []


def chapter_num(path: Path):
    m = re.search(r"ch(\d+)", path.name)
    return int(m.group(1)) if m else None


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    facts, reveal, answer_ids = parse_knowledge()
    errors = []

    paths = sorted((ROOT / "chapters").glob("ch*.md")) if args == ["--all"] \
        else [ROOT / a if not Path(a).is_absolute() else Path(a) for a in args]

    for p in paths:
        num = chapter_num(p)
        for fid in chapter_facts(p):
            if fid not in facts:
                errors.append(f"{p.name}: ссылка на несуществующий факт {fid}")
            elif num is not None:
                earliest = min(ch for _, ch in facts[fid])
                if earliest > num:
                    errors.append(
                        f"{p.name}: использует {fid}, который узнают только в ch{earliest:02d} (факт из будущего)"
                    )

    if args == ["--all"] and reveal and answer_ids:
        for fid in answer_ids:
            reader = [ch for holder, ch in facts.get(fid, []) if holder == "читатель"]
            if not reader:
                errors.append(f"fair play: факт ответа {fid} вообще не выдан читателю")
            elif min(reader) >= reveal:
                errors.append(
                    f"fair play: факт ответа {fid} выдан читателю в ch{min(reader):02d}, "
                    f"не раньше главы раскрытия ({reveal})"
                )

    if errors:
        print("FAIL:")
        print("\n".join("  " + e for e in errors))
        return 1
    print(f"OK — знания сходятся ({len(paths)} глав, {len(facts)} фактов)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
