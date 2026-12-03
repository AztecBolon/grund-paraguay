/* Paraguay Map — ядро карты (этап 3): стиль, слои, подписи источников.
   Используется полной картой (karta.js) и виджетом на страницах территорий.
   Данные: тайлы site/tiles/paraguay.pmtiles (OSM — ODbL; INE — Decreto 4064/2015; Overture — CDLA-Permissive-2.0).
   Требует maplibre-gl.js и pmtiles.js. */
(function () {
  'use strict';

  var RUBRICS = {
    escuelas:      { color: '#2F6BD8', ru: 'Учёба',          es: 'Educación' },
    salud:         { color: '#D64545', ru: 'Медицина',       es: 'Salud' },
    farmacias:     { color: '#21966A', ru: 'Аптеки',         es: 'Farmacias' },
    bancos:        { color: '#B07A12', ru: 'Банки',          es: 'Bancos' },
    supermercados: { color: '#8A4FC4', ru: 'Магазины',       es: 'Supermercados' },
    gastronomia:   { color: '#E0772B', ru: 'Еда',            es: 'Gastronomía' },
    policia:       { color: '#1F3A93', ru: 'Полиция',        es: 'Policía' },
    gobierno:      { color: '#3B3FA6', ru: 'Госорганы',      es: 'Gobierno' },
    transporte:    { color: '#0E8A9A', ru: 'Транспорт',      es: 'Transporte' },
    alojamiento:   { color: '#C2417A', ru: 'Гостиницы',      es: 'Alojamiento' },
    combustible:   { color: '#5B6B2E', ru: 'АЗС',            es: 'Combustible' },
    iglesias:      { color: '#7B5E3B', ru: 'Храмы',          es: 'Iglesias' },
    compras:       { color: '#B4541F', ru: 'Торговые центры', es: 'Centros comerciales' },
    parques:       { color: '#3E8E3A', ru: 'Парки',          es: 'Plazas y parques' },
    escribanias:   { color: '#6B4FA0', ru: 'Нотариусы',      es: 'Escribanías' },
    other:         { color: '#7A7F8C', ru: 'Другое',         es: 'Otros' }
  };

  // Раздел «Транспорт» (21.10.2026): отдельный слой «tr» из site/search/transporte.geojson (OSM + посты DNM),
  // виден с малых зумов (свойство mz). Значок — квадрат цвета вида с белой пиктограммой (пути — как ICONS в build.py).
  var TRANSPORT = {
    aeropuerto: { color: '#2B59C3', ru: 'Аэропорт', es: 'Aeropuerto',
      d: 'M10.5 13.5 4 16v-2l6.5-4.5V5a1.5 1.5 0 0 1 3 0v4.5L20 14v2l-6.5-2.5V18l2 1.5V21L12 20l-3.5 1v-1.5l2-1.5z' },
    frontera:   { color: '#B23A48', ru: 'Пограничный контроль', es: 'Control migratorio',
      d: 'M12 3v18M4 8h5M15 8h5M4 16h5M15 16h5M7 5 4 8l3 3M17 13l3 3-3 3' },
    terminal:   { color: '#0E8A9A', ru: 'Автовокзал', es: 'Terminal de ómnibus',
      d: 'M7.5 3.5h9a2.5 2.5 0 0 1 2.5 2.5v9a2.5 2.5 0 0 1-2.5 2.5h-9A2.5 2.5 0 0 1 5 15V6a2.5 2.5 0 0 1 2.5-2.5zM5 11h14M8 20v-2.5M16 20v-2.5' },
    balsa:      { color: '#1C7C9C', ru: 'Паромная переправа', es: 'Balsa',
      d: 'M3 18c1.5 1 3 1 4.5 0s3-1 4.5 0 3 1 4.5 0 3-1 4.5 0M5 15 4 11h16l-1 4M8 11V7h8v4M12 7V4' },
    tren:       { color: '#7B5E3B', ru: 'ЖД-станция', es: 'Estación de tren',
      d: 'M9 3.5h6a3 3 0 0 1 3 3v7a3 3 0 0 1-3 3H9a3 3 0 0 1-3-3v-7a3 3 0 0 1 3-3zM6 10.5h12M9 20l1.5-3.5M15 20l-1.5-3.5' }
  };
  var CLOSED = '#8A8F99';   // пост DNM «inhabilitado temporalmente»

  // Источник каждого слоя объектов — показывается в карточке объекта.
  var SOURCES = {
    poi_ine: { label: 'INE Paraguay', license: 'Decreto 4064/2015' },
    poi_osm: { label: '© OpenStreetMap contributors', license: 'ODbL 1.0' },
    poi_ov:  { label: 'Overture Maps Foundation', license: 'CDLA-Permissive-2.0' },
    calles_ine: { label: 'INE Paraguay — Vías 2022', license: 'Decreto 4064/2015' },
    calles_osm: { label: '© OpenStreetMap contributors', license: 'ODbL 1.0' },
    terr: { label: 'INE Paraguay — Cartografía 2022/2025', license: 'Decreto 4064/2015' },
    tr: { label: '© OpenStreetMap contributors · DNM (puestos de control)', license: 'ODbL 1.0' }
  };

  var ATTRIB = '<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a> · INE Paraguay · Overture Maps Foundation · Google Open Buildings';

  var protocolAdded = false;
  function addProtocol() {
    if (protocolAdded) return;
    var p = new pmtiles.Protocol();
    maplibregl.addProtocol('pmtiles', p.tile);
    protocolAdded = true;
  }

  function abs(base, rel) { return new URL(rel, base).href; }

  var F_REG = ['Noto Sans Regular'], F_MED = ['Noto Sans Medium'];

  function style(base, lang) {
    var nameExpr = ['coalesce', ['get', 'name'], ''];
    var roadColor = ['match', ['get', 'class'],
      'motorway', '#F6C980', 'trunk', '#F8D59A', 'primary', '#FBE3B4', 'secondary', '#FFF3D6', '#FFFFFF'];
    var roadW = function (k) {
      // ширина по классу и зуму
      return ['interpolate', ['exponential', 1.6], ['zoom'],
        6, ['match', ['get', 'class'], 'motorway', 1.2 * k, 'trunk', 1.1 * k, 'primary', 0.8 * k, 0.3 * k],
        12, ['match', ['get', 'class'], 'motorway', 4 * k, 'trunk', 3.6 * k, 'primary', 3.2 * k, 'secondary', 2.6 * k, 'tertiary', 2.2 * k, 'minor', 1.4 * k, 'track', 0.9 * k, 0.8 * k],
        16, ['match', ['get', 'class'], 'motorway', 16 * k, 'trunk', 14 * k, 'primary', 13 * k, 'secondary', 12 * k, 'tertiary', 11 * k, 'minor', 9 * k, 'service', 5 * k, 'track', 3 * k, 2 * k],
        19, ['match', ['get', 'class'], 'motorway', 40 * k, 'trunk', 36 * k, 'primary', 34 * k, 'secondary', 30 * k, 'tertiary', 28 * k, 'minor', 24 * k, 'service', 12 * k, 6 * k]];
    };
    var poiLayer = function (src) {
      return {
        id: src, type: 'symbol', source: 'py', 'source-layer': src, minzoom: 13,
        filter: ['any', ['!=', ['get', 'rubric'], 'other'], ['>=', ['zoom'], 16]],
        layout: {
          'icon-image': ['concat', 'r-', ['get', 'rubric']],
          'icon-size': ['interpolate', ['linear'], ['zoom'], 13, 0.55, 16, 0.8],
          'icon-allow-overlap': false, 'icon-padding': 1,
          'text-field': ['step', ['zoom'], '', 16, nameExpr],
          'text-font': F_REG, 'text-size': 11.5, 'text-offset': [0, 0.9], 'text-anchor': 'top',
          'text-max-width': 9, 'text-optional': true
        },
        paint: { 'text-color': '#3C4050', 'text-halo-color': '#fff', 'text-halo-width': 1.4 }
      };
    };
    var trLayer = function (id, filter, top) {
      return {
        id: id, type: 'symbol', source: 'tr', filter: filter,
        layout: {
          'icon-image': ['case', ['has', 'closed'], ['concat', 't-', ['get', 'kind'], '-off'], ['concat', 't-', ['get', 'kind']]],
          'icon-size': ['interpolate', ['linear'], ['zoom'], 4, ['match', ['get', 'cls'], ['codigo', 'otros'], 0.5, 0.65], 12, ['match', ['get', 'cls'], ['codigo', 'otros'], 0.75, 0.9]],
          'icon-allow-overlap': top, 'icon-padding': 2,
          'symbol-sort-key': ['get', 'mz'],
          // подписи: главные объекты — с зума 9, остальные — с 12
          'text-field': ['step', ['zoom'], '', 9, ['case', ['<=', ['get', 'mz'], 6], nameExpr, ''], 12, nameExpr],
          'text-font': F_MED, 'text-size': 11.5, 'text-offset': [0, 1.1], 'text-anchor': 'top', 'text-max-width': 10, 'text-optional': true
        },
        paint: { 'text-color': ['case', ['has', 'closed'], '#6D7280', ['match', ['get', 'kind'], 'aeropuerto', '#2B59C3', 'frontera', '#8E2A37', '#11606F']],
          'text-halo-color': '#fff', 'text-halo-width': 1.5 }
      };
    };
    return {
      version: 8,
      name: 'Paraguay Map',
      glyphs: abs(base, 'assets/glyphs/') + '{fontstack}/{range}.pbf',
      sources: {
        py: { type: 'vector', url: 'pmtiles://' + abs(base, 'tiles/paraguay.pmtiles'), attribution: ATTRIB },
        tr: { type: 'geojson', data: abs(base, 'search/transporte.geojson') },
        sel: { type: 'geojson', data: { type: 'FeatureCollection', features: [] } },
        route: { type: 'geojson', data: { type: 'FeatureCollection', features: [] } }
      },
      layers: [
        { id: 'bg', type: 'background', paint: { 'background-color': '#F3F2EE' } },
        { id: 'landuse', type: 'fill', source: 'py', 'source-layer': 'landuse',
          paint: { 'fill-color': ['match', ['get', 'class'], 'park', '#D7EAC8', 'wood', '#CFE4C0', 'wetland', '#D6E8E2', 'grass', '#E4EED6',
            'residential', '#ECEAE4', 'industrial', '#EAE5EE', 'cemetery', '#DCE8D4', 'pitch', '#CFE8C6', 'institution', '#F1E9E6', 'airport', '#E7E6EE', '#EEEDE8'] } },
        { id: 'water', type: 'fill', source: 'py', 'source-layer': 'water', paint: { 'fill-color': '#B9D7F0' } },
        { id: 'waterway', type: 'line', source: 'py', 'source-layer': 'waterway',
          paint: { 'line-color': '#B9D7F0', 'line-width': ['interpolate', ['linear'], ['zoom'], 6, ['match', ['get', 'class'], 'river', 1, 0.3], 14, ['match', ['get', 'class'], 'river', 4, 1.5]] } },
        { id: 'terr-hl', type: 'fill', source: 'py', 'source-layer': 'terr', filter: ['==', ['get', 'code'], '__none__'],
          paint: { 'fill-color': '#3B3FA6', 'fill-opacity': 0.07 } },
        { id: 'buildings', type: 'fill', source: 'py', 'source-layer': 'buildings', minzoom: 14,
          paint: { 'fill-color': '#E3E0D9', 'fill-outline-color': '#D6D2CA' } },
        // Google Open Buildings — только там, где нет зданий OSM (Энкарнасьон и Большой Асунсьон)
        { id: 'buildings-ob', type: 'fill', source: 'py', 'source-layer': 'buildings_ob', minzoom: 14,
          paint: { 'fill-color': '#E6E3DD', 'fill-outline-color': '#D9D5CE' } },
        { id: 'admin-bar', type: 'line', source: 'py', 'source-layer': 'admin', minzoom: 12, filter: ['==', ['get', 'level'], 'barrio_localidad'],
          paint: { 'line-color': '#B9BBDB', 'line-width': 0.8, 'line-dasharray': [3, 2] } },
        { id: 'road-case', type: 'line', source: 'py', 'source-layer': 'roads', minzoom: 11,
          filter: ['match', ['get', 'class'], ['path', 'track'], false, true],
          layout: { 'line-cap': 'round', 'line-join': 'round' },
          paint: { 'line-color': '#D7D4CC', 'line-gap-width': roadW(1), 'line-width': ['interpolate', ['linear'], ['zoom'], 11, 0.5, 16, 1.2] } },
        { id: 'road-path', type: 'line', source: 'py', 'source-layer': 'roads', minzoom: 14,
          filter: ['match', ['get', 'class'], ['path', 'track'], true, false],
          paint: { 'line-color': '#B8B3A8', 'line-width': 1, 'line-dasharray': [2, 1.5] } },
        { id: 'road', type: 'line', source: 'py', 'source-layer': 'roads',
          filter: ['match', ['get', 'class'], ['path', 'track'], false, true],
          layout: { 'line-cap': 'round', 'line-join': 'round' },
          paint: { 'line-color': roadColor, 'line-width': roadW(1) } },
        { id: 'rail', type: 'line', source: 'py', 'source-layer': 'rail',
          paint: { 'line-color': '#B5B1AA', 'line-width': 1.2, 'line-dasharray': [4, 3] } },
        { id: 'admin-dis', type: 'line', source: 'py', 'source-layer': 'admin', minzoom: 7, filter: ['==', ['get', 'level'], 'distrito'],
          paint: { 'line-color': '#9C9FCF', 'line-width': ['interpolate', ['linear'], ['zoom'], 7, 0.6, 14, 1.4], 'line-dasharray': [4, 2] } },
        { id: 'admin-dep', type: 'line', source: 'py', 'source-layer': 'admin', filter: ['==', ['get', 'level'], 'departamento'],
          paint: { 'line-color': '#7E81BE', 'line-width': ['interpolate', ['linear'], ['zoom'], 4, 0.8, 12, 2] } },
        { id: 'terr-hl-line', type: 'line', source: 'py', 'source-layer': 'terr', filter: ['==', ['get', 'code'], '__none__'],
          paint: { 'line-color': '#3B3FA6', 'line-width': 2.4 } },
        { id: 'route-case', type: 'line', source: 'route', filter: ['==', ['geometry-type'], 'LineString'], layout: { 'line-cap': 'round', 'line-join': 'round' },
          paint: { 'line-color': '#fff', 'line-width': 9 } },
        { id: 'route', type: 'line', source: 'route', filter: ['==', ['geometry-type'], 'LineString'], layout: { 'line-cap': 'round', 'line-join': 'round' },
          paint: { 'line-color': '#3B3FA6', 'line-width': 5 } },
        { id: 'route-pt', type: 'circle', source: 'route', filter: ['==', ['geometry-type'], 'Point'],
          paint: { 'circle-radius': 7, 'circle-color': ['match', ['get', 'end'], 'from', '#fff', '#3B3FA6'],
            'circle-stroke-color': '#3B3FA6', 'circle-stroke-width': 3 } },
        { id: 'water-label', type: 'symbol', source: 'py', 'source-layer': 'waterway', minzoom: 12, filter: ['has', 'name'],
          layout: { 'symbol-placement': 'line', 'text-field': nameExpr, 'text-font': F_REG, 'text-size': 11, 'text-letter-spacing': 0.05 },
          paint: { 'text-color': '#4C7BA8', 'text-halo-color': '#fff', 'text-halo-width': 1 } },
        { id: 'road-label', type: 'symbol', source: 'py', 'source-layer': 'roads', minzoom: 13, filter: ['has', 'name'],
          layout: { 'symbol-placement': 'line', 'text-field': nameExpr, 'text-font': F_REG,
            'text-size': ['interpolate', ['linear'], ['zoom'], 13, 10, 17, 13], 'symbol-spacing': 300 },
          paint: { 'text-color': '#4A4E5C', 'text-halo-color': '#fff', 'text-halo-width': 1.5 } },
        { id: 'dis-label', type: 'symbol', source: 'py', 'source-layer': 'terr_label', minzoom: 8, maxzoom: 11, filter: ['==', ['get', 'level'], 'distrito'],
          layout: { 'text-field': nameExpr, 'text-font': F_REG, 'text-size': 11, 'text-max-width': 7, 'symbol-sort-key': 10 },
          paint: { 'text-color': '#7E81BE', 'text-halo-color': '#fff', 'text-halo-width': 1.2 } },
        { id: 'dep-label', type: 'symbol', source: 'py', 'source-layer': 'terr_label', maxzoom: 7, filter: ['==', ['get', 'level'], 'departamento'],
          layout: { 'text-field': nameExpr, 'text-font': F_MED, 'text-size': 11, 'text-transform': 'uppercase', 'text-letter-spacing': 0.06, 'text-max-width': 7 },
          paint: { 'text-color': '#6D70A8', 'text-halo-color': '#fff', 'text-halo-width': 1.2 } },
        poiLayer('poi_ov'), poiLayer('poi_osm'), poiLayer('poi_ine'),
        trLayer('tr', ['all', ['>', ['get', 'mz'], 5], ['>=', ['zoom'], ['get', 'mz']]], false),
        // главные (mz ≤ 5: международные аэропорты, работающие погранпереходы) — видны всегда; слой ниже подписей городов,
        // поэтому подпись города остаётся читаемой поверх значка
        trLayer('tr-top', ['<=', ['get', 'mz'], 5], true),
        { id: 'places', type: 'symbol', source: 'py', 'source-layer': 'places',
          layout: { 'text-field': nameExpr, 'text-font': ['match', ['get', 'class'], ['city', 'town'], ['literal', F_MED], ['literal', F_REG]],
            'text-size': ['match', ['get', 'class'], 'city', 16, 'town', 14, 'village', 12.5, 11.5],
            'symbol-sort-key': ['match', ['get', 'class'], 'city', 0, 'town', 1, 'village', 2, 3],
            'text-transform': ['match', ['get', 'class'], ['suburb', 'neighbourhood'], 'uppercase', 'none'],
            'text-letter-spacing': ['match', ['get', 'class'], ['suburb', 'neighbourhood'], 0.08, 0], 'text-max-width': 8 },
          paint: { 'text-color': ['match', ['get', 'class'], ['suburb', 'neighbourhood'], '#6D7280', '#171923'],
            'text-halo-color': '#fff', 'text-halo-width': 1.6 } },
        { id: 'sel-pt', type: 'circle', source: 'sel', filter: ['==', ['geometry-type'], 'Point'],
          paint: { 'circle-radius': 9, 'circle-color': ['coalesce', ['get', 'color'], '#3B3FA6'], 'circle-stroke-color': '#fff', 'circle-stroke-width': 3 } }
      ]
    };
  }

  // Значки рубрик — кружок с белой обводкой, рисуются на canvas (без внешних спрайтов).
  function addIcons(map) {
    Object.keys(RUBRICS).forEach(function (r) {
      var s = 2, d = 22 * s, c = document.createElement('canvas');
      c.width = c.height = d;
      var x = c.getContext('2d');
      x.beginPath(); x.arc(d / 2, d / 2, d / 2 - 1.5 * s, 0, Math.PI * 2);
      x.fillStyle = RUBRICS[r].color; x.fill();
      x.lineWidth = 2.5 * s; x.strokeStyle = '#fff'; x.stroke();
      x.beginPath(); x.arc(d / 2, d / 2, 2.6 * s, 0, Math.PI * 2); x.fillStyle = '#fff'; x.fill();
      map.addImage('r-' + r, x.getImageData(0, 0, d, d), { pixelRatio: s });
    });
    // транспорт: скруглённый квадрат 26px с пиктограммой; «-off» — серый для закрытых постов DNM
    Object.keys(TRANSPORT).forEach(function (k) {
      [['', TRANSPORT[k].color], ['-off', CLOSED]].forEach(function (v) {
        var s = 2, d = 26 * s, c = document.createElement('canvas');
        c.width = c.height = d;
        var x = c.getContext('2d'), r = 6 * s, m = 1.5 * s;
        x.beginPath();
        x.moveTo(m + r, m); x.arcTo(d - m, m, d - m, d - m, r); x.arcTo(d - m, d - m, m, d - m, r);
        x.arcTo(m, d - m, m, m, r); x.arcTo(m, m, d - m, m, r); x.closePath();
        x.fillStyle = v[1]; x.fill(); x.lineWidth = 2 * s; x.strokeStyle = '#fff'; x.stroke();
        x.save(); x.translate(4 * s, 4 * s); x.scale(0.75 * s, 0.75 * s);
        x.lineWidth = 2.2; x.lineCap = 'round'; x.lineJoin = 'round'; x.strokeStyle = '#fff';
        x.stroke(new Path2D(TRANSPORT[k].d)); x.restore();
        map.addImage('t-' + k + v[0], x.getImageData(0, 0, d, d), { pixelRatio: s });
      });
    });
  }

  function create(container, opts) {
    addProtocol();
    var map = new maplibregl.Map({
      container: container,
      style: style(opts.base, opts.lang),
      bounds: opts.bbox || [-62.65, -27.61, -54.25, -19.29],
      fitBoundsOptions: { padding: opts.padding || 24, maxZoom: opts.maxFitZoom || 22 },
      maxBounds: [-66, -30, -51, -16],
      hash: opts.hash || false,
      attributionControl: false,
      cooperativeGestures: !!opts.cooperative,
      locale: opts.lang === 'ru' ? {
        'NavigationControl.ZoomIn': 'Приблизить', 'NavigationControl.ZoomOut': 'Отдалить',
        'NavigationControl.ResetBearing': 'Север вверху', 'GeolocateControl.FindMyLocation': 'Где я',
        'CooperativeGesturesHandler.WindowsHelpText': 'Ctrl + колесо — масштаб карты',
        'CooperativeGesturesHandler.MacHelpText': '⌘ + колесо — масштаб карты',
        'CooperativeGesturesHandler.MobileHelpText': 'Двигайте карту двумя пальцами'
      } : {
        'NavigationControl.ZoomIn': 'Acercar', 'NavigationControl.ZoomOut': 'Alejar',
        'NavigationControl.ResetBearing': 'Norte arriba', 'GeolocateControl.FindMyLocation': 'Mi ubicación',
        'CooperativeGesturesHandler.WindowsHelpText': 'Ctrl + rueda para hacer zoom',
        'CooperativeGesturesHandler.MacHelpText': '⌘ + rueda para hacer zoom',
        'CooperativeGesturesHandler.MobileHelpText': 'Usá dos dedos para mover el mapa'
      }
    });
    map.addControl(new maplibregl.AttributionControl({ compact: true, customAttribution: '' }), 'bottom-right');
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), opts.navPosition || 'top-right');
    map.on('styleimagemissing', function () {});
    map.once('style.load', function () { addIcons(map); });
    return map;
  }

  function highlight(map, code) {
    var f = ['==', ['get', 'code'], code || '__none__'];
    map.setFilter('terr-hl', f);
    map.setFilter('terr-hl-line', f);
  }

  window.PYMap = { RUBRICS: RUBRICS, TRANSPORT: TRANSPORT, CLOSED: CLOSED, SOURCES: SOURCES, ATTRIB: ATTRIB, create: create, highlight: highlight, style: style };
})();
