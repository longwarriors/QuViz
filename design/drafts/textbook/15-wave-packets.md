# 第 15 章 从定态到波包：拍频与 Crank–Nicolson

前面三章都在求定态。这一章让时间走起来：先叠加两个已知的定态，看密度怎样随相对相位改变；再让一个自由波包向右运动，用 Crank–Nicolson 一步一步推进。
要判断它走得对不对，我们需要两样东西：用 Fourier 变换写出的解析参照，以及逐个时间步记下的守恒账目。

## 学习目标 {#goals}

读完本章，你应当能够：

- 从相位说明为什么定态密度不变，而两种能量的叠加会以角频率 $\Delta E/\hbar$ 产生拍频；
- 把高斯波包分解为平面波，求出它的波数展宽 $\sigma_k=1/(2\sigma_0)$；
- 推出 Crank–Nicolson 一步的幺正性，解释实验室减去能量参照 $E_{\mathrm{ref}}$ 的原因；
- 从诊断账本分别读出范数误差、能量漂移和连续性残差；
- 用网格的色散关系解释一个波包为什么能一路守恒，却赶不上解析解。

## 定态的相位 {#stationary-phase}

在选定的 $x$ 处，能量本征态 $\psi(x)e^{-iEt/\hbar}$ 是复平面上一根等长的指针。
它以角速度 $-E/\hbar$ 转动，若 $E\ne0$，每经过 $2\pi\hbar/\lvert E\rvert$ 回到原方向。
实部、虚部随之改变，指针长度的平方 $\lvert\psi\rvert^2$ 却不变。
整体能量零点的选择会改变这根指针的转速，可观测的干涉只依赖[不同项的相对相位](09-superposition-time.md#time-evolution)。

因此定态的时间胶囊写着「定态：$\lvert\psi\rvert^2$ 不随时间变化；实部与虚部按 $e^{-iEt/\hbar}$ 转动」。
要看见密度随时间运动，可以让两个空间形状不同的态以不同速度转动相位。

## 两个定态的拍频 {#beats}

取宽 2 bohr 的无限深势阱。为与正弦公式一致，本节用从一开始的波数编号：$\psi_1$ 是基态，$\psi_2$ 是第一激发态。
把两个实本征函数等权相加，在原子单位下得到

$$
\Psi(x,t)=\frac{\psi_1(x)e^{-iE_1t}+\psi_2(x)e^{-iE_2t}}{\sqrt2}.
$$

求 $\langle x\rangle$ 时，两项各自的密度都关于原点对称，乘 $x$ 积分就为零；能留下来的是干涉项。
记 $x_{12}=\langle\psi_1\vert x\vert\psi_2\rangle$，$\Delta E=E_2-E_1$，恢复 $\hbar$ 来写就是

$$
\langle x\rangle(t)=x_{12}\cos(\Delta E\,t/\hbar).
$$

对两列正弦积分得 $\lvert x_{12}\rvert=32/(9\pi^2)\approx0.3603$ bohr。由 $\Delta E=3\pi^2/8$ Ha 得周期 $16/(3\pi)\,\hbar/E_h$，
约为 $1.698\,\hbar/E_h$，也就是约 41 as。按第 12 章的符号约定，两项在左半边同号，所以 $t=0$ 的 $\langle x\rangle$ 为 −0.3603 bohr。
这与氢原子 $1s+2p_z$ 的 [Bohr 振荡](09-superposition-time.md#bohr-oscillation)可以直接对照。

实验室取同一张网格的本征向量与本征能量，给各项乘上精确的时间相位，作为推进结果的参照。
离散偶极矩阵元的绝对值是 0.360253 bohr；从实际各帧的 $\langle x\rangle$ 取最大值与最小值之差的一半，读得 0.360252 bohr。
帧时刻不必恰好落在峰顶，两者在图注所用的位数上一致。

试把第一激发态换成第二激发态。此时两个波函数都是偶函数，叠加后的密度始终左右对称，$\langle x\rangle$ 恒为零。
中心与两翼的概率却可以此消彼长，如同氢原子 $1s+3d_{z^2}$ 的「呼吸」。

<figure class="quviz-figure" data-lab="mode=lab1d&exp=well-superposition&states=1-2&view=observable" markdown>
**图 15.1** 无限深势阱基态与第一激发态的等权叠加。⟨x⟩（实线）以振幅 0.3603 bohr 来回摆动，周期 1.698 ħ/Eₕ，由两个能级之差决定，与虚线所示的精确解重合。按本书的符号约定，开始时 ⟨x⟩ 为负，密度偏向左边。这与第 9 章氢原子的 Bohr 振荡是同一个机制。
</figure>

## 波包与 Fourier 变换 {#wave-packets}

一列平面波 $e^{ikx}$ 带有确定的波数 $k$，自由能量为 $k^2/2$，但整条直线上的密度处处相同。
要让概率集中在有限的一段，可以让许多不同波数的波在这里相长，在别处相消。展开系数 $\phi(k)$ 与空间波函数彼此由 Fourier 变换给出：

$$
\psi(x)=\frac{1}{\sqrt{2\pi}}\int_{-\infty}^{\infty}\phi(k)e^{ikx}\,dk,\qquad
\phi(k)=\frac{1}{\sqrt{2\pi}}\int_{-\infty}^{\infty}\psi(x)e^{-ikx}\,dx .
$$

这个约定使 $\int\lvert\psi\rvert^2dx=\int\lvert\phi\rvert^2dk=1$。
在原子单位里动量就是波数，$\lvert\phi(k)\rvert^2dk$ 给出在这一小段动量范围内测得粒子的概率。
取位置中心为 $x_0$、密度的标准差为 $\sigma_0$ 的初态，

$$
\psi(x,0)\propto\exp\!\left[-\frac{(x-x_0)^2}{4\sigma_0^2}+ik_0x\right].
$$

$\lvert\phi\rvert^2$ 也是高斯形，以载波波数 $k_0$ 为中心，标准差 $\sigma_k=1/(2\sigma_0)$。
所以 $\sigma_0\sigma_k=\tfrac12$；把初始位置压得更窄，就需要更宽的波数范围。自由传播时各分量积累 $-k^2t/2$ 的相位，高斯积分给出

$$
\langle x\rangle=x_0+k_0t,\qquad
\sigma(t)=\sigma_0\sqrt{1+\left(\frac{t}{2\sigma_0^2}\right)^2}.
$$

中心匀速走，宽度却随时间增加，即使在精确解里也是如此 [@griffiths2018qm, ch. 2 (pp. 25--90)]。
若要问概率正从哪个截面流过，仍可用[第 8 章](08-probability-current.md#current)的流密度在一维的形式
$j=\operatorname{Im}(\psi^*\partial_x\psi)$，单位为 $(\hbar/E_h)^{-1}$。

## Crank–Nicolson {#crank-nicolson}

有了空间网格，含时方程变成 $i\,d\boldsymbol\psi/dt=H\boldsymbol\psi$。把一步两端的波函数取平均，用来算这一步的变化，得到
$(I+iH\Delta t/2)\boldsymbol\psi^{\,\mathrm{新}}=(I-iH\Delta t/2)\boldsymbol\psi^{\,\mathrm{旧}}$。
每走一步只需求解一个三对角线性方程组。这种时间离散格式最初用于热传导方程 [@crank1947]。

为什么无论步长多大，范数都能保持？把一步的算符 $U$ 放进 $H$ 的本征基，只需看三行：

$$
\begin{aligned}
H^\dagger=H&\ \Longrightarrow\ H\psi_E=E\psi_E,\quad E\in\mathbb R,\\
U\psi_E&=(I-iH\Delta t/2)(I+iH\Delta t/2)^{-1}\psi_E
=\frac{1-iE\Delta t/2}{1+iE\Delta t/2}\,\psi_E,\\
\left\lvert\frac{1-iE\Delta t/2}{1+iE\Delta t/2}\right\rvert=1
&\ \Longrightarrow\ U^\dagger U=I.
\end{aligned}
$$

分子分母互为共轭，所以每一项都只转动相位。数值相位转过的角度是 $-2\arctan(E\Delta t/2)$，精确值则是 $-E\Delta t$；
$\lvert E\rvert\Delta t$ 越大，相位误差越值得担心。实验室取初态的 $E_{\mathrm{ref}}=\langle H\rangle(0)$，
推进 $H-E_{\mathrm{ref}}I$，让主要占据的能量尽量靠近展开中心。输出各帧时精确乘回 $e^{-iE_{\mathrm{ref}}t}$，
这个共同相位对密度和 $\langle x\rangle$ 都没有影响。

一次运行含初、末两端共 121 帧，第 $f$ 帧在 $t_f=f\,t_{\mathrm{end}}/120$。
时间胶囊的「每帧 $s$ 步」指相邻帧之间要走的时间步数；逐帧看图和逐步解方程用的是不同的间隔。

## 自由波包 {#free-packet}

把计算盒壁放在 $\pm40$ bohr，初始中心 $x_0=-10$ bohr，宽度 $\sigma_0=2$ bohr。可选载波波数 $k_0=2$ 或 $4$ bohr⁻¹，
取时间步长 $\Delta t=0.005$、运行时长 $t_{\mathrm{end}}=12$（时间单位均为 $\hbar/E_h$）。
先用较小的波数，解析中心从左侧出发，末帧应在 14 bohr。

保持时间步长不动，格距从 0.2 依次减到 0.1、0.05 bohr，末帧的中心就从 13.336【待复核】走到 13.833【待复核】、13.958 bohr。
在最细的网格上，末帧宽度是 3.593 bohr，连续的自由解给出 3.606 bohr。可以从初帧看到末帧，把中心和宽度分开比较。

<figure class="quviz-figure" data-lab="mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=density&ov=ref,mean" markdown>
**图 15.2** 自由高斯波包，初始中心 −10 bohr、宽度 σ₀ = 2 bohr、载波波数 k₀ = 2 bohr⁻¹，Δx = 0.05 bohr。t = 12 ħ/Eₕ 时，数值解（实线）与解析解（虚线）几乎重合：⟨x⟩ = 13.958 bohr【待复核】，解析值 14 bohr。波包在传播中展宽，这是物理，不是误差。
</figure>

## 诊断账本 {#diagnostics}

相邻两帧之间可能发生过一次很短的越界。为使它不被漏掉，诊断曲线在每个帧间隔记录**所有时间步的最大值**。读图时可以依次问：

- 总概率是否仍为一？看 $N=\sum_j\lvert\psi_j\rvert^2\Delta x$ 与一的绝对差。
- 能量是否改变？用推进所对应的离散哈密顿量算 $\langle H\rangle$，看它相对初始值的漂移。
- 每小格减少的概率是否真的流给了邻格？在 $H-E_{\mathrm{ref}}I$ 推进的相邻两步上，用时间中点态算格边流，再求 $\Delta\rho/\Delta t+\Delta J/\Delta x$ 的残差。
  整次运行共用一个归一化尺度，因而各帧能直接比较。
- 波包是否已感到计算盒壁？在左右两端各取占全盒长度 5 % 的边带（至少三个格距），把带内概率相加。首次超过 1e-6 时，时间胶囊标出「触墙」。

本例的范数误差 $\lvert N-1\rvert$、相对能量漂移、相对连续性残差都用 1e-10 作阈值。对数坐标不能画零，低于 1e-16 的点以空心符号画在底线上。
读到这样的点时，能确定的是这项误差小于图能显示的下限。

<figure class="quviz-figure" data-lab="mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=diagnostics" markdown>
**图 15.3** 同一次运行的诊断账本，纵轴取对数。范数误差、⟨H⟩ 的相对漂移和连续性残差都在 1e-11 以下，远低于 1e-10 的阈值线；盒壁带的概率最大只有 3.9e-10，波包没有碰到计算盒壁。每个点取一帧之内所有时间步的最大值。
</figure>

## 数值色散 {#dispersion}

把 $e^{ikx_j}$ 代进三点动能矩阵，就会得到网格上的色散关系和它的斜率：

$$
E^\Delta(k)=\frac{1-\cos(k\Delta x)}{\Delta x^2},\qquad
v_g^\Delta=\frac{dE^\Delta}{dk}=\frac{\sin(k\Delta x)}{\Delta x}.
$$

对向右传播的分量，这个群速度小于连续解的 $k$。在图 15.4 的 $k_0\Delta x=0.8$ 设置下，波包的中心明显落后，
范数误差和相对能量漂移却都小于 1e-11。即使用同一网格的哈密顿量把时间推进算到精确，几乎一样的落后仍在，说明这里主导的是空间误差。
分辨率检查考虑波包动量分布的主要范围：取 $k_{\max}=\lvert k_0\rvert+3\sigma_k$，当 $k_{\max}\Delta x\gt0.5$ 就发出警告。

<figure class="quviz-figure" data-lab="mode=lab1d&exp=free-packet&k=4&dx=0.2&frame=80&view=density&ov=ref,mean" markdown>
**图 15.4** 把载波波数加倍到 k₀ = 4 bohr⁻¹，网格放粗到 Δx = 0.2 bohr，k₀Δx = 0.8。t = 8 ħ/Eₕ 时，数值波包比解析解落后 3.34 bohr【待复核】，诊断账本里的范数和能量却依然守恒：守恒不等于准确。原因是网格上的色散关系，群速度只有 sin(k₀Δx)/Δx = 3.59 bohr·Eₕ/ħ。警告带提示分辨率不足和随后的触墙，这是有意的演示。
</figure>

## 相干态 {#coherent-state}

把[谐振子的基态](13-harmonic-oscillator.md#oscillator-levels)整体平移 $x_0$，让它从静止开始，便得到一个相干态。
它在原来的势中是许多能级的相干叠加；由于能级等间距，各分量的相对相位配合得恰到好处。
解随时间保持相同的高斯形和宽度 $1/\sqrt{2\omega}$，中心则沿经典轨道 $x_0\cos(\omega t)$ 往返，正好可当作检验相位准确度的尺子。

计算盒壁设在 $\pm10$ bohr，$\Delta x=0.01$ bohr，帧间隔 $\pi/30$，一直走到 $t_{\mathrm{end}}=4\pi$。
先每帧走十步看图 15.5；第 18 章会在相同的帧时刻每帧只走一步，比较粗时间步怎样改变这场振荡。

<figure class="quviz-figure" data-lab="mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=10&view=observable" markdown>
**图 15.5** 把谐振子的基态整体平移 3 bohr，得到相干态，用 Crank–Nicolson 每帧 10 步推进。⟨x⟩（实线）与经典解 x₀cos ωt（虚线）的最大偏差只有 0.0067 bohr：波包像经典粒子一样来回摆动，形状保持不变。
</figure>

## 常见误区 {#misconceptions}

!!! warning "误区：定态里什么都不动"
    定态的密度不变，一切没有显式时间依赖的可观测量的测量统计也不变，波函数的实部和虚部却可随相位转动。
    将不同能量的定态相加，各项转过的相位差就能从密度的拍频读出来。

!!! warning "误区：范数和能量都守恒，数值解就是准确的"
    对不随时间改变的离散 $H$，Crank–Nicolson 在精确算术下同时保持范数和能量：各本征分量的权重都不变。
    图 15.4 的守恒账本很干净，波包仍落后。还应检查格距、时间步长以及可观测量与参照的差。

!!! warning "误区：自由波包越走越宽，是数值误差"
    连续解的 $\sigma(t)$ 本来就随时间增加。要估计误差，应在同一时刻把数值宽度和解析宽度比较，
    还要确认波包与计算盒壁之间仍有足够的距离。

## 思考题 {#exercises}

??? question "思考题 15.1：证明 Crank–Nicolson 的一步是幺正的"
    在厄米矩阵 $H$ 的正交归一本征基中，$U$ 也对角。每个对角元形如 $(1-ia)/(1+ia)$，其中 $a=E\Delta t/2$ 为实数。
    分子分母的模相等，所以 $U^\dagger U$ 在每个基向量上都是恒等操作，整个算符就是恒等算符。

??? question "思考题 15.2：σ₀ = 2 bohr 的自由高斯波包在 t = 12 时有多宽？"
    代入解析式，$\sigma(12)=2\sqrt{1+(12/8)^2}=2\sqrt{3.25}\approx3.606$ bohr。
    在 $\Delta x=0.05$ bohr 的计算中读到 3.593 bohr；两者都比初始宽度大。

??? question "思考题 15.3：为什么 k₀Δx 越大，数值波包跑得越慢？"
    群速度与连续值的比为 $\sin(k\Delta x)/(k\Delta x)$，从零波数向第一个布里渊区的正边界走，这个比值持续减小。
    取 $k=4$ bohr⁻¹、$\Delta x=0.2$ bohr，载波处的群速度只有 3.59 bohr·Eₕ/ħ，连续值为 4 bohr·Eₕ/ħ。

??? question "思考题 15.4：为什么高斯波包的 σ_k 等于 1/(2σ₀)？"
    先把位置和波数的中心移到零。$e^{-x^2/(4\sigma_0^2)}$ 的 Fourier 变换正比于 $e^{-\sigma_0^2 k^2}$。
    取模平方得到 $e^{-2\sigma_0^2 k^2}$，与高斯密度 $e^{-k^2/(2\sigma_k^2)}$ 比较即可读出 $\sigma_k=1/(2\sigma_0)$。

## 延伸阅读 {#further-reading}

- [第 9 章](09-superposition-time.md#interference)用干涉项推导了氢原子叠加态的拍频。
- [第 8 章](08-probability-current.md#continuity)说明了为什么局域概率的变化要和边界上的流一起核对。
- [第 13 章](13-harmonic-oscillator.md#oscillator-levels)解释了相干态所用的谐振子等间距能级。

自由粒子的平面波展开与高斯波包的构造可参见 [@griffiths2018qm, ch. 2 (pp. 25--90)]。
