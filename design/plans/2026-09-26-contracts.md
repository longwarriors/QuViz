# Cross-part contracts — M2 one-dimensional TISE/TDSE lab + textbook Part II

Spec (authority): `design/specs/2026-09-26-m2-1d-lab-design.md` (v2). Every plan part MUST use exactly the names, paths,
shapes, spellings and commands below. A part that needs something not listed here defines it inside its own tasks and does
not rely on another part providing it. Where this file and the spec differ on an implementation detail, this file wins;
where they differ on intent, the spec wins and the difference is a defect to record in "Amendments" (which overrides
everything above it).

## Part ownership and execution order

| Part | Scope | Plan file |
|---|---|---|
| A | Python numerics: `quviz.solvers.{grid,potentials,eigen,propagate}`, `quviz.physics.one_dimensional`, their tests, `physics-api.md` + module-set test entries for these 5 modules, `quality-gates.md` 数值求解 flips | `design/plans/2026-09-26-part-a-numerics.md` |
| B | Python lab: `quviz.lab1d.{catalog,models,builders}`, `quviz.api.one_d`, OpenAPI chain, `api.md`, `scene-contract.md`, `test_api` 422 table (module column), static export (spec `/2` incl. the web spec parser + fixture + tests, `catalog-one-d.json`, slow route), visual-fixture registry for 1D, BD-1 | `design/plans/2026-09-26-part-b-lab-api.md` |
| C | Web presentation: pure components/helpers under `web/src/components/lab1d/` and `charts/` driven only by the view models below | `design/plans/2026-09-26-part-c-web-presentation.md` |
| E0 | Textbook drafting (round 1): `design/drafts/textbook/12-…md`…`18-…md` and the independent review kit `design/review-kit/m2/` | `design/plans/2026-09-26-part-e-textbook.md` (tasks E0.*) |
| D | Web wiring: types, requests, fetchers + runtime validation, adapter, stores, URL grammar, shell/workbench, static overlay + enumerator, embed, save-image wiring | `design/plans/2026-09-26-part-d-web-wiring.md` |
| E | Textbook integration (round 2): move drafts into `docs/textbook/`, nav, CHAPTERS + 1D validator + figure-number registry, Part I edits, `quviz-figure.js`, citations, independent physics review | `design/plans/2026-09-26-part-e-textbook.md` (tasks E1…) |
| F | Integration: merges, `GuideDialog`, full build, Pages e2e + fullstack + visual (1D baseline), ADR-0006, docs/ledgers, local final check | `design/plans/2026-09-26-part-f-integration.md` |

Execution:
- **Round 1** (parallel, separate worktrees from the same base on `feat/m2-1d-lab`):
  - Python lane: A then B sequentially in `../QuViz-wt-py` (branch `feat/m2-part-py`);
  - C in `../QuViz-wt-c` (`feat/m2-part-c`);
  - E0 in `../QuViz-wt-e` (`feat/m2-part-e`).
- Merge the Python lane and C into `feat/m2-1d-lab`.
- **Round 2**:
  - D in `../QuViz-wt-d` (`feat/m2-part-d`, from the merge);
  - E continues in `../QuViz-wt-e` after merging `feat/m2-1d-lab` into `feat/m2-part-e`.
- Merge D and E.
- **Round 3**: F in the main checkout.

B may assume A. D may assume A, B, C. E may assume A, B, and the grammar below (which D implements). F may assume all.

## Shared conventions

- Units: electron atomic units ħ = mₑ = 1. Field suffixes `_bohr`, `_hartree`, `_au`. ψ in bohr^-1/2. Unit strings: `"bohr"`,
  `"hartree"`, `"hbar/hartree"`, `"bohr^-1/2"`, `"bohr^-1"`.
- Experiment ids, in catalogue order: `infinite-well`, `harmonic-oscillator`, `finite-well`, `double-well`, `ring`,
  `well-superposition`, `free-packet`, `ring-packet`, `coherent-state`, `barrier`, `double-well-tunnelling`.
- Scheme ids `crank-nicolson`, `split-operator`. Boundary ids `dirichlet`, `periodic`. Wall kinds `physical`,
  `computational`, `periodic`.
- Evolution: exactly 121 frames, `times_au[f] = f * duration / 120`, f = 0…120.
- `level`:
  - Dirichlet experiments: 0-based energy order, equal to the node count;
  - `ring`: fixed order. Complex: m = 0, +1, −1, +2, −2, +3, −3. Real: 1, cos x, sin x, cos 2x, sin 2x, cos 3x, sin 3x.
- Numbers in request keys and hashes are spelled with JavaScript `String(value)`. Every static and live-lattice value is a
  plain decimal. Python parses with `float()`.
- Payloads are deterministic: the same request built twice gives identical bytes. There are no timing fields.

## A produces (Python numerics) — consumed by B and E

```python
# quviz/solvers/grid.py   (dx/coordinates/laplacian semantics unchanged)
class DirichletGrid1D:  # frozen dataclass(slots); validation: finite floats, x_max > x_min, points int (not bool) >= 3
    x_min: float; x_max: float; points: int
    dx: float; coordinates: FloatArray; nodes: FloatArray  # nodes = all points+2 incl. both boundaries
    weights: FloatArray                                    # np.full(points, dx)
    def laplacian(self) -> csr_matrix
    def inner_product(self, f, g) -> complex               # dx * sum(conj(f) * g); shapes (points,)
    def norm(self, f) -> float
    def is_node(self, x: float) -> bool                    # |x - nearest node| <= 1e-9 * dx, boundary nodes included
    @classmethod
    def from_spacing(cls, x_min, x_max, dx) -> "DirichletGrid1D"   # M = round(L/dx); ValueError("网格间距不能整除计算盒：…") unless |M dx - L| <= 1e-9 L; points = M - 1 >= 3
class PeriodicGrid1D:   # same validation, points >= 4
    x_min; x_max; points; dx; coordinates; weights
    def laplacian(self) -> csr_matrix                      # 3-point circulant / dx**2
    def wavenumbers(self) -> FloatArray                    # 2*pi*np.fft.fftfreq(points, d=dx)
    def inner_product(self, f, g) -> complex; def norm(self, f) -> float; def is_node(self, x) -> bool
    @classmethod
    def from_spacing(cls, x_min, x_max, dx) -> "PeriodicGrid1D"    # points = M
type Grid1D = DirichletGrid1D | PeriodicGrid1D

# quviz/solvers/potentials.py
class HarmonicPotential:   # frozen; omega > 0 finite, center finite (default 0.0)
    sampling: ClassVar[Literal["point"]]
    asymptotes: tuple[float, float]                        # (inf, inf)
    def evaluate(self, x) -> FloatArray                    # 0.5 * omega**2 * (x - center)**2
    def sample(self, grid: Grid1D) -> FloatArray           # evaluate(grid.coordinates)
    def knots(self) -> None
class PiecewiseConstantPotential:   # frozen; edges strictly increasing, len(values) == len(edges) + 1, all finite
    edges: tuple[float, ...]; values: tuple[float, ...]
    sampling: ClassVar[Literal["cell-average"]]
    asymptotes: tuple[float, float]                        # (values[0], values[-1])
    def evaluate(self, x) -> FloatArray                    # open-region value; exactly on an edge -> mean of the two sides
    def cell_average(self, grid: Grid1D) -> FloatArray     # exact mean over [x_j - dx/2, x_j + dx/2]; NO node check
    def jumps_on_nodes(self, grid: Grid1D) -> bool
    def sample(self, grid: Grid1D) -> FloatArray           # cell_average, ValueError("跳变不在格点上：x = … bohr 不是网格节点") unless jumps_on_nodes
    def point_sample(self, grid: Grid1D) -> FloatArray     # one-sided: open-region value; a node exactly on an edge takes the adjacent value of SMALLER |V|
    def knots(self) -> tuple[tuple[float, ...], tuple[float, ...]]   # (x, V) with every edge duplicated (vertical step); no box ends
type Potential1D = HarmonicPotential | PiecewiseConstantPotential

# quviz/solvers/eigen.py
NEAR_DEGENERATE_GAP_HARTREE: Final = 1e-8
NODE_FLOOR: Final = 1e-9
class BoundStates:   # frozen
    energies: FloatArray        # (k,) ascending hartree
    states: FloatArray          # (k, points); grid.norm == 1; sign convention applied
    nodes: tuple[int, ...]      # == tuple(range(k))
def dirichlet_bound_states(grid: DirichletGrid1D, potential: FloatArray, count: int) -> BoundStates
    # eigh_tridiagonal(d, e, select="i", select_range=(0, count-1), tol=np.finfo(float).tiny);
    # ValueError if count > grid.points; ScientificComputationError on a gap < 1e-8 Ha or node count != index
def count_nodes(psi, *, floor: float = NODE_FLOOR) -> int         # sign changes among entries with |psi| > floor*max|psi|
def apply_sign_convention(psi, *, floor: float = NODE_FLOOR)      # first entry with |psi| > floor*max|psi| made real positive
def operator_norm_1(grid: DirichletGrid1D, potential: FloatArray) -> float   # ||H||_1 of the tridiagonal H
class Refinement:    # frozen
    dx: tuple[float, float, float]              # (dx, dx/2, dx/4)
    energies: FloatArray                        # (3, k)
    richardson: FloatArray                      # (k,) E(dx/2) + (E(dx/2) - E(dx))/3
    grid_error_estimate: FloatArray             # (k,) E(dx) - richardson
    observed_order: tuple[float | None, ...]    # log2((E(dx)-E(dx/2))/(E(dx/2)-E(dx/4))); None unless |E(dx/2)-E(dx/4)| > max(1e-9, 100*eps*||H_{dx/4}||_1)
def refine(potential: Potential1D, x_min: float, x_max: float, dx: float, count: int, *, point: bool = False) -> Refinement
    # grids via DirichletGrid1D.from_spacing; potential.sample (or point_sample when point=True)
class BoxEstimate:   # frozen
    x_min_doubled: float; x_max_doubled: float  # [c - L, c + L], c = midpoint, L = x_max - x_min
    estimate: FloatArray                        # (k,) E_R(X) - E_R(2X)  (Richardson on both boxes)
    below_precision: tuple[bool, ...]           # |estimate| < 100*eps*||H||_1  -> reported as 0 / "低于求解精度"
def box_error_estimate(potential: Potential1D, x_min: float, x_max: float, dx: float, count: int, refinement: Refinement) -> BoxEstimate
class RingStates:    # frozen
    m: tuple[int, ...]                          # complex: 0,1,-1,2,-2,3,-3 ; real: 0,1,1,2,2,3,3
    parity: tuple[Literal["even", "odd"] | None, ...]   # complex None; real cos "even", sin "odd"
    energies: FloatArray                        # 2*sin(m*dx/2)**2/dx**2
    states: ComplexArray                        # (7, points), grid.norm == 1
    current: FloatArray                         # (7,) discrete edge current Im(conj(psi_i) psi_{i+1})/dx (uniform)
def ring_states(grid: PeriodicGrid1D, m_max: int, basis: Literal["complex", "real"]) -> RingStates
    # numerical eigensolve of -laplacian/2, then per degenerate pair diagonalise momentum (complex) or parity x -> -x
    # about x = 0 (real); phase: complex psi at x = 0 real > 0; cos psi(0) > 0; sin psi'(0) > 0
def region_weights(grid: Grid1D, lower: float, upper: float) -> FloatArray
    # w_i = |[x_i - dx/2, x_i + dx/2] ∩ [lower, upper]| / dx   (a cut exactly on a node -> 1/2)

# quviz/solvers/propagate.py
EDGE_ZONE_FRACTION: Final = 0.05   # per side, at least 3 nodes, computational Dirichlet walls only
EDGE_THRESHOLD: Final = 1e-6
class Region:   # frozen: id: str; lower: float; upper: float
class EvolutionResult:   # frozen
    times: FloatArray                       # (121,)
    display_index: IntArray                 # node indices shown: 0, s, 2s, ... plus the last node; Dirichlet counts both boundary nodes
    display_x: FloatArray; psi: ComplexArray            # (P,), (121, P) phase-restored
    norm_error: FloatArray                  # (121,) frame 0: |N0 - 1|; frame f: max over steps ((f-1)s, fs]
    energy_drift: FloatArray                # (121,) relative |<H>-<H>0| / max(|<H>0|, 1e-12); scheme's own kinetic operator
    continuity_residual: FloatArray         # (121,) max|r| / S, S fixed per run (spec D10), frame 0 = 0; unrestored iterates
    edge_probability: FloatArray | None     # None unless both walls are computational Dirichlet walls
    mean_x: FloatArray; sigma_x: FloatArray # (121,)
    regions: Mapping[str, FloatArray]       # region id -> (121,), cell-overlap weights
    flux: Mapping[str, FloatArray]          # cut id -> (121,) cumulative sum dt * (J_{c-1/2} + J_{c+1/2})/2 (cut on a node)
    first_edge_frame: int | None
    energy0: float; e_ref: float; dt: float; substeps: int; steps: int; energy_spread: float   # ΔH of psi0
def gaussian_packet(grid: Grid1D, *, x0: float, sigma0: float, k0: float) -> ComplexArray   # normalised with grid.norm
def crank_nicolson(grid: Grid1D, potential: FloatArray, psi0: ComplexArray, *, dt: float, substeps: int,
                   wall_kind: Literal["physical", "computational", "periodic"], regions=(), cuts: Mapping[str, float] = {},
                   max_display_points: int = 1024) -> EvolutionResult
def split_operator(grid: PeriodicGrid1D, potential: FloatArray, psi0: ComplexArray, *, dt: float, substeps: int,
                   regions=(), cuts: Mapping[str, float] = {}, max_display_points: int = 1024) -> EvolutionResult
```

`quviz/physics/one_dimensional.py` (independent closed forms; never imports `quviz.solvers.eigen` or `propagate`):
`infinite_well_energy(n, width)`, `infinite_well_discrete_energy(n, width, dx)`, `harmonic_energy(n, omega)`,
`harmonic_eigenfunction(n, x, omega)` ((−1)ⁿ × normalised Hermite function), `harmonic_turning_point(n, omega)`,
`finite_well_levels(depth, half_width) -> FloatArray`, `finite_well_outside_probability(depth, half_width, energy, parity)`,
`double_well_levels(depth, well_width, separation, count)`, `barrier_transmission(energy, height, width)`,
`momentum_averaged_transmission(k0, sigma_k, height, width)` (k > 0 only), `free_gaussian_mean(x0, k0, t)`,
`free_gaussian_width(sigma0, t)`, `free_gaussian_density(x, t, *, x0, sigma0, k0)`,
`periodized_gaussian_density(x, t, *, period, x0, sigma0, k0, images=3)`, `coherent_state_mean(x0, omega, t)`,
`ring_energy(m)`, `ring_current(m)`, `two_level_right_probability(t, *, delta_e, c)`.

## B produces (Python lab + HTTP) — consumed by D, E, F

### Catalogue (`quviz/lab1d/catalog.py`)

```python
class Parameter:   # frozen
    id: str; label: str; unit: str | None            # label Chinese
    kind: Literal["number", "choice"]
    default: float | str
    live_min: float | None; live_max: float | None; live_step: float | None     # number lattice; None when live_choices is used
    live_choices: tuple[float | str, ...] | None     # numeric options (e.g. dx) or string choices
    static_values: tuple[float | str, ...]
class DeliberateDemo:   # frozen
    combination: tuple[tuple[str, float | str], ...]; warning_ids: tuple[str, ...]; note: str
class Experiment:       # frozen
    id; kind: Literal["stationary", "evolution"]; chapter: int; title: str; summary: str
    parameters: tuple[Parameter, ...]                # catalogue order == query order == hash order
    views: tuple[str, ...]; default_view: str; overlays: tuple[str, ...]
    headline_metric_ids: Mapping[str, tuple[str, ...]]   # view -> <= 3 ids
    level_count: int | None; frame_count: int | None
    deliberate_demos: tuple[DeliberateDemo, ...]
EXPERIMENTS: tuple[Experiment, ...]
def experiment(experiment_id: str) -> Experiment
def static_combinations(exp: Experiment) -> list[dict[str, float | str]]      # cartesian, catalogue order
def parse_values(exp: Experiment, raw: Mapping[str, str | None]) -> dict[str, float | str]   # present/absent/lattice/range; ValueError (Chinese)
```

Parameters in catalogue order. For each: static values, then the live lattice. The spec §6 live-lattice table is binding;
B's catalogue task re-verifies it and may only tighten it.

| experiment | parameters |
|---|---|
| `infinite-well` | `width` {2}, [0.5, 20] step 0.5 · `dx` {0.25, 0.125, 0.0625, 0.03125, 0.015625}, choices {0.25 … 0.0078125} |
| `harmonic-oscillator` | `omega` {1}, [0.2, 5] step 0.1 · `box` {3, 10}, [2, 20] step 1 · `dx` {0.4, 0.1, 0.02}, choices {0.4, 0.2, 0.1, 0.05, 0.02, 0.01} |
| `finite-well` | `depth` {0.5, 10, 20}, [0.5, 50] step 0.5 · `halfwidth` {1}, [0.25, 3] step 0.25 · `box` {8, 32}, [4, 64] step 1 · `dx` {0.005}, choices {0.025, 0.01, 0.005} |
| `double-well` | `depth` {10}, [2, 30] step 1 · `sep` {0.5, 1, 1.5}, [0, 3] step 0.05 |
| `ring` | `basis` {complex, real} |
| `well-superposition` | `states` {1, 1-2, 1-3} |
| `free-packet` | `k` {2, 4}, [−6, 6] step 0.5 · `dx` {0.2, 0.1, 0.05}, choices {0.4, 0.2, 0.1, 0.05, 0.025} |
| `ring-packet` | `k` {2, 4}, [−6, 6] step 0.5 |
| `coherent-state` | `x0` {3}, [0, 5] step 0.5 · `scheme` {crank-nicolson, split-operator} · `substeps` {1, 10}, choices {1, 2, 5, 10, 20} |
| `barrier` | `height` {1}, [0, 3] step 0.25 · `energy` {0.5, 1, 2}, [0.25, 4] step 0.25 · `width` {0.5, 1, 2}, [0.1, 5] step 0.1 |
| `double-well-tunnelling` | `sep` {0.5, 1, 1.5}, [0, 2] step 0.05 |

Views and overlays:

- Stationary views: `levels` (default), `state`, `convergence`, `budget`.
  - `ring` has `levels` and `state` only.
  - `infinite-well` has no `budget`.
- Stationary overlays, in catalogue order: `ref`, `grid`, `turning`, `forbidden`, `point`.
  - `point` only on `finite-well`.
  - `turning` and `forbidden` not on `ring` or `infinite-well`.
- Evolution views: `density` (default), `observable`, `diagnostics`.
- Evolution overlays: `re`, `im`, `ref`, `mean`. `ref` is offered only where a closed-form density exists: `free-packet`,
  `ring-packet`, `coherent-state`, `well-superposition`.

### HTTP (`quviz/api/one_d.py`, included by `create_app`)

- `GET /api/one-d/catalog` → `list[OneDExperiment]`.
- `GET /api/one-d/stationary?exp=<id>&<p1>=<v1>&…` → `OneDStationaryPayload`.
- `GET /api/one-d/evolution?exp=<id>&<p1>=<v1>&…` → `OneDEvolutionPayload`.
- Query names, all optional in OpenAPI: `exp, width, dx, omega, box, depth, halfwidth, sep, basis, states, k, x0, scheme,
  substeps, height, energy`. `exp` comes first, then the experiment's parameters in catalogue order.
- The builders are called through the module-level names `build_stationary` and `build_evolution`.
- 422 with a Chinese string `detail` for each of:
  - an unknown `exp`;
  - an `exp` of the wrong kind for the route;
  - a missing, extra, off-lattice or out-of-range parameter;
  - an off-node jump;
  - a workload over budget;
  - a near-degenerate gap.

  Never 404.
- Workload is checked before any solve:
  - stationary: Σ interior points of every tridiagonal solve (ladder, 2X ladder, point ladder) ≤ 400_000;
  - CN: points × steps ≤ 25_000_000;
  - split: points ≤ 4096 and steps ≤ 20_000.
- No `x-quviz-*` headers. `_SLOW_ROUTES` gets `/api/one-d/evolution` appended.

### Payload JSON (pydantic, `quviz/lab1d/models.py`)

Every field is always present; absent values are `null`; `response_model_exclude_none` is never used.

```text
OneDExperiment: {id, kind, chapter, title, summary,
  parameters: [{id, label, unit, kind, default, live_min, live_max, live_step, live_choices, static_values}],
  views, default_view, overlays, headline_metric_ids: {view: [id, ...]}, level_count, frame_count,
  deliberate_demos: [{combination: [{id, value}], warning_ids: [..], note}]}
Warning: {id ∈ {resolution, box, wall, time_step, split_energy, order, near_degenerate}, text}
Metric: {id, label, unit, value, reference, reference_kind, error, threshold, state ∈ {ok,warn,error,info}, scope ∈ {level,run,frame}}
  reference_kind ∈ {"解析解","离散精确谱","超越方程的根","Richardson 外推","动量平均透射率","两能级公式","周期化解析解","无"}
Series: {id, label, unit, scale ∈ {linear,log}, values: [121 numbers], reference_values: [121] | null, reference_kind, threshold}
OneDMetadata: {experiment, title, parameters: [{id, value}], units: {length, energy, time, wavefunction, particle: "electron"},
  boundary, scheme | null, x_min_bohr, x_max_bohr, points, dx_bohr, display_stride, potential_sampling ∈ {point, cell-average},
  jumps_on_nodes, sign_convention, walls: {left, right}, references: [bib keys], warnings: [Warning],
  deliberate_demo: {warning_ids, note} | null}
LevelResult: {level, label, energy_hartree, psi_real: [P], psi_imag: [P] | null, nodes: int | null,
  turning_points_bohr: [..], classification ∈ {bound, box}, box_flag, metrics: [Metric]}
OneDStationaryPayload: {metadata, x_bohr: [P], potential_hartree: [P], potential_knots: {x_bohr: [..], v_hartree: [..]} | null,
  levels: [LevelResult],
  convergence: {dx_bohr: [3], energies_hartree: [3][k], richardson_hartree: [k], grid_error_estimate_hartree: [k],
                observed_order: [k, null allowed], reference_hartree: [k, null allowed],
                point_sampling: {energies_hartree: [3][k], observed_order: [k]} | null} | null,
  box: {x_min_doubled_bohr, x_max_doubled_bohr, box_error_estimate_hartree: [k], below_precision: [k bools]} | null,
  headline_metric_ids: {view: [..]}, metrics: [Metric] (scope run), trust: [Metric], warnings: [Warning]}
OneDEvolutionPayload: {metadata + {dt_au, substeps_per_frame, steps, duration_au, e_ref_hartree, energy0_hartree},
  x_bohr: [P], potential_hartree: [P], potential_knots | null, times_au: [121], psi_real: [121][P], psi_imag: [121][P],
  density_max, series: [Series], first_edge_frame: int | null, metrics: [Metric], headline_metric_ids: {view: [..]},
  trust: [Metric], warnings: [Warning], reference_density: [121][P] | null}
```

- P ≤ 1024. Display nodes are `0, s, 2s, …` plus the last node, with s = ⌈M/1023⌉ where M is the number of cells.
- Dirichlet `x_bohr` includes both boundary nodes. Periodic `x_bohr` is half-open (no right end).
- Arrays are `np.round(…, 6)`.
- Series ids, evolution:
  - always: `norm_error`, `energy_drift`, `continuity_residual` (log scale), `mean_x`, `sigma_x` (linear);
  - only with computational walls: `edge_probability` (log);
  - barrier: `p_left`, `p_barrier`, `p_right`, `flux_right`;
  - double-well-tunnelling: `p_left`, `p_right`, with the two-level reference on `p_right`.
- Trust ids:
  - evolution: `norm`, `energy`, `continuity`, `edge` (computational walls only), `resolution`, `time_step` (CN only);
  - stationary: `orthonormality`, `nodes` (Dirichlet only), `discrete_spectrum` (infinite-well and ring), `order` (ladder
    exists), `box` (computational walls), `resolution`.
- Headline resolution:
  - `scope=level` ids are looked up in the selected level's `metrics`;
  - `scope=run` ids in the payload `metrics`;
  - `scope=frame` ids take the same-id `Series` value at the current frame.

### Static export, fixtures, BD-1

- `StaticCatalogSpec` gains `one_d` with `experiments: tuple[str, ...]` (default: the 11 ids).
  - `to_json` key order: `format, eigenstates, superpositions, one_d`.
  - `SPEC_FORMAT = "quviz-static-spec/2"`.
- Web spec parser in the same commit (B owns it):
  - `web/src/api/staticCatalog.ts`: `StaticSpec.one_d: { experiments: readonly string[] }`, required;
  - `web/tools/fixtures/spec.json` regenerated;
  - `staticCatalog.test.ts`: mutation rows (missing `one_d`; `/1` is now the wrong format);
  - `main.test.tsx` raw-fixture equality.
- `plan` validates `spec.one_d.experiments` against the served catalogue before writing anything. It writes, in order:
  `catalog-orbitals.json`, `catalog-superpositions.json`, `catalog-one-d.json`, `spec.json`.
- Fixtures under `tests/fixtures/visual/`:
  - `catalog-one-d.json`, byte-identical to `/api/one-d/catalog`, added to `CATALOG_NAMES`;
  - `one-d-infinite-well-dx0.25.json` and `one-d-free-packet-small.json` (`exp=free-packet&k=2&dx=0.4`), class
    `ONE_D_NAMES`, compared structurally with a 1e-12 relative tolerance;
  - all three written by `scripts/write_visual_fixtures.py` (extended) and registered in `tests/test_visual_fixtures.py`.
- Enumerator: `buildStaticRequestsFile(rawSpec, rawOrbitals, rawSuperpositions, rawOneD)` gets a 4th argument.
  `web/tools/static-requests.ts` reads `<data>/catalog-one-d.json`. The expected key count becomes 1292. D implements this.
- BD-1: `build/pages/data/inputs.json` = `{"format": "quviz-pages-inputs/1", "input_fingerprint": "<64 hex>"}`, written by a
  full build after render. `pages-build.json` gains `input_fingerprint`. `--skip-data` reads and recomputes it before
  deleting anything and refuses with `BuildError("静态数据来自不同的输入（指纹 … ≠ …）：请先运行完整构建")` on a mismatch
  or a missing file. The fingerprint is the SHA-256 of the sorted lines `<posix relpath>\t<sha256 hex>\n` over
  `src/quviz/**/*.py`, `web/tools/**`, `web/src/api/**`, `uv.lock`, `web/package-lock.json`.

## C produces (web presentation) — consumed by D

All modules sit under `web/src/components/lab1d/`, except the charts, which sit under `web/src/components/charts/`. Every module
goes into both `coverage-scope.json` lists. There are no type-only modules: the view models live in `model.ts`, next to
runtime helpers.

```ts
// model.ts
export type WallKind = 'physical' | 'computational' | 'periodic'
export type MetricState = 'ok' | 'warn' | 'error' | 'info'
export type MetricScope = 'level' | 'run' | 'frame'
export interface MetricModel { id: string; label: string; unit: string | null; value: number; reference: number | null;
  referenceKind: string; error: number | null; threshold: number | null; state: MetricState; scope: MetricScope }
export interface WarningModel { id: string; text: string }
export interface SeriesModel { id: string; label: string; unit: string | null; scale: 'linear' | 'log';
  values: readonly number[]; reference: readonly number[] | null; referenceKind: string; threshold: number | null }
export interface PotentialModel { x: readonly number[]; v: readonly number[]; knots: { x: readonly number[]; v: readonly number[] } | null;
  asymptoteLabel: string | null }
export interface LevelModel { level: number; label: string; energy: number; psiReal: readonly number[]; psiImag: readonly number[] | null;
  nodes: number | null; turningPoints: readonly number[]; classification: 'bound' | 'box'; boxFlag: boolean; metrics: readonly MetricModel[] }
export interface ConvergenceModel { dx: readonly number[]; levels: readonly { level: number; label: string;
  trueErrors: readonly (number | null)[]; estimates: readonly (number | null)[]; order: number | null }[];
  pointSampling: readonly { level: number; errors: readonly (number | null)[]; order: number | null }[] | null }
export interface BudgetModel { levels: readonly { level: number; label: string; grid: number | null; box: number | null;
  boxBelowPrecision: boolean; actual: number | null }[] }
interface CommonModel { identity: string; title: string; x: readonly number[]; potential: PotentialModel;
  walls: { left: WallKind; right: WallKind }; headlineIds: Readonly<Record<string, readonly string[]>>;
  runMetrics: readonly MetricModel[]; trust: readonly MetricModel[]; warnings: readonly WarningModel[];
  deliberateDemo: { warningIds: readonly string[]; note: string } | null; signConvention: string; contract: readonly { label: string; value: string }[] }
export interface StationaryModel extends CommonModel { kind: 'stationary'; levels: readonly LevelModel[];
  convergence: ConvergenceModel | null; budget: BudgetModel | null }
export interface EvolutionModel extends CommonModel { kind: 'evolution'; times: readonly number[];
  psiReal: readonly (readonly number[])[]; psiImag: readonly (readonly number[])[]; densityMax: number; energy0: number;
  series: readonly SeriesModel[]; firstEdgeFrame: number | null; stepsPerFrame: number; dt: number;
  referenceDensity: readonly (readonly number[])[] | null }
export type Lab1dModel = StationaryModel | EvolutionModel
export interface Insets { top: number; right: number; bottom: number; left: number }
export function plotRect(width: number, height: number, insets: Insets): { x: number; y: number; width: number; height: number }
export function headlinesFor(model: Lab1dModel, view: string, level: number, frame: number): readonly MetricModel[]
```

Components (exact props; SVG only; numbers go through `formatFinite`/`formatFiniteUnit`):

- `Lab1dStage.tsx`:
  - Props: `{ model: Lab1dModel | null; view: string; overlays: readonly string[]; level: number; frame: number; insets: Insets;
    onSelectLevel(level: number): void; status: 'loading' | 'ready' | 'error'; describedBy?: string }`.
  - Root: `div.qv-lab1d-stage[data-lab1d-stage][data-view][data-scene-ready]`. `data-scene-ready` holds the identity when
    ready, otherwise an empty string. The root never carries `data-chrome`.
  - It measures itself with a ResizeObserver and draws in `plotRect(size, insets)`.
  - The `<svg role="img">` is not focusable.
  - Hooks: `[data-headline=<id>]`, `[data-lab1d-warning]`, `[data-wall=left|right][data-wall-kind]`, `[data-level=<k>]`
    (pointer only).
- `LevelList.tsx`: `role="listbox"`; ↑/↓ moves the selection; `[data-level-option=<k>]`.
- `Lab1dTimePill.tsx`:
  - Props: `{ model: Lab1dModel | null; frame: number; playing: boolean; speed: 0.5 | 1 | 2; compact: boolean;
    onFrame(f): void; onPlay(): void; onPause(): void; onReplay(): void; onSpeed(s): void }`.
  - Root: `section.qv-time-pill.qv-glass[data-chrome][data-time-kind=finite|stationary-1d]`.
  - Hooks: `[data-control=playback]`, `input[data-time-scrubber]` (a native range), `output[data-time-readout]`,
    `[data-edge-frame]`.
  - Keys apply only to its own controls.
- `useFiniteClock.ts`: `useFiniteClock(frameCount: number, fps = 12)` → `{frame, playing, speed, play, pause, replay, step, seek, setSpeed}`.
  Playback stops at the last frame. Under reduced-motion there is no tweening.
- `TrustCard.tsx`: rows `[data-metric=<id>][data-state=<state>]`.
- `WarningStrip.tsx`: `[data-lab1d-warning]`; renders warnings verbatim plus the deliberate-demo note.
- `Lab1dControlsView.tsx`:
  - Props: `{ experiments: readonly ExperimentOption[]; selection; parameters: readonly ParameterControl[]; views; overlays;
    levels?: readonly LevelModel[]; staticMode: boolean; on… }`, with `ExperimentOption` and `ParameterControl` exported from `model.ts`.
  - Hooks: `[data-experiment=<id>]`, `[data-lab1d-parameter=<id>]`, `[data-view-choice=<id>]`, `[data-overlay=<id>]`.
  - Static sliders are index-based, with `aria-valuetext` giving the physical value. A parameter with 3 or fewer values
    renders as chips.
- `Lab1dLegend.tsx`: `.legend[data-chrome]`, capped at 194 px of height. It lists only the line styles visible in the current view.
- `Lab1dInspectorView.tsx`:
  - Tabs `概览/图表/场景契约/引用`, same roving-tab pattern as the existing Inspector.
  - The 图表 tab mounts only while active and holds the summary table with `id` = `describedBy`.
- `WorkbenchSwitch.tsx`:
  - `role="radiogroup" aria-label="工作台"` with two `role="radio"` segments, `button[data-workbench=hydrogen|lab1d]`,
    labelled 「氢原子」 and 「一维」.
  - Arrow keys move between the segments.
- `exportSvg.ts`: `serializeStageSvg(svg: SVGSVGElement): string`. The output inlines computed styles, has a background rect,
  and contains no `var(--`.
- `charts/SeriesChart.tsx`, `lab1d/ConvergenceChart.tsx`, `lab1d/BudgetChart.tsx`: the log axis has a floor of 1e-16. A value that is
  0 or below the floor is drawn at the floor as a hollow marker, with the note 「≤ 1e-16」.
- `axes.ts` gains `logScale`, `logTicks`, `symlogScale`.

## D produces (web wiring) — consumed by E (grammar) and F (hooks)

- `web/src/api/types.ts`: aliases `OneDExperiment`, `OneDStationaryPayload`, `OneDEvolutionPayload`.
- `web/src/api/requests.ts`:
  - `ONE_D_CATALOG_REQUEST` (`/api/one-d/catalog`);
  - `oneDStationaryRequest(entry, values)` and `oneDEvolutionRequest(entry, values)`. The query is `exp` first, then every
    parameter in catalogue order, spelled with `String(v)`.
- `web/src/api/client.ts`: `fetchOneDCatalog`, `fetchOneDStationary`, `fetchOneDEvolution`. Responses are validated by `web/src/api/lab1dContract.ts`.
- `web/src/api/lab1dAdapter.ts`: payload → `Lab1dModel`.
- `web/src/state/useLab1dStore.ts` holds `{experimentId, values, level, frame, view, overlays, playing, speed}`.
- `web/src/state/workbench.ts` holds `workbench: 'hydrogen' | 'lab1d'`. It is the single discriminator; the URL only serialises it.
- Deep-link grammar for 1D (`web/src/state/urlState.ts`; the textbook validator mirrors it):
  - Key order: `embed, mode, exp, <every parameter of the experiment in catalogue order>, level, frame, view, ov`.
    The constant is exported as `LAB1D_FIXED_KEYS = ['embed','mode','exp','level','frame','view','ov']`, and the parameter
    keys slot in after `exp`.
  - `mode=lab1d`. The lab always writes every parameter. `level` is always written for stationary links. `frame` is written
    only while paused and only when f ≠ 0. `view` is always written.
  - `ov` is omitted when empty; otherwise it holds the overlay ids joined by `,` in catalogue order. The lab writes it via
    `URLSearchParams`, which gives `%2C`, and parsers decode it.
  - Parsing is tolerant: unknown keys are dropped, invalid values fall back to defaults, and missing parameters take catalogue
    defaults. A 1D link is applied only after the 1D catalogue has loaded; the hash is not written while waiting.
  - URL writing is dispatched by `workbench`: only the active workbench's store is serialised. `EmbedBar` and copy-link use
    the same dispatcher.
  - Textbook figures (`data-lab`) must:
    - use `mode=lab1d` with a known `exp`;
    - list **every** parameter with a value in `static_values`, keys in the order above;
    - stationary: `level` < the level count exported for that combination. Evolution: `frame` ∈ 0…120;
    - have `view` ∈ views and `ov` ⊆ overlays in catalogue order;
    - carry no `embed`.
- Shell (D16/D17):
  - The 1D overlay composition follows spec §4.4.
  - `WorkbenchSwitch` sits in the header at ≥ 1181 px and in the head of the active control panel at ≤ 1180 px.
  - `sceneFailure` belongs to 3D only. The WebGL fallback adds a 「改看一维实验室」 button.
- Stage insets come from `lab.css` layout tokens and the open/closed state of the panels.
- Hooks F relies on:
  - `[data-lab1d-stage][data-scene-ready]`, `[data-view]`, `[data-headline]`, `[data-lab1d-warning]`;
  - `[data-experiment]`, `[data-lab1d-parameter]`, `[data-view-choice]`, `[data-overlay]`;
  - `[data-metric][data-state]`, `[data-edge-frame]`, `[data-workbench]`;
  - `span[data-status]`, which keeps its five-case precedence;
  - 0 `<canvas>` in 1D, 1 `<canvas>` in 3D.
- Static misses show `NOT_PRECOMPUTED_DETAIL` verbatim, followed by 「最近的预计算组合：…」.

## E produces (textbook) — consumed by F

| file | H1 |
|---|---|
| `docs/textbook/12-grid-infinite-well.md` | 第 12 章 网格上的薛定谔方程：无限深势阱 |
| `docs/textbook/13-harmonic-oscillator.md` | 第 13 章 谐振子：网格误差与盒子误差 |
| `docs/textbook/14-finite-well.md` | 第 14 章 有限深势阱：禁区、盒态与跳变势 |
| `docs/textbook/15-wave-packets.md` | 第 15 章 从定态到波包：拍频与 Crank–Nicolson |
| `docs/textbook/16-double-well.md` | 第 16 章 双势阱：隧穿就是拍频 |
| `docs/textbook/17-barrier-scattering.md` | 第 17 章 势垒散射：隧穿与动量平均 |
| `docs/textbook/18-periodic-split-operator.md` | 第 18 章 周期边界与分裂算符：怎样判断结果可信 |

- Nav: these go under 教材 after chapter 11 and before the appendices. The built textbook page count becomes 22.
- `quviz-figure.js`: a `mode=lab1d` link gives the figure `data-kind="1d"`, the badge `交互图 · 一维`, and a note with no WebGL
  wording. The 1D card uses `aspect-ratio: 4/3` on desktop.
- `GuideDialog` `TEXTBOOK_CHAPTERS` gains these 7 paths (F implements it, because the test checks that the files exist).

## Shared commands

- Python gates:
  - `uv run --locked ruff check .`
  - `uv run --locked ruff format --check .`
  - `uv run --locked mypy`
  - `uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q` (coverage ≥ 85%)
- Regenerate:
  - `uv run --locked python scripts/write_openapi.py`
  - `npm --prefix web run codegen`
  - `uv run --locked --group docs python scripts/render_openapi_reference.py`
  - `uv run --locked --group docs python scripts/render_reference_index.py`
  - `uv run --locked python scripts/write_visual_fixtures.py`
- Docs: `uv run --locked --group docs mkdocs build --strict`, plus both `--check` scripts.
- Web: `npm --prefix web run test`, `npm --prefix web run typecheck`, `npm --prefix web run build`.
  - Run direct vitest and tsc from `web/`: `cd web && npm exec --no -- vitest run <spec>`.
  - Node needs the prefix `export PATH="/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64:$PATH"`.
- Browser gates (F, main checkout only):
  - `npm --prefix web run test:fullstack`;
  - `npm --prefix web run test:pages`, after `uv run --locked --no-sync python scripts/build_pages.py`;
  - `pwsh -NoProfile -File scripts/visual-docker.ps1 -Mode check|update`.
- No new npm or Python dependencies.

## Amendments

The numbered rulings below supersede earlier text wherever a plan or a contract differs. Question numbers refer to
each plan's final “Contract questions” section.

| Plan | Contract questions → ruling |
|---|---|
| A | Q1, Q13 → 11 · Q2–3, Q9–12 → 1 · Q4–8 → 2 |
| B | Q1, Q7–10, Q12 → 4 · Q2–3, Q5 → 3 · Q4 → 5 · Q6 → 11 · Q11 → 2 |
| C | Q1 → 8, 12 · Q2 → 5 · Q3, Q5 → 8 · Q4, Q11 → 6 · Q6 → 6, 7, 9 · Q7–8 → 9 · Q9–10 → 7 |
| D | Q1–2, Q12 → 6 · Q3 → 7 · Q4–6, Q8–9 → 8 · Q7 → 3 · Q10, Q13 → 9 · Q11 → 4 |
| E | CQ-1–2 → 5 · CQ-3 → 3 · CQ-4 → 12 · CQ-5 → 11 · CQ-6–7 → 10 |
| F | Q1–2 → 10 · Q3 → 9 · Q4, Q7 → 6 · Q5, Q8 → 12 · Q6 → 7 |

### 1. Eigenvalues, potentials and analytic references

- For each level let `d1 = E(dx) − E(dx/2)` and `d2 = E(dx/2) − E(dx/4)`. `Refinement.observed_order` is
  `log2(d1/d2)` only when `abs(d2) > max(1e-9 Ha, 100·eps·‖H_{dx/4}‖₁)` and both differences have the same nonzero
  sign. A reversal, a zero difference or an unresolved denominator gives `None` (JSON `null`). This applies to both
  sampling ladders. B applies the order verdict only to resolved bound levels eligible under §4.1.
- `BoxEstimate.below_precision[k]` means `abs(E_R(X)[k] − E_R(2X)[k]) < 100·eps·Hmax`. Take `Hmax` as the maximum of
  `operator_norm_1` on **all four grids** in the two Richardson estimates, at `dx` and `dx/2` on each box. Preserve
  the flag and report a flagged estimate as zero with 「低于求解精度」.
- `PiecewiseConstantPotential(edges: tuple[float, ...], values: tuple[float, ...])` takes finite positions and
  heights, strictly increasing edges and exactly one more value than edges. `evaluate(x: ArrayLike)` uses the mean
  of adjacent values within `1e-12 * max(1, abs(edge))` of an edge. One-sided `point_sample` chooses the smaller
  absolute height on a jump node (left on a tie). With `edges=(), values=(v,)`, `knots()` returns `((), ())`. B
  emits `potential_knots: null` for every edgeless potential, including constant and harmonic potentials. For a
  step, the knot arrays repeat each edge and give both heights.
- For the harmonic `forbidden_probability.reference`, B uses `scipy.integrate.quad` on the squared, normalized
  `harmonic_eigenfunction` beyond the two classical turning points (equivalently twice the positive tail). This is
  the definition of `harmonic_outside_probability(n: int, omega: float) -> float` if factored into A. B3 can use its
  quadrature directly. The reference kind is `解析解`. Levels 0, 1 and 2 give approximately 0.15730, 0.11161 and
  0.09507.
- `finite_well_outside_probability(depth, half_width, energy, parity)` takes `parity: Literal["even", "odd"]`.
  `momentum_averaged_transmission` integrates the incident Gaussian density, normalized on the full momentum line,
  over `k > 0` only. Its original normalization is retained.
- For `sep == 0`, both double-well builders use the merged width-two well, `edges=(-1.0, 1.0)`,
  `values=(0.0, -depth, 0.0)`. For stationary `double-well`, request from `double_well_levels(depth, 1, sep, count)`
  only as many roots as correspond to exported bound states. Skip the call for a zero count and attach references
  only where a bound root exists. A splitting reference requires two bound roots. The four exported numerical levels
  may include box states with null energy references. In particular the shallow live lattice cannot assume four
  bound roots.
- Keep the full `double-well` live ranges. A Dirichlet solve with a neighbouring gap below
  `NEAR_DEGENERATE_GAP_HARTREE = 1e-8` raises `ScientificComputationError`. B returns HTTP 422 with a string
  `detail`. This includes the on-lattice corner `depth=30&sep=3` (gap about 6.6e-10 Ha).

### 2. Evolution on the solver grid

- Both propagators take `cuts: Mapping[str, float] = _NO_CUTS`, with the shared immutable empty default
  `_NO_CUTS = MappingProxyType({})`.
- On a periodic grid, `EvolutionResult.mean_x` is the density-weighted circular centroid mapped into
  `[x_min, x_max)`. Compute the argument of the weighted first circular moment with angle `2π(x − x_min)/L`.
  `sigma_x` is the density-weighted RMS minimum-image distance from that centroid. A computes both on the full
  solver grid. In B4 both periodic experiments retain every solver node, so B can recompute the same circular
  moments from those full-grid frames. For subsampled frames use the full-grid solver moments. For Dirichlet
  grids B uses A's ordinary position moments directly.
- For CN and `split_operator`, `E_ref = energy0 = ⟨ψ₀,Hψ₀⟩` using the scheme's own kinetic operator. Split the
  potential as two half steps of `V − E_ref` around the FFT kinetic step. For either scheme compute continuity on
  the shifted iterates and restore the factor `exp(−i E_ref t)` in exported frames. B sets `e_ref_hartree` from the
  solver for both schemes.
- At a cut node, CN accumulates `dt · (J_left + J_right)/2` from the two adjacent edge currents of the midpoint
  state. The barrier check is `abs(P_R(t) − P_R(0) − Φ(t)) ≤ 1e-11` at every frame. Split-operator flux accumulates
  `dt · J(c)` from the spectral current at that node. The discrete flux identity is a CN-only gate.
- For computational Dirichlet walls, `EDGE_ZONE_FRACTION = 0.05` gives a width of `max(0.05 * L, 3 * dx)` **per
  side**, integrated with `region_weights` (half weight at a cut through a node). The first frame with edge
  probability above `1e-6` is `first_edge_frame`. Physical and periodic walls have no edge series.

### 3. Catalogue, workload and Python builders

The three corrected live lattices are inclusive. Static values, defaults and parameter order stay as specified in
the catalogue.

| Parameter | Live range | Step | Reason for endpoint |
|---|---|---|---|
| `infinite-well.width` | [1, 20] bohr | 0.5 | Width 0.5 gives only one interior point at Δx = 0.25. |
| `harmonic-oscillator.box` | [3, 20] bohr | 1 | Half-width 2 gives nine interior points for 12 levels at Δx = 0.4. |
| `finite-well.box` | [4, 47] bohr | 1 | Half-width 48 at Δx = 0.005 costs 403,191 interior points, above the 400,000 limit. |

- Before a Dirichlet stationary solve, sum the interior points of **every** tridiagonal solve. Count the base
  eigenvector solve at Δx and the three separate refinement solves at Δx, Δx/2 and Δx/4. Add the doubled-box solves
  at Δx and Δx/2 for computational walls and the three point-sampled solves for the finite well. At box 32 and Δx =
  0.005, the `finite-well` base grid has 12,799 interior points. Counting all nine solves gives the static maximum
  of **268,791**. The ring uses its 64 periodic nodes.
- A non-null catalogue `level_count` is an upper bound before fetching. The finite well has
  `Experiment.level_count = None` because its count varies. A null count supplies no upper bound during URL parsing.
  For a validated combination, B and E use
  `quviz.lab1d.catalog.level_count_for(exp: Experiment, values: Mapping[str, ParameterValue]) -> int | None`, where
  `ParameterValue = float | str`. The infinite well returns `min(8, round(width / dx) - 1)` (7 at width 2, Δx =
  0.25). The finite well returns the lesser of its analytic bound count plus three and `round(2 * box / dx) - 1`.
  Other stationary experiments return their catalogue count, evolutions return `None`. D clamps the selected
  stationary level to `0 … len(levels) - 1` when the payload arrives. E validates a deep link against the selected
  combination.
- `quviz.lab1d.builders.build_stationary(experiment_id: str, values: Mapping[str, float | str]) -> OneDStationaryPayload`
  and `build_evolution(experiment_id: str, values: Mapping[str, float | str]) -> OneDEvolutionPayload` take the
  complete validated parameter mapping. The routes call these module-level names after validation and workload
  checks. For B and E tests, `tests/conftest.py::one_d_payload` is the session-scoped callable with those same
  arguments, caching the model by `(experiment_id, tuple(sorted(values.items())))`. Treat shared models as
  read-only. Route-based textbook and static-combination tests bind both route builder names to that fixture so the
  same combination incurs one solve per session, including when several views, levels or frames request it.

### 4. Wire schema and fixture encodings

- The Pydantic class names are the OpenAPI `components.schemas` keys. The catalogue is an array of `OneDExperiment`,
  with `OneDParameter`, `OneDParameterValue` and `OneDDeliberateDemo`. The payload roots are `OneDStationaryPayload`
  and `OneDEvolutionPayload`. Their components are `OneDMetadata`, `OneDEvolutionMetadata`, `OneDUnits`,
  `OneDWalls`, `OneDDeliberateDemoNote`, `OneDWarning`, `Metric`, `Series`, `LevelResult`, `OneDPotentialKnots`,
  `OneDPointSampling`, `OneDConvergence` and `OneDBoxEstimate`. The wire object called `Warning` above has shape
  `{id, text}` and schema key `OneDWarning`.
- `OneDParameter.static_values` is `list[float | str]` and `live_choices` is `list[float | str] | None`. The union
  applies to each element. Both `convergence.observed_order` and `convergence.point_sampling.observed_order` allow a
  JSON `null` at the individual level whose order is unmeasurable. Ruling 1 defines `potential_knots` for stepped
  and edgeless potentials.
- `near_degenerate` remains a reserved member of the wire warning enum. M2 defines no warning band and emits no
  warning with that ID. Return the gap refusal in ruling 1 as HTTP 422 with Chinese `detail`.
- The additional wire unit strings are `"(hbar/hartree)^-1"` for the ring current and `"bohr/(hbar/hartree)"` for
  group velocity. The ω parameter uses `"hartree"` for ħω.
- `catalog-one-d.json` in `CATALOG_NAMES` is byte-identical to the canonical dump of the catalogue route's **parsed
  JSON document** (sorted keys, indent 2, UTF-8, LF). Its parsed contents equal `GET /api/one-d/catalog` JSON. The
  `ONE_D_NAMES` fixtures are `one-d-infinite-well-dx0.25.json` and `one-d-free-packet-small.json`. Write their JSON
  compactly with sorted keys and separators `(",", ":")`. Compare structure and numeric values at relative tolerance
  1e-12. The two payload files together fit within 600,000 bytes.

### 5. Metric, series and headline IDs

Stationary payloads have no frame series. The following are the level- and run-scope metric IDs emitted by B3.
`half_wave_points` requires `E − V_min` above 1e-12 Ha for its definition. Emit `observed_order` and `point_order`
only when measured, and `actual_error` only when the level has a reference.

| Stationary experiment | Level metric IDs | Run metric IDs |
|---|---|---|
| `infinite-well` | `energy`, `half_wave_points`, `observed_order`, `grid_estimate`, `actual_error` | `spectrum_ceiling` |
| `harmonic-oscillator` | `energy`, `half_wave_points`, `forbidden_probability`, `observed_order`, `grid_estimate`, `box_estimate`, `actual_error` | — |
| `finite-well` | `energy`, `half_wave_points`, `forbidden_probability`, `decay_length`, `observed_order`, `point_order`, `grid_estimate`, `box_estimate`, `actual_error` | `bound_count` |
| `double-well` | `energy`, `half_wave_points`, `forbidden_probability`, `observed_order`, `grid_estimate`, `box_estimate`, `actual_error` | `delta_e` |
| `ring` | `energy`, `current`, `half_wave_points` (nonzero m) | — |

The `forbidden` overlay labels the selected level with its `forbidden_probability` and `decay_length` when present.
All harmonic levels and bound finite-/double-well levels have `forbidden_probability`. Finite-well bound levels with
a bound-state reference carry `decay_length` (1/κ). Box levels omit both. On the ring, `energy.reference` is m²/2,
`current.reference` is m/(2π) for the complex basis and zero for a real standing wave.

Every evolution payload has run metrics `norm_error_max`, `energy_drift_max`, `continuity_residual_max` and series
`norm_error`, `energy_drift`, `continuity_residual`, `mean_x`, `sigma_x`. The first three series use a log scale,
`mean_x` and `sigma_x` use a linear scale, and `norm_error.threshold = 1e-10`. Computational walls add the run
metric `edge_probability_max` and log series `edge_probability`. The table lists all other B4 IDs.

| Evolution experiment | Computational walls | Additional run metric IDs | Additional series IDs |
|---|---|---|---|
| `well-superposition` | no | `mean_x_final`, `density_error_max`, `mean_x_amplitude`, `beat_period` (two-state choices only) | — |
| `free-packet` | yes | `mean_x_final`, `density_error_max`, `group_velocity` | — |
| `ring-packet` | no | `mean_x_final`, `density_error_max` | — |
| `coherent-state` | Crank–Nicolson only | `mean_x_final`, `density_error_max`, `mean_x_max_deviation`, `energy_change_max` | — |
| `barrier` | yes | `p_right_final`, `transmission_mean`, `transmission_plane_wave`, `flux_identity` | `p_left`, `p_barrier`, `p_right`, `flux_right` |
| `double-well-tunnelling` | yes | `tunnelling_period`, `p_right_final`, `p_right_max` | `p_left`, `p_right` |

Stationary trust rows, in order, are `orthonormality`, `nodes` (Dirichlet), `discrete_spectrum` (infinite well and
ring), `order` (refinement ladder), `box` (computational walls) and `resolution`. Evolution trust rows are `norm`,
`energy`, `continuity`, `edge` (computational walls), `resolution` and `time_step` (CN only).

B1 sets the following ordered arrays in `headline_metric_ids`. For each ID, look first in the selected level's
metrics (scope `level`), then in payload metrics (scope `run`), then take the same-ID series at the selected frame
(scope `frame`). Skip an absent ID, including `beat_period` for `states="1"` and bound-only metrics for a box level.
D validates against the declared IDs and their availability conditions across the payload. A given level or
parameter choice may omit a conditional metric while the catalogue and payload carry the same headline lists.

| Stationary experiment | `levels` | `state` | `convergence` | `budget` |
|---|---|---|---|---|
| `infinite-well` | `energy`, `half_wave_points` | `energy` | `observed_order`, `grid_estimate`, `actual_error` | — |
| `harmonic-oscillator` | `energy`, `forbidden_probability` | `energy`, `forbidden_probability` | `observed_order`, `grid_estimate`, `actual_error` | `grid_estimate`, `box_estimate`, `actual_error` |
| `finite-well` | `energy`, `forbidden_probability`, `decay_length` | `energy`, `forbidden_probability`, `decay_length` | `observed_order`, `point_order`, `grid_estimate` | `grid_estimate`, `box_estimate`, `actual_error` |
| `double-well` | `energy`, `delta_e` | `energy`, `forbidden_probability` | `observed_order`, `grid_estimate`, `actual_error` | `grid_estimate`, `box_estimate`, `actual_error` |
| `ring` | `energy`, `current` | `energy`, `current` | — | — |

| Evolution experiment | `density` | `observable` | `diagnostics` |
|---|---|---|---|
| `well-superposition` | `mean_x` | `mean_x`, `mean_x_amplitude`, `beat_period` | `norm_error_max`, `energy_drift_max`, `continuity_residual_max` |
| `free-packet` | `mean_x`, `sigma_x` | `mean_x`, `mean_x_final`, `group_velocity` | `norm_error_max`, `energy_drift_max`, `edge_probability_max` |
| `ring-packet` | `mean_x` | `mean_x`, `mean_x_final`, `density_error_max` | `norm_error_max`, `energy_drift_max`, `continuity_residual_max` |
| `coherent-state` | `mean_x` | `mean_x`, `mean_x_max_deviation`, `mean_x_final` | `norm_error_max`, `energy_drift_max`, `energy_change_max` |
| `barrier` | `p_right`, `p_left` | `p_right_final`, `transmission_mean`, `transmission_plane_wave` | `norm_error_max`, `continuity_residual_max`, `flux_identity` |
| `double-well-tunnelling` | `p_right`, `p_left` | `p_right`, `tunnelling_period`, `p_right_final` | `norm_error_max`, `energy_drift_max`, `continuity_residual_max` |

- `mean_x.reference_values` is x₀ + k₀t for free packets (wrapped into the period for `ring-packet`), x₀ cos(ωt) for
  `coherent-state`, and the exact discrete eigen-expansion for `well-superposition`. These four experiments also
  export `sigma_x.reference_values` from the corresponding Gaussian width, constant coherent width or discrete
  expansion. Periodic position and spread use the circular statistics specified above. For `double-well-tunnelling`,
  `p_right.reference_values` is the two-level probability curve (`两能级公式`), and `tunnelling_period` is 2π/ΔE with the
  bound-root period as its reference.
- For `observable`, C plots barrier `p_right` with `flux_right`, tunnelling `p_right` with its reference, and
  `mean_x` otherwise. An observable run headline with a time unit (wire `hbar/hartree`, model `ħ/Eₕ`) marks its
  **value** with a vertical rule. A metric in the series' unit, including a dimensionless metric, marks its
  **reference** with a dashed horizontal rule, falling back to its value when the reference is null.
- Barrier `p_right_final` measures P_T and references T̄ with kind `动量平均透射率`. `transmission_mean` has value T̄ and
  references T(E₀) with kind `解析解`. `transmission_plane_wave` has value T(E₀) and a null reference. Render one
  labelled rule per comparison quantity (T̄ and T(E₀)), coalescing the two sources of T(E₀). Keep all three headline
  IDs.

### 6. Component props and panel ownership

C exports the following props. D uses them at its call sites and in its test doubles. The controls and inspector own
their panel frames.

```ts
interface Lab1dControlsViewProps {
  experiments: readonly ExperimentOption[]
  selection: Lab1dSelection
  parameters: readonly ParameterControl[]
  views: readonly string[]
  overlays: readonly OverlayOption[]
  levels?: readonly LevelModel[]
  staticMode: boolean
  notPrecomputed?: string | null
  open?: boolean
  headSlot?: ReactNode
  onOpenChange?(open: boolean): void
  onExperiment(id: string): void
  onParameter(id: string, value: number | string): void
  onView(view: string): void
  onOverlay(id: string, active: boolean): void
  onLevel(level: number): void
}

interface Lab1dInspectorViewProps {
  model: Lab1dModel | null
  status: 'loading' | 'ready' | 'error'
  errorText?: string | null
  level: number
  frame: number
  overlays: readonly string[]
  describedBy: string
  references: readonly string[]
  staticMode: boolean
  roundTripMs: number | null
  open?: boolean
  mobileOpen?: boolean
  onClose?(): void
}
```

| D's assumed props | C's exported interface and D's mapping |
|---|---|
| `ExperimentOption {id, title, chapter, kind}` | Include the catalogue's `summary`. The option has `id, kind, chapter, title, summary`, with numeric `chapter`. |
| `selection.overlays` and a list of available IDs | Controls' `Lab1dSelection` contains only `experimentId, view, level`. Pass catalogue-ordered `OverlayOption {id, active, reason}` objects separately. Use C's `overlayReason(model, overlay, frame, plotWidth)` when a model exists. A non-null reason disables and explains the switch. The stage, legend and inspector take selected IDs. |
| `presentation, options, optionTexts, index` | Each `ParameterControl` has `id, label, unit, value, domain, valueTexts?`. Pass the physical value (number or string) and nullable display unit. C chooses the widget. |
| Controls' `notice` and D's external frames | Pass `notPrecomputed` and the shell state via `open, onOpenChange, headSlot`. C renders `aside.qv-controls` with its head, groups and collapse button, or the folded 调节 button. |
| Inspector's `view` and preformatted timing | Pass the selected `overlays`, `status`, `errorText`, `staticMode`, raw `roundTripMs` (null for static or unknown) and visibility/close props. C renders the entire aside with `id="science-inspector"`, header, close button, Escape handling and tabs. |

- `ParameterDomain` is `{kind: 'lattice', min: number, max: number, step: number}` for a live number lattice, or
  `{kind: 'values', values: readonly (number | string)[], labels?: readonly string[]}` for finite choices and static
  stops. `valueTexts?: readonly string[]` supplies accessible text per value, including the grid count when
  applicable. D supplies catalogue-ordered `views` and passes `levels` for stationary experiments.
- D mounts each view directly in its shell slot. It passes `metadata.references` via `lab1dReferences(payload)` as
  the inspector's separate `references` prop (empty before there is a payload). C renders the timing and
  sign-convention rows once. Only the active workbench's inspector is mounted, and D's opener uses
  `aria-controls="science-inspector"`.
- 实验, 参数 and 显示 start expanded and fold independently. F first opens 调节 when the panel is collapsed, then expands
  the containing `.qv-group` via `.qv-group-head[aria-expanded="false"]` if needed before acting on the control.
- `Lab1dLegend({model, view, overlays, defaultExpanded?})` takes `model: Lab1dModel | null`, a view ID and a
  readonly array of selected overlay IDs. It renders `.legend[data-chrome][data-expanded]` (height ≤ 194 px).
  `defaultExpanded` defaults to true. D passes false for mobile and embed.
- `WorkbenchSwitch({value, onChange, focusOnMount?})` takes a `WorkbenchId = 'hydrogen' | 'lab1d'` and
  `onChange(next: WorkbenchId): void`. The optional boolean `focusOnMount`
  defaults to false. The two `button[data-workbench]` radios fit within a 132 px switch. The selected segment has
  `aria-checked="true"`, the other `"false"`. D puts the switch in the header at ≥ 1181 px and passes it as the
  controls' `headSlot` at ≤ 1180 px. Embed omits the switch. A user-initiated change focuses the newly selected
  segment. Initial navigation and URL-driven changes preserve focus.

### 7. Clock, time pill and stage geometry

- `useFiniteClock(frameCount: number, fps = 12): FiniteClock` returns
  `{frame, playing, speed, play, pause, replay, step, seek, setSpeed}`, initially frame 0, paused at 1×.
  `ClockSpeed = 0.5 | 1 | 2`. `seek(f)` rounds and clamps a finite frame, ignores a non-finite argument and leaves
  the playing flag alone. `step(delta)` pauses and clamps the rounded result. `play()` starts from the current
  frame, restarting at zero if already at the end. `pause()` keeps the frame. `replay()` resets to zero and starts.
  With at most one frame the clock stays paused. Ticks stop on the last frame, including after seeking there during
  playback. Reduced motion uses whole frames without tweening.
- D's `useLab1dStore` owns the URL-visible frame, speed and playback state. `useLab1dClock` bridges C's ticking
  clock to the store while playing and synchronizes the paused clock to the store before starting. A link/experiment
  change cancels playback without a stale tick overwriting its selection. D's clock double must follow the end-frame
  restart and pausing step semantics too.
- `Lab1dTimePill({model, frame, playing, speed, compact, onFrame, onPlay, onPause, onReplay, onSpeed})` owns the
  time-pill frame. A null model uses `data-time-kind="stationary-1d"` with 「正在载入一维数据」 and no controls. An evolution
  uses `data-time-kind="finite"`. Its full `output[data-time-readout]` displays
  `t = {t} ħ/Eₕ（≈ {as} as）· 帧 {f} / 120（共 121 帧）· 每帧 {s} 步`. Here `t = times_au[f]` to two decimals,
  `as = t × 24.188843265857` to one decimal, `f` is the zero-based URL frame and `s = substeps_per_frame`. The
  compact embed readout is `t = {t} · 帧 {f}/120`, also with two decimals for time.
- `Lab1dStage({model, view, overlays, level, frame, insets, onSelectLevel, status, describedBy?})` owns the stage
  root and SVG. D supplies runtime `Insets` from `lab.css` layout tokens and the actual positions of open panels,
  time pill and embed chrome on layout or size changes. C lays out all geometry within
  `plotRect(width, height, insets)`. C's seven `STAGE_VIEWPORTS` are regression fixtures. D's measurements are
  authoritative at runtime.

### 8. Adapting and displaying a payload

- B writes identical ordered warnings (IDs and text) in `metadata.warnings` and top-level `warnings`. D consumes
  top-level `warnings` once and reads the deliberate-demo note only from `metadata.deliberate_demo`. For stationary
  payloads `k = len(levels)` and `levels[i].level == i`. Every per-level vector in convergence, point sampling and
  box results has length `k`. Each of the three energy rows is aligned by that same index. An unmeasured order or
  reference retains its null slot.
- D sets `Lab1dModel.identity = requestKey(route, query)` of the displayed payload. The stage exposes it in
  `data-scene-ready` only when the ready model is drawn at a positive size, otherwise the attribute is empty. D sets
  `PotentialModel.asymptoteLabel = null` for M2 payloads, which have no asymptote field. Use the supplied per-level
  classification and wall kinds. Samples at the plot edges do not establish asymptotic values.
- D's adapter supplies display strings for metric and series units. It maps `hartree` → `Ha`, `hbar/hartree` →
  `ħ/Eₕ`, `bohr^-1/2` → `bohr⁻¹ᐟ²`, and `bohr^-1` → `bohr⁻¹`. `bohr` and unmapped strings pass through, and null
  means unitless. C prints these once and applies the observable rules above using display-unit comparisons. For an
  evolution C infers Crank–Nicolson from the presence of the `time_step` trust row (including an OK row),
  split-operator from its absence. The wire scheme stays in `metadata.scheme`.
- `[data-headline=<id>]` carries `data-value=String(metric.value)`. Visible values and references use
  `formatMetricValue` (four decimals at zero or for magnitudes in [0.001, 1000), four significant digits in
  exponential notation otherwise). Each chip includes its label, unit when present and
  `（<reference_kind> <reference>）` when it has a reference. In the inspector the summary table stays mounted inside
  the 图表 panel even while that panel is hidden. Only chart cards mount on tab activation. In the full lab, D gives
  the table and the stage SVG's `aria-describedby` the same ID, `lab1d-summary-table`. Before a model arrives an
  empty-state element holds that ID. In an embed, the inspector is absent and D omits the stage's optional
  `describedBy`.

### 9. Static availability and shared web exports

- D exports `hasStaticEntry(key: string): boolean` from `web/src/api/capability.ts` (membership in the installed
  manifest, false in live mode) and the request-key regex `REQUEST_KEY` from `web/src/api/staticCatalog.ts`.
- On a static miss D keeps the requested selection and hash and skips the payload fetch. It passes
  `model: null, status: 'error'` to the stage, which draws an empty plot with `data-scene-ready=""`. The shell shows
  `span[data-status="unavailable"]`. Both the status chip and the controls' `notPrecomputed` message show
  `NOT_PRECOMPUTED_DETAIL` verbatim followed by 「最近的预计算组合：…」, or 「目录没有收录这个一维实验。」 when the experiment itself was
  omitted. C suppresses the generic 「一维数据载入失败」 on the empty stage for `model: null, status: 'error'`. D passes
  `errorText: null` on a static miss. The inspector uses a neutral empty state in that case and shows
  request-failure wording when D supplies actual failure text.
- C owns the shared, coverage-gated test module `web/src/test/lab1dFixtures.ts` (D may import it) and exports
  `LegendFrame` with an optional `className` from `web/src/components/Legend.tsx`. D's SVG download uses C's
  `serializeStageSvg(svg)` and `stageSvgFileName(experimentId, now = new Date())` from `exportSvg.ts`, with `:` in
  the ISO timestamp replaced by `-`.

### 10. Textbook links, navigation and ownership

- E owns `tests/test_textbook.py::deep_link_problems(deep_link: str) -> list[str]`. It validates both figure-link
  grammars, dispatches `mode=lab1d` to `lab1d_deep_link_problems` and returns `[]` on success. For 1D figures E uses
  the Python catalogue's parameter order and static values, and checks a stationary level against
  `level_count_for(exp, values)` for that combination.
- F's mirror test compares D's exported `LAB1D_FIXED_KEYS` in `web/src/state/urlState.ts` with E's
  `(*LAB1D_LEADING_KEYS, *LAB1D_TRAILING_KEYS)`. The leading tuple is `("embed", "mode", "exp")`, the trailing tuple
  is `("level", "frame", "view", "ov")`. The actual link inserts the experiment's parameter keys between them. A
  textbook figure omits `embed` and its iframe adds `embed=1`.
- E owns the capability passages in `docs/index.md` at the planning baseline's lines 9, 43 and 59. F owns the
  corresponding README capability sentence at line 19.

E uses these exact `mkdocs.yml` nav titles under 教材, between chapter 11 and the appendices. F copies each title and
path into `TEXTBOOK_CHAPTERS` in `GuideDialog`.

| Nav title | Chapter path under `textbook/` |
|---|---|
| 12 网格上的薛定谔方程：无限深势阱 | `12-grid-infinite-well.md` |
| 13 谐振子：网格误差与盒子误差 | `13-harmonic-oscillator.md` |
| 14 有限深势阱：禁区、盒态与跳变势 | `14-finite-well.md` |
| 15 从定态到波包：拍频与 Crank–Nicolson | `15-wave-packets.md` |
| 16 双势阱：隧穿就是拍频 | `16-double-well.md` |
| 17 势垒散射：隧穿与动量平均 | `17-barrier-scattering.md` |
| 18 周期边界与分裂算符：怎样判断结果可信 | `18-periodic-split-operator.md` |

### 11. Values shared by §6, builders and textbook pins

| Experiment and setting | Quantity | Verified value and caption precision |
|---|---|---|
| `ring`, complex, N = 64 | Edge current relative to m/(2π), for m = 1, 2, 3 | −0.161%, −0.641%, −1.439% (−0.16%, −0.64%, −1.44%). The m = 1 energy error is −0.08%. |
| `double-well-tunnelling`, b = 0.5 | Frame maximum of `p_right`, then its value at t = 40 | 0.99316 and 0.16757 (0.9932 and 0.1676). |
| `free-packet`, k = 2 | Shifted-CN `mean_x` at t = 12, for dx = 0.2, 0.1, 0.05 | 13.3359, 13.8328, 13.9581 (13.336, 13.833, 13.958). The analytic reference is 14. The maximum edge probability at k = 2 is ≤ 3.93e-10. |
| `finite-well`, depth = 0.5, halfwidth = 1, dx = 0.005 | Ground energy (Ha) and forbidden probability | Box 32 gives −0.226876 (−0.22688) and 0.32639. Box 8 gives −0.226852 and 0.32609. |
| `well-superposition`, states = 1-2 | `mean_x_amplitude` (bohr) | Value 0.360252, discrete dipole reference 0.360253. The continuum expression is 32/(9π²). |
| `finite-well`, box = 32, dx = 0.005 | Largest static stationary workload | 268,791 interior points summed over every solve, including the base solve. |

### 12. Caption checks and browser gates

- E registers each caption quantity under its figure and printed literal in `PART_II_FIGURE_NUMBERS` and recomputes
  it at the link's parameters, level, frame and view. Use the named metric or series and distinguish its value,
  reference and error. Context quantities (e.g. grid spacing) come from their registered settings. The
  coherent-state split-operator ⟨x⟩ deviation (about 0.015 bohr) is a chapter 18 **prose** pin on `mean_x` against
  its reference curve. The diagnostics headlines describe norm and energy.
- F checks one ready embed per Part II chapter, including the visible warning strip on `free-packet&k=4&dx=0.2`.
  Check each registered `headline` or `DRAWN_KINDS[view]` quantity against **visible stage text** for that quantity
  at the linked state. Omit figure labels and cross-references (`图 N.k`), SVG `title`/`desc`, and hidden text. For a
  context quantity retained in the caption, check its labelled setting on the visible stage. E moves context that
  the embed cannot show into the chapter body. Each headline's centre must hit the stage SVG in the real iframe.
- Parse the printed numbers, normalize U+2212 minus to ASCII minus and accept a leading plus. Round a candidate to
  the caption's own precision using its notation (fixed decimals, or the mantissa precision in scientific notation).
  For a percent, compare in percentage units, multiplying a displayed fraction by 100. Thus stage `0.1573` can
  satisfy caption `15.73 %`. Use raw `data-value` to identify and diagnose a headline. Visible text supplies the
  evidence of readability. A label that has already discarded digits needed by the caption must gain a visible label
  at sufficient precision or E must adjust the caption and its registry together.
- F registers `the 1D stage draws the infinite-well levels from the committed fixture` in `web/e2e/slice.spec.ts`,
  `REQUIRED_VISUAL_TESTS` and the AST screenshot manifest. The target is `.qv-stage svg[role="img"]`, the Docker
  baseline is `lab1d-infinite-well-levels.png`, and the visual gate requires **9 tests** in total.
