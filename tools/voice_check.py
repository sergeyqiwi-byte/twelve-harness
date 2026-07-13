#!/usr/bin/env python3
"""Количественный отпечаток голосов по диалоговой выгрузке главы.

Использование: python3 tools/voice_check.py ch03      (читает chapters/dialogue/ch03.json)
               python3 tools/voice_check.py --all     (сводно по всем выгрузкам)

Идея — voice_fingerprint.py из autonovel, перенесённая на уровень персонажей:
паспорт голоса утверждает, ЧТО должно быть правдой; скрипт меряет, ТАК ли это.

Конвенции:
- chapters/dialogue/chNN.json: {"Имя": ["реплика", ...], ...} (ведёт Ирина Штерн).
- Паспорт bible/voices/<имя-в-нижнем-регистре>.md; из него берутся:
  секция «## Тики» (фразы в «ёлочках») и «## Запреты» (фразы в «ёлочках»).
Метрики: средняя длина реплики (слов), доля коротких фраз (≤6 слов), частота тиков,
нарушения запретов, парная похожесть распределений длин (грубый флаг «голоса слиплись»).
Выход: exit 1 — нарушен запрет; предупреждения не валят проверку.
"""
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOICES = ROOT / "bible" / "voices"
SIMILARITY_GAP = 1.5  # |Δ средней длины| меньше этого и доли коротких близки → warning


def passport_phrases(name: str, section: str) -> list:
    for cand in VOICES.glob("*.md"):
        if cand.stem.lower() in (name.lower(), name.lower().replace(" ", "-")):
            text = cand.read_text(encoding="utf-8")
            m = re.search(rf"## {section}.*?(?=\n## |\Z)", text, re.DOTALL)
            if m:
                return re.findall(r"«(.+?)»", m.group(0))
    return []


def metrics(lines: list) -> dict:
    lens = [len(re.findall(r"\w+", l)) for l in lines]
    return {
        "реплик": len(lines),
        "средняя длина": round(statistics.mean(lens), 1) if lens else 0,
        "доля коротких": round(sum(1 for x in lens if x <= 6) / len(lens), 2) if lens else 0,
    }


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    arg = sys.argv[1]
    files = sorted((ROOT / "chapters" / "dialogue").glob("ch*.json")) if arg == "--all" \
        else [ROOT / "chapters" / "dialogue" / f"{arg}.json"]

    speakers = {}
    for f in files:
        for name, lines in json.loads(f.read_text(encoding="utf-8")).items():
            speakers.setdefault(name, []).extend(lines)

    errors, warnings = [], []
    report = {}
    for name, lines in speakers.items():
        m = metrics(lines)
        tics = passport_phrases(name, "Тики")
        bans = passport_phrases(name, "Запреты")
        text = " ".join(lines).lower()
        m["тики (вхождений)"] = sum(text.count(t.lower()) for t in tics) if tics else "—"
        for b in bans:
            if b.lower() in text:
                errors.append(f"{name}: нарушен запрет «{b}»")
        report[name] = m

    names = list(report)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ra, rb = report[a], report[b]
            if min(ra["реплик"], rb["реплик"]) >= 5 and \
               abs(ra["средняя длина"] - rb["средняя длина"]) < SIMILARITY_GAP and \
               abs(ra["доля коротких"] - rb["доля коротких"]) < 0.15:
                warnings.append(f"голоса похожи по метрикам: {a} ↔ {b} — передать Шталь")

    for name, m in sorted(report.items()):
        print(f"{name}: " + ", ".join(f"{k}={v}" for k, v in m.items()))
    for w in warnings:
        print("WARN:", w)
    if errors:
        print("FAIL:")
        print("\n".join("  " + e for e in errors))
        return 1
    print("OK — запреты не нарушены")
    return 0


if __name__ == "__main__":
    sys.exit(main())
