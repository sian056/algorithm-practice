from collections import defaultdict

import config
from notion.client import (
    create_page, date_value, query_all, read_property, title, update_page,
)


def sync_daily():
    problems = query_all(config.PROBLEM_DS)
    daily = query_all(config.DAILY_DS)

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

            if not config.DRY_RUN:
                update_page(page["id"], properties)

        else:
            print("DAILY CREATE:", day, count)

            if not config.DRY_RUN:
                create_page(config.DAILY_DS, properties)
