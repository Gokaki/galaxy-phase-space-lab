/* Stack the two diagnostic panels on narrow screens without changing their data. */
(function () {
  'use strict';
  const ready = window.demoReady;
  window.demoReady = ready.then(function () {
    const plot = document.getElementById('plot');
    const copy = value => JSON.parse(JSON.stringify(value));
    const original = {
      height: plot._fullLayout.height,
      title: copy(plot.layout.title),
      margin: copy(plot.layout.margin),
      annotations: copy(plot.layout.annotations),
      'xaxis.domain': copy(plot.layout.xaxis.domain),
      'xaxis2.domain': copy(plot.layout.xaxis2.domain),
      'yaxis.domain': copy(plot.layout.yaxis.domain),
      'yaxis2.domain': copy(plot.layout.yaxis2.domain)
    };
    let compact;
    let lastWidth;
    function adapt() {
      const next = window.innerWidth < 700;
      const width = Math.round(plot.getBoundingClientRect().width);
      if (compact === next && lastWidth === width) return Promise.resolve();
      const sameMode = compact === next;
      compact = next;
      lastWidth = width;
      if (sameMode) return Plotly.relayout(plot, {width});
      if (!next) return Plotly.relayout(plot, Object.assign(copy(original), {width}));
      const annotations = copy(original.annotations);
      annotations[0].x = 0.5;
      annotations[0].y = 1;
      annotations[1].x = 0.5;
      annotations[1].y = 0.42;
      annotations.forEach(note => { note.font.size = 14; });
      return Plotly.relayout(plot, {
        width,
        height: 900,
        title: {text: 'Energy and angular-momentum drift<br>Exact all-pairs potential',
          x: 0.5, xanchor: 'center', font: {size: 16}},
        margin: {l: 65, r: 25, t: 110, b: 55},
        annotations,
        'xaxis.domain': [0, 1],
        'xaxis2.domain': [0, 1],
        'yaxis.domain': [0.6, 1],
        'yaxis2.domain': [0, 0.4]
      });
    }
    let pending = Promise.resolve();
    function queue() {
      pending = pending.then(adapt);
      window.demoLayoutReady = pending;
      return pending;
    }
    window.addEventListener('resize', queue);
    return queue();
  });
})();
