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

(none yet)
