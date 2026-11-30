# QuViz M3：吸收边界、球对称径向求解与二维数值实验室设计规格

- 日期：2026-11-30（v1 草案，基于四组 M3 数值探针实测数据起草）
- 状态：设计审定稿（等待用户切回 Codex 账号后按包委派实现；推送、合并与发布均核对 GitHub CI）
- 分支：`feat/m3-2d-radial-lab`（已变基至 `master` @ `82c695f`）
- 实证输入：
  - `design/handoffs/m3-probes/probe_cap.py`（CAP 标定与吸收连续性账本）
  - `design/handoffs/m3-probes/probe_radial_coulomb.py`（均匀/二次/指数 Sturm–Liouville 径向求解、硬截断/软核负对照、Yukawa 屏蔽势）
  - `design/handoffs/m3-probes/probe_2d_lab.py`（2D Strang FFT vs ADI CN、双缝时间积分通量屏图、2D 简并子空间、静态载荷体量）
  - `design/handoffs/m3-probes/probe_3d_budget.py`（受控 3D 笛卡尔网格性能/精度边界与裸氢对照）
- 位置说明：置于 `design/specs/` 而非 `docs/`，因为 `tests/test_mkdocs_system.py` 要求 `docs/**/*.md` 全部入导航。

---

## 1. 目标与成功标准

对照 [docs/project/roadmap.md](../../docs/project/roadmap.md) 的 **M3：2D、径向与受控 3D 求解**：
> 顺序为 2D 波包/双缝/散射、球对称径向 Coulomb，再到确有必要的 3D Cartesian 网格。每一步都要求盒长、分辨率、吸收边界和收敛报告；不以更大的网格掩盖错误的边界条件。

### 成功标准

1. **吸收边界核心（`quviz.solvers.cap`）**：
   - 提供 1D / 2D 多项式复吸收势（CAP）$V_{\mathrm{cap}} = -i W$、反射/回流监测与精确离散吸收连续性账本；
   - CN + CAP 局部与全局吸收账本闭合至 $\le 10^{-12}$（探针实测局部 $6.22\times10^{-15}$、全局 $1.11\times10^{-13}$）；
   - Strang 分裂 + CAP 离散指数衰减账本闭合至 $\le 10^{-12}$（探针实测 $4.6\times10^{-14}$），物理梯形损耗积分呈二阶收敛（探针实测 2.000）。
2. **球对称径向求解器（`quviz.solvers.radial`）与关闭 `quality-gates.md` 待办项**：
   - 采用映射网格上的守恒有限体积对称三对角 Sturm–Liouville 离散，彻底消除 Coulomb 原点硬截断误差；
   - 直接将 `docs/reference/quality-gates.md` 中 `🕒 Coulomb 原点不能用任意深势阱硬截断` 翻为 `✅`，附带硬截断负对照门禁与解析 `quviz.physics.hydrogenic` 独立参照（能级、$\langle r\rangle$、$\langle r^2\rangle$、节点数 $n-\ell-1$、Kato 尖点 $-Z$、二阶 Richardson 收敛阶）；
   - 支持裸 Coulomb、Yukawa 屏蔽势（展示 $2s<2p$ 退简并及盒态判别）与球形有限势阱。
3. **二维数值核心（`quviz.solvers.grid2d`, `eigen2d`, `propagate2d`）**：
   - 统一 2D Dirichlet/周期网格契约（坐标、权重、内积、Laplacian、波数）；
   - 2D 定态求解与简并子空间对称性定标（在 2D 谐振子简并子空间内对角化离散 $L_z$ 或 $(P_x, P_y)$ 宇称，不按本征向量下标命名）；
   - 2D Strang FFT 推进器 + CAP + 2D 概率流 $\mathbf{j}=(j_x,j_y)$ + 时间积分法向通量探测屏 $\Phi(y)=\int_0^T j_x(x_s,y,t)\,dt$，支持自由波包、双缝干涉（含单缝经典和对照与 Fraunhofer 条纹参照）与势垒散射。
4. **受控 3D Cartesian 数值核心（`quviz.solvers.cartesian3d`）**：
   - 基于探针 4 实证边界，提供严格预算护栏内的 3D Dirichlet `eigsh`（$N \le 48$）与 3D 周期 Strang FFT + CAP（$N \le 64$），面向光滑非可分离三维势；明确拒绝/警示将均匀 3D 笛卡尔网格用于裸 Coulomb 核势（探针实测 $64^3$ 误差 $0.02545$ Ha，比 2 ms 径向求解差 30,000 倍）。
5. **API、紧凑二进制传输（`QV2D/1`）、静态导出（`quviz-static-spec/3`）、工作台与教材 Part III**：
   - 新增纯小写无数字路由族 `/api/radial/*` 与 `/api/two-d/*`（遵循 `staticCatalog.ts` 的 `REQUEST_KEY` 语法）；
   - 2D 演化帧采用跨语言黄金向量钉扎的紧凑二进制格式 `QV2D/1`，控制静态站整站体积在 ~400–450 MB（远低于 GitHub Pages 1,024 MB 上限）；
   - 教材新增 Part III（第 19–24 章）及可交互图与物理审校；
   - 全量本地门禁与 GitHub Actions CI（含 `web-visual` 容器基线）全绿。

---

## 2. 探针实测基线汇总（2026-11-29 / 11-30 本机实测）

| 探针 | 关键测量指标 | 设计含义 |
|---|---|---|
| `probe_cap.py` | CN+CAP 局部残差 $6.22\times10^{-15}$、全局平衡 $1.11\times10^{-13}$；Strang 阶 $2.000/2.017$；$L_{\mathrm{cap}}=20, p=3, \eta=2\text{–}6$ 时 $k_0=2$ 内域 $L^2$ 误差 $1.5\times10^{-5}$ | CAP 默认 $p=3$，必须同时报告内域残余与出射端回流比，严禁把吸收损耗误报成“范数漂移” |
| `probe_radial_coulomb.py` | 指数映射 `B2` ($r_0=0.1$) $N=1600$ 仅需 **2.08 ms**：1s 误差 $-8.45\times10^{-7}$ Ha（比均匀网格好 207×），Kato 尖点 $-1.0000$，阶 $2.00$；0.25 bohr 硬截断给 1s 带来 $+0.02666$ Ha 不可消除偏差；Yukawa $\mu=0.1$ 时 $E_{2p}-E_{2s}=0.003394$ Ha 且 $3d$ 越过连续谱门槛成为盒态 | 径向主求解器采用指数映射守恒三对角格式，并保留均匀网格与硬截断作教学负对照 |
| `probe_2d_lab.py` | 2D Strang FFT 比 PR-ADI 快 **4.4×**（$256^2$ 100 步 0.126 s vs 0.557 s）且自由波包误差 $10^{-15}$；$384^2$ 双缝 400 步 1.12 s，条纹间距 8.22 vs Fraunhofer 8.38 bohr，可见度 0.9524，与 $A+B$ 相对 $L^1$ 差 52.7%，出射端回流 $4.5\times10^{-6}$；$129^2$ 2D 谐振子 `eigsh` 62 ms；61 帧 $128^2$ 打包二进制 **3.12 MB 原始 / 1.99 MB gzip** | 2D 演化首选 Strang FFT + CAP；2D 静态资产必须走紧凑二进制 `QV2D/1`，否则 20 个组合会超过 250 MB |
| `probe_3d_budget.py` | $64^3$ 3D FFT 100 步 0.37 s（90 MiB）；$48^3$ 3D 谐振子 10 态 `eigsh` 1.95 s；$64^3$ 笛卡尔裸氢 1s 误差 $+0.02545$ Ha（30,000× 劣于径向求解） | 3D 笛卡尔求解严格限于光滑势与预算护栏内，先作为科学内核与基准验证交付，不冒充裸氢求解器 |

---

## 3. 关键架构决策（D1–D16）

| # | 决策 | 理由 |
|---|---|---|
| D1 | 沿用电子原子单位（$\hbar=m_e=1$，bohr / Ha / $\hbar/E_h$），后缀 `_bohr` / `_hartree` / `_au` | 与 M0R/M1/M2 及附录 B 保持单一单位真值源 |
| D2 | 路由族命名为 `/api/radial/{catalog,stationary}` 与 `/api/two-d/{catalog,stationary,evolution,field}` | 遵循 `staticCatalog.ts:105` 的 `REQUEST_KEY` 正则（两段纯小写字母加连字符、禁止数字） |
| D3 | 径向映射网格采用守恒有限体积对称三对角形式，质量权重取精确对偶胞宽 $M_j = \frac{1}{2}(r_{j+1}-r_{j-1})$ | 在保持 $M^{-1/2}KM^{-1/2}+V$ 实对称三对角和 $O(h^2)$ 二阶收敛的同时，令离散内积与物理 $r$ 轴复合梯形规则精确一致（范数误差从 $O(h^2)$ 直接降至机器精度 $\sim 10^{-15}$） |
| D4 | 径向默认采用指数映射 $r(\xi)=r_0(e^{\alpha\xi}-1)$（默认 $r_0 = 0.1/Z$），保留 `uniform` 与硬截断对比实验 | $r_0 \propto 1/Z$ 保证高 $Z$ 态核区精度协变；同时直观呈现“为什么不能用硬截断或粗糙均匀网格算 Coulomb” |
| D5 | CAP 统一采用多项式吸收层 $W(d)=\eta(d/L_{\mathrm{cap}})^p$（默认 $p=3$），演化的“范数”诊断与“吸收账本”分离报告 | 非厄米 CAP 本身必然吸收概率，因此不能把 $1-N(t)$ 标成错误；真正检验数值正确性的是**吸收平衡残差** $|N(t)-N(0)+\text{Absorbed}(t)|$ 与**出射端回流比** |
| D6 | 2D 演化默认使用 2D Strang FFT 分裂算符 + CAP（周期边界 + 吸收边框） | 探针实测比 ADI CN 快 4.4 倍、零自由色散误差，且在 256² 下 400 步仅需 0.39 s，适合本地实时交互 |
| D7 | 2D 双缝屏图使用**时间积分法向概率通量** $\Phi(y)=\int_0^T j_x(x_s,y,t)\,dt$，同时返回单缝对照 $\Phi_A+\Phi_B$ 与 Fraunhofer 估算 | 真实粒子探测器累积到达屏面的概率流而非单帧快照；与经典和并排对比是教学核心 |
| D8 | 2D 简并定态子空间按对称算符定标（复基对角化离散 $L_z$，实基对角化 $(P_x, P_y)$ 宇称），相邻非对称保护间隙 $<10^{-8}$ Ha 时 fail-closed | 满足 `quality-gates.md` 禁止按任意本征向量下标命名的硬门禁 |
| D9 | 2D 演化场使用紧凑二进制协议 `QV2D/1`（`application/vnd.quviz.field-2d`），结构为 32 字节固定头 + 每帧 `[float32 scale, uint16[Nx*Ny] density, uint8[Nx*Ny] phase, float32[16*16*2] current]`，元数据/诊断/屏图仍走 JSON sidecar | 类似 `QVPC/1`，有跨语言黄金向量双向测试；61 帧 $128^2$ 仅 3.12 MB，保证静态站 20 个组合只增 ~62 MB，距 1 GB 上限留足 >550 MB 余量 |
| D10 | 静态规格升级为 `quviz-static-spec/3`，新增 `radial` 与 `two_d` 节；`manifest` 维持 `quviz-static/1`（已原生支持 `.bin`） | 沿用 ASGI 逐字回放、`inputs.json` 指纹防陈旧与零后端 Pages 传输层 |
| D11 | 受控 3D Cartesian 求解器（`quviz.solvers.cartesian3d`）在 M3 作为严格门禁的 Python 数值内核交付，明确拒绝裸 Coulomb 原点奇异势 | 尊重探针 4 的成本/精度证据，不为了“有 3D 按钮”而塞入慢且不准的 3D 网格界面 |
| D12 | 2D 工作台舞台使用 2D `<canvas>`（ImageData 栅格热图/相位，不依赖 WebGL）叠加 SVG 坐标轴、势垒轮廓、探测屏曲线与概率流箭头；径向工作台纯 SVG | 不增加 WebGL 上下文；2D 相位色轮直接复用 `web/src/scene/sliceColor.ts` 的 `#46fafa` 锚点 |
| D13 | 工作台切换保持严格隔离：切到径向或二维时卸载三维 WebGL，零跨工作台请求 | 保持既有 3D/1D 视觉、fullstack、Pages 门禁台账不变 |
| D14 | 实时工作量守卫在任何求解前执行并返回中文 422：径向内点数和 $\le 4\times 10^5$；2D 定态 $N_x N_y \le 25,000$；2D 演化 $N_x N_y \times \text{steps} \le 4\times 10^7$；3D 笛卡尔 $N \le 48$（定态）/ $N \le 64$（演化） | 保证本地实时计算 < 2 s 且防止 OOM |
| D15 | 教材 Part III 采用扁平文件 `docs/textbook/19-*.md` … `24-*.md`，沿用 `quviz-figure` 注册表与数值钉复算门禁 | 遵循 `tests/test_textbook.py` 非递归扫描规则，不破坏已有第 0–18 章编号与 URL |
| D16 | 所有开发按模块拆分为独立可验小包，每包由 Codex（`--sandbox workspace-write`）实现、主审复核 diff 与本地门禁，每次推送后核查 GitHub CI 全绿 | 控制单次变更风险，确保 `master` 与功能分支持续可验证 |

---

## 4. 模块化分包实现路线（Codex 委派清单）

| 包号 | 名称 | 核心交付文件 | 门禁验收标准 |
|---|---|---|---|
| **M3-P1** | 吸收边界核心（CAP） | `src/quviz/solvers/cap.py`、`tests/test_cap.py` | 1D/2D 多项式 CAP 校验、CN 离散吸收连续性残差 $\le 10^{-12}$、Strang 吸收账本二阶收敛与回流比负控 |
| **M3-P2** | 球对称径向求解器 | `src/quviz/solvers/radial.py`、`tests/test_radial_solver.py`、`docs/reference/quality-gates.md`（翻绿 Coulomb 原点条目） | 对偶胞宽质量权重、指数/均匀映射、裸氢对照 `hydrogenic.py`（$E,\langle r\rangle,\langle r^2\rangle$, 节点, Kato 尖点）、硬截断负控、Yukawa 退简并与球形势阱 |
| **M3-P3** | 2D 数值求解内核 | `src/quviz/solvers/grid2d.py`, `eigen2d.py`, `propagate2d.py`、`tests/test_two_d_solvers.py` | 2D 网格契约、2D 谐振子简并 $L_z$/宇称定标、2D 自由波包、双缝时间积分通量屏图与经典和对照、势垒散射、CAP 吸收账本 |
| **M3-P4** | 受控 3D 笛卡尔内核 | `src/quviz/solvers/cartesian3d.py`、`tests/test_cartesian3d.py` | 3D Dirichlet `eigsh` 与 3D Strang FFT+CAP、严格尺寸/预算护栏、裸 Coulomb 拒绝负控与 3D 谐振子收敛检验 |
| **M3-P5** | 径向 & 2D 实验目录、API 与 `QV2D/1` 二进制契约 | `src/quviz/lab_radial/`, `src/quviz/lab2d/`, `src/quviz/api/radial.py`, `src/quviz/api/two_d.py`, `tests/fixtures/qv2d_golden.*` | `/api/radial/*` 与 `/api/two-d/*` 路由、OpenAPI 同步、工作量 422 守卫、`QV2D/1` 跨语言黄金向量、静态规格升 `/3` |
| **M3-P6** | 前端径向 & 2D 工作台、深链接与静态传输 | `web/src/api/qv2d.ts`, `radialContract.ts`, `twoDContract.ts`, `web/src/components/lab2d/`, `web/src/components/radial/` | vitest 覆盖率 90/85/90/90 闩锁、TS `QV2D/1` 解析器黄金校验、2D Canvas+SVG 渲染、静态能力覆盖层、零跨台请求 |
| **M3-P7** | 教材 Part III（第 19–24 章）与全栈/Pages/视觉集成 | `docs/textbook/19-*.md` … `24-*.md`、`docs/adr/0007-two-dimensional-and-radial-lab.md`、`web/e2e/`、`web/fullstack-e2e/`、`web/pages-e2e/` | 物理审校、数值钉复算、`build_pages.py` 整站 < 500 MB、Docker 视觉基线与 GitHub CI 全绿 |
