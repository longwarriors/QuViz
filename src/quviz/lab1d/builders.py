# ruff: noqa: RUF001 -- the Chinese UI text below uses full-width punctuation on purpose.
"""Deterministic payload builders of the one-dimensional lab.

``build_stationary`` takes a validated parameter set
(:func:`quviz.lab1d.catalog.parse_values`) and returns the payload the route
serves; the same input built twice gives identical bytes (no timing fields,
no randomness). The experiment constants of spec section 6 live here; the
catalogue owns only what a reader can change. Every verdict -- ``trust`` rows,
``warnings``, the deliberate-demo note -- is computed here (spec D14), and the
front end displays it verbatim.

:func:`stationary_workload` sizes a request without solving anything, so the
route can refuse it before a builder runs.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final, Literal, cast

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.integrate import quad

from quviz.lab1d.catalog import (
    EXPERIMENTS,
    Experiment,
    ParameterValue,
    deliberate_demo_for,
    experiment,
    level_count_for,
)
from quviz.lab1d.models import (
    LevelResult,
    Metric,
    MetricState,
    OneDBoxEstimate,
    OneDConvergence,
    OneDDeliberateDemo,
    OneDDeliberateDemoNote,
    OneDExperiment,
    OneDMetadata,
    OneDParameter,
    OneDParameterValue,
    OneDPointSampling,
    OneDPotentialKnots,
    OneDStationaryPayload,
    OneDUnits,
    OneDWalls,
    OneDWarning,
    ReferenceKind,
    WallKind,
    WarningId,
)
from quviz.physics import one_dimensional as closed_form
from quviz.solvers.eigen import (
    box_error_estimate,
    count_nodes,
    dirichlet_bound_states,
    refine,
    region_weights,
    ring_states,
)
from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
from quviz.solvers.potentials import HarmonicPotential, PiecewiseConstantPotential, Potential1D

FloatArray = NDArray[np.float64]
ComplexArray = NDArray[np.complex128]
Potential = Potential1D

#: Display arrays are rounded to this many decimals (the payload convention).
DISPLAY_DECIMALS: Final = 6
#: The display grid never has more points than this (spec D11).
MAX_DISPLAY_POINTS: Final = 1024

#: Verdict thresholds (spec section 6).
NORM_TOLERANCE: Final = 1e-10
HALF_WAVE_POINTS_MINIMUM: Final = 5.0
ORDER_RANGE: Final = (1.8, 2.2)
BOX_FLAG_FLOOR_HARTREE: Final = 1e-6
BOX_FLAG_FRACTION: Final = 0.1

#: Stationary experiment constants (spec section 6).
DOUBLE_WELL_BOX_BOHR: Final = 8.0
DOUBLE_WELL_DX_BOHR: Final = 0.005
DOUBLE_WELL_WIDTH_BOHR: Final = 1.0
RING_POINTS: Final = 64
RING_M_MAX: Final = 3

_STATIONARY_REFERENCES: Final = ("griffiths2018qm",)
_DIRICHLET_SIGN = "实值定态自左第一个显著值（|ψ| > 1e-9·max|ψ|）取正"


# --- catalogue --------------------------------------------------------------------------


def catalog_models() -> list[OneDExperiment]:
    """``GET /api/one-d/catalog``: every experiment, in catalogue order."""

    return [_experiment_model(entry) for entry in EXPERIMENTS]


def _experiment_model(exp: Experiment) -> OneDExperiment:
    return OneDExperiment(
        id=exp.id,
        kind=exp.kind,
        chapter=exp.chapter,
        title=exp.title,
        summary=exp.summary,
        parameters=[
            OneDParameter(
                id=parameter.id,
                label=parameter.label,
                unit=parameter.unit,
                kind=parameter.kind,
                default=parameter.default,
                live_min=parameter.live_min,
                live_max=parameter.live_max,
                live_step=parameter.live_step,
                live_choices=None
                if parameter.live_choices is None
                else list(parameter.live_choices),
                static_values=list(parameter.static_values),
            )
            for parameter in exp.parameters
        ],
        views=list(exp.views),
        default_view=exp.default_view,
        overlays=list(exp.overlays),
        headline_metric_ids={view: list(ids) for view, ids in exp.headline_metric_ids.items()},
        level_count=exp.level_count,
        frame_count=exp.frame_count,
        deliberate_demos=[
            OneDDeliberateDemo(
                combination=[
                    OneDParameterValue(id=key, value=value) for key, value in demo.combination
                ],
                warning_ids=cast("list[WarningId]", list(demo.warning_ids)),
                note=demo.note,
            )
            for demo in exp.deliberate_demos
        ],
    )


# --- shared helpers ---------------------------------------------------------------------


def _metric(
    metric_id: str,
    label: str,
    unit: str | None,
    value: float,
    *,
    scope: Literal["level", "run", "frame"] = "run",
    reference: float | None = None,
    kind: ReferenceKind = "无",
    threshold: float | None = None,
    state: MetricState = "info",
    error: float | None = None,
) -> Metric:
    if error is None and reference is not None:
        error = value - reference
    return Metric(
        id=metric_id,
        label=label,
        unit=unit,
        value=float(value),
        reference=None if reference is None else float(reference),
        reference_kind=kind,
        error=None if error is None else float(error),
        threshold=threshold,
        state=state,
        scope=scope,
    )


def _rounded(values: ArrayLike) -> list[float]:
    rounded = np.round(np.asarray(values, dtype=np.float64), DISPLAY_DECIMALS)
    return cast("list[float]", rounded.tolist())


def _display_nodes(grid: DirichletGrid1D | PeriodicGrid1D) -> tuple[NDArray[np.int64], FloatArray]:
    """Node indices 0, s, 2s, ... plus the last node, s = ceil(M / 1023) (spec D11)."""

    if isinstance(grid, DirichletGrid1D):
        cells, nodes, last = grid.points + 1, grid.nodes, grid.points + 1
    else:
        cells, nodes, last = grid.points, grid.coordinates, grid.points - 1
    stride = math.ceil(cells / (MAX_DISPLAY_POINTS - 1))
    index = list(range(0, last + 1, stride))
    if index[-1] != last:
        index.append(last)
    array = np.asarray(index, dtype=np.int64)
    return array, nodes[array]


def _with_boundaries(
    grid: DirichletGrid1D | PeriodicGrid1D, psi: NDArray[np.generic]
) -> NDArray[np.generic]:
    if isinstance(grid, DirichletGrid1D):
        return np.concatenate([[0.0], psi, [0.0]])
    return psi


def _knots(potential: Potential) -> OneDPotentialKnots | None:
    knots = potential.knots()
    if knots is None or not knots[0]:
        return None
    return OneDPotentialKnots(
        x_bohr=[float(x) for x in knots[0]], v_hartree=[float(v) for v in knots[1]]
    )


def _parameter_echo(
    exp: Experiment, values: Mapping[str, ParameterValue]
) -> list[OneDParameterValue]:
    return [OneDParameterValue(id=p.id, value=values[p.id]) for p in exp.parameters]


def _demo(exp: Experiment, values: Mapping[str, ParameterValue]) -> OneDDeliberateDemoNote | None:
    demo = deliberate_demo_for(exp, values)
    if demo is None:
        return None
    return OneDDeliberateDemoNote(
        warning_ids=cast("list[WarningId]", list(demo.warning_ids)), note=demo.note
    )


def _warnings(found: Mapping[WarningId, str]) -> list[OneDWarning]:
    order: tuple[WarningId, ...] = (
        "resolution",
        "box",
        "wall",
        "time_step",
        "split_energy",
        "order",
        "near_degenerate",
    )
    return [OneDWarning(id=key, text=found[key]) for key in order if key in found]


def _labels(labels: Sequence[str]) -> str:
    return "、".join(labels)


def _double_well(depth: float, separation: float) -> PiecewiseConstantPotential:
    half = separation / 2.0
    outer = half + DOUBLE_WELL_WIDTH_BOHR
    if separation == 0.0:
        return PiecewiseConstantPotential((-outer, outer), (0.0, -depth, 0.0))
    return PiecewiseConstantPotential((-outer, -half, half, outer), (0.0, -depth, 0.0, -depth, 0.0))


# --- stationary -------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _StationarySetup:
    experiment: Experiment
    values: Mapping[str, ParameterValue]
    potential: Potential
    x_min: float
    x_max: float
    dx: float
    periodic: bool
    walls: tuple[WallKind, WallKind]
    count: int
    box_ladder: bool
    point_ladder: bool


def _stationary_setup(experiment_id: str, values: Mapping[str, ParameterValue]) -> _StationarySetup:
    exp = experiment(experiment_id)
    if exp.kind != "stationary":
        raise ValueError(f"实验 {exp.id} 是演化实验，不能请求定态载荷")
    count = level_count_for(exp, values)
    assert count is not None
    flat = PiecewiseConstantPotential((), (0.0,))
    computational: tuple[WallKind, WallKind] = ("computational", "computational")
    if exp.id == "infinite-well":
        half = float(values["width"]) / 2.0
        return _StationarySetup(
            exp, values, flat, -half, half, float(values["dx"]), False,
            ("physical", "physical"), count, False, False,
        )  # fmt: skip
    if exp.id == "harmonic-oscillator":
        box = float(values["box"])
        return _StationarySetup(
            exp, values, HarmonicPotential(float(values["omega"])), -box, box,
            float(values["dx"]), False, computational, count, True, False,
        )  # fmt: skip
    if exp.id == "finite-well":
        box, half = float(values["box"]), float(values["halfwidth"])
        well = PiecewiseConstantPotential((-half, half), (0.0, -float(values["depth"]), 0.0))
        return _StationarySetup(
            exp, values, well, -box, box, float(values["dx"]), False, computational,
            count, True, True,
        )  # fmt: skip
    if exp.id == "double-well":
        well = _double_well(float(values["depth"]), float(values["sep"]))
        return _StationarySetup(
            exp, values, well, -DOUBLE_WELL_BOX_BOHR, DOUBLE_WELL_BOX_BOHR,
            DOUBLE_WELL_DX_BOHR, False, computational, count, True, False,
        )  # fmt: skip
    return _StationarySetup(
        exp, values, flat, 0.0, 2.0 * math.pi, 2.0 * math.pi / RING_POINTS, True,
        ("periodic", "periodic"), count, False, False,
    )  # fmt: skip


def _check_jumps(potential: Potential, grid: DirichletGrid1D | PeriodicGrid1D) -> None:
    if isinstance(potential, PiecewiseConstantPotential):
        for edge in potential.edges:
            if not grid.is_node(edge):
                raise ValueError(f"跳变不在格点上：x = {edge:g} bohr 不是网格节点")


def stationary_workload(experiment_id: str, values: Mapping[str, ParameterValue]) -> int:
    """Interior points summed over every tridiagonal solve the build performs.

    The base solve at ``dx``, the ``dx, dx/2, dx/4`` ladder, the doubled box at
    ``dx, dx/2`` (computational walls) and the point-sampled ladder (finite
    well). Raises ValueError when ``dx`` does not divide the box or a jump is
    off-node, so the route refuses such a request before any solve.
    """

    setup = _stationary_setup(experiment_id, values)
    if setup.periodic:
        return RING_POINTS
    base = DirichletGrid1D.from_spacing(setup.x_min, setup.x_max, setup.dx)
    _check_jumps(setup.potential, base)
    if setup.count > base.points:
        raise ValueError(f"网格只有 {base.points} 个内点，少于要导出的 {setup.count} 个能级")
    ladder = (setup.dx, setup.dx / 2, setup.dx / 4)
    total = base.points + sum(
        DirichletGrid1D.from_spacing(setup.x_min, setup.x_max, h).points for h in ladder
    )
    if setup.box_ladder:
        centre, length = 0.5 * (setup.x_min + setup.x_max), setup.x_max - setup.x_min
        total += sum(
            DirichletGrid1D.from_spacing(centre - length, centre + length, h).points
            for h in ladder[:2]
        )
    if setup.point_ladder:
        total += sum(
            DirichletGrid1D.from_spacing(setup.x_min, setup.x_max, h).points for h in ladder
        )
    return total


def build_stationary(
    experiment_id: str, values: Mapping[str, ParameterValue]
) -> OneDStationaryPayload:
    """The stationary payload of one validated parameter set."""

    setup = _stationary_setup(experiment_id, values)
    if setup.periodic:
        return _build_ring(setup)
    return _build_dirichlet(setup)


def _half_wave_points(energy: float, v_min: float, dx: float) -> float | None:
    kinetic = energy - v_min
    if kinetic <= 1e-12:
        return None
    return math.pi / (dx * math.sqrt(2.0 * kinetic))


def _harmonic_forbidden(level: int, omega: float) -> float:
    turning = closed_form.harmonic_turning_point(level, omega)

    def density(x: float) -> float:
        return float(closed_form.harmonic_eigenfunction(level, np.asarray([x]), omega)[0] ** 2)

    tail, _ = quad(density, turning, math.inf)
    return 2.0 * tail


def _reference_spectrum(
    setup: _StationarySetup, energies: FloatArray
) -> tuple[list[float], ReferenceKind]:
    """Continuum references in energy order; box states have no bound-state root."""

    values = setup.values
    if setup.experiment.id == "infinite-well":
        width = float(values["width"])
        return [
            closed_form.infinite_well_energy(k + 1, width) for k in range(setup.count)
        ], "解析解"
    if setup.experiment.id == "harmonic-oscillator":
        omega = float(values["omega"])
        return [closed_form.harmonic_energy(k, omega) for k in range(setup.count)], "解析解"

    depth = float(values["depth"])
    if setup.experiment.id == "finite-well":
        roots = closed_form.finite_well_levels(depth, float(values["halfwidth"]))
    else:
        bound_count = int(np.count_nonzero(energies < min(setup.potential.asymptotes)))
        if bound_count == 0:
            return [], "超越方程的根"
        roots = closed_form.double_well_levels(
            depth, DOUBLE_WELL_WIDTH_BOHR, float(values["sep"]), bound_count
        )
    return [float(root) for root in roots], "超越方程的根"


def _forbidden_metrics(
    setup: _StationarySetup,
    grid: DirichletGrid1D,
    k: int,
    energy: float,
    density: FloatArray,
    is_bound: bool,
    reference: float | None,
) -> tuple[list[float], list[Metric]]:
    """Turning points and the probability outside the classically allowed region."""

    exp, values = setup.experiment, setup.values
    metrics: list[Metric] = []
    turning: list[float] = []
    if exp.id == "harmonic-oscillator":
        omega = float(values["omega"])
        edge = math.sqrt(2.0 * energy) / omega
        turning = [-edge, edge]
        outside = 1.0 - region_weights(grid, -edge, edge)
        metrics.append(
            _metric(
                "forbidden_probability",
                "禁区概率",
                None,
                float(np.sum(outside * density) * grid.dx),
                scope="level",
                reference=_harmonic_forbidden(k, omega),
                kind="解析解",
            )
        )
    elif is_bound and exp.id in ("finite-well", "double-well"):
        assert isinstance(setup.potential, PiecewiseConstantPotential)
        turning = list(setup.potential.edges)
        inside = sum(
            (
                region_weights(grid, lo, hi)
                for lo, hi, value in zip(
                    (-math.inf, *setup.potential.edges),
                    (*setup.potential.edges, math.inf),
                    setup.potential.values,
                    strict=True,
                )
                if value < energy
            ),
            np.zeros(grid.points),
        )
        forbidden = float(np.sum((1.0 - inside) * density) * grid.dx)
        if exp.id == "finite-well" and reference is not None:
            parity: Literal["even", "odd"] = "even" if k % 2 == 0 else "odd"
            metrics.append(
                _metric(
                    "forbidden_probability",
                    "禁区概率",
                    None,
                    forbidden,
                    scope="level",
                    reference=closed_form.finite_well_outside_probability(
                        float(values["depth"]), float(values["halfwidth"]), reference, parity
                    ),
                    kind="超越方程的根",
                )
            )
            metrics.append(
                _metric(
                    "decay_length",
                    "禁区衰减长度 1/κ",
                    "bohr",
                    1.0 / math.sqrt(-2.0 * energy),
                    scope="level",
                    reference=1.0 / math.sqrt(-2.0 * reference),
                    kind="超越方程的根",
                )
            )
        else:
            metrics.append(
                _metric("forbidden_probability", "禁区概率", None, forbidden, scope="level")
            )
    return turning, metrics


def _build_dirichlet(setup: _StationarySetup) -> OneDStationaryPayload:
    exp, values = setup.experiment, setup.values
    grid = DirichletGrid1D.from_spacing(setup.x_min, setup.x_max, setup.dx)
    _check_jumps(setup.potential, grid)
    sampled = setup.potential.sample(grid)
    count = setup.count
    bound = dirichlet_bound_states(grid, sampled, count)
    refinement = refine(setup.potential, setup.x_min, setup.x_max, setup.dx, count)
    box = (
        box_error_estimate(setup.potential, setup.x_min, setup.x_max, setup.dx, count, refinement)
        if setup.box_ladder
        else None
    )
    point = (
        refine(setup.potential, setup.x_min, setup.x_max, setup.dx, count, point=True)
        if setup.point_ladder
        else None
    )
    computational = setup.walls[0] == "computational"
    asymptote = min(setup.potential.asymptotes)
    v_min = float(np.min(sampled))
    index, x_display = _display_nodes(grid)

    exact, reference_kind = _reference_spectrum(setup, bound.energies)
    references = [
        exact[k] if k < len(exact) and (not computational or energy < asymptote) else None
        for k, energy in enumerate(bound.energies)
    ]

    levels: list[LevelResult] = []
    resolution_labels: list[str] = []
    order_labels: list[str] = []
    box_labels: list[str] = []
    worst_points = math.inf
    worst_order: float | None = None
    for k in range(count):
        energy = float(bound.energies[k])
        classification: Literal["bound", "box"] = (
            "box" if computational and energy > asymptote else "bound"
        )
        label = (
            f"n = {k + 1}"
            if exp.id == "infinite-well"
            else f"n = {k}"
            if exp.id == "harmonic-oscillator"
            else f"能级 {k}"
        )
        psi = bound.states[k]
        density = psi**2
        metrics: list[Metric] = []
        reference = references[k]
        metrics.append(
            _metric(
                "energy",
                "能量 E",
                "hartree",
                energy,
                scope="level",
                reference=reference,
                kind=reference_kind if reference is not None else "无",
            )
        )
        points = _half_wave_points(energy, v_min, setup.dx)
        resolved = True
        if points is not None:
            resolved = points >= HALF_WAVE_POINTS_MINIMUM
            worst_points = min(worst_points, points)
            if not resolved:
                resolution_labels.append(label)
            metrics.append(
                _metric(
                    "half_wave_points",
                    "每半波长格点数",
                    None,
                    points,
                    scope="level",
                    threshold=HALF_WAVE_POINTS_MINIMUM,
                    state="ok" if resolved else "warn",
                )
            )
        turning, forbidden_metrics = _forbidden_metrics(
            setup, grid, k, energy, density, classification == "bound", reference
        )
        metrics.extend(forbidden_metrics)
        order = refinement.observed_order[k]
        if order is not None:
            checked = classification == "bound" and resolved
            in_range = ORDER_RANGE[0] <= order <= ORDER_RANGE[1]
            if checked:
                if worst_order is None or abs(order - 2.0) > abs(worst_order - 2.0):
                    worst_order = order
                if not in_range:
                    order_labels.append(label)
            metrics.append(
                _metric(
                    "observed_order",
                    "观测收敛阶 p",
                    None,
                    order,
                    scope="level",
                    reference=2.0,
                    kind="Richardson 外推",
                    threshold=ORDER_RANGE[1] - 2.0,
                    state=("ok" if in_range else "warn") if checked else "info",
                )
            )
        point_order = None if point is None else point.observed_order[k]
        if point_order is not None:
            metrics.append(
                _metric(
                    "point_order",
                    "单侧逐点取样的收敛阶",
                    None,
                    point_order,
                    scope="level",
                    kind="Richardson 外推",
                )
            )
        grid_estimate = float(refinement.grid_error_estimate[k])
        metrics.append(
            _metric(
                "grid_estimate",
                "网格误差估计 E(Δx) − E_R",
                "hartree",
                grid_estimate,
                scope="level",
                kind="Richardson 外推",
            )
        )
        flagged = False
        if box is not None:
            below = box.below_precision[k]
            estimate = 0.0 if below else float(box.estimate[k])
            limit = max(BOX_FLAG_FLOOR_HARTREE, BOX_FLAG_FRACTION * abs(grid_estimate))
            flagged = classification == "bound" and not below and abs(estimate) > limit
            if flagged:
                box_labels.append(label)
            metrics.append(
                _metric(
                    "box_estimate",
                    "盒子误差估计 E_R(X) − E_R(2X)" + ("（低于求解精度）" if below else ""),
                    "hartree",
                    estimate,
                    scope="level",
                    kind="Richardson 外推",
                    threshold=limit,
                    state="warn" if flagged else ("ok" if classification == "bound" else "info"),
                )
            )
        if reference is not None:
            metrics.append(
                _metric(
                    "actual_error",
                    "实际误差 E(Δx) − E_精确",
                    "hartree",
                    energy - reference,
                    scope="level",
                    kind=reference_kind,
                )
            )
        levels.append(
            LevelResult(
                level=k,
                label=label,
                energy_hartree=energy,
                psi_real=_rounded(_with_boundaries(grid, psi)[index]),
                psi_imag=None,
                nodes=bound.nodes[k],
                turning_points_bohr=turning,
                classification=classification,
                box_flag=flagged,
                metrics=metrics,
            )
        )

    found: dict[WarningId, str] = {}
    if resolution_labels:
        found["resolution"] = (
            f"分辨率不足：{_labels(resolution_labels)} 每半波长不足 5 个格点"
            f"（最少 {worst_points:.1f} 个），这些能级的离散化误差已不是 O(Δx²) 的小量。"
        )
    if box_labels:
        found["box"] = (
            f"盒子影响显著：{_labels(box_labels)} 的盒子估计超过 max(1e-6 Ha, 0.1×网格估计)，"
            "计算盒壁把能级抬高了。"
        )
    if order_labels:
        found["order"] = (
            f"收敛阶偏离 2：{_labels(order_labels)} 的观测阶不在 [1.8, 2.2] 内，"
            "Richardson 估计不可信。"
        )
    warnings = _warnings(found)

    gram = bound.states @ bound.states.T * grid.dx
    deviation = float(np.max(np.abs(gram - np.eye(count))))
    trust = [
        _metric(
            "orthonormality",
            "正交归一 max|⟨ψᵢ|ψⱼ⟩ − δᵢⱼ|",
            None,
            deviation,
            threshold=NORM_TOLERANCE,
            state="ok" if deviation <= NORM_TOLERANCE else "error",
        ),
        _metric(
            "nodes",
            "节点数 = 序号的能级数",
            None,
            float(sum(1 for k, nodes in enumerate(bound.nodes) if nodes == k)),
            reference=float(count),
            threshold=None,
            state="ok" if all(nodes == k for k, nodes in enumerate(bound.nodes)) else "error",
        ),
    ]
    run_metrics: list[Metric] = []
    if exp.id == "infinite-well":
        width = float(values["width"])
        discrete = [
            closed_form.infinite_well_discrete_energy(k + 1, width, setup.dx) for k in range(count)
        ]
        spread = max(
            abs(float(bound.energies[k]) - discrete[k]) / abs(discrete[k]) for k in range(count)
        )
        trust.append(
            _metric(
                "discrete_spectrum",
                "与离散精确谱的相对差",
                None,
                spread,
                kind="离散精确谱",
                threshold=1e-12,
                state="ok" if spread <= 1e-12 else "error",
            )
        )
        run_metrics.append(
            _metric("spectrum_ceiling", "离散谱上限 2/Δx²", "hartree", 2.0 / setup.dx**2)
        )
    trust.append(
        _metric("order", "可判定收敛阶的束缚能级数", None, 0)
        if worst_order is None
        else _metric(
            "order",
            "最偏离 2 的观测收敛阶",
            None,
            worst_order,
            reference=2.0,
            kind="Richardson 外推",
            threshold=ORDER_RANGE[1] - 2.0,
            state="warn" if order_labels else "ok",
        )
    )
    if box is not None:
        bound_estimates = [
            abs(float(estimate))
            for estimate, level in zip(box.estimate, levels, strict=True)
            if level.classification == "bound"
        ]
        trust.append(
            _metric("box", "可判定盒子误差的束缚能级数", None, 0)
            if not bound_estimates
            else _metric(
                "box",
                "束缚态盒子估计的最大绝对值",
                "hartree",
                max(bound_estimates),
                threshold=BOX_FLAG_FLOOR_HARTREE,
                state="warn" if box_labels else "ok",
            )
        )
    trust.append(
        _metric(
            "resolution",
            "最少的每半波长格点数",
            None,
            worst_points,
            threshold=HALF_WAVE_POINTS_MINIMUM,
            state="warn" if resolution_labels else "ok",
        )
    )
    if exp.id == "finite-well":
        run_metrics.append(
            _metric(
                "bound_count",
                "束缚态数",
                None,
                float(sum(1 for level in levels if level.classification == "bound")),
                reference=float(len(exact)),
                kind="超越方程的根",
            )
        )
    if exp.id == "double-well":
        e0, e1 = references[:2]
        splitting = e1 - e0 if e0 is not None and e1 is not None else None
        run_metrics.append(
            _metric(
                "delta_e",
                "劈裂 ΔE = E₁ − E₀",
                "hartree",
                float(bound.energies[1] - bound.energies[0]),
                reference=splitting,
                kind="超越方程的根" if splitting is not None else "无",
            )
        )

    convergence = OneDConvergence(
        dx_bohr=list(refinement.dx),
        energies_hartree=[[float(v) for v in row] for row in refinement.energies],
        richardson_hartree=[float(v) for v in refinement.richardson],
        grid_error_estimate_hartree=[float(v) for v in refinement.grid_error_estimate],
        observed_order=list(refinement.observed_order),
        reference_hartree=references,
        point_sampling=None
        if point is None
        else OneDPointSampling(
            energies_hartree=[[float(v) for v in row] for row in point.energies],
            observed_order=list(point.observed_order),
        ),
    )
    box_model = (
        None
        if box is None
        else OneDBoxEstimate(
            x_min_doubled_bohr=box.x_min_doubled,
            x_max_doubled_bohr=box.x_max_doubled,
            box_error_estimate_hartree=[
                0.0 if below else float(value)
                for value, below in zip(box.estimate, box.below_precision, strict=True)
            ],
            below_precision=list(box.below_precision),
        )
    )
    metadata = OneDMetadata(
        experiment=exp.id,
        title=exp.title,
        parameters=_parameter_echo(exp, values),
        units=OneDUnits(),
        boundary="dirichlet",
        scheme=None,
        x_min_bohr=setup.x_min,
        x_max_bohr=setup.x_max,
        points=grid.points,
        dx_bohr=setup.dx,
        display_stride=int(index[1] - index[0]),
        potential_sampling=setup.potential.sampling,
        jumps_on_nodes=not isinstance(setup.potential, PiecewiseConstantPotential)
        or setup.potential.jumps_on_nodes(grid),
        sign_convention=_DIRICHLET_SIGN,
        walls=OneDWalls(left=setup.walls[0], right=setup.walls[1]),
        references=list(_STATIONARY_REFERENCES),
        warnings=warnings,
        deliberate_demo=_demo(exp, values),
    )
    return OneDStationaryPayload(
        metadata=metadata,
        x_bohr=_rounded(x_display),
        potential_hartree=_rounded(setup.potential.evaluate(x_display)),
        potential_knots=_knots(setup.potential),
        levels=levels,
        convergence=convergence,
        box=box_model,
        headline_metric_ids={view: list(ids) for view, ids in exp.headline_metric_ids.items()},
        metrics=run_metrics,
        trust=trust,
        warnings=warnings,
    )


def _cyclic_nodes(psi: FloatArray) -> int:
    start = int(np.argmax(np.abs(psi)))
    rolled = np.roll(psi, -start)
    return count_nodes(np.append(rolled, rolled[0]))


def _build_ring(setup: _StationarySetup) -> OneDStationaryPayload:
    exp, values = setup.experiment, setup.values
    basis: Literal["complex", "real"] = "complex" if values["basis"] == "complex" else "real"
    grid = PeriodicGrid1D(setup.x_min, setup.x_max, RING_POINTS)
    states = ring_states(grid, RING_M_MAX, basis)
    index, x_display = _display_nodes(grid)
    levels: list[LevelResult] = []
    worst_points = math.inf
    spread = 0.0
    for k, m in enumerate(states.m):
        psi = states.states[k]
        energy = float(states.energies[k])
        discrete = 2.0 * math.sin(m * grid.dx / 2.0) ** 2 / grid.dx**2
        # The zero mode has no relative scale; use its absolute error in hartree.
        spread = max(spread, abs(energy - discrete) / (abs(discrete) if m else 1.0))
        if basis == "complex":
            label = "m = 0" if m == 0 else f"m = {m:+d}"
        else:
            label = (
                "1"
                if m == 0
                else f"{'cos' if states.parity[k] == 'even' else 'sin'} {'' if m == 1 else m}x"
            )
        metrics = [
            _metric(
                "energy",
                "能量 E",
                "hartree",
                energy,
                scope="level",
                reference=closed_form.ring_energy(m),
                kind="解析解",
            ),
            _metric(
                "current",
                "概率流 j（离散边流）",
                "(hbar/hartree)^-1",
                float(states.current[k]),
                scope="level",
                reference=closed_form.ring_current(m) if basis == "complex" else 0.0,
                kind="解析解",
            ),
        ]
        points = _half_wave_points(energy, 0.0, grid.dx)
        if points is not None:
            worst_points = min(worst_points, points)
            metrics.append(
                _metric(
                    "half_wave_points",
                    "每半波长格点数",
                    None,
                    points,
                    scope="level",
                    threshold=HALF_WAVE_POINTS_MINIMUM,
                    state="ok" if points >= HALF_WAVE_POINTS_MINIMUM else "warn",
                )
            )
        levels.append(
            LevelResult(
                level=k,
                label=label,
                energy_hartree=energy,
                psi_real=_rounded(np.real(psi)[index]),
                psi_imag=_rounded(np.imag(psi)[index]) if basis == "complex" else None,
                nodes=None if basis == "complex" else _cyclic_nodes(np.real(psi)),
                turning_points_bohr=[],
                classification="bound",
                box_flag=False,
                metrics=metrics,
            )
        )
    gram = states.states.conj() @ states.states.T * grid.dx
    deviation = float(np.max(np.abs(gram - np.eye(len(states.m)))))
    resolution_ok = worst_points >= HALF_WAVE_POINTS_MINIMUM
    found: dict[WarningId, str] = {}
    if not resolution_ok:
        found["resolution"] = f"分辨率不足：每半波长最少只有 {worst_points:.1f} 个格点。"
    warnings = _warnings(found)
    trust = [
        _metric(
            "orthonormality",
            "正交归一 max|⟨ψᵢ|ψⱼ⟩ − δᵢⱼ|",
            None,
            deviation,
            threshold=NORM_TOLERANCE,
            state="ok" if deviation <= NORM_TOLERANCE else "error",
        ),
        _metric(
            "discrete_spectrum",
            "与离散精确谱的相对差",
            None,
            spread,
            kind="离散精确谱",
            threshold=1e-12,
            state="ok" if spread <= 1e-12 else "error",
        ),
        _metric(
            "resolution",
            "最少的每半波长格点数",
            None,
            worst_points,
            threshold=HALF_WAVE_POINTS_MINIMUM,
            state="ok" if resolution_ok else "warn",
        ),
    ]
    sign = (
        "复基：ψ_m 在 x = 0 处为正实数"
        if basis == "complex"
        else "实基：cos 态在 x = 0 处为正，sin 态在 x = 0 处斜率为正"
    )
    metadata = OneDMetadata(
        experiment=exp.id,
        title=exp.title,
        parameters=_parameter_echo(exp, values),
        units=OneDUnits(),
        boundary="periodic",
        scheme=None,
        x_min_bohr=setup.x_min,
        x_max_bohr=setup.x_max,
        points=grid.points,
        dx_bohr=grid.dx,
        display_stride=int(index[1] - index[0]),
        potential_sampling="cell-average",
        jumps_on_nodes=True,
        sign_convention=sign,
        walls=OneDWalls(left="periodic", right="periodic"),
        references=list(_STATIONARY_REFERENCES),
        warnings=warnings,
        deliberate_demo=_demo(exp, values),
    )
    return OneDStationaryPayload(
        metadata=metadata,
        x_bohr=_rounded(x_display),
        potential_hartree=_rounded(np.zeros(len(index))),
        potential_knots=None,
        levels=levels,
        convergence=None,
        box=None,
        headline_metric_ids={view: list(ids) for view, ids in exp.headline_metric_ids.items()},
        metrics=[],
        trust=trust,
        warnings=warnings,
    )
