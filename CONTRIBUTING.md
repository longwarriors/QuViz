# Contributing to QuViz

## 变更原则

任何新可视化都必须回答四个问题：

1. 它表示哪个量子态？
2. 它表示哪个 observable？
3. 它采用哪一种 representation？
4. 单位、坐标、归一化、近似与引用是什么？

禁止只提交“看起来像轨道”的无语义数组或图片。

## 开发环境

从仓库根目录执行：

```bash
uv sync --locked --all-groups
npm --prefix web ci --no-audit --no-fund
```

这两个命令只消费仓库已经提交的锁文件。依赖升级应作为独立变更，同时审阅 manifest 与 lockfile diff。

## 提交前

```bash
make check
```

在此之上，按改动选最小而足够的验证（本项目不依赖 CI，本地结果即最终验证）：

- **完整数据构建**的输入包括 Python 模块（`src/quviz/**/*.py`，含导出器、目录规格、场景构建与路由，以及一维实验目录与构建器 `src/quviz/lab1d/`、求解器 `src/quviz/solvers/` 和路由 `src/quviz/api/one_d.py`）、请求枚举器目录（`web/tools/**`）、前端请求构造目录（`web/src/api/**`）及两份锁文件（`uv.lock`、`web/package-lock.json`）。这些文件的路径或内容变化都会改变输入指纹。先完整构建，再跑静态站门禁：

  ```bash
  uv run --locked --no-sync python scripts/build_pages.py
  npm --prefix web run test:pages
  ```

- 其余的前端、教材或构建脚本改动复用上次的数据即可：`npm --prefix web run test:pages` 自己会以 `--skip-data` 重建实验室与教材。触及前后端接口时另跑 `npm --prefix web run test:fullstack`。
- **Docker 像素门禁**适用于改动画进画布的内容（场景组件、着色器、配色、相机），或改动一维 SVG 舞台（`web/src/components/lab1d/`）的提交。

  ```bash
  pwsh scripts/visual-docker.ps1
  ```

  `pwsh scripts/visual-docker.ps1 -Mode update` 只用于有意改变画面：重写的基线必须逐张人工检查后才能提交。

## 新增科学实现

- 先写解析极限、不变量或统计测试；
- 不手工硬编码可由通式生成的高阶轨道公式；
- 有限网格必须报告边界、间距、积分权重和收敛性；
- 采样器必须说明独立性、截断概率和验证指标；
- 改变物理或架构约定时新增 ADR；
- 新增事实性材料时更新 `references.bib` 并在正文中引用。
