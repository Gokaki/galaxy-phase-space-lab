'use strict';
const fs = require('fs');
const esbuild = require('esbuild');
const {glsl} = require('esbuild-plugin-glsl');
const InlineCSSPlugin = require('esbuild-plugin-inline-css');
const {environmentPlugin} = require('esbuild-plugin-environment');
(async () => {
  const result = await esbuild.build({
    entryPoints: ['entry.js'], outfile: 'plotly-custom-4.0.0.min.js',
    format: 'iife', globalName: 'Plotly', platform: 'browser', bundle: true,
    minify: true, sourcemap: false, metafile: true, target: 'es2016',
    legalComments: 'external',
    banner: {js: '/*! Plotly.js 4.0.0 custom: core (scatter, en, en-US) + scatter3d + volume. MIT; see accompanying license notices. */'},
    plugins: [InlineCSSPlugin(), glsl({minify: true}), environmentPlugin({NODE_DEBUG: false})],
    alias: {regl: '@plotly/regl', stream: 'stream-browserify'},
    define: {global: 'window', 'define.amd': 'false'},
    logLevel: 'info'
  });
  fs.writeFileSync('metafile.json', JSON.stringify(result.metafile, null, 2) + '\n');
})();
