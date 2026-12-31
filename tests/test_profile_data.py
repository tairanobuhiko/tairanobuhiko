import copy
import io
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import profile_data  # noqa: E402
from profile_data import Stop, fetch, summarize  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "github_pages.json")


def pages():
    with open(FIXTURE, encoding="utf-8") as f:
        return json.load(f)


def response(payload):
    """urlopen の戻り値の代わり（with で使える）"""
    return io.BytesIO(json.dumps(payload).encode("utf-8"))


class SummarizeTest(unittest.TestCase):
    def test_除く言語を外して上位5つの割合を出す(self):
        langs = summarize(pages(), ["Visual Basic 6.0"])["langs"]
        names = [x["name"] for x in langs]
        self.assertEqual(names, ["TypeScript", "Ruby", "HTML", "JavaScript", "Python"])
        self.assertAlmostEqual(sum(x["share"] for x in langs), 1, places=6)
        shares = [x["share"] for x in langs]
        self.assertEqual(shares, sorted(shares, reverse=True))

    def test_2ページ分のstarとリポジトリを足す(self):
        s = summarize(pages(), [])
        self.assertEqual(s["repos"], 3)
        self.assertEqual(s["stars"], 6)

    def test_週ごとの合計(self):
        s = summarize(pages(), [])
        self.assertEqual(len(s["weeks"]), 53)
        self.assertEqual(sum(s["weeks"]), s["total"])
        self.assertEqual(s["week_starts"][1], "2026-01-04")
        self.assertEqual((s["commits"], s["prs"]), (174, 63))

    def test_貢献も言語もないときも集計できる(self):
        data = copy.deepcopy(pages()[:1])
        user = data[0]["user"]
        cal = user["contributionsCollection"]["contributionCalendar"]
        cal["totalContributions"] = 0
        for w in cal["weeks"]:
            for d in w["contributionDays"]:
                d["contributionCount"] = 0
        user["repositories"].update(totalCount=0, nodes=[])
        s = summarize(data, [])
        self.assertEqual((s["total"], s["langs"], s["stars"]), (0, [], 0))


class FetchTest(unittest.TestCase):
    def test_GraphQLのエラーで止まる(self):
        with mock.patch.object(profile_data.urllib.request, "urlopen",
                               return_value=response({"errors": [{"message": "x"}]})):
            with self.assertRaises(Stop):
                fetch("someone", "token")

    def test_続きのページも読む(self):
        sent = []

        def fake(req, timeout=None):
            body = json.loads(req.data)
            sent.append(body["variables"])
            return response({"data": pages()[len(sent) - 1]})

        with mock.patch.object(profile_data.urllib.request, "urlopen", side_effect=fake):
            got = fetch("someone", "token")
        self.assertEqual(len(got), 2)
        self.assertIsNone(sent[0].get("after"))
        self.assertEqual(sent[1]["after"], "cursor-1")

    def test_トークンがなければ止まる(self):
        with self.assertRaises(Stop):
            fetch("someone", "")


if __name__ == "__main__":
    unittest.main()
