from __future__ import annotations

import asyncio
import sys
from sqlalchemy import text
from app.db.session import AsyncSessionLocal


async def verify() -> int:
    async with AsyncSessionLocal() as db:
        rows = (
            await db.execute(
                text(
                    """
                    SELECT d.code AS domain,
                           COALESCE(SUBSTRING(l.title FROM '^D[0-9]+-S[0-9]+'), 'OTHER') AS section,
                           COUNT(DISTINCT l.id) AS lessons,
                           COUNT(DISTINCT gl.id) AS guided_labs,
                           COUNT(DISTINCT tl.id) AS trouble_labs,
                           COUNT(DISTINCT fc.id) AS flashcards,
                           COUNT(DISTINCT kc.id) AS kcs
                    FROM academy_domains d
                    LEFT JOIN academy_lessons l ON l.domain_id = d.id
                    LEFT JOIN academy_guided_labs gl ON gl.lesson_id = l.id
                    LEFT JOIN academy_troubleshooting_labs tl ON tl.lesson_id = l.id
                    LEFT JOIN academy_flashcards fc ON fc.lesson_id = l.id
                    LEFT JOIN academy_knowledge_checks kc ON kc.lesson_id = l.id
                    GROUP BY d.code, section
                    ORDER BY d.code, section
                    """
                )
            )
        ).all()

    print(f"{'DOMAIN':<10} {'SECTION':<10} {'LESSONS':>7} {'GUIDED':>7} {'TROUBLE':>8} {'CARDS':>7} {'KCS':>7} {'GATE'}")
    print("-" * 70)
    failures = 0
    for r in rows:
        if r.section == "D1-S1":
            ok = r.lessons >= 6 and r.guided_labs >= 2 and r.trouble_labs >= 1 and r.flashcards >= 20
        else:
            ok = (
                r.section != "OTHER"
                and r.lessons >= 12
                and r.guided_labs >= 3
                and r.trouble_labs >= 2
                and r.flashcards >= 30
            )
        if not ok:
            failures += 1
        print(
            f"{r.domain:<10} {r.section:<10} {r.lessons:>7} {r.guided_labs:>7} "
            f"{r.trouble_labs:>8} {r.flashcards:>7} {r.kcs:>7} {'PASS' if ok else 'FAIL'}"
        )
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(verify()))
