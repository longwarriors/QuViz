# Python API

本页列出已公开并由测试覆盖的科学内核、一维数值求解、采样与 Scene Contract 模块。
HTTP 端点及其可服务参数另见 [HTTP API](api.md) 和[生成的 HTTP Schema](http-schema.md)。

## Shared conventions

::: quviz.conventions

## Hydrogenic states

::: quviz.physics.hydrogenic

## Analytic superpositions

::: quviz.physics.superposition

## Observables

::: quviz.physics.observables

## Plane primitives

::: quviz.physics.planes

## Hybridization

::: quviz.physics.hybridization

## Continuity diagnostics

::: quviz.physics.continuity

## Finite-box diagnostics

::: quviz.physics.finite_box

## Sampling

::: quviz.sampling.inverse_cdf

::: quviz.sampling.point_cloud

## Scene contracts and builders

::: quviz.scene.models

::: quviz.scene.builders

## Slice assets

::: quviz.scene.slices

## Probability-flow assets

::: quviz.scene.streamlines

## Binary browser payloads

::: quviz.scene.binary

## Grid contracts

::: quviz.solvers.grid

## One-dimensional closed-form references

::: quviz.physics.one_dimensional

## One-dimensional potentials

::: quviz.solvers.potentials

## One-dimensional stationary states

::: quviz.solvers.eigen

## One-dimensional time evolution

Crank–Nicolson 和 Strang 分裂算符都以初态能量为参考能量，并在输出帧补回相位。读取切割点的累计通量时，前者使用半步态在相邻两条边上的平均流，后者使用切割节点的谱流。

::: quviz.solvers.propagate

## One-dimensional lab

一维实验室的目录、载荷模型与构建器。目录是唯一的真值源；构建器把校验过的参数变成逐字节确定的载荷，并在服务端给出全部判定与警告。

::: quviz.lab1d.catalog

::: quviz.lab1d.models

::: quviz.lab1d.builders

## Static export

教材站（GitHub Pages）没有 Python 后端。`quviz export-static plan|render` 在构建时把前端将要发出的每个字面请求经进程内 ASGI 逐字回放成内容寻址文件与 `manifest.json`；请求键由前端自己的请求构造枚举，Python 不重新拼写查询串。

::: quviz.export.catalog_spec

::: quviz.export.asgi

::: quviz.export.static_site
