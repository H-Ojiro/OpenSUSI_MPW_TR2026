#!/usr/bin/env python3
# ----- ------ ----- ----- ------ ----- ----- ------ -----
# OpenSUSI MPW helper
# LICENSE: Apache License Version 2.0
# ----- ------ ----- ----- ------ ----- ----- ------ -----


import argparse
import json
import os
import re
from html import escape
from pathlib import Path
from typing import Any


DEFAULT_MANIFEST = Path("project/manifest.json")
DEFAULT_OUTPUT = Path("USERS_table.md")
DEFAULT_IMAGE_BASE_URL = (
    "https://opensusi.github.io/OpenSUSI_MPW_TR2026/images/mpw"
)


def normalize_string(value: Any, default: str = "-") -> str:
    normalized = str(value).strip() if value is not None else ""
    return normalized or default


def order_id_to_dir_name(order_id: Any) -> str:
    value = normalize_string(order_id, default="")
    match = re.fullmatch(
        r"ORD-20([0-9]{2})([0-9]{2})([0-9]{2})-(.+)",
        value,
    )
    if not match:
        return value
    year, month, day, suffix = match.groups()
    return f"ORD-{year}{month}{day}-{suffix}"


def get_default_repo() -> tuple[str, str]:
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" in repository:
        return tuple(repository.split("/", 1))
    return "H-Ojiro", "OpenSUSI_MPW_TR2026"


def filter_entries(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        entry
        for entry in manifest.get("entries", [])
        if entry.get("type") in {"teg", "user", "fill"}
        and entry.get("row") is not None
        and entry.get("col") is not None
    ]


def sort_entries(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        entries,
        key=lambda entry: (int(entry["row"]), int(entry["col"])),
    )


def entry_label(entry: dict[str, Any]) -> str:
    entry_type = entry.get("type", "")
    if entry_type == "teg":
        title = "TEG"
    elif entry_type == "fill":
        title = "EMPTY"
    else:
        title = normalize_string(entry.get("githubId"))

    top = normalize_string(entry.get("gdsTopCell"))
    run_id = normalize_string(entry.get("sourceRunId"))
    row, col = int(entry["row"]), int(entry["col"])

    return (
        f"{title} — {top} — Run: {run_id} "
        f"— Tile: ({col},{row})"
    )


def entry_repo_path(entry: dict[str, Any]) -> str:
    if entry.get("type") in {"teg", "fill"}:
        return "users/000_system"

    github_id = normalize_string(entry.get("githubId"))
    order_dir = order_id_to_dir_name(entry.get("orderId"))
    return f"users/{github_id}/{order_dir}"


def generate_users_table(
    manifest: dict[str, Any],
    repo_owner: str,
    repo_name: str,
    branch: str,
    image_base_url: str = DEFAULT_IMAGE_BASE_URL,
) -> str:
    entries = sort_entries(filter_entries(manifest))
    by_row: dict[int, list[dict[str, Any]]] = {}

    for entry in entries:
        by_row.setdefault(int(entry["row"]), []).append(entry)

    lines = ["<p>"]

    for row in sorted(by_row):
        row_entries = sorted(
            by_row[row],
            key=lambda entry: int(entry["col"]),
        )
        links: list[str] = []

        for entry in row_entries:
            row_num, col = int(entry["row"]), int(entry["col"])
            target = (
                f"https://github.com/{repo_owner}/{repo_name}/tree/{branch}/"
                f"{entry_repo_path(entry)}"
            )
            image = f"{image_base_url}/users-{row_num}-{col}.svg"
            alt = escape(entry_label(entry), quote=True)

            links.append(
                f'<a href="{escape(target, quote=True)}">'
                f'<img src="{escape(image, quote=True)}" '
                f'width="12.5%" alt="{alt}"></a>'
            )

        is_last_row = row == max(by_row)
        lines.append(
            "".join(links)
            + ("" if is_last_row else "<br>")
        )

    lines.append("</p>")
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    repo_owner, repo_name = get_default_repo()

    parser = argparse.ArgumentParser(
        description="Generate USERS_table.md from project/manifest.json"
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST,
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
    )
    parser.add_argument(
        "--repo-owner",
        default=repo_owner,
    )
    parser.add_argument(
        "--repo-name",
        default=repo_name,
    )
    parser.add_argument(
        "--branch",
        default=os.environ.get("GITHUB_REF_NAME", "reticle-link"),
    )
    parser.add_argument(
        "--image-base-url",
        default=DEFAULT_IMAGE_BASE_URL,
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not args.manifest.exists():
        raise FileNotFoundError(f"manifest not found: {args.manifest}")

    manifest = json.loads(
        args.manifest.read_text(encoding="utf-8")
    )
    output = generate_users_table(
        manifest=manifest,
        repo_owner=args.repo_owner,
        repo_name=args.repo_name,
        branch=args.branch,
        image_base_url=args.image_base_url.rstrip("/"),
    )
    args.output.write_text(output, encoding="utf-8")

    print(f"manifest : {args.manifest}")
    print(f"output   : {args.output}")
    print(f"repo     : {args.repo_owner}/{args.repo_name}")
    print(f"branch   : {args.branch}")
    print("DONE")


if __name__ == "__main__":
    main()
