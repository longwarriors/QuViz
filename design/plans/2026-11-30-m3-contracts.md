# QuViz M3 数值内核与跨模块契约（M3-P1 – M3-P4 & QV2D/1 草案）

- 日期：2026-11-30
- 依据规格：`design/specs/2026-11-30-m3-2d-radial-lab-design.md`
- 原则：所有数值模块遵循 `mypy --strict`、`ruff`、电子原子单位（$\hbar=m_e=1$，bohr / Ha / $\hbar/E_h$）、严格输入校验（拒绝 `bool`、非整数、非有限数、非法区间），以及“零 skip / `xfail_strict` / 覆盖率 $\ge 85\%$”门禁。

---

## Package M3-P1：`quviz.solvers.cap`（复吸收势与吸收连续性账本）

### 数据结构与接口

```python
@dataclass(frozen=True, slots=True)
class PolynomialCapSpec:
    """Polynomial Complex Absorbing Potential W(d) = strength * (d / width) ** order."""
    width_bohr: float          # > 0, finite
    strength_hartree: float    # >= 0, finite (0.0 allowed as negative control)
    order: int = 3             # integer in {2, 3, 4}
```

- `cap_profile_1d(coordinates: FloatArray, *, x_min: float, x_max: float, spec: PolynomialCapSpec, sides: Literal["both", "left", "right"] = "both") -> FloatArray`:
  - 要求物理内域宽为正（如 `both` 时 `2 * width_bohr < x_max - x_min`；单侧时 `width_bohr < x_max - x_min`），否则抛 `ValueError`。
  - 返回非负实数组 $W(x) \ge 0$，内域严格为 $0$，吸收层内为 $\eta (d / L_{\mathrm{cap}})^p$。
- `cap_profile_2d(x: FloatArray, y: FloatArray, *, x_min: float, x_max: float, y_min: float, y_max: float, spec: PolynomialCapSpec) -> FloatArray`:
  - 返回可加二维吸收势 $W(x, y) = W_x(x) + W_y(y)$，shape `(len(x), len(y))`，物理内域严格为 $0$。
- `cn_absorption_step_diagnostics(psi_old: ComplexArray, psi_new: ComplexArray, *, dx: float, dt: float, absorber: FloatArray, periodic: bool = False) -> CapStepDiagnostics`:
  - 用半步态 $\bar{\psi} = (\psi^n + \psi^{n+1})/2$ 计算边流 $J_{j+1/2} = \operatorname{Im}(\bar{\psi}_j^*\bar{\psi}_{j+1})/\Delta x$ 与吸收源项 $2 W_j |\bar{\psi}_j|^2$；
  - 返回 `max_local_residual`（$\max_j |\frac{\rho^{n+1}-\rho^n}{\Delta t} + D\cdot J + 2W|\bar{\psi}|^2|$）与 `absorbed_step`（$\Delta t \sum_j 2 W_j |\bar{\psi}_j|^2 \Delta x$）。
- `strang_absorption_weights(absorber: FloatArray, dt: float) -> tuple[FloatArray, FloatArray]`:
  - 返回精确半步衰减权 `first = -np.expm1(-dt * W)` 与 `last = np.expm1(dt * W)`，满足离散全局吸收平衡 $|N(T) - N(0) + \text{Absorbed}| \le 10^{-12}$。

### 门禁测试（`tests/test_cap.py`）
1. 参数校验：拒绝 `bool`、非有限、`width <= 0`、`strength < 0`、`order not in {2,3,4}`、吸收层侵占全部内域。
2. CN + CAP 局部吸收连续性残差与全局账本均 $\le 10^{-12}$；把 `W` 的符号写反或漏掉因子 `2` 的变异负控必须立即报错。
3. Strang + CAP 精确离散吸收账本 $\le 10^{-12}$，且梯形物理损耗 $\int 2W|\psi|^2 dt$ 与内域 $L^2$ 误差随 $\Delta t$ 折半呈二阶收敛（观测阶 $\in [1.85, 2.15]$）。
4. 吸收效果实证：与无反射大盒参考解对照，$k_0=2$、$L_{\mathrm{cap}}=20$、$p=3$ 时内域残余远低于硬墙反射对照。

---

## Package M3-P2：`quviz.solvers.radial`（球对称径向求解器）

### 数据结构与接口

```python
type RadialMappingKind = Literal["exponential", "quadratic", "uniform"]

@dataclass(frozen=True, slots=True)
class RadialGrid:
    """Mapped 1D radial grid on [0, r_max] with u(0) = u(r_max) = 0."""
    r_max_bohr: float          # > 0, finite
    points: int                # interior points N >= 16
    mapping: RadialMappingKind = "exponential"
    r0_bohr: float = 0.1       # > 0, finite (used only by exponential map)
```

- 属性与方法：
  - `nodes: FloatArray`（长 $N+2$，首点严格 `0.0`，末点严格 `r_max_bohr`）
  - `coordinates: FloatArray`（长 $N$，严格正内点 $r_1 < \dots < r_N$）
  - `weights: FloatArray`（精确对偶胞宽 $M_j = \frac{1}{2}(r_{j+1} - r_{j-1})$，满足 $\sum_j M_j = r_{\max} - \frac{1}{2}(r_1 + (r_{\max}-r_N))$ 且对零端函数与 `np.trapezoid` 恒等！）
  - `inner_product(u, v)` 与 `norm(u)`（使用 `weights`）
  - `kinetic_tridiagonal(ell: int) -> tuple[FloatArray, FloatArray]`：返回对称三对角 $M^{-1/2} K M^{-1/2} + \frac{\ell(\ell+1)}{2 r^2}$ 的主对角与次对角，保证矩阵实对称正定。
- 势能与求解接口：
  - `coulomb_potential(r: FloatArray, *, z: float = 1.0) -> FloatArray`（$-Z/r$，**绝不截断**）
  - `yukawa_potential(r: FloatArray, *, z: float = 1.0, screening: float) -> FloatArray`（$-Z e^{-\mu r}/r$，$\mu \ge 0$）
  - `spherical_well_potential(grid: RadialGrid, *, radius_bohr: float, depth_hartree: float) -> FloatArray`（对偶胞精确格平均，要求跳变落在节点上或明确按对偶胞重叠精确积分）
  - `hard_cutoff_coulomb_potential(r: FloatArray, *, z: float, cutoff_bohr: float) -> FloatArray`（**仅作教学/门禁负对照**，命名直白标明 `hard_cutoff`）
  - `radial_eigenstates(grid: RadialGrid, potential: FloatArray, *, ell: int, count: int) -> RadialEigenResult`：
    - 使用 `scipy.linalg.eigh_tridiagonal(..., select="i", select_range=(0, count - 1), lapack_driver="stebz", tol=tiny)`；
    - 符号约定：自内向外的首个显著值（$|u| > 10^{-9}\max|u|$）取正；
    - 节点数强检查：第 $k$ 个能级（$k=0,1,\dots$）的离散节点数必须等于 $k$（即 $n-\ell-1$）；否则抛 `ScientificComputationError`；
    - 附带 `kato_cusp_ratio`（$\ell=0$ 时用近核三点二次外推 $R(r)=u(r)/r$ 计算 $R'(0)/R(0)$，其他 $\ell$ 为 `None`）、$\langle r\rangle$、$\langle r^2\rangle$、以及 `classification`（$E < 0$ 为 `"bound"`，$E \ge 0$ 为 `"box"`）。
  - `radial_refine(...)` 与 `radial_box_error(...)`：提供与 M2 一致的 Richardson 外推、观测阶与可加盒长误差账本。

### 门禁测试（`tests/test_radial_solver.py` + 更新 `docs/reference/quality-gates.md`）
1. 裸氢 $Z=1, 2$（$1s, 2s, 3s, 4s, 2p, 3p, 3d, 4f$）独立对照 `quviz.physics.hydrogenic`：能级精度、$\langle r\rangle$、$\langle r^2\rangle$、节点数 $n-\ell-1$、Kato 尖点误差 $< 10^{-3}$、Richardson 阶 $\in [1.95, 2.05]$。
2. 对偶胞质量权恒等性：`grid.norm(u)` 与 `np.sqrt(np.trapezoid([0, |u|^2, 0], grid.nodes))` 在机器精度内相等（$\le 10^{-14}$）。
3. **硬截断负对照门禁**：验证 `hard_cutoff_coulomb_potential(cutoff=0.25)` 在网格从 $N=200$ 加密到 $N=1600$ 后，1s 能量仍滞留 $> 0.025$ Ha 的系统偏差；同步把 `docs/reference/quality-gates.md` 中 `🕒 Coulomb 原点不能用任意深势阱硬截断` 翻为 `✅`！
4. Yukawa 屏蔽势（$\mu=0.05, 0.10$）：验证 $E_{2s} < E_{2p}$、$E_{3s} < E_{3p} < E_{3d}$ 退简并、二阶收敛，以及 $\mu=0.10$ 时 $3d$ 正确判为 `"box"`。
5. 球形有限势阱：$\ell=0$ 对照解析超越方程 $k\cot(ka) = -\kappa$，并验证浅势阱 $V_0 a^2 < \pi^2/8$ 无束缚态负对照。

---

## Package M3-P3：`quviz.solvers.grid2d`, `eigen2d`, `propagate2d`

### 网格与定态（`grid2d.py`, `eigen2d.py`）
- `DirichletGrid2D` / `PeriodicGrid2D`：统一 `x_min, x_max, y_min, y_max, nx, ny, dx, dy, x, y, cell_area, inner_product, norm, laplacian(), wavenumbers()`；工作量上限护栏。
- `eigenstates_2d(grid: DirichletGrid2D, potential: FloatArray, *, count: int, sigma: float | None = None, symmetry_basis: Literal["angular_momentum", "parity"] = "angular_momentum") -> EigenResult2D`：
  - 使用确定性种子 `v0` 的 `eigsh(..., tol=1e-12)`；
  - 将间隙 $< 10^{-7}$ Ha 的能级归入简并子空间：
    - 若能通过离散 $L_z = -i(x\partial_y - y\partial_x)$（复基）或 $(P_x, P_y)$ 宇称（实基）完全裂分，则按确定性对称标签（如 `m=-1, +1` 或 `(Px=-, Py=+), (Px=+, Py=-)`）和固定相位约定排序输出；
    - 若无法裂分（如意外简并且缺乏对称算符区分），则 fail-closed 抛 `ScientificComputationError`。

### 演化与双缝探测屏（`propagate2d.py`）
- `strang_split_2d(grid: PeriodicGrid2D, potential: FloatArray, psi0: ComplexArray, *, dt: float, steps: int, absorber: FloatArray | None = None, frames: int = 61, screen_x_bohr: float | None = None, monitor_x_bohr: tuple[float, ...] = (), current_stride: int | None = None) -> EvolutionResult2D`：
  - 2D Strang FFT 分裂算符 + CAP（带 $E_{\mathrm{ref}}$ 移位或标准形式，确保精确离散吸收账本 $\le 10^{-11}$）；
  - 逐帧汇总步间最大：吸收平衡残差、内域能量漂移（无 CAP 时）、连续性残差、出射监测面回流比；
  - 若给定 `screen_x_bohr`，使用精确 Fourier 导数行计算时间积分法向通量 $\Phi(y) = \int_0^T j_x(x_{\mathrm{screen}}, y, t)\,dt$；
  - 可选输出降采样后的 2D 概率流向量场 $(j_x, j_y)$（默认 $16\times 16$ 供矢量叠加层显示）。
- 门禁测试（`tests/test_two_d_solvers.py`）：
  1. 2D 自由高斯波包：$\langle x\rangle,\langle y\rangle,\sigma_x,\sigma_y$ 与解析解吻合至 $10^{-12}$，范数/能量守恒至 $10^{-12}$。
  2. 2D 谐振子：二阶收敛，第一激发简并对精确拆出 $m \approx \pm 1$（复基）与 $(P_x, P_y) = (-,+),(+,-)$（实基）。
  3. 2D 双缝干涉 + CAP：吸收平衡 $\le 10^{-11}$，出射端回流比 $< 10^{-3}$，双缝时间积分通量与单缝经典和 $\Phi_A+\Phi_B$ 相对 $L^1$ 差 $> 0.35$，中央条纹间距与 Fraunhofer 公式误差 $< 10\%$，可见度 $> 0.85$。
  4. 2D 势垒散射：透射+反射+吸收总通量守恒校验。

---

## Package M3-P4：`quviz.solvers.cartesian3d`（受控 3D 笛卡尔内核）

- 严格硬上限：`MAX_3D_EIGEN_POINTS = 48`（每轴），`MAX_3D_EVOLVE_POINTS = 64`（每轴），`MAX_3D_STEPS = 400`；越限在分配数组前抛 `ValueError`。
- `DirichletGrid3D` / `PeriodicGrid3D`：7 点稀疏 Laplacian、3D `wavenumbers()`、`inner_product`、`norm`。
- `eigenstates_3d`（`eigsh`, `which="SA"`, 确定性 `v0`）与 `strang_split_3d`（3D `fftn`/`ifftn` + 3D CAP 吸收账本）。
- 显式科学边界测试（`tests/test_cartesian3d.py`）：
  1. 3D 谐振子定态（$N=24, 32$）检验 $E_0=1.5$、三重简并 $2.5$ 与二阶收敛趋势；
  2. 3D 位移高斯波包 100 步 FFT 推进检验范数守恒 $\le 10^{-12}$、能量漂移与精确解析轨迹；
  3. 明确测试越限网格（$N=49$ 定态 / $N=65$ 演化）与非光滑原点奇异势（含 `inf`/`nan`）在分配前即被拒。

---

## `QV2D/1` 紧凑二进制线协议草案（供 M3-P5 / M3-P6）

- 媒体类型：`application/vnd.quviz.field-2d`
- 响应头：`X-QuViz-Format: QV2D/1`
- 小端字节序（little-endian）：
  - **32 字节固定头**：
    - `magic` (4B): `b"QV2D"`
    - `version` (uint16): `1`
    - `flags` (uint16): `0`（非零保留位必须拒绝，与 `QVPC/1` 同原则）
    - `frames` (uint16), `nx` (uint16), `ny` (uint16), `current_nx` (uint16), `current_ny` (uint16), `reserved` (14B 全零)
  - **逐帧块（共 `frames` 帧）**：
    - `density_scale` (`<f4`, 4B)：该帧最大概率密度（bohr$^{-2}$）；若为 `0.0` 则整帧密度为零
    - `density_u16` (`<u2`, `nx * ny * 2` B)：`round(65535 * rho / density_scale)`
    - `phase_u8` (`u1`, `nx * ny` B)：`round(255 * (arg(psi) + pi) / (2 * pi))`
    - `current_f32` (`<f4`, `current_nx * current_ny * 2 * 4` B)：降采样网格上的 $(j_x, j_y)$
- 跨语言双向黄金向量：`tests/fixtures/qv2d_golden.bin` + `tests/fixtures/qv2d_golden.json`，Python 编码器与 TS 解析器双向钉死。
