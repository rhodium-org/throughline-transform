# Copyright (c) 2026 Henry J Grech-Cini
# SPDX-License-Identifier: Apache-2.0
"""The kiro output (SR-0022): steering and an EARS spec, every word the tool's."""

from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

import pytest

from throughline_transform import markdown as md
from throughline_transform.cli import produce
from throughline_transform.kiro import to_kiro
from throughline_transform.project import TransformError, load
from throughline_transform.provenance import stated

PROVENANCE = stated("throughline-transform test", "o/r", "main", "abc123", "clean")


def _files(root: Path) -> dict[str, str]:
    graph = load(root)
    entries, name = produce(graph, root, "kiro", md.Options(), PROVENANCE)
    assert name.endswith("-kiro")
    return {path: data.decode("utf-8") for path, data in entries}


def test_steering_carries_intents_and_non_goals_as_the_tool_writes_them(plain_graph: Path):
    files = _files(plain_graph)
    assert sorted(files) == [".kiro/specs/plain-fixture/requirements.md", ".kiro/steering/intents.md", ".kiro/steering/non-goals.md"]
    intents = files[".kiro/steering/intents.md"]
    assert intents.startswith("---\ninclusion: always\n---\n")
    assert "**INT-0001 — Readers who will never open the editor** — `intent`, status `proposed`" in intents
    assert "> A graph reaches people who read documents." in intents
    assert "No second renderer" in files[".kiro/steering/non-goals.md"]


def test_each_requirement_is_ears_from_its_own_words_with_its_grounding(plain_graph: Path):
    spec = _files(plain_graph)[".kiro/specs/plain-fixture/requirements.md"]
    heads = re.findall(r"^### Requirement \d+: (\S+) — ", spec, re.M)
    assert sorted(heads) == ["SR-0001", "SR-0002", "SR-0003", "UR-0001", "UR-0002"], "every requirement, in the order tl docs writes them"
    # The statement as tl docs quotes it, its two lines joined; the template adds THE SYSTEM SHALL alone.
    assert "1. THE SYSTEM SHALL The tool writes the Markdown. A second line of text." in spec
    assert "**Source:** SR-0001 · **Grounding:** SR-0001 → UR-0001 → INT-0001" in spec
    assert "- Repository: o/r" in spec and "- Commit: abc123" in spec


def test_the_same_graph_gives_the_same_bytes(plain_graph: Path):
    assert _files(plain_graph) == _files(plain_graph)


def test_a_requirement_with_no_statement_stops_the_export_by_name(plain_graph: Path):
    graph = load(plain_graph)
    text = md.to_markdown(plain_graph, graph, replace(md.Options(), body="catalog", matrix=False, stats=False, markers=False), PROVENANCE)
    lines, skip = [], False
    for line in text.split("\n"):
        if line.startswith("**SR-0003 "):
            skip = True
        elif line.startswith("**"):
            skip = False
        if skip and line.startswith(">"):
            continue
        lines.append(line)
    with pytest.raises(TransformError, match="SR-0003"):
        to_kiro("\n".join(lines), graph, PROVENANCE, "plain-fixture")
