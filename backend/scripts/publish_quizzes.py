"""Publish an export's quiz questions on lessons that are already published.

    python backend/scripts/publish_quizzes.py data/psa/chapter/psa-content.json [--dry-run]

Quiz questions do not need Rubric B review (team decision, 2026-12-10), so they can be added
to a live lesson without making a new version. Lesson text is never changed: the run stops if
any lesson in the file differs from its published version. Only questions marked `checked`
go live; `draft` ones are stored but stay hidden. Lessons without questions in the file are
left alone. Everything happens in one transaction, and each change is added to the publish log.

Setting (environment or .env): SUPABASE_DB_URL.
"""
from __future__ import annotations

import argparse
import getpass
import json
import sys
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from contract import find_upwards, validate_export
from import_content import content_hash, load_settings
from publish import DEFAULT_LOG, PublishError, open_connection, write_log


def stored_quizzes(conn, lesson_id: str, version: int) -> list[dict]:
    rows = conn.execute("select id, question, options, answer, feedback from quiz_items "
                        "where lesson_id = %s and lesson_version = %s", (lesson_id, version)).fetchall()
    return [dict(zip(("id", "question", "options", "answer", "feedback"), r)) for r in rows]


def publish_quizzes(conn, data: dict) -> list[dict]:
    """Replace the quiz questions of each published lesson. Caller owns the outer transaction."""
    by_lesson: dict[str, list[dict]] = {}
    for q in data["quizzes"]:
        by_lesson.setdefault(q["lesson_id"], []).append(q)
    sources = {s["id"]: s for s in data["sources"]}

    results = []
    with conn.transaction():
        for lesson in data["lessons"]:
            lid, quizzes = lesson["id"], by_lesson.get(lesson["id"], [])
            if not quizzes:
                continue
            rows = conn.execute("select version, status::text, content_hash from lessons where id = %s "
                                "order by version desc for update", (lid,)).fetchall()
            if not rows or rows[0][1] != "published":
                raise PublishError(f"{lid}: its latest version is not published")
            version, _, stored_hash = rows[0]
            # Same text, takeaways and images as what patients see: only the quiz may differ.
            if content_hash(lesson, stored_quizzes(conn, lid, version)) != stored_hash:
                raise PublishError(f"{lid}: the lesson in the file differs from the published v{version}; "
                                   "import and review it instead")
            for sid in sorted({q["source_id"] for q in quizzes}):
                s = sources[sid]
                conn.execute(
                    "insert into sources (id, title, type, provided_by, file_hash) values (%s,%s,%s,%s,%s) "
                    "on conflict (id) do update set title = excluded.title, type = excluded.type, "
                    "provided_by = excluded.provided_by, file_hash = excluded.file_hash",
                    (sid, s["title"], s["type"], s["provided_by"], s["file_hash"]))
            conn.execute("delete from quiz_items where lesson_id = %s and lesson_version = %s", (lid, version))
            for q in quizzes:
                conn.execute(
                    "insert into quiz_items (id, lesson_id, lesson_version, question, options, answer, "
                    "feedback, source_id, source_page, source_quote, status) "
                    "values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (q["id"], lid, version, q["question"], Jsonb(q["options"]), q["answer"], q["feedback"],
                     q["source_id"], q["source_page"], q["source_quote"],
                     "published" if q["status"] == "checked" else "draft"))
            # Keep the hash in step, so the next import skips this lesson instead of making v+1.
            conn.execute("update lessons set content_hash = %s, updated_at = now() where id = %s and version = %s",
                         (content_hash(lesson, quizzes), lid, version))
            live = sum(q["status"] == "checked" for q in quizzes)
            results.append({"action": "publish_quizzes", "lesson_id": lid, "version": version,
                            "quiz_items_published": live, "quiz_items_hidden": len(quizzes) - live})
    if not results:
        raise PublishError("the file has no quiz questions")
    return results


def main(argv: list[str] | None = None, log_path: Path = DEFAULT_LOG) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("export", type=Path, help="export JSON")
    ap.add_argument("--dry-run", action="store_true", help="run the real SQL, then roll back")
    args = ap.parse_args(argv)
    here = Path(__file__).resolve().parent

    try:
        data = json.loads(args.export.read_text(encoding="utf-8"))
        schema = json.loads(find_upwards(here, "schema/content.schema.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, AttributeError) as e:
        print(f"ERROR: cannot read the export or its schema: {e}", file=sys.stderr)
        return 1
    if errors := validate_export(data, schema):
        print(f"ERROR: file rejected ({len(errors)} problems)", *errors, sep="\n  - ", file=sys.stderr)
        return 1
    url = load_settings(here).get("SUPABASE_DB_URL")
    if not url:
        print("ERROR: missing settings (environment or .env): SUPABASE_DB_URL", file=sys.stderr)
        return 2
    try:
        with open_connection(url) as conn:
            with conn.transaction(force_rollback=args.dry_run):
                results = publish_quizzes(conn, data)
    except PublishError as e:
        print(f"ERROR: {e}; nothing changed", file=sys.stderr)
        return 1
    except psycopg.Error as e:
        print(f"ERROR: database error, nothing changed: {type(e).__name__}: {str(e).splitlines()[0][:300]}",
              file=sys.stderr)
        return 1
    if not args.dry_run:
        write_log(log_path, results, getpass.getuser())

    for r in results:
        hidden = f", {r['quiz_items_hidden']} draft kept hidden" if r["quiz_items_hidden"] else ""
        print(f"{r['lesson_id']} v{r['version']}: {r['quiz_items_published']} published{hidden}")
    print(f"total: {sum(r['quiz_items_published'] for r in results)} questions published on {len(results)} lessons, "
          f"{sum(r['quiz_items_hidden'] for r in results)} kept hidden")
    print("dry run: nothing changed" if args.dry_run else f"done, logged to {log_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
