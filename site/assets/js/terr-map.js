/* Виджет интерактивной карты на странице территории (этап 3).
   Статичная SVG-миникарта остаётся по умолчанию; по кнопке подгружаются MapLibre и тайлы,
   территория подсвечивается по коду INE в слое terr. */
(function () {
  'use strict';
  var box = document.querySelector('[data-terr-map]');
  if (!box) return;
  var btn = box.querySelector('.tm-open');
  var root = new URL(box.getAttribute('data-root'), location.href).href;
  function js(src) {
    return new Promise(function (ok, fail) {
      var s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = fail; document.head.appendChild(s);
    });
  }
  btn.addEventListener('click', function () {
    btn.disabled = true;
    var css = document.createElement('link'); css.rel = 'stylesheet'; css.href = root + 'assets/vendor/maplibre-gl.css'; document.head.appendChild(css);
    js(root + 'assets/vendor/maplibre-gl.js').then(function () { return js(root + 'assets/vendor/pmtiles.js'); })
      .then(function () { return js(root + 'assets/js/map-core.js'); })
      .then(function () {
        var holder = box.querySelector('.tm-holder');
        holder.innerHTML = '';
        holder.classList.add('on');
        var bb = JSON.parse(box.getAttribute('data-bbox'));
        var map = PYMap.create(holder, { base: root, lang: document.documentElement.lang, bbox: bb, padding: 20, cooperative: true, maxFitZoom: 17 });
        var gj = box.querySelector('script[type="application/geo+json"]');
        map.on('load', function () {
          if (box.getAttribute('data-code')) PYMap.highlight(map, box.getAttribute('data-code'));
          if (gj) {   // улица (линия) или объект (точка) — этап 4
            map.addSource('feat', { type: 'geojson', data: JSON.parse(gj.textContent) });
            map.addLayer({ id: 'feat-line-case', type: 'line', source: 'feat', filter: ['!=', ['geometry-type'], 'Point'],
              layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': '#fff', 'line-width': 9 } });
            map.addLayer({ id: 'feat-line', type: 'line', source: 'feat', filter: ['!=', ['geometry-type'], 'Point'],
              layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': '#3B3FA6', 'line-width': 5 } });
            map.addLayer({ id: 'feat-pt', type: 'circle', source: 'feat', filter: ['==', ['geometry-type'], 'Point'],
              paint: { 'circle-radius': 9, 'circle-color': '#3B3FA6', 'circle-stroke-color': '#fff', 'circle-stroke-width': 3 } });
          }
        });
        btn.hidden = true;
      })
      .catch(function () { btn.disabled = false; });
  });
})();
