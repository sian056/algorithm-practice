import os
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch

settings = dict(NOTION_TOKEN="fake", NOTION_PROBLEM_DS_ID="problems", NOTION_DAILY_DS_ID="daily")
http = types.SimpleNamespace(
    Session=Mock(), post=Mock(side_effect=AssertionError("Unexpected HTTP request")),
    RequestException=OSError,
)
http.Session.return_value.request.side_effect = AssertionError("Unexpected Notion request")
scripts = str(Path(__file__).resolve().parents[1])
with patch.object(sys, "path", [scripts, *sys.path]), patch.dict(os.environ, settings), \
        patch.dict(sys.modules, requests=http):
    import config
    import sync_notion
    from notion import blocks as notion_blocks, client
    from parser import classification, git_parser
    from sync import daily as daily_sync, problems as problem_sync

P = dict(id="leetcode:49", platform="LeetCode", name="Group Anagrams", difficulty="Medium",
         date="2026-12-09", link="https://leetcode.com/problems/group-anagrams/",
         github=f"{config.REPO_URL}/blob/main/LeetCode/Medium/0049-group-anagrams/README.md")

def page(page_id="page", *, pid="", url="", result="오답", date=None, name=P["name"],
         platform="LeetCode", github=None, tags=()):
    props = {
        "문제": {"type": "title", "title": [{"plain_text": name}]},
        "문제 ID": {"type": "rich_text", "rich_text": [{"plain_text": pid}]},
        "플랫폼": {"type": "select", "select": {"name": platform} if platform else None},
        "문제 링크": {"type": "url", "url": url},
        "결과": {"type": "select", "select": {"name": result}},
        "풀이일": {"type": "date", "date": {"start": date} if date else None},
        "GitHub 풀이": {"type": "url", "url": github},
        "유형": {"type": "multi_select", "multi_select": [{"name": tag} for tag in tags]},
    }
    return {"id": page_id, "properties": props}

class SyncTests(unittest.TestCase):
    def test_main_dry_run_only_queries_data_sources(self):
        with patch.object(config, "DRY_RUN", True), \
                patch.object(sync_notion, "parse_history", return_value=[P]), \
                patch.object(client, "notion", return_value={"results": [], "has_more": False}) as api:
            sync_notion.main()
        self.assertEqual([call.args[:2] for call in api.call_args_list], [
            ("POST", "/data_sources/problems/query"),
            ("POST", "/data_sources/problems/query"),
            ("POST", "/data_sources/daily/query"),
        ])


    def run_sync(self, problems, rows, dry=False):
        with patch.object(config, "DRY_RUN", dry), patch.object(problem_sync, "update_page") as update, patch.object(problem_sync, "create_page") as create:
            problem_sync.sync_problems(problems, rows)
        return update, create

    def test_manual_row_by_url_keeps_metadata_and_existing_date(self):
        row = page(
            url=P["link"].rstrip("/") + "?ref=x",
            date="2026-12-05",
            name="별칭",
            github=f"{config.REPO_URL}/commit/example",
            tags=("수동 태그",),
        )
        with patch.object(problem_sync, "resolve_types") as classify:
            update, create = self.run_sync([P], [row])
        classify.assert_not_called()
        self.assertEqual(update.call_args.args[1], {
            "문제 ID": client.rich_text(P["id"]), "결과": client.select("정답"),
            "상태": {"status": {"name": "완료"}}, "GitHub 풀이": {"url": P["github"]},
        })
        create.assert_not_called()

    def test_promotion_sets_first_date_and_daily_links(self):
        row = page(pid=P["id"])
        update, _ = self.run_sync([P], [row])
        self.assertEqual(update.call_args.args[1]["풀이일"], client.date_value(P["date"]))
        row["properties"]["결과"]["select"]["name"] = "정답"
        row["properties"]["풀이일"]["date"] = {"start": P["date"]}
        with patch.object(config, "DRY_RUN", False), patch.object(daily_sync, "query_all", side_effect=[[row], []]), patch.object(daily_sync, "create_page") as create:
            daily_sync.sync_daily()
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
        other = dict(P, id="leetcode:1", name="Two Sum", link="https://leetcode.com/problems/two-sum/")
        for call in self.run_sync([P, other], [page()], dry=True):
            call.assert_not_called()

    def test_existing_custom_github_link_is_preserved(self):
        update, _ = self.run_sync([P], [page(pid=P["id"], github="https://example.com/notes")])
        self.assertNotIn("GitHub 풀이", update.call_args.args[1])

    def test_creation_sets_platform_metadata_and_standard_types(self):
        update, create = self.run_sync([P], [])
        update.assert_not_called()
        data_source, props = create.call_args.args
        self.assertEqual(data_source, config.PROBLEM_DS)
        self.assertEqual(props["플랫폼"], {"select": {"name": "LeetCode"}})
        self.assertEqual(props["난이도"], {"select": {"name": "Medium"}})
        self.assertEqual(props["GitHub 풀이"], {"url": P["github"]})
        self.assertEqual(props["유형"]["multi_select"], [
            {"name": "해시"}, {"name": "문자열"}, {"name": "정렬"},
        ])

    def test_missing_platform_is_filled_and_mismatched_platform_is_skipped(self):
        update, create = self.run_sync([P], [page(pid=P["id"], platform=None)])
        self.assertEqual(update.call_args.args[1]["플랫폼"], client.select("LeetCode"))
        create.assert_not_called()
        for write in self.run_sync([P], [page(pid=P["id"], platform="Baekjoon")]):
            write.assert_not_called()

    def test_duplicate_incoming_id_or_url_is_skipped(self):
        for other in (
            dict(P, link="https://leetcode.com/problems/another/"),
            dict(P, id="leetcode:1", link=P["link"].rstrip("/") + "?ref=x"),
        ):
            for write in self.run_sync([P, other], []):
                write.assert_not_called()

    def test_daily_aggregation_updates_unique_correct_solves_and_respects_dry_run(self):
        day = P["date"]
        first = page("a", result="정답", date=day)
        rows = [page("b", result="정답", date=day), first, first, page("wrong", date=day),
                page("undated", result="정답")]
        daily = {"id": "day-row", "properties": {
            "날짜": {"type": "date", "date": {"start": day}},
        }}
        for dry in (False, True):
            with self.subTest(dry=dry), patch.object(config, "DRY_RUN", dry), \
                    patch.object(daily_sync, "query_all", side_effect=[rows, [daily]]), \
                    patch.object(daily_sync, "update_page") as update, \
                    patch.object(daily_sync, "create_page") as create:
                daily_sync.sync_daily()
            create.assert_not_called()
            if dry:
                update.assert_not_called()
            else:
                update.assert_called_once_with("day-row", {
                    "풀이 수": {"title": [{"text": {"content": "2문제"}}]},
                    "날짜": {"date": {"start": day}},
                    "풀이 문제": {"relation": [{"id": "a"}, {"id": "b"}]},
                })


    def test_only_new_problem_reads_committed_solution(self):
        path = "LeetCode/Medium/0049-group-anagrams/answer.cpp"
        problem = dict(P, git_ref="HEAD", solution_paths=[path])
        with patch.object(git_parser, "git", return_value="  // 풀이\n") as git:
            _, create = self.run_sync([problem], [])
            blocks = create.call_args.kwargs["children"]
            self.assertEqual([b["type"] for b in blocks], ["heading_2", "code", "heading_2", "code"])
            self.assertEqual([b["heading_2"]["rich_text"][0]["text"]["content"]
                              for b in (blocks[0], blocks[-2])], ["My Code", "Optimized Solution"])
            self.assertEqual(blocks[1]["code"]["language"], "c++")
            self.assertEqual(blocks[-1]["code"], {"language": "c++", "rich_text": []})
            self.assertEqual(blocks[1]["code"]["rich_text"][0]["text"]["content"], "  // 풀이\n")
            for rows, dry in (([page(pid=P["id"])], False),
                              ([page(url=P["link"])], False), ([], True)):
                self.run_sync([problem], rows, dry)[1].assert_not_called()
            git.assert_called_once_with("show", f"HEAD:{path}")


class SolutionBlockTests(unittest.TestCase):
    def test_git_preserves_committed_line_endings(self):
        with patch.object(git_parser.subprocess, "check_output", return_value=b"a\r\nb\n"):
            self.assertEqual(git_parser.git("show", "main:a.py"), "a\r\nb\n")

    def test_missing_or_ambiguous_solution_never_guesses(self):
        with patch.object(git_parser, "git") as git:
            for paths in ([], ["a.py", "b.js"]):
                blocks = notion_blocks.problem_blocks(*git_parser.read_solution(dict(P, solution_paths=paths)))
                self.assertEqual(blocks[1]["code"]["rich_text"], [])
            git.assert_not_called()

    def test_long_source_round_trips_across_blocks(self):
        source = "😀" * 100001
        blocks = notion_blocks.problem_blocks(source, "python")
        self.assertEqual(blocks[-1]["code"], {"language": "python", "rich_text": []})
        codes = [b["code"] for b in blocks[1:-2]]
        self.assertEqual([len(c["rich_text"]) for c in codes], [100, 1])
        chunks = [t["text"]["content"] for c in codes for t in c["rich_text"]]
        self.assertTrue(all(len(t.encode("utf-16-le")) <= 4000 for t in chunks))
        self.assertEqual("".join(chunks), source)

    def test_create_payload_and_size_fallback(self):
        props = {"문제 ID": client.rich_text(P["id"])}
        with patch.object(client, "notion") as api:
            client.create_page(config.DAILY_DS, {})
            self.assertNotIn("children", api.call_args.args[2])
            for source in ("print(1)", "한" * 90000):
                blocks = notion_blocks.problem_blocks(source, "python")
                client.create_page(config.PROBLEM_DS, props, children=blocks)
                self.assertEqual(api.call_args.args[:2], ("POST", "/pages"))
                self.assertEqual(api.call_args.args[2]["children"],
                                 blocks if source.isascii() else notion_blocks.problem_blocks())


class ParsingAndClassificationTests(unittest.TestCase):
    def test_history_uses_unique_current_readme_and_first_kst_solve_date(self):
        readme = "백준/Gold/1000. A B/README.md"
        solution = readme.replace("README.md", "solution.py")
        history = (
            "first\t2026-12-08T16:00:00+00:00\t[Gold] Title: A B, Time: 1 ms, BaekjoonHub\n"
            "second\t2026-12-10T16:00:00+00:00\t[Gold] Title: A B, Time: 2 ms, BaekjoonHub"
        )
        for paths, expected in (
            (readme, f"{config.REPO_URL}/blob/main/%EB%B0%B1%EC%A4%80/Gold/1000.%20A%20B/README.md"),
            ("", None),
            (readme + "\0백준/Silver/1000. Other/README.md", None),
        ):
            tree = "".join(f"100644 blob sha\t{path}\0"
                           for path in [*paths.split("\0"), solution] if path)
            with self.subTest(paths=paths), patch.dict(os.environ, GITHUB_ACTIONS="true"), \
                    patch.object(git_parser, "git", side_effect=[tree, history, solution, solution]):
                self.assertEqual(git_parser.parse_history(), [{
                    "id": "baekjoon:1000", "name": "A B", "platform": "Baekjoon",
                    "difficulty": "Gold", "date": "2026-12-09",
                    "link": "https://www.acmicpc.net/problem/1000",
                    "github": expected, "git_ref": "HEAD",
                    "readme_path": readme if expected else None, "solution_paths": [solution],
                }])

    def test_programmers_level_and_curated_types(self):
        problem = git_parser.parse_problem(
            "프로그래머스/2/42586. 기능개발/solution.py",
            "[level 2] Title: 기능개발, Time: 1 ms, BaekjoonHub",
            P["date"],
        )
        self.assertEqual(problem["platform"], "Programmers")
        self.assertEqual(problem["difficulty"], "Lv.2")
        self.assertEqual(problem["link"], "https://school.programmers.co.kr/learn/courses/30/lessons/42586")
        self.assertEqual(classification.resolve_types(problem), ["큐", "구현"])
        self.assertEqual(classification.resolve_types(dict(problem, id="programmers:999999")), [])

    def test_standard_types_normalize_deduplicate_filter_and_limit_baekjoon_tags(self):
        self.assertEqual(len(classification.ALLOWED_TYPES), 39)
        problem = {"id": "baekjoon:1", "platform": "Baekjoon",
                   "readme_path": "README.md", "git_ref": "HEAD"}
        markdown = (
            "### 분류\n너비 우선 탐색, 미등록, BFS, 깊이 우선 탐색, 브루트포싱, 수학\n"
            "### 설명\n문자열"
        )
        with patch.object(git_parser, "git", return_value=markdown) as git:
            self.assertEqual(classification.resolve_types(problem), ["BFS", "DFS", "완전탐색"])
        git.assert_called_once_with("show", "HEAD:README.md")

    def test_leetcode_topic_metadata_is_mapped_to_standard_types(self):
        problem = dict(P, id="leetcode:50", link="https://leetcode.com/problems/powx-n/")
        response = Mock()
        response.json.return_value = {"data": {"question": {"topicTags": [
            {"slug": "math"}, {"slug": "monotonic-stack"}, {"slug": "unknown"},
        ]}}}
        with patch.object(classification.requests, "post", return_value=response) as post:
            self.assertEqual(classification.resolve_types(problem), ["수학", "스택"])
        self.assertEqual(post.call_args.kwargs["json"]["variables"], {"titleSlug": "powx-n"})
        self.assertEqual(post.call_args.kwargs["headers"], {
            "Referer": "https://leetcode.com/problems/powx-n/",
        })


if __name__ == "__main__":
    unittest.main()
