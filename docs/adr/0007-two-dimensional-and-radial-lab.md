# ADR-0007：二维、球对称径向与受控三维求解实验室

- 状态：Accepted
- 日期：2026-11-30

## 背景

在 M2 交付一维数值实验室（[ADR-0006](0006-one-dimensional-lab.md)）之后，M3 需要将 QuViz 的数值计算与教材扩展到球对称径向问题、二维含时波动力学（双缝干涉与散射）以及受控三维笛卡尔求解。与一维相比，核心挑战有三项：裸库仑 $-Z/r$ 原点奇异性不能用任意截断势阱掩盖；二维双缝与散射需要真正开放的吸收边界而非周期绕回或硬墙反射；二维 61 帧复波函数在 GitHub Pages 1 GB 静态站点预算内需要紧凑、双端受检的二进制线协议。

## 决策

1. **静态兼容路由命名**：沿用静态请求键正则 `^/api/[a-z-]+/[a-z-]+(?:\?\S*)?$`（不含数字），新增 `/api/radial/catalog`、`/api/radial/stationary` 以及 `/api/two-d/catalog`、`/api/two-d/stationary`、`/api/two-d/evolution`、`/api/two-d/field`。静态目录规格升级为 `quviz-static-spec/3`，加入 `radial` 与 `two_d` 节；`quviz export-static` 仍通过 ASGI 逐字回放前端请求枚举器生成的键。
2. **无截断指数径向映射**：球对称径向方程 $-\tfrac{1}{2}u'' + \bigl[V(r) + \tfrac{\ell(\ell+1)}{2r^2}\bigr]u = Eu$ 使用对偶胞质量权 $M_j = \tfrac{1}{2}(r_{j+1}-r_{j-1})$ 构造实对称三对角哈密顿量，对库仑与 Yukawa 势采用指数映射在核附近加密格点，**禁止**对 $-Z/r$ 做原点硬截断；硬截断仅作为门禁负对照保留。每个径向能级强制核对内部节点数 $= k$，对 $\ell=0$ 报告 Kato 尖点比 $R'(0)/R(0)$，并给出 $N/2 \to N \to 2N$ Richardson 收敛阶与盒长误差。
3. **复吸收势（CAP）与精确离散吸收账本**：开放边界演化采用多项式复吸收势 $W(\mathbf{r}) \ge 0$（内域严格为零），并用精确半步指数权追踪累计吸收范数，保证离散守恒残差 $|N(T) - N(0) + \mathrm{Absorbed}(T)| \le 10^{-11}$，同时在出射监测面报告回流比。双缝实验在探测屏处以精确 Fourier 导数积分法向概率流 $\Phi(y) = \int_0^T j_x(x_{\mathrm{screen}}, y, t)\,dt$，并自动计算单缝经典和 $\Phi_A + \Phi_B$ 对比。
4. **二维简并子空间对称定标**：二维定态求解器禁止按 ARPACK 任意向量顺序标记简并能级，必须在简并子空间内以离散角动量 $L_z$（复基）或反射 $(P_x, P_y)$（实基）完全裂分；若所选对称算符无法裂分或截断破坏简并壳层，则 fail-closed 拒绝。
5. **受控三维笛卡尔求解器的显式边界**：`quviz.solvers.cartesian3d` 采用精确 3D DST-I 动能预条件 LOBPCG 与 3D Strang FFT + CAP，仅用于光滑非可分离三维势；硬上限为定态每轴 48、演化每轴 64、400 步，且拒绝原点奇异势。裸库仑问题一律由径向求解器处理。
6. **`QV2D/1` 紧凑二进制线协议与无 WebGL 二维工作台**：`/api/two-d/field` 输出 `application/vnd.quviz.field-2d`（响应头 `X-QuViz-Format: QV2D/1`），32 字节小端固定头后逐帧存储 `float32` 密度峰值、`uint16` 归一化密度、`uint8` 相位与降采样 `float32` 概率流 $(j_x, j_y)$，由跨语言黄金向量 `tests/fixtures/qv2d_golden.{bin,json}` 双向钉死。前端径向工作台用纯 SVG、二维工作台用 HTML5 Canvas `ImageData` + SVG 叠加层并复用共享相位色轮，均不依赖 WebGL。

## 原因

- 对偶胞质量权令数值内积与物理梯形积分恒等至 $10^{-14}$，同时保持三对角对称性与稳定二阶收敛。
- 61 帧 $128\times 128$ 浮点数组原始 JSON 体积超过 40 MB，而 `QV2D/1` 压缩至 3.12 MB 原始字节（gzip 后约 1.99 MB），使全部 8 组二维静态组合（约 19 MB）与 16 组径向组合（约 0.3 MB）合并后整站仍远低于 GitHub Pages 1 GB 限制。

## 后果

- 静态目录从 1,292 个请求增至 1,326 个（新增 17 个径向键与 17 个二维键）。
- 工作台切换器扩展为「氢原子 / 一维 / 径向 / 二维」四段，支持 `#mode=radial` 与 `#mode=lab2d` 深链接及教材嵌入图。
- 教材扩展至第三部分（第 19–24 章），所有嵌入图均通过 `tests/test_textbook.py` 校验落在静态预计算目录内。
