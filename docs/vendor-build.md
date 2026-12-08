# Plotly custom vendor build

`demo/assets/plotly-4.0.0.min.js` is a **custom Plotly.js 4.0.0 bundle**, built from the public npm source package. The existing filename is retained so the seven demo HTML references remain unchanged.

## Included features

The entry uses `plotly.js/lib/core` and explicitly registers `plotly.js/lib/scatter3d` and `plotly.js/lib/volume`. Core supplies scatter, the standard plotting API/components and the default English `en`/`en-US` locales. Calendars and map traces are not registered. No upstream algorithm, calendar data or locale string was patched.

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

Other trace names in the exported Plotly templates are schema/template defaults, not plotted data. The custom entry is:

```js
const Plotly = require('plotly.js/lib/core');
Plotly.register([
    require('plotly.js/lib/scatter3d'),
    require('plotly.js/lib/volume')
]);
module.exports = Plotly;
```

The official [core source](https://github.com/plotly/plotly.js/blob/v4.0.0/src/core.js) registers scatter and the English defaults. The official [gl3d entry](https://github.com/plotly/plotly.js/blob/v4.0.0/lib/index-gl3d.js) additionally registers calendars; that entry and the standard custom-bundle task were therefore not used.

## Source and toolchain

- Plotly source: [plotly.js 4.0.0 npm tarball](https://registry.npmjs.org/plotly.js/-/plotly.js-4.0.0.tgz).
- Build runtime: Node 24.22.3; npm 11.6.2 bootstrapped from its public tarball.
- Bundler: esbuild 0.28.1, with GLSL, inline CSS and environment plugins matching the upstream build configuration. Browser IIFE format, global name `Plotly`, ES2016 target, minification, no source map.
- Upstream aliases: `regl` to `@plotly/regl`, `stream` to `stream-browserify`; defines `global=window` and `define.amd=false`.
- Source integrity: the downloaded Plotly tarball matches the npm lockfile SHA-512. The selected upstream core/trace entry files and prebuilt stackgl module remain byte-identical to that tarball.

The private preparation directory retains `entry.js`, `build.cjs`, `package.json`, `package-lock.json`, isolated npm configuration, GET-only install logs, source hashes and dependency-license records. The lockfile includes all installed build dependencies; the bundle metafile identifies the emitted subset. Public source packages may contain unused calendars/maps, which do not enter the JavaScript bundle. Common upstream MapLibre CSS remains in the shared style input; no MapLibre JavaScript or map trace is bundled.

The public build recipe and dependency lock are in [tools/plotly-vendor](../tools/plotly-vendor/). With a compatible Node/npm installation, run from that directory:

```sh
npm ci --ignore-scripts --no-audit --no-fund
node build.cjs
```

This writes the custom JavaScript, external legal comments and bundler metafile locally. Compare the resulting bundle and legal comments with the included artifact before replacing it. Source-tarball and lock integrity checks from this preparation are retained in the owner's separate records.

The recorded preparation installer used a fresh environment with isolated user/global npm configs, cache and logs. Installation scripts, audit, fund and update notifications are disabled. The recorded install requests were GETs to the public npm registry; supplemental license sources were fetched with explicit GETs from public npm or GitHub source tarballs. No project data or personal configuration was sent.

## Checks before replacement

The language audit counts literal CJK characters and decodes JavaScript `\uXXXX`, `\u{...}` and `\xXX` escapes, including surrogate pairs. Both counts were **zero**. The dependency graph contains no `world-calendars`, calendar component, geographic alias package, map trace or MapLibre JavaScript input.

A local-file browser harness used a connection-blocking content policy and headless Chrome with software WebGL. It plotted scatter, scatter3d and volume, checked each resolved trace module, and confirmed the runtime trace schema contains exactly those names. All plots succeeded without page errors. An inspected screenshot contained 1847, 2549 and 13397 colored pixels in the respective chart regions. The bundle was replaced only after these checks passed.

At the vendor-replacement step, all eight HTML files remained byte-identical. Subsequent page changes added render-completion promises, responsive energy panels and shorter projection headings. The simulation payloads were retained. The final browser checks covered every demo page at desktop and mobile widths, including animation, slider and rapid play/pause operations.

## Current artifact

- File: `demo/assets/plotly-4.0.0.min.js`
- Size: **1782320 bytes**
- SHA-256: `7caaf1d42f17d7fd7343a99e273c74a4e0ffaf9ee8f09e114b03e8867447b68c`
- Dependency lock SHA-256: `f9ea7ad80a5df575c8ce12a84b802a7c68bf91e17f994c3f0e508645295e6bc1`

The replaced candidate vendor was overwritten directly; no old candidate library was retained. Original archives were not modified.

## Licenses

Plotly's unmodified MIT license is in [LICENSE.plotly.txt](../demo/assets/LICENSE.plotly.txt). The retained bundler legal comments are in [plotly-4.0.0.min.js.LEGAL.txt](../demo/assets/plotly-4.0.0.min.js.LEGAL.txt). [THIRD_PARTY.plotly-custom.txt](../demo/assets/THIRD_PARTY.plotly-custom.txt) contains package notices for the emitted package roots and a conservative collection from the upstream embedded stackgl dependency lock, including source locations and hashes. These cover MIT, BSD, Zlib and other upstream declarations; the custom build is not presented as owning that third-party code. The private toolchain records also retain npm's Artistic-2.0 license and installed build-dependency license identities.
