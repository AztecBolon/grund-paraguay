/* Paraguay Map — полная карта: поиск, рубрики, карточки, маршруты (этап 3).
   Поисковые индексы — site/search/*.json, раздельно по источникам; объединение — здесь, в браузере:
   улицы INE+OSM — по дистрикту и нормализованному названию; объекты трёх источников — ≤150 м и похожее название.
   Маршруты — собственный сервер Valhalla (window.PYMAP_CONFIG.valhalla); без него кнопки маршрута скрыты. */
(function () {
  'use strict';
  var app = document.getElementById('mapapp');
  if (!app) return;
  var LANG = app.getAttribute('data-lang') || 'es';
  var BASE = new URL(app.getAttribute('data-root'), location.href).href;
  var CFG = window.PYMAP_CONFIG || {};
  var ROUTER = (CFG.valhalla || '').replace(/\/$/, '');
  var R = PYMap.RUBRICS, S = PYMap.SOURCES, TR = PYMap.TRANSPORT;

  var T = {
    ru: {
      hint: 'Ищите территорию, улицу, перекрёсток («Estigarribia y 25 de Mayo») или объект. Город уточняется через запятую: «Costanera, Encarnación».',
      loading: 'Загружаю индексы…', none: 'Ничего не найдено. Попробуйте другое написание или уберите фильтр видимой области.',
      g_terr: 'Территории', g_cross: 'Перекрёстки', g_street: 'Улицы', g_obj: 'Объекты',
      k: { dep: 'Департамент', cap: 'Столица', dis: 'Дистрикт', bar: 'Барио', loc: 'Локалидад', ind: 'Индейская община' },
      street: 'Улица', cross: 'Перекрёсток', src: 'Источник', lic: 'лицензия',
      back: '← К результатам', page: 'Страница территории →', osm: 'Открыть в OpenStreetMap →',
      zoomin: 'Приблизьте карту, чтобы увидеть объекты этой рубрики.', inview: 'в видимой области', all: 'Все',
      nothing_here: 'В видимой области объектов этой рубрики нет.',
      from: 'Отсюда', to: 'Сюда', route: 'Маршрут', r_from: 'Откуда', r_to: 'Куда',
      r_pick: 'выберите в поиске или кликните по карте', r_car: 'На машине', r_foot: 'Пешком', r_clear: 'Сбросить',
      r_err: 'Маршрут не построен', r_wait: 'Строю маршрут…', m: 'м', km: 'км', min: 'мин', h: 'ч',
      point: 'Точка на карте', pop: 'население', people: 'чел.', cap_note: 'Объекты из разных источников объединены, если они ближе 150 м и с похожим названием.',
      dup: 'источники', fuzzy: 'Точных совпадений нет — показаны похожие названия.',
      g_tr: 'Транспорт', tr_page: 'Страница объекта →', closed: 'временно закрыт (DNM)', lim: 'граница с',
      tr_words: { aeropuerto: 'аэропорт аэродром', frontera: 'граница погранпереход пограничный переход таможня', terminal: 'автовокзал терминал автобус', balsa: 'паром переправа', tren: 'поезд вокзал станция жд' }
    },
    es: {
      hint: 'Buscá un territorio, una calle, un cruce («Estigarribia y 25 de Mayo») o un lugar. Podés indicar la ciudad después de una coma: «Costanera, Encarnación».',
      loading: 'Cargando índices…', none: 'Sin resultados. Probá otra forma de escribir o quitá el filtro de área visible.',
      g_terr: 'Territorios', g_cross: 'Cruces', g_street: 'Calles', g_obj: 'Lugares',
      k: { dep: 'Departamento', cap: 'Capital', dis: 'Distrito', bar: 'Barrio', loc: 'Localidad', ind: 'Comunidad indígena' },
      street: 'Calle', cross: 'Cruce', src: 'Fuente', lic: 'licencia',
      back: '← Volver a resultados', page: 'Página del territorio →', osm: 'Ver en OpenStreetMap →',
      zoomin: 'Acercá el mapa para ver los lugares de esta categoría.', inview: 'en el área visible', all: 'Todos',
      nothing_here: 'No hay lugares de esta categoría en el área visible.',
      from: 'Desde aquí', to: 'Hasta aquí', route: 'Ruta', r_from: 'Desde', r_to: 'Hasta',
      r_pick: 'elegí en la búsqueda o hacé clic en el mapa', r_car: 'En auto', r_foot: 'A pie', r_clear: 'Borrar',
      r_err: 'No se pudo calcular la ruta', r_wait: 'Calculando ruta…', m: 'm', km: 'km', min: 'min', h: 'h',
      point: 'Punto en el mapa', pop: 'población', people: 'hab.', cap_note: 'Los lugares de distintas fuentes se unen si están a menos de 150 m y tienen nombre parecido.',
      dup: 'fuentes', fuzzy: 'Sin coincidencias exactas: se muestran nombres parecidos.',
      g_tr: 'Transporte', tr_page: 'Página del lugar →', closed: 'inhabilitado temporalmente (DNM)', lim: 'limítrofe con',
      tr_words: { aeropuerto: 'aeropuerto aerodromo', frontera: 'frontera paso fronterizo puesto control migratorio migraciones aduana', terminal: 'terminal omnibus buses', balsa: 'balsa ferry puerto', tren: 'tren estacion ferrocarril' }
    }
  }[LANG];

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function $(id) { return document.getElementById(id); }
  var qEl = $('mp-q'), bodyEl = $('mp-body'), inviewEl = $('mp-inview'), chipsEl = $('mp-chips');

  // ---------------------------------------------------------------- карта
  var map = PYMap.create('mp-map', { base: BASE, lang: LANG, hash: 'map', padding: 40 });
  map.addControl(new maplibregl.GeolocateControl({ positionOptions: { enableHighAccuracy: true } }), 'top-right');
  map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-left');

  // ---------------------------------------------------------------- нормализация
  var AB = { avda: 'avenida', av: 'avenida', avd: 'avenida', avenida: 'avenida', mcal: 'mariscal', gral: 'general', tte: 'teniente',
    cnel: 'coronel', pdte: 'presidente', pte: 'presidente', dr: 'doctor', dra: 'doctora', sta: 'santa', sto: 'santo', ing: 'ingeniero',
    cap: 'capitan', cptan: 'capitan', sgto: 'sargento', mons: 'monsenor', pje: 'pasaje', prof: 'profesor', gob: 'gobernador',
    cdte: 'comandante', tcnel: 'teniente coronel', sn: 'san', nra: 'nuestra', sra: 'senora', esc: 'escuela', col: 'colegio' };
  var HAS = Object.prototype.hasOwnProperty;
  var GENERIC = { avenida: 1, pasaje: 1, ruta: 1, nacional: 1, camino: 1 };
  var STOP = { de: 1, del: 1, la: 1, las: 1, los: 1, el: 1, calle: 1 };
  function norm(s) {
    return String(s || '').toLowerCase().replace(/ё/g, 'е').replace(/й/g, 'и').normalize('NFD').replace(/[̀-ͯ]/g, '')
      .replace(/[^a-z0-9а-я]+/g, ' ').trim();
  }
  function toks(s) {
    var out = [];
    norm(s).split(' ').forEach(function (t) {
      if (!t) return;
      (HAS.call(AB, t) ? AB[t] : t).split(' ').forEach(function (x) { if (!HAS.call(STOP, x)) out.push(x); });
    });
    return out;
  }
  // Нечёткий режим (включается, только если точный поиск ничего не дал): опечатка в 1 букву
  // для слов от 4 букв и в 2 буквы — от 8 букв; сравнивается со словом или его началом той же длины.
  var FZ = false;
  function lev(a, b, k) {
    if (Math.abs(a.length - b.length) > k) return k + 1;
    var prev = [], cur, i, j;
    for (j = 0; j <= b.length; j++) prev[j] = j;
    for (i = 1; i <= a.length; i++) {
      cur = [i]; var best = i;
      for (j = 1; j <= b.length; j++) {
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (cur[j] < best) best = cur[j];
      }
      if (best > k) return k + 1;
      prev = cur;
    }
    return prev[b.length];
  }
  function fuzzy(q, w) {
    if (q.length < 4 || /\d/.test(q)) return false;
    var k = q.length >= 8 ? 2 : 1;
    return lev(q, w, k) <= k || (w.length > q.length && lev(q, w.slice(0, q.length), k) <= k);
  }
  // q — токены запроса; e — токены названия. 0 — не подходит.
  function score(q, e) {
    if (!q.length || !e || !e.length) return 0;
    var used = 0;
    for (var i = 0; i < q.length; i++) {
      var ok = false;
      for (var j = 0; j < e.length; j++) {
        var w = e[j];
        if (w === q[i] || (w.indexOf(q[i]) === 0 && !/^\d+$/.test(q[i])) || (FZ && fuzzy(q[i], w))) { ok = true; used++; break; }
      }
      if (!ok) return 0;
    }
    var exact = q.join(' ') === e.join(' ');
    if (exact) return 100;
    // «avenida», «ruta», коды дорог («d025», «py03») не считаются при оценке полноты совпадения
    var core = e.filter(function (w) { return !HAS.call(GENERIC, w) && !/^(?:py|d)\d+$/.test(w); });
    if (!core.length) core = e;
    return 60 + 30 * Math.min(1, q.length / core.length) + (core[0].indexOf(q[0]) === 0 ? 5 : 0);
  }
  function similar(a, b) {
    var A = Object.create(null), n = 0, inter = 0;
    a.forEach(function (t) { A[t] = 1; });
    var B = Object.create(null);
    b.forEach(function (t) { B[t] = 1; });
    Object.keys(A).forEach(function (t) { n++; if (B[t]) inter++; });
    var nb = Object.keys(B).length;
    if (!n || !nb) return false;
    var na = norm(a.join(' ')), nbb = norm(b.join(' '));
    return inter / (n + nb - inter) >= 0.5 || na.indexOf(nbb) >= 0 || nbb.indexOf(na) >= 0;
  }
  function dist(lon1, lat1, lon2, lat2) {
    var k = Math.PI / 180, x = (lon2 - lon1) * k * Math.cos((lat1 + lat2) / 2 * k), y = (lat2 - lat1) * k;
    return Math.sqrt(x * x + y * y) * 6371000;
  }

  // ---------------------------------------------------------------- индексы
  var IDX = {};
  function load(name, prep) {
    if (!IDX[name]) {
      IDX[name] = fetch(BASE + 'search/' + name).then(function (r) { return r.json(); }).then(function (d) {
        var f = d.fields;
        d.items = d.rows.map(function (row) {
          var o = {};
          for (var i = 0; i < f.length; i++) o[f[i]] = row[i];
          if (prep) prep(o);
          return o;
        });
        delete d.rows;
        return d;
      });
    }
    return IDX[name];
  }
  var prepName = function (o) { o.t = toks(o.name); };
  var prepTerr = function (o) { o.t = toks(o.name); if (o.name_ru) o.t2 = toks(o.name_ru); };
  var prepCross = function (o) { o.ta = toks(o.a); o.tb = toks(o.b); };
  function base() { return Promise.all([load('territorios.json', prepTerr), load('calles_ine.json', prepName), load('calles_osm.json', prepName)]); }
  function objs() { return Promise.all([load('obj_ine.json', prepName), load('obj_osm.json', prepName), load('obj_ov.json', prepName)]); }
  var SRC_OBJ = ['poi_ine', 'poi_osm', 'poi_ov'];
  // транспорт (раздел «Транспорт»): тот же файл, что у слоя «tr»; в токены — название, коды, дистрикт и слова вида на обоих языках
  var trP = null;
  function trIdx() {
    if (!trP) trP = fetch(BASE + 'search/transporte.geojson').then(function (r) { return r.json(); }).then(function (g) {
      return g.features.map(function (f) {
        var p = f.properties;
        return { p: p, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1], tn: toks(p.name),
          t: toks(p.name + ' ' + (p.alt || '') + ' ' + T.tr_words[p.kind] + ' ' + TR[p.kind].es) };
      });
    }, function () { return []; });
    return trP;
  }
  function trItem(o) {
    var p = o.p;
    return { type: 'tr', title: p.name, kind: p.kind, closed: !!p.closed, lon: o.lon, lat: o.lat, src: ['tr'], p: p,
      sub: TR[p.kind][LANG] + (p.closed ? ' · ' + T.closed : '') + (p.lim ? ' · ' + T.lim + ' ' + p.lim : '') };
  }

  // ---------------------------------------------------------------- поиск
  var SEP = /\s+(?:y|e|и|esq\.?|esquina|casi|c\/)\s+|\s*[&\/]\s*/i;
  var seq = 0;

  function inView(lon, lat, bb) {
    if (!inviewEl.checked) return true;
    var b = map.getBounds();
    if (bb) return !(bb[2] < b.getWest() || bb[0] > b.getEast() || bb[3] < b.getSouth() || bb[1] > b.getNorth());
    return b.contains([lon, lat]);
  }
  function inBox(lon, lat, bb) { return lon >= bb[0] && lon <= bb[2] && lat >= bb[1] && lat <= bb[3]; }
  function near(lon, lat) {
    if (map.getZoom() < 10) return 0;
    var c = map.getCenter(), d = dist(c.lng, c.lat, lon, lat);
    return d < 30000 ? 8 * (1 - d / 30000) : 0;
  }

  function findTerr(terr, q) {
    var out = [];
    terr.items.forEach(function (o) {
      var s = Math.max(score(q, o.t), o.t2 ? score(q, o.t2) : 0);
      if (!s) return;
      s += { cap: 9, dep: 8, dis: 6, bar: 1, loc: 0, ind: 0 }[o.kind] + Math.min(4, Math.log10((o.pop || 0) + 1));
      out.push({ s: s, o: o });
    });
    return out.sort(function (a, b) { return b.s - a.s; });
  }

  function context(terr, text) {
    var q = toks(text);
    if (!q.length) return null;
    var best = findTerr(terr, q).filter(function (x) { return x.s >= 70; })[0];
    if (!best) return null;
    var o = best.o;
    return { o: o, bbox: o.bbox, dcode: (o.kind === 'dis' || o.kind === 'cap') ? o.code : (o.kind === 'dep' ? null : o.code.slice(0, 4)), dep: o.kind === 'dep' ? o.code : null };
  }
  function ctxOk(ctx, lon, lat, dcode) {
    if (!ctx) return true;
    if (dcode && ctx.dcode && (ctx.o.kind === 'dis' || ctx.o.kind === 'cap')) return dcode === ctx.dcode;
    if (dcode && ctx.dep) return dcode.slice(0, 2) === ctx.dep;
    return inBox(lon, lat, ctx.bbox);
  }

  function search(text) {
    var my = ++seq;
    text = text.trim();
    if (text.length < 2) { renderHint(); return Promise.resolve(); }
    var main = text, ctxText = '';
    var ci = text.lastIndexOf(',');
    if (ci > 0) { main = text.slice(0, ci).trim(); ctxText = text.slice(ci + 1).trim(); }
    if (!IDX['obj_ov.json']) bodyEl.innerHTML = '<p class="mp-note">' + T.loading + '</p>';
    return Promise.all([base(), objs(), trIdx()]).then(function (all) {
      if (my !== seq) return;
      var terr = all[0][0], cin = all[0][1], cosm = all[0][2], ob = all[1], tr = all[2];
      var parts = main.split(SEP).filter(function (x) { return x.trim(); });
      var res = collect(terr, cin, cosm, ob, tr, main, ctxText);
      if (!res.terr.length && !res.street.length && !res.obj.length && !res.tr.length && parts.length !== 2) {
        FZ = true;
        try { res = collect(terr, cin, cosm, ob, tr, main, ctxText); } finally { FZ = false; }
        res.fuzzy = true;
      }
      var ctx = ctxText ? context(terr, ctxText) : null;
      var pc = parts.length === 2 ? crossings(parts, cin, ctx) : Promise.resolve([]);
      return pc.then(function (cr) {
        if (my !== seq) return;
        res.cross = cr;
        render(res);
      });
    });
  }

  function collect(terr, cin, cosm, ob, tr, main, ctxText) {
      var ctx = ctxText ? context(terr, ctxText) : null;
      var q = toks(main);
      var res = { terr: [], cross: [], street: [], obj: [], tr: [] };
      // транспорт: совпадение по названию весит больше, чем по словам вида («аэропорт», «паром»)
      tr.forEach(function (o) {
        var s = score(q, o.t);
        if (!s || (ctx && !inBox(o.lon, o.lat, ctx.bbox)) || !inView(o.lon, o.lat)) return;
        var it = trItem(o);
        it.s = s + (score(q, o.tn) ? 8 : 0) + (10 - o.p.mz) + near(o.lon, o.lat);
        res.tr.push(it);
      });
      // территории
      findTerr(terr, q).forEach(function (x) {
        var o = x.o;
        if (ctx && !(ctxOk(ctx, o.lon, o.lat) || o.parent && norm(o.parent).indexOf(norm(ctx.o.name)) >= 0)) return;
        if (!inView(o.lon, o.lat, o.bbox)) return;
        res.terr.push({ s: x.s + near(o.lon, o.lat), type: 'terr', o: o, title: o.name, alt: LANG === 'ru' ? o.name_ru : '', sub: T.k[o.kind] + (o.parent ? ' · ' + o.parent : ''),
          lon: o.lon, lat: o.lat, bbox: o.bbox, src: ['terr'] });
      });
      // улицы INE + OSM: объединение по дистрикту и названию
      var streets = {};
      [[cin, 'calles_ine'], [cosm, 'calles_osm']].forEach(function (p) {
        p[0].items.forEach(function (o) {
          var s = score(q, o.t);
          if (!s || !ctxOk(ctx, o.lon, o.lat, o.dcode) || !inView(o.lon, o.lat, o.bbox)) return;
          var key = o.dcode + '|' + o.t.join(' ');
          var e = streets[key];
          if (e) { if (e.src.indexOf(p[1]) < 0) e.src.push(p[1]); return; }
          streets[key] = { s: s + 5 + near(o.lon, o.lat), type: 'street', title: o.name, sub: T.street + ' · ' + o.district, lon: o.lon, lat: o.lat, bbox: o.bbox, src: [p[1]], dcode: o.dcode };
        });
      });
      res.street = Object.keys(streets).map(function (k) { return streets[k]; });
      // объекты трёх источников
      var cand = [];
      ob.forEach(function (d, i) {
        d.items.forEach(function (o) {
          var s = score(q, o.t);
          if (!s || (ctx && !inBox(o.lon, o.lat, ctx.bbox)) || !inView(o.lon, o.lat)) return;
          cand.push({ s: s + near(o.lon, o.lat), type: 'obj', o: o, title: o.name, rubric: o.rubric, lon: o.lon, lat: o.lat, src: [SRC_OBJ[i]], id: o.id, t: o.t });
        });
      });
      cand.sort(function (a, b) { return b.s - a.s || SRC_OBJ.indexOf(a.src[0]) - SRC_OBJ.indexOf(b.src[0]); });
      res.obj = dedup(cand.slice(0, 400));
      return res;
  }

  function dedup(list) {
    var kept = [];
    list.forEach(function (c) {
      for (var i = 0; i < kept.length; i++) {
        var k = kept[i];
        if (dist(k.lon, k.lat, c.lon, c.lat) <= 150 && similar(k.t, c.t)) {
          if (k.src.indexOf(c.src[0]) < 0) { k.src.push(c.src[0]); (k.ids = k.ids || [k.id]).push(c.id); }
          return;
        }
      }
      kept.push(c);
    });
    return kept;
  }

  function crossings(parts, cin, ctx) {
    var qa = toks(parts[0]), qb = toks(parts[1]);
    if (!qa.length || !qb.length) return Promise.resolve([]);
    var da = {}, db = {}, pos = {};
    cin.items.forEach(function (o) {
      if (!ctxOk(ctx, o.lon, o.lat, o.dcode)) return;
      if (score(qa, o.t)) { da[o.dcode] = 1; pos[o.dcode] = o; }
      if (score(qb, o.t)) db[o.dcode] = 1;
    });
    var ds = Object.keys(da).filter(function (d) { return db[d]; });
    var c = map.getCenter();
    ds.sort(function (a, b) { return dist(c.lng, c.lat, pos[a].lon, pos[a].lat) - dist(c.lng, c.lat, pos[b].lon, pos[b].lat); });
    ds = ds.slice(0, 8);
    return Promise.all(ds.map(function (d) { return load('cruces/' + d + '.json', prepCross).then(function (f) { return [d, f]; }, function () { return [d, null]; }); }))
      .then(function (files) {
        var out = [];
        files.forEach(function (p) {
          if (!p[1]) return;
          var dname = pos[p[0]].district;
          p[1].items.forEach(function (o) {
            var s1 = Math.min(score(qa, o.ta), score(qb, o.tb)), s2 = Math.min(score(qa, o.tb), score(qb, o.ta));
            var s = Math.max(s1, s2);
            if (!s || !inView(o.lon, o.lat)) return;
            var a = s1 >= s2 ? o.a : o.b, b = s1 >= s2 ? o.b : o.a;
            out.push({ s: s + near(o.lon, o.lat), type: 'cross', title: a + ' y ' + b, sub: T.cross + ' · ' + dname, lon: o.lon, lat: o.lat, src: ['calles_ine'] });
          });
        });
        return out.sort(function (a, b) { return b.s - a.s; });
      });
  }

  // ---------------------------------------------------------------- вывод
  var lastResults = null;
  function ic(item) {
    var col = item.type === 'obj' ? R[item.rubric].color : (item.type === 'terr' ? '#3B3FA6' : '#6D7280');
    if (item.type === 'tr') col = item.closed ? PYMap.CLOSED : TR[item.kind].color;
    var glyph = item.type === 'tr' ? TR[item.kind].d : { terr: 'M4 6l5-2 6 2 5-2v14l-5 2-6-2-5 2z', street: 'M7 21L10 3M17 21L14 3M12 7v2M12 13v2', cross: 'M3 12h18M12 3v18', obj: 'M12 21s-6-5.5-6-10.5a6 6 0 0 1 12 0C18 15.5 12 21 12 21z' }[item.type];
    return '<span class="mp-ic" style="--c:' + col + '"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="' + glyph + '"/></svg></span>';
  }
  function srcLine(src) {
    return src.map(function (k) { return S[k].label; }).filter(function (v, i, a) { return a.indexOf(v) === i; }).join(' · ');
  }
  function rowHtml(item, i) {
    var sub = item.sub || (R[item.rubric][LANG] + ' · ' + srcLine(item.src));
    if (item.type === 'street' || item.type === 'terr') sub += ' · ' + item.src.map(function (k) { return k.indexOf('osm') >= 0 ? 'OSM' : 'INE'; }).join('+');
    return '<li><button type="button" class="mp-row" data-i="' + i + '">' + ic(item) + '<span><b>' + esc(item.title) + '</b>' +
      (item.alt ? ' <span class="mp-alt">' + esc(item.alt) + '</span>' : '') + '<small>' + esc(sub) + '</small></span></button></li>';
  }
  function render(res) {
    var groups = [['terr', T.g_terr, 6], ['tr', T.g_tr, 6], ['cross', T.g_cross, 5], ['street', T.g_street, 8], ['obj', T.g_obj, 12]];
    var flat = [], html = '';
    // группы по лучшему совпадению: точное название идёт первым
    groups.forEach(function (g) { res[g[0]].sort(function (a, b) { return b.s - a.s; }); });
    groups.sort(function (a, b) { return ((res[b[0]][0] || {}).s || 0) - ((res[a[0]][0] || {}).s || 0); });
    groups.forEach(function (g) {
      var list = res[g[0]].sort(function (a, b) { return b.s - a.s; }).slice(0, g[2]);
      if (!list.length) return;
      html += '<h3 class="mp-gh">' + g[1] + '</h3><ul class="mp-list">';
      list.forEach(function (it) { html += rowHtml(it, flat.length); flat.push(it); });
      html += '</ul>';
    });
    if (html && res.fuzzy) html = '<p class="mp-note">' + T.fuzzy + '</p>' + html;
    lastResults = { html: html, flat: flat };
    bodyEl.innerHTML = html || '<p class="mp-note">' + T.none + '</p>';
    app.classList.toggle('has-res', true);
    bind(flat);
  }
  function bind(flat) {
    bodyEl.querySelectorAll('.mp-row').forEach(function (b) {
      b.addEventListener('click', function () { select(flat[+b.getAttribute('data-i')], true); });
    });
  }
  function renderHint() {
    bodyEl.innerHTML = '<p class="mp-note">' + T.hint + '</p>';
    app.classList.remove('has-res');
  }

  function setSel(item) {
    var fs = [];
    if (item && item.type !== 'terr' && item.type !== 'street')
      fs.push({ type: 'Feature', geometry: { type: 'Point', coordinates: [item.lon, item.lat] },
        properties: { color: item.type === 'tr' ? TR[item.kind].color : (item.rubric ? R[item.rubric].color : '#3B3FA6') } });
    var s = map.getSource('sel');
    if (s) s.setData({ type: 'FeatureCollection', features: fs });
    PYMap.highlight(map, item && item.type === 'terr' ? item.o.code : null);
  }

  function select(item, fly) {
    setSel(item);
    if (fly) {
      if (item.bbox && (item.type === 'terr' || item.type === 'street')) {
        map.fitBounds(item.bbox, { padding: panelPad(), maxZoom: item.type === 'street' ? 17 : 16 });
      } else map.flyTo({ center: [item.lon, item.lat], zoom: Math.max(map.getZoom(), item.type === 'tr' ? 14 : 17), padding: panelPad() });
    }
    var lic = item.src.map(function (k) { return S[k].label + ' (' + T.lic + ' ' + S[k].license + ')'; })
      .filter(function (v, i, a) { return a.indexOf(v) === i; }).join('; ');
    var kind = item.type === 'obj' ? R[item.rubric][LANG] + (item.o && item.o.type ? ' · ' + item.o.type : '') :
      item.type === 'point' ? '' : item.sub;
    var links = '';
    if (item.type === 'terr') links += '<a class="mp-link" href="' + BASE + LANG + '/' + item.o.path + '">' + T.page + '</a>';
    if (item.type === 'tr') links += '<a class="mp-link" href="' + BASE + item.p[LANG] + '">' + T.tr_page + '</a>';
    var osmId = (item.ids || [item.id]).filter(function (x) { return x && x.indexOf('osm:') === 0; })[0];
    if (osmId) {
      var m = osmId.match(/^osm:([nwr])(\d+)$/);
      if (m) links += '<a class="mp-link" href="https://www.openstreetmap.org/' + { n: 'node', w: 'way', r: 'relation' }[m[1]] + '/' + m[2] + '" target="_blank" rel="noopener">' + T.osm + '</a>';
    }
    var pop = item.type === 'terr' && item.o.pop ? '<p class="mp-meta">' + T.pop + ' (INE 2022): ' + item.o.pop.toLocaleString(LANG === 'ru' ? 'ru-RU' : 'es-PY') + ' ' + T.people + '</p>' : '';
    var rbtn = ROUTER ? '<div class="mp-rbtns"><button type="button" class="mp-btn" data-r="from">' + T.from + '</button><button type="button" class="mp-btn mp-btn-p" data-r="to">' + T.to + '</button></div>' : '';
    bodyEl.innerHTML = (lastResults ? '<button type="button" class="mp-back">' + T.back + '</button>' : '') +
      '<article class="mp-card">' + ic(item.type === 'point' ? { type: 'cross' } : item) + '<div><h2>' + esc(item.title) + '</h2>' +
      (item.alt ? '<p class="mp-alt">' + esc(item.alt) + '</p>' : '') + (kind ? '<p class="mp-kind">' + esc(kind) + '</p>' : '') + pop +
      (item.src.length ? '<p class="mp-meta">' + T.src + ': ' + esc(lic) + '</p>' : '') +
      '<p class="mp-meta mp-coord">' + item.lat.toFixed(5) + ', ' + item.lon.toFixed(5) + '</p>' + links + rbtn + '</div></article>' + routeHtml();
    app.classList.add('has-res');
    var bk = bodyEl.querySelector('.mp-back');
    if (bk) bk.addEventListener('click', function () { bodyEl.innerHTML = lastResults.html || ''; bind(lastResults.flat); bindRoute(); setSel(null); });
    bodyEl.querySelectorAll('[data-r]').forEach(function (b) {
      b.addEventListener('click', function () { setPoint(b.getAttribute('data-r'), { lon: item.lon, lat: item.lat, label: item.title }); });
    });
    bindRoute();
  }
  function panelPad() {
    var wide = window.innerWidth > 900;
    return wide ? { top: 40, bottom: 40, left: 40, right: 40 } : { top: 30, bottom: Math.round(window.innerHeight * 0.4), left: 20, right: 20 };
  }

  // ---------------------------------------------------------------- рубрики
  var rubric = null;
  function chips() {
    var html = '<button type="button" class="chip" aria-pressed="true" data-rb="">' + T.all + '</button>';
    Object.keys(R).forEach(function (k) {
      if (k === 'other') return;
      html += '<button type="button" class="chip" aria-pressed="false" data-rb="' + k + '"><i style="background:' + R[k].color + '"></i>' + R[k][LANG] + '</button>';
    });
    chipsEl.innerHTML = html;
    chipsEl.querySelectorAll('.chip').forEach(function (b) {
      b.addEventListener('click', function () {
        rubric = b.getAttribute('data-rb') || null;
        chipsEl.querySelectorAll('.chip').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
        var f = rubric ? ['==', ['get', 'rubric'], rubric] : ['any', ['!=', ['get', 'rubric'], 'other'], ['>=', ['zoom'], 16]];
        SRC_OBJ.forEach(function (l) { map.setFilter(l, f); });
        if (rubric) listRubric(); else if (qEl.value.trim()) search(qEl.value); else renderHint();
      });
    });
  }
  function listRubric() {
    if (!rubric) return;
    if (map.getZoom() < 12) { bodyEl.innerHTML = '<p class="mp-note">' + T.zoomin + '</p>'; app.classList.add('has-res'); return; }
    var my = ++seq;
    objs().then(function (ob) {
      if (my !== seq || !rubric) return;
      var b = map.getBounds(), c = map.getCenter(), cand = [];
      ob.forEach(function (d, i) {
        d.items.forEach(function (o) {
          if (o.rubric !== rubric || !b.contains([o.lon, o.lat])) return;
          cand.push({ s: -dist(c.lng, c.lat, o.lon, o.lat), type: 'obj', o: o, title: o.name, rubric: o.rubric, lon: o.lon, lat: o.lat, src: [SRC_OBJ[i]], id: o.id, t: o.t });
        });
      });
      cand.sort(function (a, b2) { return b2.s - a.s || SRC_OBJ.indexOf(a.src[0]) - SRC_OBJ.indexOf(b2.src[0]); });
      var list = dedup(cand.slice(0, 600)).slice(0, 60);
      if (!list.length) { bodyEl.innerHTML = '<p class="mp-note">' + T.nothing_here + '</p>'; return; }
      var html = '<h3 class="mp-gh">' + R[rubric][LANG] + ' · ' + T.inview + '</h3><ul class="mp-list">' + list.map(rowHtml).join('') + '</ul><p class="mp-note mp-small">' + T.cap_note + '</p>';
      lastResults = { html: html, flat: list };
      bodyEl.innerHTML = html; app.classList.add('has-res');
      bind(list);
    });
  }
  var mvTimer = null;
  map.on('moveend', function () {
    if (rubric && !qEl.value.trim()) { clearTimeout(mvTimer); mvTimer = setTimeout(listRubric, 250); }
  });

  // ---------------------------------------------------------------- клик по карте
  map.on('click', function (e) {
    var ft = map.queryRenderedFeatures(e.point, { layers: ['tr-top', 'tr'] });
    if (ft.length) {
      var tf = ft[0];
      select(trItem({ p: tf.properties, lon: tf.geometry.coordinates[0], lat: tf.geometry.coordinates[1] }), false);
      return;
    }
    var fs = map.queryRenderedFeatures(e.point, { layers: SRC_OBJ });
    if (fs.length) {
      var f = fs[0], p = f.properties, g = f.geometry.coordinates;
      select({ type: 'obj', title: p.name || R[p.rubric][LANG], rubric: p.rubric, lon: g[0], lat: g[1], src: [f.layer.id], id: p.id, o: null }, false);
      setSel({ type: 'obj', rubric: p.rubric, lon: g[0], lat: g[1] });
      return;
    }
    if (pickMode) { setPoint(pickMode, { lon: e.lngLat.lng, lat: e.lngLat.lat, label: T.point }); return; }
    if (ROUTER) select({ type: 'point', title: T.point, lon: e.lngLat.lng, lat: e.lngLat.lat, src: [] }, false);
  });
  map.on('mouseenter', 'poi_ine', cur); map.on('mouseenter', 'poi_osm', cur); map.on('mouseenter', 'poi_ov', cur);
  map.on('mouseleave', 'poi_ine', uncur); map.on('mouseleave', 'poi_osm', uncur); map.on('mouseleave', 'poi_ov', uncur);
  ['tr', 'tr-top'].forEach(function (l) { map.on('mouseenter', l, cur); map.on('mouseleave', l, uncur); });
  function cur() { map.getCanvas().style.cursor = 'pointer'; }
  function uncur() { map.getCanvas().style.cursor = ''; }

  // ---------------------------------------------------------------- маршрут
  var RT = { from: null, to: null, mode: 'auto', result: null, err: null, busy: false }, pickMode = null;
  function setPoint(which, pt) {
    RT[which] = pt; pickMode = null;
    if (RT.from && RT.to) route(); else refreshRoute();
  }
  function fmtDur(s) {
    var m = Math.round(s / 60);
    return m < 60 ? m + ' ' + T.min : Math.floor(m / 60) + ' ' + T.h + ' ' + (m % 60) + ' ' + T.min;
  }
  function routeHtml() {
    if (!ROUTER || (!RT.from && !RT.to)) return '';
    var pt = function (w, lab) {
      var p = RT[w];
      return '<div class="mp-rp"><span>' + lab + '</span><b>' + (p ? esc(p.label) : '<em>' + T.r_pick + '</em>') + '</b></div>';
    };
    var res = '';
    if (RT.busy) res = '<p class="mp-note">' + T.r_wait + '</p>';
    else if (RT.err) res = '<p class="mp-note mp-err">' + T.r_err + (RT.err === true ? '' : ': ' + esc(RT.err)) + '</p>';
    else if (RT.result) {
      var r = RT.result;
      res = '<p class="mp-rsum"><b>' + r.km.toFixed(1).replace('.', ',') + ' ' + T.km + '</b> · ' + fmtDur(r.time) + '</p><ol class="mp-steps">' +
        r.steps.map(function (s) { return '<li>' + esc(s.t) + (s.d ? ' <small>' + (s.d < 1 ? Math.round(s.d * 1000) + ' ' + T.m : s.d.toFixed(1) + ' ' + T.km) + '</small>' : '') + '</li>'; }).join('') + '</ol>' +
        '<p class="mp-note mp-small">Valhalla · © OpenStreetMap contributors</p>';
    }
    return '<section class="mp-route"><h3 class="mp-gh">' + T.route + '</h3>' + pt('from', T.r_from) + pt('to', T.r_to) +
      '<div class="mp-modes"><button type="button" class="chip" data-m="auto" aria-pressed="' + (RT.mode === 'auto') + '">' + T.r_car + '</button>' +
      '<button type="button" class="chip" data-m="pedestrian" aria-pressed="' + (RT.mode === 'pedestrian') + '">' + T.r_foot + '</button>' +
      '<button type="button" class="chip mp-clear" data-m="clear">' + T.r_clear + '</button></div>' + res + '</section>';
  }
  function refreshRoute() {
    var old = bodyEl.querySelector('.mp-route'), html = routeHtml();
    if (old) old.outerHTML = html || '';
    else if (html) bodyEl.insertAdjacentHTML('beforeend', html);
    app.classList.add('has-res');
    bindRoute();
  }
  function bindRoute() {
    bodyEl.querySelectorAll('[data-m]').forEach(function (b) {
      b.addEventListener('click', function () {
        var m = b.getAttribute('data-m');
        if (m === 'clear') {
          RT.from = RT.to = RT.result = RT.err = null;
          map.getSource('route').setData({ type: 'FeatureCollection', features: [] });
          refreshRoute(); return;
        }
        RT.mode = m;
        if (RT.from && RT.to) route(); else refreshRoute();
      });
    });
  }
  function decode(str) {
    var idx = 0, lat = 0, lng = 0, out = [], f = 1e6;
    while (idx < str.length) {
      var b, shift = 0, result = 0;
      do { b = str.charCodeAt(idx++) - 63; result |= (b & 0x1f) << shift; shift += 5; } while (b >= 0x20);
      lat += (result & 1) ? ~(result >> 1) : (result >> 1);
      shift = 0; result = 0;
      do { b = str.charCodeAt(idx++) - 63; result |= (b & 0x1f) << shift; shift += 5; } while (b >= 0x20);
      lng += (result & 1) ? ~(result >> 1) : (result >> 1);
      out.push([lng / f, lat / f]);
    }
    return out;
  }
  var rseq = 0;
  function route() {
    var my = ++rseq;
    RT.busy = true; RT.err = null; RT.result = null; refreshRoute();
    var req = { locations: [{ lat: RT.from.lat, lon: RT.from.lon }, { lat: RT.to.lat, lon: RT.to.lon }], costing: RT.mode,
      units: 'kilometers', language: LANG === 'ru' ? 'ru-RU' : 'es-ES' };
    fetch(ROUTER + '/route?json=' + encodeURIComponent(JSON.stringify(req)))
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (my !== rseq) return;   // пришёл ответ на устаревший запрос
        RT.busy = false;
        if (!d.trip) { RT.err = d.error || true; refreshRoute(); return; }
        var coords = [], steps = [];
        d.trip.legs.forEach(function (l) {
          coords = coords.concat(decode(l.shape));
          l.maneuvers.forEach(function (m) { steps.push({ t: m.instruction, d: m.length }); });
        });
        RT.result = { km: d.trip.summary.length, time: d.trip.summary.time, steps: steps };
        map.getSource('route').setData({ type: 'FeatureCollection', features: [
          { type: 'Feature', geometry: { type: 'LineString', coordinates: coords }, properties: {} },
          { type: 'Feature', geometry: { type: 'Point', coordinates: [RT.from.lon, RT.from.lat] }, properties: { end: 'from' } },
          { type: 'Feature', geometry: { type: 'Point', coordinates: [RT.to.lon, RT.to.lat] }, properties: { end: 'to' } }] });
        var bb = coords.reduce(function (a, c) { return [Math.min(a[0], c[0]), Math.min(a[1], c[1]), Math.max(a[2], c[0]), Math.max(a[3], c[1])]; }, [180, 90, -180, -90]);
        map.fitBounds(bb, { padding: panelPad(), maxZoom: 16 });
        refreshRoute();
      })
      .catch(function (e) { if (my !== rseq) return; RT.busy = false; RT.err = String(e.message || e); refreshRoute(); });
  }

  // ---------------------------------------------------------------- старт
  var timer = null;
  qEl.addEventListener('input', function () {
    clearTimeout(timer);
    timer = setTimeout(function () { search(qEl.value); }, 220);
  });
  qEl.addEventListener('focus', function () { base(); });
  $('mp-form').addEventListener('submit', function (e) {
    e.preventDefault(); clearTimeout(timer);
    search(qEl.value).then(function () {
      var first = bodyEl.querySelector('.mp-row');
      if (first) first.click();
    });
  });
  inviewEl.addEventListener('change', function () { if (qEl.value.trim()) search(qEl.value); });
  chips();
  renderHint();

  var P = new URLSearchParams(location.search);
  map.once('load', function () {
    if (P.get('t')) {
      base().then(function (all) {
        var o = all[0].items.filter(function (x) { return x.code === P.get('t'); })[0];
        if (!o) return;
        var item = { type: 'terr', o: o, title: o.name, alt: LANG === 'ru' ? o.name_ru : '', sub: T.k[o.kind] + (o.parent ? ' · ' + o.parent : ''), lon: o.lon, lat: o.lat, bbox: o.bbox, src: ['terr'] };
        if (P.get('rb') && R[P.get('rb')]) {   // ссылка со страницы рубрики: территория + фильтр рубрики
          if (!/map=/.test(location.hash)) map.fitBounds(o.bbox, { padding: panelPad(), maxZoom: 14, duration: 0 });
          PYMap.highlight(map, o.code);
          var chip = chipsEl.querySelector('[data-rb="' + P.get('rb') + '"]');
          if (chip) chip.click();   // границы уже выставлены (duration 0); ждать 'idle' нельзя — если карта уже отрисована, событие не придёт
          return;
        }
        select(item, !/map=/.test(location.hash));
      });
    } else if (P.get('ll')) {   // точка объекта со страницы объекта
      var ll = P.get('ll').split(',').map(Number);
      if (ll.length === 2 && isFinite(ll[0]) && isFinite(ll[1]))
        select({ type: 'obj', title: P.get('n') || T.point, rubric: 'other', lon: ll[0], lat: ll[1], src: [], o: null }, true);
    } else if (P.get('q')) {
      qEl.value = P.get('q');
      search(qEl.value);
    }
  });
  window.PYMapApp = { map: map, search: search, select: select, setPoint: setPoint, state: RT };
})();
