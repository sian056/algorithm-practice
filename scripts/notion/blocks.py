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
