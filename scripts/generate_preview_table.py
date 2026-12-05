#!/usr/bin/env python3
"""Generate PREVIEW_table.md with links to submitted layout repositories."""

import argparse
import json
import os
from html import escape
from pathlib import Path
from typing import Any


DEFAULT_MANIFEST = Path("project/manifest.json")
DEFAULT_OUTPUT = Path("PREVIEW_table.md")
DEFAULT_IMAGE_BASE_URL = "https://opensusi.github.io/OpenSUSI_MPW_TR2026/images/mpw"


def default_repository() -> tuple[str, str]:
    repository = os.environ.get("GITHUB_REPOSITORY", "H-Ojiro/OpenSUSI_MPW_TR2026")
    if "/" not in repository:
        raise ValueError(f"Expected owner/repository, got: {repository}")
    return tuple(repository.split("/", 1))


def layout_href(
    entry: dict[str, Any],
    repo_owner: str,
    repo_name: str,
    branch: str,
) -> str:
    """Use the MPW submission folder for system tiles and source repo for users."""
    if entry.get("type") in {"teg", "fill"}:
        return (
            f"https://github.com/{repo_owner}/{repo_name}/tree/{branch}/"
            "users/000_system"
        )

    source_repo = entry.get("sourceRepo") or entry.get("normalizedRepoName")
    if source_repo:
        return f"https://github.com/{source_repo}"

    # Fall back to the submission directory if the manifest has no source repo.
    gds_file = Path(str(entry.get("gdsFile", "")))
    if gds_file.parts:
        return (
            f"https://github.com/{repo_owner}/{repo_name}/tree/{branch}/"
            f"{gds_file.parent.as_posix()}"
        )
    return f"https://github.com/{repo_owner}/{repo_name}"


def generate_preview_table(
    manifest: dict[str, Any],
    repo_owner: str,
    repo_name: str,
    branch: str,
    image_base_url: str = DEFAULT_IMAGE_BASE_URL,
) -> str:
    grid = manifest.get("grid", {})
    cols, rows = int(grid.get("x", 8)), int(grid.get("y", 8))

    entries = {
        (int(entry["col"]), int(entry["row"])): entry
        for entry in manifest.get("entries", [])
        if entry.get("type") in {"teg", "user", "fill"}
        and entry.get("col") is not None
        and entry.get("row") is not None
    }

    lines = ["<p>"]
    for row in range(rows):
        tiles: list[str] = []
        for col in range(cols):
            entry = entries.get((col, row))
            if entry is None:
                continue

            href = layout_href(entry, repo_owner, repo_name, branch)
            image = f"{image_base_url}/preview-{row}-{col}.png"
            alt = f"Layout tile ({col},{row})"
            tiles.append(
                f'<a href="{escape(href, quote=True)}">'
                f'<img src="{escape(image, quote=True)}" width="12.5%" '
                f'alt="{escape(alt, quote=True)}"></a>'
            )

        lines.append("".join(tiles) + ("<br>" if row < rows - 1 else ""))

    lines.append("</p>")
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    repo_owner, repo_name = default_repository()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--repo-owner", default=repo_owner)
    parser.add_argument("--repo-name", default=repo_name)
    parser.add_argument(
        "--branch",
        default=os.environ.get("GITHUB_REF_NAME", "reticle-link"),
    )
    parser.add_argument("--image-base-url", default=DEFAULT_IMAGE_BASE_URL)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.manifest.is_file():
        raise FileNotFoundError(f"manifest not found: {args.manifest}")

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    markdown = generate_preview_table(
        manifest=manifest,
        repo_owner=args.repo_owner,
        repo_name=args.repo_name,
        branch=args.branch,
        image_base_url=args.image_base_url.rstrip("/"),
    )
    args.output.write_text(markdown, encoding="utf-8")

    print(f"manifest : {args.manifest}")
    print(f"output   : {args.output}")
    print(f"repo     : {args.repo_owner}/{args.repo_name}")
    print(f"branch   : {args.branch}")
    print("DONE")


if __name__ == "__main__":
    main()
