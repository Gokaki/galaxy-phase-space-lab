[English](#english) · [日本語](#japanese) · [中文](#chinese)

<a id="english"></a>

# Galaxy phase-space laboratory

I built this project to follow a gravitational model from its initial conditions to results that can be inspected and compared. The offline HTML views let a reader select a saved time, rotate or zoom a plot, and inspect particle quantities with their units. The Python entry point runs separate small disk calculations and records their settings and numerical checks.

This is the interactive-viewing project within my [celestial mechanics studies](docs/celestial-mechanics.md), ongoing since August 2026. The related studies examine [dynamical friction](https://github.com/Gokaki/dynamical-friction-nbody) and [comet orbits](https://github.com/Gokaki/comet-orbit-comparison), with their own models, methods and results.

[Architecture and file/data flow](docs/architecture.md)

Open the [offline demonstration](demo/index.html) to inspect positions, phase space, particle mass density and global diagnostics from a retained small cluster experiment. The pages and Plotly library load from local files.

## Inspect the cluster or run a disk calculation

Open the saved cluster example to inspect particle data and plotted quantities, or run a small disk calculation to check forces, orbits and diagnostics against the supplied references.

### Inspect the saved cluster without running a simulation

Download the repository and open [demo/index.html](demo/index.html) locally. GitHub's source preview displays HTML as code; the plots are designed to open in a browser from the local copy, with their adjacent assets.

1. Open a position view and use its Play, Pause and time slider controls to move between the saved states. Drag a 3D view to rotate it and scroll to zoom.
2. Compare a phase-space projection with the position view to inspect how the same retained sample relates position and velocity.
3. Open mass density and the energy/angular-momentum plots. Use [the metadata](demo/run-metadata.json) and [example notes](docs/example.md) to check units, particle counts and sampling before interpreting a visual change.

These are the actual retained plots, with numeric arrays embedded in the pages:

| Existing result | What to inspect |
|---|---|
| [3D positions](demo/spatial_3d_animation.html) and [x-y projection](demo/spatial_xy_animation.html) | Fixed sampled particle positions at the saved times |
| [3D phase space](demo/phase_space_3d_animation.html) | The phase-space view defined by the stored axes |
| [Radius–radial velocity](demo/phase_space_r_vr_animation.html) and [radius–azimuthal velocity](demo/phase_space_r_vphi_animation.html) | Cylindrical position/velocity relationships |
| [3D mass density](demo/mass_density_3d_animation.html) | Mass weights assigned to the display grid |
| [Energy and angular momentum](demo/energy_angular_momentum.html) | Global diagnostics over the retained calculation |

### Run and inspect a small disk calculation

Use the commands under “Run a small disk simulation” below. Choose the self-gravitating Direct example to include interactions between disk particles, or the zero-softening WHFast example for the analytic circular-orbit check. Set particle count, duration, timestep and softening before starting the integration.

The run writes `science_v2.h5`, a checkpoint and a manifest in the chosen directory. Run the archive audit and the separate verifier on that HDF5, then inspect the force and diagnostic checks before increasing particle count or duration. Use `demo/index.html` to view the separately saved cluster experiment.

## Design choices and iteration

Model specifications and a common unit system feed the backend; the HDF5 output retains particle states and diagnostics for later inspection. This allows a reader to question the plotted quantity without changing the integration. Fixed sampling seeds make the scatter sample reproducible, while density records its own mass weighting and sampling policy.

The offline views share a local plotting library. Use playback and time controls to inspect their saved frames. The CLI refuses an existing output directory so each run keeps its own settings and results.

A force check found a zero saved acceleration for the first WHFast disk particle. The adapter now calculates the full diagnostic force from physical positions and masses. The [validation record](docs/validation.md) describes that repair and the comparisons confirming unchanged trajectories. The separate Hernquist calculation requires AGAMA, which was unavailable in the preparation environment.


```mermaid
flowchart LR
  M[Disk model and initial conditions] --> R[REBOUND evolution]
  R --> H[Disk HDF5 snapshots and diagnostics]
  H --> V[Independent numerical checks]
  S[Saved cluster HDF5] --> P[Offline cluster views]
  V --> C[Compare physical and numerical choices]
  P --> C
```

## My contribution

I chose the physical questions and model comparisons, planned the numerical experiments and designed how a reader would inspect the results. I decided which quantities and units to show, how to select a saved time, and how to compare views using a fixed particle sample and display range. I checked the plots against the stored data and directed changes to playback, labels and the mobile layout. AI helps me write, revise and check code and organise experiment records, supporting my implementation decisions and review.

## From a model to a view

Model specifications and unit conversion determine the initial conditions and REBOUND evolution. The disk calculation saves particle states and diagnostics to HDF5; the Hernquist path uses AGAMA to construct equilibrium initial conditions. The separately saved cluster pages show positions, velocities and mass-weighted density using the sampling recorded in their metadata.

The model uses collisionless particle gravity. Each density voxel contains the sum of its particle mass weights divided by its volume. This grid describes a saved snapshot; the integration evolves particle positions and velocities, with no gas pressure or thermodynamics.

| View | Question it helps inspect |
|---|---|
| Position space | Where are the particles and how does the sampled distribution change? |
| Cylindrical phase space | How do radius, radial velocity and azimuthal velocity relate? |
| Mass density | What mass is assigned to each spatial bin? |
| Energy and angular momentum | How do global diagnostics change during the saved integration? |

## The retained cluster demonstration

The included example contains 160 particles and two saved times, 0 and approximately 20 Myr. The scatter view uses a fixed sample of 128 particles. Density uses all 160 particles on a 12-cell-per-axis grid. The stored integrated mass is approximately `1e15 Msun` at both times. Read [the example notes](docs/example.md) before interpreting the sampling and density values.


## Run a small disk simulation

From the repository root, create an environment and install the tested dependencies:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-tested.txt
.venv/bin/python scripts/run_small.py disk --self-gravity --particles 64 --orbits 0.2 --steps-per-orbit 80 --output runs/direct-check-001 --dry-run
.venv/bin/python scripts/run_small.py disk --self-gravity --particles 64 --orbits 0.2 --steps-per-orbit 80 --output runs/direct-check-001
.venv/bin/python scripts/run_small.py audit runs/direct-check-001/science_v2.h5
.venv/bin/python scripts/verify_run.py runs/direct-check-001/science_v2.h5 --dry-run
.venv/bin/python scripts/verify_run.py runs/direct-check-001/science_v2.h5
```

Choose a new ASCII relative output path for every run. The pipeline writes snapshots, accelerations, diagnostics, tracks, a checkpoint and a manifest. The separate verifier recalculates energy and forces from the saved particle states.

Inspect the run preview before starting. It lists the selected model and integrator, effective duration, saved-time counts and estimated scientific-array size. Duration and output spacing are rounded to integration steps: for example, `--orbits 0.21 --steps-per-orbit 80` gives 17 steps and an effective duration of 0.2125 inner orbits. A request that rounds to zero steps is rejected.

Use `--save-every-orbits` to set the spacing for saved states, accelerations and diagnostics. The default is one quarter of the requested duration, rounded to steps, with initial and final states included. Fewer saved times reduce archive size and diagnostic work. Keep the timestep and output schedule recorded when comparing calculations.

The run entry defaults to a limit of 100,000 integration steps and 10,000,000 particle pairs multiplied by steps. Exact energy diagnostics also evaluate particle pairs at saved diagnostic times. The disk array-size estimate is limited to 0.1 GiB. Inspect the preview before explicitly adjusting `--max-steps`, `--max-pair-steps` or `--max-output-gib`. File metadata and working arrays use additional space.

The verifier preview reads dataset dimensions and raw-array sizes before pairwise allocation. Its default limits are 512 particles, 128 full snapshots and 128 MiB of raw input arrays; `--max-particles`, `--max-snapshots` and `--max-input-mib` select explicit limits. Pairwise force recomputation also allocates distance and acceleration arrays. Start with a small archive when checking a new configuration.

For the non-self-gravitating circular-orbit example:

```sh
.venv/bin/python scripts/run_small.py disk --softening-au 0 --output runs/whfast-check-001
.venv/bin/python scripts/verify_run.py runs/whfast-check-001/science_v2.h5
```

The recorded examples use one star and 64 disk particles over 16 steps. The self-gravitating Direct run passed archive checks, independent force/energy calculations and checkpoint comparison. The WHFast example passed individual-particle force and analytic circular-orbit checks after the diagnostic repair described in [validation notes](docs/validation.md). These are short numerical and software checks; particle-number and timestep convergence require separate experiments.

The Hernquist calculation uses AGAMA for equilibrium sampling. It requires a separate [AGAMA installation](https://github.com/GalacticDynamics-Oxford/Agama/blob/master/INSTALL), which was unavailable in the preparation environment. Inspect its settings and dependency availability first:

```sh
.venv/bin/python scripts/run_small.py hernquist --output runs/hernquist-001 --dry-run
```

The offline cluster example has its own [metadata](demo/run-metadata.json) and [source HDF5](data/cluster-example.h5), including frame times, sampling seeds, masses and the source hash.

Run the CLI, input and allocation-limit checks with `.venv/bin/python -m unittest discover -s tests -v`.

## Reading the code and the result

Start with the model and units, then follow the selected backend into the run and HDF5 writer. The plot should be interpretable from the stored arrays and metadata. Numerical checks should address the specific model: an analytic orbit, force comparison, conservation diagnostic or convergence experiment as appropriate.

Use each result's model, particle count and time span when comparing runs. The included cluster pages show the saved states at two times; the disk examples have their own numerical checks.

## Third-party software

[REBOUND](https://rebound.readthedocs.io/) supplies N-body integration, and [AGAMA](https://github.com/GalacticDynamics-Oxford/Agama) supplies selected galactic modelling tools. The offline pages use Plotly.js under the MIT licence; its notice is included in [demo/assets/LICENSE.plotly.txt](demo/assets/LICENSE.plotly.txt). [Custom bundle and third-party notices](docs/vendor-build.md) record the selected upstream modules and build.

A licence for this project's own code and materials has not yet been selected.

### Complete licence texts for embedded dependencies

The retained custom-bundle notices include the weak-map Apache-2.0 attribution and numeric.js MIT declaration. The accompanying [Apache License 2.0](docs/assets/LICENSE.apache-2.0.txt) and [numeric.js licence](docs/assets/LICENSE.numeric.txt) retain the complete texts in this repository. Existing Plotly and dependency notices remain in `demo/assets/`; keep these files together when distributing the offline views. The numeric.js text comes from the original project's public licence file, and the Apache text from the Apache Software Foundation.

<a id="japanese"></a>

# 銀河の位相空間を調べる実験

重力モデルを初期条件からたどり、確認・比較できる結果にするために、このプロジェクトを作りました。オフラインHTMLでは保存時刻を選び、図を回転・拡大縮小し、単位とともに粒子の物理量を確認できます。Pythonの実行入口では、別の小規模円盤計算を実行し、設定と数値確認を記録します。

2026年8月から続けている[天体力学の学習](docs/celestial-mechanics.md#japanese)のうち、対話的な表示を扱うプロジェクトです。関連する学習には[力学的摩擦](https://github.com/Gokaki/dynamical-friction-nbody)と[彗星軌道](https://github.com/Gokaki/comet-orbit-comparison)があり、それぞれ独自のモデル、方法、結果を持ちます。

[構成とファイル・データの流れ](docs/architecture.md#japanese)

[オフラインのデモ](demo/index.html)を開くと、保存した小規模な銀河団実験の位置、位相空間、粒子の質量密度、系全体の診断量を確認できます。ページとPlotlyライブラリはローカルファイルから読み込みます。

## 銀河団を見る、または円盤を計算する

保存済み銀河団の例で粒子データと表示量を確認するか、小規模な円盤を計算して、力、軌道、診断量を付属の参照値と照合できます。

### シミュレーションを実行せずに保存済み銀河団を見る

リポジトリをダウンロードし、[demo/index.html](demo/index.html)をローカルで開きます。GitHubのソースプレビューはHTMLをコードとして表示します。図は隣接する素材とともに、ローカルコピーをブラウザーで開いて使う構成です。

1. 位置の図を開き、Play、Pause、時刻スライダーで保存状態を切り替えます。3D表示をドラッグすると回転し、スクロールで拡大縮小できます。
2. 位相空間の投影を位置の図と比較し、同じ保存サンプルの位置と速度の関係を確認します。
3. 質量密度とエネルギー・角運動量の図を開きます。見た目の変化を解釈する前に、[メタデータ](demo/run-metadata.json)と[例の説明](docs/example.md#japanese)で単位、粒子数、サンプリングを確認してください。

次の図は実際に保存した結果で、数値配列を各ページに埋め込んでいます。

| 保存結果 | 確認する内容 |
|---|---|
| [3D位置](demo/spatial_3d_animation.html)と[x-y投影](demo/spatial_xy_animation.html) | 固定サンプルの保存時刻における粒子位置 |
| [3D位相空間](demo/phase_space_3d_animation.html) | 保存された軸の定義による位相空間表示 |
| [半径–動径速度](demo/phase_space_r_vr_animation.html)と[半径–方位角方向の速度](demo/phase_space_r_vphi_animation.html) | 円筒座標での位置と速度の関係 |
| [3D質量密度](demo/mass_density_3d_animation.html) | 表示格子に割り当てた質量の重み |
| [エネルギーと角運動量](demo/energy_angular_momentum.html) | 保存された計算中の系全体の診断量 |

### 小規模な円盤を計算して確認する

下の「小規模な円盤シミュレーションを実行する」のコマンドを使います。円盤粒子間の相互作用を含める場合は自己重力を含むDirect例、解析的な円軌道を確認する場合はソフトニングゼロのWHFast例を選びます。積分前に粒子数、継続時間、時間刻み、ソフトニングを設定してください。

実行すると、選んだディレクトリに`science_v2.h5`、チェックポイント、マニフェストができます。そのHDF5にアーカイブ検査と別の検証プログラムを適用し、力と診断量の確認結果を読んでから粒子数や継続時間を増やしてください。別に保存した銀河団実験を見るには`demo/index.html`を使います。

## 設計上の選択と改良

モデルの定義と共通単位系をバックエンドに渡し、後から確認できるよう粒子状態と診断量をHDF5に保存します。これにより、積分を変更せずに表示量を検討できます。乱数シードを固定して散布図のサンプルを再現できるようにし、密度には独自の質量重みとサンプリング方針を記録します。

オフライン表示は共通のローカル描画ライブラリを使います。再生と時刻のコントロールで保存フレームを確認してください。CLIは既存の出力ディレクトリを拒否するため、各計算の設定と結果が個別に残ります。

力の確認で、最初のWHFast円盤粒子の保存加速度がゼロになっていることが分かりました。現在のアダプターは物理的位置と質量から完全な診断用の力を計算します。[検証記録](docs/validation.md#japanese)に修正と軌道が変わらないことを確認した比較を説明しています。別のHernquist計算にはAGAMAが必要ですが、準備環境では利用できませんでした。

```mermaid
flowchart LR
  M[円盤モデルと初期条件] --> R[REBOUNDによる時間発展]
  R --> H[円盤HDF5のスナップショットと診断量]
  H --> V[独立した数値確認]
  S[保存済み銀河団HDF5] --> P[オフラインの銀河団表示]
  V --> C[物理・数値設定の選択を比較]
  P --> C
```

## 私が担当したこと

物理的な問いとモデルの比較を選び、数値実験を計画し、読者が結果を確認する方法を設計しました。表示する量と単位、保存時刻の選び方、固定した粒子サンプルと表示範囲による比較方法を考えました。図を保存データと照合し、再生操作、ラベル、モバイルの配置の修正を進めました。AIはコードの作成・修正・確認と実験記録の整理を助け、私の実装上の判断と確認を支援しています。

## モデルから表示まで

モデルの定義と単位換算が、初期条件とREBOUNDによる時間発展を決めます。円盤計算は粒子状態と診断量をHDF5に保存し、Hernquistの経路はAGAMAで平衡初期条件を作ります。別に保存された銀河団ページは、メタデータに記録したサンプリングに従い、位置、速度、質量で重み付けした密度を表示します。

モデルは無衝突粒子の重力を扱います。密度の各ボクセルは、含まれる粒子の質量重みの和を体積で割った値です。この格子は保存済みスナップショットを表します。積分は粒子の位置と速度を発展させ、ガス圧や熱力学は含みません。

| 表示 | 確認できる問い |
|---|---|
| 位置空間 | 粒子はどこにあり、サンプリングした分布はどう変わるか |
| 円筒座標の位相空間 | 半径、動径速度、方位角方向の速度はどう関係するか |
| 質量密度 | 各空間ビンにどれだけの質量を割り当てるか |
| エネルギーと角運動量 | 保存された積分中に系全体の診断量がどう変わるか |

## 保存済み銀河団のデモ

同梱の例は160粒子を含み、保存時刻は0と約20 Myrの2つです。散布図は固定した128粒子のサンプルを使います。密度は全160粒子を使い、各軸12セルの格子に割り当てます。保存された積分質量は両時刻とも約`1e15 Msun`です。サンプリングや密度値を解釈する前に、[例の説明](docs/example.md#japanese)を読んでください。

## 小規模な円盤シミュレーションを実行する

リポジトリのルートで環境を作り、確認済みの依存ソフトをインストールします。

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-tested.txt
.venv/bin/python scripts/run_small.py disk --self-gravity --particles 64 --orbits 0.2 --steps-per-orbit 80 --output runs/direct-check-001 --dry-run
.venv/bin/python scripts/run_small.py disk --self-gravity --particles 64 --orbits 0.2 --steps-per-orbit 80 --output runs/direct-check-001
.venv/bin/python scripts/run_small.py audit runs/direct-check-001/science_v2.h5
.venv/bin/python scripts/verify_run.py runs/direct-check-001/science_v2.h5 --dry-run
.venv/bin/python scripts/verify_run.py runs/direct-check-001/science_v2.h5
```

計算ごとに新しいASCII相対出力パスを選びます。パイプラインはスナップショット、加速度、診断量、軌跡、チェックポイント、マニフェストを保存します。別の検証プログラムが、保存された粒子状態からエネルギーと力を再計算します。

開始前に実行プレビューを確認してください。選んだモデルと積分器、実際の継続時間、保存時刻数、科学データ配列の容量見積もりを表示します。継続時間と出力間隔は積分ステップに丸めます。例えば`--orbits 0.21 --steps-per-orbit 80`は17ステップ、実際の継続時間は内縁軌道周期の0.2125倍です。丸めて0ステップになる要求は拒否します。

`--save-every-orbits`で状態、加速度、診断量の保存間隔を設定します。既定値は要求した継続時間の4分の1をステップ単位に丸めたもので、初期と最終状態を含みます。保存時刻を減らすと、アーカイブ容量と診断の計算量を減らせます。計算を比較するときは時間刻みと出力スケジュールを記録してください。

実行入口の既定上限は100,000積分ステップと、粒子ペア数×ステップ数が10,000,000です。厳密なエネルギー診断も、保存された診断時刻で粒子対を評価します。円盤配列の容量見積もりの上限は0.1 GiBです。`--max-steps`、`--max-pair-steps`、`--max-output-gib`を明示的に変更する前にプレビューを確認してください。ファイルのメタデータと作業配列には追加の容量が必要です。

検証プレビューは、粒子対のメモリ確保前にデータセットの次元と生配列の容量を読みます。既定上限は512粒子、128完全スナップショット、128 MiBの入力生配列です。`--max-particles`、`--max-snapshots`、`--max-input-mib`で上限を明示できます。力の再計算は距離と加速度の配列も確保します。新しい設定を確認するときは小さなアーカイブから始めてください。

自己重力を含めない円軌道の例は次のとおりです。

```sh
.venv/bin/python scripts/run_small.py disk --softening-au 0 --output runs/whfast-check-001
.venv/bin/python scripts/verify_run.py runs/whfast-check-001/science_v2.h5
```

記録された例は恒星1個と円盤64粒子を16ステップ進めています。自己重力を含むDirect計算はアーカイブ確認、独立の力・エネルギー計算、チェックポイント比較を通過しました。WHFast例は[検証ノート](docs/validation.md#japanese)の診断修正後、粒子ごとの力と解析的な円軌道の確認を通過しました。これらは短時間の数値・ソフトウェア確認です。粒子数と時間刻みの収束には別の実験が必要です。

Hernquist計算はAGAMAで平衡状態をサンプリングします。別途[AGAMAのインストール](https://github.com/GalacticDynamics-Oxford/Agama/blob/master/INSTALL)が必要ですが、準備環境では利用できませんでした。まず設定と依存ソフトの利用可否を確認してください。

```sh
.venv/bin/python scripts/run_small.py hernquist --output runs/hernquist-001 --dry-run
```

オフラインの銀河団例には独自の[メタデータ](demo/run-metadata.json)と[元HDF5](data/cluster-example.h5)があり、フレーム時刻、サンプリングのシード、質量、元ファイルのハッシュを含みます。

CLI、入力、メモリ確保上限の確認は`.venv/bin/python -m unittest discover -s tests -v`で実行します。

## コードと結果の読み方

モデルと単位から始め、選んだバックエンドを経て実行処理とHDF5書き込みをたどってください。図は保存配列とメタデータから解釈できるようにします。数値確認はモデルに合わせ、解析軌道、力の比較、保存量の診断、収束実験などを選びます。

計算を比較するときは、それぞれのモデル、粒子数、時間範囲を使ってください。同梱の銀河団ページは2時刻の保存状態を示し、円盤例には独自の数値確認があります。

## 外部ソフトウェア

[REBOUND](https://rebound.readthedocs.io/)はN体積分を、[AGAMA](https://github.com/GalacticDynamics-Oxford/Agama)は一部の銀河モデル作成ツールを提供します。オフラインページはMITライセンスのPlotly.jsを使い、その通知は[demo/assets/LICENSE.plotly.txt](demo/assets/LICENSE.plotly.txt)にあります。[カスタムバンドルと外部ソフトウェアの通知](docs/vendor-build.md#japanese)に、選択した上流モジュールとビルドを記録しています。

本プロジェクト独自のコードと資料のライセンスは、まだ選んでいません。

### 埋め込み依存ソフトのライセンス全文

カスタムバンドルの通知はweak-mapのApache-2.0帰属表示とnumeric.jsのMIT宣言を含みます。付属の[Apache License 2.0](docs/assets/LICENSE.apache-2.0.txt)と[numeric.jsライセンス](docs/assets/LICENSE.numeric.txt)に全文を保管しています。既存のPlotlyと依存ソフトの通知は`demo/assets/`にあります。オフライン表示を配布するときは、これらのファイルを一緒に保ってください。numeric.jsの文面は元プロジェクトの公開ライセンスファイル、Apacheの文面はApache Software Foundationから取得しました。

<a id="chinese"></a>

# 星系相空间实验

我建立这个项目，是为了从重力模型的初始条件一路追踪到可以检查和比较的结果。离线HTML视图让读者选择保存时刻、旋转或缩放图像，并查看带单位的粒子物理量。Python入口运行独立的小型圆盘计算，记录设置和数值检查。

这是我自2026年8月持续进行的[天体力学学习](docs/celestial-mechanics.md#chinese)中研究交互查看的项目。相关学习包括[动力学摩擦](https://github.com/Gokaki/dynamical-friction-nbody)和[彗星轨道](https://github.com/Gokaki/comet-orbit-comparison)，它们各有模型、方法和结果。

[架构与文件、数据流](docs/architecture.md#chinese)

打开[离线演示](demo/index.html)，可查看保留的小型星系团实验的位置、相空间、粒子质量密度及全局诊断量。页面和Plotly库均从本地文件加载。

## 检查星系团，或运行圆盘计算

打开保存的星系团示例，检查粒子数据和绘图物理量；也可以运行小型圆盘计算，用所附参考检查力、轨道和诊断量。

### 查看保存的星系团，无需运行模拟

下载仓库，在本地打开[demo/index.html](demo/index.html)。GitHub源码预览把HTML显示为代码；这些图应从本地副本连同相邻资源一起在浏览器打开。

1. 打开位置视图，使用Play、Pause及时间滑块切换保存状态。拖动三维视图可旋转，滚动可缩放。
2. 将相空间投影与位置视图比较，检查同一保留样本中位置与速度的关系。
3. 打开质量密度和能量、角动量图。解读视觉变化前，用[元数据](demo/run-metadata.json)和[示例说明](docs/example.md#chinese)检查单位、粒子数及采样。

以下是实际保留的图，各页嵌入数值数组：

| 已有结果 | 查看内容 |
|---|---|
| [三维位置](demo/spatial_3d_animation.html)与[x-y投影](demo/spatial_xy_animation.html) | 固定采样粒子在保存时刻的位置 |
| [三维相空间](demo/phase_space_3d_animation.html) | 按已存坐标轴定义呈现的相空间 |
| [半径—径向速度](demo/phase_space_r_vr_animation.html)与[半径—方位速度](demo/phase_space_r_vphi_animation.html) | 柱坐标位置与速度的关系 |
| [三维质量密度](demo/mass_density_3d_animation.html) | 分配到显示网格的质量权重 |
| [能量与角动量](demo/energy_angular_momentum.html) | 保留计算中的全局诊断量 |

### 运行并检查小型圆盘计算

使用下文“运行小型圆盘模拟”中的命令。要包含圆盘粒子间相互作用，选择自引力Direct示例；检查解析圆轨道，选择零软化WHFast示例。开始积分前，设定粒子数、时长、时间步长和软化长度。

运行会在所选目录写出`science_v2.h5`、检查点和清单。对该HDF5执行归档检查及独立验证器，检查力和诊断量结果后，再增加粒子数或时长。另行保存的星系团实验用`demo/index.html`查看。

## 设计选择与改进

模型定义及统一单位制传入后端，HDF5保存粒子状态与诊断量，供后续检查。读者因此可以检查绘制的物理量，而无需修改积分。固定采样种子使散点样本可复现；密度另行记录自己的质量加权与采样方式。

离线视图共用本地绘图库。使用播放与时间控件检查保存帧。CLI拒绝已有输出目录，让每次运行保留独立设置和结果。

一次力检查发现，第一个WHFast圆盘粒子的保存加速度为零。适配器现在从物理位置与质量计算完整诊断力。[验证记录](docs/validation.md#chinese)说明修复及确认轨迹未变的比较。独立的Hernquist计算需要AGAMA，准备环境中尚无该依赖。

```mermaid
flowchart LR
  M[圆盘模型与初始条件] --> R[REBOUND演化]
  R --> H[圆盘HDF5快照与诊断量]
  H --> V[独立数值检查]
  S[保存的星系团HDF5] --> P[离线星系团视图]
  V --> C[比较物理与数值选择]
  P --> C
```

## 我的工作

我选择物理问题与模型比较，规划数值实验，并设计读者检查结果的方式。我决定显示哪些量与单位、如何选择保存时刻，以及如何用固定粒子样本和显示范围比较视图。我把图与存储数据核对，并指导修改播放、标签及移动布局。AI帮助我编写、修改、检查代码和整理实验记录，支持我的实现判断与检查。

## 从模型到视图

模型定义与单位换算决定初始条件和REBOUND演化。圆盘计算把粒子状态与诊断量保存为HDF5；Hernquist流程用AGAMA构造平衡初始条件。独立保存的星系团页面按照元数据所记采样，显示位置、速度及质量加权密度。

模型采用无碰撞粒子引力。每个密度体素把其中粒子的质量权重求和后除以体积。该网格描述保存的快照；积分演化粒子位置和速度，不含气体压强或热力学。

| 视图 | 可帮助检查的问题 |
|---|---|
| 位置空间 | 粒子在哪里，采样分布如何变化？ |
| 柱坐标相空间 | 半径、径向速度与方位速度有何关系？ |
| 质量密度 | 每个空间分箱分配了多少质量？ |
| 能量与角动量 | 全局诊断量在保存的积分中如何变化？ |

## 保留的星系团演示

所含示例有160个粒子和两个保存时刻：0及约20 Myr。散点视图使用固定的128粒子样本。密度使用全部160粒子，在每轴12格的网格上计算。两个时刻存储的积分质量均约为`1e15 Msun`。解释采样及密度值前，请读[示例说明](docs/example.md#chinese)。

## 运行小型圆盘模拟

在仓库根目录创建环境并安装已测试依赖：

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-tested.txt
.venv/bin/python scripts/run_small.py disk --self-gravity --particles 64 --orbits 0.2 --steps-per-orbit 80 --output runs/direct-check-001 --dry-run
.venv/bin/python scripts/run_small.py disk --self-gravity --particles 64 --orbits 0.2 --steps-per-orbit 80 --output runs/direct-check-001
.venv/bin/python scripts/run_small.py audit runs/direct-check-001/science_v2.h5
.venv/bin/python scripts/verify_run.py runs/direct-check-001/science_v2.h5 --dry-run
.venv/bin/python scripts/verify_run.py runs/direct-check-001/science_v2.h5
```

每次运行选择新的ASCII相对输出路径。流程写出快照、加速度、诊断量、轨迹、检查点和清单。独立验证器从保存的粒子状态重算能量和力。

开始前检查运行预览，查看所选模型和积分器、实际时长、保存时刻数及科学数据数组容量估计。时长与输出间隔会舍入到积分步；例如`--orbits 0.21 --steps-per-orbit 80`得到17步，实际时长为内缘轨道周期的0.2125倍。舍入为零步的请求会被拒绝。

用`--save-every-orbits`设定状态、加速度与诊断量的保存间隔。默认取请求时长的四分之一，舍入到步，并包含初末状态。减少保存时刻可降低归档容量及诊断工作量。比较计算时，记录步长与输出安排。

运行入口默认最多100,000积分步，粒子对的数量与步数的乘积不超过10,000,000。精确能量诊断也在保存的诊断时刻计算粒子对。圆盘数组容量估计上限为0.1 GiB。明确调整`--max-steps`、`--max-pair-steps`或`--max-output-gib`前，先检查预览；文件元数据和工作数组还需要额外空间。

验证器预览在分配粒子对内存前读取数据集维度与原始数组容量。默认上限为512粒子、128完整快照、128 MiB原始输入数组；用`--max-particles`、`--max-snapshots`和`--max-input-mib`明确选择上限。逐对重算力还会分配距离和加速度数组。检查新设置时，从小归档开始。

非自引力圆轨道示例：

```sh
.venv/bin/python scripts/run_small.py disk --softening-au 0 --output runs/whfast-check-001
.venv/bin/python scripts/verify_run.py runs/whfast-check-001/science_v2.h5
```

已记录的示例以一个恒星和64个圆盘粒子运行16步。自引力Direct运行通过归档检查、独立力与能量计算和检查点比较。WHFast示例在[验证说明](docs/validation.md#chinese)所述诊断修复后，通过逐粒子力及解析圆轨道检查。这些是短时数值与软件检查；粒子数和步长收敛需要独立实验。

Hernquist计算用AGAMA采样平衡态，需要另行[安装AGAMA](https://github.com/GalacticDynamics-Oxford/Agama/blob/master/INSTALL)，准备环境中尚无该依赖。先查看设置及依赖可用性：

```sh
.venv/bin/python scripts/run_small.py hernquist --output runs/hernquist-001 --dry-run
```

离线星系团示例有独立[元数据](demo/run-metadata.json)和[源HDF5](data/cluster-example.h5)，包含帧时刻、采样种子、质量及源文件哈希。

使用`.venv/bin/python -m unittest discover -s tests -v`运行CLI、输入及内存分配上限检查。

## 阅读代码与结果

从模型和单位开始，沿选定后端追踪到运行及HDF5写入。图应能通过保存数组和元数据解释。数值检查应针对具体模型，按需要采用解析轨道、力比较、守恒诊断或收敛实验。

比较运行时，使用每份结果自己的模型、粒子数与时间跨度。所含星系团页面显示两个时刻的保存状态；圆盘示例有自己的数值检查。

## 第三方软件

[REBOUND](https://rebound.readthedocs.io/)提供N体积分，[AGAMA](https://github.com/GalacticDynamics-Oxford/Agama)提供部分星系建模工具。离线页面使用MIT许可证下的Plotly.js，声明见[demo/assets/LICENSE.plotly.txt](demo/assets/LICENSE.plotly.txt)。[定制构建及第三方声明](docs/vendor-build.md#chinese)记录所选上游模块和构建。

本项目自身代码和资料尚未选定许可证。

### 内嵌依赖的完整许可证

保留的定制构建声明包含weak-map的Apache-2.0归属及numeric.js的MIT声明。仓库附带[Apache License 2.0](docs/assets/LICENSE.apache-2.0.txt)与[numeric.js许可证](docs/assets/LICENSE.numeric.txt)全文。既有Plotly及依赖声明保留在`demo/assets/`；分发离线视图时将这些文件一起保留。numeric.js文本来自原项目公开许可证文件，Apache文本来自Apache Software Foundation。
