import os
from zoneinfo import ZoneInfo

TOKEN = os.environ["NOTION_TOKEN"]
PROBLEM_DS = os.environ["NOTION_PROBLEM_DS_ID"]
DAILY_DS = os.environ["NOTION_DAILY_DS_ID"]

DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

BASE_URL = "https://api.notion.com/v1"
NOTION_VERSION = "2026-03-11"
REPO_URL = "https://github.com/sian056/algorithm-practice"

KST = ZoneInfo("Asia/Seoul")
START_DATE = "2026-01-01"

LANGUAGES = {
    ".py": "python", ".java": "java", ".cpp": "c++",
    ".c": "c", ".js": "javascript", ".sql": "sql",
}
