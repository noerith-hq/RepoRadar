import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
from snapshot import release_stats


def repository(*releases):
    return {"all": {"nodes": releases}, "newest": {"nodes": releases[:10]}}


def release(day, downloads=(), draft=False):
    return {"publishedAt": f"{day}T10:00:00Z", "isDraft": draft,
            "releaseAssets": {"nodes": [{"downloadCount": n} for n in downloads]}}


class ReleaseStats(unittest.TestCase):
    def test_counts_only_the_last_30_days_but_sums_all_downloads(self):
        stats = release_stats(repository(
            release("2026-12-15", (5, 7)), release("2026-11-17"), release("2026-11-16", (100,))), "2026-12-16")
        self.assertEqual(stats, {"releases_30d": 2, "last_release_at": "2026-12-15T10:00:00Z", "release_downloads": 112})

    def test_a_repo_without_releases(self):
        self.assertEqual(release_stats(repository(), "2026-12-16"), {"releases_30d": 0, "last_release_at": None, "release_downloads": 0})

    def test_drafts_are_ignored(self):
        self.assertEqual(release_stats(repository(release("2026-12-15", (5,), draft=True)), "2026-12-16"),
                         {"releases_30d": 0, "last_release_at": None, "release_downloads": 0})


if __name__ == "__main__":
    unittest.main()
