# 第 21 章 Yukawa 屏蔽势与球形有限深势阱

纯库仑势 $-Z/r$ 拥有特殊的 $SO(4)$ 动力学对称性，使得同主量子数 $n$ 的 $2s$ 与 $2p$、$3s$ 与 $3p, 3d$ 严格简并。一旦势场偏离纯 $1/r$——例如等离子体或固体中的电荷屏蔽（Yukawa 势），或者短程核力模型中的球形有限深势阱——偶发简并立刻解除，束缚态总数也从无穷多变为有限个，甚至在浅阱下完全消失。

## 学习目标 {#goals}

读完本章，你应当能够：

- 解释 Yukawa 屏蔽势 $V(r)=-Z e^{-\mu r}/r$ 为什么打破 $2s/2p$ 简并并给出 $E_{2s} < E_{2p}$ 的物理顺序。
- 识别随屏蔽增强或角动量增大时束缚态越过 $E=0$ 阈值变成箱态（`box`）的现象。
- 用超越方程 $k\cot(ka)=-\kappa$ 计算球形有限深势阱的 $\ell=0$ 束缚态能量，并验证三维浅阱无束缚态阈值 $V_0 a^2 < \pi^2/8$。

## Yukawa 势与偶发简并破缺 {#yukawa-splitting}

在 Yukawa 屏蔽势

$$
V(r) = -\frac{Z e^{-\mu r}}{r},\qquad \mu > 0
$$

中，指数因子 $e^{-\mu r}$ 使远距吸引显著弱于纯库仑势，而近核处的 $-Z/r$ 奇异性与 Kato 尖点条件保持不变。由于 $s$ 轨道在原子核附近具有非零穿透概率，能感受到更深的内区吸引，而 $p, d$ 轨道被离心势垒 $\ell(\ell+1)/(2r^2)$ 推向屏蔽更强的外区，因此同一壳层内的能量顺序必然裂分为

$$
E_{2s} < E_{2p}, \qquad E_{3s} < E_{3p} < E_{3d}.
$$

在 $\mu=0.05\ \mathrm{bohr}^{-1}, Z=1$ 时，径向求解器给出的 $2s$ 能量为 $-0.081783\ \mathrm{Ha}$，而 $2p$ 为 $-0.080744\ \mathrm{Ha}$，简并裂分约为 $1.04\times 10^{-3}\ \mathrm{Ha}$。

<figure class="quviz-figure" data-lab="mode=radial&exp=yukawa&z=1&mu=0.05&ell=0&rmax=60&points=400" markdown>
**图 21.1** Yukawa 屏蔽势（$Z=1, \mu=0.05\ \mathrm{bohr}^{-1}, \ell=0$）：$1s$ 能量抬升至 $-0.451851\ \mathrm{Ha}$，$2s$ 能量为 $-0.081783\ \mathrm{Ha}$，同时近核 Kato 尖点比仍保持 $-1.000007$。
</figure>

当屏蔽参数增至 $\mu=0.1\ \mathrm{bohr}^{-1}$ 时，高角动量态的离心势垒会把整个 $\ell=2$ 通道推出负能区：$3d$ 态不再束缚，能量变为 $+0.001769\ \mathrm{Ha}$ 并被工作台标为依赖 $r_{\max}$ 的箱态。

<figure class="quviz-figure" data-lab="mode=radial&exp=yukawa&z=1&mu=0.1&ell=2&rmax=60&points=400" markdown>
**图 21.2** 强屏蔽下高角动量束缚态消失（$Z=1, \mu=0.1\ \mathrm{bohr}^{-1}, \ell=2$）：全部 4 个最低求解态均为 $E>0$ 的计算箱态（`bound_count = 0`），科学详情同时给出无束缚态告警。
</figure>

## 球形有限深势阱与三维无束缚态阈值 {#spherical-well}

考虑半径为 $a$、深度为 $V_0>0$ 的球形有限深势阱（$r\lt a$ 时 $V=-V_0$，$r>a$ 时 $V=0$）。对 $\ell=0$ 的束缚态（$-V_0\lt E\lt 0$），令 $k=\sqrt{2(V_0+E)}$、$\kappa=\sqrt{-2E}$，边界条件 $u(0)=0$ 要求阱内解只能取正弦函数 $\sin(kr)$（对应一维对称有限势阱的**奇宇称**解），在 $r=a$ 处连续匹配导出超越方程

$$
k\cot(ka) = -\kappa.
$$

与一维任意浅势阱总存在至少一个偶宇称束缚态不同，三维球形势阱因为要求 $u(0)=0$，必须满足

$$
V_0 a^2 > \frac{\pi^2}{8} \approx 1.2337
$$

才存在第一个束缚态 [@griffiths2018qm]。

<figure class="quviz-figure" data-lab="mode=radial&exp=spherical-well&depth=2&radius=2&ell=0&rmax=20&points=400" markdown>
**图 21.3** 球形有限深势阱（$V_0=2\ \mathrm{Ha}, a=2\ \mathrm{bohr}, \ell=0$）：$V_0 a^2=8 > \pi^2/8$，存在 1 个束缚态 $E_{1s}=-1.234479\ \mathrm{Ha}$，与超越方程精确根 $-1.234559\ \mathrm{Ha}$ 相差 $7.99\times 10^{-5}\ \mathrm{Ha}$，Richardson 观测阶 $1.99$。
</figure>

若把阱深降到 $V_0=0.2\ \mathrm{Ha}$（$a=2\ \mathrm{bohr}$），此时 $V_0 a^2 = 0.8 < \pi^2/8$，束缚态完全消失，所有求解出的本征值均为正能箱态。

<figure class="quviz-figure" data-lab="mode=radial&exp=spherical-well&depth=0.2&radius=2&ell=0&rmax=20&points=400" markdown>
**图 21.4** 临界浅阱负对照（$V_0=0.2\ \mathrm{Ha}, a=2\ \mathrm{bohr}, V_0a^2=0.8 < \pi^2/8$）：三维球形势阱无束缚态，最低本征值 $E=+0.009600\ \mathrm{Ha}$ 为计算盒箱态。
</figure>

## 常见误区 {#misconceptions}

- **把一维浅势阱的结论照搬到三维**：一维任意浅吸引势总有至少一个偶宇称束缚态，但三维球形势阱的 $u(0)=0$ 边界条件排除了余弦型偶解，因此存在严格的临界深度阈值。
- **以为屏蔽势改变 Kato 核尖点**：Yukawa 势在 $r\to 0$ 时展开为 $-Z/r + Z\mu + O(r)$，领头奇异项仍是 $-Z/r$，所以 $R'(0)/R(0)=-Z$ 保持不变。

## 思考题 {#exercises}

??? question "1. 对半径 a=2 bohr 的球形有限深势阱，求出现第一个 l=0 束缚态的最小阱深"
    由 $V_{0,\min} a^2 = \pi^2/8$ 得 $V_{0,\min} = \pi^2 / (8\times 4) = \pi^2/32 \approx 0.3084\ \mathrm{Ha}$。由于 $0.2 \lt 0.3084$，图 21.4 不存在束缚态。

??? question "2. 在 Yukawa 屏蔽势中，为什么 2s 态的能量始终低于 2p 态？"
    $2s$ 轨道在原子核附近有内层极大值，能穿透到屏蔽因子 $e^{-\mu r}$ 接近 $1$ 的深吸引内区；而 $2p$ 轨道受离心势垒排斥在外区，感受到的有效吸引更弱，因此 $E_{2s} \lt E_{2p}$。

??? question "3. 为什么图 21.2 中所有 3d/4d/5d 能级都会随 r_max 增大而显著下降？"
    因为它们不是负能束缚态，而是被人为硬墙 $r=r_{\max}$ 禁闭出来的散射连续谱离散箱态，其能量近似按 $1/r_{\max}^2$ 随盒长缩减。

## 延伸阅读 {#further-reading}

- [@griffiths2018qm] 第 4 章习题与第 2 章有限深势阱的奇宇称根给出了球形势阱束缚态阈值的完整推导。
