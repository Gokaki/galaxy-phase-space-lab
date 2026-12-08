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
