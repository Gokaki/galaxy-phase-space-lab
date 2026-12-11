[English](#english) · [日本語](#japanese) · [中文](#chinese)

<a id="english"></a>

# Recorded checks

## Retained cluster data and plots

The included HDF5 has 160 massive particles, two full snapshots and three diagnostic times. Its SHA-256 matches the retained archive. The local preparation independently compared every plotted spatial coordinate and mass in both frames against that HDF5. The 128-particle selection exactly matches seed 20260901. Integrating the displayed density over the grid recovers approximately `1e15 Msun` at each time.

The offline pages use the source-built bundle described in [vendor-build.md](vendor-build.md). The recorded browser check covered desktop and 390-pixel mobile widths with external requests blocked. It exercised playback, pause, slider selection and rapid play/pause. A newer command can interrupt an animation; other animation failures are reported. The static diagnostic panels stack vertically below 700 pixels. Numerical values, axis units and saved frames are retained.

## New Direct disk run

The recorded self-gravitating example uses one solar-mass star and 64 disk particles with a total disk mass of `1e-4 Msun`. Inner and outer radii are 10 and 100 AU. It uses 0.05 AU softening, leapfrog, 80 steps per inner orbit and 0.2 inner orbits, for 16 steps in total.

Five full snapshots, acceleration records, diagnostics and tracks were saved. Independent calculations used all 2,080 particle pairs for softened potential energy. Maximum relative energy drift was `3.4269160843e-8`, and angular-momentum drift was `3.6488949474e-16`. The checkpoint's positions, velocities and masses exactly matched the final snapshot. The original and initial English editions produced 26 exactly equal numerical datasets at the same settings.

## WHFast diagnostic repair

The original adapter called REBOUND's internal force refresh and wrote the result as the full inertial acceleration. WHFast in Jacobi coordinates omits the star/first-particle pair in that internal refresh because its Kepler split handles that interaction. The first massless disk particle consequently had a zero stored acceleration.

The repaired adapter evaluates the diagnostic acceleration from the current physical positions, masses, `G` and Plummer softening, summing all nonzero mass sources and excluding self-force. It leaves the live integrator and splitting flags untouched. For one massive star this calculation is linear in the particle count.

The repaired 65-particle example passed each particle's force check and the zero-softening analytic circular-orbit comparison. The first disk particle's maximum relative force difference was about `1.29e-16`; the full disk's maximum relative circular-orbit position difference was about `8.40e-16`. Only the acceleration dataset changed against the old same-parameter archive. The remaining 25 numerical datasets, including positions, velocities and diagnostics, were exactly equal. The Direct regression retained all 26 datasets exactly.

Separate zero and 0.05 AU softening probes checked the diagnostic against a full-force REBOUND memory copy and a softened point-mass formula. The probes also confirmed unchanged particle phase space, stored internal acceleration fields, time, timestep and splitting flag across diagnostic calls. The nonzero-softening probe checks the diagnostic definition at a state; use the zero-softening example for the analytic WHFast orbit check.

The old defective run and failed check are retained in the owner's preparation records. The strengthened verifier still detects that old error. Thresholds were retained and individual-particle errors were added.

## Runtime and source scope

The tested core environment uses Python 3.11, NumPy 2.4.6, h5py 3.16.0 and REBOUND 5.2.3. REBOUND's checkpoint path argument uses ASCII encoding in this version; the documented commands use fresh ASCII relative paths. The CLI checks the output path before starting.

The package includes nineteen modules from the original implementation. Numerical expressions were compared before the acceleration repair. The documented disk paths are runnable examples; some model-registry entries describe planned model families. The Hernquist path requires AGAMA and reports a missing dependency before creating output.

<a id="japanese"></a>

# 実施済みの確認

## 保存した銀河団データと図

同梱のHDF5には質量を持つ160粒子、完全なスナップショット2個、診断時刻3個が入っています。SHA-256は保存アーカイブと一致します。ローカルでの準備時に、両フレームの全描画座標と質量をこのHDF5と独立に比較しました。128粒子の選択はシード20260901と完全に一致し、表示密度を格子全体で積分すると、各時刻で約`1e15 Msun`を回収します。

オフラインページは[vendor-build.md](vendor-build.md#japanese)に記録したソースから構築したバンドルを使います。記録済みのブラウザー確認では外部要求を遮断し、デスクトップ幅と幅390ピクセルを調べました。再生、停止、スライダー選択、素早い再生・停止を操作しています。新しい操作指示は進行中のアニメーションを中断でき、それ以外のアニメーション失敗は報告されます。静的な診断パネルは幅700ピクセル未満で縦に並びます。数値、軸の単位、保存フレームは保持しています。

## 新しいDirect円盤計算

記録した自己重力の例では、1太陽質量の恒星1個と、総円盤質量`1e-4 Msun`を持つ64円盤粒子を使いました。内縁・外縁は10 AU・100 AU、ソフトニングは0.05 AUです。リープフロッグ法、内縁の1周あたり80ステップ、継続時間は内縁軌道の0.2周で、合計16ステップです。

完全なスナップショット5個と、加速度、診断量、トラックを保存しました。独立計算では、ソフトニングを含むポテンシャルエネルギーに全2,080粒子対を使いました。最大相対エネルギードリフトは`3.4269160843e-8`、角運動量ドリフトは`3.6488949474e-16`でした。チェックポイントの位置、速度、質量は最終スナップショットと完全に一致しました。元版と最初の英語版を同じ設定で実行したとき、26個の数値データセットが全て完全一致しました。

## WHFastの診断修正

元のアダプターはREBOUND内部の力更新を呼び、その結果を慣性系の全加速度として書き出していました。Jacobi座標のWHFastでは、その内部更新は恒星と最初の粒子の対を省きます。この相互作用はKepler分割で扱うためです。その結果、最初の質量ゼロの円盤粒子について、保存加速度がゼロになっていました。

修正したアダプターは、現在の物理的位置、質量、`G`、Plummerソフトニングから診断用加速度を計算します。質量ゼロでない全ての重力源を加算し、自己力を除きます。実行中の積分器と分割フラグは変更しません。質量を持つ恒星が1個の場合、この計算量は粒子数に比例します。

修正した65粒子例は、全粒子の力確認と、ソフトニングゼロでの解析的な円軌道比較を通過しました。最初の円盤粒子の最大相対力差は約`1.29e-16`、円盤全体の円軌道位置の最大相対差は約`8.40e-16`でした。旧版の同一設定アーカイブから変わったのは加速度データセットだけです。位置、速度、診断量を含む残り25データセットは完全一致し、Directの回帰確認では全26データセットが完全一致しました。

別途、ソフトニング0と0.05 AUの試験で、メモリ上のREBOUNDコピーによる全重力計算と、ソフトニングを含む点質量式に診断値を照合しました。診断呼び出しの前後で、粒子の位相空間状態、保持されている内部加速度フィールド、時刻、時間刻み、分割フラグが変わらないことも確認しました。ソフトニングがゼロでない試験は、ある状態での診断定義を確認します。解析的なWHFast円軌道確認にはソフトニングゼロの例を使ってください。

欠陥のあった旧計算と失敗した確認は、所有者の準備記録に残っています。強化した検証プログラムは、その旧誤りを今も検出できます。閾値を保ち、粒子ごとの誤差を追加しました。

## 実行環境とソースの範囲

確認に使った中核環境はPython 3.11、NumPy 2.4.6、h5py 3.16.0、REBOUND 5.2.3です。この版のREBOUNDはチェックポイントのパス引数をASCIIで符号化するため、説明中のコマンドでは新しいASCII相対パスを使います。CLIは実行前に出力パスを確認します。

パッケージには元実装の19モジュールが入っています。加速度修正前に数式の実装を比較しました。ここで説明する円盤経路は実行可能な例ですが、モデル登録簿の一部は計画中のモデル群を記述しています。Hernquist経路にはAGAMAが必要で、依存ソフトがない場合は出力作成前に報告します。

<a id="chinese"></a>

# 已记录的检查

## 保留的星系团数据与图像

所含HDF5有160个有质量粒子、两个完整快照和三个诊断时刻，SHA-256与保留归档一致。本地准备时，独立对照了两个帧中每个绘制的空间坐标和质量与HDF5。128粒子的选择精确匹配随机种子20260901。对显示密度在网格上积分，每个时刻恢复约`1e15 Msun`。

离线页面使用[vendor-build.md](vendor-build.md#chinese)记录的源码构建包。已记录的浏览器检查阻断外部请求，覆盖桌面和390像素移动宽度，操作了播放、暂停、滑块选择和快速切换播放/暂停。新的命令可打断动画；其他动画错误会报告。静态诊断面板在700像素以下纵向排列。数值、坐标轴单位和保存帧保持原样。

## 新的Direct圆盘运行

记录的自引力示例采用一个太阳质量的恒星与64个圆盘粒子，圆盘总质量为`1e-4 Msun`。内、外半径为10和100 AU，软化长度0.05 AU；使用leapfrog法、每个内缘轨道周期80步，总时长0.2个内缘轨道周期，共16步。

保存了五个完整快照及加速度、诊断量和轨迹记录。独立计算使用全部2,080个粒子对求软化势能。最大相对能量漂移为`3.4269160843e-8`，角动量漂移为`3.6488949474e-16`。检查点的位置、速度和质量与最终快照完全一致。原始版与最初英文版在相同设置下产生的26个数值数据集完全一致。

## WHFast诊断修正

原适配器调用REBOUND内部力刷新，并把结果写作完整惯性系加速度。采用Jacobi坐标的WHFast在内部刷新时省略恒星/第一个粒子对，因为这部分相互作用由Kepler分裂处理。于是，第一个无质量圆盘粒子的保存加速度为零。

修正后的适配器用当前物理位置、质量、`G`及Plummer软化计算诊断加速度，累加所有非零质量源并排除自身作用力。它保持运行中积分器和分裂标志不变。只有一个有质量恒星时，计算量随粒子数线性增长。

修正后的65粒子示例通过了逐粒子力检查，以及零软化解析圆轨道比较。第一个圆盘粒子的最大相对力差约`1.29e-16`；整个圆盘最大的圆轨道位置相对差约`8.40e-16`。与旧版同参数归档相比，只有加速度数据集改变；其余25个数值数据集，包括位置、速度与诊断量，完全相同。Direct回归检查保留了全部26个数据集的精确一致。

独立的零和0.05 AU软化测试，将诊断量与内存中REBOUND副本的完整引力计算、软化点质量公式比较。测试还确认，调用诊断前后，粒子相空间状态、存储的内部加速度字段、时间、步长与分裂标志均未改变。非零软化测试检查的是给定状态下的诊断定义；WHFast解析轨道检查应使用零软化示例。

有缺陷的旧运行和失败检查保留在所有者的准备记录中。增强后的验证程序仍能检出旧错误。阈值维持原样，并加入了逐粒子误差。

## 运行环境与源码范围

已测试的核心环境为Python 3.11、NumPy 2.4.6、h5py 3.16.0及REBOUND 5.2.3。这个版本的REBOUND检查点路径参数使用ASCII编码，因此文档命令采用新的ASCII相对路径；CLI在启动前检查输出路径。

包内包含原实现的19个模块。在修正加速度前，已经比较了数值表达式。文档中的圆盘路径是可运行示例；部分模型注册项描述的是计划中的模型族。Hernquist路径需要AGAMA，缺少依赖时会在创建输出前报告。
