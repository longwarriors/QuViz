"""Contracts for the learner textbook under ``docs/textbook/``.

Every chapter embeds the lab through
``<figure class="quviz-figure" data-lab="<deep link>" markdown>``. On GitHub
Pages the lab has no backend and can show only what the static catalogue
precomputed (``design/plans/2026-09-25-contracts.md``, ``spec.json``). That
catalogue holds every eigenstate with ``n <= 4`` in both bases, plus the four
server superposition presets on their playback frames. A figure outside it
would show every reader "未预计算", so each ``data-lab`` is checked here in two
ways: against the lab's deep-link grammar (key order
``embed,mode,n,l,m,z,basis,preset,t,rep,plane,obs``,
``web/src/state/urlState.ts``) and against the catalogue content. Deep links a
page quotes as inline code for the reader to copy get the same check. Part II
uses the 1D experiment catalogue for its parameter order, allowed static
values and level counts. Its numerical claims are checked against the JSON
returned by the stationary and evolution routes for the linked experiment.

``CHAPTERS`` is the registry the textbook tasks fill in. It records the exact
level-2 section ids and figure deep links of each page, so a chapter cannot
silently lose a figure, change a deep-link anchor or drift from the plan.

Some chapters also describe what a catalogue asset looks like at the
catalogue's own settings (a mesh artifact, which samples a phase slice masks,
how the streamline figures are seeded and why two of them look alike, how
visibly a superposition slice changes between frames, where a degenerate
superposition's parabolic node cuts its slice). Those statements are
pinned against the builders at the end of this file, so a builder, grid or
seeding change cannot silently falsify the prose.
"""

from __future__ import annotations

import ast
import math
import re
from collections.abc import Callable, Iterator, Mapping
from functools import cache
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, NamedTuple
from urllib.parse import unquote, urlencode

import numpy as np
import pytest
from fastapi.testclient import TestClient
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from quviz.api import one_d as one_d_module
from quviz.api.app import create_app
from quviz.api.routes import _parse_superposition, superposition_catalog
from quviz.conventions import BasisKind, PrincipalPlane, SliceObservable
from quviz.export.catalog_spec import DEFAULT_SPEC
from quviz.lab1d.catalog import (
    EXPERIMENTS,
    Experiment,
    ParameterValue,
    level_count_for,
    spell,
    static_combinations,
)
from quviz.lab2d import catalog as two_d_catalog
from quviz.lab_radial import catalog as radial_catalog
from quviz.physics.hydrogenic import hydrogenic_wavefunction
from quviz.physics.superposition import SuperpositionState
from quviz.scene.builders import (
    build_current_field,
    build_isosurface,
    build_superposition_current_field,
)
from quviz.scene.slices import build_slice, build_superposition_slice

ROOT = Path(__file__).resolve().parents[1]
TEXTBOOK = ROOT / "docs" / "textbook"

DEEP_LINK_KEY_ORDER = (
    "embed",
    "mode",
    "n",
    "l",
    "m",
    "z",
    "basis",
    "preset",
    "t",
    "rep",
    "plane",
    "obs",
)
# What the static site precomputes: the exporter's own catalogue specification
# (quviz.export.catalog_spec.DEFAULT_SPEC, written out as spec.json), not a copy.
EIGEN = DEFAULT_SPEC.eigenstates
SUPERPOSITIONS = DEFAULT_SPEC.superpositions
EIGEN_N_MAX = EIGEN.n_max
EIGEN_BASES = tuple(basis.value for basis in EIGEN.bases)
EIGEN_REPRESENTATIONS = tuple(kind.value for kind in EIGEN.representations)
EIGEN_PLANES = tuple(plane.value for plane in EIGEN.planes)
EIGEN_OBSERVABLES = tuple(observable.value for observable in EIGEN.observables)
SUPERPOSITION_PRESETS = SUPERPOSITIONS.presets
SUPERPOSITION_REPRESENTATIONS = tuple(kind.value for kind in SUPERPOSITIONS.representations)
SUPERPOSITION_PLANES = tuple(plane.value for plane in SUPERPOSITIONS.planes)
SUPERPOSITION_OBSERVABLES = tuple(observable.value for observable in SUPERPOSITIONS.observables)
# nextTimeAu in web/src/components/sceneRequest.ts: ceil(T / 0.6) frames per
# period, each snapped to the 0.2 a.u. time lattice (capability.ts).
TARGET_TIME_STEP_AU = 0.6
TIME_GRID_STEP_AU = 0.2
# Measured 2026-09-25: GET /api/superposition/isosurface for 2s-2pz at the
# UI's probability_mass 0.9 answers 422 (topology does not converge before
# the grid cap). A figure must not advertise a precomputed refusal.
KNOWN_REFUSED = frozenset({("2s-2pz", "isosurface")})


class Chapter(NamedTuple):
    sections: tuple[str, ...]
    figures: tuple[str, ...]


#: file name -> exact level-2 heading ids and figure deep links, in page order.
CHAPTERS: dict[str, Chapter] = {
    "00-how-to-use.md": Chapter(
        sections=(
            "goals",
            "reading-path",
            "lab-tour",
            "figures",
            "static-and-live",
            "reading-rules",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=("mode=eigenstate&n=2&l=1&m=0&basis=real&rep=point_cloud",),
    ),
    "01-wavefunction.md": Chapter(
        sections=(
            "goals",
            "wavefunction",
            "schrodinger-equation",
            "born-rule",
            "normalization",
            "volume-element",
            "global-phase",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=eigenstate&n=1&l=0&m=0&basis=real&rep=point_cloud",
            "mode=eigenstate&n=1&l=0&m=0&basis=real&rep=slice&plane=xz&obs=probability_density",
        ),
    ),
    "02-hydrogen-levels.md": Chapter(
        sections=(
            "goals",
            "separation",
            "quantum-numbers",
            "energy-levels",
            "reduced-mass",
            "general-formula",
            "orbital-labels",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=eigenstate&n=2&l=0&m=0&basis=real&rep=slice&plane=xz&obs=probability_density",
            "mode=eigenstate&n=2&l=1&m=0&basis=real&rep=slice&plane=xz&obs=probability_density",
        ),
    ),
    "03-radial-nodes.md": Chapter(
        sections=(
            "goals",
            "radial-function",
            "radial-distribution",
            "most-probable-radius",
            "mean-radius",
            "radial-nodes",
            "angular-nodes",
            "radial-table",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=eigenstate&n=3&l=0&m=0&basis=real&rep=slice&plane=xz&obs=probability_density",
            "mode=eigenstate&n=3&l=1&m=0&basis=real&rep=slice&plane=xz&obs=wavefunction_real",
        ),
    ),
    "04-real-complex.md": Chapter(
        sections=(
            "goals",
            "complex-harmonics",
            "real-harmonics",
            "basis-change",
            "meaning-of-m",
            "phase-colour",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=eigenstate&n=2&l=1&m=1&basis=complex&rep=isosurface",
            "mode=eigenstate&n=2&l=1&m=1&basis=real&rep=isosurface",
            "mode=superposition&preset=2pplus-2pminus&t=0&rep=isosurface",
        ),
    ),
    "05-electron-cloud.md": Chapter(
        sections=(
            "goals",
            "samples",
            "separable-sampling",
            "density-and-counts",
            "finite-samples",
            "superposition-sampling",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=eigenstate&n=3&l=2&m=0&basis=real&rep=point_cloud",
            "mode=eigenstate&n=2&l=0&m=0&basis=real&rep=point_cloud",
        ),
    ),
    "06-isosurface.md": Chapter(
        sections=(
            "goals",
            "threshold",
            "enclosed-probability",
            "phase-colour",
            "finite-grid",
            "shapes",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=eigenstate&n=3&l=2&m=0&basis=real&rep=isosurface",
            "mode=eigenstate&n=3&l=2&m=-2&basis=real&rep=isosurface",
        ),
    ),
    "07-phase-slices.md": Chapter(
        sections=(
            "goals",
            "planes",
            "four-fields",
            "colour-maps",
            "phase-mask",
            "global-phase",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=eigenstate&n=2&l=1&m=0&basis=real&rep=slice&plane=xz&obs=wavefunction_real",
            "mode=eigenstate&n=3&l=2&m=2&basis=complex&rep=slice&plane=xy&obs=wavefunction_real",
            "mode=eigenstate&n=2&l=1&m=1&basis=complex&rep=slice&plane=xy&obs=phase",
            "mode=eigenstate&n=2&l=1&m=-1&basis=complex&rep=slice&plane=xy&obs=phase",
        ),
    ),
    "08-probability-current.md": Chapter(
        sections=(
            "goals",
            "current",
            "continuity",
            "real-states",
            "complex-states",
            "streamlines",
            "not-trajectories",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=eigenstate&n=2&l=1&m=1&basis=complex&rep=streamlines",
            "mode=eigenstate&n=2&l=1&m=-1&basis=complex&rep=streamlines",
            "mode=eigenstate&n=3&l=2&m=2&basis=complex&rep=streamlines",
        ),
    ),
    "09-superposition-time.md": Chapter(
        sections=(
            "goals",
            "time-evolution",
            "interference",
            "bohr-oscillation",
            "quadrupole-breathing",
            "degenerate-controls",
            "playback",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=superposition&preset=1s-2pz&t=0&rep=slice&plane=xz&obs=probability_density",
            "mode=superposition&preset=1s-2pz&t=8.4&rep=slice&plane=xz&obs=probability_density",
            "mode=superposition&preset=1s-2pz&t=4.2&rep=streamlines",
            "mode=superposition&preset=1s-3dz2&t=7&rep=slice&plane=xz&obs=probability_density",
            "mode=superposition&preset=2s-2pz&t=0&rep=slice&plane=xz&obs=probability_density",
        ),
    ),
    "10-experiment.md": Chapter(
        sections=(
            "goals",
            "measurement-chain",
            "stark-microscopy",
            "forward-model",
            "what-the-lab-shows",
            "repeated-measurements",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=superposition&preset=2s-2pz&t=0&rep=slice&plane=xz&obs=probability_density",
            "mode=eigenstate&n=3&l=1&m=0&basis=real&rep=point_cloud",
        ),
    ),
    "11-symmetry-hybridization.md": Chapter(
        sections=(
            "goals",
            "basis-freedom",
            "sp3",
            "tetrahedral-angle",
            "what-symmetry-decides",
            "what-symmetry-cannot",
            "hybrids-in-the-lab",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=eigenstate&n=2&l=1&m=0&basis=real&rep=isosurface",
            "mode=superposition&preset=2s-2pz&t=0&rep=slice&plane=xz&obs=wavefunction_real",
        ),
    ),
    "12-grid-infinite-well.md": Chapter(
        sections=(
            "goals",
            "one-dimension",
            "grid-matrix",
            "nodes",
            "sign-convention",
            "discrete-spectrum",
            "convergence",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=infinite-well&width=2&dx=0.015625&level=0&view=levels&ov=ref",
            "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=6&view=state&ov=ref",
            "mode=lab1d&exp=infinite-well&width=2&dx=0.03125&level=0&view=convergence",
        ),
    ),
    "13-harmonic-oscillator.md": Chapter(
        sections=(
            "goals",
            "oscillator-levels",
            "turning-points",
            "computational-box",
            "grid-error",
            "error-budget",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=0&view=levels&ov=ref,turning",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=0&view=state&ov=ref,forbidden",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=3&dx=0.02&level=5&view=levels&ov=ref",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=11&view=convergence",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=3&dx=0.4&level=3&view=budget",
        ),
    ),
    "14-finite-well.md": Chapter(
        sections=(
            "goals",
            "lower-the-walls",
            "counting-bound-states",
            "forbidden-region",
            "box-states",
            "near-threshold",
            "discontinuous-potential",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=2&view=levels&ov=ref,forbidden",
            "mode=lab1d&exp=finite-well&depth=0.5&halfwidth=1&box=32&dx=0.005&level=0&view=state&ov=ref,forbidden",
            "mode=lab1d&exp=finite-well&depth=20&halfwidth=1&box=8&dx=0.005&level=4&view=levels&ov=ref",
            "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence&ov=point",
        ),
    ),
    "15-wave-packets.md": Chapter(
        sections=(
            "goals",
            "stationary-phase",
            "beats",
            "wave-packets",
            "crank-nicolson",
            "free-packet",
            "diagnostics",
            "dispersion",
            "coherent-state",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=well-superposition&states=1-2&view=observable",
            "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=density&ov=ref,mean",
            "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=diagnostics",
            "mode=lab1d&exp=free-packet&k=4&dx=0.2&frame=80&view=density&ov=ref,mean",
            "mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=10&view=observable",
        ),
    ),
    "16-double-well.md": Chapter(
        sections=(
            "goals",
            "doublets",
            "splitting",
            "tunnelling-beat",
            "two-computations",
            "slow-not-absent",
            "hybrid-analogy",
            "energy-reference",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=double-well&depth=10&sep=0.5&level=1&view=levels&ov=ref",
            "mode=lab1d&exp=double-well-tunnelling&sep=0.5&frame=28&view=density&ov=mean",
            "mode=lab1d&exp=double-well-tunnelling&sep=0.5&view=observable",
            "mode=lab1d&exp=double-well-tunnelling&sep=1.5&frame=120&view=density&ov=mean",
        ),
    ),
    "17-barrier-scattering.md": Chapter(
        sections=(
            "goals",
            "plane-wave-transmission",
            "packet-transmission",
            "momentum-average",
            "two-measurements",
            "over-barrier",
            "interference",
            "scattering-completion",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&frame=120&view=density&ov=mean",
            "mode=lab1d&exp=barrier&height=1&energy=0.5&width=2&view=observable",
            "mode=lab1d&exp=barrier&height=1&energy=2&width=1&frame=120&view=density&ov=mean",
            "mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&frame=60&view=density",
        ),
    ),
    "18-periodic-split-operator.md": Chapter(
        sections=(
            "goals",
            "ring",
            "degenerate-basis",
            "split-operator",
            "walls-and-wrap",
            "conservation-vs-accuracy",
            "checklist",
            "next",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab1d&exp=ring&basis=complex&level=1&view=levels",
            "mode=lab1d&exp=free-packet&k=4&dx=0.05&frame=120&view=density&ov=ref",
            "mode=lab1d&exp=ring-packet&k=4&frame=120&view=density&ov=ref",
            "mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=1&view=observable",
            "mode=lab1d&exp=coherent-state&x0=3&scheme=split-operator&substeps=1&view=diagnostics",
        ),
    ),
    "19-two-dimensional-wave-packets.md": Chapter(
        sections=(
            "goals",
            "free-packet-2d",
            "strang-2d",
            "phase-and-current",
            "qv2d-wire",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab2d&exp=free-packet&kx=2&ky=0&grid=128",
            "mode=lab2d&exp=free-packet&kx=2&ky=1&grid=128",
        ),
    ),
    "20-radial-coulomb-cusp.md": Chapter(
        sections=(
            "goals",
            "radial-equation",
            "exponential-mapping",
            "kato-cusp",
            "hard-cutoff-trap",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=radial&exp=coulomb&z=1&ell=0&rmax=60&points=400",
            "mode=radial&exp=coulomb&z=2&ell=0&rmax=60&points=400",
        ),
    ),
    "21-yukawa-spherical-well.md": Chapter(
        sections=(
            "goals",
            "yukawa-splitting",
            "spherical-well",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=radial&exp=yukawa&z=1&mu=0.05&ell=0&rmax=60&points=400",
            "mode=radial&exp=yukawa&z=1&mu=0.1&ell=2&rmax=60&points=400",
            "mode=radial&exp=spherical-well&depth=2&radius=2&ell=0&rmax=20&points=400",
            "mode=radial&exp=spherical-well&depth=0.2&radius=2&ell=0&rmax=20&points=400",
        ),
    ),
    "22-two-dimensional-oscillator-degeneracy.md": Chapter(
        sections=(
            "goals",
            "harmonic-2d",
            "symmetry-bases",
            "fail-closed-degeneracy",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab2d&exp=harmonic-oscillator&ratio=1&basis=angular-momentum&grid=48",
            "mode=lab2d&exp=harmonic-oscillator&ratio=1&basis=parity&grid=48",
        ),
    ),
    "23-double-slit-and-cap.md": Chapter(
        sections=(
            "goals",
            "cap-and-ledger",
            "double-slit-screen",
            "cap-off-demo",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab2d&exp=double-slit&sep=4&k=3.5&cap=on&grid=128",
            "mode=lab2d&exp=double-slit&sep=4&k=3.5&cap=off&grid=128",
        ),
    ),
    "24-scattering-and-3d-boundary.md": Chapter(
        sections=(
            "goals",
            "disk-scattering",
            "cartesian-3d-boundary",
            "misconceptions",
            "exercises",
            "further-reading",
        ),
        figures=(
            "mode=lab2d&exp=barrier-scattering&height=2&radius=2&k=3&grid=128",
            "mode=lab2d&exp=barrier-scattering&height=8&radius=2&k=3&grid=128",
        ),
    ),
    "appendix-a-misconceptions.md": Chapter(
        sections=(
            "density-vs-radial",
            "nodes-and-kinetic-energy",
            "nodes-are-not-planes",
            "m-is-not-a-direction",
            "cloud-is-not-a-trajectory",
            "isosurface-is-not-a-boundary",
            "colour-is-not-charge",
            "stationary-is-not-still",
            "superposition-is-not-hopping",
            "detector-image-is-not-density",
            "hybrids-are-not-observables",
            "grid-values-vs-energy",
            "n-points-n-states",
            "zero-point-energy",
            "nodes-order-energy",
            "fake-accuracy",
            "forbidden-region",
            "box-states-are-not-bound",
            "grid-error-sign",
            "stationary-phase-rotates",
            "conservation-is-not-accuracy",
            "spreading-is-physics",
            "tunnelling-is-not-shuttling",
            "slow-is-not-absent",
            "transmission-is-a-probability",
            "over-barrier-reflection",
            "packet-transmission-is-averaged",
            "split-operator-is-not-always-better",
            "periodic-is-not-open",
        ),
        figures=(
            "mode=eigenstate&n=2&l=0&m=0&basis=real&rep=slice&plane=xz&obs=probability_density",
        ),
    ),
    "appendix-b-notation-units.md": Chapter(
        sections=(
            "atomic-units",
            "coordinates",
            "symbols",
            "one-dimension",
            "representations",
            "deep-links",
        ),
        figures=(
            "mode=superposition&preset=1s-2pz&t=8.4&rep=slice&plane=xz&obs=probability_density",
        ),
    ),
}


def js_number(value: float) -> str:
    """How ``String(number)`` spells a lattice time in JavaScript."""

    return str(int(value)) if float(value).is_integer() else repr(float(value))


def playback_frames(period_au: float) -> tuple[float, ...]:
    if not math.isfinite(period_au) or period_au <= 0:
        return (0.0,)
    frames = max(1, math.ceil(period_au / TARGET_TIME_STEP_AU))
    return tuple(
        round(math.floor(k * period_au / frames / TIME_GRID_STEP_AU + 0.5) * TIME_GRID_STEP_AU, 12)
        for k in range(frames)
    )


@cache
def superposition_periods() -> dict[str, float]:
    return {str(entry["id"]): float(entry["period_au"]) for entry in superposition_catalog()}


def _integer(value: str) -> int | None:
    return int(value) if re.fullmatch(r"-?(0|[1-9][0-9]*)", value) else None


def deep_link_problems(deep_link: str) -> list[str]:
    """Why ``deep_link`` is not a precomputed textbook state; empty when it is."""

    if not deep_link or deep_link.startswith("#"):
        return ["the deep link must be non-empty and carry no leading '#'"]
    pairs: list[tuple[str, str]] = []
    for part in deep_link.split("&"):
        key, sep, value = part.partition("=")
        if not sep or not key or not value:
            return [f"malformed pair {part!r}"]
        pairs.append((key, value))
    mode_val = dict(pairs).get("mode")
    if mode_val == "lab1d":
        return lab1d_deep_link_problems(deep_link)
    if mode_val in ("radial", "lab2d"):
        return _m3_deep_link_problems(pairs, mode_val)
    keys = [key for key, _ in pairs]
    problems: list[str] = []
    if len(set(keys)) != len(keys):
        problems.append(f"duplicate keys in {keys}")
    unknown = [key for key in keys if key not in DEEP_LINK_KEY_ORDER]
    if unknown:
        return [*problems, f"unknown keys {unknown}"]
    if keys != sorted(keys, key=DEEP_LINK_KEY_ORDER.index):
        problems.append(f"keys {keys} are not in the lab's serialisation order")
    if "embed" in keys:
        problems.append("embed=1 is added by quviz-figure.js; a figure must not carry it")
    if "z" in keys:
        problems.append("the static catalogue fixes Z = 1; do not spell z")
    state = dict(pairs)
    mode = state.get("mode")
    rep = state.get("rep")
    if mode == "eigenstate":
        problems.extend(_eigenstate_problems(state, rep))
    elif mode == "superposition":
        problems.extend(_superposition_problems(state, rep))
    else:
        problems.append(f"mode must be eigenstate, superposition or lab1d, not {mode!r}")
    return problems


def _m3_deep_link_problems(pairs: list[tuple[str, str]], mode_val: str) -> list[str]:
    """Validate ``mode=radial`` and ``mode=lab2d`` deep links against static catalog values."""

    keys = [k for k, _ in pairs]
    if len(set(keys)) != len(keys):
        return [f"duplicate keys in {keys}"]
    state = dict(pairs)
    if "embed" in state:
        return ["embed=1 is added by quviz-figure.js; a figure must not carry it"]
    exp_id = state.get("exp")
    if not exp_id:
        return [f"{mode_val} figure must specify exp"]
    cat_mod = radial_catalog if mode_val == "radial" else two_d_catalog
    try:
        spec = cat_mod.experiment(exp_id)
    except ValueError as exc:
        return [str(exc)]
    expected_keys = ["mode", "exp", *(p.id for p in spec.parameters)]
    if keys != expected_keys:
        return [f"keys {keys} must equal {expected_keys}"]
    problems: list[str] = []
    for param in spec.parameters:
        raw_val = state[param.id]
        allowed = [
            str(round(v)) if isinstance(v, float) and abs(v - round(v)) <= 1e-12 else str(v)
            for v in param.static_values
        ]
        if raw_val not in allowed:
            problems.append(f"{exp_id}.{param.id}={raw_val!r} is not in static_values {allowed}")
    return problems


def _eigenstate_problems(state: dict[str, str], rep: str | None) -> list[str]:
    problems: list[str] = []
    for key in ("preset", "t"):
        if key in state:
            problems.append(f"{key} belongs to superposition figures")
    n, l, m = (_integer(state.get(key, "")) for key in ("n", "l", "m"))
    if n is None or l is None or m is None:
        return [*problems, "eigenstate figures spell integer n, l and m"]
    if not (1 <= n <= EIGEN_N_MAX and 0 <= l < n and -l <= m <= l):
        problems.append(
            f"(n, l, m) = ({n}, {l}, {m}) is not a precomputed eigenstate (n <= {EIGEN_N_MAX})"
        )
    basis = state.get("basis")
    if basis not in EIGEN_BASES:
        problems.append(f"basis must be one of {EIGEN_BASES}, not {basis!r}")
    if rep not in EIGEN_REPRESENTATIONS:
        problems.append(f"rep must be one of {EIGEN_REPRESENTATIONS}, not {rep!r}")
    problems.extend(_slice_problems(state, rep, EIGEN_PLANES, EIGEN_OBSERVABLES))
    if rep == "streamlines" and (basis != "complex" or m == 0):
        problems.append("only complex-basis m != 0 eigenstates carry a probability current")
    return problems


def _superposition_problems(state: dict[str, str], rep: str | None) -> list[str]:
    problems: list[str] = []
    for key in ("n", "l", "m", "basis"):
        if key in state:
            problems.append(f"{key} belongs to eigenstate figures")
    preset = state.get("preset")
    if preset not in SUPERPOSITION_PRESETS:
        return [*problems, f"preset must be one of {SUPERPOSITION_PRESETS}, not {preset!r}"]
    periods = superposition_periods()
    # A missing t means the lab's own default of 0, exactly like an explicit
    # t=0 (contracts Part C controller ruling 4).
    raw_time = state.get("t")
    frames = playback_frames(periods[preset])
    if raw_time is None:
        time = 0.0
    else:
        try:
            time = float(raw_time)
        except ValueError:
            time = math.nan
    if not any(abs(time - frame) < 1e-9 for frame in frames):
        problems.append(f"t={raw_time!r} is not a playback frame of {preset}: {frames}")
    elif raw_time is not None and raw_time != js_number(time):
        problems.append(f"t={raw_time!r} must be spelled {js_number(time)!r} like the lab")
    if rep not in SUPERPOSITION_REPRESENTATIONS:
        problems.append(f"rep must be one of {SUPERPOSITION_REPRESENTATIONS}, not {rep!r}")
    problems.extend(_slice_problems(state, rep, SUPERPOSITION_PLANES, SUPERPOSITION_OBSERVABLES))
    if (preset, rep) in KNOWN_REFUSED:
        problems.append(f"{preset} {rep} is a known server refusal at the catalogue defaults")
    if rep == "streamlines" and (periods[preset] <= 0 or time == 0):
        problems.append("streamlines need an oscillating preset at t != 0 (otherwise j = 0)")
    return problems


def _slice_problems(
    state: dict[str, str],
    rep: str | None,
    planes: tuple[str, ...],
    observables: tuple[str, ...],
) -> list[str]:
    plane, obs = state.get("plane"), state.get("obs")
    if rep != "slice":
        return ["plane/obs only belong to slice figures"] if plane or obs else []
    problems = []
    if plane not in planes:
        problems.append(f"plane must be one of {planes}, not {plane!r}")
    if obs not in observables:
        problems.append(f"obs must be one of {observables}, not {obs!r}")
    return problems


class _StartTag(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.attrs: dict[str, str | None] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.attrs = dict(attrs)


FIGURE_BLOCK = re.compile(r"(?P<tag><figure\b[^>]*>)(?P<body>.*?)</figure>", re.DOTALL)
HEADING = re.compile(r"^## .*?\{#(?P<id>[a-z0-9]+(?:-[a-z0-9]+)*)\}\s*$")
QUESTION = re.compile(r'^\?\?\? question "[^"“”]+"\s*$', re.MULTILINE)
DEVELOPER_JARGON = re.compile(r"/api/|tests/|web/src|\bPR-\d|Phase 0")
LEARNER_TAIL = ("misconceptions", "exercises", "further-reading")
HTML_TAG_LOOKALIKE = re.compile(r"</?(?!figure\b)[A-Za-z]")


def figures_in(text: str) -> list[tuple[dict[str, str | None], str]]:
    found = []
    for match in FIGURE_BLOCK.finditer(text):
        parser = _StartTag()
        parser.feed(match.group("tag"))
        parser.close()
        found.append((parser.attrs, match.group("body").strip()))
    return found


def _chapter_number(name: str) -> int | None:
    return int(name[:2]) if name[:2].isdigit() else None


def _figure_label(name: str) -> str | None:
    """The ``N`` of ``**图 N.k**``: the chapter number or the appendix letter."""

    number = _chapter_number(name)
    if number is not None:
        return str(number)
    appendix = re.fullmatch(r"appendix-([a-z])-[a-z0-9-]+\.md", name)
    return appendix.group(1).upper() if appendix else None


def _level_two_ids(name: str, text: str) -> tuple[list[str], list[str]]:
    ids: list[str] = []
    problems: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            match = HEADING.match(line)
            if match is None:
                problems.append(f"{name}: level-2 heading without an explicit ASCII id: {line!r}")
            else:
                ids.append(match.group("id"))
    return ids, problems


def test_playback_frames_mirror_the_lab_lattice() -> None:
    periods = superposition_periods()
    bohr = playback_frames(periods["1s-2pz"])
    assert len(bohr) == 28
    assert bohr[:3] == (0.0, 0.6, 1.2)
    assert bohr[14] == 8.4
    assert bohr[-1] == 16.2
    quadrupole = playback_frames(periods["1s-3dz2"])
    assert len(quadrupole) == 24
    assert quadrupole[9:11] == (5.4, 5.8)
    assert quadrupole[-1] == 13.6
    assert playback_frames(periods["2s-2pz"]) == (0.0,)
    assert playback_frames(periods["2pplus-2pminus"]) == (0.0,)
    assert [js_number(t) for t in (0.0, 3.0, 8.4, 12.0)] == ["0", "3", "8.4", "12"]


def test_deep_link_validator_accepts_catalogue_states_and_rejects_the_rest() -> None:
    valid = (
        "mode=eigenstate&n=2&l=1&m=0&basis=real&rep=point_cloud",
        "mode=eigenstate&n=4&l=3&m=-3&basis=complex&rep=isosurface",
        "mode=eigenstate&n=2&l=1&m=-1&basis=complex&rep=slice&plane=xy&obs=phase",
        "mode=eigenstate&n=3&l=2&m=2&basis=complex&rep=streamlines",
        "mode=superposition&preset=1s-2pz&t=8.4&rep=slice&plane=xz&obs=probability_density",
        "mode=superposition&preset=1s-2pz&t=4.2&rep=streamlines",
        "mode=superposition&preset=1s-3dz2&t=7&rep=isosurface",
        "mode=superposition&preset=2s-2pz&t=0&rep=slice&plane=xz&obs=wavefunction_real",
        "mode=superposition&preset=1s-2pz&rep=isosurface",
    )
    for deep_link in valid:
        assert deep_link_problems(deep_link) == [], deep_link
    invalid = (
        "",
        "#mode=eigenstate&n=1&l=0&m=0&basis=real&rep=point_cloud",
        "mode=eigenstate&n=1&l=0&m=0&basis=real&rep",
        "mode=eigenstate&n=5&l=0&m=0&basis=real&rep=point_cloud",
        "mode=eigenstate&n=2&l=2&m=0&basis=real&rep=point_cloud",
        "mode=eigenstate&n=2&l=1&m=2&basis=real&rep=point_cloud",
        "mode=eigenstate&n=2&l=1&m=0&basis=spherical&rep=point_cloud",
        "mode=eigenstate&n=2&l=1&m=0&basis=real&rep=volume",
        "mode=eigenstate&n=2&l=1&m=0&basis=real&rep=slice&plane=xz",
        "mode=eigenstate&n=2&l=1&m=0&basis=real&rep=isosurface&plane=xz",
        "mode=eigenstate&n=2&l=1&m=1&basis=real&rep=streamlines",
        "mode=eigenstate&n=2&l=1&m=0&basis=complex&rep=streamlines",
        "mode=eigenstate&n=1&l=0&m=0&z=1&basis=real&rep=point_cloud",
        "embed=1&mode=eigenstate&n=1&l=0&m=0&basis=real&rep=point_cloud",
        "n=1&mode=eigenstate&l=0&m=0&basis=real&rep=point_cloud",
        "mode=eigenstate&n=1&n=1&l=0&m=0&basis=real&rep=point_cloud",
        "mode=eigenstate&n=01&l=0&m=0&basis=real&rep=point_cloud",
        "mode=superposition&preset=1s-2p&t=0&rep=slice&plane=xz&obs=phase",
        "mode=superposition&preset=1s-2pz&t=3.5&rep=slice&plane=xz&obs=phase",
        "mode=superposition&preset=1s-2pz&t=3.0&rep=slice&plane=xz&obs=phase",
        "mode=superposition&preset=2s-2pz&t=0.6&rep=slice&plane=xz&obs=phase",
        "mode=superposition&preset=1s-2pz&t=0&rep=slice&plane=xy&obs=phase",
        "mode=superposition&preset=1s-2pz&t=0&rep=point_cloud",
        "mode=superposition&preset=2s-2pz&t=0&rep=isosurface",
        "mode=superposition&preset=1s-2pz&t=0&rep=streamlines",
        "mode=superposition&preset=2pplus-2pminus&t=0&rep=streamlines",
        "mode=superposition&preset=1s-2pz&basis=real&t=0&rep=isosurface",
        "mode=eigenstate&preset=1s-2pz&n=1&l=0&m=0&basis=real&rep=point_cloud",
        "mode=orbital&n=1&l=0&m=0&basis=real&rep=point_cloud",
    )
    for deep_link in invalid:
        assert deep_link_problems(deep_link), deep_link


def test_figures_in_reads_unescaped_attributes_and_the_caption() -> None:
    text = (
        '<figure class="quviz-figure" data-lab="mode=eigenstate&amp;n=1&l=0&m=0&basis=real'
        '&rep=point_cloud" markdown>\n**图 1.1** 正文\n</figure>'
    )
    [(attrs, body)] = figures_in(text)
    assert attrs["class"] == "quviz-figure"
    assert "markdown" in attrs
    assert attrs["data-lab"] == "mode=eigenstate&n=1&l=0&m=0&basis=real&rep=point_cloud"
    assert body == "**图 1.1** 正文"


def test_every_textbook_figure_is_a_precomputed_state() -> None:
    problems: list[str] = []
    for path in sorted(TEXTBOOK.glob("*.md")):
        for index, (attrs, caption) in enumerate(figures_in(path.read_text(encoding="utf-8")), 1):
            where = f"{path.name} figure {index}"
            if "quviz-figure" not in (attrs.get("class") or "").split():
                problems.append(f"{where}: class must include quviz-figure")
            if "markdown" not in attrs:
                problems.append(f"{where}: needs the markdown attribute so its caption renders")
            if not caption:
                problems.append(f"{where}: empty caption")
            problems.extend(
                f"{where}: {p}" for p in deep_link_problems(attrs.get("data-lab") or "")
            )
    assert problems == [], "\n".join(problems)


def test_textbook_pages_are_exactly_the_registered_chapters() -> None:
    present = {path.name for path in TEXTBOOK.glob("*.md")}
    assert present == {"index.md", *CHAPTERS}


def test_registered_chapters_match_their_sections_and_figures() -> None:
    problems: list[str] = []
    for name, chapter in CHAPTERS.items():
        text = (TEXTBOOK / name).read_text(encoding="utf-8")
        ids, heading_problems = _level_two_ids(name, text)
        problems.extend(heading_problems)
        if tuple(ids) != chapter.sections:
            problems.append(f"{name}: sections {tuple(ids)} != registered {chapter.sections}")
        figures = figures_in(text)
        links = tuple(attrs.get("data-lab") or "" for attrs, _ in figures)
        if links != chapter.figures:
            problems.append(f"{name}: figures {links} != registered {chapter.figures}")
        # Amendment 11: chapters 0-11 need >= 1 figure; the plan also gives each appendix one.
        if not chapter.figures:
            problems.append(f"{name}: every textbook page needs at least one interactive figure")
        label = _figure_label(name)
        if label is None:
            problems.append(f"{name}: name chapters NN-*.md and appendices appendix-<letter>-*.md")
        for index, (_, caption) in enumerate(figures, 1):
            expected = f"**图 {label}.{index}**"
            if not caption.startswith(expected):
                problems.append(f"{name}: figure {index} caption must start with {expected!r}")
    assert problems == [], "\n".join(problems)


def test_numbered_chapters_follow_the_learner_template() -> None:
    problems: list[str] = []
    for name, chapter in CHAPTERS.items():
        if _chapter_number(name) is None:
            continue
        text = (TEXTBOOK / name).read_text(encoding="utf-8")
        if chapter.sections[:1] != ("goals",) or chapter.sections[-3:] != LEARNER_TAIL:
            problems.append(f"{name}: sections must start with goals and end with {LEARNER_TAIL}")
        exercises = text.partition("{#exercises}")[2].partition("{#further-reading}")[0]
        if len(QUESTION.findall(exercises)) < 3:
            problems.append(f"{name}: needs at least three '??? question' blocks under exercises")
        for line in text.splitlines():
            if line.startswith("???") and ("“" in line or "”" in line):
                problems.append(f"{name}: typographic quotes in a ??? title: {line!r}")
        if "[@" not in text:
            problems.append(f"{name}: cites nothing")
        if match := DEVELOPER_JARGON.search(text):
            problems.append(f"{name}: developer jargon {match.group(0)!r} on a learner page")
    assert problems == [], "\n".join(problems)


def test_textbook_pages_use_raw_html_only_for_figures() -> None:
    r"""Nothing but the figure tags may look like raw HTML on a textbook page.

    Python-Markdown's HTML block parser runs before arithmatex protects the math,
    so ``$E_{2s}<E_{2p}$`` opens an unclosed ``<E_...`` tag. Every later
    ``<figure ... markdown>`` on the page then stays unparsed: it is wrapped in
    ``<p>`` with its ``markdown`` attribute left in, while the strict build and
    the figure checks above stay green. Write ``\lt`` instead.
    """

    problems = [
        f"{path.name}:{number}: {line.strip()[:80]!r}"
        for path in sorted(TEXTBOOK.glob("*.md"))
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if HTML_TAG_LOOKALIKE.search(line)
    ]
    assert problems == [], "\n".join(problems)


def test_textbook_index_links_every_chapter_in_order() -> None:
    index = (TEXTBOOK / "index.md").read_text(encoding="utf-8")
    positions = [index.find(f"]({name})") for name in CHAPTERS]
    assert all(position >= 0 for position in positions), dict(zip(CHAPTERS, positions, strict=True))
    assert positions == sorted(positions)


class ReviewPin(NamedTuple):
    """One confirmed finding of the Task C15 physics review."""

    page: str
    wrong: str
    right: str


#: Fixed findings of the independent physics review. Each pin keeps the
#: reviewed error from coming back and keeps its correction on the page.
#: ``right`` is "" when the fix only deletes text.
PHYSICS_REVIEW_PINS: tuple[ReviewPin, ...] = (
    # One ReviewPin per finding being fixed, in review-record order, built from the
    # finding record:
    #   page:  the file name in the finding's "where";
    #   wrong: the shortest fragment of its "quote" that still contains the error
    #          and occurs exactly once on the unfixed page;
    #   right: the shortest fragment of its "correct" text that carries the fix.
    ReviewPin("00-how-to-use.md", "也就是 observable；", "这里取宽义"),  # noqa: RUF001
    ReviewPin("00-how-to-use.md", "对方打开的就是同一幅图", "视角不写入深链接"),
    ReviewPin("00-how-to-use.md", "时间胶囊和一个", "一条状态提示"),
    ReviewPin("00-how-to-use.md", "交互图连接的也是本机运行的", "要先构建前端"),
    ReviewPin("00-how-to-use.md", "控件是按这三层组织的", "控件怎样对应这三层"),
    # Step 7 re-verification finding 00-6.
    ReviewPin("00-how-to-use.md", "复制它发给别人", "带有它的完整地址"),
    # Final-review TB-4 (ledger C7): the same page says 3s/4s isosurfaces are
    # refused locally too, so local mode does not compute "any" combination.
    ReviewPin("00-how-to-use.md", "参数范围内的任意组合", "带原因拒绝的组合除外"),
    ReviewPin(
        "01-wavefunction.md",
        "约化质量\n[@griffiths2018qm, ch. 4 (pp. 131--197)]",
        "普通 Bohr 半径",
    ),
    ReviewPin("01-wavefunction.md", "这个方程的解一般是复函数", "定态解总可以选成实函数"),
    ReviewPin("01-wavefunction.md", "实验室的电子云正是这样画出来的", "不是实测数据"),
    ReviewPin(
        "01-wavefunction.md",
        "第 7 章的相位切片和第 9 章的叠加态都依赖这种相对相位",
        "同一个波函数在不同点之间的相位差",
    ),
    ReviewPin("01-wavefunction.md", "相位约定和 QuViz 对实基的定义", "径向函数的符号约定"),
    ReviewPin("01-wavefunction.md", "对 $R$ 求导即可验证它等于被积函数", "且 $R=0$ 时右边为 0"),
    ReviewPin(
        "02-hydrogen-levels.md",
        "它也让 $\\psi$ 带上长度的 $-3/2$ 次方量纲",
        "这个常数的单位是 $a_0^{-3/2}$",
    ),
    ReviewPin(
        "02-hydrogen-levels.md",
        "的总公式\n[@griffiths2018qm, eq. (4.89), p. 151]",
        "Bohr 半径 $a$ 换成 $a_\\mu/Z$",
    ),
    # Step 7 re-verification finding 02-3.
    ReviewPin("02-hydrogen-levels.md", "它们就是径向节点", "每个根对应一个径向节点"),
    ReviewPin(
        "03-radial-nodes.md",
        "对类氢态有闭合形式 [@griffiths2018qm, ch. 4 (pp. 131--197)]",
        "代入积分",
    ),
    ReviewPin(
        "03-radial-nodes.md",
        "也就是 Laguerre 多项式 $L_{n-\\ell-1}^{2\\ell+1}(\\rho)$ 的根",
        "节点就在 $r=na_\\mu\\rho_k/(2Z)$",
    ),
    ReviewPin("03-radial-nodes.md", "放大画面后更容易看清", "没有采样点正好落在 $1.90\\,a_0$ 上"),
    ReviewPin("03-radial-nodes.md", "$\\ell$ 越大的态越紧凑", "整体尺度小不等于更靠近原子核"),
    # Step 7 re-verification finding 03-5.
    ReviewPin("03-radial-nodes.md", "的概率约为 $1\\,\\%$", "$9.9\\times10^{-3}$"),
    ReviewPin("04-real-complex.md", "只看一个方向分不出 $m$ 的正负", "只看 $+y$ 一个方向分不出"),
    ReviewPin("04-real-complex.md", "但它只是一个编号", "但它的正负号只是一个编号"),
    ReviewPin(
        "04-real-complex.md", "选哪组基只取决于想让什么有确定值", "对 $L_z$ 只确定了它的平方"
    ),
    ReviewPin(
        "04-real-complex.md",
        "只改变单个基函数的样子",
        "同一个态无论用哪组基展开",
    ),
    ReviewPin(
        "04-real-complex.md", "密度 $\\propto\\sin^2\\theta$", "r^2e^{-r}\\sin^2\\theta/(64\\pi)"
    ),
    ReviewPin(
        "05-electron-cloud.md",
        "描述按半径、极角、方位角分别求逆累积分布的分离采样",
        "方位角在复基中均匀抽取",
    ),
    ReviewPin("05-electron-cloud.md", "真实的分布却偏向一侧", "之后在 $+z$ 与 $-z$ 之间来回振荡"),
    ReviewPin(
        "05-electron-cloud.md",
        "28{,}000\\times0.3233\\approx9{,}053",
        "28{,}000\\times(1-5e^{-2})\\approx9{,}053",
    ),
    ReviewPin("05-electron-cloud.md", "$t=0$ 时两个函数都是实函数", "$t=0$ 时两项的系数也都是实数"),
    ReviewPin(
        "06-isosurface.md",
        "例如 $3p_z$ 在 $p=0.9$ 时是内外各两瓣",
        "实验室画出的曲面会把每一侧的内瓣与外瓣连在一起",
    ),
    ReviewPin(
        "06-isosurface.md",
        "$d_{xy}$、$d_{xz}$、$d_{yz}$、$d_{x^2-y^2}$ 是四瓣",
        "$4d_{xy}$ 在 $p=0.9$ 时是内外各四瓣",
    ),
    ReviewPin("06-isosurface.md", "改变数据颜色：同一种颜色在曲面的", "调低「透明度」后"),  # noqa: RUF001
    # Step 7 re-verification finding 06-4 (fixed where the d_xy contrast is drawn).
    ReviewPin("06-isosurface.md", "干净地分开（图 6.2）。", "的节面 $x=\\pm y$ 虽然也是平面"),  # noqa: RUF001
    ReviewPin("07-phase-slices.md", "数值接近零就是深灰色", "残差也会被拉伸到整条色带"),
    ReviewPin("07-phase-slices.md", "所以两张切片的图案相同", "这只对 $xy$ 平面成立"),
    ReviewPin(
        "07-phase-slices.md",
        "相位约定也是这样一种全局相位的选择。",
        "它是不同 $m$ 分量之间的相对相位",
    ),
    ReviewPin("07-phase-slices.md", "节面不经过样本点，它的 $xz$ 相位切片上只有原点", "网格更密时"),  # noqa: RUF001
    ReviewPin("07-phase-slices.md", "所以它的实部、虚部切片随时间转动", "两张切片始终保持同一图案"),
    ReviewPin(
        "07-phase-slices.md",
        "$R_{21}\\propto r$",
        "$R_{21}\\propto r\\,e^{-r/(2a_0)}$ 在原点处为零",
    ),
    # Step 7 re-verification findings 07-7 ... 07-11.
    ReviewPin("07-phase-slices.md", "为偶数时虚部处处为零。", "$xy$ 平面本身就是节面"),
    ReviewPin("07-phase-slices.md", "图例上的数值：$A$ 只有", "残差与真实的场按同一比例"),  # noqa: RUF001
    # 07-9's correction was reworded by F1 below, which limits the uniform slice to t = 0.
    ReviewPin(
        "07-phase-slices.md",
        "两张切片始终保持同一图案，只有",  # noqa: RUF001
        "那张切片是一片均匀的中性色",
    ),
    ReviewPin("07-phase-slices.md", "会改变同一组系数给出的密度", "有的 $m$ 是正奇数、有的不是"),
    ReviewPin("07-phase-slices.md", "振幅已经很小的几个样本", "网格上有一百多个"),
    # Re-verification of 980306a, finding F1: only t = 0 gives an exactly zero factor.
    ReviewPin(
        "07-phase-slices.md",
        "因子为零的时刻那张切片是一片均匀的中性色",
        "在其他理论上因子为零的时刻",
    ),
    ReviewPin("08-probability-current.md", "给出实数", "乘上 $\\psi^*$ 后是实数"),
    ReviewPin("08-probability-current.md", "线速率是 $m/s=1$ a.u.", "$\\hbar m/(\\mu s)=2/2=1$"),
    ReviewPin(
        "08-probability-current.md",
        "流线是概率流 $\\mathbf j/\\rho$ 的积分曲线",
        "流线是速度场 $\\mathbf v=\\mathbf j/\\rho$ 的积分曲线",
    ),
    ReviewPin(
        "08-probability-current.md",
        "「定态」只说明密度 $\\rho$ 不随时间变化",
        "概率流 $\\mathbf j$ 也不变",
    ),
    ReviewPin("08-probability-current.md", "绕着盆心匀速旋转", "绕着盆心稳定地打转"),
    ReviewPin("08-probability-current.md", "只有相位颜色和概率流能区分", "流线图本身也区分不了"),
    ReviewPin(
        "09-superposition-time.md",
        "它的密度随时间连续变化",
        "能量不同的两项叠加",
    ),
    ReviewPin(
        "09-superposition-time.md",
        "要看 $\\lvert\\Psi\\rvert^2$ 或 $\\langle z\\rangle$ 这样",
        "$\\langle z\\rangle$ 不变并不说明态不变",
    ),
    ReviewPin(
        "09-superposition-time.md",
        "它们怎样变化、以什么频率变化",
        "怎样变化则取决于各项的空间形状与系数",
    ),
    ReviewPin(
        "10-experiment.md", "实验记录的是它经电离与传播后", "能量接近电离阈的高激发 Stark 态"
    ),
    ReviewPin(
        "10-experiment.md", "探测效率、背景与 Poisson 计数噪声", "有限点数本身已经带有计数涨落"
    ),
    ReviewPin(
        "10-experiment.md",
        "还要叠加 PSF、效率、背景与计数噪声",
        "点数的随机涨落已经包含在有限样本里",
    ),
    ReviewPin("10-experiment.md", "直接算出的内禀的量", "会随全局相位的约定转动"),
    ReviewPin("10-experiment.md", "哪些画面是内禀的物理量", "哪些画面是由量子态直接算出的量"),
    # 10-6 named spin; 10-7 (Step 7) widened the qualifier; F2 (re-verification of
    # 980306a) keeps spin, a degree of freedom, apart from the energy corrections.
    # The qualifier now reads "不计自旋并忽略精细结构、Lamb 位移等更小能量修正".
    ReviewPin("10-experiment.md", "在本书忽略精细结构的模型里", "在本书不计自旋"),
    ReviewPin("10-experiment.md", "忽略自旋与精细结构的模型里", "Lamb 位移等更小能量修正"),
    ReviewPin("10-experiment.md", "忽略自旋、精细结构等更小修正", "不计自旋并忽略"),
    ReviewPin("11-symmetry-hybridization.md", "杂化轨道不是新的量子态", "并不是子空间之外的新态"),
    ReviewPin(
        "11-symmetry-hybridization.md",
        "例如上一节的 $\\Gamma_{\\mathrm{tetrahedral}}",
        "例如「sp³ 杂化」一节的",
    ),
    ReviewPin(
        "11-symmetry-hybridization.md",
        "上一节的矩阵就是这样一组定向基",
        "「sp³ 杂化」一节的系数矩阵",
    ),
    ReviewPin(
        "11-symmetry-hybridization.md",
        "对称性不说明哪种描述让能量最低",
        "用哪些轨道、以什么比例组合",
    ),
    ReviewPin("11-symmetry-hybridization.md", "以内的一小块", "向 $+z$ 张开"),
    # The 10-7 qualifier, carried to the same 2s/2p degeneracy claim in chapter 11.
    ReviewPin(
        "11-symmetry-hybridization.md",
        "在本书忽略精细结构的模型里",
        "忽略精细结构等更小修正的模型里",
    ),
    ReviewPin("appendix-a-misconceptions.md", "它的密度随时间连续变化", "只要其中有能量不同的项"),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "所以 $d_{z^2}$ 的等值面是两瓣加一个环",
        "所以 $3d_{z^2}$ 的等值面",
    ),
    ReviewPin("appendix-a-misconceptions.md", "## 磁量子数不是朝向", "## 磁量子数不是轨道朝向"),
    # Residue of 08-4: appendix A summarises chapter 8 and kept its old wording.
    ReviewPin(
        "appendix-a-misconceptions.md",
        "「定态」只说明密度 $\\rho$ 不随时间变化",
        "概率流 $\\mathbf j$ 也不变",
    ),
    ReviewPin("appendix-b-notation-units.md", "换算成国际单位制时用下表", "换算成常用单位时用下表"),
    ReviewPin(
        "appendix-b-notation-units.md",
        "没有写出的部分取实验室的默认值。",
        "实验室只应用写出的键",
    ),
    ReviewPin(
        "appendix-b-notation-units.md",
        "| point_cloud、isosurface、slice、streamlines |",
        "本征态只有复基 m≠0 有 streamlines",
    ),
    # Step 7 re-verification findings B-4 and B-5.
    ReviewPin(
        "appendix-b-notation-units.md", "3s、4s 没有 isosurface", "2s-2pz 叠加态没有 isosurface"
    ),
    ReviewPin(
        "appendix-b-notation-units.md",
        "没有写出的部分取实验室的默认值；",  # noqa: RUF001
        "默认值与写出的键不相容时",
    ),
    # M2 (Part II): Part I sentences that the one-dimensional lab made false.
    ReviewPin("00-how-to-use.md", "全书分四个阶段", "全书分两部分"),
    ReviewPin("00-how-to-use.md", "实验室是一块铺满屏幕的三维画布", "「一维」是一张 SVG 图表舞台"),
    ReviewPin(
        "00-how-to-use.md",
        "- 实验室需要浏览器支持 WebGL。",
        "一维工作台只画 SVG，不需要 WebGL",  # noqa: RUF001
    ),
    ReviewPin(
        "09-superposition-time.md", "实验室正是这样计算叠加态的", "氢原子工作台正是这样计算叠加态的"
    ),
    ReviewPin("09-superposition-time.md", "\n最后一帧之后回到", "一维工作台的演化实验不循环"),
    ReviewPin(
        "09-superposition-time.md",
        "误区：实验室里的时间演化是数值积分出来的",  # noqa: RUF001
        "误区：氢原子工作台里的时间演化是数值积分出来的",  # noqa: RUF001
    ),
    ReviewPin(
        "index.md",
        "交互图来自 Python 的解析计算",
        "从解析波函数出发",
    ),
    ReviewPin(
        "index.md",
        "能量不够的波包",
        "载波能量低于垒高的波包",
    ),
    ReviewPin(
        "index.md",
        "杂化轨道是新的量子态，还是换了一组基",  # noqa: RUF001
        "它们张成的子空间变了吗",
    ),
    ReviewPin(
        "index.md",
        "从左阱出发的概率流到右阱",
        "把最低两个定态叠加成左侧局域态后",
    ),
    ReviewPin(
        "00-how-to-use.md",
        "在教材版里，样本数、随机种子、网格",  # noqa: RUF001
        "在教材版的氢原子工作台里",
    ),
    ReviewPin(
        "09-superposition-time.md",
        "每次运行都附带范数",
        "每次一维演化都附带范数",
    ),
    ReviewPin(
        "09-superposition-time.md",
        "\n能量取[第 2 章]",
        "本章的氢原子能量取",
    ),
    ReviewPin(
        "12-grid-infinite-well.md",
        "连续解的正弦曲线（虚线）",  # noqa: RUF001
        "实波函数 ψ 按格点连成折线",
    ),
    ReviewPin(
        "12-grid-infinite-well.md",
        "每个态的 ψ 画在自己的能级上",
        "选中的波函数画在它自己的能级线上",
    ),
    ReviewPin(
        "12-grid-infinite-well.md",
        "p=\\log_2\\left\\lvert",
        "只有两次差值同号",
    ),
    ReviewPin(
        "13-harmonic-oscillator.md",
        "每条能级只画在两个经典转折点之间",
        "向两侧禁区延伸时变淡",
    ),
    ReviewPin(
        "13-harmonic-oscillator.md",
        "基态的概率密度（实线）与解析解（虚线）",  # noqa: RUF001
        "将波函数的模平方在这两段积分",
    ),
    ReviewPin(
        "13-harmonic-oscillator.md",
        "12 个能级等间距排列",
        "12 个数值能级近似等间隔",
    ),
    ReviewPin(
        "13-harmonic-oscillator.md",
        "与图 13.2 的阴影面积相符",
        "把图 13.2 的实波函数取模平方",
    ),
    ReviewPin(
        "13-harmonic-oscillator.md",
        "只画在两个经典转折点之间",
        "用未舍入的两项得到估计和",
    ),
    ReviewPin(
        "15-wave-packets.md",
        "所以 $U$ 在每个基向量上都是恒等操作",
        "$U^\\dagger U$ 在每个基向量上都是恒等操作",
    ),
    ReviewPin(
        "16-double-well.md",
        "概率几乎全在右阱",
        "这一积分包括右阱、中央势垒的右半边以及阱外尾巴",
    ),
    ReviewPin(
        "17-barrier-scattering.md",
        "透射 42 % 表示 42 % 的电子穿过了势垒",
        "透射 42 % 表示每个电子都有一部分穿过势垒",
    ),
    ReviewPin(
        "17-barrier-scattering.md",
        "这个值等于按波包的动量分布平均的透射率",
        "在所示精度吻合",
    ),
    ReviewPin(
        "18-periodic-split-operator.md",
        "只把振动频率改了一点点",
        "有限时间步也会改变动量与包宽的演化",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "半个波长只跨两三个格点",
        "半个波长只略长于一个网格间距",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "只有 $N$ 个本征态，能量也都低于",  # noqa: RUF001
        "无限深势阱中，这些态的能量都低于",  # noqa: RUF001
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "只在无限深势阱",
        "因此在这两个例子中",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "对光滑的势，网格误差为负",  # noqa: RUF001
        "光滑谐振子势在细网格上",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "在盒壁处已经衰减掉的能级才是束缚态",
        "尾部在两侧衰减",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "一切可观测量的统计",
        "无显含时间的可观测量",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "在任何步长下都严格保持范数",
        "不随时间变化的厄米离散哈密顿量",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "但只要 $\\Delta E\\neq0$",
        "在弱耦合极限",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "透射 42 % 表示 42 % 的电子",
        "透射 42 % 表示每个电子都有一部分穿过势垒",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "在势能突变处总有部分反射",
        "在特定的共振能量上",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "只改动一点振动频率",
        "也能使宽度轻微振荡",
    ),
    ReviewPin(
        "appendix-b-notation-units.md",
        "可以换算到任何尺度",
        "相应的时间尺度就放大",
    ),
    ReviewPin(
        "appendix-b-notation-units.md",
        "按能量排序，等于节点数",  # noqa: RUF001
        "环的简并伙伴按目录顺序列出",
    ),
    ReviewPin(
        "appendix-b-notation-units.md",
        "| 波包在位置与波数上的标准差",
        "初始最小不确定度高斯波包",
    ),
    ReviewPin(
        "appendix-b-notation-units.md",
        "可以取实时格点上的任意值",
        "具体组合还需通过求解时的数值检查",
    ),
    ReviewPin(
        "00-how-to-use.md",
        "换一种画法，被画的量并没有变",  # noqa: RUF001
        "曲线的方向表示概率流的方向",
    ),
    ReviewPin(
        "00-how-to-use.md",
        "就能实时计算同一个态",
        "无法可靠地区分近简并能级",
    ),
    ReviewPin(
        "00-how-to-use.md",
        "也可以切换到收敛图、误差账本、可观测量和诊断图",
        "视图随实验而变",
    ),
    ReviewPin(
        "12-grid-infinite-well.md",
        "比常用的 Hermite 函数多一个",
        "使两者最左一瓣的符号一致",
    ),
    ReviewPin(
        "12-grid-infinite-well.md",
        "半波长连两个格点都跨不过去",
        "半波长比两个格距还短",
    ),
    ReviewPin(
        "12-grid-infinite-well.md",
        "四次项系数仍不为零",
        "四次项的系数变为",
    ),
    ReviewPin(
        "13-harmonic-oscillator.md",
        "两根柱的三位小数标签",
        "图注中保留三位小数的两项估计",
    ),
    ReviewPin(
        "13-harmonic-oscillator.md",
        "谐振子由维里定理得",
        "维里关系会出现边界项",
    ),
    ReviewPin(
        "14-finite-well.md",
        "在阱外则取可归一化的指数尾巴",
        "奇态的左右尾巴异号",
    ),
    ReviewPin(
        "14-finite-well.md",
        "直接把阱外各格的密度加起来",
        "概率密度乘以格宽",
    ),
    ReviewPin(
        "14-finite-well.md",
        "对照另外两个态，可以看到",  # noqa: RUF001
        "对照三个态的禁区概率标签",
    ),
    ReviewPin(
        "15-wave-packets.md",
        "这个约定使 $\\int",
        "对归一化的波包",
    ),
    ReviewPin(
        "15-wave-packets.md",
        "每个诊断点都记录一个帧间隔",
        "初帧记录初态",
    ),
    ReviewPin(
        "17-barrier-scattering.md",
        "右侧概率与累积通量一定相等",
        "右侧概率的变化量等于累积通量",
    ),
    ReviewPin(
        "15-wave-packets.md",
        "从密度的拍频读出来",
        "在两者都非零的位置",
    ),
    ReviewPin(
        "15-wave-packets.md",
        "整次运行中，两者的最大偏差",  # noqa: RUF001
        "在各输出帧上",
    ),
    ReviewPin(
        "16-double-well.md",
        "最低两条线之间那一小段距离",
        "最低两个定态的等权叠加把概率集中在左侧",
    ),
    ReviewPin(
        "16-double-well.md",
        "出了阱，波函数只能向右指数衰减",  # noqa: RUF001
        "超越方程给出无限空间的参照解",
    ),
    ReviewPin(
        "16-double-well.md",
        "由于两项在右边异号，$c$ 接近",  # noqa: RUF001
        "振幅大小也近乎相同",
    ),
    ReviewPin(
        "16-double-well.md",
        "推进一个能量分量时，每步的相位增量",  # noqa: RUF001
        "输出波函数时还要恢复共同因子",
    ),
    ReviewPin(
        "16-double-well.md",
        "一维束缚态为什么可以按宇称求解",
        "势和边界关于原点对称",
    ),
    ReviewPin(
        "17-barrier-scattering.md",
        "透射率也就等于透射振幅的模方",
        "透射波与入射波振幅之比的模方",
    ),
    ReviewPin(
        "17-barrier-scattering.md",
        "两支波朝相反方向转相位",
        "两支近似平面波的空间相位斜率",
    ),
    ReviewPin(
        "18-periodic-split-operator.md",
        "取任一 $m>0$",
        "Nyquist 波数的两个方向采样后是同一个格点态",
    ),
    ReviewPin(
        "18-periodic-split-operator.md",
        "不简并定理要求在端点遇到墙",
        "硬墙和无穷远处衰减都满足这一条件",
    ),
    ReviewPin(
        "18-periodic-split-operator.md",
        "二次势下，势能半步和自由传播都把高斯波包映成高斯波包",  # noqa: RUF001
        "分裂算符使用同宽的周期盒",
    ),
    ReviewPin(
        "18-periodic-split-operator.md",
        "中心轨迹却越来越偏离参照",
        "中心的位移偏差随振荡增减",
    ),
    ReviewPin(
        "09-superposition-time.md",
        "所以 $\\omega$ 称为拍频",
        "$\\lvert\\omega\\rvert$ 是拍的角频率",
    ),
    ReviewPin(
        "09-superposition-time.md",
        "一维工作台处理的多是没有这样现成解的问题",
        "可以直接比较数值解与解析解",
    ),
    ReviewPin(
        "09-superposition-time.md",
        "运动只来自能量差",
        "这里概率密度随时间的变化来自不同能量分量之间的干涉",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "只要其中有能量不同的项，它的密度就随时间连续变化",  # noqa: RUF001
        "空间上重叠的轨道相干叠加",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "相对相位的转动就变成了看得见的拍频",
        "两项都非零的位置",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "自由高斯波包的宽度按",
        "初始高斯波包具有最小不确定度",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "动量较大的成分更容易穿过",
        "高波数一侧的增益超过低波数一侧的损失",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "平均动能随节点增加只在个别势里成立",
        "平均动能是否随节点数增加",
    ),
    ReviewPin(
        "appendix-a-misconceptions.md",
        "在能级趋近阱口的类库仑势里",
        "从一个节点到五个节点的各态",
    ),
    ReviewPin(
        "appendix-b-notation-units.md",
        "`ov` 是用逗号连接的叠加层",
        "`ov` 按实验目录的顺序写出各叠加层",
    ),
    ReviewPin(
        "appendix-b-notation-units.md",
        "振荡周期 $2\\pi/\\omega$",
        "振荡周期 $2\\pi/\\lvert\\omega\\rvert$",
    ),
    ReviewPin(
        "appendix-b-notation-units.md",
        "振幅太小、相位无法定义",
        "振幅低于数值阈值的区域",
    ),
    ReviewPin(
        "appendix-b-notation-units.md",
        "不写 `t` 就是 $t=0$",
        "新打开叠加态链接或重新选取预设时",
    ),
    ReviewPin(
        "appendix-b-notation-units.md",
        "等于内部节点数",
        "两端点之间的变号次数",
    ),
    ReviewPin(
        "appendix-b-notation-units.md",
        "的深链接以 `mode=lab1d` 开头",
        "一维工作台用 `mode=lab1d` 标识",
    ),
)


def test_physics_review_corrections_stay_fixed() -> None:
    problems: list[str] = []
    for pin in PHYSICS_REVIEW_PINS:
        assert pin.page == "index.md" or pin.page in CHAPTERS, pin.page
        # A wrong fragment inside its own correction could never be absent.
        assert pin.wrong and pin.wrong not in pin.right, pin
        text = (TEXTBOOK / pin.page).read_text(encoding="utf-8")
        if pin.wrong in text:
            problems.append(f"{pin.page}: the reviewed error is back: {pin.wrong!r}")
        if pin.right not in text:
            problems.append(f"{pin.page}: the correction is missing: {pin.right!r}")
    assert problems == [], "\n".join(problems)


def test_quoted_deep_links_are_catalogue_states_in_the_lab_key_order() -> None:
    """Deep links quoted as inline code (chapter 0, appendix B) must open a
    precomputed state too, and appendix B must spell the lab's key order."""

    quoted = {
        path.name: re.findall(r"`#(mode=[^`]*)`", path.read_text(encoding="utf-8"))
        for path in sorted(TEXTBOOK.glob("*.md"))
    }
    problems = [
        f"{name}: {link}: {problem}"
        for name, links in quoted.items()
        for link in links
        for problem in deep_link_problems(link)
    ]
    assert problems == [], "\n".join(problems)
    appendix = "appendix-b-notation-units.md"
    assert len(quoted[appendix]) == 3
    text = (TEXTBOOK / appendix).read_text(encoding="utf-8")
    assert f"`{', '.join(DEEP_LINK_KEY_ORDER)}`" in text
    one_d = (*LAB1D_LEADING_KEYS, "<各参数按目录顺序>", *LAB1D_TRAILING_KEYS)
    assert f"`{', '.join(one_d)}`" in text


def test_chapter_0_quotes_the_labs_not_precomputed_sentence_verbatim() -> None:
    """Chapter 0 quotes the one sentence every static "未预计算" reason opens with.

    That sentence is ``NOT_PRECOMPUTED_DETAIL`` in ``web/src/api/capability.ts``
    (contracts, Amendment 3); rewording it there must not leave the textbook
    quoting a sentence the lab no longer shows.
    """

    source = (ROOT / "web" / "src" / "api" / "capability.ts").read_text(encoding="utf-8")
    match = re.search(r"export const NOT_PRECOMPUTED_DETAIL =\s*'([^'\\\n]+)'", source)
    assert match is not None, "NOT_PRECOMPUTED_DETAIL is no longer a one-line string literal"
    sentence = match.group(1)
    assert "未预计算" in sentence
    chapter = (TEXTBOOK / "00-how-to-use.md").read_text(encoding="utf-8")
    assert f"「{sentence}」" in chapter


def _catalogue_resolution(n: int) -> int:
    """spec.json's resolution (65), clamped up to the per-state floor 16n + 17."""

    return max(EIGEN.resolution, 16 * n + 17)


def _mesh_components(faces: np.ndarray, vertex_count: int) -> list[np.ndarray]:
    edges = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]))
    graph = coo_matrix(
        (np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(vertex_count, vertex_count)
    )
    _, labels = connected_components(graph, directed=False)
    return [np.flatnonzero(labels == label) for label in np.unique(labels[np.unique(faces)])]


def test_chapter_6_describes_the_catalogue_isosurface_meshes() -> None:
    """Chapter 6 describes what the catalogue meshes look like, one grid artifact included.

    At the textbook grid the real 3d_z2 mesh bridges its nodal cones about
    2-5 bohr from the nucleus, where the true sub-threshold gap is narrower than
    a grid step; the 3d_xy nodal planes lie on grid nodes, so its four lobes stay
    apart; and the 1s sphere sits at 2.64-2.66 bohr against the analytic 2.661.
    If the exporter's grid or the mesh builder changes, the "finite-grid"
    section, figure 6.1 and exercise 6.1 must be revisited.
    """

    d_z2 = build_isosurface(3, 2, 0, basis="real", resolution=_catalogue_resolution(3))
    assert d_z2.grid_resolution == 65
    assert round(d_z2.grid_spacing_bohr, 2) == 1.05
    faces, vertices = np.asarray(d_z2.faces), np.asarray(d_z2.vertices)
    negative = np.abs(np.abs(np.asarray(d_z2.phase)) - np.pi) < 1e-3
    assert np.all(negative | (np.abs(np.asarray(d_z2.phase)) < 1e-3)), "a real state has two phases"
    bridges = faces[negative[faces].any(axis=1) & ~negative[faces].all(axis=1)]
    assert len(bridges) > 0, "the lobes and the ring are no longer joined across the cones"
    bridge_radii = np.linalg.norm(vertices[bridges].mean(axis=1), axis=1)
    assert bridge_radii.min() > 1.5 and bridge_radii.max() < 5.5
    cone = math.acos(1 / math.sqrt(3))
    theta = np.linspace(cone - 0.5, cone + 0.5, 20001)
    for radius in (2.0, 3.0, 4.0, 5.0):
        density = (
            np.abs(
                hydrogenic_wavefunction(
                    3, 2, 0, np.full_like(theta, radius), theta, np.zeros_like(theta), basis="real"
                )
            )
            ** 2
        )
        gap = theta[density < d_z2.density_level]
        assert 0 < radius * (gap.max() - gap.min()) < 1.0 < d_z2.grid_spacing_bohr, radius

    d_xy = build_isosurface(3, 2, -2, basis="real", resolution=_catalogue_resolution(3))
    lobes = _mesh_components(np.asarray(d_xy.faces), len(d_xy.vertices))
    assert len(lobes) == 4
    assert all(len(np.unique(np.round(np.asarray(d_xy.phase)[lobe], 3))) == 1 for lobe in lobes)

    one_s = build_isosurface(1, 0, 0, basis="real", resolution=_catalogue_resolution(1))
    radii = np.linalg.norm(np.asarray(one_s.vertices), axis=1)
    assert (round(float(radii.min()), 2), round(float(radii.max()), 2)) == (2.64, 2.66)


def _masked(n: int, l: int, m: int, basis: str, plane: str) -> tuple[np.ndarray, float]:
    payload = build_slice(
        n,
        l,
        m,
        basis=BasisKind(basis),
        plane=PrincipalPlane(plane),
        observable=SliceObservable.PHASE,
        resolution=_catalogue_resolution(n),
    )
    size = payload.resolution
    valid = np.asarray(payload.valid_mask, dtype=bool).reshape(size, size)
    return np.argwhere(~valid) - size // 2, payload.max_amplitude_on_plane


def test_chapter_7_mask_examples_match_the_slice_builder() -> None:
    """Chapter 7's phase-mask examples, stated as offsets (row = v, col = u) from the centre."""

    for m in (1, -1):
        masked, _ = _masked(2, 1, m, "complex", "xy")
        assert masked.tolist() == [[0, 0]], m
    masked, _ = _masked(2, 1, 0, "real", "xz")
    assert set(masked[:, 0].tolist()) == {0} and len(masked) == 65
    masked, _ = _masked(3, 2, 0, "real", "xz")
    assert masked.tolist() == [[0, 0]]
    masked, _ = _masked(2, 0, 0, "real", "xz")
    assert masked.size == 0
    masked, residue = _masked(2, 1, 0, "real", "xy")
    assert len(masked) == 65 * 65 and residue < 1e-17


def test_chapter_8_streamline_figures_match_the_current_field_builder() -> None:
    """Chapter 8's streamline figures, checked on the catalogue's current fields.

    Each figure state gets 48 seeds (spec.json) and 48 lines. Every line is a
    horizontal circle about z, turning counter-clockwise seen from +z for m > 0,
    with one speed |m|/s and so one colour. The m = -1 lines are the y-mirror
    images of the m = +1 lines, so with no arrows drawn figures 8.1 and 8.2 look
    identical. If the seeding or the seed count changes, the "streamlines"
    section and the captions of figures 8.1-8.3 must be revisited.
    """

    fields = {
        (n, l, m): build_current_field(
            n, l, m, basis=BasisKind.COMPLEX, seed_count=EIGEN.seed_count
        )
        for n, l, m in ((2, 1, 1), (2, 1, -1), (3, 2, 2))
    }
    for (_, _, m), field in fields.items():
        assert len(field.lines) == 48, m
        for line, speed in zip(field.lines, field.speed, strict=True):
            x, y, z = np.asarray(line).T
            s = np.hypot(x, y)
            assert np.ptp(s) / s[0] < 1e-4 and np.ptp(z) == 0.0
            assert np.all(np.sign(x[:-1] * np.diff(y) - y[:-1] * np.diff(x)) == np.sign(m))
            assert np.allclose(np.asarray(speed) * s, abs(m), rtol=1e-5)
    plus, minus = fields[(2, 1, 1)], fields[(2, 1, -1)]
    for forward, reverse, forward_speed, reverse_speed in zip(
        plus.lines, minus.lines, plus.speed, minus.speed, strict=True
    ):
        assert np.array_equal(np.asarray(reverse), np.asarray(forward) * [1.0, -1.0, 1.0])
        # Equal up to the last serialised digit (measured: 5 of 15487 vertices, 1e-12).
        assert np.allclose(reverse_speed, forward_speed, rtol=1e-9, atol=0.0)


def _preset(preset: str) -> tuple[SuperpositionState, int, int]:
    """A catalogue preset as the lab asks for it: complex basis, the slice
    resolution raised to the preset's floor, the seed count clamped to its maximum."""

    entry = next(entry for entry in superposition_catalog() if entry["id"] == preset)
    state = _parse_superposition(str(entry["terms"]), BasisKind.COMPLEX)
    resolution = max(SUPERPOSITIONS.resolution, int(str(entry["slice_resolution_floor"])))
    seeds = min(SUPERPOSITIONS.seed_count, int(str(entry["streamline_seed_count_max"])))
    return state, resolution, seeds


def _xz_slice(
    state: SuperpositionState,
    time: float,
    resolution: int,
    observable: SliceObservable = SliceObservable.PROBABILITY_DENSITY,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    payload = build_superposition_slice(
        state,
        time=time,
        plane=PrincipalPlane.XZ,
        observable=observable,
        resolution=resolution,
    )
    assert (payload.u_axis, payload.v_axis) == ([1.0, 0.0, 0.0], [0.0, 0.0, 1.0])
    size = payload.resolution
    axis = (np.arange(size) - size // 2) * payload.spacing_bohr
    z, x = np.meshgrid(axis, axis, indexing="ij")  # rows are v = z, columns u = x
    return np.asarray(payload.values).reshape(size, size), x, z


def test_chapter_9_figures_match_the_superposition_builders() -> None:
    """Chapter 9's superposition figures, checked on the catalogue's own assets.

    Figures 9.1 and 9.2 lean to +z and -z and are near mirror images. Every line
    of figure 9.3 lies in one plane containing the z axis, runs towards -z and
    never crosses z = 0 upwards. Between t = 0 and figure 9.4's t = 7 the
    1s + 3d_z2 slice fades inside the nodal cones and brightens outside them, by
    at most about 7 % of the sqrt(rho / rho_max) colour ramp (chapter 7),
    almost all of it 1-5 bohr from the nucleus; beyond 2 bohr its density is
    under 3 % of the peak. Figure 9.5 leans to -z and is the same at any t. If a builder,
    the slice floor or the seed clamp changes, revisit the "bohr-oscillation",
    "quadrupole-breathing" and "degenerate-controls" sections and the captions.
    """

    bohr, resolution, seeds = _preset("1s-2pz")
    up, _, z = _xz_slice(bohr, 0.0, resolution)
    down, _, _ = _xz_slice(bohr, 8.4, resolution)
    assert up[z > 0].sum() > 2 * up[z < 0].sum()
    assert np.max(np.abs(down[::-1] - up)) < 1e-5 * up.max()

    field = build_superposition_current_field(bohr, time=4.2, seed_count=seeds)
    assert len(field.lines) == seeds
    for line in field.lines:
        x_line, y_line, z_line = np.asarray(line).T
        far = int(np.argmax(np.hypot(x_line, y_line)))
        assert np.allclose(x_line * y_line[far] - y_line * x_line[far], 0.0, atol=1e-9)
        assert z_line[-1] < z_line[0]
        assert not np.any((z_line[:-1] < 0) & (z_line[1:] > 0))

    quad, resolution, _ = _preset("1s-3dz2")
    before, x, z = _xz_slice(quad, 0.0, resolution)
    after, _, _ = _xz_slice(quad, 7.0, resolution)
    assert np.max(np.abs(after - after[::-1])) <= 1e-12 * after.max()
    change = np.sqrt(after / after.max()) - np.sqrt(before / before.max())
    radius = np.hypot(x, z)
    in_cones = np.abs(z) > radius / math.sqrt(3)
    assert np.all(change[in_cones] <= 1e-12)
    assert np.all(change[~in_cones] >= -1e-12)
    band = (radius > 1) & (radius < 5)
    assert 0.06 < np.max(np.abs(change[band])) < 0.08
    assert np.max(np.abs(change[~band])) < 0.02
    for density in (before, after):
        assert np.max(density[radius >= 2]) < 0.03 * density.max()

    degenerate, resolution, _ = _preset("2s-2pz")
    still, _, z = _xz_slice(degenerate, 0.0, resolution)
    later, _, _ = _xz_slice(degenerate, 5.0, resolution)
    assert still[z < 0].sum() > 3 * still[z > 0].sum()
    assert np.max(np.abs(later - still)) <= 1e-12 * still.max()


def test_chapters_10_and_11_figures_match_the_degenerate_slice_builder() -> None:
    """Figures 10.1 and 11.2 show (psi_2s + psi_2pz) / sqrt 2 on the catalogue's xz slice.

    Its only node is the paraboloid r - z = 2 bohr, which the xz plane cuts in the
    parabola z = x^2 / 4 - 1 cupping the nucleus from below: Re psi is positive
    inside it and negative outside. Both the density and Re psi peak at the
    nucleus, and the deepest negative Re psi, about 3 bohr down the -z axis, is
    only about 45 % of that peak. If the preset, the slice builder or its floor
    changes, revisit the "stark-microscopy" and "hybrids-in-the-lab" sections and
    the captions of figures 10.1 and 11.2.
    """

    degenerate, resolution, _ = _preset("2s-2pz")
    density, x, z = _xz_slice(degenerate, 0.0, resolution)
    real, _, _ = _xz_slice(degenerate, 0.0, resolution, SliceObservable.WAVEFUNCTION_REAL)
    peak = np.unravel_index(np.argmax(density), density.shape)
    assert (x[peak], z[peak]) == (0.0, 0.0)
    assert np.unravel_index(np.argmax(real), real.shape) == peak

    spacing = x[0, 1] - x[0, 0]
    above_node = z - (x**2 / 4 - 1)
    clear = np.abs(above_node) > spacing
    assert np.all(real[clear & (above_node > 0)] > 0)
    assert np.all(real[clear & (above_node < 0)] < 0)

    deepest = np.unravel_index(np.argmin(real), real.shape)
    assert x[deepest] == 0.0 and -3.5 < z[deepest] < -2.5
    assert 0.40 < -real.min() / real.max() < 0.50


# ---------------------------------------------------------------------------
# Part II (chapters 12-18): the one-dimensional lab.
#
# A 1D figure is `mode=lab1d&exp=<id>&<every parameter, catalogue order>&level|frame&view&ov`
# (contracts, "D produces", deep-link grammar). The validator reads the Python
# catalogue itself (quviz.lab1d.catalog), not a copy. Every number printed in a
# Part II caption is registered in PART_II_FIGURE_NUMBERS and recomputed from the
# payload the lab loads for that figure, through the same /api/one-d route.
# ---------------------------------------------------------------------------

LAB1D_EXPERIMENTS = {experiment.id: experiment for experiment in EXPERIMENTS}
LAB1D_LEADING_KEYS = ("embed", "mode", "exp")
LAB1D_TRAILING_KEYS = ("level", "frame", "view", "ov")
LAST_FRAME = 120


def lab1d_key_order(experiment: Experiment) -> tuple[str, ...]:
    """embed, mode, exp, the experiment's parameters in catalogue order, level, frame, view, ov."""

    return (*LAB1D_LEADING_KEYS, *(p.id for p in experiment.parameters), *LAB1D_TRAILING_KEYS)


def lab1d_deep_link_problems(deep_link: str) -> list[str]:
    """Why a `mode=lab1d` deep link is not a precomputed Part II figure; empty when it is."""

    if not deep_link or deep_link.startswith("#"):
        return ["the deep link must be non-empty and carry no leading '#'"]
    pairs: list[tuple[str, str]] = []
    for part in deep_link.split("&"):
        key, sep, value = part.partition("=")
        if not sep or not key or not value:
            return [f"malformed pair {part!r}"]
        pairs.append((key, unquote(value)))
    keys = [key for key, _ in pairs]
    state = dict(pairs)
    if len(state) != len(keys):
        return [f"duplicate keys in {keys}"]
    if state.get("mode") != "lab1d":
        return [f"mode must be lab1d, not {state.get('mode')!r}"]
    experiment = LAB1D_EXPERIMENTS.get(state.get("exp", ""))
    if experiment is None:
        return [f"exp must be one of {tuple(LAB1D_EXPERIMENTS)}, not {state.get('exp')!r}"]
    order = lab1d_key_order(experiment)
    unknown = [key for key in keys if key not in order]
    if unknown:
        return [f"unknown keys {unknown} for {experiment.id}"]
    problems: list[str] = []
    if keys != sorted(keys, key=order.index):
        problems.append(f"keys {keys} are not in the lab's order {order}")
    if "embed" in state:
        problems.append("embed=1 is added by quviz-figure.js; a figure must not carry it")
    values: dict[str, ParameterValue] = {}
    for parameter in experiment.parameters:
        static = {spell(value): value for value in parameter.static_values}
        raw = state.get(parameter.id)
        if raw not in static:
            problems.append(f"{parameter.id}={raw!r}: expected one of {tuple(static)}")
        else:
            values[parameter.id] = static[raw]
    if experiment.kind == "stationary":
        if "frame" in state:
            problems.append("frame belongs to evolution figures")
        level = _integer(state.get("level", ""))
        if level is None or level < 0 or str(level) != state["level"]:
            problems.append("a stationary figure spells level=<k>, k >= 0")
        elif len(values) == len(experiment.parameters):
            count = level_count_for(experiment, values)
            if count is not None and level >= count:
                problems.append(f"level={level} but this combination exports {count}")
    else:
        if "level" in state:
            problems.append("level belongs to stationary figures")
        if "frame" in state:
            frame = _integer(state["frame"])
            if frame is None or not 1 <= frame <= LAST_FRAME:
                problems.append(
                    f"frame={state['frame']!r}: write 1..{LAST_FRAME}; frame 0 is left out"
                )
    if state.get("view") not in experiment.views:
        problems.append(f"view must be one of {experiment.views}, not {state.get('view')!r}")
    if "ov" in state:
        overlays = state["ov"].split(",")
        if any(item not in experiment.overlays for item in overlays):
            problems.append(f"ov={state['ov']!r} must use {experiment.overlays}")
        elif overlays != sorted(set(overlays), key=experiment.overlays.index):
            problems.append(f"ov={state['ov']!r} must list overlays once, in catalogue order")
    return problems


RoutePayload = Callable[[str], dict[str, Any]]


def _route_reader(client: TestClient) -> RoutePayload:
    @cache
    def response(route: str, query: str) -> dict[str, Any]:
        result = client.get(f"/api/one-d/{route}?{query}")
        assert result.status_code == 200, f"{route}?{query}: {result.text[:300]}"
        return result.json()

    def read(deep_link: str) -> dict[str, Any]:
        state = link_state(deep_link)
        exp = LAB1D_EXPERIMENTS[state["exp"]]
        query = urlencode([("exp", exp.id), *((p.id, state[p.id]) for p in exp.parameters)])
        return response(exp.kind, query)

    return read


@pytest.fixture(scope="module")
def route_payload(
    one_d_payload: Callable[[str, Mapping[str, ParameterValue]], Any],
) -> Iterator[RoutePayload]:
    """Use real route validation/serialization and share Part B's solver cache."""
    with (
        pytest.MonkeyPatch.context() as patch,
        TestClient(create_app(mount_frontend=False)) as client,
    ):
        patch.setattr(one_d_module, "build_stationary", one_d_payload)
        patch.setattr(one_d_module, "build_evolution", one_d_payload)
        yield _route_reader(client)


MINUS = "\N{MINUS SIGN}"
CAPTION_PREFIX = re.compile(r"^\*\*图 (?P<label>\d+\.\d+)\*\*")
CAPTION_MATH = re.compile(r"\$(?P<body>[^$]+)\$")
MATH_SCRIPT = re.compile(r"[_^](?:\{[^{}]*\}|\\[A-Za-z]+|.)")
CROSS_REFERENCE = re.compile(r"第 \d+ 章|图 \d+\.\d+")
NUMBER_LITERAL = re.compile(
    rf"(?<![0-9A-Za-z.])[{MINUS}+-]?[0-9]+(?:[.][0-9]+)?(?:e[{MINUS}+-]?[0-9]+)?(?: ?%)?"
)


def caption_literals(caption: str) -> tuple[list[str], list[str]]:
    """The decimal literals a Part II caption prints, and the caption-rule problems.

    Digits inside ``$...$`` may only be sub- or superscripts; every other number
    is written in plain text, where it is extracted. The figure label and
    cross-references (``第 N 章``, ``图 N.k``) are not numbers of the figure.
    """

    problems: list[str] = []
    for math_span in CAPTION_MATH.finditer(caption):
        if re.search(r"[0-9]", MATH_SCRIPT.sub("", math_span.group("body"))):
            problems.append(
                f"digits in caption math {math_span.group(0)!r}: write numbers in plain text"
            )
    text = CROSS_REFERENCE.sub("", CAPTION_MATH.sub("", CAPTION_PREFIX.sub("", caption)))
    return NUMBER_LITERAL.findall(text), problems


def literal_value(literal: str) -> float:
    value = float(literal.replace(MINUS, "-").rstrip("%").rstrip())
    return value / 100 if literal.endswith("%") else value


def literal_tolerance(literal: str) -> float:
    """Half a unit in the last printed digit: the honest-rounding tolerance of a literal."""

    base, _, exponent = literal.replace(MINUS, "-").lstrip("+-").rstrip("%").rstrip().partition("e")
    tolerance = 0.5 * 10.0 ** (int(exponent or 0) - len(base.partition(".")[2]))
    return tolerance / 100 if literal.endswith("%") else tolerance


class FigureNumber(NamedTuple):
    """How a literal printed in a Part II caption is recomputed from the lab's payload.

    ``kind`` names a payload field (contracts, "Payload JSON") or a context value
    and ``arg`` selects inside it (a level, a series id, ``(series id, frame)``, a
    parameter id, or named metric field). A bound kind (``*_below``)
    states an upper bound that every bounded value must respect.
    """

    kind: str
    arg: str | int | tuple[str, int | str] | None = None


#: These labels remain visible in the compact time pill and the selected-level label.
CONTEXT_KINDS = frozenset({"time", "frame", "level"})
#: Besides the named headline chips, the specified views print these quantities.
DRAWN_KINDS: dict[str, frozenset[str]] = {
    "levels": frozenset({"count", "bound_count"}),
    "state": frozenset(),
    "convergence": frozenset({"ladder_dx", "order", "point_order", "point_error"}),
    "budget": frozenset({"budget_sum"}),
    "density": frozenset({"first_edge_frame", "edge_time"}),
    "observable": frozenset({"transmission_rule"}),
    "diagnostics": frozenset({"diagnostic_thresholds"}),
}
BOUND_KINDS = frozenset({"diagnostics_below", "conservation_below", "deviation_below"})

# Each headline names the metric/series ID and its value or reference field.
# The two transmission plot rules print a fifth decimal that the chips omit.
PART_II_FIGURE_NUMBERS: dict[tuple[str, str], FigureNumber] = {
    ("12.1", "8"): FigureNumber("count"),
    ("12.1", "1.2336"): FigureNumber("headline", "energy"),
    ("12.2", "30.78"): FigureNumber("headline", "energy"),
    ("12.2", "60.45"): FigureNumber("headline", ("energy", "reference")),
    ("12.3", "0.03125"): FigureNumber("ladder_dx", 0),
    ("12.3", "0.015625"): FigureNumber("ladder_dx", 1),
    ("12.3", "0.0078125"): FigureNumber("ladder_dx", 2),
    ("12.3", "2.00"): FigureNumber("order"),
    ("13.1", "12"): FigureNumber("count"),
    ("13.1", "0.5"): FigureNumber("headline", ("energy", "reference")),
    ("13.2", "15.73 %"): FigureNumber("headline", "forbidden_probability"),
    ("13.3", "5"): FigureNumber("level"),
    ("13.3", "5.5"): FigureNumber("headline", ("energy", "reference")),
    ("13.3", "6.47"): FigureNumber("headline", "energy"),
    ("13.4", "11"): FigureNumber("level"),
    ("13.4", "2.00"): FigureNumber("order"),
    ("13.4", f"{MINUS}0.0033"): FigureNumber("headline", "actual_error"),
    ("13.5", "3"): FigureNumber("level"),
    ("13.5", f"{MINUS}0.166"): FigureNumber("headline", "grid_estimate"),
    ("13.5", "+0.164"): FigureNumber("headline", "box_estimate"),
    ("13.5", f"{MINUS}0.0012"): FigureNumber("headline", "actual_error"),
    ("13.5", f"{MINUS}0.0025"): FigureNumber("budget_sum"),
    ("14.1", "3"): FigureNumber("bound_count"),
    ("14.1", f"{MINUS}3.0543"): FigureNumber("headline", "energy"),
    ("14.1", "20.0 %"): FigureNumber("headline", "forbidden_probability"),
    ("14.2", f"{MINUS}0.2269"): FigureNumber("headline", "energy"),
    ("14.2", "32.6 %"): FigureNumber("headline", "forbidden_probability"),
    ("14.2", "1.48"): FigureNumber("headline", "decay_length"),
    ("14.3", "5"): FigureNumber("bound_count"),
    ("14.3", f"{MINUS}0.0274"): FigureNumber("headline", ("energy", "reference")),
    ("14.3", f"{MINUS}0.0237"): FigureNumber("headline", "energy"),
    ("14.4", "2.00"): FigureNumber("order"),
    ("14.4", "1.00"): FigureNumber("point_order"),
    ("14.4", "0.005"): FigureNumber("ladder_dx", 0),
    ("14.4", "0.0033"): FigureNumber("point_error"),
    ("15.1", "0.3603"): FigureNumber("headline", "mean_x_amplitude"),
    ("15.1", "1.698"): FigureNumber("headline", "beat_period"),
    ("15.2", "12"): FigureNumber("time"),
    ("15.2", "13.958"): FigureNumber("headline", "mean_x"),
    ("15.2", "14"): FigureNumber("headline", ("mean_x", "reference")),
    ("15.3", "1e-10"): FigureNumber("diagnostic_thresholds"),
    ("15.3", "3.9e-10"): FigureNumber("headline", "edge_probability_max"),
    ("15.4", "8"): FigureNumber("time"),
    ("15.4", "18.66"): FigureNumber("headline", "mean_x"),
    ("15.4", "22"): FigureNumber("headline", ("mean_x", "reference")),
    ("15.5", "0.0067"): FigureNumber("headline", "mean_x_max_deviation"),
    ("16.1", f"{MINUS}7.5396"): FigureNumber("headline", "energy"),
    ("16.1", "0.3349"): FigureNumber("headline", "delta_e"),
    ("16.2", "9.33"): FigureNumber("time"),
    ("16.2", "28"): FigureNumber("frame"),
    ("16.2", "99.3 %"): FigureNumber("headline", "p_right"),
    ("16.3", "40"): FigureNumber("time", 120),
    ("16.3", "18.76"): FigureNumber("headline", "tunnelling_period"),
    ("16.4", "40"): FigureNumber("time"),
    ("16.4", "1.75 %"): FigureNumber("headline", "p_right"),
    ("17.1", "55"): FigureNumber("time"),
    ("17.1", "42.0 %"): FigureNumber("headline", "p_right"),
    ("17.1", "58.0 %"): FigureNumber("headline", "p_left"),
    ("17.2", "0.0760"): FigureNumber("headline", "p_right_final"),
    ("17.2", "0.07597"): FigureNumber("transmission_rule", "transmission_mean"),
    ("17.2", "0.07065"): FigureNumber("transmission_rule", "transmission_plane_wave"),
    ("17.3", "11.1 %"): FigureNumber("headline", "p_left"),
    ("17.4", "27.5"): FigureNumber("time"),
    ("18.1", "0.4996"): FigureNumber("headline", "energy"),
    ("18.1", "0.5"): FigureNumber("headline", ("energy", "reference")),
    ("18.1", "0.1589"): FigureNumber("headline", "current"),
    ("18.1", "0.1592"): FigureNumber("headline", ("current", "reference")),
    ("18.2", "82"): FigureNumber("first_edge_frame"),
    ("18.2", "8.2"): FigureNumber("edge_time"),
    ("18.2", "12"): FigureNumber("time"),
    ("18.3", "12"): FigureNumber("time"),
    ("18.3", "38.000"): FigureNumber("headline", "mean_x"),
    ("18.4", "0.4151"): FigureNumber("headline", "mean_x_max_deviation"),
    ("18.4", "2.8883"): FigureNumber("headline", "mean_x_final"),
    ("18.5", "2.5e-3"): FigureNumber("headline", "energy_drift_max"),
}

#: (page, literal as printed in the body text) -> (the static deep link whose payload
#: computes it, how). Pins the quantitative claims a Part II chapter makes in prose.
PART_II_PROSE_NUMBERS: dict[tuple[str, str], tuple[str, FigureNumber]] = {
    ("12-grid-infinite-well.md", "16.000000"): (
        "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=3&view=levels",
        FigureNumber("energy", 3),
    ),
    ("12-grid-infinite-well.md", f"{MINUS}8.03e-4"): (
        "mode=lab1d&exp=infinite-well&width=2&dx=0.0625&level=0&view=levels",
        FigureNumber("relative_error", 0),
    ),
    ("12-grid-infinite-well.md", f"{MINUS}2.01e-4"): (
        "mode=lab1d&exp=infinite-well&width=2&dx=0.03125&level=0&view=levels",
        FigureNumber("relative_error", 0),
    ),
    ("12-grid-infinite-well.md", "127"): (
        CHAPTERS["12-grid-infinite-well.md"].figures[0],
        FigureNumber("points"),
    ),
    ("12-grid-infinite-well.md", "4.9338"): (
        CHAPTERS["12-grid-infinite-well.md"].figures[0],
        FigureNumber("energy", 1),
    ),
    ("12-grid-infinite-well.md", "1.6"): (
        CHAPTERS["12-grid-infinite-well.md"].figures[1],
        FigureNumber("level_metric", "half_wave_points"),
    ),
    ("13-harmonic-oscillator.md", "1"): (
        CHAPTERS["13-harmonic-oscillator.md"].figures[1],
        FigureNumber("turning", 0),
    ),
    ("13-harmonic-oscillator.md", "0.1573"): (
        CHAPTERS["13-harmonic-oscillator.md"].figures[1],
        FigureNumber("headline", ("forbidden_probability", "reference")),
    ),
    ("13-harmonic-oscillator.md", "0.0004"): (
        CHAPTERS["13-harmonic-oscillator.md"].figures[2],
        FigureNumber("actual_error", 0),
    ),
    ("14-finite-well.md", "+1.6e-5"): (
        "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence",
        FigureNumber("grid_estimate", 0),
    ),
    ("14-finite-well.md", "+2.4e-5"): (
        "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence",
        FigureNumber("grid_estimate", 1),
    ),
    ("14-finite-well.md", f"{MINUS}6.7e-5"): (
        "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence",
        FigureNumber("grid_estimate", 2),
    ),
    ("14-finite-well.md", f"{MINUS}0.0277"): (
        "mode=lab1d&exp=finite-well&depth=20&halfwidth=1&box=32&dx=0.005&level=4&view=levels",
        FigureNumber("energy", 4),
    ),
    ("14-finite-well.md", f"{MINUS}0.0003"): (
        "mode=lab1d&exp=finite-well&depth=20&halfwidth=1&box=32&dx=0.005&level=4&view=levels",
        FigureNumber("actual_error", 4),
    ),
    ("14-finite-well.md", f"{MINUS}9.1802"): (
        CHAPTERS["14-finite-well.md"].figures[0],
        FigureNumber("energy", 0),
    ),
    ("14-finite-well.md", f"{MINUS}6.7790"): (
        CHAPTERS["14-finite-well.md"].figures[0],
        FigureNumber("energy", 1),
    ),
    ("14-finite-well.md", "1.6 %"): (
        CHAPTERS["14-finite-well.md"].figures[0],
        FigureNumber("forbidden_probability", 0),
    ),
    ("14-finite-well.md", "6.9 %"): (
        CHAPTERS["14-finite-well.md"].figures[0],
        FigureNumber("forbidden_probability", 1),
    ),
    ("14-finite-well.md", f"{MINUS}0.226876"): (
        CHAPTERS["14-finite-well.md"].figures[1],
        FigureNumber("energy", 0),
    ),
    ("14-finite-well.md", "0.32639"): (
        CHAPTERS["14-finite-well.md"].figures[1],
        FigureNumber("forbidden_probability", 0),
    ),
    ("14-finite-well.md", f"{MINUS}0.226852"): (
        "mode=lab1d&exp=finite-well&depth=0.5&halfwidth=1&box=8&dx=0.005&level=0&view=state",
        FigureNumber("energy", 0),
    ),
    ("14-finite-well.md", "0.32609"): (
        "mode=lab1d&exp=finite-well&depth=0.5&halfwidth=1&box=8&dx=0.005&level=0&view=state",
        FigureNumber("forbidden_probability", 0),
    ),
    ("14-finite-well.md", "4.27"): (
        CHAPTERS["14-finite-well.md"].figures[2],
        FigureNumber("headline", ("decay_length", "reference")),
    ),
    ("15-wave-packets.md", f"{MINUS}0.3603"): (
        "mode=lab1d&exp=well-superposition&states=1-2&view=observable",
        FigureNumber("series", ("mean_x", 0)),
    ),
    ("15-wave-packets.md", "13.336"): (
        "mode=lab1d&exp=free-packet&k=2&dx=0.2&frame=120&view=density",
        FigureNumber("series", ("mean_x", 120)),
    ),
    ("15-wave-packets.md", "13.833"): (
        "mode=lab1d&exp=free-packet&k=2&dx=0.1&frame=120&view=density",
        FigureNumber("series", ("mean_x", 120)),
    ),
    ("15-wave-packets.md", "3.593"): (
        "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=density",
        FigureNumber("series", ("sigma_x", 120)),
    ),
    ("15-wave-packets.md#dispersion", "1e-11"): (
        "mode=lab1d&exp=free-packet&k=4&dx=0.2&view=diagnostics",
        FigureNumber("conservation_below"),
    ),
    ("15-wave-packets.md", "0.360253"): (
        CHAPTERS["15-wave-packets.md"].figures[0],
        FigureNumber("run_metric", ("mean_x_amplitude", "reference")),
    ),
    ("15-wave-packets.md", "0.360252"): (
        CHAPTERS["15-wave-packets.md"].figures[0],
        FigureNumber("run_metric", "mean_x_amplitude"),
    ),
    ("15-wave-packets.md", f"{MINUS}10"): (
        CHAPTERS["15-wave-packets.md"].figures[1],
        FigureNumber("series", ("mean_x", 0)),
    ),
    ("15-wave-packets.md", "3.606"): (
        CHAPTERS["15-wave-packets.md"].figures[1],
        FigureNumber("series_reference", ("sigma_x", 120)),
    ),
    ("15-wave-packets.md#diagnostics", "1e-11"): (
        CHAPTERS["15-wave-packets.md"].figures[2],
        FigureNumber("diagnostics_below"),
    ),
    ("15-wave-packets.md", "0.8"): (
        CHAPTERS["15-wave-packets.md"].figures[3],
        FigureNumber("k_dx"),
    ),
    ("15-wave-packets.md", "3.34"): (
        CHAPTERS["15-wave-packets.md"].figures[3],
        FigureNumber("series_lag", "mean_x"),
    ),
    ("15-wave-packets.md", "3.59"): (
        CHAPTERS["15-wave-packets.md"].figures[3],
        FigureNumber("group_velocity"),
    ),
    ("16-double-well.md", "0.334939"): (
        "mode=lab1d&exp=double-well&depth=10&sep=0.5&level=0&view=levels",
        FigureNumber("gap", 0),
    ),
    ("16-double-well.md", "0.047107"): (
        "mode=lab1d&exp=double-well&depth=10&sep=1&level=0&view=levels",
        FigureNumber("gap", 0),
    ),
    ("16-double-well.md", "0.006617"): (
        "mode=lab1d&exp=double-well&depth=10&sep=1.5&level=0&view=levels",
        FigureNumber("gap", 0),
    ),
    ("16-double-well.md", "0.1676"): (
        "mode=lab1d&exp=double-well-tunnelling&sep=0.5&frame=120&view=density",
        FigureNumber("series", ("p_right", 120)),
    ),
    ("16-double-well.md", "1.2e-6"): (
        "mode=lab1d&exp=double-well-tunnelling&sep=0.5&view=observable",
        FigureNumber("series_deviation", "p_right"),
    ),
    ("16-double-well.md", f"{MINUS}7.8745"): (
        CHAPTERS["16-double-well.md"].figures[0],
        FigureNumber("energy", 0),
    ),
    ("16-double-well.md", "0.334929"): (
        CHAPTERS["16-double-well.md"].figures[0],
        FigureNumber("run_metric", ("delta_e", "reference")),
    ),
    ("16-double-well.md", "0.7 %"): (
        CHAPTERS["16-double-well.md"].figures[1],
        FigureNumber("series", ("p_right", 0)),
    ),
    ("16-double-well.md", "1e-5"): (
        CHAPTERS["16-double-well.md"].figures[2],
        FigureNumber("deviation_below", "p_right"),
    ),
    ("16-double-well.md", "0.0471037"): (
        "mode=lab1d&exp=double-well&depth=10&sep=1&level=0&view=levels",
        FigureNumber("run_metric", ("delta_e", "reference")),
    ),
    ("16-double-well.md", "0.0066167"): (
        "mode=lab1d&exp=double-well&depth=10&sep=1.5&level=0&view=levels",
        FigureNumber("run_metric", ("delta_e", "reference")),
    ),
    ("17-barrier-scattering.md", "0.665"): (
        "mode=lab1d&exp=barrier&height=1&energy=1&width=1&frame=120&view=density",
        FigureNumber("series", ("p_right", 120)),
    ),
    ("17-barrier-scattering.md", "0.41976"): (
        CHAPTERS["17-barrier-scattering.md"].figures[0],
        FigureNumber("run_metric", "transmission_mean"),
    ),
    ("17-barrier-scattering.md", "0.41997"): (
        CHAPTERS["17-barrier-scattering.md"].figures[0],
        FigureNumber("run_metric", "transmission_plane_wave"),
    ),
    ("17-barrier-scattering.md", "0.8913"): (
        CHAPTERS["17-barrier-scattering.md"].figures[2],
        FigureNumber("run_metric", "transmission_plane_wave"),
    ),
    ("17-barrier-scattering.md", "3.14"): (
        CHAPTERS["17-barrier-scattering.md"].figures[3],
        FigureNumber("fringe_spacing"),
    ),
    ("18-periodic-split-operator.md", "1e-13"): (
        "mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=1&view=diagnostics",
        FigureNumber("conservation_below"),
    ),
    ("18-periodic-split-operator.md", "2.5e-5"): (
        "mode=lab1d&exp=coherent-state&x0=3&scheme=split-operator&substeps=10&view=diagnostics",
        FigureNumber("series_max", "energy_drift"),
    ),
    ("18-periodic-split-operator.md", "0.015"): (
        "mode=lab1d&exp=coherent-state&x0=3&scheme=split-operator&substeps=1&view=observable",
        FigureNumber("series_deviation", "mean_x"),
    ),
    ("18-periodic-split-operator.md", "0.08 %"): (
        "mode=lab1d&exp=ring&basis=complex&level=1&view=levels",
        FigureNumber("energy_deficit"),
    ),
    ("18-periodic-split-operator.md", f"{MINUS}0.161 %"): (
        "mode=lab1d&exp=ring&basis=complex&level=1&view=levels",
        FigureNumber("current_relative_error"),
    ),
    ("18-periodic-split-operator.md", "0.32 %"): (
        "mode=lab1d&exp=ring&basis=complex&level=3&view=levels",
        FigureNumber("energy_deficit"),
    ),
    ("18-periodic-split-operator.md", f"{MINUS}0.641 %"): (
        "mode=lab1d&exp=ring&basis=complex&level=3&view=levels",
        FigureNumber("current_relative_error"),
    ),
    ("18-periodic-split-operator.md", "0.72 %"): (
        "mode=lab1d&exp=ring&basis=complex&level=5&view=levels",
        FigureNumber("energy_deficit"),
    ),
    ("18-periodic-split-operator.md", f"{MINUS}1.439 %"): (
        "mode=lab1d&exp=ring&basis=complex&level=5&view=levels",
        FigureNumber("current_relative_error"),
    ),
}


def _series(payload: dict[str, Any], series_id: str) -> dict[str, Any]:
    matches = [series for series in payload["series"] if series["id"] == series_id]
    assert len(matches) == 1, f"series {series_id!r} in {[s['id'] for s in payload['series']]}"
    return matches[0]


def _named_metric(metrics: list[dict[str, Any]], metric_id: str) -> dict[str, Any]:
    return next(metric for metric in metrics if metric["id"] == metric_id)


def _headline_value(
    payload: dict[str, Any], state: dict[str, str], metric_id: str, field: str
) -> float:
    """Resolve exactly one field with the same level/run/frame precedence as the stage."""
    assert metric_id in payload["headline_metric_ids"][state["view"]], (state, metric_id)
    assert field in {"value", "reference"}
    level = int(state.get("level", "0"))
    level_metrics = payload["levels"][level]["metrics"] if "levels" in payload else []
    for metric in [*level_metrics, *payload["metrics"]]:
        if metric["id"] == metric_id:
            return float(metric[field])
    series = _series(payload, metric_id)
    frame = int(state.get("frame", "0"))
    return float(series["values" if field == "value" else "reference_values"][frame])


def figure_number_values(
    entry: FigureNumber, payload: dict[str, Any], state: dict[str, str], literal: str
) -> list[float]:
    """The payload value(s) a registered literal stands for (bounds: every bounded value)."""

    kind, arg = entry.kind, entry.arg
    level = int(state.get("level", "0"))
    frame = int(state.get("frame", "0"))
    levels = payload.get("levels") or []
    convergence = payload.get("convergence") or {}
    at = level if arg is None else arg
    if kind == "k_dx":
        return [float(state["k"]) * float(state["dx"])]
    if kind == "group_velocity":
        return [math.sin(float(state["k"]) * float(state["dx"])) / float(state["dx"])]
    if kind in {"energy_deficit", "current_relative_error"}:
        metric_id = "energy" if kind == "energy_deficit" else "current"
        metric = _named_metric(levels[int(at)]["metrics"], metric_id)
        error = (metric["value"] - metric["reference"]) / metric["reference"]
        return [-error if kind == "energy_deficit" else error]
    if kind == "fringe_spacing":
        return [math.pi / math.sqrt(2 * float(state["energy"]))]
    if kind == "points":
        return [float(payload["metadata"]["points"])]
    if kind == "level_metric":
        return [float(_named_metric(levels[level]["metrics"], str(arg))["value"])]
    if kind == "level":
        return [float(level)]
    if kind == "frame":
        return [float(frame if arg is None else arg)]
    if kind == "time":
        return [float(payload["times_au"][frame if arg is None else int(arg)])]
    if kind == "ladder_dx":
        return [float(convergence["dx_bohr"][int(at)])]
    if kind == "count":
        return [float(len(levels))]
    if kind == "bound_count":
        return [float(sum(item["classification"] == "bound" for item in levels))]
    if kind == "energy":
        return [float(levels[int(at)]["energy_hartree"])]
    if kind == "gap":
        return [float(levels[int(at) + 1]["energy_hartree"] - levels[int(at)]["energy_hartree"])]
    if kind in ("actual_error", "relative_error"):
        k = int(at)
        reference = convergence["reference_hartree"][k]
        error = levels[k]["energy_hartree"] - reference
        return [float(error if kind == "actual_error" else error / reference)]
    if kind == "grid_estimate":
        return [float(convergence["grid_error_estimate_hartree"][int(at)])]
    if kind == "budget_sum":
        k = int(at)
        grid = convergence["grid_error_estimate_hartree"][k]
        return [float(grid + payload["box"]["box_error_estimate_hartree"][k])]
    if kind == "order":
        order = convergence["observed_order"][int(at)]
        return [] if order is None else [float(order)]
    if kind == "point_order":
        return [float(convergence["point_sampling"]["observed_order"][int(at)])]
    if kind == "point_error":
        k = int(at)
        point = convergence["point_sampling"]["energies_hartree"][0][k]
        return [float(point - convergence["reference_hartree"][k])]
    if kind == "turning":
        return [float(levels[int(at)]["turning_points_bohr"][-1])]
    if kind == "forbidden_probability":
        return [float(_named_metric(levels[int(at)]["metrics"], kind)["value"])]
    if kind in {"headline", "run_metric"}:
        metric_id, field = arg if isinstance(arg, tuple) else (str(arg), "value")
        if kind == "headline":
            return [_headline_value(payload, state, metric_id, str(field))]
        return [float(_named_metric(payload["metrics"], metric_id)[field])]
    if kind == "transmission_rule":
        metrics = payload["metrics"]
        final = _named_metric(metrics, "p_right_final")
        mean = _named_metric(metrics, "transmission_mean")
        plane = _named_metric(metrics, "transmission_plane_wave")
        if arg == "transmission_mean":
            assert final["reference_kind"] == "动量平均透射率"
            return [final["reference"], mean["value"]]
        assert arg == "transmission_plane_wave"
        return [mean["reference"], plane["value"]]
    if kind in ("series", "series_reference"):
        series_id, series_frame = arg if isinstance(arg, tuple) else (str(arg), frame)
        field = "values" if kind == "series" else "reference_values"
        return [float(_series(payload, series_id)[field][series_frame])]
    if kind == "series_max":
        return [max(abs(float(v)) for v in _series(payload, str(arg))["values"])]
    if kind == "diagnostic_thresholds":
        return [
            float(_series(payload, name)["threshold"])
            for name in ("norm_error", "energy_drift", "continuity_residual")
        ]
    if kind in ("series_deviation", "deviation_below", "series_lag"):
        series = _series(payload, str(arg))
        gaps = [
            float(r - v) for v, r in zip(series["values"], series["reference_values"], strict=True)
        ]
        return [gaps[frame]] if kind == "series_lag" else [max(abs(g) for g in gaps)]
    if kind == "edge_time":
        return [float(payload["times_au"][payload["first_edge_frame"]])]
    if kind == "first_edge_frame":
        return [float(payload["first_edge_frame"])]
    if kind in ("diagnostics_below", "conservation_below"):
        names = ("norm_error", "energy_drift", "continuity_residual")
        return [
            max(abs(float(v)) for v in _series(payload, name)["values"])
            for name in names[: 3 if kind == "diagnostics_below" else 2]
        ]
    raise AssertionError(f"unknown figure-number kind {kind!r}")


def figure_number_problems(
    label: str, deep_link: str, literal: str, entry: FigureNumber, route_payload: RoutePayload
) -> list[str]:
    """Why a registered caption literal does not match what the lab computes."""

    state = link_state(deep_link)
    problems: list[str] = []
    if entry.kind not in CONTEXT_KINDS | {"headline"} | DRAWN_KINDS[state["view"]]:
        problems.append(
            f"图 {label} {literal}: {entry.kind!r} is not drawn in the {state['view']!r} view"
        )
    values = figure_number_values(entry, route_payload(deep_link), state, literal)
    if not number_matches(entry, values, literal):
        problems.append(f"图 {label} {literal}: the lab computes {values}")
    return problems


def link_state(deep_link: str) -> dict[str, str]:
    return {
        key: unquote(value) for key, _, value in (p.partition("=") for p in deep_link.split("&"))
    }


def number_matches(entry: FigureNumber, values: list[float], literal: str) -> bool:
    """Every named value satisfies the printed bound or rounds to the literal."""

    target = literal_value(literal)
    if entry.kind in BOUND_KINDS:
        return bool(values) and max(values) <= target
    return bool(values) and all(
        abs(value - target) <= literal_tolerance(literal) for value in values
    )


def part_ii_figures() -> list[tuple[str, str, str]]:
    """(label, deep link, caption) of every figure on a Part II page (chapters 12-18)."""

    found = []
    for name in CHAPTERS:
        number = _chapter_number(name)
        if number is None or not (12 <= number <= 18):
            continue
        for index, (attrs, caption) in enumerate(
            figures_in((TEXTBOOK / name).read_text(encoding="utf-8")), 1
        ):
            found.append((f"{number}.{index}", attrs.get("data-lab") or "", caption))
    return found


def test_every_part_iii_figure_resolves_against_live_api() -> None:
    """Every Part III figure (chapters 19-24) must hit HTTP 200 on the live radial/2D routes."""

    with TestClient(create_app(mount_frontend=False)) as client:
        checked = 0
        for name in CHAPTERS:
            number = _chapter_number(name)
            if number is None or number < 19:
                continue
            for attrs, _ in figures_in((TEXTBOOK / name).read_text(encoding="utf-8")):
                link = attrs.get("data-lab") or ""
                state = link_state(link)
                mode = state["mode"]
                params = {k: v for k, v in state.items() if k != "mode"}
                if mode == "radial":
                    resp = client.get("/api/radial/stationary", params=params)
                    assert resp.status_code == 200, (name, link, resp.text)
                else:
                    assert mode == "lab2d", (name, link)
                    spec = two_d_catalog.experiment(state["exp"])
                    meta_route = (
                        "/api/two-d/stationary"
                        if spec.kind == "stationary"
                        else "/api/two-d/evolution"
                    )
                    resp = client.get(meta_route, params=params)
                    assert resp.status_code == 200, (name, link, resp.text)
                    field_resp = client.get("/api/two-d/field", params=params)
                    assert field_resp.status_code == 200, (name, link, field_resp.text)
                    assert field_resp.headers["x-quviz-format"] == "QV2D/1"
                checked += 1
        assert checked == 14


def figure_numbers_report(label: str) -> str:
    """Every number a Part II caption prints next to what the lab computes (for authors and reviewers).

    uv run --locked --no-sync python -B -c "import sys; sys.path.insert(0, 'tests');
    from test_textbook import figure_numbers_report as r; print(r('17.2'))"
    """

    with TestClient(create_app(mount_frontend=False)) as client:
        return _figure_report(label, _route_reader(client))


def _figure_report(label: str, route_payload: RoutePayload) -> str:
    rows: list[str] = []
    for figure_label, deep_link, caption in part_ii_figures():
        if figure_label != label:
            continue
        rows.append(f"图 {label}: {deep_link}")
        for literal in dict.fromkeys(caption_literals(caption)[0]):
            entry = PART_II_FIGURE_NUMBERS.get((label, literal))
            if entry is None:
                rows.append(f"  {literal}: NOT REGISTERED")
                continue
            values = figure_number_values(
                entry, route_payload(deep_link), link_state(deep_link), literal
            )
            verdict = "ok" if number_matches(entry, values, literal) else "MISMATCH"
            rows.append(f"  {literal}: {entry.kind} {entry.arg!r} -> {values} {verdict}")
    return "\n".join(rows) or f"no Part II figure {label}"


PENDING_REVIEW = "【待复核】"


def test_lab1d_validator_accepts_catalogue_figures_and_rejects_the_rest() -> None:
    valid = (
        "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=6&view=state&ov=ref",
        "mode=lab1d&exp=harmonic-oscillator&omega=1&box=3&dx=0.4&level=3&view=budget",
        "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence&ov=point",
        "mode=lab1d&exp=ring&basis=complex&level=1&view=levels",
        "mode=lab1d&exp=well-superposition&states=1-2&view=observable",
        "mode=lab1d&exp=free-packet&k=4&dx=0.2&frame=80&view=density&ov=ref,mean",
        "mode=lab1d&exp=free-packet&k=4&dx=0.2&frame=80&view=density&ov=ref%2Cmean",
        "mode=lab1d&exp=coherent-state&x0=3&scheme=split-operator&substeps=1&view=diagnostics",
        "mode=lab1d&exp=double-well-tunnelling&sep=0.5&frame=28&view=density&ov=mean",
    )
    for deep_link in valid:
        assert lab1d_deep_link_problems(deep_link) == [], deep_link
        assert deep_link_problems(deep_link) == [], deep_link
    invalid = (
        "mode=lab1d&exp=box&width=2&dx=0.25&level=0&view=levels",
        "mode=lab1d&exp=infinite-well&dx=0.25&width=2&level=0&view=levels",
        "mode=lab1d&exp=infinite-well&dx=0.25&level=0&view=levels",
        "mode=lab1d&exp=infinite-well&width=2&dx=0.3&level=0&view=levels",
        "mode=lab1d&exp=infinite-well&width=2.0&dx=0.25&level=0&view=levels",
        "mode=lab1d&exp=infinite-well&width=2&dx=0.25&view=levels",
        "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=0&view=budget",
        "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=0&view=levels&ov=turning",
        "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=0&view=levels&ov=turning,ref",
        "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=-1&view=levels",
        "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=0&view=density",
        "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=121&view=density",
        "mode=lab1d&exp=free-packet&k=2&dx=0.05&level=0&view=density",
        "mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&view=density&ov=ref",
        "embed=1&mode=lab1d&exp=ring&basis=real&level=0&view=levels",
        "mode=lab1d&exp=ring&basis=real&level=0&view=levels&z=1",
    )
    invalid += (
        "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=7&view=levels",
        "mode=lab1d&exp=finite-well&depth=0.5&halfwidth=1&box=8&dx=0.005&level=4&view=levels",
    )
    for deep_link in invalid:
        assert lab1d_deep_link_problems(deep_link), deep_link
        assert deep_link_problems(deep_link), deep_link


def test_no_textbook_page_keeps_a_pending_review_marker() -> None:
    marked = [
        p.name
        for p in sorted((ROOT / "docs").rglob("*.md"))
        if PENDING_REVIEW in p.read_text(encoding="utf-8")
    ]
    assert marked == [], (
        f"resolve every {PENDING_REVIEW} from the builders before publishing: {marked}"
    )


def test_caption_literals_skip_the_label_math_scripts_and_cross_references() -> None:
    caption = (
        f"**图 13.4** 盒半宽 3 bohr, $\\Delta x^2$ 与 $E_{{12}}$: 网格 {MINUS}0.166 Ha, 盒子 +0.164 Ha, "
        f"实际 {MINUS}0.0012 Ha, 残差 2.5e-3, 禁区 15.73 % 与 1.6% (第 9 章, 图 9.2)."
    )
    literals, problems = caption_literals(caption)
    expected = ["3", f"{MINUS}0.166", "+0.164", f"{MINUS}0.0012", "2.5e-3", "15.73 %", "1.6%"]
    assert literals == expected
    assert problems == []
    assert caption_literals("**图 12.1** $2\\pi$ 与 $E_1$")[1] != []
    values = [literal_value(x) for x in (f"{MINUS}0.166", "15.73 %", "1.6%", "2.5e-3")]
    assert values == pytest.approx([-0.166, 0.1573, 0.016, 0.0025])
    tolerances = [literal_tolerance(x) for x in (f"{MINUS}0.166", "42.0 %", "3.9e-10", "12")]
    assert tolerances == pytest.approx([5e-4, 5e-4, 5e-12, 0.5])


def test_figure_numbers_read_the_named_headline_field(route_payload: RoutePayload) -> None:
    # Both numbers appear on the same chip. A swap in either caption must fail,
    # even though a search of all visible values would find the printed number.
    for page, index, metric, computed, reference in (
        ("12-grid-infinite-well.md", 1, "energy", "30.78", "60.45"),
        ("15-wave-packets.md", 3, "mean_x", "18.66", "22"),
    ):
        link = CHAPTERS[page].figures[index]
        state = link_state(link)
        payload = route_payload(link)
        for field, expected, swapped in (
            ("value", computed, reference),
            ("reference", reference, computed),
        ):
            entry = FigureNumber("headline", (metric, field))
            values = figure_number_values(entry, payload, state, expected)
            assert number_matches(entry, values, expected)
            assert not number_matches(entry, values, swapped)


def test_every_part_ii_caption_number_is_registered_and_matches_the_lab(
    route_payload: RoutePayload,
) -> None:
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    for label, deep_link, caption in part_ii_figures():
        literals, caption_problems = caption_literals(caption)
        problems += [f"图 {label}: {problem}" for problem in caption_problems]
        for literal in dict.fromkeys(literals):
            seen.add((label, literal))
            entry = PART_II_FIGURE_NUMBERS.get((label, literal))
            if entry is None:
                problems.append(f"图 {label}: {literal!r} is printed but not registered")
            else:
                problems += figure_number_problems(label, deep_link, literal, entry, route_payload)
    stale = sorted(set(PART_II_FIGURE_NUMBERS) - seen)
    assert problems == [] and stale == [], "\n".join([*problems, f"not printed any more: {stale}"])


def test_every_part_ii_stationary_figure_selects_an_exported_level(
    route_payload: RoutePayload,
) -> None:
    problems = []
    for label, deep_link, _ in part_ii_figures():
        state = link_state(deep_link)
        if LAB1D_EXPERIMENTS[state["exp"]].kind == "stationary":
            count = len(route_payload(deep_link)["levels"])
            if int(state["level"]) >= count:
                problems.append(
                    f"图 {label}: level={state['level']} but the payload has {count} levels"
                )
    assert problems == [], "\n".join(problems)


def test_part_ii_prose_numbers_match_the_lab(route_payload: RoutePayload) -> None:
    problems: list[str] = []
    for (location, literal), (deep_link, entry) in PART_II_PROSE_NUMBERS.items():
        page, _, anchor = location.partition("#")
        assert page in CHAPTERS, page
        assert lab1d_deep_link_problems(deep_link) == [], deep_link
        prose = FIGURE_BLOCK.sub("", (TEXTBOOK / page).read_text(encoding="utf-8"))
        if anchor:
            heading = f"{{#{anchor}}}"
            assert heading in prose, location
            prose = prose.split(heading, 1)[1].split("\n## ", 1)[0]
        if re.search(rf"(?<![0-9.]){re.escape(literal)}(?![0-9]|[.][0-9])", prose) is None:
            problems.append(f"{page}: {literal!r} is registered but not in the text")
            continue
        values = figure_number_values(
            entry, route_payload(deep_link), link_state(deep_link), literal
        )
        if not number_matches(entry, values, literal):
            problems.append(f"{page}: {literal} ({deep_link}): the lab computes {values}")
    assert problems == [], "\n".join(problems)


URL_STATE = ROOT / "web" / "src" / "state" / "urlState.ts"
CONTRACT_LAB1D_FIXED_KEYS = ("embed", "mode", "exp", "level", "frame", "view", "ov")


def ts_string_array(source: str, name: str) -> tuple[str, ...]:
    """Read a string array literal from a named TypeScript constant."""

    match = re.search(rf"\bconst\s+{re.escape(name)}\b[^=]*=\s*(\[[^\]]*\])", source)
    assert match is not None, f"urlState.ts declares no array constant {name}"
    keys = ast.literal_eval(match[1])
    assert all(isinstance(key, str) for key in keys), f"{name} must contain only string keys"
    return tuple(keys)


def lab1d_figure_link(
    fixed_keys: tuple[str, ...], experiment: Experiment, tail: dict[str, str]
) -> str:
    """Spell a figure link in the lab's order, inserting the catalogue parameters after exp."""

    params = static_combinations(experiment)[0]
    values = {"mode": "lab1d", "exp": experiment.id, **tail}
    pairs: list[tuple[str, str]] = []
    for key in fixed_keys:
        if key in values:
            pairs.append((key, values[key]))
        if key == "exp":
            pairs.extend((name, spell(value)) for name, value in params.items())
    return urlencode(pairs)


def lab1d_key_order_problems(fixed_keys: tuple[str, ...]) -> list[str]:
    """Check a stationary and an evolution link, including every adjacent key swap."""

    problems: list[str] = []
    for kind, selection in (("stationary", {"level": "0"}), ("evolution", {"frame": "60"})):
        experiment = next(item for item in EXPERIMENTS if item.kind == kind)
        tail = {**selection, "view": experiment.default_view, "ov": experiment.overlays[0]}
        link = lab1d_figure_link(fixed_keys, experiment, tail)
        refused = deep_link_problems(link)
        if refused:
            problems.append(f"validator rejects {link}: {refused}")
        if not deep_link_problems(f"embed=1&{link}"):
            problems.append(f"validator accepts embed on figure link {link}")
        pairs = link.split("&")
        for index in range(len(pairs) - 1):
            swapped = pairs.copy()
            swapped[index], swapped[index + 1] = pairs[index + 1], pairs[index]
            variant = "&".join(swapped)
            if not deep_link_problems(variant):
                problems.append(f"validator accepts keys out of order: {variant}")
    return problems


def test_textbook_deep_link_grammar_mirrors_url_state_ts() -> None:
    source = URL_STATE.read_text(encoding="utf-8")
    assert ts_string_array(source, "KEY_ORDER") == DEEP_LINK_KEY_ORDER
    fixed = ts_string_array(source, "LAB1D_FIXED_KEYS")
    assert fixed == CONTRACT_LAB1D_FIXED_KEYS
    assert fixed == (*LAB1D_LEADING_KEYS, *LAB1D_TRAILING_KEYS)
    assert lab1d_key_order_problems(fixed) == []


def test_the_1d_key_order_check_sees_a_drifted_lab_order() -> None:
    assert lab1d_key_order_problems(("embed", "mode", "exp", "level", "frame", "ov", "view"))
    assert lab1d_key_order_problems(("embed", "mode", "exp", "frame", "view", "level", "ov"))
