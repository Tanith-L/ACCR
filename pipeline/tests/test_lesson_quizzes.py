"""Quiz-only generation, stale-content rejection and immutable-lesson regressions."""
import copy
from argparse import Namespace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pipeline.content_processing import digest, init_readability
from pipeline.generate_lesson_quizzes import run, generate_one
from pipeline.review_lesson_quizzes import review_one, run as review_run
from pipeline.lesson_quizzes import (
    PROMPT_VERSION, freeze_lesson, validate_questions, validate_pack,
    validate_assessment, export_quizzes,
    assemble_assisted,
    record_assistant_review,
)


def fixture():
    lesson = freeze_lesson({"id": "psa-test-01", "title": "Joint changes", "pages": [
        "Joints can swell. Skin can have scales. Nails can have pits."],
        "key_takeaways": ["Joints can swell."]})
    questions = [
        {"question": f"What can happen to {body}?", "options": [answer, "They grow hair."],
         "answer": 0, "feedback": quote, "lesson_page": 1, "lesson_quote": quote}
        for body, answer, quote in [("joints", "They can swell.", "Joints can swell."),
                                   ("skin", "It can have scales.", "Skin can have scales."),
                                   ("nails", "They can have pits.", "Nails can have pits.")]]
    assessment = {"questions": [{"number": i, "answer_supported": True, "feedback_supported": True,
                                 "one_correct_answer": True, "within_lesson": True, "reason": "Test fixture."}
                                for i in (1, 2, 3)], "flags": []}
    record = {"lesson_id": lesson["id"], "lesson_sha256": digest(lesson), "questions": questions,
              "questions_sha256": digest(questions), "assessment": assessment, "generation": {"mode": "api"}}
    pack = {"format_version": 1, "prompt_version": PROMPT_VERSION, "questions_per_lesson": 3,
            "lessons": [record]}
    return lesson, questions, assessment, pack


class QuizTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_readability()

    def test_authored_and_exported_lessons_have_same_fingerprint(self):
        lesson, *_ = fixture()
        authored = {**lesson, "pages": [p["body"] for p in lesson["pages"]], "review_notes": "ignored"}
        self.assertEqual(digest(lesson), digest(freeze_lesson(authored)))

    def test_title_page_and_takeaway_changes_make_quizzes_stale(self):
        lesson, _, _, pack = fixture()
        for field in ("title", "pages", "key_takeaways"):
            changed = copy.deepcopy(lesson)
            if field == "title":
                changed[field] += " changed"
            elif field == "pages":
                changed[field][0]["body"] += " New text."
            else:
                changed[field].append("New text.")
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "stale"):
                validate_pack([changed], pack)

    def test_wrong_lesson_page_or_quote_is_rejected(self):
        lesson, questions, *_ = fixture()
        for key, value in (("lesson_page", 2), ("lesson_quote", "Joints never swell.")):
            changed = copy.deepcopy(questions)
            changed[0][key] = value
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, "quote is absent"):
                validate_questions(lesson, changed)

    def test_bad_answer_duplicate_options_and_repeated_questions_are_rejected(self):
        lesson, questions, *_ = fixture()
        changes = [("answer", 3), ("options", ["Same", " same "]), ("question", questions[1]["question"])]
        for field, value in changes:
            changed = copy.deepcopy(questions)
            changed[0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_questions(lesson, changed)

    def test_new_numbers_and_edits_after_assessment_are_rejected(self):
        lesson, questions, _, pack = fixture()
        questions[0]["feedback"] = "There are 12 joints."
        with self.assertRaisesRegex(ValueError, "number"):
            validate_questions(lesson, questions)
        lesson, _, _, pack = fixture()
        pack["lessons"][0]["questions"][0]["question"] = "What can joints do?"
        with self.assertRaisesRegex(ValueError, "changed after assessment"):
            validate_pack([lesson], pack)

    def test_assessment_requires_all_items_and_supported_feedback(self):
        _, _, assessment, _ = fixture()
        assessment["questions"][0]["feedback_supported"] = False
        with self.assertRaises(ValueError):
            validate_assessment(assessment, 3)
        assessment["questions"][0]["number"] = 2
        with self.assertRaisesRegex(ValueError, "exactly once"):
            validate_assessment(assessment, 3)

    def test_export_keeps_lessons_unchanged_and_labels_lesson_sources(self):
        lesson, _, _, pack = fixture()
        before = copy.deepcopy(lesson)
        sources, quizzes, documents = export_quizzes([lesson], pack)
        self.assertEqual(before, lesson)
        self.assertEqual(3, len(quizzes))
        self.assertEqual({"draft"}, {q["status"] for q in quizzes})
        self.assertEqual("src-lesson-psa-test-01", sources[0]["id"])
        html = documents["quiz-sources/psa-test-01.html"]
        self.assertEqual(digest(html.encode()), sources[0]["file_hash"])
        self.assertIn("Not an independent clinical source", html)
        self.assertTrue(all(q["source_quote"] in lesson["pages"][0]["body"] for q in quizzes))

    def test_local_drafts_do_not_claim_independent_assessment(self):
        lesson, _, _, pack = fixture()
        drafts = {"author": "Test editor", "lessons": pack["lessons"]}
        pack["lessons"] = assemble_assisted([lesson], drafts)
        validate_pack([lesson], pack)
        self.assertIsNone(pack["lessons"][0]["assessment"])
        self.assertEqual("assisted", pack["lessons"][0]["generation"]["mode"])
        pack["lessons"][0]["assessment"] = fixture()[2]
        with self.assertRaisesRegex(ValueError, "cannot claim"):
            validate_pack([lesson], pack)

    def test_bundle_rejects_missing_or_extra_lessons(self):
        lesson, _, _, pack = fixture()
        for records in ([], pack["lessons"] * 2):
            with self.subTest(count=len(records)), self.assertRaisesRegex(ValueError, "all lessons"):
                validate_pack([lesson], {**pack, "lessons": records})

    def test_default_entry_point_routes_to_quiz_only_generation(self):
        from pipeline.process_psa_content import main
        with patch("sys.argv", ["process_psa_content.py", "--validate"]), \
                patch("pipeline.generate_lesson_quizzes.main", return_value=0) as quiz_main, \
                patch("pipeline.process_psa_content.run", side_effect=AssertionError("Must not draft lessons")):
            self.assertEqual(0, main())
            quiz_main.assert_called_once_with()

    def test_local_cli_does_not_call_an_external_client(self):
        lesson, _, _, pack = fixture()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            input_file, draft_file = root / "lessons.json", root / "drafts.json"
            input_file.write_text(json.dumps({"lessons": [lesson]}), encoding="utf-8")
            draft_file.write_text(json.dumps({"author": "Test editor", "lessons": pack["lessons"]}), encoding="utf-8")
            before = input_file.read_bytes()
            args = Namespace(lessons=input_file, out=root / "quiz.json", validate=False, quiz_drafts=draft_file)
            with patch("pipeline.generate_lesson_quizzes.ResponsesClient", side_effect=AssertionError("No API calls")):
                run(args)
            self.assertEqual(before, input_file.read_bytes())
            validate_pack([lesson], json.loads(args.out.read_text()))

    def test_quiz_failure_retries_only_quizzes_and_preserves_input_and_prior_output(self):
        lesson, questions, assessment, _ = fixture()
        assessment["questions"][0]["one_correct_answer"] = False
        stages = []

        class FakeClient:
            def __init__(self, *args):
                self.calls = []

            def call(self, stage, prompt_name, payload, schema):
                stages.append(prompt_name)
                self.assertion = payload["lesson"] == lesson
                assert self.assertion
                return copy.deepcopy({"questions": questions} if prompt_name == "quiz_draft" else assessment)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            input_file, output = root / "lessons.json", root / "quizzes.json"
            input_file.write_text(json.dumps({"lessons": [lesson]}), encoding="utf-8")
            before = input_file.read_bytes()
            output.write_text("prior bundle", encoding="utf-8")
            args = Namespace(lessons=input_file, out=output, validate=False, audit_dir=root / "audit",
                             workers=1, model="fake", temperature=None)
            with patch("pipeline.generate_lesson_quizzes.ResponsesClient", FakeClient), self.assertRaisesRegex(ValueError, "Lesson was not changed"):
                run(args)
            self.assertEqual(before, input_file.read_bytes())
            self.assertEqual("prior bundle", output.read_text())
            self.assertEqual(["quiz_draft", "quiz_judge"] * 3, stages)

    def test_successful_run_is_read_only_and_resumable(self):
        lesson, questions, assessment, _ = fixture()

        class FakeClient:
            def __init__(self, *args):
                self.calls = []

            def call(self, stage, prompt_name, payload, schema):
                self.calls.append({"model": "fake", "stage": stage})
                return copy.deepcopy({"questions": questions} if prompt_name == "quiz_draft" else assessment)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            input_file = root / "lessons.json"
            input_file.write_text(json.dumps({"lessons": [lesson]}), encoding="utf-8")
            before = input_file.read_bytes()
            args = Namespace(lessons=input_file, out=root / "quiz.json", validate=False,
                             audit_dir=root / "audit", workers=1, model="fake", temperature=None)
            with patch("pipeline.generate_lesson_quizzes.ResponsesClient", FakeClient):
                run(args)
            self.assertEqual(before, input_file.read_bytes())
            pack = json.loads(args.out.read_text())
            validate_pack([lesson], pack)
            with patch("pipeline.generate_lesson_quizzes.ResponsesClient", side_effect=AssertionError("No new API calls")):
                run(args)
            args.out = input_file
            with self.assertRaisesRegex(ValueError, "must not overwrite"):
                run(args)

    def test_api_review_checks_existing_quizzes_without_redrafting(self):
        lesson, questions, assessment, pack = fixture()
        original = copy.deepcopy(pack["lessons"][0])
        stages = []

        class FakeClient:
            def __init__(self, *args):
                self.calls = []

            def call(self, stage, prompt_name, payload, schema):
                assert payload["questions"] == questions
                assert prompt_name == "quiz_judge"
                stages.append(prompt_name)
                self.calls.append({"model": "fake", "stage": stage})
                return copy.deepcopy(assessment)

        with tempfile.TemporaryDirectory() as td:
            with patch("pipeline.review_lesson_quizzes.ResponsesClient", FakeClient):
                record = review_one(lesson, original, "fake", Path(td))
            self.assertEqual(original, pack["lessons"][0])
            self.assertEqual(questions, record["questions"])
            self.assertEqual("checked", record["status"])
            pack["lessons"] = [record]
            validate_pack([lesson], pack)
            self.assertEqual({"checked"}, {q["status"] for q in export_quizzes([lesson], pack)[1]})
            self.assertEqual(["quiz_judge"], stages)
            record["review"]["questions_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "no longer matches"):
                validate_pack([lesson], pack)

    def test_cannot_mark_unreviewed_questions_checked(self):
        lesson, _, _, pack = fixture()
        pack["lessons"][0]["status"] = "checked"
        with self.assertRaisesRegex(ValueError, "require recorded review"):
            validate_pack([lesson], pack)

    def test_accepted_assistant_review_exports_checked_without_api_claims(self):
        lesson, questions, _, pack = fixture()
        record = record_assistant_review(pack["lessons"][0])
        pack["lessons"] = [record]
        validate_pack([lesson], pack)
        self.assertEqual(questions, record["questions"])
        self.assertIsNone(record["assessment"])
        self.assertEqual("assistant", record["review"]["method"])
        self.assertNotIn("calls_sha256", record["review"])
        self.assertEqual({"checked"}, {q["status"] for q in export_quizzes([lesson], pack)[1]})
        record["questions"][0]["question"] = "What can joints do?"
        record["questions_sha256"] = digest(record["questions"])
        with self.assertRaisesRegex(ValueError, "no longer matches"):
            validate_pack([lesson], pack)

    def test_api_auth_failure_leaves_quiz_bundle_and_lessons_untouched(self):
        lesson, _, _, pack = fixture()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            input_file, quiz_file = root / "lessons.json", root / "quizzes.json"
            input_file.write_text(json.dumps({"lessons": [lesson]}), encoding="utf-8")
            quiz_file.write_text(json.dumps(pack), encoding="utf-8")
            before = (input_file.read_bytes(), quiz_file.read_bytes())
            args = Namespace(lessons=input_file, quizzes=quiz_file, model="fake", workers=1, audit_dir=root / "audit")
            with patch("pipeline.review_lesson_quizzes.ResponsesClient", side_effect=ValueError("API HTTP 401")), \
                    self.assertRaisesRegex(ValueError, "401"):
                review_run(args)
            self.assertEqual(before, (input_file.read_bytes(), quiz_file.read_bytes()))


if __name__ == "__main__":
    unittest.main()
