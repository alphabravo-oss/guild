"""The handoff of a sealed spec whose spec.json gives no values."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

FORGE = Path(__file__).resolve().parents[2] / "scripts" / "forge"


@pytest.mark.parametrize("content", ["[1, 2]", '"x"', "5", "not json"])
def test_a_spec_json_that_is_not_an_object_falls_back_to_the_directory_name(tmp_path, content):
    sdir = tmp_path / "forge-specs" / "demo-thing"
    sdir.mkdir(parents=True)
    (sdir / "spec.md").write_text("- **FR-001** x\n", encoding="utf-8")
    (sdir / "spec.json").write_text(content, encoding="utf-8")
    result = subprocess.run(
        [str(FORGE),"--root", str(tmp_path), "handoff", "--dir", "forge-specs/demo-thing"],
        capture_output=True, text=True, timeout=60,
    )
    out = json.loads(result.stdout)
    assert out["ok"], out
    assert '/foundry:start "demo-thing" --spec forge-specs/demo-thing/spec.md' in out["text"]
