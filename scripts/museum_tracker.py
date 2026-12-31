"""Render the fresh survey without requesting images or running the experiment."""

import json
from collections import Counter

from artist_hand.datasets.lock import ChallengeRegistry
from artist_hand.ingestion.pilot import (
    CHALLENGE_FILE,
    REPO_ROOT,
    check_forbidden,
    eligible_candidates,
)


def load(name: str) -> dict:
    return json.loads((REPO_ROOT / name).read_text(encoding="utf-8"))


def render() -> str:
    data = load("datasets/fresh-v1/survey.json")
    config = load("configs/fresh_corpus.json")
    report = load("experiments/m2-cross-museum-followup/report.json")
    artists = report["analyses"]["artist_all_features"]["classes"]
    existing = report["corpus"]["paintings_by_artist_and_institution"]
    prior = {museum for counts in existing.values() for museum in counts}
    check_forbidden(data["candidates"], config, ChallengeRegistry.from_json(CHALLENGE_FILE))
    rows = [
        row
        for row in eligible_candidates(data)
        if row["artist_key"] in artists and row["institution"] not in prior
    ]
    if len({row["artwork_id"] for row in rows}) != len(rows):
        raise ValueError("duplicate artwork IDs in survey")
    museums = Counter(row["institution"] for row in rows)
    counts = Counter(row["artist_key"] for row in rows)
    share = max(museums.values(), default=0) / len(rows) if rows else 0
    lines = [
        "# Museum contribution tracker",
        "",
        f"Survey dated {data['surveyed_on']} · [How to contribute](../CONTRIBUTING.md)",
        "",
        "These are metadata estimates. Delivery, rights and duplicate checks still apply.",
        "The [one-off test](decisions/0006-fresh-test-protocol.md) remains on hold.",
        "",
        "| Measure | Survey | Required |",
        "| --- | ---: | ---: |",
        f"| Paintings | {len(rows)} | ≥40 |",
        f"| New museums | {len(museums)} | ≥3 |",
        f"| Largest share | {share:.1%} | ≤50% |",
        f"| Artists with four or more works | {sum(n >= 4 for n in counts.values())} | ≥5 |",
        "",
        "## New museums",
        "",
        *(f"- {museum} ({n})" for museum, n in museums.most_common()),
        "",
        "## Painters in the training set",
        "",
        "| Painter | Eligible | Additional works to reach four |",
        "| --- | ---: | ---: |",
    ]
    for key in artists:
        name = config["artists"][key]["name"]
        lines.append(f"| {name} | {counts[key]} | {max(0, 4 - counts[key])} |")
    lines += [
        "",
        "[Museum leads and access questions](surveys/2026-11-29-fresh-test-set-sources.md)",
        "",
        "Generated offline with `python -m scripts.museum_tracker > docs/museums.md`.",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(render(), end="")
