# 第 19 章 二维波包与 Strang 分裂

从一维走向二维，薛定谔方程的算符形式只是多了一个方向的二阶导数，但波函数的图像从曲线变成了平面上的复值场：每一点同时携带概率密度 $|\psi(x,y,t)|^2$、相位 $\arg\psi(x,y,t)$ 和二维概率流矢量 $\mathbf{j}=(j_x,j_y)$。本章用二维周期网格上的自由高斯波包建立二维动力学、相位波前与紧致二进制传输的基本约定。

## 学习目标 {#goals}

读完本章，你应当能够：

- 写出二维无势自由高斯波包的精确质心轨迹 $\langle \mathbf{r}\rangle(t)$ 与宽度展宽公式 $\sigma_x(t), \sigma_y(t)$。
- 用二维快速 Fourier 变换（2D FFT）说明二维 Strang 分裂算符的复杂度与时间精度。
- 读懂二维工作台上的“相位 + 密度”热图与概率流矢量箭头，区分波前法向与群速度方向。
- 说明为什么二维含时场需要 `QV2D/1` 二进制编码而不是逐帧 JSON 数组。

## 二维自由高斯波包 {#free-packet-2d}

在电子原子单位（$\hbar=m_e=1$）下，二维自由粒子的含时薛定谔方程为

$$
i\frac{\partial \psi}{\partial t} = -\frac{1}{2}\left(\frac{\partial^2}{\partial x^2}+\frac{\partial^2}{\partial y^2}\right)\psi.
$$

因为动能算符可分离为 $T_x + T_y$，初态若为各向同性二维高斯波包

$$
\psi(x,y,0) \propto \exp\!\left[-\frac{(x-x_0)^2}{4\sigma_x^2}-\frac{(y-y_0)^2}{4\sigma_y^2}+i(k_{x0}x+k_{y0}y)\right],
$$

其任意时刻的密度保持两个一维高斯乘积：质心按 $\langle x\rangle(t)=x_0+k_{x0}t$、$\langle y\rangle(t)=y_0+k_{y0}t$ 匀速直线运动，而两个方向的均方根宽度按

$$
\sigma_\alpha(t)=\sigma_\alpha(0)\sqrt{1+\left(\frac{t}{2\sigma_\alpha(0)^2}\right)^2},\qquad \alpha\in\{x,y\}
$$

独立展宽 [@griffiths2018qm]。

## 二维 Strang 分裂算符 {#strang-2d}

与[第 18 章一维分裂算符](18-periodic-split-operator.md#split-operator)相同，二维周期网格上的 Strang 分裂将每一步写为

$$
U(\Delta t) \approx e^{-iV(x,y)\Delta t/2}\,\mathcal{F}_{2\mathrm{D}}^{-1}\!\left[e^{-i(k_x^2+k_y^2)\Delta t/2}\mathcal{F}_{2\mathrm{D}}\right]e^{-iV(x,y)\Delta t/2}
$$

[@feit1982-spectral]。在 $N\times N$ 网格上，每步只需一次正向与一次逆向 2D FFT，复杂度为 $O(N^2\log N)$；当 $V\equiv 0$ 时，分裂算符对网格可表示的全部二维平面波分量在时间上是精确的，范数与能量守恒残差仅受双精度舍入限制。

<figure class="quviz-figure" data-lab="mode=lab2d&exp=free-packet&kx=2&ky=0&grid=128" markdown>
**图 19.1** 二维自由高斯波包（$k_x=2\ \mathrm{bohr}^{-1}, k_y=0, N=128$）在 $t\in[0,4.5]\ \hbar/E_h$ 内的传播。末帧质心位于 $\langle x\rangle=4.0000\ \mathrm{bohr}$（精确值 $-5+2\times 4.5=4.0$），宽度由 $1.400$ 展宽至 $2.1315\ \mathrm{bohr}$，最大范数残差 $7.66\times 10^{-14}$、能量相对漂移 $7.93\times 10^{-14}$。
</figure>

## 相位波前与二维概率流 {#phase-and-current}

二维热图复用氢原子切片的同一套相位色轮：亮色表示高概率密度，色相沿波传播方向以波长 $\lambda=2\pi/k_0$ 周期轮转。等相位线垂直于波矢 $\mathbf{k}_0$；随着波包色散展宽，波包前缘的局部波数略高于后缘，色条在前端更密、后端更疏。叠加其上的白色箭头是降采样 $16\times 16$ 网格的概率流矢量 $\mathbf{j}=\operatorname{Im}(\psi^*\nabla\psi)$，直观标出概率密度的输运方向。

当同时给出非零 $k_y$ 时，波包沿斜向传播，等相位条纹随之旋转，而速度大小与方向仍严格满足 $\mathbf{v}=\mathbf{k}_0$。

<figure class="quviz-figure" data-lab="mode=lab2d&exp=free-packet&kx=2&ky=1&grid=128" markdown>
**图 19.2** 斜向二维自由波包（$k_x=2, k_y=1\ \mathrm{bohr}^{-1}$）：等相位波前垂直于 $\mathbf{k}_0=(2,1)$，概率流箭头沿传播方向均匀指向右上方。
</figure>

## 紧致二进制场传输 QV2D/1 {#qv2d-wire}

一帧 $128\times 128$ 的复波函数包含 16,384 个复数，61 帧若以 JSON 文本传输体积将超过 40 MB。QuViz 的二维场二进制接口定义了 `QV2D/1` 小端二进制格式（详见 [ADR-0007](../adr/0007-two-dimensional-and-radial-lab.md)）：每帧用 1 个 `float32` 记录峰值密度，密度以 `uint16` 量化、相位以 `uint8` 量化，外加 $16\times 16\times 2$ 的 `float32` 概率流，整段 61 帧动画仅占约 3.12 MB，浏览器端直接解码为 HTML5 Canvas `ImageData` 像素，无需 WebGL。

## 常见误区 {#misconceptions}

- **把二维热图的色相读成电势或温度**：在“相位 + 密度”模式下，色相仅编码 $\arg\psi\in[-\pi,\pi]$，亮度才反映概率密度大小；需要纯密度视图时可切换到“纯概率密度”单色渐变。
- **以为二维波包展宽是数值扩散**：自由波包的展宽 $\sigma(t)$ 来自真实量子色散关系 $E(k)=k^2/2$，即使使用时间精确的 FFT 演化同样发生。

## 思考题 {#exercises}

??? question "1. 对初态 σ_x(0)=1.4 bohr，计算 t=4.5 ħ/E_h 时的理论宽度并与图 19.1 核对"
    $2\sigma_x(0)^2 = 2\times 1.96 = 3.92$，因此 $\sigma_x(4.5) = 1.4\sqrt{1+(4.5/3.92)^2} = 1.4\sqrt{1+1.3178} \approx 2.1315\ \mathrm{bohr}$，与数值结果四位有效数字完全一致。

??? question "2. 若将图 19.1 的 y 方向波数从 k_y=0 改为 k_y=1 bohr^-1，x 方向质心和展宽会改变吗？"
    不会。自由粒子的二维动能 $T=T_x+T_y$ 严格可分离，初态也是 $x$ 与 $y$ 高斯因子的乘积，因此改变 $k_y$ 只让波包沿 $y$ 方向以速度 $1\ \mathrm{bohr}/(\hbar/E_h)$ 漂移，不改变 $\langle x\rangle(t)$ 或 $\sigma_x(t)$。

??? question "3. 为什么自由波包在二维周期网格上使用 Strang FFT 分裂几乎没有能量漂移？"
    当 $V(x,y)\equiv 0$ 时，势能半步因子恒为 $1$，整个时间推进退化为精确的动量空间相位乘法 $e^{-i(k_x^2+k_y^2)\Delta t/2}$，对网格所能表示的每个平面波模式都不存在时间分裂误差。

## 延伸阅读 {#further-reading}

- [@griffiths2018qm] 第 2 章讨论了自由高斯波包的色散展宽与群速度。
- [@feit1982-spectral] 提出了基于 FFT 的分裂算符谱方法。
