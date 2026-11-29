"""The nine-step ontology modeling pipeline and external stage maps.

The pipeline is explicit configuration (research.md R7, from the methodology
documents under ``docs_zh/best-practices/``): each step names who executes
it, its exit criterion and how much of it the workbench covers. External
methodologies are attached only through a stage map that maps each of their
stages onto zero or more of these steps (D-10) — never by changing the
pipeline. Pure data plus a strict loader.

"""

from __future__ import annotations

from dataclasses import dataclass

import yaml

from semantica.workbench.domain.risk_policy import load_yaml

#: How much of a step the workbench covers.
SUPPORTED = "supported"
PARTIAL = "partial"
MANUAL = "manual"

CAPABILITIES = frozenset({SUPPORTED, PARTIAL, MANUAL})


@dataclass(frozen=True)
class PipelineStep:
    """One step of the built-in pipeline (research.md R7)."""

    seq: int
    name: str
    executor: str
    exit_criterion: str
    capability: str
    workbench_landing: str


PIPELINE: tuple[PipelineStep, ...] = (
    PipelineStep(
        1,
        "多源萃取",
        "工具",
        "无空分块、按语义边界切分",
        SUPPORTED,
        "来源探测与预览（FR-003）",
    ),
    PipelineStep(
        2,
        "语义标准化",
        "模型，或无密钥的规则方法",
        "置信度阈值、结果非空",
        PARTIAL,
        "数据驱动来源跳过；文本来源在 M4 接入",
    ),
    PipelineStep(
        3,
        "术语归一",
        "人 + 工具（30–50 条人工种子别名）",
        "一个概念一个标识",
        SUPPORTED,
        "项目术语映射表（人工权威）+ 待命名告警",
    ),
    PipelineStep(
        4,
        "冲突去重",
        "工具；关键字段由人裁决",
        "冲突清零或排队、无静默覆盖",
        PARTIAL,
        "适配层做同名冲突检测；来源间冲突不在范围",
    ),
    PipelineStep(
        5,
        "本体建模",
        "工具（确定性）或模型",
        "校验通过、能力题可答、类无环",
        SUPPORTED,
        "适配层生成 + 自有断言 + 能力题",
    ),
    PipelineStep(
        6,
        "规则推理与审计",
        "推理器 + 审计模型",
        "正反样例行为正确、审计通过",
        MANUAL,
        "M4 的双模型审计；规则推理不在范围",
    ),
    PipelineStep(
        7,
        "建图与校验",
        "工具；领域专家评审",
        "图校验与形状校验通过",
        PARTIAL,
        "快照上的 SHACL 校验（FR-031）；实例建图标「部分」",
    ),
    PipelineStep(
        8,
        "场景测试",
        "人（黄金案例）+ 模型",
        "核心案例通过",
        PARTIAL,
        "能力题核对（FR-032）；黄金案例标「部分」",
    ),
    PipelineStep(
        9,
        "资产入库",
        "工具",
        "溯源可达、往返计数一致",
        SUPPORTED,
        "提案/发布/交付包/审计",
    ),
)

#: Step numbers by name, for stage maps.
STEP_NUMBERS: dict[int, str] = {step.seq: step.name for step in PIPELINE}

NO_COUNTERPART = "none"  #: an external stage that maps to no built-in step

STAGE_MAP_KEYS = ("methodology", "version", "source", "stages")
STAGE_KEYS = ("stage", "steps")


class StageMapError(ValueError):
    """A stage map is not well-formed (the message names the spot)."""

    def __init__(self, message: str, *, path: str) -> None:
        super().__init__(f"{path}: {message}")
        self.path = path


@dataclass(frozen=True)
class ExternalStage:
    """One stage of an external methodology and the built-in steps it covers."""

    stage: str
    steps: tuple[int, ...]


@dataclass(frozen=True)
class StageMap:
    """A validated map from an external methodology onto :data:`PIPELINE`."""

    methodology: str
    version: str
    source: str
    stages: tuple[ExternalStage, ...]

    def covered_steps(self) -> frozenset[int]:
        """Built-in steps that at least one external stage covers."""
        return frozenset(seq for stage in self.stages for seq in stage.steps)


def load_stage_map(data: bytes | str, *, path: str = "<stage_map>") -> StageMap:
    """Validate a stage map given as text or bytes (the caller reads the file).

    Every external stage maps to zero or more built-in steps (``steps: []``
    or ``steps: [none]`` means "no counterpart"); every built-in step is
    either covered or explicitly listed under ``uncovered``. Missing keys,
    duplicate stages and unknown step numbers are errors.

    Raises:
        StageMapError: On any structural problem.

    """
    try:
        document = load_yaml(data)
    except yaml.YAMLError as exc:
        raise StageMapError(f"not valid YAML: {exc}", path=path) from None
    if not isinstance(document, dict):
        raise StageMapError("the stage map must be a mapping", path=path)
    unknown = sorted(set(document) - set(STAGE_MAP_KEYS) - {"uncovered"})
    if unknown:
        raise StageMapError(f"unknown keys {unknown}", path=path)
    for key in ("methodology", "version", "source"):
        if not isinstance(document.get(key), str) or not document[key].strip():
            raise StageMapError(f"{key} must be a non-empty string", path=path)
    raw_stages = document.get("stages")
    if not isinstance(raw_stages, list) or not raw_stages:
        raise StageMapError("stages must be a non-empty list", path=path)

    stages: list[ExternalStage] = []
    seen: set[str] = set()
    for index, entry in enumerate(raw_stages):
        where = f"stages[{index}]"
        if not isinstance(entry, dict):
            raise StageMapError(f"{where} must be a mapping", path=path)
        if set(entry) != set(STAGE_KEYS):
            raise StageMapError(
                f"{where} must have exactly {sorted(STAGE_KEYS)}", path=str(path)
            )
        name = entry["stage"]
        if not isinstance(name, str) or not name.strip():
            raise StageMapError(
                f"{where}.stage must be a non-empty string", path=str(path)
            )
        if name in seen:
            raise StageMapError(
                f"{where}: stage {name!r} appears twice", path=str(path)
            )
        seen.add(name)
        steps = entry["steps"]
        if steps in (NO_COUNTERPART, [NO_COUNTERPART]):
            steps = []
        if not isinstance(steps, list) or not all(
            isinstance(seq, int) and not isinstance(seq, bool) and seq in STEP_NUMBERS
            for seq in steps
        ):
            raise StageMapError(
                f"{where}.steps must be a list of built-in step numbers"
                f" {sorted(STEP_NUMBERS)}"
                f" or [{NO_COUNTERPART!r}]",
                path=str(path),
            )
        stages.append(ExternalStage(name, tuple(sorted(set(steps)))))

    uncovered = document.get("uncovered", [])
    if not isinstance(uncovered, list) or not all(
        seq in STEP_NUMBERS for seq in uncovered
    ):
        raise StageMapError(
            "uncovered must be a list of built-in step numbers", path=str(path)
        )
    covered = {seq for stage in stages for seq in stage.steps}
    missing = sorted(set(STEP_NUMBERS) - covered - set(uncovered))
    overlap = sorted(covered & set(uncovered))
    if missing:
        raise StageMapError(
            f"built-in steps {missing} are neither covered nor listed as uncovered",
            path=str(path),
        )
    if overlap:
        raise StageMapError(
            f"steps {overlap} are both covered and uncovered", path=str(path)
        )
    return StageMap(
        document["methodology"], document["version"], document["source"], tuple(stages)
    )


__all__ = [
    "CAPABILITIES",
    "MANUAL",
    "NO_COUNTERPART",
    "PARTIAL",
    "PIPELINE",
    "STEP_NUMBERS",
    "SUPPORTED",
    "ExternalStage",
    "StageMap",
    "StageMapError",
    "load_stage_map",
]
