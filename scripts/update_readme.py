#!/usr/bin/env python3
import re
from pathlib import Path

README_PATH = Path("README.md")

# Mapping of section headings to their corresponding markdown table files
SECTIONS = {
    "OpenSUSI MPW Users Layout": Path("USERS_table.md"),
    "OpenSUSI MPW Layout Preview (Layer 20/0)": Path("PREVIEW_table.md"),
}

def main():
    content = README_PATH.read_text(encoding="utf-8")

    for heading, table_path in SECTIONS.items():
        if not table_path.exists():
            raise FileNotFoundError(f"Linked file not found: {table_path}")

        replacement_text = table_path.read_text(encoding="utf-8").strip()

        # Matches the heading, the link line in between, and the <p>...</p> block
        pattern = re.compile(
            rf"(###\s+{re.escape(heading)}\s*\n+.*?\n+)<p>.*?</p>",
            re.DOTALL,
        )

        content, count = pattern.subn(
            lambda m: f"{m.group(1)}{replacement_text}",
            content,
            count=1,
        )

        if count == 0:
            print(f"Warning: Could not find <p>...</p> block under '{heading}'")
        else:
            print(f"Replaced <p>...</p> under '{heading}' with {table_path}")

    README_PATH.write_text(content, encoding="utf-8")

if __name__ == "__main__":
    main()