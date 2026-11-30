"""The nine-step pipeline and external stage maps (T016)."""

from __future__ import annotations

from pathlib import Path

import pytest

from semantica.workbench.domain import pipeline as pl
from semantica.workbench.domain.pipeline import (
    CAPABILITIES,
    PIPELINE,
    STEP_NUMBERS,
    SUPPORTED,
    StageMapError,
    load_stage_map,
)

#: research.md R7, transcribed: (seq, name, executor, capability).
GOLDEN = [
    (1, "多源萃取", "工具", SUPPORTED),
    (2, "语义标准化", "模型，或无密钥的规则方法", "partial"),
    (3, "术语归一", "人 + 工具（30–50 条人工种子别名）", SUPPORTED),
    (4, "冲突去重", "工具；关键字段由人裁决", "partial"),
    (5, "本体建模", "工具（确定性）或模型", SUPPORTED),
    (6, "规则推理与审计", "推理器 + 审计模型", "manual"),
    (7, "建图与校验", "工具；领域专家评审", "partial"),
    (8, "场景测试", "人（黄金案例）+ 模型", "partial"),
    (9, "资产入库", "工具", SUPPORTED),
]


def test_the_pipeline_is_the_methodologys_nine_steps() -> None:
    assert [(s.seq, s.name, s.executor, s.capability) for s in PIPELINE] == GOLDEN
    assert STEP_NUMBERS == {i: GOLDEN[i - 1][1] for i in range(1, 10)}
    assert all(s.capability in CAPABILITIES for s in PIPELINE)
    assert all(s.exit_criterion and s.workbench_landing for s in PIPELINE)
    assert [s.capability for s in PIPELINE].count(
        "manual"
    ) == 1, "no capability is overstated"


def _write(tmp_path: Path, text: str) -> str:
    (tmp_path / "stage_map.yaml").write_text(text, encoding="utf-8")
    return text


GOOD = """\
methodology: Example Method
version: "1.0"
source: "https://example.org/method (a stand-in, not a real organisation)"
stages:
  - {stage: Discover, steps: [1, 2]}
  - {stage: Model, steps: [3, 4, 5]}
  - {stage: Verify, steps: [7]}
  - {stage: Hand over, steps: []}
  - {stage: Out of scope, steps: [none]}
uncovered: [6, 8, 9]
"""


def test_a_well_formed_stage_map_loads(tmp_path: Path) -> None:
    stage_map = load_stage_map(_write(tmp_path, GOOD))
    assert stage_map.methodology == "Example Method"
    assert [(s.stage, s.steps) for s in stage_map.stages] == [
        ("Discover", (1, 2)),
        ("Model", (3, 4, 5)),
        ("Verify", (7,)),
        ("Hand over", ()),
        ("Out of scope", ()),
    ]
    assert stage_map.covered_steps() == {1, 2, 3, 4, 5, 7}


BAD_MAPS = {
    "missing-key": GOOD.replace(
        'source: "https://example.org/method (a stand-in, not a real organisation)"\n',
        "",
    ),
    "unknown-key": GOOD + "extra: 1\n",
    "dup-stage": GOOD.replace(
        "  - {stage: Verify, steps: [7]}\n", "  - {stage: Model, steps: [7]}\n"
    ),
    # an unknown step added next to valid ones: coverage is undisturbed, so only
    # the step-number check can refuse this map
    "bad-step": GOOD.replace("steps: [1, 2]", "steps: [1, 2, 11]"),
    "uncovered-missing": GOOD.replace("uncovered: [6, 8, 9]", "uncovered: [6, 8]"),
    "uncovered-overlap": GOOD.replace(
        "uncovered: [6, 8, 9]", "uncovered: [6, 8, 9, 7]"
    ),
    "stage-extra-key": GOOD.replace(
        "{stage: Discover, steps: [1, 2]}", "{stage: Discover, steps: [1, 2], note: x}"
    ),
    "stage-missing-key": GOOD.replace(
        "{stage: Discover, steps: [1, 2]}", "{stage: Discover}"
    ),
    "empty-stages": GOOD.replace(
        "stages:\n  - {stage: Discover, steps: [1, 2]}\n", "stages:\n"
    ),
    "empty-name": GOOD.replace(
        "{stage: Verify, steps: [7]}", "{stage: '', steps: [7]}"
    ),
    "not-a-list": GOOD.replace("uncovered: [6, 8, 9]", "uncovered: 6"),
    "bool-step": GOOD.replace("steps: [1, 2]", "steps: [true, 2]"),
    "yaml-error": GOOD + "\n  - {stage: broken\n",
}


@pytest.mark.parametrize("case", sorted(BAD_MAPS))
def test_malformed_stage_maps_are_errors(tmp_path: Path, case: str) -> None:
    with pytest.raises(StageMapError):
        load_stage_map(_write(tmp_path, BAD_MAPS[case]))


def test_bytes_and_text_load_the_same(tmp_path: Path) -> None:
    text = _write(tmp_path, GOOD)
    assert load_stage_map(text) == load_stage_map(text.encode("utf-8"))


def test_no_stage_map_ships_and_one_would_have_to_be_citable() -> None:
    """(C-004, D-10) No map ships: the 13→9 map of D-09 has no owner yet (open
    question in the reasons canvas). Every shipped map would have to carry a
    public `source:` and would be refused here if it named a real organisation."""
    maps_dir = Path(pl.__file__).parents[1] / "policy" / "stage_maps"
    shipped = sorted(maps_dir.glob("*.yaml")) if maps_dir.is_dir() else []
    assert shipped == [], shipped
    # What the check will do once a map exists: a stand-in source is fine, a
    # named company is not.
    assert "example.org" in GOOD
    assert "Acme" not in GOOD and "Globex" not in GOOD
