"""Generate three draft quizzes per frozen lesson; never regenerate lesson content."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile
from jsonschema import ValidationError

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.content_processing import ResponsesClient, digest, init_readability, read_json, write_json
from pipeline.lesson_quizzes import (
    ROOT, LESSONS, QUIZZES, PROMPT_VERSION, DRAFT_SCHEMA, ASSESSMENT_SCHEMA,
    load_lessons, validate_questions, validate_assessment, validate_pack,
    assemble_assisted,
)


def generate_one(lesson, model, audit_dir, temperature=None):
    directory = audit_dir / lesson["id"]
    directory.mkdir(exist_ok=True)
    saved = directory / "result.json"
    if saved.exists():
        record = read_json(saved)
        validate_pack([lesson], {"format_version": 1, "prompt_version": PROMPT_VERSION,
                                "questions_per_lesson": 3, "lessons": [record]})
        print(f"{lesson['id']}: reused validated quiz result", flush=True)
        return record
    client = ResponsesClient(model, directory, temperature)
    feedback, previous = [], None
    for attempt in range(3):
        payload = {"lesson": lesson, "question_count": 3, "revision_feedback": feedback}
        if previous is not None:
            payload["previous_quiz_draft"] = previous
        previous = client.call(f"quiz-{lesson['id']}-r{attempt}", "quiz_draft", payload, DRAFT_SCHEMA)
        try:
            scores = validate_questions(lesson, previous["questions"])
            assessment = client.call(f"quiz-judge-{lesson['id']}-r{attempt}", "quiz_judge",
                                     {"lesson": lesson, "questions": previous["questions"]}, ASSESSMENT_SCHEMA)
            validate_assessment(assessment, 3)
        except (ValueError, ValidationError) as error:
            feedback = [str(error)]
            continue
        record = {"lesson_id": lesson["id"], "lesson_sha256": digest(lesson),
                  "questions": previous["questions"], "questions_sha256": digest(previous["questions"]),
                  "assessment": assessment, "readability": scores,
                  "generation": {"mode": "api", "models": sorted({c["model"] for c in client.calls}),
                                 "revision_count": attempt, "calls_sha256": digest(client.calls)}}
        record["status"] = "checked"
        record["review"] = {"method": "api", "status": "checked",
                            "scope": "alignment with frozen lesson text; not clinical approval",
                            "lesson_sha256": digest(lesson), "questions_sha256": digest(previous["questions"]),
                            "assessment_sha256": digest(assessment), "reviewed_at": datetime.now(timezone.utc).isoformat(),
                            "models": record["generation"]["models"], "calls_sha256": digest(client.calls),
                            "revision_count": attempt}
        write_json(saved, record)
        return record
    raise ValueError(f"{lesson['id']}: quiz still needs revision: {'; '.join(feedback)}. Lesson was not changed.")


def run(args):
    init_readability()
    lessons = load_lessons(args.lessons)
    if args.out.resolve() == args.lessons.resolve():
        raise ValueError("Quiz output must not overwrite the lesson input")
    if args.validate:
        validate_pack(lessons, read_json(args.out))
        pack = read_json(args.out)
        checked = sum(r.get("status") == "checked" for r in pack["lessons"]) * 3
        print(f"PASS: {len(lessons)} unchanged lessons; {checked}/{len(lessons) * 3} questions checked")
        return
    stamp = datetime.now(timezone.utc)
    if getattr(args, "quiz_drafts", None):
        records = assemble_assisted(lessons, read_json(args.quiz_drafts))
    else:
        audit_dir = args.audit_dir or ROOT / ".venv/quiz-runs" / stamp.strftime("%Y%m%d-%H%M%S")
        audit_dir.mkdir(parents=True, exist_ok=True)
        snapshot = {"prompt_version": PROMPT_VERSION, "model": args.model, "lessons": lessons}
        snapshot_file = audit_dir / "input.json"
        if snapshot_file.exists() and read_json(snapshot_file) != snapshot:
            raise ValueError("Audit directory belongs to different lesson text/model; choose a new directory")
        write_json(snapshot_file, snapshot)
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            records = list(executor.map(lambda l: generate_one(l, args.model, audit_dir, args.temperature), lessons))
    pack = {"format_version": 1, "prompt_version": PROMPT_VERSION, "questions_per_lesson": 3,
            "generated_at": stamp.isoformat(), "clinical_review": "pending", "lessons": records}
    validate_pack(lessons, pack)
    if load_lessons(args.lessons) != lessons:
        raise ValueError("Lesson input changed while generating quizzes; no quiz bundle was replaced")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    # Install only a complete validated bundle; failed API requests leave prior quizzes intact.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.out.parent,
                                     suffix=".tmp", delete=False) as stream:
        json.dump(pack, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
        temporary = Path(stream.name)
    try:
        temporary.replace(args.out)
    finally:
        temporary.unlink(missing_ok=True)
    checked = sum(r.get("status") == "checked" for r in records) * 3
    print(f"Wrote {len(records) * 3} questions ({checked} checked) for {len(records)} unchanged lessons: {args.out}")
    print("Run pipeline/build_psa_library.py to refresh the export, review file and preview.")


def add_arguments(parser):
    parser.add_argument("--lessons", type=Path, default=LESSONS, help="Read-only lesson JSON (authored or exported)")
    parser.add_argument("--out", type=Path, default=QUIZZES, help="Quiz bundle JSON; lesson files are never written")
    parser.add_argument("--validate", action="store_true", help="Check existing quizzes against current lessons, without API calls")
    parser.add_argument("--model", default="gpt-5.4-mini")
    parser.add_argument("--temperature", type=float, default=None)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=3)
    parser.add_argument("--audit-dir", type=Path, help="API evidence directory; reuse it to resume the same input/model")
    parser.add_argument("--quiz-drafts", type=Path, help="Validate locally authored quiz drafts instead of calling the API")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    add_arguments(parser)
    try:
        run(parser.parse_args(argv))
    except Exception as error:
        print(f"ERROR: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
