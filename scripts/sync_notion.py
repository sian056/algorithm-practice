
import os
import re
import time
import subprocess
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from urllib.parse import quote, urlsplit
from zoneinfo import ZoneInfo

import requests


# 1. Configuration

TOKEN = os.environ["NOTION_TOKEN"]
PROBLEM_DS = os.environ["NOTION_PROBLEM_DS_ID"]
DAILY_DS = os.environ["NOTION_DAILY_DS_ID"]

DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

BASE_URL = "https://api.notion.com/v1"
REPO_URL = "https://github.com/sian056/algorithm-practice"

KST = ZoneInfo("Asia/Seoul")
START_DATE = "2026-01-01"

session = requests.Session()
session.headers.update({
    "Authorization": f"Bearer {TOKEN}",
    "Notion-Version": "2026-03-11",
    "Content-Type": "application/json",
})


# 2. Notion API

def notion(method, path, payload=None):
    for attempt in range(6):
        response = session.request(
            method,
            BASE_URL + path,
            json=payload,
            timeout=30,
        )

        if response.status_code == 429:
            delay = float(
                response.headers.get("Retry-After", "2")
            )
            time.sleep(delay)
            continue

        response.raise_for_status()
        time.sleep(0.4)

        return response.json()

    raise RuntimeError("Notion rate limit exceeded")


def query_all(data_source_id):
    results = []
    cursor = None

    while True:
        body = {"page_size": 100}

        if cursor:
            body["start_cursor"] = cursor

        data = notion(
            "POST",
            f"/data_sources/{data_source_id}/query",
            body,
        )

        results.extend(data["results"])

        if not data["has_more"]:
            return results

        cursor = data["next_cursor"]


def create_page(data_source_id, properties):
    return notion("POST", "/pages", {
        "parent": {
            "type": "data_source_id",
            "data_source_id": data_source_id,
        },
        "properties": properties,
    })


def update_page(page_id, properties):
    return notion("PATCH", f"/pages/{page_id}", {
        "properties": properties,
    })


# 3. Notion property helpers

def title(value):
    return {
        "title": [{"text": {"content": value}}]
    }


def rich_text(value):
    return {
        "rich_text": [{"text": {"content": value}}]
    }


def select(value):
    return {"select": {"name": value}}


def date_value(value):
    return {"date": {"start": value}}


def read_property(page, name):
    prop = page["properties"].get(name, {})
    kind = prop.get("type")
    value = prop.get(kind) if kind else None

    if kind in ("title", "rich_text"):
        return "".join(
            item.get("plain_text", "")
            for item in value or []
        )

    if kind in ("select", "status"):
        return value["name"] if value else None

    if kind == "date":
        return value["start"][:10] if value else None

    return value


# 4. Git history parser

def git(*args):
    return subprocess.check_output(
        ["git", *args],
        text=True,
        encoding="utf-8",
    )


def readme_paths(ref):
    platforms = {
        "백준": "baekjoon",
        "프로그래머스": "programmers",
        "LeetCode": "leetcode",
    }
    paths = defaultdict(list)
    for path in git("ls-tree", "-r", "--name-only", "-z", ref).split("\0"):
        parts = path.split("/")
        if len(parts) < 3 or parts[-1] != "README.md":
            continue
        platform = platforms.get(parts[0])
        match = re.match(r"^(\d+)[.\-\s]+", parts[-2])
        if platform and match:
            paths[f"{platform}:{int(match.group(1))}"].append(path)
    return paths


def parse_history():
    ref = "HEAD" if os.getenv("GITHUB_ACTIONS") == "true" else "main"
    readmes = readme_paths(ref)
    history = git(
        "log",
        "--reverse",
        "--no-merges",
        "--format=%H%x09%aI%x09%s",
        ref,
    )

    problems = {}

    for line in history.splitlines():
        sha, timestamp, message = line.split("\t", 2)

        solved_date = (
            datetime.fromisoformat(timestamp)
            .astimezone(KST)
            .date()
            .isoformat()
        )

        if solved_date < START_DATE:
            continue

        if not (
            "BaekjoonHub" in message
            or re.match(r"^Time:.*LeetHub$", message)
        ):
            continue

        files = git(
            "diff-tree",
            "--root",
            "--no-commit-id",
            "--name-only",
            "--diff-filter=AM",
            "-r",
            "-z",
            sha,
        ).split("\0")

        for path in files:
            if not path.endswith(
                (".py", ".java", ".cpp", ".c", ".js", ".sql")
            ):
                continue

            problem = parse_problem(
                path, message, solved_date
            )

            if not problem:
                continue

            key = problem["id"]

            if (
                key not in problems
                or solved_date < problems[key]["date"]
            ):
                problems[key] = problem

    for key, problem in problems.items():
        paths = readmes.get(key, [])
        problem["github"] = None
        if len(paths) == 1:
            problem["github"] = f"{REPO_URL}/blob/main/{quote(paths[0])}"
        else:
            reason = "missing" if not paths else "ambiguous"
            print(f"README.md {reason}: {key}")

    return list(problems.values())


def parse_problem(path, message, solved_date):
    parts = path.split("/")

    if len(parts) < 2:
        return None

    folder = parts[-2]

    match = re.match(r"^(\d+)[.\-\s]+(.+)$", folder)

    if not match:
        return None

    number = int(match.group(1))
    raw_name = match.group(2)

    metadata = re.match(
        r"^\[([^\]]+)\] Title: (.*?), Time:",
        message,
    )

    difficulty = metadata.group(1) if metadata else ""
    name = metadata.group(2) if metadata else ""

    if parts[0] == "백준":
        platform = "Baekjoon"
        key = f"baekjoon:{number}"
        link = f"https://www.acmicpc.net/problem/{number}"

    elif parts[0] == "프로그래머스":
        platform = "Programmers"
        key = f"programmers:{number}"
        difficulty = difficulty.replace("level ", "Lv.")
        link = (
            "https://school.programmers.co.kr"
            f"/learn/courses/30/lessons/{number}"
        )

    elif parts[0] == "LeetCode":
        platform = "LeetCode"
        key = f"leetcode:{number}"
        difficulty = difficulty or parts[1]

        slug = re.sub(
            r"\s+", "-", raw_name.strip()
        ).lower()

        link = f"https://leetcode.com/problems/{slug}/"
        name = name or slug.replace("-", " ").title()

    else:
        return None

    if not name or not difficulty:
        return None

    return {
        "id": key,
        "name": name,
        "platform": platform,
        "difficulty": difficulty,
        "date": solved_date,
        "link": link,
    }


# 5. Problem synchronization

def normalize(value):
    value = unicodedata.normalize("NFKC", value or "")
    return re.sub(r"\s+", " ", value).strip().casefold()


def problem_url(value):
    if not value:
        return None
    try:
        parsed = urlsplit(value)
        host = (parsed.hostname or "").removeprefix("www.")
    except ValueError:
        return value
    return (host, parsed.path.rstrip("/")) if host else value


def sync_problems(problems, existing):
    by_id = defaultdict(list)
    by_url = defaultdict(list)
    by_name = defaultdict(list)

    def name_key(platform, name):
        return platform, normalize(name)

    for page in existing:
        problem_id = read_property(page, "문제 ID")
        url = problem_url(read_property(page, "문제 링크"))
        if problem_id:
            by_id[problem_id].append(page)
        if url:
            by_url[url].append(page)
        by_name[name_key(
            read_property(page, "플랫폼"), read_property(page, "문제")
        )].append(page)

    incoming_ids = Counter(problem["id"] for problem in problems)
    incoming_urls = Counter(problem_url(problem["link"]) for problem in problems)
    plans = []
    claimed = Counter()
    for problem in problems:
        problem_id = problem["id"]
        url = problem_url(problem["link"])
        if incoming_ids[problem_id] > 1 or incoming_urls[url] > 1:
            print("SKIP duplicate Git identity:", problem_id)
            continue
        matches = {
            page["id"]: page
            for page in by_id[problem_id] + by_url[url]
        }
        if not matches:
            matches = {
                page["id"]: page
                for page in by_name[name_key(problem["platform"], problem["name"])]
            }
        if len(matches) > 1:
            print("SKIP ambiguous:", problem_id)
            claimed.update(matches.keys())
            continue

        page = next(iter(matches.values()), None)
        if page:
            claimed[page["id"]] += 1
            old_id = read_property(page, "문제 ID")
            old_url = problem_url(read_property(page, "문제 링크"))
            old_platform = read_property(page, "플랫폼")
            if (
                (old_id and old_id != problem_id)
                or (old_url and old_url != url)
                or (old_platform and old_platform != problem["platform"])
            ):
                print("SKIP identity conflict:", problem_id)
                continue
        plans.append((problem, page))

    for problem, page in plans:
        if page:
            if claimed[page["id"]] != 1:
                print("SKIP shared match:", problem["id"])
                continue

            updates = {}
            if not read_property(page, "문제 ID"):
                updates["문제 ID"] = rich_text(problem["id"])
            if not read_property(page, "문제 링크"):
                updates["문제 링크"] = {"url": problem["link"]}
            if not read_property(page, "플랫폼"):
                updates["플랫폼"] = select(problem["platform"])

            was_correct = read_property(page, "결과") == "정답"
            if not was_correct:
                updates["결과"] = select("정답")
            if read_property(page, "상태") != "완료":
                updates["상태"] = {"status": {"name": "완료"}}
            if not read_property(page, "풀이일"):
                updates["풀이일"] = date_value(problem["date"])
            github = problem["github"]
            current_github = read_property(page, "GitHub 풀이")
            if github and (
                not current_github
                or current_github.startswith(f"{REPO_URL}/commit/")
            ):
                updates["GitHub 풀이"] = {"url": github}

            if updates:
                print("UPDATE:", problem["id"])
                if not DRY_RUN:
                    update_page(page["id"], updates)
            continue

        properties = {
            "문제": title(problem["name"]),
            "문제 ID": rich_text(problem["id"]),
            "플랫폼": select(problem["platform"]),
            "난이도": select(problem["difficulty"]),
            "풀이일": date_value(problem["date"]),
            "결과": select("정답"),
            "상태": {"status": {"name": "완료"}},
            "문제 링크": {"url": problem["link"]},
        }
        if problem["github"]:
            properties["GitHub 풀이"] = {"url": problem["github"]}

        print("CREATE:", problem["id"])

        if not DRY_RUN:
            create_page(PROBLEM_DS, properties)


# 6. Daily calendar synchronization

def sync_daily():
    problems = query_all(PROBLEM_DS)
    daily = query_all(DAILY_DS)

    grouped = defaultdict(list)

    for page in problems:
        solved_date = read_property(page, "풀이일")
        result = read_property(page, "결과")

        if solved_date and result == "정답":
            grouped[solved_date].append(page["id"])

    existing = {}

    for page in daily:
        day = read_property(page, "날짜")

        if day in existing:
            raise RuntimeError(
                f"Duplicate daily record: {day}"
            )

        existing[day] = page

    for day in sorted(grouped):
        ids = sorted(set(grouped[day]))

        if len(ids) > 100:
            raise RuntimeError(
                f"Relation limit exceeded: {day}"
            )

        count = len(ids)
        page = existing.get(day)

        properties = {
            "풀이 수": title(f"{count}문제"),
            "날짜": date_value(day),
            "풀이 문제": {
                "relation": [
                    {"id": page_id} for page_id in ids
                ]
            },
        }

        if page:
            current_ids = {
                item["id"]
                for item in read_property(page, "풀이 문제") or []
            }

            current_title = read_property(page, "풀이 수")

            if (
                current_title == f"{count}문제"
                and current_ids == set(ids)
            ):
                continue

            print("DAILY UPDATE:", day, count)

            if not DRY_RUN:
                update_page(page["id"], properties)

        else:
            print("DAILY CREATE:", day, count)

            if not DRY_RUN:
                create_page(DAILY_DS, properties)


# 7. Main

def main():
    print("Dry run:", DRY_RUN)

    problems = parse_history()
    print("Unique Git problems:", len(problems))

    existing = query_all(PROBLEM_DS)
    print("Existing Notion problems:", len(existing))

    sync_problems(problems, existing)

    if DRY_RUN:
        print("Daily preview uses existing Notion rows only.")
    sync_daily()

    print("Synchronization completed")


if __name__ == "__main__":
    main()
