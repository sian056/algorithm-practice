import json
import time

import requests

from config import BASE_URL, NOTION_VERSION, TOKEN
from notion.blocks import problem_blocks

session = requests.Session()
session.headers.update({
    "Authorization": f"Bearer {TOKEN}",
    "Notion-Version": NOTION_VERSION,
    "Content-Type": "application/json",
})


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


def multi_select(values):
    return {"multi_select": [{"name": value} for value in values]}
