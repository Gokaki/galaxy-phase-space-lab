[English](#english) · [日本語](#japanese) · [中文](#chinese)

<a id="english"></a>

# Celestial mechanics studies

I group these projects under celestial mechanics. Each examines a different physical problem and keeps its own initial conditions, numerical methods and outputs. The HTML project also explores how someone can inspect and compare a calculation after it has finished.

| Study and period | Physical question and calculation | Results to inspect |
| --- | --- | --- |
| [Interactive HTML and phase-space views](../README.md), August 2026–present | Collisionless particle evolution and the interpretation of spatial distributions, velocities and global diagnostics. The runnable disk examples use REBOUND. The retained cluster demonstration has its own source archive and model. | [Offline cluster views](../demo/index.html), the corresponding HDF5 and metadata, and separate disk outputs with force and energy checks. |
| [Dynamical friction](https://github.com/Gokaki/dynamical-friction-nbody), October 2025–February 2026 | A massive satellite moves through a self-gravitating Plummer host. Its N-body radius relative to the host centre of mass is compared with a Chandrasekhar dynamical-friction approximation using a circular-orbit closure. | Particle snapshots, the satellite radius over time, the approximate comparison curve and velocity-coloured animations. |
| [Comet orbits](https://github.com/Gokaki/comet-orbit-comparison), November–December 2026 | Python implementations of Dormand–Prince 5(4) and velocity Verlet are checked against the analytic Sun–comet two-body solution. The same initial orbit is then compared with prescribed Jupiter and Saturn perturbations. | Trajectory CSVs, numerical-error comparisons, orbital-element figures and a closest sampled approach. |

## Designing a result that can be inspected

For the HTML project, I chose the comparisons, plotted quantities, units and viewing operations. A reader can open the local example, select a saved time, rotate or zoom a plot, and inspect the quantities under the pointer. Fixed particle samples and display ranges help the reader compare the retained times. Labels and metadata connect the views to the source arrays.

The public example contains two saved times. Its controls switch between those stored states. New simulations are configured and run through the Python entry point, which produces a separate archive and diagnostics for inspection. The [example notes](example.md) identify the cluster sample; the [main instructions](../README.md#run-a-small-disk-simulation) describe the disk calculations.

I reviewed the quantities and data correspondence, then directed changes to playback, labels and mobile viewing. AI helped write and check code and prepare the records. This work reflects my interest in carrying an analysis through to a tool that another person can inspect and use.

## Keep each comparison tied to its data

When following a result, start with that study's model, units, initial conditions and saved settings. REBOUND is used by the disk and dynamical-friction calculations. The comet study uses its own explicit integration implementations. The cluster HTML example, disk checks and Plummer satellite study each have their own source files and outputs.

<a id="japanese"></a>

# 天体力学の学習

これらのプロジェクトを天体力学の学習としてまとめています。それぞれ異なる物理問題を扱い、初期条件、数値計算法、出力を個別に保っています。HTMLのプロジェクトでは、計算後に結果を確認し比較する操作も考えています。

| 学習と期間 | 物理的な問いと計算 | 確認できる結果 |
| --- | --- | --- |
| [対話的なHTMLと位相空間表示](../README.md#japanese)、2026年8月〜継続 | 無衝突粒子の時間発展と、空間分布、速度、系全体の診断量の解釈。実行可能な円盤例はREBOUNDを使います。保存済み銀河団のデモには独自の元アーカイブとモデルがあります。 | [オフラインの銀河団表示](../demo/index.html)、対応するHDF5とメタデータ、および力・エネルギーの確認を伴う別の円盤出力。 |
| [力学的摩擦](https://github.com/Gokaki/dynamical-friction-nbody)、2025年10月〜2026年2月 | 自己重力を持つPlummerホスト内を大質量衛星が運動します。ホスト重心から測ったN体計算の半径を、円軌道を仮定して方程式を閉じたChandrasekharの力学的摩擦近似と比較します。 | 粒子スナップショット、時間に対する衛星半径、近似の比較曲線、速度で色分けしたアニメーション。 |
| [彗星軌道](https://github.com/Gokaki/comet-orbit-comparison)、2026年11〜12月 | Pythonで実装したDormand–Prince 5(4)とvelocity Verletを、太陽と彗星の二体問題の解析解と照合します。その後、同じ初期軌道に、指定した木星・土星の摂動を加えて比較します。 | 軌道CSV、数値誤差の比較、軌道要素の図、サンプリングした時刻内での最接近。 |

## 結果を確認できる表示を考える

HTMLのプロジェクトでは、比較内容、表示量、単位、閲覧操作を選びました。ローカルの例を開き、保存時刻を選び、図を回転・拡大縮小し、ポインター位置の物理量を確認できます。粒子サンプルと表示範囲を固定して、保存時刻どうしを比較しやすくしています。ラベルとメタデータから、表示を元の配列に対応付けられます。

公開例は保存済みの2時刻を含み、コントロールでその状態を切り替えます。新しいシミュレーションはPythonの実行入口で設定して実行し、別のアーカイブと診断量を出力します。[例の説明](example.md#japanese)に銀河団サンプルの内容があり、[主な使い方](../README.md#japanese)に円盤計算を説明しています。

物理量とデータの対応を確認し、再生操作、ラベル、モバイル表示の修正を進めました。AIはコードの作成と確認、記録の整理を支援しました。この作業には、解析を他の人が確認して使える道具にしたいという関心があります。

## 比較対象とそのデータを対応付ける

結果をたどるときは、その学習のモデル、単位、初期条件、保存設定から始めてください。円盤と力学的摩擦の計算はREBOUNDを使います。彗星の学習ではこのプロジェクト内で実装した積分法を使います。銀河団HTMLの例、円盤の確認、Plummer衛星の学習は、それぞれ独自のソースファイルと出力を持ちます。

<a id="chinese"></a>

# 天体力学学习

我把这些项目归在天体力学学习下。每项研究不同的物理问题，并保留各自的初始条件、数值方法和输出。HTML项目也探索如何让人在计算结束后检查、比较结果。

| 学习与期间 | 物理问题及计算 | 可查看的结果 |
| --- | --- | --- |
| [交互HTML与相空间视图](../README.md#chinese)，2026年8月至今 | 无碰撞粒子演化，以及空间分布、速度和全局诊断量的解释。可运行的圆盘示例使用REBOUND；保留的星系团演示有独立源归档和模型。 | [离线星系团视图](../demo/index.html)、对应HDF5与元数据，以及带力和能量检查的独立圆盘输出。 |
| [动力学摩擦](https://github.com/Gokaki/dynamical-friction-nbody)，2025年10月至2026年2月 | 一个大质量卫星在自引力Plummer宿主中运动。将相对于宿主质心的N体半径与采用圆轨道假设封闭方程的Chandrasekhar动力学摩擦近似比较。 | 粒子快照、卫星半径随时间的变化、近似比较曲线和按速度着色的动画。 |
| [彗星轨道](https://github.com/Gokaki/comet-orbit-comparison)，2026年11月至12月 | 用太阳—彗星二体解析解检查Python实现的Dormand–Prince 5(4)和velocity Verlet，再在相同初始轨道上比较给定的木星与土星摄动。 | 轨迹CSV、数值误差比较、轨道要素图，以及采样时刻中的最接近。 |

## 设计可供检查的结果

在HTML项目中，我选择比较内容、绘制的物理量、单位及查看操作。读者可以打开本地示例、选择保存时刻、旋转或缩放图像，并查看鼠标指向位置的物理量。固定的粒子样本与显示范围帮助读者比较保留的时刻；标签和元数据把视图与源数组联系起来。

公开示例包含两个保存时刻，控件在这些状态间切换。新的模拟通过Python入口配置、运行，另行生成可检查的归档和诊断量。[示例说明](example.md#chinese)标明星系团样本；[主要用法](../README.md#chinese)介绍圆盘计算。

我检查物理量及其与数据的对应关系，再指导修改播放、标签和移动端查看。AI帮助编写、检查代码并整理记录。这项工作体现了我希望把分析做成他人可以检查和使用的工具的兴趣。

## 让每项比较对应其数据

追查结果时，从该项研究的模型、单位、初始条件及保存设置开始。圆盘和动力学摩擦计算使用REBOUND，彗星研究使用项目内实现的积分方法。星系团HTML示例、圆盘检查和Plummer卫星研究各有独立源文件与输出。
