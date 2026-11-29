---
hide: [navigation]
---

<div class="hero" markdown>
<div class="hero__copy" markdown>

<span class="quviz-pill">教学预览</span>

# QuViz

从氢原子的三维轨道，到一维网格上的波包与隧穿。
{ .hero__lead }

在第一部分，你可以旋转氢原子轨道、查看切片，或播放叠加态的时间演化。在第二部分，你可以在一维网格上求解势阱、谐振子和势垒，对照解析解与收敛结果，判断算出的能量和透射率有多准。

[开始学习](textbook/index.md){ .md-button .md-button--primary }
<a class="md-button" data-quviz-lab="" hidden>打开实验室</a>
[查看真实状态](project/status.md){ .md-button }
{ .hero__actions }

</div>
<div class="hero__plate" aria-hidden="true">
  <svg viewBox="0 0 260 260" fill="none" stroke="currentColor" focusable="false">
    <g transform="translate(130 130) rotate(34)">
      <path d="M0 -122V122 M-99 0H99" stroke-dasharray="2 4" opacity=".55"/>
      <ellipse rx="74" ry="12" opacity=".45"/>
      <path vector-effect="non-scaling-stroke" d="M0 -4 C-11 -5 -38 -33 -38 -61 S-22 -102 0 -102 S38 -85 38 -61 S11 -5 0 -4Z M0 4 C11 5 38 33 38 61 S22 102 0 102 S-38 85 -38 61 S-11 5 0 4Z"/>
      <path vector-effect="non-scaling-stroke" d="M0 -11 C-9 -12 -33 -36 -33 -60 S-19 -95 0 -95 S33 -80 33 -60 S9 -12 0 -11Z M0 11 C9 12 33 36 33 60 S19 95 0 95 S-33 80 -33 60 S-9 12 0 11Z"/>
      <path vector-effect="non-scaling-stroke" d="M0 -17 C-8 -18 -27 -38 -27 -58 S-16 -88 0 -88 S27 -76 27 -58 S8 -18 0 -17Z M0 17 C8 18 27 38 27 58 S16 88 0 88 S-27 76 -27 58 S-8 18 0 17Z"/>
      <path vector-effect="non-scaling-stroke" d="M0 -24 C-6 -25 -22 -41 -22 -57 S-13 -81 0 -81 S22 -71 22 -57 S6 -25 0 -24Z M0 24 C6 25 22 41 22 57 S13 81 0 81 S-22 71 -22 57 S-6 25 0 24Z"/>
      <path vector-effect="non-scaling-stroke" d="M0 -31 C-5 -31 -17 -44 -17 -56 S-10 -74 0 -74 S17 -67 17 -56 S5 -31 0 -31Z M0 31 C5 31 17 44 17 56 S10 74 0 74 S-17 67 -17 56 S-5 31 0 31Z"/>
      <path vector-effect="non-scaling-stroke" d="M0 -38 C-3 -38 -11 -46 -11 -55 S-7 -67 0 -67 S11 -62 11 -55 S3 -38 0 -38Z M0 38 C3 38 11 46 11 55 S7 67 0 67 S-11 62 -11 55 S-3 38 0 38Z"/>
      <path vector-effect="non-scaling-stroke" d="M0 -44 C-2 -44 -6 -49 -6 -53 S-4 -60 0 -60 S6 -57 6 -53 S2 -44 0 -44Z M0 44 C2 44 6 49 6 53 S4 60 0 60 S-6 57 -6 53 S-2 44 0 44Z"/>
      <circle r="2" fill="currentColor"/>
    </g>
  </svg>
</div>
</div>

## 项目目标

QuViz 不是“轨道图片生成器”，而是一套可扩展的量子可视化实验平台：

$$
\boxed{
\text{Quantum State}
\rightarrow
\begin{cases}
\text{intrinsic observable},\\
\text{Measurement Model}\rightarrow\text{detector observable}
\end{cases}
\rightarrow
\text{Representation}
\rightarrow
\text{Renderer}
}
$$

密度、相位和概率流可以直接作为内禀 observable；与探测器图样比较时，measurement model
必须先把量子态映射为探测器 observable，再进入 representation 和 renderer。渲染后的图片
不能反过来充当测量模型。

Python 负责量子态、observable、采样与验证。React/Three.js 将计算结果绘制为点云、等值面和相位图，并处理交互。
每幅图都保留它所代表的物理量、坐标约定、单位、归一化和来源键。

当前 Alpha 基线覆盖解析氢样轨道、实/复球谐、概率密度、相位、定态与解析含时叠加态概率流、单一可分离态的独立采样、$\psi$/相位平面切片、受验证范围约束的三维等值面和浏览器场景，以及一维 TISE/TDSE 数值实验室（Dirichlet 与周期边界、网格与盒长收敛、Crank–Nicolson 与分裂算符、范数/能量/连续性诊断）。2D/3D TISE/TDSE、一般叠加态与多电子采样、完整点群与 SALC、分子轨道和实验前向模型仍属于路线图。

## 三条不可违反的原则

1. **物理对象和画法分离。** `probability_density` 不是 `isosurface`，前者是 observable，后者只是 representation。
2. **约定必须可追溯。** 球坐标角度、Condon–Shortley 相位、长度单位、归一化和截断概率都进入元数据。
3. **漂亮不能以失真为代价。** Bloom、透明度和相机运动只能改善阅读，不允许改变节点、尺度关系或概率含义。

## 为什么使用浏览器原生 3D

Python 可视化适合研究原型，但持续交互、GPU shader、响应式布局和可发布产品更适合 WebGL/WebGPU。
React Three Fiber 把 Three.js 场景纳入 React 的组件和状态体系，而 Three.js 的 `BufferGeometry`
可以直接消费 Python 返回的连续 Float32 数据 [@react-three-fiber; @threejs]。

## 从哪里开始

- [教材](textbook/index.md)：第一部分按学习顺序讲氢原子的波函数、能级、径向分布、相位、概率流与含时叠加态；第二部分在一维网格上求解薛定谔方程，并讲清每个数值结果的误差从哪里来；每章配交互图；
- [Phase 0 交互工作流](tutorials/phase-0-walkthrough.md)：在本地实时版实验室中复现点云、等密度面、切片、概率流与解析含时叠加态；
- [安装与启动](getting-started/installation.md)：从锁文件复现开发模式或单服务预览；
- [愿景与边界](project/vision.md)：长期问题域与不可混淆的概念；
- [当前状态](project/status.md)：逐项实现、验证与缺陷账本；
- [量子可视化模型地图](concepts/model-map.md)：维度、动力学、observable 和 representation；
- [HTTP API](reference/api.md) 与 [Python API](reference/physics-api.md)：端点契约和 Phase 0 公共模块；
- [用户提供资料审计](references/source-audit.md)：逐条材料判定；
- [开发路线图](project/roadmap.md)：按科学依赖关系排序的里程碑。
