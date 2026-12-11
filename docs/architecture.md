[English](#english) · [日本語](#japanese) · [中文](#chinese)

<a id="english"></a>

# Architecture and data flow

[Usage](../README.md) · [Recorded validation](validation.md) · [Historical cluster example](example.md)

Choose the disk calculation to run a small numerical experiment, the Hernquist calculation for AGAMA equilibrium sampling, or the saved cluster pages to inspect the existing visualisation.

## Directory responsibilities

| Path | Role |
|---|---|
| [src/galaxy_lab/cli.py](../src/galaxy_lab/cli.py) and [scripts/run_small.py](../scripts/run_small.py) | Parse arguments and select an existing calculation or archive audit |
| [models/](../src/galaxy_lab/models/) and [units/system.py](../src/galaxy_lab/units/system.py) | Model specifications, initial-state sampling and a common unit system |
| [backends/](../src/galaxy_lab/backends/) | Particle-state contracts and adapters for REBOUND or AGAMA |
| [runner/](../src/galaxy_lab/runner/) | Schedule evolution, diagnostics and output |
| [io/](../src/galaxy_lab/io/) | Tiered HDF5 v2 writer and archive integrity checks |
| [storage/hdf5.py](../src/galaxy_lab/storage/hdf5.py) | Separate V1 snapshot writer |
| [analysis/](../src/galaxy_lab/analysis/) and [validation/](../src/galaxy_lab/validation/) | Saved-state reading, mass assignment, diagnostics and analytic references |
| [data/cluster-example.h5](../data/cluster-example.h5) and [demo/](../demo/) | Retained cluster data and offline plots |
| [tools/plotly-vendor/](../tools/plotly-vendor/) | Plotting-library build recipe, separate from the physical calculation |

## Runnable disk path

`scripts/run_small.py` adds the source checkout to the import path and calls `cli.main()`. The `disk` command creates `ProtoplanetaryDiskSpec` and `DiskRunPolicy` from arguments. It checks the requested steps, work and archive-size limits before building schedules or creating a directory. `--dry-run` returns the resolved model, effective schedule and size estimate; a run calls `run_protoplanetary_disk()` in [the disk runner](../src/galaxy_lab/runner/protoplanetary_disk_pipeline.py).

The runner estimates output size and builds the sampling schedule. `sample_cold_keplerian_disk()` produces the initial particle state; `ReboundDiskBackend` initializes and advances REBOUND. The self-gravitating example uses Direct/leapfrog. The non-self-gravitating example uses WHFast; use the documented zero-softening setting for its analytic circular-orbit check.

`TieredHDF5WriterV2` stores full snapshots, accelerations, diagnostics and selected particle tracks on their corresponding time axes. A completed run writes:

| File in the chosen run directory | Use |
|---|---|
| `science_v2.h5` | Inspect particle states, identities, masses and stored diagnostics |
| `rebound_checkpoint.bin` | REBOUND state checkpoint, distinct from the scientific HDF5 |
| `manifest.json` | Model/run settings, budget, result status and archive audit |

The CLI requires a fresh ASCII relative output path for the checkpoint interface. [configs/small_disk.json](../configs/small_disk.json) lists reference arguments. Pass those values on the command line when selecting a run.

## Integrity and numerical checks

The `audit` command calls `audit_tiered_hdf5_v2()` to inspect archive structure, time axes, completeness and finite values. [scripts/verify_run.py](../scripts/verify_run.py) checks dataset dimensions and raw-array limits first, then recomputes forces and energy from the saved disk states and checks the relevant invariants or analytic orbit. Use its `--dry-run` to inspect sizes before pairwise allocation.

A diagnostic acceleration is distinct from an integrator's internal split-force workspace. The repaired `ReboundDiskBackend.accelerations()` evaluates physical diagnostic forces while retaining the live integration. The exact previous failure and recorded same-parameter comparisons are in the validation notes.

`tests/test_cli.py` checks previews, early parameter errors, existing destinations, missing dependencies and verifier allocation limits. The numerical checks in `verify_run.py` address the saved small-disk states. The separate AGAMA-dependent analytic modules require AGAMA to run.

## Other paths and version boundaries

The `hernquist` command previews its settings and AGAMA availability, and checks that dependency before creating run output. `runner/pipeline.py` uses AGAMA sampling, `ReboundBackend` evolution and the V1 `HDF5RunWriter` to write `science.h5`. Use the analysis `RunReader` for this V1 format. Use the tiered archive audit and `verify_run.py` for the V2 disk archive, `science_v2.h5`.

Open `demo/index.html` to view the saved cluster experiment. Its pages embed the plot arrays and load the adjacent Plotly library and local assets. [run-metadata.json](../demo/run-metadata.json) records the source hash, times, seeds and sampling. The disk CLI writes its own HDF5 and manifest; the cluster pages and their source HDF5 are a separate saved result.

Change model assumptions in `models/`, evolution behaviour in `backends/`, output scheduling in `runner/`, and storage/audit rules in `io/`. Change only HTML presentation when inspecting an existing view. Preserve the source data, schema, units and sampling metadata when comparing such revisions.

<a id="japanese"></a>

# 構成とデータの流れ

[使い方](../README.md#japanese) · [記録された検証](validation.md#japanese) · [保存済み銀河団の例](example.md#japanese)

小規模な数値実験には円盤計算、AGAMAによる平衡状態のサンプリングにはHernquist計算を選びます。保存済み銀河団のページでは既存の可視化を確認できます。

## 各ディレクトリの役割

| パス | 役割 |
|---|---|
| [src/galaxy_lab/cli.py](../src/galaxy_lab/cli.py)と[scripts/run_small.py](../scripts/run_small.py) | 引数を読み、既存の計算またはアーカイブ検査を選択 |
| [models/](../src/galaxy_lab/models/)と[units/system.py](../src/galaxy_lab/units/system.py) | モデルの定義、初期状態のサンプリング、共通の単位系 |
| [backends/](../src/galaxy_lab/backends/) | 粒子状態のデータ仕様とREBOUND・AGAMA用のアダプター |
| [runner/](../src/galaxy_lab/runner/) | 時間発展、診断量、出力のスケジュール管理 |
| [io/](../src/galaxy_lab/io/) | 階層別HDF5 v2書き込みとアーカイブ整合性の確認 |
| [storage/hdf5.py](../src/galaxy_lab/storage/hdf5.py) | 別形式であるV1スナップショットの書き込み |
| [analysis/](../src/galaxy_lab/analysis/)と[validation/](../src/galaxy_lab/validation/) | 保存状態の読み込み、質量割り当て、診断量、解析的な比較対象 |
| [data/cluster-example.h5](../data/cluster-example.h5)と[demo/](../demo/) | 保存済み銀河団データとオフラインの図 |
| [tools/plotly-vendor/](../tools/plotly-vendor/) | 物理計算とは別の、描画ライブラリのビルド手順 |

## 実行可能な円盤計算

`scripts/run_small.py`はソースのチェックアウトをインポートパスに追加し、`cli.main()`を呼びます。`disk`コマンドは引数から`ProtoplanetaryDiskSpec`と`DiskRunPolicy`を作ります。要求されたステップ数、計算量、アーカイブ容量の上限を、スケジュールの構築やディレクトリ作成前に確認します。`--dry-run`は確定したモデル、実際のスケジュール、容量見積もりを返します。実行時は[円盤の実行処理](../src/galaxy_lab/runner/protoplanetary_disk_pipeline.py)にある`run_protoplanetary_disk()`を呼びます。

実行処理は出力容量を見積もり、サンプリングのスケジュールを作ります。`sample_cold_keplerian_disk()`が初期粒子状態を生成し、`ReboundDiskBackend`がREBOUNDを初期化して時間発展させます。自己重力を含む例はDirect/leapfrog、含まない例はWHFastを使います。後者の解析的な円軌道確認には、説明されているソフトニングゼロの設定を使ってください。

`TieredHDF5WriterV2`は完全なスナップショット、加速度、診断量、選択した粒子の軌跡を、それぞれに対応する時刻軸で保存します。実行が完了すると次のファイルができます。

| 選んだ実行ディレクトリ内のファイル | 用途 |
|---|---|
| `science_v2.h5` | 粒子状態、識別子、質量、保存された診断量の確認 |
| `rebound_checkpoint.bin` | 科学データのHDF5とは別のREBOUND状態チェックポイント |
| `manifest.json` | モデル・実行設定、計算量と容量の見積もり、結果の状態、アーカイブ検査 |

チェックポイントのインターフェースに合わせ、CLIには新しいASCII相対出力パスが必要です。[configs/small_disk.json](../configs/small_disk.json)に参照用の引数があります。実行を選ぶ際、その値をコマンドラインで渡してください。

## 整合性と数値の確認

`audit`コマンドは`audit_tiered_hdf5_v2()`を呼び、アーカイブ構造、時刻軸、データの欠落、値が有限であることを調べます。[scripts/verify_run.py](../scripts/verify_run.py)はデータセットの次元と生配列の容量上限を先に確認し、保存された円盤状態から力とエネルギーを再計算して、対応する保存量または解析軌道を確認します。粒子対の計算用メモリを確保する前に、`--dry-run`で容量を確認できます。

診断用加速度と、積分器内部で分割した力の作業領域は異なります。修正された`ReboundDiskBackend.accelerations()`は、実行中の積分を保ちながら物理的な診断用の力を評価します。以前の不具合と、同じ設定で記録した比較の詳細は検証ノートにあります。

`tests/test_cli.py`はプレビュー、パラメータの早期エラー、既存の出力先、依存ソフトの欠落、検証プログラムのメモリ確保上限を確認します。`verify_run.py`の数値確認は保存された小規模円盤の状態を対象とします。別のAGAMA依存の解析モジュールを実行するにはAGAMAが必要です。

## その他の処理と形式の区別

`hernquist`コマンドは設定とAGAMAの利用可否をプレビューし、出力の作成前に依存関係を確認します。`runner/pipeline.py`はAGAMAによるサンプリング、`ReboundBackend`による時間発展、V1の`HDF5RunWriter`を使い、`science.h5`を書きます。このV1形式には解析用の`RunReader`を使ってください。V2円盤アーカイブ`science_v2.h5`には階層別アーカイブ検査と`verify_run.py`を使います。

保存済みの銀河団実験を見るには`demo/index.html`を開きます。ページ内に描画配列が埋め込まれており、隣接するPlotlyライブラリとローカル素材を読み込みます。[run-metadata.json](../demo/run-metadata.json)にはソースのハッシュ、時刻、乱数シード、サンプリングを記録しています。円盤CLIは独自のHDF5とマニフェストを書き、銀河団のページとその元HDF5は別の保存結果です。

モデルの仮定は`models/`、時間発展の動作は`backends/`、出力のスケジュールは`runner/`、保存と検査の規則は`io/`で変更します。既存の表示を調べる場合はHTML表示だけを変更してください。そのような改訂を比較する際は、元データ、スキーマ、単位、サンプリング情報を保ちます。

<a id="chinese"></a>

# 架构与数据流

[用法](../README.md#chinese) · [已记录的验证](validation.md#chinese) · [保存的星系团示例](example.md#chinese)

运行小型数值实验时选择圆盘计算；用AGAMA采样平衡态时选择Hernquist计算；检查已有可视化时打开保存的星系团页面。

## 目录职责

| 路径 | 职责 |
|---|---|
| [src/galaxy_lab/cli.py](../src/galaxy_lab/cli.py)和[scripts/run_small.py](../scripts/run_small.py) | 解析参数并选择已有计算或归档检查 |
| [models/](../src/galaxy_lab/models/)和[units/system.py](../src/galaxy_lab/units/system.py) | 模型定义、初态采样和统一单位制 |
| [backends/](../src/galaxy_lab/backends/) | 粒子状态数据约定及REBOUND、AGAMA适配器 |
| [runner/](../src/galaxy_lab/runner/) | 安排演化、诊断与输出 |
| [io/](../src/galaxy_lab/io/) | 分层HDF5 v2写入和归档完整性检查 |
| [storage/hdf5.py](../src/galaxy_lab/storage/hdf5.py) | 独立的V1快照写入器 |
| [analysis/](../src/galaxy_lab/analysis/)和[validation/](../src/galaxy_lab/validation/) | 读取保存状态、分配质量、诊断与解析参考 |
| [data/cluster-example.h5](../data/cluster-example.h5)和[demo/](../demo/) | 保留的星系团数据及离线图像 |
| [tools/plotly-vendor/](../tools/plotly-vendor/) | 与物理计算分开的绘图库构建方法 |

## 可运行的圆盘流程

`scripts/run_small.py`把源码检出目录加入导入路径，并调用`cli.main()`。`disk`命令根据参数创建`ProtoplanetaryDiskSpec`和`DiskRunPolicy`，在生成时间安排或创建目录前，检查所请求的步数、工作量及归档容量限制。`--dry-run`返回确定后的模型、实际时间安排和容量估计；实际运行调用[圆盘运行器](../src/galaxy_lab/runner/protoplanetary_disk_pipeline.py)中的`run_protoplanetary_disk()`。

运行器估算输出容量并生成采样安排。`sample_cold_keplerian_disk()`产生初始粒子状态；`ReboundDiskBackend`初始化并推进REBOUND。自引力示例采用Direct/leapfrog，非自引力示例采用WHFast；后者的解析圆轨道检查使用文档中的零软化设置。

`TieredHDF5WriterV2`在各自对应的时间轴上保存完整快照、加速度、诊断量及选定粒子的轨迹。运行完成后写出：

| 所选运行目录中的文件 | 用途 |
|---|---|
| `science_v2.h5` | 检查粒子状态、身份、质量及保存的诊断量 |
| `rebound_checkpoint.bin` | REBOUND状态检查点，与科学HDF5分开 |
| `manifest.json` | 模型与运行设置、计算和容量预算、结果状态及归档检查 |

检查点接口要求CLI使用新的ASCII相对输出路径。[configs/small_disk.json](../configs/small_disk.json)列出参考参数；选择运行时，把这些值传入命令行。

## 完整性与数值检查

`audit`命令调用`audit_tiered_hdf5_v2()`，检查归档结构、时间轴、完整性和有限值。[scripts/verify_run.py](../scripts/verify_run.py)先检查数据集维度及原始数组容量限制，再从保存的圆盘状态重算力和能量，检查相应的不变量或解析轨道。分配粒子对计算所需内存前，可用`--dry-run`检查容量。

诊断加速度与积分器内部的分裂力工作区含义不同。修复后的`ReboundDiskBackend.accelerations()`在保持当前积分运行状态的同时，计算物理诊断力。原错误及已记录的同参数比较见验证说明。

`tests/test_cli.py`检查预览、参数提前报错、已有输出目录、缺少依赖和验证器的内存分配限制。`verify_run.py`中的数值检查针对保存的小型圆盘状态。另行依赖AGAMA的解析模块需要安装AGAMA才能运行。

## 其他流程与版本区别

`hernquist`命令预览设置和AGAMA可用性，并在创建输出前检查该依赖。`runner/pipeline.py`使用AGAMA采样、`ReboundBackend`演化及V1的`HDF5RunWriter`，写出`science.h5`。V1格式使用分析用的`RunReader`；V2圆盘归档`science_v2.h5`则使用分层归档检查和`verify_run.py`。

打开`demo/index.html`可查看保存的星系团实验。页面嵌入绘图数组，并加载相邻的Plotly库与本地资源。[run-metadata.json](../demo/run-metadata.json)记录源文件哈希、时间、随机种子和采样。圆盘CLI另行写出HDF5和清单；星系团页面及其源HDF5是独立保存的结果。

修改模型假设用`models/`，修改演化行为用`backends/`，修改输出安排用`runner/`，修改存储与检查规则用`io/`。检查已有视图时只改HTML呈现。比较这些修改时，保留源数据、数据结构、单位及采样元数据。
