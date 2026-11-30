# 第 23 章 二维双缝干涉与复吸收边界（CAP）

双缝实验是量子波动力学最著名的标志：单个波包穿过两条狭缝后，在远方探测屏上累积出的到达概率分布并不是“只开上缝”与“只开下缝”两条单缝曲线的经典相加，而是呈现出明暗相间的干涉条纹。但在有限的周期计算盒里模拟双缝时，如果出射波包撞上边界又从另一侧绕回，干涉条纹会被彻底污染。本章引入多项式复吸收势（CAP）及其精确离散吸收守恒账本，并在探测屏上用时间积分法向概率流定量检验双缝干涉。

## 学习目标 {#goals}

读完本章，你应当能够：

- 解释为什么开放空间散射与双缝实验必须使用复吸收势（CAP）来阻断周期边界绕回，并写出吸收连续性方程。
- 检验离散吸收守恒账本 $|N(T)-N(0)+\mathrm{Absorbed}(T)|$ 与出射监测面回流比。
- 区分双缝时间积分法向通量 $\Phi_{\mathrm{double}}(y)=\int_0^T j_x(x_{\mathrm{screen}},y,t)\,dt$ 与单缝经典和 $\Phi_A(y)+\Phi_B(y)$，并用 Fraunhofer 公式估算中央条纹间距。

## 复吸收势与吸收连续性账本 {#cap-and-ledger}

在一维与二维的周期 FFT 网格中，我们在计算盒四周宽度为 $L_{\mathrm{cap}}$ 的缓冲带内加入纯虚吸收势 $-iW(x,y)$（$W\ge 0$，物理内域严格为零）：

$$
i\frac{\partial \psi}{\partial t} = \left[-\frac{1}{2}\nabla^2 + V(x,y) - iW(x,y)\right]\psi.
$$

由此导出的局部概率守恒方程多出一个非负吸收汇项：

$$
\frac{\partial \rho}{\partial t} + \nabla\cdot\mathbf{j} = -2W(x,y)\rho \le 0.
$$

在二维 Strang 分裂步中，每个势能半步对密度施加精确的指数衰减因子 $e^{-\Delta t W}$。QuViz 在每一步用精确半步权 $1-e^{-\Delta t W}$ 与 $e^{\Delta t W}-1$ 累加吸收掉的范数 $\mathrm{Absorbed}(t)$，因此即使波包有超过三分之一的概率被边缘吸收，**内域剩余范数与累计吸收范数之和仍严格守恒至 $10^{-13}$**，而不是靠肉眼猜测“衰减看起来差不多”。

## 探测屏时间积分通量与单缝对照 {#double-slit-screen}

在双缝实验中，高斯波包（$k_0=3.5\ \mathrm{bohr}^{-1}$）从 $x_0=-8\ \mathrm{bohr}$ 射向位于 $x=0$ 的高势垒墙；墙上开有中心间距 $d=4.0\ \mathrm{bohr}$ 的两条狭缝。波包穿透后在右侧 $x_{\mathrm{screen}}=11.0\ \mathrm{bohr}$ 处经过探测屏，求解器用精确 Fourier 导数逐时间步积分法向概率流

$$
\Phi(y) = \int_0^T j_x(x_{\mathrm{screen}}, y, t)\,dt.
$$

为证明图样确实来自双路径量子相干干涉，服务端自动在完全相同的网格、初态与 CAP 下再分别计算“只开下缝”的 $\Phi_A(y)$ 与“只开上缝”的 $\Phi_B(y)$，在科学详情中把青色实线 $\Phi_{\mathrm{double}}(y)$ 与灰色虚线 $\Phi_A(y)+\Phi_B(y)$ 同框对比。

<figure class="quviz-figure" data-lab="mode=lab2d&exp=double-slit&sep=4&k=3.5&cap=on&grid=128" markdown>
**图 23.1** 二维双缝干涉 + 四周 CAP 吸收边界（$d=4.0\ \mathrm{bohr}, k_0=3.5\ \mathrm{bohr}^{-1}, N=128$）：$t=7.5\ \hbar/E_h$ 时已吸收范数 $0.3389$、内域范数 $0.6611$、最大吸收平衡残差 $1.24\times 10^{-13}$、探测面回流比仅 $9.72\times 10^{-8}$。探测屏中央条纹可见度 $V=0.916$，与单缝经典和的 $L^1$ 干涉对比度达 $0.547$，实测中央条纹间距 $4.75\ \mathrm{bohr}$（Fraunhofer 远场估算 $4.94\ \mathrm{bohr}$）。
</figure>

## 关闭 CAP 的负对照 {#cap-off-demo}

若把参数 `cap` 切换为 `off`，总范数虽然保持为 $1.0000$，但工作台会立即亮出 `cap_disabled` 警告：反射波从左边界绕回到右侧，出射波从右边界绕回到左侧，彻底破坏开放空间散射的物理边界条件。

<figure class="quviz-figure" data-lab="mode=lab2d&exp=double-slit&sep=4&k=3.5&cap=off&grid=128" markdown>
**图 23.2** 关闭 CAP 的故意对照（`cap=off`）：周期边界不再吸收出射与反射波包（`absorbed = 0`），出射监测面回流比骤增近 60 倍（$5.83\times 10^{-6}$），且左右波包相互回卷干扰。
</figure>

## 常见误区 {#misconceptions}

- **用单帧密度切片 $|\psi(x_{\mathrm{screen}}, y, T)|^2$ 代替探测器计数**：不同角度的衍射波包到达屏幕的时刻不同，真实的探测器累积响应应由穿过屏面的法向概率流对时间积分 $\Phi(y)$ 给出。
- **以为开启 CAP 就不再检查守恒**：非厄米哈密顿量只是让内域范数单调减少，但“剩余范数 + 累计吸收范数”必须依然严格等于初态范数，并且出射监测面上的回流比必须远小于 1，才能证明 CAP 既吸收干净又没有人为反射。

## 思考题 {#exercises}

??? question "1. 代入 Fraunhofer 条纹间距公式计算理论值，并解释与图 23.1 实测值 4.75 bohr 的微小差异"
    $\Delta y = \frac{2\pi}{3.5}\times\frac{11.0}{4.0} \approx 4.937\ \mathrm{bohr}$。由于屏幕距离 $L=11\ \mathrm{bohr}$ 处于有限距离过渡区且势垒墙有有限厚度 $0.8\ \mathrm{bohr}$，有效缝-屏距略短，同时入射高斯波包具有动量展宽，因而实测条纹间距略小约 3.8%。

??? question "2. 如果把双缝间距 d 增大一倍，中央干涉条纹间距会怎样变化？"
    根据 $\Delta y = \frac{2\pi}{k_0}\frac{L}{d}$，缝距 $d$ 增大一倍会使条纹间距减半，干涉条纹在探测屏上变得更密。

??? question "3. 为什么需要同时检查吸收平衡残差与出射监测面回流比？"
    吸收平衡残差只证明非厄米演化准确记账（不丢概率），但即便吸收势太陡峭把波包全部反射回来，吸收账本仍然守恒；唯有回流比也接近零，才能证实出射波确实被平稳吸收而非被边界反射。

## 延伸阅读 {#further-reading}

- [@griffiths2018qm] 第 1 章讨论了双缝干涉的概率幅叠加与经典概率相加的根本区别。
- [ADR-0007](../adr/0007-two-dimensional-and-radial-lab.md) 给出了 `quviz.solvers.cap` 吸收权与回流比门禁的精确定义。
