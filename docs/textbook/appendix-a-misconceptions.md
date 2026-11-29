# 附录 A 常见误区

这个附录把各章「常见误区」里的内容按主题集中起来，方便复习和查找。每一条先写出误区，再用一两句话给出正确的说法，
最后链接到详细讨论它的章节的「常见误区」一节。

## 局域密度与径向分布 {#density-vs-radial}

**误区**：$\lvert\psi\rvert^2$ 最大的地方，就是电子最可能出现的半径。

**正解**：$\lvert\psi\rvert^2$ 是单位体积内的概率；某个半径附近的概率要在整个薄球壳上累加，由径向分布
$P(r)=r^2\lvert R_{n\ell}(r)\rvert^2$ 给出，体积元中的 $r^2$ 让它在原子核处为零。所以 $1s$ 的 $\lvert\psi\rvert^2$
在原子核处最大，$P(r)$ 却在 $r=a_0$ 处最大。

有一段科普视频在这两种分布之间来回切换，没有稳定地标明体积元 [@floatheadphysics2025-orbitals, 06:06--10:00]。
详见[第 1 章](01-wavefunction.md#misconceptions)与[第 3 章](03-radial-nodes.md#misconceptions)。

<figure class="quviz-figure" data-lab="mode=eigenstate&n=2&l=0&m=0&basis=real&rep=slice&plane=xz&obs=probability_density" markdown>
**图 A.1** $2s$ 在 $xz$ 平面上的概率密度切片。局域密度 $\lvert\psi\rvert^2$ 在原子核处最大，在半径 $2a_0$ 的球面节点上降为零；径向分布 $P(r)=r^2\lvert R_{20}\rvert^2$ 却在 $r=(3+\sqrt5)\,a_0\approx5.24\,a_0$ 处最大。两者回答的是不同的问题（第 3 章）。
</figure>

## 节点与平均动能 {#nodes-and-kinetic-energy}

**误区**：节点越多，电子被限制得越紧，平均动能就越大；所以 $n$ 越大，平均动能越大。

**正解**：这条来自一维势阱的直觉不能搬到库仑束缚态。氢样定态满足 virial 定理 $2\langle T\rangle=-\langle V\rangle$，
于是 $\langle T\rangle=-E_n=Z^2/(2a_\mu n^2)$ Ha：$n$ 越大，节点越多，平均动能反而越小。

在实基中，节面总数是 $n-1$，这个计数本身没有错；错的是用“更局限、动能更高”来解释它。有一段科普视频借一维弦的类比
得出了相反的结论 [@floatheadphysics2025-orbitals, 05:05--06:05]；virial 定理与氢原子的能级见
[@griffiths2018qm, p. 125 (virial theorem) and ch. 4 (pp. 131--197)]。详见[第 2 章](02-hydrogen-levels.md#misconceptions)。
一维的情形见[第 13 章](13-harmonic-oscillator.md#misconceptions)：节点数排定的是总能量，平均动能是否随节点数增加，取决于势和边界条件。

## 节点不一定是平面 {#nodes-are-not-planes}

**误区**：节点都是平面，所以 $d$ 轨道都是四瓣。

**正解**：节点的个数只规定零点曲面有几个，不规定它们的形状：径向节点是球面，$d_{z^2}$ 的角向因子
$3\cos^2\theta-1$ 在 $\cos\theta=\pm1/\sqrt3$ 处为零，两个角向节点是圆锥面 [@dlmf-spherical-harmonics, eq. 14.30.3]。
所以 $3d_{z^2}$ 的等值面是两瓣加一个环，而不是四瓣。

有一段科普视频把 $d$ 轨道的角向节点主要画成平面，并把 $d$ 轨道概括成四瓣 [@floatheadphysics2025-orbitals, 21:58--24:08]。
详见[第 3 章](03-radial-nodes.md#misconceptions)与[第 6 章](06-isosurface.md#misconceptions)。

## 磁量子数不是轨道朝向 {#m-is-not-a-direction}

**误区**：磁量子数 $m$ 表示轨道的朝向，例如 $m=+1$ 就是 $p_x$。

**正解**：在复基中，$m$ 给出 $L_z$ 的本征值 $m\hbar$；$m=+1$ 态的密度绕 $z$ 轴旋转对称，没有任何朝向 $x$ 的特征。
$p_x$ 与 $p_y$ 都是 $m=+1$ 与 $m=-1$ 两个态的线性组合，都不是 $\hat L_z$ 的本征态；QuViz 在实基中把 $p_x$ 编号为
$m=1$，只是一个编号约定。

有一段科普视频用顺时针、逆时针旋转的节点帮助记住一个 $\ell$ 有 $2\ell+1$ 个态。这个图像可以帮助记住态的数目，
却不能读成 $m$ 与轨道朝向的对应 [@floatheadphysics2025-orbitals, 27:25--30:18]。
详见[第 4 章](04-real-complex.md#misconceptions)。

## 电子云不是轨迹 {#cloud-is-not-a-trajectory}

**误区**：电子云里的点是电子先后经过的位置，把它们连起来就是电子的轨迹。

**正解**：每个点都是从 $\lvert\psi\rvert^2d^3r$ 独立抽取的位置样本，点的顺序没有时间含义。定态的 $\lvert\psi\rvert^2$
不随时间变化，电子云描述的是在各处找到电子的概率，而不是电子走过的路径。

详见[第 1 章](01-wavefunction.md#misconceptions)与[第 5 章](05-electron-cloud.md#misconceptions)。

## 等值面不是边界 {#isosurface-is-not-a-boundary}

**误区**：等密度面是电子的边界，电子不会跑到曲面外面。

**正解**：教材版的等密度面只包住 90 % 的概率，另外 10 % 在曲面以外；换一个包围概率，就得到另一张曲面。
波函数在曲面外并不为零，曲面只是在某个阈值上画出的一种 representation；例如 $1s$ 包住 90 % 概率的曲面是半径约
$2.66\,a_0$ 的球面，而 $1s$ 的波函数在任何有限半径上都不为零。

详见[第 6 章](06-isosurface.md#misconceptions)。

## 颜色不是电荷 {#colour-is-not-charge}

**误区**：红色和青色表示正电荷和负电荷。

**正解**：红与青表示波函数的相位 0 与 $\pi$，在 $\operatorname{Re}\psi$ 切片里就是正负号；把整个波函数乘以 $-1$，
红青互换，物理状态不变。电子的电荷密度是 $-e\lvert\psi\rvert^2$，处处为负或为零，与颜色无关；每种画法里颜色的含义
都以图例为准。

详见[第 4 章](04-real-complex.md#misconceptions)与[第 7 章](07-phase-slices.md#misconceptions)。

## 定态也可以有概率流 {#stationary-is-not-still}

**误区**：定态的电子是静止的，概率不会流动。

**正解**：「定态」说明一切不显含时间的可观测量的统计都不随时间变化：密度 $\rho$ 不变，概率流 $\mathbf j$ 也不变；
连续性方程只要求 $\nabla\cdot\mathbf j=0$，并不要求 $\mathbf j=0$。
复基 $m\ne0$ 的定态有绕 $z$ 轴的稳定环流，流速 $\lvert\mathbf v\rvert=\hbar\lvert m\rvert/(\mu s)$（$s$ 是到 $z$ 轴的距离）；
实轨道的 $\mathbf j=0$ 也只说明概率没有净的输运，并不说明电子静止。

详见[第 8 章](08-probability-current.md#misconceptions)。

## 叠加态不是来回跳 {#superposition-is-not-hopping}

**误区**：叠加态就是电子在两个轨道之间来回跳。

**正解**：叠加态是一个波函数 $\Psi$。只要其中有能量不同的项，它们之间的相对相位就随时间变化。两个能量不同、空间上重叠的轨道相干叠加时，重叠处的密度可以随相对相位变化；例如 $(\psi_{1s}+\psi_{2p_z})/\sqrt2$ 的
$\langle z\rangle$ 以周期 $T=16\pi/3\approx16.755\,\hbar/E_h$ 连续地振荡，在任何时刻电子都不是「处在 $1s$」或「处在 $2p_z$」。
测量能量时得到 $E_1$ 或 $E_2$ 之一，概率各为 1/2；这是测量的结果，不说明电子在测量之前在两个态之间跳来跳去。
能量简并的叠加（例如 $2s+2p_z$）只随时间多出一个全局相位，密度不随时间变化。

详见[第 9 章](09-superposition-time.md#misconceptions)。

## 探测器图样不是密度照片 {#detector-image-is-not-density}

**误区**：实验直接拍到了氢原子的电子云，探测器图样就是 $\lvert\psi\rvert^2$ 的照片。

**正解**：光电离显微实验记录的是电子被电离、在电场中飞行之后打在二维探测器上的计数；在 Stodolna 等人的实验条件下，
它显示的是沿一个抛物坐标的节点结构怎样映射到探测器上 [@stodolna2013stark]。探测器图样既不是三维的，
也不能逐像素等同于原空间的 $\lvert\psi\rvert^2$。

详见[第 10 章](10-experiment.md#misconceptions)。

## 杂化轨道不是可观测量 {#hybrids-are-not-observables}

**误区**：杂化轨道是可以直接观测的实在，$sp^3$ 是唯一正确的成键图景。

**正解**：杂化轨道是同一个子空间里的另一组基，四个 $sp^3$ 杂化函数的密度之和与原来的 $2s$ 和三个 $2p$ 的密度之和相同
[@maksic1986hybridization]。在最简单的单行列式近似里，对占据轨道做任意幺正变换，总密度和总能量都不变，所以局域的键轨道
与离域的分子轨道可以描述同一个多电子态，哪一组轨道都不能单独被「拍」出来。

详见[第 11 章](11-symmetry-hybridization.md#misconceptions)。

## 格点值对了，能量不一定对 {#grid-values-vs-energy}

**误区**：网格上每个格点的值都与连续解相同，算出的能量就一定准确。

**正解**：能量取决于格点之间的弯曲程度，也就是差分公式对二阶导数的近似。无限深势阱的离散本征矢恰好是正弦在格点上的取样，
图 12.2 中，最高模的半个波长只略长于一个网格间距。差分严重低估曲率，算出的能量只有连续值的一半左右。

详见[第 12 章](12-grid-infinite-well.md#misconceptions)。

## 网格有几个点，就只有几个态 {#n-points-n-states}

**误区**：网格上的矩阵能算出任意多个能级，想要多少取多少。

**正解**：$N$ 个内点给出 $N\times N$ 的矩阵，只有 $N$ 个独立本征态。无限深势阱中，这些态的能量都低于 $2/\Delta x^2$。想要更高的能级，就要更细的网格。

详见[第 12 章](12-grid-infinite-well.md#misconceptions)。

## 谐振子的最低能量不是零 {#zero-point-energy}

**误区**：谐振子的最低能量是零，粒子可以静止在势能最低点。

**正解**：谐振子的能级是 $(n+\tfrac12)\hbar\omega$，最低的是零点能 $\tfrac12\hbar\omega$。位置被限制在势阱里，动量就不能确定为零，
动能与势能的平均值都大于零。

详见[第 13 章](13-harmonic-oscillator.md#misconceptions)。

## 节点排定的是总能量，不是动能 {#nodes-order-energy}

**误区**：节点越多，动能越大，这是一维的定理。

**正解**：一维束缚态按节点数排序的是总能量 $E$（振荡定理）。无限深势阱有 $\langle T\rangle=E$，全线谐振子有 $\langle T\rangle=E/2$，因此在这两个例子中，平均动能也随节点数增加；在第 13 章的类库仑势里，从一个节点到五个节点的各态，平均动能随能级升高而减小。
附录的[节点与平均动能](#nodes-and-kinetic-energy)对氢原子说的是同一件事。

详见[第 13 章](13-harmonic-oscillator.md#misconceptions)。

## 误差小不等于网格和盒子都够好 {#fake-accuracy}

**误区**：一个能级与精确值只差一点点，说明网格和计算盒都足够好。

**正解**：在这里，网格造成的低估与计算盒造成的高估可能大半抵消：盒半宽 3 bohr、$\Delta x=0.4$ bohr 时，谐振子
$n=3$ 能级的两项估计分别约为 $-0.166$ 与 $+0.164$ Ha，实际误差却只有 $-0.0012$ Ha（图 13.5）。要分别估计两项，才知道结果为什么准。

详见[第 13 章](13-harmonic-oscillator.md#misconceptions)。

## 禁区里也能找到粒子 {#forbidden-region}

**误区**：粒子不可能出现在势能高于它总能量的地方。

**正解**：在有限方势阱外，势能为常数，束缚态的波函数具有指数衰减的尾部。深 10 Ha、半宽 1 bohr 的有限深势阱中，三个束缚态在阱外的概率依次约为
1.6 %、6.9 % 与 20.0 %（图 14.1）。对能量确定的束缚态，位置测量仍有一定概率落在阱外。

详见[第 14 章](14-finite-well.md#misconceptions)。

## 盒态不是束缚态 {#box-states-are-not-bound}

**误区**：计算盒里算出的每个能级都是这个势的束缚态。

**正解**：在本书的有限势阱中，高于阱外势能的离散能级属于盒态，随计算盒改变而移动。无限空间中的束缚态能量低于阱外势能，尾部在两侧衰减。扩大计算盒可以检验尾部被截断的影响。

详见[第 14 章](14-finite-well.md#misconceptions)。

## 网格误差的符号说明不了来源 {#grid-error-sign}

**误区**：网格上的能量总是偏低，所以误差为正一定来自盒子。

**正解**：本书的光滑谐振子势在细网格上给出负的网格误差。势有跳变时，网格误差可正可负，同一个阱的三个束缚态就可能两正一负。
不能只凭误差的符号判断它来自网格还是盒子，要分别做网格加密和盒子加倍。

详见[第 14 章](14-finite-well.md#misconceptions)。

## 定态的相位在转 {#stationary-phase-rotates}

**误区**：定态里什么都不动。

**正解**：定态的 $\lvert\psi\rvert^2$ 与无显含时间的可观测量的统计都不随时间变化，但波函数整体乘着 $e^{-iEt/\hbar}$。当 $E\ne0$ 时，复平面上的相位随时间转动。
在本书的两态叠加中，两项都非零的位置可以从密度干涉项看到拍频（第 9 章、第 15 章）。

详见[第 15 章](15-wave-packets.md#misconceptions)。

## 守恒不等于准确 {#conservation-is-not-accuracy}

**误区**：范数和能量都守恒，数值解就是准确的。

**正解**：对本书中不随时间变化的厄米离散哈密顿量，精确算术下的 Crank–Nicolson 步进保持范数和能量；可是网格太粗或步长太大时，波包照样跑慢、摆错。
$k_0\Delta x=0.8$ 的自由波包在守恒完好的情况下落后了三个多 bohr（图 15.4）。守恒量只能排除一类错误。

详见[第 15 章](15-wave-packets.md#misconceptions)。

## 波包展宽是物理 {#spreading-is-physics}

**误区**：自由波包越走越宽，是数值误差。

**正解**：本书的初始高斯波包具有最小不确定度，位置与动量不相关。自由传播时，它的宽度按 $\sigma(t)=\sigma_0\sqrt{1+(t/2\sigma_0^2)^2}$ 增大，这是不同动量成分以不同速度传播的结果，
解析解也一样展宽。数值误差表现为与解析解的偏离，而不是展宽本身。

详见[第 15 章](15-wave-packets.md#misconceptions)。

## 隧穿振荡不是来回穿梭 {#tunnelling-is-not-shuttling}

**误区**：隧穿振荡说明电子在两个阱之间来回穿梭。

**正解**：这里制备的左局域态是两个定态的叠加。随相对相位变化，中线两侧的概率交替增减。一次位置测量得到一个位置，落在中线左侧或右侧的概率分别是 $P_L$ 与 $P_R$。这与第 9 章的叠加态是同一件事。

详见[第 16 章](16-double-well.md#misconceptions)与[第 9 章](09-superposition-time.md#misconceptions)。

## 隧穿慢不等于没有隧穿 {#slow-is-not-absent}

**误区**：两个阱离得足够远，粒子就不会隧穿。

**正解**：在弱耦合极限，劈裂 $\Delta E$ 随间距近似按 $e^{-\kappa b}$ 减小，拍周期 $2\pi\hbar/\Delta E$ 随之变长。若像图中那样叠加最低的偶、奇两态制备左局域态，两态的相对相位仍会演化，只是要等得更久（图 16.4）。

详见[第 16 章](16-double-well.md#misconceptions)。

## 透射率是概率，不是电子的份额 {#transmission-is-a-probability}

**误区**：透射 42 % 表示每个电子都有一部分穿过势垒。

**正解**：散射完成后，一次位置测量得到整个电子的一个位置。42 % 是它出现在势垒右侧的概率。用同样制备的电子重复实验，右侧计数所占的比例会趋近这个概率，正如第 10 章的重复测量。

详见[第 17 章](17-barrier-scattering.md#misconceptions)与[第 10 章](10-experiment.md#misconceptions)。

## 能量高于势垒也会反射 {#over-barrier-reflection}

**误区**：能量高于势垒，就一定全部通过。

**正解**：矩形势垒的两个界面都能反射波，合成的反射波通常非零；在特定的共振能量上，平面波也可以完全透射。载波能量是势垒高度两倍的波包，仍有约 11 % 被反射回来（图 17.3）。

详见[第 17 章](17-barrier-scattering.md#misconceptions)。

## 波包的透射率是平均值 {#packet-transmission-is-averaged}

**误区**：波包的透射率就是载波能量处的平面波透射率 $\mathcal T(\varepsilon_0)$。

**正解**：波包含有一段动量分布。取向右入射的成分，用初始波包的动量概率密度加权积分平面波透射率 $\mathcal T$，便得到 $\bar{\mathcal T}$。图 17.2 中，平均透射率比载波处的平面波透射率高约 7.5 %。在波包权重集中的波数范围内，透射率曲线向上弯，高波数一侧的增益超过低波数一侧的损失。

详见[第 17 章](17-barrier-scattering.md#misconceptions)。

## 分裂算符并不总比 Crank–Nicolson 准 {#split-operator-is-not-always-better}

**误区**：分裂算符总比 Crank–Nicolson 准。

**正解**：在谐振子上，每个分裂子步都保持高斯形状，有限步长会改变振动频率，也能使宽度轻微振荡。本例中分裂算符给出的 $\langle x\rangle$ 比同样步长的 Crank–Nicolson 更接近解析解。一般的势里，动能与势能不对易带来的分裂误差照样存在，哪种方法更准要看势、边界与步长。

详见[第 18 章](18-periodic-split-operator.md#misconceptions)。

## 周期边界不是无限大的空间 {#periodic-is-not-open}

**误区**：周期边界就相当于无限大的空间，波包可以一直走下去。

**正解**：周期网格描述的是一个环：波包从一端出去，就从另一端进来（图 18.3）。当波包展宽到足够大时，绕回的部分还会与自身重叠。要模拟开放空间，需要足够大的盒子，
或者 M3 才会引入的吸收边界。

详见[第 18 章](18-periodic-split-operator.md#misconceptions)。

这个附录只收录读图和学习中的误区。对具体资料（包括上面引用的科普视频）的逐条纠正，以及本项目自己写错过的内容，
集中记录在[纠错账本](../references/corrections.md)里。
