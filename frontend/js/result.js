/* ==========================================================
   result.js  -  renders the farmer-facing recommendation
   ----------------------------------------------------------
   The API response is transformed into cards. Nothing is ever
   dumped as raw JSON, and the payload deliberately contains no
   ML prediction, confidence, DSS or routing data to display.

   The dosage range string comes straight from the backend; the
   frontend never recomputes or adjusts the numbers.
   ========================================================== */

(function () {
  'use strict';

  if (!Api.auth.requireAuth()) return;

  UI.initPage('analyze');

  var loadingCard = document.getElementById('loadingCard');
  var reportCard = document.getElementById('reportCard');
  var errorBox = document.getElementById('errorBox');
  var saveBtn = document.getElementById('saveBtn');

  var currentResult = null;

  /* ---------------- static icons ---------------- */

  function paintStatics() {
    document.getElementById('backIcon').innerHTML = UI.icon('arrowLeft', 16);
    document.getElementById('saveIcon').innerHTML = UI.icon('save', 16);
    document.getElementById('printIcon').innerHTML = UI.icon('printer', 16);
    document.getElementById('newIcon').innerHTML = UI.icon('plus', 16);
    document.getElementById('newIcon2').innerHTML = UI.icon('plus', 20);
    document.getElementById('reportMark').innerHTML = UI.icon('fileText', 24);
    document.getElementById('reportBadge').innerHTML =
      UI.icon('checkCircle', 16) + '<span>' + UI.escapeHtml(I18n.t('savedToHistory')) + '</span>';
    if (currentResult) render(currentResult);
  }

  /* ---------------- helpers ---------------- */

  function statusClass(status) {
    var s = String(status || '').toUpperCase();
    if (s === 'LOW') return 'status-low';
    if (s === 'HIGH') return 'status-high';
    return 'status-sufficient';
  }

  function statusLabel(status) {
    var s = String(status || '').toUpperCase();
    if (s === 'LOW') return I18n.t('statusLow');
    if (s === 'HIGH') return I18n.t('statusHigh');
    if (s === 'SUFFICIENT') return I18n.t('statusSufficient');
    return s;
  }

  function nutrientIcon(name) {
    var n = String(name || '').toLowerCase();
    if (n.indexOf('nitro') === 0) return 'activity';
    if (n.indexOf('phos') === 0) return 'flask';
    return 'droplet';
  }

  function formatDate(value) {
    if (!value) return '';
    var d = new Date(value);
    if (isNaN(d.getTime())) return String(value);
    return d.toLocaleDateString(undefined, {
      year: 'numeric', month: 'short', day: 'numeric'
    }) + ' ' + d.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
  }

  /* ---------------- render ---------------- */

  function render(data) {
    currentResult = data;

    var result = data.analysis_result || {};
    var inputs = data.soil_input_parameters || {};
    var dateText = formatDate(data.created_at);

    document.getElementById('reportDate').textContent = dateText;
    document.getElementById('printDate').textContent = dateText;

    /* ----- analysis summary ----- */
    var landText = result.land || (inputs.land_size + ' ' + inputs.land_unit);
    var summary = [
      [I18n.t('resultCrop'), result.crop || inputs.crop_type],
      [I18n.t('resultLand'), landText],
      [I18n.t('resultDate'), dateText]
    ];
    document.getElementById('summaryPanel').innerHTML = summary.map(function (row) {
      return '<div class="summary-item">' +
        '<div class="summary-label">' + UI.escapeHtml(row[0]) + '</div>' +
        '<div class="summary-value">' + UI.escapeHtml(row[1]) + '</div></div>';
    }).join('');

    /* ----- farmer inputs ----- */
    var inputRows = [
      [I18n.t('soilType'), inputs.soil_type],
      [I18n.t('nitrogen'), inputs.nitrogen + ' ' + I18n.t('unitKgHa')],
      [I18n.t('phosphorus'), inputs.phosphorus + ' ' + I18n.t('unitKgHa')],
      [I18n.t('potassium'), inputs.potassium + ' ' + I18n.t('unitKgHa')],
      [I18n.t('temperature'), inputs.temperature + ' ' + I18n.t('unitCelsius')],
      [I18n.t('humidity'), inputs.humidity + ' ' + I18n.t('unitPercent')],
      [I18n.t('soilMoisture'), inputs.soil_moisture + ' ' + I18n.t('unitPercent')]
    ];
    document.getElementById('inputPanel').innerHTML = inputRows.map(function (row) {
      return '<div class="summary-item">' +
        '<div class="summary-label">' + UI.escapeHtml(row[0]) + '</div>' +
        '<div class="summary-value" style="font-size:1rem">' + UI.escapeHtml(row[1]) + '</div></div>';
    }).join('');

    /* ----- nutrient cards ----- */
    var nutrients = result.nutrient_analysis || [];
    document.getElementById('nutrientList').innerHTML = nutrients.map(function (n) {
      var recs = n.recommendations || [];

      var head =
        '<div class="nutrient-card-head">' +
        '<span class="nutrient-name">' +
        '<span class="nutrient-icon">' + UI.icon(nutrientIcon(n.nutrient), 18) + '</span>' +
        UI.escapeHtml(n.nutrient) + '</span>' +
        '<span class="status-pill ' + statusClass(n.status) + '">' +
        UI.escapeHtml(statusLabel(n.status)) + '</span></div>';

      // No fertilizer needed: show a friendly line, never an empty card
      // and never a raw "recommendations: []".
      // The backend message is English-only, so the translated string
      // is preferred and the backend text is just a fallback.
      if (!recs.length) {
        return '<div class="nutrient-card">' + head +
          '<div class="no-fert">' + UI.icon('checkCircle', 16) +
          '<span>' + UI.escapeHtml(I18n.t('noFertilizerNeeded') || n.message) + '</span>' +
          '</div></div>';
      }

      var list = recs.map(function (r) {
        var organic = r.organic_alternative;
        var organicRow = (organic && organic !== 'Not Available' && organic !== 'NO_ORGANIC_MATCH')
          ? '<div class="fert-organic">' + UI.icon('leaf', 14) +
            '<strong>' + UI.escapeHtml(I18n.t('organicAlternative')) + ':</strong> ' +
            UI.escapeHtml(organic) + '</div>'
          : '';

        return '<div class="fert-item">' +
          '<div class="fert-row">' +
          '<span class="fert-name">' + UI.escapeHtml(r.fertilizer) + '</span>' +
          '<span class="fert-dose">' + UI.escapeHtml(r.dosage) + '</span>' +
          '</div>' + organicRow + '</div>';
      }).join('');

      return '<div class="nutrient-card">' + head +
        '<div class="fert-list">' + list + '</div></div>';
    }).join('');

    loadingCard.classList.add('hidden');
    reportCard.classList.remove('hidden');
    reportCard.classList.add('animate-fade-up');
    UI.releaseAnimationTransforms(document);
  }

  function showError(message) {
    loadingCard.classList.add('hidden');
    errorBox.textContent = message;
    errorBox.classList.remove('hidden');
  }

  /* ---------------- load ---------------- */

  var params = new URLSearchParams(window.location.search);
  var id = params.get('id');

  function loadFromApi(analysisId) {
    return Api.historyDetail(analysisId).then(render).catch(function (err) {
      showError(err.message || I18n.t('errGeneric'));
    });
  }

  // Prefer the payload the analysis page just produced; fall back to
  // fetching by id (this is also the path used by History -> View).
  var cached = null;
  try {
    var raw = sessionStorage.getItem(window.APP_CONFIG.RESULT_KEY);
    if (raw) cached = JSON.parse(raw);
  } catch (e) { cached = null; }

  if (cached && (!id || String(cached.analysis_id) === String(id))) {
    render(cached);
  } else if (id) {
    loadFromApi(id);
  } else {
    // Nothing to show: send the farmer back to the form.
    window.location.replace('analysis.html');
    return;
  }

  paintStatics();

  /* ---------------- actions ---------------- */

  // The analysis is saved automatically by the backend during
  // POST /api/analysis, so Save confirms rather than inserting a
  // second copy. This is what prevents duplicate history rows.
  saveBtn.addEventListener('click', function () {
    UI.toast(I18n.t('alreadySaved'), 'success');
  });

  document.getElementById('printBtn').addEventListener('click', function () {
    window.print();
  });

  document.getElementById('backBtn').addEventListener('click', function () {
    window.location.href = 'analysis.html';
  });

  function newAnalysis() {
    try { sessionStorage.removeItem(window.APP_CONFIG.RESULT_KEY); } catch (e) { /* ignore */ }
    window.location.href = 'analysis.html';
  }
  document.getElementById('newBtn').addEventListener('click', newAnalysis);
  document.getElementById('newBtnBottom').addEventListener('click', newAnalysis);

  document.addEventListener('page:relabel', paintStatics);
})();
