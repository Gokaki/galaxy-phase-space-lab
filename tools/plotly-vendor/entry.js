'use strict';
const Plotly = require('plotly.js/lib/core');
Plotly.register([
    require('plotly.js/lib/scatter3d'),
    require('plotly.js/lib/volume')
]);
module.exports = Plotly;
