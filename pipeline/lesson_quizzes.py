"""Generate and validate quizzes against frozen lesson text, without editing lessons."""
from __future__ import annotations

import copy
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator

from pipeline.content_processing import (
    ROOT, STRING, INT, BOOL, obj, arr, digest, normalized, readability,
    literal_numbers_ok,
)

LESSONS = ROOT / "data/psa/assisted-input/all-topics.json"
QUIZZES = ROOT / "data/psa/assisted-input/lesson-quizzes.json"
PROMPT_VERSION = "psa-quiz-from-frozen-lesson-v1"
QUESTION_SCHEMA = obj(question=STRING, options=arr(STRING), answer=INT,
                      feedback=STRING, lesson_page=INT, lesson_quote=STRING)
QUESTION_SCHEMA["properties"]["options"].update(minItems=2, maxItems=4)
for key in ("question", "feedback", "lesson_quote"):
    QUESTION_SCHEMA["properties"][key] = {"type": "string", "minLength": 1}
QUESTION_SCHEMA["properties"]["lesson_page"] = {"type": "integer", "minimum": 1}
QUESTION_SCHEMA["properties"]["answer"] = {"type": "integer", "minimum": 0, "maximum": 3}
DRAFT_SCHEMA = obj(questions=arr(QUESTION_SCHEMA))
ASSESSMENT_SCHEMA = obj(
    questions=arr(obj(number=INT, answer_supported=BOOL, feedback_supported=BOOL,
                      one_correct_answer=BOOL, within_lesson=BOOL, reason=STRING)),
    flags=arr(STRING),
)


def freeze_lesson(lesson):
    """Normalize authored/export shapes; only text available to the learner is sent."""
    pages = [{"order": i, "body": p} if isinstance(p, str) else copy.deepcopy(p)
             for i, p in enumerate(lesson["pages"], 1)]
    if not pages or [p["order"] for p in pages] != list(range(1, len(pages) + 1)):
        raise ValueError(f"{lesson['id']}: lesson pages must be nonempty and in order")
    if any(not isinstance(p["body"], str) or not p["body"].strip() for p in pages):
        raise ValueError(f"{lesson['id']}: empty lesson page")
    if not re.fullmatch(r"[a-z0-9-]+", lesson["id"]):
        raise ValueError("Invalid lesson ID")
    return {"id": lesson["id"], "title": lesson["title"], "pages": pages,
            "key_takeaways": copy.deepcopy(lesson["key_takeaways"])}


def load_lessons(path):
    lessons = [freeze_lesson(l) for l in json.loads(Path(path).read_text(encoding="utf-8"))["lessons"]]
    if not lessons or len({l["id"] for l in lessons}) != len(lessons):
        raise ValueError("Lesson input must contain unique, nonempty lesson IDs")
    return lessons


def validate_questions(lesson, questions, count=3):
    Draft202012Validator(DRAFT_SCHEMA).validate({"questions": questions})
    if len(questions) != count:
        raise ValueError(f"{lesson['id']}: expected {count} quiz questions")
    pages = {p["order"]: p["body"] for p in lesson["pages"]}
    seen = set()
    for number, q in enumerate(questions, 1):
        label = f"{lesson['id']}-q{number}"
        question = normalized(q["question"]).casefold()
        if not question or question in seen or len(q["question"].split()) > 25:
            raise ValueError(f"{label}: question must be unique and contain 1–25 words")
        seen.add(question)
        options = [normalized(s).casefold() for s in q["options"]]
        if not all(options) or len(set(options)) != len(options):
            raise ValueError(f"{label}: options must be nonempty and distinct")
        if q["answer"] >= len(options):
            raise ValueError(f"{label}: answer is outside the options")
        quote = normalized(q["lesson_quote"])
        if not quote or quote not in normalized(pages.get(q["lesson_page"], "")):
            raise ValueError(f"{label}: quote is absent from the cited lesson page")
        supported_text = " ".join([q["question"], q["options"][q["answer"]], q["feedback"]])
        if not literal_numbers_ok(supported_text, quote):
            raise ValueError(f"{label}: a number is not in the quoted lesson text")
    quiz_units = [{"id": f"{lesson['id']}-q{i}", **q} for i, q in enumerate(questions, 1)]
    scores = [s for s in readability({"pages": [], "key_takeaways": []}, quiz_units)
              if s["unit"] != "takeaways"]
    if any(s["fk_grade"] > 8 for s in scores):
        raise ValueError(f"{lesson['id']}: quiz reading grade above 8; revise quizzes only")
    return scores


def validate_assessment(assessment, count):
    Draft202012Validator(ASSESSMENT_SCHEMA).validate(assessment)
    if sorted(q["number"] for q in assessment["questions"]) != list(range(1, count + 1)):
        raise ValueError("Assessment must cover each quiz exactly once")
    problems = list(assessment["flags"])
    for q in assessment["questions"]:
        if not all(q[k] for k in ("answer_supported", "feedback_supported", "one_correct_answer", "within_lesson")):
            problems.append(f"Question {q['number']}: {q['reason']}")
    if problems:
        raise ValueError("; ".join(problems))


def review_status(record):
    """Bind a recorded API or in-conversation review to this exact quiz and lesson."""
    review = record.get("review")
    if review is None:
        if record.get("status", "draft") != "draft":
            raise ValueError("Checked quizzes require recorded review evidence")
        return "draft"
    if review.get("method") not in ("api", "assistant") or review.get("status") != "checked":
        raise ValueError("Invalid quiz review method/status")
    for key, expected in (("lesson_sha256", record["lesson_sha256"]),
                          ("questions_sha256", digest(record["questions"])),
                          ("assessment_sha256", digest(record["assessment"]))):
        if review.get(key) != expected:
            raise ValueError("Quiz review evidence no longer matches the lesson/questions/assessment")
    if not review.get("reviewed_at"):
        raise ValueError("Quiz review is missing a review time")
    if review["method"] == "api":
        if not review.get("models") or not re.fullmatch(r"[a-f0-9]{64}", review.get("calls_sha256", "")):
            raise ValueError("Quiz review is missing API provenance")
        validate_assessment(record["assessment"], len(record["questions"]))
    else:
        if not review.get("reviewer") or not review.get("basis") or record["assessment"] is not None:
            raise ValueError("Assistant review must name its reviewer/basis without claiming an API assessment")
    if record.get("status") != "checked":
        raise ValueError("A passed quiz review must have checked status")
    return "checked"


def record_assistant_review(record):
    """Record an explicitly requested review already completed in the conversation."""
    reviewed = copy.deepcopy(record)
    reviewed.update(status="checked", assessment=None)
    reviewed["review"] = {
        "method": "assistant", "status": "checked", "reviewer": "Codex (in-conversation content review)",
        "basis": "Reviewed against the supplied lesson text in the conversation; user explicitly accepted this review and waived a separate API assessment.",
        "scope": "lesson/quiz content alignment; not independent API verification or clinical approval",
        "lesson_sha256": record["lesson_sha256"], "questions_sha256": digest(record["questions"]),
        "assessment_sha256": digest(None), "reviewed_at": datetime.now(timezone.utc).isoformat(),
    }
    return reviewed


def validate_pack(lessons, pack):
    if pack.get("format_version") != 1 or pack.get("prompt_version") != PROMPT_VERSION:
        raise ValueError("Unknown quiz bundle version; regenerate quizzes")
    if pack.get("questions_per_lesson") != 3:
        raise ValueError("The lesson library requires three questions per lesson")
    records = pack["lessons"]
    if [r["lesson_id"] for r in records] != [l["id"] for l in lessons]:
        raise ValueError("Quiz bundle must cover all lessons exactly once, in lesson order")
    scores = {}
    for lesson, record in zip(lessons, records, strict=True):
        if record["lesson_sha256"] != digest(lesson):
            raise ValueError(f"{lesson['id']}: quizzes are stale after a lesson change; regenerate quizzes only")
        scores[lesson["id"]] = validate_questions(lesson, record["questions"])
        if record.get("questions_sha256") != digest(record["questions"]):
            raise ValueError(f"{lesson['id']}: quiz text changed after assessment; regenerate/reassess")
        mode = record.get("generation", {}).get("mode")
        status = review_status(record)
        if mode == "api" and record.get("review", {}).get("method") != "assistant":
            validate_assessment(record["assessment"], len(record["questions"]))
        elif mode in ("assisted", "api"):
            if (record.get("assessment") is not None and status != "checked") or (mode == "assisted" and not record["generation"].get("author")):
                raise ValueError("Assisted drafts must identify their author and cannot claim an API assessment")
        else:
            raise ValueError("Unknown quiz generation mode")
    return scores


def assemble_assisted(lessons, drafts):
    """Accept locally authored quiz drafts without fabricating model-judge results."""
    author = drafts.get("author")
    if not isinstance(author, str) or not author.strip():
        raise ValueError("Local quiz drafts must identify their author")
    if [r["lesson_id"] for r in drafts["lessons"]] != [l["id"] for l in lessons]:
        raise ValueError("Local quiz drafts must cover all lessons in input order")
    records = []
    for lesson, draft in zip(lessons, drafts["lessons"], strict=True):
        if draft.get("lesson_sha256") != digest(lesson):
            raise ValueError(f"{lesson['id']}: local quiz drafts are stale; check the current lesson")
        questions = copy.deepcopy(draft["questions"])
        scores = validate_questions(lesson, questions)
        records.append({"lesson_id": lesson["id"], "lesson_sha256": digest(lesson),
                        "questions": questions, "questions_sha256": digest(questions),
                        "assessment": None, "readability": scores,
                        "generation": {"mode": "assisted", "author": author,
                                       "review": "local structural checks; independent alignment and clinical review pending"}})
    return records


def snapshot_html(lesson):
    """An explicit lesson-text source, never passed off as an original clinical source."""
    sections = "\n".join(f'<section id="page-{p["order"]}"><h2>Lesson page {p["order"]}</h2>'
                         f'<p>{escape(p["body"])}</p></section>' for p in lesson["pages"])
    takeaways = "".join(f"<li>{escape(t)}</li>" for t in lesson["key_takeaways"])
    return ('<!doctype html><html lang="en"><meta charset="utf-8">'
            f'<title>Quiz evidence: {escape(lesson["title"])}</title>'
            f'<h1>{escape(lesson["title"])}</h1>'
            '<p>Frozen lesson text for quiz alignment. Not an independent clinical source or approval.</p>'
            f'<p>Lesson: {lesson["id"]}; text SHA-256: {digest(lesson)}</p>'
            f'{sections}<h2>Key takeaways</h2><ul>{takeaways}</ul></html>\n')


def export_quizzes(lessons, pack):
    """Reuse schema 1.3: quiz sources are clearly labeled HTML lesson snapshots."""
    frozen = [freeze_lesson(l) for l in lessons]
    validate_pack(frozen, pack)
    sources, quizzes, documents = [], [], {}
    for lesson, record in zip(frozen, pack["lessons"], strict=True):
        source_id = f"src-lesson-{lesson['id']}"
        html = snapshot_html(lesson)
        documents[f"quiz-sources/{lesson['id']}.html"] = html
        sources.append({"id": source_id, "title": f"Frozen lesson text: {lesson['title']}",
                        "type": "web", "file_hash": digest(html.encode("utf-8")),
                        "provided_by": "Generated lesson HTML snapshot for quiz alignment; not independent clinical evidence"})
        for i, q in enumerate(record["questions"], 1):
            quizzes.append({"id": f"{lesson['id']}-q{i}", "lesson_id": lesson["id"],
                            **{k: copy.deepcopy(q[k]) for k in ("question", "options", "answer", "feedback")},
                            "source_id": source_id, "source_page": q["lesson_page"],
                            "source_quote": q["lesson_quote"], "status": review_status(record)})
    return sources, quizzes, documents


def quiz_review_document(data):
    checked = sum(q["status"] == "checked" for q in data["quizzes"])
    lines = ["# Lesson-based quiz review", "", f"{checked}/{len(data['quizzes'])} quizzes checked against the fixed lesson text.",
             "Review method and provenance are recorded in assisted-input/lesson-quizzes.json. Checked does not imply independent API verification, clinical approval or publication.",
             "The source pages and quotes below refer to lesson snapshots, not independently verified clinical sources.", ""]
    for lesson in data["lessons"]:
        lines += [f"## {lesson['title']} (`{lesson['id']}`)", ""]
        for q in (q for q in data["quizzes"] if q["lesson_id"] == lesson["id"]):
            lines += [f"### {q['id']} ({q['status']})", "", q["question"], "",
                      *[f"{i}. {s}" for i, s in enumerate(q["options"], 1)], "",
                      f"Answer: {q['answer'] + 1}. {q['feedback']}", "",
                      f"Lesson page {q['source_page']}: {q['source_quote']}", ""]
    return "\n".join(lines)
