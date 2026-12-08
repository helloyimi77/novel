from datetime import datetime
import unittest

from scripts.update_official import collect, JST


class OfficialStatsTest(unittest.TestCase):
    now = datetime(2026, 12, 8, 12, tzinfo=JST)
    books = [{"ncode": "n0539mr", "title": "A"}, {"ncode": "n0999aa", "title": "B",
                                                "prerelease": True, "releaseDate": "2027-01-01"}]

    def test_display_rank_and_zero_unique_distinct_from_no_ranking(self):
        calls = []
        def fetch(path, params):
            calls.append((path, params))
            if path == "/novelapi/api/":
                return [{"allcount": 1}, {"ncode": "N0539MR", "weekly_unique": 0,
                                         "weekly_point": 3, "global_point": 20, "fav_novel_cnt": 2}]
            rows = [{"ncode": "N0001AB", "rank": i} for i in range(1, 301)]
            if params["rtype"].endswith("-d"):
                rows[41]["ncode"] = "N0539MR"
            return rows
        got = collect(self.books, self.now, fetch, lambda _: None)
        self.assertEqual(len(got["works"]), 1)
        self.assertEqual(got["works"][0]["ranks"], {"daily": 42, "weekly": None, "monthly": None})
        self.assertEqual(got["works"][0]["weekly_unique"], 0)
        self.assertEqual([p["rtype"] for _, p in calls[1:]], ["20261207-d", "20261201-w", "20261201-m"])

    def test_missing_work_or_rank_never_reports_as_unranked(self):
        with self.assertRaises(ValueError):
            collect(self.books, self.now, lambda *_: [{"allcount": 0}], lambda _: None)
        row = {"ncode": "N0539MR", "weekly_unique": 0, "weekly_point": 0,
               "global_point": 0, "fav_novel_cnt": 0}
        with self.assertRaises(ValueError):
            collect(self.books, self.now, lambda path, _: [{"allcount": 1}, row] if "novelapi" in path else [],
                    lambda _: None)


if __name__ == "__main__":
    unittest.main()
