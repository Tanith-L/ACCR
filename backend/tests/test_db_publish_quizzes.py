import copy

import pytest

import import_content as imp
from conftest import do_import, publish
from publish import PublishError
from publish_quizzes import publish_quizzes

pytestmark = pytest.mark.db

LESSON = "zzt-dx-01"


@pytest.fixture
def live(db, export):
    """The test export cut to one lesson, published without quizzes; returns it with them."""
    imp.skip_lessons(export, [l["id"] for l in export["lessons"] if l["id"] != LESSON])
    assert export["quizzes"]
    bare = copy.deepcopy(export)
    bare["quizzes"] = []
    do_import(db, bare)
    publish(db, LESSON)
    return export


def visible(db):
    return {r[0] for r in db.execute("select id from v_quiz_items where lesson_id = %s", (LESSON,)).fetchall()}


def test_checked_questions_go_live_without_a_new_version(db, live):
    live["quizzes"] = [dict(live["quizzes"][0], id=f"{LESSON}-q{n}", status=s)
                       for n, s in enumerate(("checked", "draft"), 1)]
    publish_quizzes(db, live)
    publish_quizzes(db, live)  # safe to repeat
    assert visible(db) == {f"{LESSON}-q1"}
    assert db.execute("select version, status::text from lessons where id = %s", (LESSON,)).fetchall() == [(1, "published")]
    plan, _ = do_import(db, live)  # the next import has nothing to do
    assert plan[0]["action"] == "skip"


def test_changed_lesson_text_is_refused(db, live):
    live["lessons"][0]["title"] = "Different"
    with pytest.raises(PublishError, match="differs from the published"):
        publish_quizzes(db, live)
    assert visible(db) == set()


def test_unpublished_lesson_is_refused(db, export):
    do_import(db, export)
    with pytest.raises(PublishError, match="not published"):
        publish_quizzes(db, export)
