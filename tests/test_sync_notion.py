import importlib.util
import os
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch

script = Path(__file__).resolve().parents[1] / "scripts" / "sync_notion.py"
settings = dict(NOTION_TOKEN="fake", NOTION_PROBLEM_DS_ID="problems", NOTION_DAILY_DS_ID="daily")
with patch.dict(os.environ, settings), patch.dict(sys.modules, requests=types.SimpleNamespace(Session=Mock())):
    spec = importlib.util.spec_from_file_location("sync", script)
    sync = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sync)

P = dict(id="leetcode:49", platform="LeetCode", name="Group Anagrams", difficulty="Medium",
         date="2026-12-09", link="https://leetcode.com/problems/group-anagrams/",
         github="https://github.com/sian056/algorithm-practice/commit/example")

def page(page_id="page", *, pid="", url="", result="오답", date=None, name=P["name"]):
    props = {
        "문제": {"type": "title", "title": [{"plain_text": name}]},
        "문제 ID": {"type": "rich_text", "rich_text": [{"plain_text": pid}]},
        "플랫폼": {"type": "select", "select": {"name": "LeetCode"}},
        "문제 링크": {"type": "url", "url": url},
        "결과": {"type": "select", "select": {"name": result}},
        "풀이일": {"type": "date", "date": {"start": date} if date else None},
        "GitHub 풀이": {"type": "url", "url": P["github"]},
    }
    return {"id": page_id, "properties": props}

class SyncTests(unittest.TestCase):
    def run_sync(self, problems, rows, dry=False):
        with patch.object(sync, "DRY_RUN", dry), patch.object(sync, "update_page") as update, patch.object(sync, "create_page") as create:
            sync.sync_problems(problems, rows)
        return update, create

    def test_manual_row_by_url_keeps_metadata_and_existing_date(self):
        update, create = self.run_sync([P], [page(url=P["link"].rstrip("/")+"?ref=x", date="2026-12-05", name="별칭")])
        self.assertEqual(update.call_args.args[1], {
            "문제 ID": sync.rich_text(P["id"]), "결과": sync.select("정답"),
            "상태": {"status": {"name": "완료"}}, "GitHub 풀이": {"url": P["github"]},
        })
        create.assert_not_called()

    def test_promotion_sets_first_date_and_daily_links(self):
        row = page(pid=P["id"])
        update, _ = self.run_sync([P], [row])
        self.assertEqual(update.call_args.args[1]["풀이일"], sync.date_value(P["date"]))
        row["properties"]["결과"]["select"]["name"] = "정답"
        row["properties"]["풀이일"]["date"] = {"start": P["date"]}
        with patch.object(sync, "DRY_RUN", False), patch.object(sync, "query_all", side_effect=[[row], []]), patch.object(sync, "create_page") as create:
            sync.sync_daily()
        self.assertEqual(create.call_args.args[1]["풀이 문제"], {"relation": [{"id": "page"}]})

    def test_duplicate_ids_and_split_url_and_id(self):
        for rows in ([page("one", pid=P["id"]), page("two", pid=P["id"])],
                     [page("one", pid=P["id"]), page("two", url=P["link"])]):
            for call in self.run_sync([P], rows):
                call.assert_not_called()

    def test_two_git_problems_cannot_claim_one_manual_page(self):
        other = dict(P, id="leetcode:50", link="https://leetcode.com/problems/powx-n/")
        for call in self.run_sync([P, other], [page()]):
            call.assert_not_called()

    def test_dry_run_skips_both_writes(self):
        other = dict(P, id="leetcode:50", name="Pow", link="https://leetcode.com/problems/powx-n/")
        for call in self.run_sync([P, other], [page()], dry=True):
            call.assert_not_called()

if __name__ == "__main__":
    unittest.main()
