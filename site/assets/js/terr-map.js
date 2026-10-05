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
        var map = PYMap.create(holder, { base: root, lang: document.documentElement.lang, bbox: bb, padding: 20, cooperative: true });
        map.on('load', function () { PYMap.highlight(map, box.getAttribute('data-code')); });
        btn.hidden = true;
      })
      .catch(function () { btn.disabled = false; });
  });
})();
