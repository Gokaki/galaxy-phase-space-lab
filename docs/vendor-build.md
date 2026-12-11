[English](#english) · [日本語](#japanese) · [中文](#chinese)

<a id="english"></a>

# Plotly custom vendor build

`demo/assets/plotly-4.0.0.min.js` is a custom Plotly.js 4.0.0 bundle built from the public npm source package. The demo pages load this local file.

## Included features

The entry uses `plotly.js/lib/core` and registers `plotly.js/lib/scatter3d` and `plotly.js/lib/volume`. Core supplies scatter, the plotting API and the English `en`/`en-US` defaults. These modules cover the trace types used by the demo pages.

An inspection of the actual `Plotly.newPlot` data and `Plotly.addFrames` data found:

| Demo page | Actual trace types |
|---|---|
| `energy_angular_momentum.html` | scatter |
| `spatial_xy_animation.html` | scatter |
| `phase_space_r_vr_animation.html` | scatter |
| `phase_space_r_vphi_animation.html` | scatter |
| `spatial_3d_animation.html` | scatter3d |
| `phase_space_3d_animation.html` | scatter3d |
| `mass_density_3d_animation.html` | volume |

The exported templates also contain default settings for other trace types. The actual plotted types are listed above. The bundle entry is:

```js
const Plotly = require('plotly.js/lib/core');
Plotly.register([
    require('plotly.js/lib/scatter3d'),
    require('plotly.js/lib/volume')
]);
module.exports = Plotly;
```

The official [core source](https://github.com/plotly/plotly.js/blob/v4.0.0/src/core.js) registers scatter and the English defaults. The [gl3d entry](https://github.com/plotly/plotly.js/blob/v4.0.0/lib/index-gl3d.js) adds calendars. This build uses the explicit core/trace imports shown above to select the required modules.

## Source and toolchain

- Plotly source: [plotly.js 4.0.0 npm tarball](https://registry.npmjs.org/plotly.js/-/plotly.js-4.0.0.tgz).
- Build runtime: Node 24.22.3; npm 11.6.2 bootstrapped from its public tarball.
- Bundler: esbuild 0.28.1, with GLSL, inline CSS and environment plugins matching the upstream build configuration. Browser IIFE format, global name `Plotly`, ES2016 target, minification, no source map.
- Upstream aliases: `regl` to `@plotly/regl`, `stream` to `stream-browserify`; defines `global=window` and `define.amd=false`.
- Source integrity: the downloaded Plotly tarball matches the npm lockfile SHA-512. The selected upstream core/trace entry files and prebuilt stackgl module remain byte-identical to that tarball.

The dependency lock records the installed build dependencies, and the bundler metafile identifies the emitted subset. Shared upstream styles include MapLibre CSS; the JavaScript bundle contains the selected scatter, scatter3d and volume modules.

The public build recipe and dependency lock are in [tools/plotly-vendor](../tools/plotly-vendor/). With a compatible Node/npm installation, run from that directory:

```sh
npm ci --ignore-scripts --no-audit --no-fund
node build.cjs
```

This writes the custom JavaScript, legal comments and bundler metafile locally. Compare the resulting bundle and legal comments with the included artifact before replacing it.

## Build checks

The recorded language check found zero literal or escaped CJK characters after decoding JavaScript character escapes. The dependency graph was checked against the selected trace modules.

A local-file browser check used a connection-blocking content policy and headless Chrome with software WebGL. It rendered scatter, scatter3d and volume and confirmed those runtime trace modules. All plots rendered without page errors.

Browser checks covered every demo page at desktop and mobile widths, including animation, slider selection and rapid play/pause. Responsive energy panels and revised labels retained the simulation arrays and saved frames.

## Current artifact

- File: `demo/assets/plotly-4.0.0.min.js`
- Size: **1782320 bytes**
- SHA-256: `7caaf1d42f17d7fd7343a99e273c74a4e0ffaf9ee8f09e114b03e8867447b68c`
- Dependency lock SHA-256: `f9ea7ad80a5df575c8ce12a84b802a7c68bf91e17f994c3f0e508645295e6bc1`


## Licenses

Plotly's unmodified MIT license is in [LICENSE.plotly.txt](../demo/assets/LICENSE.plotly.txt). The bundler legal comments are in [plotly-4.0.0.min.js.LEGAL.txt](../demo/assets/plotly-4.0.0.min.js.LEGAL.txt). [THIRD_PARTY.plotly-custom.txt](../demo/assets/THIRD_PARTY.plotly-custom.txt) contains notices for emitted packages and the upstream embedded stackgl dependencies, with source locations and hashes. These retain the MIT, BSD, Zlib and other upstream declarations. Keep the licence texts and notices with the bundle when distributing the offline pages.

<a id="japanese"></a>

# Plotlyのカスタムビルド

`demo/assets/plotly-4.0.0.min.js`は、公開npmソースパッケージからビルドしたPlotly.js 4.0.0のカスタムバンドルです。デモページはこのローカルファイルを読み込みます。

## 含まれる機能

エントリーは`plotly.js/lib/core`を使い、`plotly.js/lib/scatter3d`と`plotly.js/lib/volume`を登録します。coreはscatter、描画API、英語の`en`・`en-US`既定値を提供します。このモジュール構成でデモページのトレース型を扱えます。

実際の`Plotly.newPlot`と`Plotly.addFrames`のデータを調べた結果は次のとおりです。

| デモページ | 実際のトレース型 |
|---|---|
| `energy_angular_momentum.html` | scatter |
| `spatial_xy_animation.html` | scatter |
| `phase_space_r_vr_animation.html` | scatter |
| `phase_space_r_vphi_animation.html` | scatter |
| `spatial_3d_animation.html` | scatter3d |
| `phase_space_3d_animation.html` | scatter3d |
| `mass_density_3d_animation.html` | volume |

エクスポートされたテンプレートには、他のトレース型の既定設定も含まれます。実際に描いた型は上表のとおりです。バンドルのエントリーは次の内容です。

```js
const Plotly = require('plotly.js/lib/core');
Plotly.register([
    require('plotly.js/lib/scatter3d'),
    require('plotly.js/lib/volume')
]);
module.exports = Plotly;
```

公式の[coreソース](https://github.com/plotly/plotly.js/blob/v4.0.0/src/core.js)はscatterと英語の既定値を登録します。[gl3dエントリー](https://github.com/plotly/plotly.js/blob/v4.0.0/lib/index-gl3d.js)はcalendarも追加します。このビルドは上記のcoreと各トレースの明示的なインポートで必要なモジュールを選びます。

## ソースとツール

- Plotlyソース：[plotly.js 4.0.0のnpm tarball](https://registry.npmjs.org/plotly.js/-/plotly.js-4.0.0.tgz)。
- ビルド環境：Node 24.22.3、公開tarballから用意したnpm 11.6.2。
- バンドラー：esbuild 0.28.1。GLSL、インラインCSS、環境プラグインは上流のビルド設定に合わせています。ブラウザー向けIIFE、グローバル名`Plotly`、ES2016対象、minify有効、ソースマップなし。
- 上流のエイリアス：`regl`から`@plotly/regl`、`stream`から`stream-browserify`。定義は`global=window`と`define.amd=false`。
- ソース整合性：ダウンロードしたPlotly tarballのSHA-512はnpm lockfileと一致します。選択した上流core・トレースのエントリーファイルと、ビルド済みstackglモジュールはtarball内のものとバイト単位で一致します。

依存関係のlockfileにインストールしたビルド依存を記録し、バンドラーのmetafileに出力した部分を記録しています。共通の上流スタイルにはMapLibre CSSが含まれます。JavaScriptバンドルは選択したscatter、scatter3d、volumeモジュールを含みます。

公開ビルド手順と依存関係のlockfileは[tools/plotly-vendor](../tools/plotly-vendor/)にあります。対応するNode/npm環境で、そのディレクトリから実行します。

```sh
npm ci --ignore-scripts --no-audit --no-fund
node build.cjs
```

カスタムJavaScript、法的表示、バンドラーのmetafileをローカルに書き出します。既存のバンドルを置き換える前に、生成物と法的表示を同梱のものと比較してください。

## ビルドの確認

記録された言語確認では、JavaScript文字エスケープを復号した後、直接記載されたCJK文字もエスケープされたCJK文字も0個でした。依存グラフは選択したトレースモジュールと照合しました。

ローカルファイルのブラウザー確認では、接続を遮断するコンテンツポリシーとソフトウェアWebGLを使うheadless Chromeを使用しました。scatter、scatter3d、volumeを描画し、実行時の各トレースモジュールを確認しました。全ての図がページエラーなしで描画されました。

全デモページをデスクトップ幅とモバイル幅で確認し、アニメーション、スライダー選択、素早い再生・停止の切り替えを操作しました。幅に応じたエネルギーパネルと修正ラベルは、シミュレーション配列と保存フレームを保っています。

## 現在のファイル

- ファイル：`demo/assets/plotly-4.0.0.min.js`
- 容量：**1782320 bytes**
- SHA-256：`7caaf1d42f17d7fd7343a99e273c74a4e0ffaf9ee8f09e114b03e8867447b68c`
- 依存関係lockfileのSHA-256：`f9ea7ad80a5df575c8ce12a84b802a7c68bf91e17f994c3f0e508645295e6bc1`

## ライセンス

Plotlyの変更していないMITライセンスは[LICENSE.plotly.txt](../demo/assets/LICENSE.plotly.txt)、バンドラーの法的表示は[plotly-4.0.0.min.js.LEGAL.txt](../demo/assets/plotly-4.0.0.min.js.LEGAL.txt)にあります。[THIRD_PARTY.plotly-custom.txt](../demo/assets/THIRD_PARTY.plotly-custom.txt)は、出力されたパッケージと上流に埋め込まれたstackgl依存の通知、ソース位置、ハッシュを含みます。MIT、BSD、Zlibなど上流の宣言を保っています。オフラインページを配布するときは、ライセンス文と通知をバンドルに添えてください。

<a id="chinese"></a>

# Plotly定制构建

`demo/assets/plotly-4.0.0.min.js`是从公开npm源码包构建的Plotly.js 4.0.0定制包。演示页面加载该本地文件。

## 所含功能

入口使用`plotly.js/lib/core`并注册`plotly.js/lib/scatter3d`和`plotly.js/lib/volume`。core提供scatter、绘图API及英语`en`、`en-US`默认设置。这些模块覆盖演示页面实际使用的轨迹类型。

检查实际`Plotly.newPlot`与`Plotly.addFrames`数据，得到：

| 演示页面 | 实际轨迹类型 |
|---|---|
| `energy_angular_momentum.html` | scatter |
| `spatial_xy_animation.html` | scatter |
| `phase_space_r_vr_animation.html` | scatter |
| `phase_space_r_vphi_animation.html` | scatter |
| `spatial_3d_animation.html` | scatter3d |
| `phase_space_3d_animation.html` | scatter3d |
| `mass_density_3d_animation.html` | volume |

导出的模板也含有其他轨迹类型的默认设置，实际绘制的类型如上表。构建入口如下：

```js
const Plotly = require('plotly.js/lib/core');
Plotly.register([
    require('plotly.js/lib/scatter3d'),
    require('plotly.js/lib/volume')
]);
module.exports = Plotly;
```

官方[core源码](https://github.com/plotly/plotly.js/blob/v4.0.0/src/core.js)注册scatter和英语默认设置；[gl3d入口](https://github.com/plotly/plotly.js/blob/v4.0.0/lib/index-gl3d.js)还加入calendar。本构建通过上面的core与各轨迹类型的显式导入，选择需要的模块。

## 源码与工具链

- Plotly源码：[plotly.js 4.0.0 npm压缩包](https://registry.npmjs.org/plotly.js/-/plotly.js-4.0.0.tgz)。
- 构建运行环境：Node 24.22.3；从公开压缩包准备的npm 11.6.2。
- 打包器：esbuild 0.28.1，GLSL、内联CSS及环境插件与上游构建配置一致。浏览器IIFE格式，全局名称`Plotly`，目标ES2016，启用压缩，不生成source map。
- 上游别名：`regl`指向`@plotly/regl`，`stream`指向`stream-browserify`；定义`global=window`和`define.amd=false`。
- 源码完整性：下载的Plotly压缩包与npm lockfile中的SHA-512一致。所选上游core、轨迹入口文件和预构建stackgl模块均与压缩包逐字节相同。

依赖锁文件记录已安装的构建依赖，打包器metafile标明实际输出的部分。共用上游样式包含MapLibre CSS；JavaScript包包含所选scatter、scatter3d和volume模块。

公开构建方法与依赖锁文件位于[tools/plotly-vendor](../tools/plotly-vendor/)。使用兼容的Node/npm，在该目录运行：

```sh
npm ci --ignore-scripts --no-audit --no-fund
node build.cjs
```

这会在本地写出定制JavaScript、法律声明和打包器metafile。替换现有包前，把生成的包及法律声明与所含版本比较。

## 构建检查

已记录的语言检查在解码JavaScript字符转义后，发现直接写出和转义的CJK字符均为零。依赖图已与所选轨迹模块核对。

本地文件浏览器检查采用阻断连接的内容策略，以及使用软件WebGL的headless Chrome。检查绘制了scatter、scatter3d和volume，并确认运行时对应模块；所有图均无页面错误。

浏览器检查覆盖各演示页面的桌面和移动宽度，以及动画、滑块选择、快速播放与暂停。响应式能量面板与修改后的标签保留了模拟数组及保存帧。

## 当前文件

- 文件：`demo/assets/plotly-4.0.0.min.js`
- 大小：**1782320 bytes**
- SHA-256：`7caaf1d42f17d7fd7343a99e273c74a4e0ffaf9ee8f09e114b03e8867447b68c`
- 依赖锁文件SHA-256：`f9ea7ad80a5df575c8ce12a84b802a7c68bf91e17f994c3f0e508645295e6bc1`

## 许可证

Plotly未修改的MIT许可证位于[LICENSE.plotly.txt](../demo/assets/LICENSE.plotly.txt)，打包器法律声明位于[plotly-4.0.0.min.js.LEGAL.txt](../demo/assets/plotly-4.0.0.min.js.LEGAL.txt)。[THIRD_PARTY.plotly-custom.txt](../demo/assets/THIRD_PARTY.plotly-custom.txt)包含所输出包及上游内嵌stackgl依赖的声明、来源位置和哈希，保留MIT、BSD、Zlib等上游声明。分发离线页面时，将许可证文本、声明与构建包一起保留。
