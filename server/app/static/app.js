/* sealink dashboard: local time rendering, history chart, position map.
   No inline script anywhere: every value comes from a JSON island or data attribute. */
(function () {
  'use strict';

  function island(id) {
    var el = document.getElementById(id);
    if (!el) return null;
    try { return JSON.parse(el.textContent); } catch (e) { return null; }
  }

  function ageOf(epoch) {
    var s = Math.max(0, Math.floor(Date.now() / 1000) - epoch);
    if (s < 60) return s + ' s fa';
    if (s < 3600) return Math.floor(s / 60) + ' min fa';
    if (s < 86400) return Math.floor(s / 3600) + ' h fa';
    return Math.floor(s / 86400) + ' g fa';
  }

  function fmt(epoch) {
    return new Date(epoch * 1000).toLocaleString('it-IT', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
  }

  // <time data-epoch="1769...">UTC text</time> is rewritten in the browser's zone;
  // data-ago appends a relative age, data-never is the text when epoch is 0.
  function localiseTimes(root) {
    var scope = root && root.querySelectorAll ? root : document;
    scope.querySelectorAll('time[data-epoch]').forEach(function (el) {
      var epoch = parseInt(el.getAttribute('data-epoch'), 10);
      if (!epoch) { el.textContent = el.getAttribute('data-never') || 'mai'; return; }
      var full = new Date(epoch * 1000).toLocaleString('it-IT');
      el.textContent = el.hasAttribute('data-date-only')
        ? new Date(epoch * 1000).toLocaleDateString('it-IT', { day: '2-digit', month: 'short', year: 'numeric' })
        : fmt(epoch);
      if (el.hasAttribute('data-ago')) el.textContent += ' · ' + ageOf(epoch);
      el.setAttribute('title', full);
    });
  }

  // ------------------------------------------------------------------ chart
  var chart = null;
  var rangeHours = 24;

  function seriesLabel(s) { return s.node_label + ' · ' + s.label; }

  function loadChart() {
    var meta = island('chart-data');
    var select = document.getElementById('series');
    if (!meta || !select) return;
    var s = meta.series[parseInt(select.value, 10)] || meta.series[0];
    var url = '/api/v1/boats/' + meta.boat_id + '/history?node=' + s.node + '&metric=' + s.metric + '&hours=' + rangeHours + '&points=' + (rangeHours > 24 ? 400 : 300);
    if (s.channel !== null && s.channel !== undefined) url += '&channel=' + s.channel;
    fetch(url, { credentials: 'same-origin', headers: { Accept: 'application/json' } })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (data) {
        var labels = data.points.map(function (p) { return fmt(p.ts); });
        var avg = data.points.map(function (p) { return p.avg; });
        var min = data.points.map(function (p) { return p.min; });
        var max = data.points.map(function (p) { return p.max; });
        var unit = s.unit ? ' (' + s.unit + ')' : '';
        if (chart) {
          chart.data.labels = labels;
          chart.data.datasets[0].label = seriesLabel(s) + unit;
          chart.data.datasets[0].data = avg;
          chart.data.datasets[1].data = min;
          chart.data.datasets[2].data = max;
          chart.update();
          return;
        }
        chart = new Chart(document.getElementById('chart'), {
          type: 'line',
          data: {
            labels: labels,
            datasets: [
              { label: seriesLabel(s) + unit, data: avg, borderColor: '#0b3d5c', backgroundColor: 'rgba(11,61,92,0.12)', borderWidth: 2, pointRadius: 0, tension: 0.2, fill: '+1' },
              { label: 'min', data: min, borderColor: 'rgba(11,61,92,0.15)', borderWidth: 1, pointRadius: 0, fill: false },
              { label: 'max', data: max, borderColor: 'rgba(11,61,92,0.15)', borderWidth: 1, pointRadius: 0, fill: '-1' }
            ]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + Number(c.parsed.y).toLocaleString('it-IT', { maximumFractionDigits: 2 }); } } } },
            scales: {
              x: { ticks: { maxTicksLimit: 6 }, grid: { display: false } },
              y: { grid: { color: 'rgba(0,0,0,0.06)' } }
            }
          }
        });
      })
      .catch(function () { /* keep the previous chart when a refresh fails */ });
  }

  function initChart() {
    var meta = island('chart-data');
    if (!meta) return;
    var select = document.getElementById('series');
    var canvas = document.getElementById('chart');
    if (select) select.addEventListener('change', loadChart);
    document.querySelectorAll('.chart-tabs button[data-hours]').forEach(function (b) {
      b.addEventListener('click', function () {
        rangeHours = parseInt(b.getAttribute('data-hours'), 10);
        document.querySelectorAll('.chart-tabs button[data-hours]').forEach(function (x) { x.classList.remove('active'); });
        b.classList.add('active');
        loadChart();
      });
    });
    if (typeof Chart === 'undefined') { if (canvas) canvas.parentNode.innerHTML = '<p class="empty">Grafici non disponibili (Chart.js non caricato).</p>'; return; }
    if (select) select.value = String(meta.default || 0);
    loadChart();
  }

  // ------------------------------------------------------------------- map
  function initMap() {
    var el = document.getElementById('map');
    var meta = island('map-data');
    if (!el || !meta) return;
    if (typeof L === 'undefined') { el.innerHTML = '<p class="empty" style="padding:1rem">Mappa non disponibile (Leaflet non caricato).</p>'; return; }
    if (meta.lat === null) {
      el.innerHTML = '<p class="empty" style="padding:1rem">Nessuna posizione GPS: il gateway non ha ancora un fix.</p>';
      return;
    }
    var map = L.map(el, { scrollWheelZoom: false }).setView([meta.lat, meta.lon], 16);
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(map);
    if (meta.anchor) {
      var a = meta.anchor;
      L.circle([a.lat, a.lon], { radius: meta.geofence_m, color: '#0b3d5c', weight: 1, fillOpacity: 0.08, dashArray: '4 4' })
        .bindPopup('Ancora di posizione<br>raggio ' + meta.geofence_m + ' m').addTo(map);
      L.marker([a.lat, a.lon]).bindPopup('Ancora').addTo(map);
    }
    L.circleMarker([meta.lat, meta.lon], { radius: 9, color: '#b42318', fillColor: '#fff', weight: 3 })
      .bindPopup('<b>' + meta.name + '</b><br>' + meta.lat.toFixed(5) + ', ' + meta.lon.toFixed(5)).addTo(map);
  }

  document.addEventListener('DOMContentLoaded', function () {
    localiseTimes(document);
    initChart();
    initMap();
    setInterval(function () { localiseTimes(document); }, 30000);
    setInterval(function () { if (rangeHours <= 24) loadChart(); }, 60000);
  });
  document.body.addEventListener('htmx:afterSwap', function (e) { localiseTimes(e.target); });
})();
