import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import snapshot


def item(name, stars, forks):
    return {"full_name": name, "stargazers_count": stars, "forks_count": forks, "open_issues_count": 0,
            "created_at": "2026-12-22T00:00:00Z", "pushed_at": "2026-12-22T00:00:00Z"}


class LooksBought(unittest.TestCase):
    def test_many_stars_and_almost_no_forks(self):
        self.assertTrue(snapshot.looks_bought(item("a/b", 50, 0)))
        self.assertFalse(snapshot.looks_bought(item("a/b", 49, 0)))
        self.assertTrue(snapshot.looks_bought(item("a/b", 2052, 1)))
        self.assertFalse(snapshot.looks_bought(item("a/b", 200, 1)))

    def test_snapshot_fills_the_places_and_keeps_the_watchlist(self):
        found = {"repo:w/watched": [item("w/watched", 900, 0)],
                 "topic:x": [item("a/bought", 300, 1), item("a/one", 200, 9), item("a/two", 100, 5), item("a/three", 90, 4)]}
        files = {"watchlist.txt": ["w/watched"], "queries.txt": ["topic:x"], "packages.txt": []}
        out = mock.MagicMock()
        out.exists.return_value = False
        with mock.patch.multiple(snapshot, OUT=out, PER_QUERY=2, enrich=mock.DEFAULT,
                                 search=lambda q, n: found[q], lines=files.__getitem__) as m:
            snapshot.main()
        self.assertEqual([c.args[0]["repo"] for c in m["enrich"].call_args_list], ["a/one", "a/two", "w/watched"])


if __name__ == "__main__":
    unittest.main()
