#!/usr/bin/env python3
"""Детерминированный анти-слоп-скан главы против bible/style/anti-slop.md
и меряемой части bible/style/anti-patterns.md.

Использование: python3 tools/slop_check.py chapters/drafts/ch01.md
Выход: exit 1 — уровень 1, скопление уровня 2 или превышение структурных
порогов (анти-паттерны №2, 3, 6, 7, 10); exit 0 — чисто.

Конвенция парсинга anti-slop.md: в секциях «## Уровень 1» и «## Уровень 2»
берутся фразы в «ёлочках» из строк, начинающихся с "- ". Пометки в скобках
после кавычек игнорируются. Совпадение — без учёта регистра; для однословных
запретов уровня 2 ловятся словоформы по основе (казал- → казалось/казалась).

Структурные пороги (на главу): триады подряд-коротких предложений ≤2;
отрицательные утверждения «Он не …» в начале предложения ≤1; «***»/«---»-брейки
≤2; «не X, а Y» ≤1; 4+ абзацев близкой длины подряд = нарушение.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLOP_FILE = ROOT / "bible" / "style" / "anti-slop.md"
CLUSTER_LIMIT = 3  # уровень 2: 3+ в одном абзаце


def parse_lists(text: str):
    tiers = {1: [], 2: []}
    current = None
    for line in text.splitlines():
        if line.startswith("## Уровень 1"):
            current = 1
        elif line.startswith("## Уровень 2"):
            current = 2
        elif line.startswith("## "):
            current = None
        elif current and line.strip().startswith("- "):
            m = re.search(r"«(.+?)»", line)
            if m:
                tiers[current].append(m.group(1).lower())
    return tiers


def stem(phrase: str) -> str:
    """Однословную фразу превращаем в основу для ловли словоформ."""
    if " " in phrase:
        return re.escape(phrase)
    return re.escape(phrase[: max(4, len(phrase) - 2)]) + r"\w*"


def sentences(par: str) -> list:
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+", par) if s.strip()]


def structural(text: str) -> list:
    """Меряемые анти-паттерны (№2, 3, 6, 7, 10 из anti-patterns.md)."""
    problems = []
    body = re.sub(r"^---\n.*?\n---", "", text, flags=re.DOTALL)  # без frontmatter
    paras = [p for p in re.split(r"\n\s*\n", body) if p.strip() and not p.strip().startswith("#")]

    # №6: секционные брейки
    breaks = len(re.findall(r"^\s*(\*\s*\*\s*\*|---+)\s*$", body, re.MULTILINE))
    if breaks > 2:
        problems.append(f"№6: секционных брейков {breaks} (лимит 2) — писать переходы")

    # №10: «не X, а Y»
    antithesis = re.findall(r"[Нн]е\s+[^,.!?]{1,40},\s+а\s+", body)
    if len(antithesis) > 1:
        problems.append(f"№10: конструкция «не X, а Y» встречается {len(antithesis)} раз (лимит 1)")

    # №3: отрицательные утверждения в начале предложения
    negations = re.findall(r"(?:^|[.!?…]\s+)(?:Он|Она|Они)\s+не\s+\w+", body)
    if len(negations) > 1:
        problems.append(f"№3: отрицательных утверждений «Он не …» {len(negations)} (лимит 1)")

    # №2: триады — 3+ подряд предложений ≤4 слов
    triads = 0
    for par in paras:
        run = 0
        for s in sentences(par):
            run = run + 1 if len(re.findall(r"\w+", s)) <= 4 else 0
            if run == 3:
                triads += 1
    if triads > 2:
        problems.append(f"№2: триад коротких фрагментов {triads} (лимит 2)")

    # №7: 4+ абзацев близкой длины подряд (по числу предложений, 3–7)
    run = 1
    prev = None
    for par in paras:
        n = len(sentences(par))
        run = run + 1 if (prev is not None and 3 <= n <= 7 and abs(n - prev) <= 1) else 1
        if run >= 4:
            problems.append("№7: 4+ абзацев-близнецов подряд — варьировать длину")
            break
        prev = n
    return problems


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    chapter_path = Path(sys.argv[1])
    if not chapter_path.is_absolute():
        chapter_path = ROOT / chapter_path
    text = chapter_path.read_text(encoding="utf-8")
    tiers = parse_lists(SLOP_FILE.read_text(encoding="utf-8"))
    failures, warnings = [], []

    lines = text.splitlines()
    for phrase in tiers[1]:
        pat = re.compile(stem(phrase), re.IGNORECASE)
        for i, line in enumerate(lines, 1):
            if pat.search(line):
                failures.append(f"  строка {i}: «{phrase}» → {line.strip()[:80]}")

    for p_index, para in enumerate(re.split(r"\n\s*\n", text), 1):
        hits = []
        for phrase in tiers[2]:
            hits += [phrase] * len(re.findall(stem(phrase), para, re.IGNORECASE))
        if len(hits) >= CLUSTER_LIMIT:
            warnings.append(
                f"  абзац {p_index}: скопление уровня 2 ({', '.join(hits)}) → {para.strip()[:80]}"
            )

    structural_problems = structural(text)

    if failures:
        print(f"FAIL — уровень 1, переписать предложения ({len(failures)}):")
        print("\n".join(failures))
    if warnings:
        print(f"FAIL — уровень 2, скопления ({len(warnings)}):")
        print("\n".join(warnings))
    if structural_problems:
        print(f"FAIL — структурные анти-паттерны ({len(structural_problems)}):")
        print("\n".join("  " + p for p in structural_problems))
    if not failures and not warnings and not structural_problems:
        print("OK — слоп не найден")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
