# ruff: noqa: RUF001 -- the Chinese UI text below uses full-width punctuation on purpose.
"""The one-dimensional lab catalogue shared by the HTTP API and textbook deep links.

Parameter order also determines the order of queries and deep links. Static values select
the combinations precomputed for Pages. Deliberate demos name the warnings expected for
specific combinations, with the explanation shown in the lab.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import product
from types import MappingProxyType
from typing import Final, Literal

ParameterValue = float | str
Combination = tuple[tuple[str, ParameterValue], ...]

#: How far a parsed number may sit from its lattice point and still name it.
LATTICE_TOLERANCE: Final = 1e-9


def spell(value: ParameterValue) -> str:
    """``value`` as JavaScript ``String(value)`` spells it for these plain decimals."""

    if isinstance(value, str):
        return value
    return str(int(value)) if float(value).is_integer() else repr(float(value))


@dataclass(frozen=True, slots=True)
class Parameter:
    """One control of one experiment, in catalogue order (== query order == hash order)."""

    id: str
    label: str
    unit: str | None
    kind: Literal["number", "choice"]
    default: ParameterValue
    live_min: float | None
    live_max: float | None
    live_step: float | None
    live_choices: tuple[ParameterValue, ...] | None
    static_values: tuple[ParameterValue, ...]

    def __post_init__(self) -> None:
        if not self.static_values or len(set(self.static_values)) != len(self.static_values):
            raise ValueError(f"参数 {self.id} 的静态取值必须非空且不重复")
        if self.kind == "number":
            if (
                self.live_min is None
                or self.live_max is None
                or self.live_step is None
                or self.live_choices is not None
            ):
                raise ValueError(f"数值参数 {self.id} 必须给出 live_min、live_max 与 live_step")
            if (
                not all(math.isfinite(v) for v in (self.live_min, self.live_max, self.live_step))
                or self.live_min >= self.live_max
                or self.live_step <= 0
            ):
                raise ValueError(f"数值参数 {self.id} 的实时范围无效")
            if lattice_value(self, self.live_max) is None:
                raise ValueError(f"数值参数 {self.id} 的上限不在格点上")
        else:
            if not self.live_choices or any(
                v is not None for v in (self.live_min, self.live_max, self.live_step)
            ):
                raise ValueError(f"选择参数 {self.id} 只能给出 live_choices")
        for value in self.static_values:
            if lattice_value(self, value) is None:
                raise ValueError(f"参数 {self.id} 的静态取值 {spell(value)} 不在实时格点上")
        if self.default not in self.static_values:
            raise ValueError(f"参数 {self.id} 的默认值必须是一个静态取值")


def lattice_value(parameter: Parameter, value: ParameterValue) -> ParameterValue | None:
    """The catalogue's own spelling of ``value`` if it is on the live lattice, else None."""

    if isinstance(value, (int, float)) and not math.isfinite(value):
        return None
    if parameter.live_choices is not None:
        for choice in parameter.live_choices:
            if isinstance(choice, str) or isinstance(value, str):
                if choice == value:
                    return choice
            elif abs(float(value) - choice) <= LATTICE_TOLERANCE * max(1.0, abs(choice)):
                return choice
        return None
    if isinstance(value, str):
        return None
    assert parameter.live_min is not None and parameter.live_max is not None
    assert parameter.live_step is not None
    number = float(value)
    tolerance = LATTICE_TOLERANCE * max(1.0, abs(number))
    if number < parameter.live_min - tolerance or number > parameter.live_max + tolerance:
        return None
    index = round((number - parameter.live_min) / parameter.live_step)
    canonical = round(parameter.live_min + index * parameter.live_step, 12)
    return canonical if abs(canonical - number) <= tolerance else None


@dataclass(frozen=True, slots=True)
class DeliberateDemo:
    """A static combination whose warnings are intended, with the sentence that says so."""

    combination: Combination
    warning_ids: tuple[str, ...]
    note: str


@dataclass(frozen=True, slots=True)
class Experiment:
    """One experiment of the lab; ``parameters`` order is the query and deep-link order."""

    id: str
    kind: Literal["stationary", "evolution"]
    chapter: int
    title: str
    summary: str
    parameters: tuple[Parameter, ...]
    views: tuple[str, ...]
    default_view: str
    overlays: tuple[str, ...]
    headline_metric_ids: Mapping[str, tuple[str, ...]]
    level_count: int | None
    frame_count: int | None
    deliberate_demos: tuple[DeliberateDemo, ...]

    def parameter(self, parameter_id: str) -> Parameter:
        for parameter in self.parameters:
            if parameter.id == parameter_id:
                return parameter
        raise KeyError(parameter_id)


def _number(
    parameter_id: str,
    label: str,
    unit: str | None,
    default: float,
    live: tuple[float, float, float],
    static: tuple[float, ...],
) -> Parameter:
    return Parameter(
        id=parameter_id,
        label=label,
        unit=unit,
        kind="number",
        default=default,
        live_min=live[0],
        live_max=live[1],
        live_step=live[2],
        live_choices=None,
        static_values=static,
    )


def _choice(
    parameter_id: str,
    label: str,
    unit: str | None,
    default: ParameterValue,
    choices: tuple[ParameterValue, ...],
    static: tuple[ParameterValue, ...],
) -> Parameter:
    return Parameter(
        id=parameter_id,
        label=label,
        unit=unit,
        kind="choice",
        default=default,
        live_min=None,
        live_max=None,
        live_step=None,
        live_choices=choices,
        static_values=static,
    )


_INFINITE_WELL_DEMOS: Final = (
    DeliberateDemo(
        (("width", 2.0), ("dx", 0.25)),
        ("resolution",),
        "故意演示（第 12 章）：Δx = 0.25 的粗网格只有 7 个内点、7 个态，高能级每半波长不足 5 个格点，"
        "能量明显偏低——这正是离散化误差的来源。",
    ),
    DeliberateDemo(
        (("width", 2.0), ("dx", 0.125)),
        ("resolution",),
        "故意演示（第 12 章）：Δx = 0.125 时 n ≥ 4 的能级仍分辨不足；对比更细的网格，看误差怎样按 Δx² 缩小。",
    ),
    DeliberateDemo(
        (("width", 2.0), ("dx", 0.0625)),
        ("resolution",),
        "故意演示（第 12 章）：Δx = 0.0625 时只剩最高的两个能级（n = 7、8）分辨不足。",
    ),
)

_HARMONIC_DEMOS: Final = (
    DeliberateDemo(
        (("omega", 1.0), ("box", 3.0), ("dx", 0.4)),
        ("resolution", "box"),
        "故意演示（第 13 章）：盒 3 与 Δx = 0.4 同时出错。网格误差为负、盒子误差为正，"
        "两者几乎抵消，能量看起来“假精确”。",
    ),
    DeliberateDemo(
        (("omega", 1.0), ("box", 3.0), ("dx", 0.1)),
        ("resolution", "box"),
        "故意演示（第 13 章）：盒 3 把全部能级抬高；最高的 n = 11 每半波长也不足 5 个格点。",
    ),
    DeliberateDemo(
        (("omega", 1.0), ("box", 3.0), ("dx", 0.02)),
        ("box",),
        "故意演示（第 13 章）：网格已经足够细，剩下的误差几乎全部来自盒 3 的计算盒壁。",
    ),
    DeliberateDemo(
        (("omega", 1.0), ("box", 10.0), ("dx", 0.4)),
        ("resolution",),
        "故意演示（第 13 章）：Δx = 0.4 对 n ≥ 1 的能级分辨不足；盒 10 足够大，误差来自网格。",
    ),
)

_FINITE_WELL_DEMOS: Final = (
    DeliberateDemo(
        (("depth", 0.5), ("halfwidth", 1.0), ("box", 8.0), ("dx", 0.005)),
        ("box",),
        "故意演示（第 14 章）：V₀ = 0.5 的唯一束缚态尾巴很长，盒 8 把它抬高；第 14 章的图改用盒 32。",
    ),
    DeliberateDemo(
        (("depth", 20.0), ("halfwidth", 1.0), ("box", 8.0), ("dx", 0.005)),
        ("box",),
        "故意演示（第 14 章）：V₀ = 20 的最高束缚态贴近阈值、尾巴很长，盒 8 把它挤高；盒 32 时恢复。",
    ),
)

_FREE_PACKET_DEMOS: Final = (
    DeliberateDemo(
        (("k", 2.0), ("dx", 0.2)),
        ("resolution",),
        "故意演示（第 15 章）：加上动量展宽后 k_max·Δx 超过 0.5，数值色散让波包略慢于解析解。",
    ),
    DeliberateDemo(
        (("k", 4.0), ("dx", 0.2)),
        ("resolution", "wall"),
        "故意演示（第 15 章）：k₀Δx = 0.8，范数与能量仍守恒到舍入误差，波包却明显落后——守恒不等于准确；"
        "波包随后触及计算盒壁。",
    ),
    DeliberateDemo(
        (("k", 4.0), ("dx", 0.1)),
        ("wall",),
        "故意演示（第 15 章）：k₀ = 4 的波包在 t = 12 之前到达计算盒壁，之后的画面含盒壁反射。",
    ),
    DeliberateDemo(
        (("k", 4.0), ("dx", 0.05)),
        ("wall",),
        "故意演示（第 15 章）：k₀ = 4 的波包在 t = 12 之前到达计算盒壁，之后的画面含盒壁反射。",
    ),
)

_COHERENT_DEMOS: Final = (
    DeliberateDemo(
        (("x0", 3.0), ("scheme", "crank-nicolson"), ("substeps", 1.0)),
        ("time_step",),
        "故意演示（第 15、18 章）：每帧 1 步时 3ΔH·Δt/2 超过 0.15，Crank–Nicolson 的相位误差让 ⟨x⟩ "
        "明显偏离 x₀cos t，而范数与能量仍然守恒。",
    ),
    DeliberateDemo(
        (("x0", 3.0), ("scheme", "split-operator"), ("substeps", 1.0)),
        ("split_energy",),
        "故意演示（第 18 章）：每帧 1 步时分裂算符的 ⟨H⟩ 相对起伏超过 1e-3——这是 O(Δt²) 的格式误差，"
        "不是漂移；每帧 10 步时缩小约 100 倍。",
    ),
)


STATIONARY_VIEWS: Final = ("levels", "state", "convergence", "budget")
EVOLUTION_VIEWS: Final = ("density", "observable", "diagnostics")
FRAME_COUNT: Final = 121
_DIAGNOSTICS: Final = ("norm_error_max", "energy_drift_max", "continuity_residual_max")


def _headlines(**views: tuple[str, ...]) -> Mapping[str, tuple[str, ...]]:
    return MappingProxyType(views)


INFINITE_WELL = Experiment(
    id="infinite-well",
    kind="stationary",
    chapter=12,
    title="无限深势阱",
    summary="网格上的三点差分：能级、节点与 O(Δx²) 收敛。",
    parameters=(
        _number("width", "阱宽 L", "bohr", 2.0, (1.0, 20.0, 0.5), (2.0,)),
        _choice(
            "dx",
            "网格间距 Δx",
            "bohr",
            0.03125,
            (0.25, 0.125, 0.0625, 0.03125, 0.015625, 0.0078125),
            (0.25, 0.125, 0.0625, 0.03125, 0.015625),
        ),
    ),
    views=("levels", "state", "convergence"),
    default_view="levels",
    overlays=("ref", "grid"),
    headline_metric_ids=_headlines(
        levels=("energy", "half_wave_points"),
        state=("energy",),
        convergence=("observed_order", "grid_estimate", "actual_error"),
    ),
    level_count=8,
    frame_count=None,
    deliberate_demos=_INFINITE_WELL_DEMOS,
)

HARMONIC_OSCILLATOR = Experiment(
    id="harmonic-oscillator",
    kind="stationary",
    chapter=13,
    title="谐振子",
    summary="等间距能级与零点能；网格误差与盒子误差的账本。",
    parameters=(
        _number("omega", "角频率 ω", "hartree", 1.0, (0.2, 5.0, 0.1), (1.0,)),
        _number("box", "计算盒半宽 X", "bohr", 10.0, (3.0, 20.0, 1.0), (3.0, 10.0)),
        _choice(
            "dx", "网格间距 Δx", "bohr", 0.1, (0.4, 0.2, 0.1, 0.05, 0.02, 0.01), (0.4, 0.1, 0.02)
        ),
    ),
    views=STATIONARY_VIEWS,
    default_view="levels",
    overlays=("ref", "grid", "turning", "forbidden"),
    headline_metric_ids=_headlines(
        levels=("energy", "forbidden_probability"),
        state=("energy", "forbidden_probability"),
        convergence=("observed_order", "grid_estimate", "actual_error"),
        budget=("grid_estimate", "box_estimate", "actual_error"),
    ),
    level_count=12,
    frame_count=None,
    deliberate_demos=_HARMONIC_DEMOS,
)

FINITE_WELL = Experiment(
    id="finite-well",
    kind="stationary",
    chapter=14,
    title="有限深势阱",
    summary="束缚态、禁区概率与盒态；格平均与单侧逐点取样的收敛对比。",
    parameters=(
        _number("depth", "阱深 V₀", "hartree", 10.0, (0.5, 50.0, 0.5), (0.5, 10.0, 20.0)),
        _number("halfwidth", "半宽 a", "bohr", 1.0, (0.25, 3.0, 0.25), (1.0,)),
        _number("box", "计算盒半宽 X", "bohr", 8.0, (4.0, 47.0, 1.0), (8.0, 32.0)),
        _choice("dx", "网格间距 Δx", "bohr", 0.005, (0.025, 0.01, 0.005), (0.005,)),
    ),
    views=STATIONARY_VIEWS,
    default_view="levels",
    overlays=("ref", "grid", "turning", "forbidden", "point"),
    headline_metric_ids=_headlines(
        levels=("energy", "forbidden_probability", "decay_length"),
        state=("energy", "forbidden_probability", "decay_length"),
        convergence=("observed_order", "point_order", "grid_estimate"),
        budget=("grid_estimate", "box_estimate", "actual_error"),
    ),
    level_count=None,
    frame_count=None,
    deliberate_demos=_FINITE_WELL_DEMOS,
)

DOUBLE_WELL = Experiment(
    id="double-well",
    kind="stationary",
    chapter=16,
    title="双势阱",
    summary="能级成对出现，劈裂 ΔE 随间隔 b 指数减小。",
    parameters=(
        _number("depth", "阱深 V₀", "hartree", 10.0, (2.0, 30.0, 1.0), (10.0,)),
        _number("sep", "间隔 b", "bohr", 1.0, (0.0, 3.0, 0.05), (0.5, 1.0, 1.5)),
    ),
    views=STATIONARY_VIEWS,
    default_view="levels",
    overlays=("ref", "grid", "turning", "forbidden"),
    headline_metric_ids=_headlines(
        levels=("energy", "delta_e"),
        state=("energy", "forbidden_probability"),
        convergence=("observed_order", "grid_estimate", "actual_error"),
        budget=("grid_estimate", "box_estimate", "actual_error"),
    ),
    level_count=4,
    frame_count=None,
    deliberate_demos=(),
)

RING = Experiment(
    id="ring",
    kind="stationary",
    chapter=18,
    title="环（周期边界）",
    summary="±m 成对简并：复基按动量命名，实基按宇称命名。",
    parameters=(_choice("basis", "基", None, "complex", ("complex", "real"), ("complex", "real")),),
    views=("levels", "state"),
    default_view="levels",
    overlays=("ref", "grid"),
    headline_metric_ids=_headlines(levels=("energy", "current"), state=("energy", "current")),
    level_count=7,
    frame_count=None,
    deliberate_demos=(),
)

WELL_SUPERPOSITION = Experiment(
    id="well-superposition",
    kind="evolution",
    chapter=15,
    title="阱中叠加态",
    summary="无限深势阱中两个定态的叠加：⟨x⟩ 以拍频振荡。",
    parameters=(
        _choice("states", "叠加的能级", None, "1-2", ("1", "1-2", "1-3"), ("1", "1-2", "1-3")),
    ),
    views=EVOLUTION_VIEWS,
    default_view="density",
    overlays=("re", "im", "ref", "mean"),
    headline_metric_ids=_headlines(
        density=("mean_x",),
        observable=("mean_x", "mean_x_amplitude", "beat_period"),
        diagnostics=_DIAGNOSTICS,
    ),
    level_count=None,
    frame_count=FRAME_COUNT,
    deliberate_demos=(),
)

FREE_PACKET = Experiment(
    id="free-packet",
    kind="evolution",
    chapter=15,
    title="自由波包",
    summary="高斯波包的平移与展宽；网格上的数值色散与计算盒壁。",
    parameters=(
        _number("k", "载波波数 k₀", "bohr^-1", 2.0, (-6.0, 6.0, 0.5), (2.0, 4.0)),
        _choice("dx", "网格间距 Δx", "bohr", 0.1, (0.4, 0.2, 0.1, 0.05, 0.025), (0.2, 0.1, 0.05)),
    ),
    views=EVOLUTION_VIEWS,
    default_view="density",
    overlays=("re", "im", "ref", "mean"),
    headline_metric_ids=_headlines(
        density=("mean_x", "sigma_x"),
        observable=("mean_x", "mean_x_final", "group_velocity"),
        diagnostics=("norm_error_max", "energy_drift_max", "edge_probability_max"),
    ),
    level_count=None,
    frame_count=FRAME_COUNT,
    deliberate_demos=_FREE_PACKET_DEMOS,
)

RING_PACKET = Experiment(
    id="ring-packet",
    kind="evolution",
    chapter=18,
    title="环上的波包",
    summary="周期边界上的自由波包：分裂算符在 V = 0 时精确，波包绕过接缝。",
    parameters=(_number("k", "载波波数 k₀", "bohr^-1", 2.0, (-6.0, 6.0, 0.5), (2.0, 4.0)),),
    views=EVOLUTION_VIEWS,
    default_view="density",
    overlays=("re", "im", "ref", "mean"),
    headline_metric_ids=_headlines(
        density=("mean_x",),
        observable=("mean_x", "mean_x_final", "density_error_max"),
        diagnostics=_DIAGNOSTICS,
    ),
    level_count=None,
    frame_count=FRAME_COUNT,
    deliberate_demos=(),
)

COHERENT_STATE = Experiment(
    id="coherent-state",
    kind="evolution",
    chapter=15,
    title="相干态",
    summary="平移的谐振子基态整体摆动：Crank–Nicolson 与分裂算符的时间步误差。",
    parameters=(
        _number("x0", "初始位移 x₀", "bohr", 3.0, (0.0, 5.0, 0.5), (3.0,)),
        _choice(
            "scheme",
            "格式",
            None,
            "crank-nicolson",
            ("crank-nicolson", "split-operator"),
            ("crank-nicolson", "split-operator"),
        ),
        _choice("substeps", "每帧步数", None, 10.0, (1.0, 2.0, 5.0, 10.0, 20.0), (1.0, 10.0)),
    ),
    views=EVOLUTION_VIEWS,
    default_view="density",
    overlays=("re", "im", "ref", "mean"),
    headline_metric_ids=_headlines(
        density=("mean_x",),
        observable=("mean_x", "mean_x_max_deviation", "mean_x_final"),
        diagnostics=("norm_error_max", "energy_drift_max", "energy_change_max"),
    ),
    level_count=None,
    frame_count=FRAME_COUNT,
    deliberate_demos=_COHERENT_DEMOS,
)

BARRIER = Experiment(
    id="barrier",
    kind="evolution",
    chapter=17,
    title="方势垒散射",
    summary="透射概率是动量平均：末态右侧概率与通量积分两种独立测量。",
    parameters=(
        _number("height", "势垒高 V₀", "hartree", 1.0, (0.0, 3.0, 0.25), (1.0,)),
        _number("energy", "载波能量 ε₀", "hartree", 0.5, (0.25, 4.0, 0.25), (0.5, 1.0, 2.0)),
        _number("width", "势垒宽 w", "bohr", 1.0, (0.1, 5.0, 0.1), (0.5, 1.0, 2.0)),
    ),
    views=EVOLUTION_VIEWS,
    default_view="density",
    overlays=("re", "im", "mean"),
    headline_metric_ids=_headlines(
        density=("p_right", "p_left"),
        observable=("p_right_final", "transmission_mean", "transmission_plane_wave"),
        diagnostics=("norm_error_max", "continuity_residual_max", "flux_identity"),
    ),
    level_count=None,
    frame_count=FRAME_COUNT,
    deliberate_demos=(),
)

DOUBLE_WELL_TUNNELLING = Experiment(
    id="double-well-tunnelling",
    kind="evolution",
    chapter=16,
    title="双势阱隧穿",
    summary="从左阱出发的态：隧穿就是两个定态的拍频。",
    parameters=(_number("sep", "间隔 b", "bohr", 1.0, (0.0, 2.0, 0.05), (0.5, 1.0, 1.5)),),
    views=EVOLUTION_VIEWS,
    default_view="density",
    overlays=("re", "im", "mean"),
    headline_metric_ids=_headlines(
        density=("p_right", "p_left"),
        observable=("p_right", "tunnelling_period", "p_right_final"),
        diagnostics=_DIAGNOSTICS,
    ),
    level_count=None,
    frame_count=FRAME_COUNT,
    deliberate_demos=(),
)

EXPERIMENTS: Final[tuple[Experiment, ...]] = (
    INFINITE_WELL,
    HARMONIC_OSCILLATOR,
    FINITE_WELL,
    DOUBLE_WELL,
    RING,
    WELL_SUPERPOSITION,
    FREE_PACKET,
    RING_PACKET,
    COHERENT_STATE,
    BARRIER,
    DOUBLE_WELL_TUNNELLING,
)

#: Every query name any experiment uses, in the route's declared order.
QUERY_PARAMETERS: Final = (
    "width",
    "dx",
    "omega",
    "box",
    "depth",
    "halfwidth",
    "sep",
    "basis",
    "states",
    "k",
    "x0",
    "scheme",
    "substeps",
    "height",
    "energy",
)


def experiment(experiment_id: str) -> Experiment:
    """The experiment called ``experiment_id``; ValueError (Chinese) for an unknown id."""

    for entry in EXPERIMENTS:
        if entry.id == experiment_id:
            return entry
    known = "、".join(entry.id for entry in EXPERIMENTS)
    raise ValueError(f"未知的一维实验 {experiment_id!r}；可用的实验为 {known}")


def static_combinations(exp: Experiment) -> list[dict[str, ParameterValue]]:
    """The cartesian product of ``static_values``, in catalogue order."""

    ids = [parameter.id for parameter in exp.parameters]
    return [
        dict(zip(ids, values, strict=True))
        for values in product(*(parameter.static_values for parameter in exp.parameters))
    ]


def combination_key(exp: Experiment, values: Mapping[str, ParameterValue]) -> Combination:
    """``values`` as an ordered tuple, the form a deliberate demo is keyed by."""

    return tuple((parameter.id, values[parameter.id]) for parameter in exp.parameters)


def parse_values(exp: Experiment, raw: Mapping[str, str | None]) -> dict[str, ParameterValue]:
    """Validate raw query strings against the catalogue; return values in catalogue order.

    Every parameter the experiment declares must be present and on its live
    lattice; every other key must be absent. The returned numbers are the
    catalogue's own lattice spelling, so ``0.30000000000000004`` names ``0.3``.
    Raises ValueError with a Chinese reason, which the route answers as 422.
    """

    declared = {parameter.id for parameter in exp.parameters}
    extra = sorted(key for key, text in raw.items() if text is not None and key not in declared)
    if extra:
        raise ValueError(f"实验 {exp.id} 不接受参数 {'、'.join(extra)}")
    values: dict[str, ParameterValue] = {}
    for parameter in exp.parameters:
        text = raw.get(parameter.id)
        if text is None or text.strip() == "":
            raise ValueError(f"实验 {exp.id} 缺少参数 {parameter.id}")
        candidate: ParameterValue
        if isinstance(parameter.default, str):
            candidate = text
        else:
            try:
                candidate = float(text)
            except ValueError:
                raise ValueError(f"参数 {parameter.id} = {text!r} 不是数") from None
            if not math.isfinite(candidate):
                raise ValueError(f"参数 {parameter.id} = {text!r} 不是有限数")
        value = lattice_value(parameter, candidate)
        if value is None:
            if parameter.kind == "number":
                raise ValueError(
                    f"参数 {parameter.id} = {text} 不在实时格点上："
                    f"允许 [{spell(parameter.live_min or 0.0)}, {spell(parameter.live_max or 0.0)}]、"
                    f"步长 {spell(parameter.live_step or 0.0)}"
                )
            choices = "、".join(spell(choice) for choice in parameter.live_choices or ())
            raise ValueError(f"参数 {parameter.id} = {text} 不是可选值之一：{choices}")
        values[parameter.id] = value
    return values


def level_count_for(exp: Experiment, values: Mapping[str, ParameterValue]) -> int | None:
    """How many levels the stationary payload of ``values`` exports (None for evolution)."""

    if exp.kind == "evolution":
        return None
    if exp.id == "infinite-well":
        return min(8, round(float(values["width"]) / float(values["dx"])) - 1)
    if exp.id == "finite-well":
        z0 = float(values["halfwidth"]) * math.sqrt(2.0 * float(values["depth"]))
        cells = round(2.0 * float(values["box"]) / float(values["dx"]))
        return min(math.ceil(2.0 * z0 / math.pi) + 3, cells - 1)
    return exp.level_count


def deliberate_demo_for(
    exp: Experiment, values: Mapping[str, ParameterValue]
) -> DeliberateDemo | None:
    """The deliberate demo declared for exactly this combination, if any."""

    key = combination_key(exp, values)
    for demo in exp.deliberate_demos:
        if demo.combination == key:
            return demo
    return None
