#!/usr/bin/env python3
"""Детерминированная проверка улик против bible/artifacts.md.

Использование: python3 tools/artifact_check.py chapters/ch04.md

Конвенции:
- artifacts.md: карточка "## Axx — название" со строкой "появляется в: chNN".
- Frontmatter главы: "улики: [A01, A02]".
Проверки: (1) ссылка на несуществующую улику; (2) улика использована раньше главы
появления. Выход: exit 1 при нарушении.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "bible" / "artifacts.md"


def parse_artifacts():
    appears = {}
    for section in re.split(r"^## ", ARTIFACTS.read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]:
        m_id = re.match(r"(A\d+)", section)
        m_ch = re.search(r"появляется в:\s*ch(\d+)", section)
        if m_id and m_ch:
            appears[m_id.group(1)] = int(m_ch.group(1))
    return appears


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = Path(sys.argv[1])
    if not path.is_absolute():
        path = ROOT / path
    num_m = re.search(r"ch(\d+)", path.name)
    num = int(num_m.group(1)) if num_m else None

    text = path.read_text(encoding="utf-8")
    fm = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    used = []
    if fm:
        m = re.search(r"^улики:\s*\[(.*?)\]", fm.group(1), re.MULTILINE)
        if m:
            used = re.findall(r"A\d+", m.group(1))

    appears = parse_artifacts()
    errors = []
    for aid in used:
        if aid not in appears:
            errors.append(f"{path.name}: ссылка на несуществующую улику {aid}")
        elif num is not None and appears[aid] > num:
            errors.append(
                f"{path.name}: улика {aid} используется, но появляется только в ch{appears[aid]:02d}"
            )
    if errors:
        print("FAIL:")
        print("\n".join("  " + e for e in errors))
        return 1
    print(f"OK — улики главы сходятся ({len(used)} шт.)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
