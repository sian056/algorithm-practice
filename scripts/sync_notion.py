import config
from notion.client import query_all
from parser.git_parser import parse_history
from sync.daily import sync_daily
from sync.problems import sync_problems


def main():
    print("Dry run:", config.DRY_RUN)

    problems = parse_history()
    print("Unique Git problems:", len(problems))

    existing = query_all(config.PROBLEM_DS)
    print("Existing Notion problems:", len(existing))

    sync_problems(problems, existing)

    if config.DRY_RUN:
        print("Daily preview uses existing Notion rows only.")
    sync_daily()

    print("Synchronization completed")


if __name__ == "__main__":
    main()
