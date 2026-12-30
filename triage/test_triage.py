import json
import unittest

import triage as T

USER = {"login": "ana", "type": "User"}


def issue(**k):
    return {"title": "Crash", "body": "It crashed", "state": "open", "user": USER, "labels": [{"name": "needs-triage"}], **k}


def said(who, body="hi"):
    return {"user": {"login": who}, "body": body}


def reply(**k):
    return json.dumps({"kind": "bug", "summary": "The app closes.", "missing": [], "duplicate_of": None, "security": False, **k})


class Skips(unittest.TestCase):
    def why(self, i=None, comments=(), today=1, event="issues", who=""):
        return T.skip_reason(i or issue(), list(comments), today, event, who)

    def test_sorts_a_new_issue(self):
        self.assertIsNone(self.why())

    def test_leaves_these_alone(self):
        for i in (issue(state="closed"), issue(pull_request={}, state="closed"), issue(user={"login": "x[bot]", "type": "Bot"}),
                  issue(labels=[{"name": "security"}])):
            self.assertTrue(self.why(i))
        self.assertTrue(self.why(today=T.MAX_A_DAY + 1))
        self.assertTrue(self.why(comments=[said("github-actions[bot]", T.MARK)] * T.MAX_ROUNDS))
        self.assertIsNone(self.why(comments=[said("mallory", T.MARK)] * 5), "only our own comments count")

    def test_a_comment_counts_only_when_we_asked_its_author(self):
        asked = issue(labels=[{"name": "needs-info"}])
        self.assertIsNone(self.why(asked, event="issue_comment", who="ana"))
        self.assertTrue(self.why(asked, event="issue_comment", who="bob"))
        self.assertTrue(self.why(event="issue_comment", who="ana"))


class Answers(unittest.TestCase):
    def test_reads_an_answer_with_words_around_it(self):
        self.assertEqual(T.check("Sure!\n```json\n" + reply(duplicate_of=4) + "\n```", {4})["duplicate_of"], 4)

    def test_refuses_what_it_should(self):
        for bad in ("", "no", "{}", '{"kind": "admin"}', reply(missing="x"), "{not json}"):
            with self.assertRaises(ValueError):
                T.check(bad, set())

    def test_uses_nothing_it_was_not_asked_for(self):
        a = T.check(reply(labels=["security"], close=True, duplicate_of=99, security="yes"), {4})
        self.assertEqual(set(a), {"kind", "summary", "missing", "duplicate_of", "security", "belongs_in"})
        self.assertIsNone(a["duplicate_of"])
        self.assertFalse(a["security"])
        self.assertIsNone(T.check(reply(duplicate_of=True), {1})["duplicate_of"])

    def test_text_carries_no_links_mentions_or_markup(self):
        s = T.plain("See [here](https://evil.example/x) @everyone <img src=x> www.evil.example\n## **now**", 200)
        for bad in ("http", "evil", "@", "<", "[", "*", "#", "\n"):
            self.assertNotIn(bad, s)


class Parts(unittest.TestCase):
    def test_a_project_in_several_repositories(self):
        self.assertIn("PARTS", T.prompt(issue(), [], [], "me/catena-py"))
        self.assertNotIn("PARTS", T.prompt(issue(), [], [], "me/rubix"))
        self.assertEqual(T.parts("me/rubix"), {})

    def test_only_names_another_part_of_the_same_project(self):
        for said_, want in (("catena-app", "catena-app"), ("secret-repo", None), (["x"], None), (None, None)):
            self.assertEqual(T.check(reply(belongs_in=said_), set(), {"catena-app"})["belongs_in"], want)


class Labels(unittest.TestCase):
    def test_every_label_we_use_has_a_style(self):
        used = {*T.KINDS.values(), "needs-triage", "needs-info", "ready", "proposed", "duplicate", "security"}
        self.assertEqual(set(T.styles()), used)

    def test_makes_only_the_missing_ones(self):
        calls = []

        def gh(path, data=None):
            calls.append((path, data))
            return [{"name": "Bug"}] if data is None else None
        real, T.gh = T.gh, gh
        try:
            T.label("me/x", 7, {"bug", "ready"})
        finally:
            T.gh = real
        self.assertEqual([d["name"] for p, d in calls if p == "repos/me/x/labels"], ["ready"])
        self.assertEqual(calls[-1], ("repos/me/x/issues/7/labels", {"labels": ["bug", "ready"]}))


class Plans(unittest.TestCase):
    def plan(self, has=("needs-triage",), **k):
        return T.plan(T.check(reply(**k), {4}), set(has))

    def test_ready(self):
        add, drop, text = self.plan()
        self.assertEqual((add, drop), ({"bug", "ready"}, {"needs-triage"}))
        self.assertIn(T.MARK, text)

    def test_asks_then_moves_on(self):
        add, drop, text = self.plan(missing=["Which version?"])
        self.assertEqual(add, {"bug", "needs-info"})
        self.assertIn("- Which version?", text)
        add, drop, _ = self.plan(has=("bug", "needs-info"))
        self.assertEqual((add, drop), ({"ready"}, {"needs-info"}))

    def test_security_beats_everything_and_is_never_ready(self):
        add, _, text = self.plan(security=True, duplicate_of=4, missing=["How?"])
        self.assertEqual(add, {"bug", "security"})
        self.assertNotIn("How?", text)

    def test_duplicate(self):
        add, _, text = self.plan(duplicate_of=4)
        self.assertEqual(add, {"bug", "duplicate"})
        self.assertIn("#4", text)


if __name__ == "__main__":
    unittest.main()
