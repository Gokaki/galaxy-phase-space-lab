[English](#english) · [日本語](#japanese) · [中文](#chinese)

<a id="english"></a>

# Retained cluster example

## Data and sampling

The offline pages originate from a saved HDF5 v2 cluster experiment. Its source SHA-256 is `ef04b964a6832a83806707d4691d94dbd37f0318c309a3b377d4f7bc7c03bcaa`.

The example has 160 particles, with saved times of 0 and approximately 20 Myr. The scatter selection contains 128 particles, using seed `20260901`. Density uses all 160 particles, with its own recorded selection seed `20260902`; the full and sampled mass sums are both `1e15 Msun`, so the rescaling factor is one. The grid has 12 cells along each axis.

The mass-density quantity is `sum(particle_mass_weight)/cell_volume`, displayed in solar masses per cubic megaparsec. The saved integrated masses are `1e15` and `1000000000000000.1` solar masses. The difference is consistent with numerical summation at this scale.

In this cluster example, density uses the dynamical particle masses stored in the source HDF5. Changing a plotting sample leaves the saved simulated trajectories unchanged. The voxel grid is calculated from a snapshot and does not participate in the integration. The exact HDF5 source is included as `data/cluster-example.h5`.

## Interactions

Each animated page includes Play, Pause and a time slider. There are two available times. The 3D views support the standard Plotly rotation and zoom controls. The global diagnostic page is a static plot.

The recorded offline browser check opened each page, advanced animations to the second time, paused them and returned to the first time with the slider. The plotted data and saved frames matched the original export.

## What the example demonstrates

Use the position and phase-space views to follow the fixed particle sample between saved states. Use mass density to inspect mass assigned to each grid cell, and the diagnostic page to inspect global energy and angular-momentum drift. The [validation notes](validation.md) describe the source-data comparison and the separate numerical checks for the disk calculations.

## Presentation changes

The pages use English labels, Play/Pause controls and a shared local Plotly 4.0.0 bundle with scatter, scatter3d and volume. The [build and attribution notes](vendor-build.md) describe its upstream source, selected modules and licences. View-specific notes explain particle sampling or density weights, and phase-space hover labels name the quantities and units. Data arrays and numerical frame values are retained.

<a id="japanese"></a>

# 保存した銀河団の例

## データとサンプリング

オフラインのページは、保存済みのHDF5 v2銀河団実験から作成しました。元データのSHA-256は`ef04b964a6832a83806707d4691d94dbd37f0318c309a3b377d4f7bc7c03bcaa`です。

粒子は160個、保存時刻は0と約20 Myrです。散布図にはシード`20260901`で選んだ128粒子を使います。密度には全160粒子を使い、選択用のシード`20260902`も別に記録しています。全粒子と選択粒子の質量和はいずれも`1e15 Msun`なので、再スケーリング係数は1です。格子は各軸12セルです。

質量密度は`sum(particle_mass_weight)/cell_volume`で求め、太陽質量/Mpc³で表示します。表示密度を積分して求めた質量は`1e15`と`1000000000000000.1`太陽質量です。この差は、この桁の数値加算で生じる誤差の範囲と整合します。

この銀河団の密度表示は、元HDF5に保存された力学計算用の粒子質量を使います。作図用のサンプルを変えても、保存されたシミュレーション軌道は変わりません。ボクセル格子はスナップショットから計算し、時間積分には使いません。対応するHDF5原本は`data/cluster-example.h5`にあります。

## 操作

各アニメーションページにはPlay、Pause、時刻スライダーがあります。選べる時刻は2つです。3D表示ではPlotly標準の回転とズームが使えます。全体の診断量を示すページは静的な図です。

記録済みのオフラインブラウザー確認では、各ページを開き、第2時刻まで再生して停止し、スライダーで最初の時刻へ戻しました。表示データと保存フレームは元のエクスポートと一致しました。

## この例で確認できること

位置と位相空間の表示で、固定した粒子サンプルを保存状態間で追えます。質量密度では各格子セルに割り当てた質量を、診断ページでは全エネルギーと角運動量のドリフトを確認できます。[検証記録](validation.md#japanese)に、元データとの比較と、別の円盤計算に対する数値確認をまとめています。

## 表示の変更

ページは英語のラベル、Play/Pause操作、scatter・scatter3d・volumeを含む共通のローカルPlotly 4.0.0バンドルを使います。[ビルドと帰属の説明](vendor-build.md#japanese)に、上流ソース、選んだモジュール、ライセンスを記録しています。各表示の注記で粒子サンプリングや密度の重みを説明し、位相空間のホバー表示には量と単位を示します。データ配列とフレームの数値は保持しています。

<a id="chinese"></a>

# 保留的星系团示例

## 数据与采样

离线页面来自一份保存的HDF5 v2星系团实验，源文件SHA-256为`ef04b964a6832a83806707d4691d94dbd37f0318c309a3b377d4f7bc7c03bcaa`。

示例包含160个粒子，保存时刻为0和约20 Myr。散点图用随机种子`20260901`选出128个粒子。密度使用全部160个粒子，并单独记录选择种子`20260902`；全部与采样粒子的质量和均为`1e15 Msun`，因此重标度系数为1。网格每个轴有12个单元。

质量密度为`sum(particle_mass_weight)/cell_volume`，以太阳质量/立方兆秒差距显示。保存的积分质量分别是`1e15`和`1000000000000000.1`个太阳质量，差别符合这一量级的数值求和误差。

这个星系团示例的密度使用源HDF5中保存的动力学粒子质量。改变作图样本不会改变保存的模拟轨迹。体素网格由快照计算，不参与积分。对应的原始HDF5包含在`data/cluster-example.h5`中。

## 交互操作

各动画页面有Play、Pause和时间滑块，可选时刻有两个。3D视图支持Plotly标准旋转与缩放；全局诊断页面是静态图。

已记录的离线浏览器检查逐页打开视图，推进到第二个时刻、暂停，再用滑块返回第一个时刻。绘图数据与保存帧均匹配原始导出。

## 示例可以查看什么

位置和相空间视图可跟踪固定粒子样本在保存状态之间的变化；质量密度可检查每个格子分配的质量；诊断页面可查看全局能量和角动量漂移。[验证说明](validation.md#chinese)记录源数据比较，以及圆盘计算独立的数值检查。

## 显示修改

页面使用英文标签、Play/Pause操作，以及包含scatter、scatter3d和volume的共享本地Plotly 4.0.0包。[构建与署名说明](vendor-build.md#chinese)记录上游源码、所选模块与许可证。各视图注释说明粒子采样或密度权重，相空间悬浮标签标明物理量和单位。数据数组与帧的数值保持原样。
