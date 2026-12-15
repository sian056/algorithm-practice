import os
import re
import subprocess
from collections import defaultdict
from datetime import datetime
from urllib.parse import quote

from config import KST, LANGUAGES, REPO_URL, START_DATE


def git(*args):
    # Decode bytes directly so committed CRLF line endings survive.
    return subprocess.check_output(["git", *args]).decode("utf-8")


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


def read_solution(problem):
    paths = problem.get("solution_paths", [])
    if len(paths) != 1:
        print("Expected one solution:", problem["id"], len(paths))
        return "", "plain text"
    path = paths[0]
    try:
        source = git("show", f'{problem["git_ref"]}:{path}')
    except (subprocess.CalledProcessError, UnicodeError):
        print("Unreadable solution:", path)
        return "", "plain text"
    if len(source) > 500_000 or "\0" in source:
        print("Oversized or binary solution:", path)
        return "", "plain text"
    return source, LANGUAGES["." + path.rsplit(".", 1)[1]]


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
