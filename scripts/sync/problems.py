import re
import unicodedata
from collections import Counter, defaultdict
from urllib.parse import urlsplit

import config
from notion.blocks import problem_blocks
from notion.client import (
    create_page, date_value, multi_select, read_property, rich_text, select,
    title, update_page,
)
from parser.classification import resolve_types
from parser.git_parser import read_solution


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


def plan_problem_matches(problems, existing):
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

    # Check all claims before writing, including ambiguous and conflicting rows.
    for problem, page in plans:
        if page and claimed[page["id"]] != 1:
            print("SKIP shared match:", problem["id"])
            continue
        yield problem, page


def build_update_properties(problem, page):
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
        or current_github.startswith(f"{config.REPO_URL}/commit/")
    ):
        updates["GitHub 풀이"] = {"url": github}

    # Never overwrite an existing manual or automatic classification.
    if not read_property(page, "유형"):
        types = resolve_types(problem)
        if types:
            updates["유형"] = multi_select(types)
    return updates


def build_create_properties(problem):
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
    return properties


def sync_problems(problems, existing):
    for problem, page in plan_problem_matches(problems, existing):
        if page:
            updates = build_update_properties(problem, page)
            if updates:
                print("UPDATE:", problem["id"])
                if not config.DRY_RUN:
                    update_page(page["id"], updates)
            continue

        properties = build_create_properties(problem)
        print("CREATE:", problem["id"])
        if not config.DRY_RUN:
            children = problem_blocks(*read_solution(problem))
            create_page(config.PROBLEM_DS, properties, children=children)
