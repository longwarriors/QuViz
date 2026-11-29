# QuViz

**QuViz** 是一个面向量子力学教学、科学计算与浏览器原生三维可视化的早期单仓库原型。

它不把“电子云”“轨道表面”和“波函数”混为同一个对象，而是强制使用下面的计算链：

```text
Quantum state → Observable → Representation → Scene contract → GPU renderer
```

- Python 科学内核负责波函数、概率密度、相位、概率流、采样、网格与验证；
- FastAPI 通过 JSON 和紧凑 Float32 二进制协议输出语义完整的场景资产；
- React + TypeScript + React Three Fiber/Three.js 负责交互、GPU shader、相机和视觉映射；
- MkDocs Material 以教程、原理、操作指南、参考手册和 ADR 组织知识；
- `references.bib` 是引用的唯一机器可读真值源，文档构建会校验每一个引用键。

## 当前状态

当前 Alpha 基线已覆盖解析氢样轨道、实/复球谐、概率密度、相位、定态与解析含时叠加态的概率流、单一氢样本征态的分离逆 CDF 点采样，以及 $|\psi|^2$、$\operatorname{Re}\psi$、$\operatorname{Im}\psi$ 与相位平面切片；三维等值面使用自适应计算域、奇数网格和显式质量积分，API 暂时保守限制为 $n\le4$。FastAPI/QVPC/1、typed JSON Scene payload 与 React/Three.js 已端到端接线。M2 的一维 TISE/TDSE 工作台提供 5 个定态实验和 6 个演化实验。读者可用 Richardson 收敛阶和网格、盒子误差估计判断能级精度，也可用范数、能量与连续性诊断检查 Crank–Nicolson 或分裂算符推进的波包。二维与三维求解、一般叠加态采样和多电子求解器仍在路线图中。

默认 2p_z 实基态的概率流严格为零，因此“概率流线”不会伪造一张流图；该按钮可点击查看原因，旁边的显式操作会从服务端 orbital catalog 载入 `3d, m=2, complex` 示例并切换到真实概率流。

请先阅读文档中的[当前状态](docs/project/status.md)；愿景或路线图中的能力不代表今天已经实现。

## 在线教材站

教材站发布在 <https://longwarriors.github.io/QuViz/>，由 `.github/workflows/pages.yml` 在 master 更新后部署（仓库的 GitHub Pages 构建来源为 GitHub Actions）。

- 根路径是实验室的**静态教学版**。在「氢原子」三维工作台和「一维」数值工作台之间切换即可读取预计算数据。一维目录提供 49 个组合，其他实时格点上的选择会显示未预计算的原因及最近组合。本地 `quviz serve` 可计算实时目录允许的参数。
- `learn/` 按学习顺序组织公式、引用、思考题与交互图。第一部分讲氢原子，第二部分（第 12–18 章）讲一维数值求解。每章的交互图都可以一键在实验室中打开。

仓库已于 2026-09-26 从 `Atmoic-quantum-visualization` 更名为 `QuViz`（GitHub 会把旧仓库地址重定向过来，但 Pages 站点只在新地址上）。站点内部全部使用相对路径；`site_url` 在构建时由 `git remote get-url origin` 推导，发布 workflow 中则取自 `actions/configure-pages`，所以更名不需要改动构建脚本或配置。

在本地构建并按与线上相同的子路径预览。首次完整构建要预计算全部场景数据，耗时从数分钟到数十分钟不等：

```bash
uv run --locked --no-sync python scripts/build_pages.py
uv run --locked --no-sync python scripts/build_pages.py --skip-data --serve 4180
```

然后打开 `http://127.0.0.1:4180/QuViz/`。

## 项目结构

```text
QuViz/
├── src/quviz/
│   ├── physics/       # 解析态、observable、杂化
│   ├── sampling/      # 独立采样与 CDF 工具
│   ├── solvers/       # 一维网格、势、本征求解与时间推进
│   ├── lab1d/         # 一维实验目录、载荷模型与构建器
│   ├── scene/         # Scene Contract、mesh、binary transport
│   ├── api/           # FastAPI
│   └── docs/          # MkDocs 引用扩展
├── web/               # React + TypeScript + Three.js
├── docs/              # 项目、概念、教程、参考与信源审计
├── tests/             # 科学与工程测试
├── references.bib     # 引用单一真值源
├── mkdocs.yml
└── pyproject.toml
```

## 快速开始

前置条件是 Python 3.12 或 3.13、[`uv`](https://docs.astral.sh/uv/)，以及
Node.js `^22.22.2 || ^24.15.0 || >=26.0.0` 与 npm。仓库根的 `.node-version` 和
`.nvmrc` 为本地版本管理器固定 Node 22.22.2，CI workflow 也显式使用同一版本；不满足
`web/package.json` 约束时，npm 会直接拒绝安装，而不是留下一个带兼容性警告的环境。

以下命令都从**仓库根目录**执行。

### 1. 安装锁定依赖

```bash
uv sync --locked --all-groups
npm --prefix web ci --no-audit --no-fund
```

### 2. 单服务预览（推荐首次使用）

```bash
npm --prefix web run build
uv run --locked --no-sync quviz serve
```

打开 `http://127.0.0.1:8000/`。这条路径先构建 `web/dist`，随后由 FastAPI 在同一端口
托管前端和科学 API，因此只需要保持一个服务进程运行。

当前 Python wheel 和 Git source archive 都不携带 `web/dist`；从 checkpoint tag 解包后仍须
先执行上面的 `npm --prefix web ci` 与 `npm --prefix web run build`。只安装 wheel 时，
`quviz serve` 提供科学 API，但不承诺自带浏览器 UI。

- `http://127.0.0.1:8000/docs` 是由 OpenAPI schema 生成的 Swagger UI，可交互调用 API；
- `http://127.0.0.1:8000/openapi.json` 是供代码生成器和其他工具读取的原始 OpenAPI JSON；
- `http://127.0.0.1:8000/api/health` 是健康检查。

### 3. 双终端开发模式

需要前端热更新时，终端一从仓库根启动 API：

```bash
uv run --locked --no-sync quviz serve --reload
```

终端二仍从仓库根启动 Vite：

```bash
npm --prefix web run dev
```

打开 `http://127.0.0.1:5173/`。Vite 会把 `/api` 代理到端口 8000；此模式下不要把
端口 8000 的根页面误当成热更新前端。

### 4. 启动教程与参考手册

```bash
uv run --locked --no-sync python scripts/render_reference_index.py --check
uv run --locked --no-sync python scripts/render_openapi_reference.py --check
uv run --locked --no-sync mkdocs serve -a 127.0.0.1:8001
```

打开 `http://127.0.0.1:8001/`。启动服务只检查生成的参考文献索引和 HTTP schema 页是否
与各自真值源一致，不会静默改写受版本控制的文档。

## 质量检查

```bash
make check
```

Windows PowerShell 使用：

```powershell
& .\scripts\check.ps1
```

两者运行同一组 Python、类型、测试、引用、文档和前端构建门禁。最新实测结果见[当前状态](docs/project/status.md)。

也可分别执行：

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing
uv run --locked --group docs python scripts/render_reference_index.py --check
uv run --locked --group docs python scripts/render_openapi_reference.py --check
uv run --locked --group docs mkdocs build --strict
npm --prefix web run test
npm --prefix web run build
```

真实 FastAPI + 生产前端挂载的浏览器 smoke 由 `npm --prefix web run test:fullstack` 单独运行；
首次运行前安装锁定 Playwright 对应的 Chromium：
`npm --prefix web exec --no -- playwright install chromium`。
运行该 smoke 前还须已在仓库根执行 `uv sync --locked --all-groups`，测试服务器使用 `--no-sync`
以确保执行期间不会静默改动环境。
该命令在 Playwright 后审计 JSON 报告，0 tests、skip、重复/额外测试或错误测试目录都不会按绿色处理。

静态教材站的浏览器门禁要求先完成一次完整构建。之后每次运行只重建实验室与教材、复用预计算数据，并在上面的子路径下验证开场场景、表示法切换、未预计算提示、叠加态播放、深链接、嵌入模式与教材页：

```bash
npm --prefix web run test:pages
```

视觉像素门禁只在按 digest 固定的 Linux 镜像中运行（在 Windows 上 `web/playwright.config.ts` 会直接拒绝加载），需要 Docker Desktop：

```bash
pwsh scripts/visual-docker.ps1
```

只有在有意改变画面时才运行 `pwsh scripts/visual-docker.ps1 -Mode update`，并在提交前逐张人工检查重写或新增的基线。

## 关键科学约定

- 长度以普通 Bohr 半径 $a_0$ 报告；`SuperpositionState` 及其 scene/API 链路的
  有限核质量契约由无量纲 `a_mu=m_e/mu` 同时缩放空间与能量；
- `theta` 是极角/余纬，范围 `[0, π]`；
- `phi` 是方位角，范围 `[0, 2π)`；
- 复球谐遵循 SciPy `sph_harm_y` 与 Condon–Shortley 相位；
- `|ψ|²` 是相对于物理体积元 `dV` 的密度；
- 球坐标采样的概率测度包含 `r² sin(theta)`；
- 点云是从概率分布取得的重复测量样本，不是电子运动轨迹；
- 等值面是 `|ψ|² = c` 的表示，不是唯一的“轨道边界”；
- 相位由颜色承载，几何由密度承载；
- 概率流线不自动等同于实验电子轨迹。

完整约定、来源等级和已确认纠错见 MkDocs 文档的“信源与审计”部分。

## 项目命名

仓库和产品名使用 **QuViz**；Python distribution name 同样写作 `QuViz`，导入包保持符合 Python 规范的：

```python
import quviz
```

## License

MIT
