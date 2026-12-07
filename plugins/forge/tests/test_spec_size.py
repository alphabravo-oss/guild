"""scripts/spec-size.py: the spec sized against one builder's budget."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = PLUGIN_ROOT / "scripts" / "spec-size.py"
TROWEL = PLUGIN_ROOT.parent / "trowel" / "scripts"

SPEC = """---
spec_format_version: v2.1
---

# Spec

## Functional Requirements

- **FR-001** [from A-001]: "one"
- **FR-002** [from A-002]: "two", see FR-001

| ID | statement |
|---|---|
| GI-001 | stays generic |

### US-001: a story

```
- **FR-900** in a code fence is not a requirement
```

## Appendix: Interview Transcript

## A-001
one

- **FR-777** inside the appendix is not a requirement
"""


def _load():
    spec = importlib.util.spec_from_file_location("spec_size", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_estimate_counts_defined_ids_outside_fences_and_the_appendix():
    assert _load().estimate_ids(SPEC) == ["FR-001", "FR-002", "GI-001", "US-001"]


def test_without_trowel_only_the_new_code_measure_is_estimated(tmp_path):
    mod = _load()
    spec = tmp_path / "spec.md"
    spec.write_text(SPEC, encoding="utf-8")
    size = mod.with_ratios(mod.measure(spec, tmp_path, tmp_path / "no" / "forge"))
    assert size["source"] == "estimate"
    assert size["requirements"] == 4 and size["new"] == 100 and size["fits"] is True
    assert size["entries"] is None and size["times_budget"] == {"new": 0.05}


def test_cli_prints_a_summary_writes_json_and_exits_zero_when_over_budget(tmp_path):
    spec = tmp_path / "spec.md"
    spec.write_text("# Spec\n\n" + "\n".join(f"- **FR-{n:03d}**: thing {n}" for n in range(1, 201)), encoding="utf-8")
    out = tmp_path / "size.json"
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(spec), "--root", str(tmp_path), "--json", str(out)],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    size = json.loads(out.read_text())
    assert size["requirements"] == 200 and size["fits"] is False
    assert size["new_times_budget"] > 2
    assert "200 requirements" in result.stdout and "over one builder's budget" in result.stdout


def test_constants_and_counts_match_trowel_when_it_is_beside_forge(tmp_path):
    """The fallback estimate must not drift from the measure a build will take."""
    if not (TROWEL / "gates.py").is_file():
        import pytest
        pytest.skip("trowel is not beside forge in this checkout")
    mod = _load()
    gates = (TROWEL / "gates.py").read_text(encoding="utf-8")
    for name in ("MAX_ENTRIES", "MAX_READ_LOC", "MAX_NEW_LOC", "HEADROOM", "NEW_LOC_PER_REQUIREMENT"):
        value = re.search(rf"^{name} = ([\d.]+)", gates, re.MULTILINE).group(1)
        assert float(value) == float(getattr(mod, name)), name
    assert mod.ID_TOKEN in (TROWEL / "common.py").read_text(encoding="utf-8")
    spec = tmp_path / "spec.md"
    spec.write_text(SPEC, encoding="utf-8")
    measured = mod.measure(spec, tmp_path, PLUGIN_ROOT)
    assert measured["source"] == "trowel"
    assert measured["requirements"] == len(mod.estimate_ids(SPEC))
