"""Quiz alignment review is distinct from parent clinical approval/publication."""
import copy

import import_content as importer


def test_checked_lesson_snapshot_quiz_survives_draft_parent():
    quiz = {"lesson_id": "psa-test-01", "source_id": "src-lesson-psa-test-01", "status": "checked"}
    assert importer.effective_quiz_status(quiz, "draft") == "checked"
    quiz["status"] = "draft"
    assert importer.effective_quiz_status(quiz, "draft") == "draft"


def test_legacy_source_quiz_still_inherits_parent_gate():
    quiz = {"lesson_id": "psa-test-01", "source_id": "src-poster", "status": "checked"}
    assert importer.effective_quiz_status(quiz, "draft") == "draft"
    assert importer.effective_quiz_status(quiz, "checked") == "checked"


def test_quiz_review_status_changes_import_evidence_without_changing_text(export):
    data = copy.deepcopy(export)
    lesson = data["lessons"][0]
    lesson["status"] = "draft"
    quiz = next(q for q in data["quizzes"] if q["lesson_id"] == lesson["id"])
    quiz.update(source_id=f"src-lesson-{lesson['id']}", status="draft")
    before = importer.plan_lessons(data, {})
    stored = {p["id"]: {"version": 1, "status": p["status"], "content_hash": p["content_hash"],
                        "evidence_hash": p["evidence_hash"]} for p in before}
    quiz["status"] = "checked"
    after = next(p for p in importer.plan_lessons(data, stored) if p["id"] == lesson["id"])
    previous = next(p for p in before if p["id"] == lesson["id"])
    assert after["status"] == "draft"
    assert after["content_hash"] == previous["content_hash"]
    assert after["evidence_hash"] != previous["evidence_hash"]
    assert after["action"] == "update" and after["evidence_only"]
