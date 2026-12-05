"""API-review existing quizzes, repair only failed quiz sets, then mark passing sets checked."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile
import json

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.content_processing import ResponsesClient, digest, init_readability, read_json, write_json
from pipeline.lesson_quizzes import (
    ROOT, LESSONS, QUIZZES, PROMPT_VERSION, DRAFT_SCHEMA, ASSESSMENT_SCHEMA,
    load_lessons, validate_questions, validate_assessment, validate_pack,
    record_assistant_review,
)


def review_one(lesson, original, model, directory):
    directory.mkdir(parents=True, exist_ok=True)
    result_file = directory / "result.json"
    if result_file.exists():
        saved = read_json(result_file)
        if saved["input_questions_sha256"] != digest(original["questions"]):
            raise ValueError(f"{lesson['id']}: cached review is for different input quizzes")
        record = saved["record"]
        validate_pack([lesson], {"format_version": 1, "prompt_version": PROMPT_VERSION,
                                "questions_per_lesson": 3, "lessons": [record]})
        print(f"{lesson['id']}: reused checked review", flush=True)
        return record
    client = ResponsesClient(model, directory)
    questions = copy.deepcopy(original["questions"])
    feedback = []
    for revision in range(3):
        if revision:
            questions = client.call(f"quiz-repair-{lesson['id']}-r{revision}", "quiz_draft",
                {"lesson": lesson, "question_count": 3, "previous_quiz_draft": {"questions": questions},
                 "revision_feedback": feedback}, DRAFT_SCHEMA)["questions"]
        try:
            scores = validate_questions(lesson, questions)
        except ValueError as error:
            feedback = [str(error)]
            continue
        assessment = client.call(f"quiz-review-{lesson['id']}-r{revision}", "quiz_judge",
                                 {"lesson": lesson, "questions": questions}, ASSESSMENT_SCHEMA)
        try:
            validate_assessment(assessment, len(questions))
        except ValueError as error:
            feedback = [str(error)]
            print(f"{lesson['id']}: revising quiz only ({revision + 1}/3)", flush=True)
            continue
        record = copy.deepcopy(original)
        record.update(questions=questions, questions_sha256=digest(questions), assessment=assessment,
                      readability=scores, status="checked")
        record["review"] = {"method": "api", "status": "checked",
                            "scope": "alignment with frozen lesson text; not clinical approval",
                            "lesson_sha256": digest(lesson), "questions_sha256": digest(questions),
                            "assessment_sha256": digest(assessment),
                            "reviewed_at": datetime.now(timezone.utc).isoformat(),
                            "models": sorted({c["model"] for c in client.calls}),
                            "calls_sha256": digest(client.calls), "revision_count": revision,
                            "input_questions_sha256": digest(original["questions"])}
        write_json(result_file, {"input_questions_sha256": digest(original["questions"]), "record": record})
        return record
    raise ValueError(f"{lesson['id']}: review did not pass after quiz repairs: {'; '.join(feedback)}")


def run(args):
    init_readability()
    lessons, original = load_lessons(args.lessons), read_json(args.quizzes)
    validate_pack(lessons, original)
    if getattr(args, "record_assistant_review", False):
        output = copy.deepcopy(original)
        output.update(lessons=[record_assistant_review(r) for r in original["lessons"]],
                      review_status="checked", reviewed_at=datetime.now(timezone.utc).isoformat())
        install_review(args, lessons, original, output)
        print(f"CHECKED: {len(lessons) * 3} quizzes; in-conversation assistant review recorded. No API calls.")
        return
    audit = args.audit_dir or ROOT / ".venv/quiz-reviews" / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    audit.mkdir(parents=True, exist_ok=True)
    snapshot = {"model": args.model, "lessons": lessons, "quiz_bundle_sha256": digest(original)}
    input_file = audit / "input.json"
    if input_file.exists() and read_json(input_file) != snapshot:
        raise ValueError("Audit directory belongs to a different input/model; use a new directory")
    write_json(input_file, snapshot)
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        records = list(executor.map(lambda pair: review_one(pair[0], pair[1], args.model, audit / pair[0]["id"]),
                                    zip(lessons, original["lessons"], strict=True)))
    output = copy.deepcopy(original)
    output.update(lessons=records, review_status="checked", reviewed_at=datetime.now(timezone.utc).isoformat())
    install_review(args, lessons, original, output)
    print(f"CHECKED: {len(records) * 3} quizzes; lesson text and status unchanged. API evidence: {audit}")


def install_review(args, lessons, original, output):
    validate_pack(lessons, output)
    if load_lessons(args.lessons) != lessons or read_json(args.quizzes) != original:
        raise ValueError("Lesson or quiz input changed during review; no files replaced")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.quizzes.parent,
                                     suffix=".tmp", delete=False) as stream:
        json.dump(output, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
        temporary = Path(stream.name)
    try:
        temporary.replace(args.quizzes)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lessons", type=Path, default=LESSONS)
    parser.add_argument("--quizzes", type=Path, default=QUIZZES)
    parser.add_argument("--model", default="gpt-5.4-mini")
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=3)
    parser.add_argument("--audit-dir", type=Path)
    parser.add_argument("--record-assistant-review", action="store_true",
                        help="Record an in-conversation content review explicitly accepted by the user; does not call the API")
    try:
        run(parser.parse_args())
    except Exception as error:
        print(f"ERROR: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
