# ruff: noqa: RUF001 -- the Chinese UI text below uses full-width punctuation on purpose.
"""Deterministic payload builders of the one-dimensional lab.

``build_stationary`` and ``build_evolution`` take a validated parameter set
(:func:`quviz.lab1d.catalog.parse_values`) and return the payload the route
serves; the same input built twice gives identical bytes (no timing fields,
no randomness). The experiment constants of spec section 6 live here; the
catalogue owns only what a reader can change. Every verdict -- ``trust`` rows,
``warnings``, the deliberate-demo note -- is computed here (spec D14), and the
front end displays it verbatim.

:func:`stationary_workload` and :func:`evolution_workload` size a request
without solving anything, so the route can refuse it before a builder runs.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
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
    FRAMES,
    LevelResult,
    Metric,
    MetricState,
    OneDBoxEstimate,
    OneDConvergence,
    OneDDeliberateDemo,
    OneDDeliberateDemoNote,
    OneDEvolutionMetadata,
    OneDEvolutionPayload,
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
    Series,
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
from quviz.solvers.propagate import (
    EDGE_THRESHOLD,
    EvolutionResult,
    Region,
    crank_nicolson,
    gaussian_packet,
    split_operator,
)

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


#: Time-evolution verdict thresholds (spec section 6).
CN_ENERGY_TOLERANCE: Final = 1e-10
SPLIT_ENERGY_TOLERANCE: Final = 1e-3
CONTINUITY_TOLERANCE: Final = 1e-10
FLUX_IDENTITY_TOLERANCE: Final = 1e-11
CN_RESOLUTION_LIMIT: Final = 0.5
SPLIT_RESOLUTION_LIMIT: Final = math.pi
TIME_STEP_LIMIT: Final = 0.15

#: Time-evolution experiment constants (spec section 6).
TUNNELLING_DEPTH_HARTREE: Final = 10.0
TUNNELLING_DURATION_AU: Final = 40.0
TUNNELLING_SUBSTEPS: Final = 34
WELL_WIDTH_BOHR: Final = 2.0
WELL_DX_BOHR: Final = 1.0 / 128.0
WELL_DURATION_AU: Final = 3.4
WELL_SUBSTEPS: Final = 30
PACKET_X0_BOHR: Final = -10.0
PACKET_SIGMA0_BOHR: Final = 2.0
PACKET_DURATION_AU: Final = 12.0
FREE_BOX_BOHR: Final = 40.0
FREE_DT_AU: Final = 0.005
RING_PACKET_DX_BOHR: Final = 0.2
RING_PACKET_DT_AU: Final = 0.05
COHERENT_OMEGA: Final = 1.0
COHERENT_BOX_BOHR: Final = 10.0
COHERENT_CN_DX_BOHR: Final = 0.01
COHERENT_SPLIT_POINTS: Final = 256
COHERENT_FRAME_INTERVAL_AU: Final = math.pi / 30.0
BARRIER_BOX_BOHR: Final = 90.0
BARRIER_DX_BOHR: Final = 0.05
BARRIER_X0_BOHR: Final = -25.0
BARRIER_SIGMA0_BOHR: Final = 5.0
BARRIER_TRAVEL_BOHR: Final = 55.0
BARRIER_MAX_DT_AU: Final = 0.02

_CN_REFERENCES: Final = ("griffiths2018qm", "crank1947")
_SPLIT_REFERENCES: Final = ("griffiths2018qm", "feit1982-spectral")


# --- evolution --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _EvolutionSetup:
    experiment: Experiment
    values: Mapping[str, ParameterValue]
    scheme: Literal["crank-nicolson", "split-operator"]
    grid: DirichletGrid1D | PeriodicGrid1D
    potential: Potential
    walls: tuple[WallKind, WallKind]
    dt: float
    substeps: int
    packet: tuple[float, float, float] | None


@dataclass(frozen=True, slots=True)
class EvolutionWorkload:
    """What the route guard needs: the scheme, grid points and time steps."""

    scheme: Literal["crank-nicolson", "split-operator"]
    points: int
    steps: int


def _evolution_setup(experiment_id: str, values: Mapping[str, ParameterValue]) -> _EvolutionSetup:
    exp = experiment(experiment_id)
    if exp.kind != "evolution":
        raise ValueError(f"实验 {exp.id} 是定态实验，不能请求演化载荷")
    flat = PiecewiseConstantPotential((), (0.0,))
    computational: tuple[WallKind, WallKind] = ("computational", "computational")
    cn: Literal["crank-nicolson"] = "crank-nicolson"
    if exp.id == "well-superposition":
        half = WELL_WIDTH_BOHR / 2.0
        grid: DirichletGrid1D | PeriodicGrid1D = DirichletGrid1D.from_spacing(
            -half, half, WELL_DX_BOHR
        )
        dt = WELL_DURATION_AU / ((FRAMES - 1) * WELL_SUBSTEPS)
        return _EvolutionSetup(
            exp, values, cn, grid, flat, ("physical", "physical"), dt, WELL_SUBSTEPS, None
        )
    if exp.id == "free-packet":
        grid = DirichletGrid1D.from_spacing(-FREE_BOX_BOHR, FREE_BOX_BOHR, float(values["dx"]))
        substeps = round(PACKET_DURATION_AU / ((FRAMES - 1) * FREE_DT_AU))
        packet = (PACKET_X0_BOHR, PACKET_SIGMA0_BOHR, float(values["k"]))
        return _EvolutionSetup(
            exp, values, cn, grid, flat, computational, FREE_DT_AU, substeps, packet
        )
    if exp.id == "ring-packet":
        grid = PeriodicGrid1D.from_spacing(-FREE_BOX_BOHR, FREE_BOX_BOHR, RING_PACKET_DX_BOHR)
        substeps = round(PACKET_DURATION_AU / ((FRAMES - 1) * RING_PACKET_DT_AU))
        packet = (PACKET_X0_BOHR, PACKET_SIGMA0_BOHR, float(values["k"]))
        return _EvolutionSetup(
            exp,
            values,
            "split-operator",
            grid,
            flat,
            ("periodic", "periodic"),
            RING_PACKET_DT_AU,
            substeps,
            packet,
        )
    if exp.id == "coherent-state":
        substeps = round(float(values["substeps"]))
        dt = COHERENT_FRAME_INTERVAL_AU / substeps
        oscillator = HarmonicPotential(COHERENT_OMEGA)
        if values["scheme"] == "split-operator":
            grid = PeriodicGrid1D(-COHERENT_BOX_BOHR, COHERENT_BOX_BOHR, COHERENT_SPLIT_POINTS)
            return _EvolutionSetup(
                exp,
                values,
                "split-operator",
                grid,
                oscillator,
                ("periodic", "periodic"),
                dt,
                substeps,
                None,
            )
        grid = DirichletGrid1D.from_spacing(
            -COHERENT_BOX_BOHR, COHERENT_BOX_BOHR, COHERENT_CN_DX_BOHR
        )
        return _EvolutionSetup(exp, values, cn, grid, oscillator, computational, dt, substeps, None)
    if exp.id == "barrier":
        grid = DirichletGrid1D.from_spacing(-BARRIER_BOX_BOHR, BARRIER_BOX_BOHR, BARRIER_DX_BOHR)
        k0 = math.sqrt(2.0 * float(values["energy"]))
        interval = BARRIER_TRAVEL_BOHR / k0 / (FRAMES - 1)
        substeps = math.ceil(interval / BARRIER_MAX_DT_AU - 1e-9)
        half = float(values["width"]) / 2.0
        height = float(values["height"])
        barrier = PiecewiseConstantPotential((-half, half), (0.0, height, 0.0)) if height else flat
        packet = (BARRIER_X0_BOHR, BARRIER_SIGMA0_BOHR, k0)
        return _EvolutionSetup(
            exp, values, cn, grid, barrier, computational, interval / substeps, substeps, packet
        )
    grid = DirichletGrid1D.from_spacing(
        -DOUBLE_WELL_BOX_BOHR, DOUBLE_WELL_BOX_BOHR, DOUBLE_WELL_DX_BOHR
    )
    well = _double_well(TUNNELLING_DEPTH_HARTREE, float(values["sep"]))
    dt = TUNNELLING_DURATION_AU / ((FRAMES - 1) * TUNNELLING_SUBSTEPS)
    return _EvolutionSetup(
        exp, values, cn, grid, well, computational, dt, TUNNELLING_SUBSTEPS, None
    )


def evolution_workload(
    experiment_id: str, values: Mapping[str, ParameterValue]
) -> EvolutionWorkload:
    """Grid points and time steps of one evolution request, without propagating."""

    setup = _evolution_setup(experiment_id, values)
    _check_jumps(setup.potential, setup.grid)
    return EvolutionWorkload(setup.scheme, setup.grid.points, (FRAMES - 1) * setup.substeps)


def _series(
    series_id: str,
    label: str,
    unit: str | None,
    scale: Literal["linear", "log"],
    values: Sequence[float] | FloatArray,
    *,
    reference: Sequence[float] | FloatArray | None = None,
    kind: ReferenceKind = "无",
    threshold: float | None = None,
) -> Series:
    return Series(
        id=series_id,
        label=label,
        unit=unit,
        scale=scale,
        values=[float(v) for v in values],
        reference_values=None if reference is None else [float(v) for v in reference],
        reference_kind=kind if reference is not None else "无",
        threshold=threshold,
    )


def build_evolution(
    experiment_id: str, values: Mapping[str, ParameterValue]
) -> OneDEvolutionPayload:
    """The evolution payload (all 121 frames) of one validated parameter set."""

    setup = _evolution_setup(experiment_id, values)
    exp, grid = setup.experiment, setup.grid
    _check_jumps(setup.potential, grid)
    sampled = setup.potential.sample(grid)
    x = grid.coordinates
    regions: tuple[Region, ...] = ()
    cuts: dict[str, float] = {}
    expansion: tuple[FloatArray, FloatArray, FloatArray] | None = None
    two_level: tuple[float, float] | None = None
    if setup.packet is not None:
        x0, sigma0, k0 = setup.packet
        psi0 = gaussian_packet(grid, x0=x0, sigma0=sigma0, k0=k0)
    elif exp.id == "well-superposition":
        assert isinstance(grid, DirichletGrid1D)
        chosen = {"1": (0,), "1-2": (0, 1), "1-3": (0, 2)}[str(setup.values["states"])]
        stationary = dirichlet_bound_states(grid, sampled, 3)
        coefficients = np.zeros(3)
        coefficients[list(chosen)] = 1.0 / math.sqrt(len(chosen))
        psi0 = (coefficients @ stationary.states).astype(np.complex128)
        expansion = (coefficients, stationary.energies, stationary.states)
    elif exp.id == "coherent-state":
        omega = COHERENT_OMEGA
        shifted = np.exp(-omega * (x - float(setup.values["x0"])) ** 2 / 2.0)
        psi0 = (shifted / grid.norm(shifted)).astype(np.complex128)
    else:
        assert isinstance(grid, DirichletGrid1D)
        pair = dirichlet_bound_states(grid, sampled, 2)
        psi0 = ((pair.states[0] + pair.states[1]) / math.sqrt(2.0)).astype(np.complex128)
        right = region_weights(grid, 0.0, grid.x_max)
        overlap = float(np.sum(right * pair.states[0] * pair.states[1]) * grid.dx)
        two_level = (float(pair.energies[1] - pair.energies[0]), overlap)
        regions = (Region("left", grid.x_min, 0.0), Region("right", 0.0, grid.x_max))
    if exp.id == "barrier":
        half = float(setup.values["width"]) / 2.0
        regions = (
            Region("left", grid.x_min, -half),
            Region("barrier", -half, half),
            Region("right", half, grid.x_max),
        )
        cuts = {"right": half}

    if setup.scheme == "crank-nicolson":
        result = crank_nicolson(
            grid,
            sampled,
            psi0,
            dt=setup.dt,
            substeps=setup.substeps,
            wall_kind=setup.walls[0],
            regions=regions,
            cuts=cuts,
            max_display_points=MAX_DISPLAY_POINTS,
        )
    else:
        assert isinstance(grid, PeriodicGrid1D)
        result = split_operator(
            grid,
            sampled,
            psi0,
            dt=setup.dt,
            substeps=setup.substeps,
            regions=regions,
            cuts=cuts,
            max_display_points=MAX_DISPLAY_POINTS,
        )
        result = replace(result, mean_x=_wrapped_centres(result.mean_x, grid))
    return _evolution_payload(setup, result, sampled, expansion, two_level)


def _wrapped_centres(centres: FloatArray, grid: PeriodicGrid1D) -> FloatArray:
    """Choose the left endpoint when roundoff puts a seam crossing on either side."""
    period = grid.x_max - grid.x_min
    wrapped = grid.x_min + np.remainder(centres - grid.x_min, period)
    return np.where(grid.x_max - wrapped <= 8 * math.ulp(period), grid.x_min, wrapped)


@dataclass(frozen=True, slots=True)
class _EvolutionReference:
    kind: ReferenceKind
    mean_x: FloatArray
    sigma_x: FloatArray
    density: FloatArray


def _evolution_reference(
    setup: _EvolutionSetup,
    result: EvolutionResult,
    expansion: tuple[FloatArray, FloatArray, FloatArray] | None,
) -> _EvolutionReference | None:
    grid, times, display_x = setup.grid, result.times, result.display_x
    exp, values = setup.experiment, setup.values
    period = grid.x_max - grid.x_min
    if setup.packet is not None and exp.id != "barrier":
        x0, sigma0, k0 = setup.packet
        centre = np.asarray([closed_form.free_gaussian_mean(x0, k0, float(t)) for t in times])
        sigma_reference = np.asarray(
            [closed_form.free_gaussian_width(sigma0, float(t)) for t in times]
        )
        if isinstance(grid, PeriodicGrid1D):
            kind: ReferenceKind = "周期化解析解"
            mean_reference = _wrapped_centres(centre, grid)
            reference_density = np.asarray(
                [
                    closed_form.periodized_gaussian_density(
                        display_x, float(t), period=period, x0=x0, sigma0=sigma0, k0=k0
                    )
                    for t in times
                ]
            )
        else:
            kind = "解析解"
            mean_reference = centre
            reference_density = np.asarray(
                [
                    closed_form.free_gaussian_density(
                        display_x, float(t), x0=x0, sigma0=sigma0, k0=k0
                    )
                    for t in times
                ]
            )
    elif exp.id == "coherent-state":
        kind = "解析解"
        x0 = float(values["x0"])
        omega = COHERENT_OMEGA
        mean_reference = np.asarray(
            [closed_form.coherent_state_mean(x0, omega, float(t)) for t in times]
        )
        sigma_reference = np.full(FRAMES, 1.0 / math.sqrt(2.0 * omega))
        reference_density = np.asarray(
            [
                math.sqrt(omega / math.pi) * np.exp(-omega * (display_x - centre) ** 2)
                for centre in mean_reference
            ]
        )
    elif expansion is not None:
        kind = "离散精确谱"
        coefficients, energies, states = expansion
        full_x = grid.coordinates
        means, spreads, densities = [], [], []
        for t in times:
            psi_t = (coefficients * np.exp(-1j * energies * t)) @ states
            rho = np.abs(psi_t) ** 2
            mean = float(np.sum(full_x * rho) * grid.dx)
            means.append(mean)
            spreads.append(math.sqrt(max(float(np.sum((full_x - mean) ** 2 * rho) * grid.dx), 0.0)))
            densities.append(np.abs(_with_boundaries(grid, psi_t)[result.display_index]) ** 2)
        mean_reference, sigma_reference = np.asarray(means), np.asarray(spreads)
        reference_density = np.asarray(densities)
    else:
        return None
    return _EvolutionReference(kind, mean_reference, sigma_reference, reference_density)


def _frame_series(
    result: EvolutionResult,
    reference: _EvolutionReference | None,
    two_level_curve: FloatArray | None,
    split: bool,
) -> list[Series]:
    kind: ReferenceKind = "无" if reference is None else reference.kind
    mean_reference = None if reference is None else reference.mean_x
    sigma_reference = None if reference is None else reference.sigma_x
    energy_limit = SPLIT_ENERGY_TOLERANCE if split else CN_ENERGY_TOLERANCE
    series = [
        _series("norm_error", "|N − 1|", None, "log", result.norm_error, threshold=NORM_TOLERANCE),
        _series(
            "energy_drift",
            "⟨H⟩ 相对起伏" if split else "⟨H⟩ 相对漂移",
            None,
            "log",
            result.energy_drift,
            threshold=energy_limit,
        ),
        _series(
            "continuity_residual",
            "相对连续性残差",
            None,
            "log",
            result.continuity_residual,
            threshold=None if split else CONTINUITY_TOLERANCE,
        ),
        _series(
            "mean_x", "⟨x⟩", "bohr", "linear", result.mean_x, reference=mean_reference, kind=kind
        ),
        _series(
            "sigma_x", "σₓ", "bohr", "linear", result.sigma_x, reference=sigma_reference, kind=kind
        ),
    ]
    if result.edge_probability is not None:
        series.append(
            _series(
                "edge_probability",
                "盒壁带概率",
                None,
                "log",
                result.edge_probability,
                threshold=EDGE_THRESHOLD,
            )
        )
    if "barrier" in result.regions:
        series.extend(
            [
                _series("p_left", "左侧概率 P_L", None, "linear", result.regions["left"]),
                _series("p_barrier", "势垒内概率", None, "linear", result.regions["barrier"]),
                _series("p_right", "右侧概率 P_R", None, "linear", result.regions["right"]),
                _series("flux_right", "通过右缘的累积通量 Φ", None, "linear", result.flux["right"]),
            ]
        )
    if two_level_curve is not None:
        series.extend(
            [
                _series("p_left", "左侧概率 P_L", None, "linear", result.regions["left"]),
                _series(
                    "p_right",
                    "右侧概率 P_R",
                    None,
                    "linear",
                    result.regions["right"],
                    reference=two_level_curve,
                    kind="两能级公式",
                ),
            ]
        )

    return series


def _evolution_verdicts(
    setup: _EvolutionSetup, result: EvolutionResult, sampled: FloatArray, series: list[Series]
) -> tuple[list[Metric], list[Metric], list[OneDWarning]]:
    """Per-run extremes and their thresholds use the unrounded solver diagnostics."""
    metrics: list[Metric] = []
    trust: list[Metric] = []
    split = setup.scheme == "split-operator"
    trust_ids = {
        "norm_error": "norm",
        "energy_drift": "energy",
        "continuity_residual": "continuity",
        "edge_probability": "edge",
    }
    for entry in series:
        if entry.id not in trust_ids:
            continue
        peak = max(entry.values)
        state: MetricState = "info"
        if entry.threshold is not None:
            if peak <= entry.threshold:
                state = "ok"
            elif entry.id == "edge_probability" or (split and entry.id == "energy_drift"):
                state = "warn"
            else:
                state = "error"
        metric = _metric(
            f"{entry.id}_max",
            f"{entry.label}的最大值",
            None,
            peak,
            threshold=entry.threshold,
            state=state,
        )
        metrics.append(metric)
        trust.append(metric.model_copy(update={"id": trust_ids[entry.id]}))

    v_min = float(np.min(sampled))
    if setup.packet is not None:
        _, sigma0, k0 = setup.packet
        k_max = abs(k0) + 3.0 / (2.0 * sigma0)
    else:
        k_max = math.sqrt(max(2.0 * (result.energy0 + 3.0 * result.energy_spread - v_min), 0.0))
    resolution = k_max * setup.grid.dx
    resolution_limit = SPLIT_RESOLUTION_LIMIT if split else CN_RESOLUTION_LIMIT
    resolved = resolution < resolution_limit if split else resolution <= resolution_limit
    step_measure = 3.0 * result.energy_spread * setup.dt / 2.0
    found: dict[WarningId, str] = {}
    if not resolved:
        found["resolution"] = (
            f"分辨率不足：k_max·Δx = {resolution:.2f} ≥ π，动量超出网格能表示的范围。"
            if split
            else f"分辨率不足：k_max·Δx = {resolution:.2f} > 0.5，网格上的数值色散会拖慢波包。"
        )
    if result.first_edge_frame is not None:
        frame = result.first_edge_frame
        found["wall"] = (
            f"波包触及计算盒壁：盒壁带概率在第 {frame} 帧（t = {result.times[frame]:.2f} ħ/Eₕ）"
            "首次超过 1e-6，之后的画面含盒壁反射。"
        )
    if not split and step_measure > TIME_STEP_LIMIT:
        found["time_step"] = (
            f"时间步偏大：3ΔH·Δt/2 = {step_measure:.3f} > 0.15，"
            "Crank–Nicolson 的相位误差显著（守恒量仍然精确）。"
        )
    drift_max = float(np.max(result.energy_drift))
    if split and drift_max > SPLIT_ENERGY_TOLERANCE:
        found["split_energy"] = (
            f"分裂算符的能量起伏：⟨H⟩ 的相对起伏 {drift_max:.2e} > 1e-3，"
            "这是 O(Δt²) 的格式误差，不是漂移。"
        )
    warnings = _warnings(found)
    trust.append(
        _metric(
            "resolution",
            "k_max·Δx",
            None,
            resolution,
            threshold=resolution_limit,
            state="ok" if resolved else "warn",
        )
    )
    if not split:
        trust.append(
            _metric(
                "time_step",
                "3ΔH·Δt/2",
                None,
                step_measure,
                threshold=TIME_STEP_LIMIT,
                state="ok" if step_measure <= TIME_STEP_LIMIT else "warn",
            )
        )

    return metrics, trust, warnings


def _barrier_metrics(setup: _EvolutionSetup, result: EvolutionResult) -> list[Metric]:
    values = setup.values
    assert setup.packet is not None
    _, sigma0, k0 = setup.packet
    height, width = float(values["height"]), float(values["width"])
    mean_t = closed_form.momentum_averaged_transmission(k0, 1.0 / (2.0 * sigma0), height, width)
    plane = closed_form.barrier_transmission(float(values["energy"]), height, width)
    p_right = np.asarray(result.regions["right"])
    flux = np.asarray(result.flux["right"])
    identity = float(np.max(np.abs(p_right - p_right[0] - flux)))
    return [
        _metric(
            "p_right_final",
            "t = T 时的右侧概率 P_R",
            None,
            float(p_right[-1]),
            reference=mean_t,
            kind="动量平均透射率",
        ),
        _metric(
            "transmission_mean",
            "动量平均透射率 T̄",
            None,
            mean_t,
            reference=plane,
            kind="解析解",
        ),
        _metric("transmission_plane_wave", "平面波透射率 𝒯(E₀)", None, plane),
        _metric(
            "flux_identity",
            "max|P_R(t) − P_R(0) − Φ(t)|",
            None,
            identity,
            threshold=FLUX_IDENTITY_TOLERANCE,
            state="ok" if identity <= FLUX_IDENTITY_TOLERANCE else "error",
        ),
    ]


def _tunnelling_metrics(
    setup: _EvolutionSetup,
    result: EvolutionResult,
    delta_e: float,
    overlap: float,
    final_reference: float,
) -> list[Metric]:
    values = setup.values
    exact = closed_form.double_well_levels(
        TUNNELLING_DEPTH_HARTREE, DOUBLE_WELL_WIDTH_BOHR, float(values["sep"]), 2
    )
    p_right = np.asarray(result.regions["right"])
    return [
        _metric(
            "tunnelling_period",
            "隧穿周期 2π/ΔE",
            "hbar/hartree",
            2.0 * math.pi / delta_e,
            reference=2.0 * math.pi / float(exact[1] - exact[0]),
            kind="超越方程的根",
        ),
        _metric(
            "p_right_final",
            "t = T 时的右侧概率 P_R",
            None,
            float(p_right[-1]),
            reference=final_reference,
            kind="两能级公式",
        ),
        _metric(
            "p_right_max",
            "右侧概率的最大值",
            None,
            float(np.max(p_right)),
            reference=0.5 + abs(overlap),
            kind="两能级公式",
        ),
    ]


def _superposition_metrics(
    grid: DirichletGrid1D | PeriodicGrid1D,
    mean_x: FloatArray,
    expansion: tuple[FloatArray, FloatArray, FloatArray],
) -> list[Metric]:
    metrics: list[Metric] = []
    coefficients, energies, states = expansion
    members = [int(index) for index in np.nonzero(coefficients)[0]]
    # A single stationary state does not move: its reference amplitude is 0 and it has
    # no beat. Two states beat with the discrete dipole element |<a|x|b>| as amplitude.
    dipole = 0.0
    if len(members) == 2:
        a, b = members
        dipole = abs(float(np.sum(grid.coordinates * states[a] * states[b]) * grid.dx))
    metrics.append(
        _metric(
            "mean_x_amplitude",
            "⟨x⟩ 的振幅",
            "bohr",
            float((np.max(mean_x) - np.min(mean_x)) / 2.0),
            reference=dipole,
            kind="离散精确谱",
        )
    )
    if len(members) == 2:
        a, b = members
        continuum = closed_form.infinite_well_energy(b + 1, WELL_WIDTH_BOHR) - (
            closed_form.infinite_well_energy(a + 1, WELL_WIDTH_BOHR)
        )
        metrics.append(
            _metric(
                "beat_period",
                "拍频周期 2π/ΔE",
                "hbar/hartree",
                2.0 * math.pi / float(energies[b] - energies[a]),
                reference=2.0 * math.pi / continuum,
                kind="解析解",
            )
        )
    return metrics


def _reference_metrics(
    setup: _EvolutionSetup, result: EvolutionResult, reference: _EvolutionReference
) -> list[Metric]:
    # Use trapezoidal weights on the displayed Dirichlet nodes, including the
    # potentially shorter last interval. Both periodic experiments retain every node.
    density_difference = (np.abs(result.psi) ** 2 - reference.density) ** 2
    if isinstance(setup.grid, PeriodicGrid1D):
        squared_norm = np.sum(density_difference, axis=1) * setup.grid.dx
        position_error = math.remainder(
            float(result.mean_x[-1] - reference.mean_x[-1]), setup.grid.x_max - setup.grid.x_min
        )
    else:
        squared_norm = np.asarray(np.trapezoid(density_difference, x=result.display_x, axis=1))
        position_error = float(result.mean_x[-1] - reference.mean_x[-1])
    metrics = [
        _metric(
            "mean_x_final",
            "t = T 时的 ⟨x⟩",
            "bohr",
            float(result.mean_x[-1]),
            reference=float(reference.mean_x[-1]),
            kind=reference.kind,
            error=position_error,
        ),
        _metric(
            "density_error_max",
            "与参照密度的最大 L2 偏差",
            "bohr^-1/2",
            math.sqrt(float(np.max(squared_norm))),
            kind=reference.kind,
        ),
    ]
    if setup.experiment.id == "free-packet":
        assert setup.packet is not None
        k0 = setup.packet[2]
        dx = setup.grid.dx
        metrics.append(
            _metric(
                "group_velocity",
                "半离散群速度 sin(k₀Δx)/Δx",
                "bohr/(hbar/hartree)",
                math.sin(k0 * dx) / dx,
                reference=k0,
                kind="解析解",
            )
        )
    if setup.experiment.id == "coherent-state":
        metrics.append(
            _metric(
                "mean_x_max_deviation",
                "⟨x⟩ 与 x₀cos t 的最大偏差",
                "bohr",
                float(np.max(np.abs(result.mean_x - reference.mean_x))),
                kind="解析解",
            )
        )
        metrics.append(
            _metric(
                "energy_change_max",
                "⟨H⟩ 的最大绝对变化",
                "hartree",
                float(np.max(result.energy_drift)) * max(abs(result.energy0), 1e-12),
            )
        )
    return metrics


def _evolution_payload(
    setup: _EvolutionSetup,
    result: EvolutionResult,
    sampled: FloatArray,
    expansion: tuple[FloatArray, FloatArray, FloatArray] | None,
    two_level: tuple[float, float] | None,
) -> OneDEvolutionPayload:
    exp, values, grid = setup.experiment, setup.values, setup.grid
    split = setup.scheme == "split-operator"
    reference = _evolution_reference(setup, result, expansion)
    two_level_curve = None
    if two_level is not None:
        delta_e, overlap = two_level
        two_level_curve = closed_form.two_level_right_probability(
            result.times, delta_e=delta_e, c=overlap
        )
    series = _frame_series(result, reference, two_level_curve, split)
    metrics, trust, warnings = _evolution_verdicts(setup, result, sampled, series)
    if reference is not None:
        metrics.extend(_reference_metrics(setup, result, reference))
    if expansion is not None:
        metrics.extend(_superposition_metrics(grid, result.mean_x, expansion))
    if exp.id == "barrier":
        metrics.extend(_barrier_metrics(setup, result))
    if two_level is not None and two_level_curve is not None:
        metrics.extend(_tunnelling_metrics(setup, result, *two_level, float(two_level_curve[-1])))
    if setup.packet is not None:
        sign = "高斯波包：e^{ik₀x} 乘以以 x₀ 为中心的正实高斯"
    elif exp.id == "coherent-state":
        sign = "平移到 x₀ 的谐振子基态，处处为正实数"
    else:
        sign = f"初态由定态叠加而成，定态的符号约定：{_DIRICHLET_SIGN}"
    metadata = OneDEvolutionMetadata(
        experiment=exp.id,
        title=exp.title,
        parameters=_parameter_echo(exp, values),
        units=OneDUnits(),
        boundary="periodic" if isinstance(grid, PeriodicGrid1D) else "dirichlet",
        scheme=setup.scheme,
        x_min_bohr=grid.x_min,
        x_max_bohr=grid.x_max,
        points=grid.points,
        dx_bohr=grid.dx,
        display_stride=int(result.display_index[1] - result.display_index[0]),
        potential_sampling=setup.potential.sampling,
        jumps_on_nodes=not isinstance(setup.potential, PiecewiseConstantPotential)
        or setup.potential.jumps_on_nodes(grid),
        sign_convention=sign,
        walls=OneDWalls(left=setup.walls[0], right=setup.walls[1]),
        references=list(_SPLIT_REFERENCES if split else _CN_REFERENCES),
        warnings=warnings,
        deliberate_demo=_demo(exp, values),
        dt_au=setup.dt,
        substeps_per_frame=setup.substeps,
        steps=result.steps,
        duration_au=float(result.times[-1]),
        e_ref_hartree=result.e_ref,
        energy0_hartree=result.energy0,
    )
    psi_real = [_rounded(np.real(frame)) for frame in result.psi]
    psi_imag = [_rounded(np.imag(frame)) for frame in result.psi]
    reference_frames = (
        None if reference is None else [_rounded(frame) for frame in reference.density]
    )
    # The fixed y range must hold every drawn value, so it is taken from the rounded arrays.
    drawn = np.asarray(psi_real) ** 2 + np.asarray(psi_imag) ** 2
    density_max = float(np.max(drawn))
    if reference_frames is not None:
        density_max = max(density_max, float(np.max(reference_frames)))
    return OneDEvolutionPayload(
        metadata=metadata,
        x_bohr=_rounded(result.display_x),
        potential_hartree=_rounded(setup.potential.evaluate(result.display_x)),
        potential_knots=_knots(setup.potential),
        times_au=_rounded(result.times),
        psi_real=psi_real,
        psi_imag=psi_imag,
        density_max=density_max,
        series=series,
        first_edge_frame=result.first_edge_frame,
        metrics=metrics,
        headline_metric_ids={view: list(ids) for view, ids in exp.headline_metric_ids.items()},
        trust=trust,
        warnings=warnings,
        reference_density=reference_frames,
    )
