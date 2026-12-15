
import json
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


def create_page(data_source_id, properties, *, children=None):
    payload = {
        "parent": {
            "type": "data_source_id",
            "data_source_id": data_source_id,
        },
        "properties": properties,
    }
    if children is not None:
        payload["children"] = children
        if len(json.dumps(payload)) > 500_000:
            print("Solution exceeds Notion request limit:", properties["문제 ID"])
            payload["children"] = problem_blocks()
    return notion("POST", "/pages", payload)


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
    # Decode bytes directly so committed CRLF line endings survive.
    return subprocess.check_output(["git", *args]).decode("utf-8")


LANGUAGES = {
    ".py": "python", ".java": "java", ".cpp": "c++",
    ".c": "c", ".js": "javascript", ".sql": "sql",
}


def problem_paths(ref):
    platforms = {
        "백준": "baekjoon",
        "프로그래머스": "programmers",
        "LeetCode": "leetcode",
    }
    readmes = defaultdict(list)
    solutions = defaultdict(list)
    for entry in git("ls-tree", "-r", "-z", ref).split("\0"):
        if not entry.startswith("100"):  # Only regular files, never symlinks.
            continue
        _, path = entry.split("\t", 1)
        parts = path.split("/")
        if len(parts) < 3:
            continue
        platform = platforms.get(parts[0])
        match = re.match(r"^(\d+)[.\-\s]+", parts[-2])
        if platform and match:
            key = f"{platform}:{int(match.group(1))}"
            if parts[-1] == "README.md":
                readmes[key].append(path)
            elif path.endswith(tuple(LANGUAGES)):
                solutions[key].append(path)
    return readmes, solutions


def problem_blocks(source="", language="plain text"):
    def text(value):
        return {"type": "text", "text": {"content": value}}

    def heading(label):
        return {"object": "block", "type": "heading_2",
                "heading_2": {"rich_text": [text(label)]}}

    def code(rich_text):
        return {"object": "block", "type": "code",
                "code": {"language": language, "rich_text": rich_text}}

    # 1,000 Unicode characters fit even when each takes two UTF-16 units.
    parts = [text(source[i:i + 1000]) for i in range(0, len(source), 1000)]
    blocks = [heading("My Code")]
    for i in range(0, max(1, len(parts)), 100):
        blocks.append(code(parts[i:i + 100]))
    return blocks + [heading("Optimized Solution"), code([])]


def solution_blocks(problem):
    paths = problem.get("solution_paths", [])
    if len(paths) != 1:
        print("Expected one solution:", problem["id"], len(paths))
        return problem_blocks()
    path = paths[0]
    try:
        source = git("show", f'{problem["git_ref"]}:{path}')
    except (subprocess.CalledProcessError, UnicodeError):
        print("Unreadable solution:", path)
        return problem_blocks()
    if len(source) > 500_000 or "\0" in source:
        print("Oversized or binary solution:", path)
        return problem_blocks()
    return problem_blocks(source, LANGUAGES["." + path.rsplit(".", 1)[1]])



# Algorithm taxonomy shared with Notion: 39 canonical types.
# Programmers uses a curated problem-ID map; unknown IDs remain unclassified.
# Known LeetCode IDs use representative topics; unknown IDs query topic metadata.
TYPE_BY_ID = {
    "programmers:92334": ["해시","문자열"],
    "programmers:131127": ["해시","슬라이딩 윈도우"],
    "programmers:42577": ["해시","문자열","정렬"],
    "programmers:42576": ["해시"],
    "programmers:42586": ["큐","구현"],
    "programmers:42578": ["해시","조합론"],
    "programmers:12973": ["스택","문자열"],
    "programmers:12909": ["스택","문자열"],
    "programmers:87389": ["수학","완전탐색"],
    "programmers:70128": ["배열","수학"],
    "programmers:77884": ["수학","정수론"],
    "programmers:12946": ["재귀","분할 정복"],
    "programmers:12931": ["수학","문자열"],
    "programmers:12916": ["문자열"],
    "programmers:76501": ["배열","수학"],
    "programmers:86051": ["배열","수학"],
    "programmers:134240": ["문자열","구현"],
    "programmers:12906": ["스택","배열"],
    "programmers:87946": ["완전탐색","백트래킹"],
    "programmers:135808": ["정렬","그리디"],
    "programmers:68935": ["수학","구현"],
    "programmers:1845": ["해시","집합"],
    "programmers:72410": ["문자열","구현"],
    "programmers:12982": ["그리디","정렬"],
    "programmers:42862": ["그리디"],
    "programmers:12930": ["문자열","구현"],
    "programmers:64061": ["스택","시뮬레이션"],
    "programmers:131705": ["완전탐색","조합론"],
    "programmers:67256": ["구현","시뮬레이션"],
    "programmers:81301": ["문자열","구현"],
    "programmers:12915": ["문자열","정렬"],
    "programmers:340199": ["구현","시뮬레이션"],
    "programmers:42889": ["정렬","구현"],
    "programmers:12912": ["수학"],
    "programmers:42747": ["정렬"],
    "programmers:17686": ["문자열","정렬"],
    "programmers:42746": ["정렬","문자열"],
    "leetcode:238": ["배열","누적합"],
    "leetcode:347": ["해시","힙","정렬"],
    "leetcode:49": ["해시","문자열","정렬"],
    "leetcode:217": ["배열","해시","정렬"],
    "leetcode:242": ["해시","문자열","정렬"],
    "leetcode:1": ["배열","해시"],
}

BAEKJOON_TAGS = {
    "브루트포싱": "완전탐색",
    "브루트포스": "완전탐색",
    "너비 우선 탐색": "BFS",
    "깊이 우선 탐색": "DFS",
    "그래프 이론": "그래프",
    "그래프 탐색": "그래프",
    "그리디 알고리즘": "그리디",
    "다이나믹 프로그래밍": "동적 계획법",
    "해시를 사용한 집합과 맵": "해시",
    "집합과 맵": "집합",
    "스택": "스택",
    "큐": "큐",
    "덱": "덱",
    "이분 탐색": "이분 탐색",
    "이진 탐색": "이분 탐색",
    "에라토스테네스의 체": "소수 판정",
    "임의 정밀도 / 큰 수 연산": "수학",
    "사칙연산": "수학",
    "누적 합": "누적합",
    "누적합": "누적합",
    "우선순위 큐": "힙",
    "분리 집합": "유니온 파인드",
    "최소 스패닝 트리": "최소 신장 트리",
    "최소 신장 트리": "최소 신장 트리",
    "위상 정렬": "위상 정렬",
    "입출력": "구현",
    "비트마스킹": "비트 연산",
    "피타고라스 정리": "기하학",
    "문자열 매칭": "문자열 매칭",
    "덱을 이용한 구간 최댓값 트릭": "덱",
    "연결 리스트": "연결 리스트",
}

LEETCODE_TAGS = {
    "array": "배열",
    "hash-table": "해시",
    "string": "문자열",
    "sorting": "정렬",
    "math": "수학",
    "prefix-sum": "누적합",
    "stack": "스택",
    "queue": "큐",
    "monotonic-stack": "스택",
    "monotonic-queue": "덱",
    "heap-priority-queue": "힙",
    "bucket-sort": "정렬",
    "counting-sort": "정렬",
    "binary-search": "이분 탐색",
    "two-pointers": "투 포인터",
    "sliding-window": "슬라이딩 윈도우",
    "greedy": "그리디",
    "dynamic-programming": "동적 계획법",
    "depth-first-search": "DFS",
    "breadth-first-search": "BFS",
    "graph": "그래프",
    "tree": "트리",
    "binary-tree": "트리",
    "binary-search-tree": "트리",
    "backtracking": "백트래킹",
    "recursion": "재귀",
    "divide-and-conquer": "분할 정복",
    "bit-manipulation": "비트 연산",
    "linked-list": "연결 리스트",
    "matrix": "배열",
    "trie": "트라이",
    "simulation": "시뮬레이션",
    "union-find": "유니온 파인드",
    "shortest-path": "최단 경로",
    "minimum-spanning-tree": "최소 신장 트리",
    "topological-sort": "위상 정렬",
    "memoization": "동적 계획법",
    "number-theory": "정수론",
    "combinatorics": "조합론",
    "geometry": "기하학",
    "string-matching": "문자열 매칭",
    "enumeration": "완전탐색",
}

ALLOWED_TYPES = {
    "배열", "해시", "스택", "큐", "덱", "힙", "연결 리스트", "트리", "그래프", "트라이", "집합",
    "정렬", "이분 탐색", "완전탐색",
    "그리디", "동적 계획법", "DFS", "BFS", "백트래킹", "분할 정복", "최단 경로", "유니온 파인드", "최소 신장 트리", "위상 정렬",
    "투 포인터", "슬라이딩 윈도우", "누적합", "재귀", "비트 연산", "시뮬레이션", "구현",
    "문자열", "문자열 매칭", "정규표현식",
    "수학", "정수론", "조합론", "기하학", "소수 판정",
}


def read_baekjoon_types(problem):
    path = problem.get("readme_path")
    if not path:
        return []
    try:
        markdown = git("show", f'{problem["git_ref"]}:{path}')
    except (subprocess.CalledProcessError, UnicodeError):
        return []
    section = re.search(
        r"^###\s+분류[ \t]*\n([\s\S]*?)(?=^###\s|\Z)",
        markdown, re.MULTILINE,
    )
    if not section:
        return []
    raw = re.split(r"[,\n]", section.group(1))
    return [BAEKJOON_TAGS.get(tag.strip(), tag.strip()) for tag in raw]


def read_leetcode_types(problem):
    slug = urlsplit(problem["link"]).path.strip("/").split("/")[-1]
    if not slug:
        return []
    try:
        # Use a separate request: never forward the Notion Authorization header.
        response = requests.post(
            "https://leetcode.com/graphql/",
            json={
                "query": "query questionTopics($titleSlug: String!) { question(titleSlug: $titleSlug) { topicTags { slug } } }",
                "variables": {"titleSlug": slug},
            },
            headers={"Referer": f"https://leetcode.com/problems/{slug}/"},
            timeout=5,
        )
        response.raise_for_status()
        question = (response.json().get("data") or {}).get("question") or {}
        return [
            LEETCODE_TAGS[tag["slug"]]
            for tag in question.get("topicTags") or []
            if tag.get("slug") in LEETCODE_TAGS
        ]
    except (requests.RequestException, ValueError, TypeError, AttributeError):
        print("Topic metadata unavailable:", problem["id"])
        return []


def resolve_types(problem):
    key = problem["id"]
    if key in TYPE_BY_ID:
        types = TYPE_BY_ID[key]
    elif problem["platform"] == "Baekjoon":
        types = read_baekjoon_types(problem)
    elif problem["platform"] == "LeetCode":
        types = read_leetcode_types(problem)
    else:
        types = []
    tags = list(dict.fromkeys(t for t in types if t in ALLOWED_TYPES))[:3]
    if not tags:
        print("TYPE UNCLASSIFIED:", key)
    return tags


def multi_select(values):
    return {"multi_select": [{"name": value} for value in values]}


def parse_history():
    ref = "HEAD" if os.getenv("GITHUB_ACTIONS") == "true" else "main"
    readmes, solutions = problem_paths(ref)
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
            if not path.endswith(tuple(LANGUAGES)):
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
        problem["solution_paths"] = solutions.get(key, [])
        problem["github"] = None
        problem["git_ref"] = ref
        problem["readme_path"] = paths[0] if len(paths) == 1 else None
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

            # Never overwrite an existing manual or automatic classification.
            if not read_property(page, "유형"):
                types = resolve_types(problem)
                if types:
                    updates["유형"] = multi_select(types)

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

        types = resolve_types(problem)
        if types:
            properties["유형"] = multi_select(types)

        print("CREATE:", problem["id"])

        if not DRY_RUN:
            create_page(PROBLEM_DS, properties, children=solution_blocks(problem))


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
