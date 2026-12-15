import re
import subprocess
from urllib.parse import urlsplit

import requests

from parser import git_parser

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
        markdown = git_parser.git("show", f'{problem["git_ref"]}:{path}')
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
