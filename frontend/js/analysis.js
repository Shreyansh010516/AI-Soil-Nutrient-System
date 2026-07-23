/* ==========================================================
   analysis.js  -  the farmer analysis form
   ----------------------------------------------------------
   Field names are identical to the FastAPI schema:
     crop_type, soil_type, nitrogen, phosphorus, potassium,
     temperature, humidity, soil_moisture, land_size, land_unit

   Crop and soil options are fetched from the API, which reads
   them from the real label encoders. No list is hard-coded here.

   Client validation is UX only; the backend re-validates.
   ========================================================== */

(function () {
  'use strict';

  if (!Api.auth.requireAuth()) return;

  UI.initPage('analyze');

  /* ---------------- element refs ---------------- */

  var form = document.getElementById('analysisForm');
  var formAlert = document.getElementById('formAlert');
  var optionsAlert = document.getElementById('optionsAlert');
  var analyzeBtn = document.getElementById('analyzeBtn');
  var overlay = document.getElementById('analyzingOverlay');
  var landUnitSelect = document.getElementById('land_unit');

  // Mirrors the engine's Module 6 numeric ranges exactly.
  var NUMERIC_RULES = {
    nitrogen:    { min: 0, max: 600 },
    phosphorus:  { min: 0, max: 600 },
    potassium:   { min: 0, max: 600 },
    temperature: { min: 0, max: 50 },
    humidity:    { min: 0, max: 90 },
    soil_moisture: { min: 0, max: 90 }
  };

  var cropCombo, soilCombo;

  /* ---------------- static icons ---------------- */

  function paintStatics() {
    document.getElementById('pageBadge').innerHTML =
      UI.icon('flask', 16) + '<span>' + UI.escapeHtml(I18n.t('soilInputBadge')) + '</span>';
    document.getElementById('resetIcon').innerHTML = UI.icon('rotate', 16);
    document.getElementById('analyzeIcon').innerHTML = UI.icon('sparkles', 20);
    document.getElementById('orbIcon').innerHTML = UI.icon('leaf', 40);

    if (cropCombo) {
      cropCombo.opts.title = I18n.t('selectCrop');
      cropCombo.setPlaceholder(I18n.t('selectCrop'));
      cropCombo.search.setAttribute('placeholder', I18n.t('searchCrop'));
    }
    if (soilCombo) {
      soilCombo.opts.title = I18n.t('selectSoil');
      soilCombo.setPlaceholder(I18n.t('selectSoil'));
      soilCombo.search.setAttribute('placeholder', I18n.t('searchSoil'));
    }
    renderSteps(0);
  }

  /* ---------------- comboboxes ---------------- */

  cropCombo = new UI.Combobox(document.getElementById('cropComboRoot'), {
    placeholder: I18n.t('selectCrop'),
    title: I18n.t('selectCrop'),
    searchLabel: I18n.t('searchCrop'),
    onChange: function () { setFieldError('crop_type', ''); }
  });
  cropCombo.reset();

  soilCombo = new UI.Combobox(document.getElementById('soilComboRoot'), {
    placeholder: I18n.t('selectSoil'),
    title: I18n.t('selectSoil'),
    searchLabel: I18n.t('searchSoil'),
    onChange: function () { setFieldError('soil_type', ''); }
  });
  soilCombo.reset();

  /* ---------------- load options from the API ---------------- */

  function loadOptions() {
    optionsAlert.classList.add('hidden');

    return Promise.all([Api.crops(), Api.soilTypes(), Api.landUnits()])
      .then(function (res) {
        cropCombo.setItems(res[0]);
        soilCombo.setItems(res[1]);

        landUnitSelect.innerHTML =
          '<option value="">' + UI.escapeHtml(I18n.t('selectOption')) + '</option>' +
          res[2].map(function (u) {
            return '<option value="' + UI.escapeHtml(u.value) + '">' +
              UI.escapeHtml(u.label) + '</option>';
          }).join('');

        // Acre is the most common unit for Indian smallholders.
        var acre = res[2].filter(function (u) { return u.value === 'acre'; })[0];
        if (acre) landUnitSelect.value = acre.value;

        analyzeBtn.disabled = false;
      })
      .catch(function (err) {
        analyzeBtn.disabled = true;
        optionsAlert.textContent = err.message || I18n.t('errLoadOptions');
        optionsAlert.classList.remove('hidden');
      });
  }

  /* ---------------- validation ---------------- */

  function setFieldError(name, message) {
    var el = document.querySelector('[data-error-for="' + name + '"]');
    if (el) el.textContent = message || '';
    var input = document.getElementById(name);
    if (input) input.classList.toggle('is-error', !!message);
    if (name === 'crop_type' && cropCombo) cropCombo.markError(!!message);
    if (name === 'soil_type' && soilCombo) soilCombo.markError(!!message);
  }

  function clearErrors() {
    form.querySelectorAll('[data-error-for]').forEach(function (el) {
      el.textContent = '';
    });
    form.querySelectorAll('.is-error').forEach(function (el) {
      el.classList.remove('is-error');
    });
    formAlert.classList.add('hidden');
    formAlert.textContent = '';
  }

  function collectAndValidate() {
    clearErrors();
    var errors = [];
    var payload = {};

    payload.crop_type = cropCombo.getValue();
    if (!payload.crop_type) {
      setFieldError('crop_type', I18n.t('valSelectRequired'));
      errors.push('crop_type');
    }

    payload.soil_type = soilCombo.getValue();
    if (!payload.soil_type) {
      setFieldError('soil_type', I18n.t('valSelectRequired'));
      errors.push('soil_type');
    }

    Object.keys(NUMERIC_RULES).forEach(function (name) {
      var raw = document.getElementById(name).value.trim();
      var rule = NUMERIC_RULES[name];

      if (raw === '') {
        setFieldError(name, I18n.t('valRequired'));
        errors.push(name);
        return;
      }
      var value = Number(raw);
      if (!isFinite(value)) {
        setFieldError(name, I18n.t('valNumber'));
        errors.push(name);
        return;
      }
      if (value < rule.min || value > rule.max) {
        setFieldError(name, I18n.t('valRange', { min: rule.min, max: rule.max }));
        errors.push(name);
        return;
      }
      payload[name] = value;
    });

    var landRaw = document.getElementById('land_size').value.trim();
    var land = Number(landRaw);
    if (landRaw === '' || !isFinite(land) || land <= 0) {
      setFieldError('land_size', I18n.t('valLandSize'));
      errors.push('land_size');
    } else {
      payload.land_size = land;
    }

    payload.land_unit = landUnitSelect.value;
    if (!payload.land_unit) {
      setFieldError('land_unit', I18n.t('valSelectRequired'));
      errors.push('land_unit');
    }

    return { valid: errors.length === 0, payload: payload, first: errors[0] };
  }

  /* ---------------- analysing animation ---------------- */

  var STEP_KEYS = ['analyzingStep1', 'analyzingStep2', 'analyzingStep3', 'analyzingStep4'];
  var stepTimers = [];

  function renderSteps(activeIndex) {
    var host = document.getElementById('stepList');
    if (!host) return;
    host.innerHTML = STEP_KEYS.map(function (key, i) {
      var cls = i < activeIndex ? 'done' : (i === activeIndex ? 'active' : '');
      var dot = i < activeIndex ? UI.icon('check', 14) : '';
      return '<div class="step ' + cls + '">' +
        '<span class="step-dot">' + dot + '</span>' +
        '<span class="step-text">' + UI.escapeHtml(I18n.t(key)) + '</span></div>';
    }).join('');
    var bar = document.getElementById('progressBar');
    if (bar) bar.style.width = (((activeIndex + 1) / STEP_KEYS.length) * 100) + '%';
  }

  function startOverlay() {
    overlay.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    renderSteps(0);
    stepTimers.forEach(clearTimeout);
    stepTimers = [];
    for (var i = 1; i < STEP_KEYS.length; i++) {
      (function (index) {
        stepTimers.push(window.setTimeout(function () {
          renderSteps(index);
        }, index * 450));
      })(i);
    }
  }

  function stopOverlay() {
    stepTimers.forEach(clearTimeout);
    stepTimers = [];
    overlay.classList.add('hidden');
    document.body.style.overflow = '';
  }

  /* ---------------- submit ---------------- */

  form.addEventListener('submit', function (e) {
    e.preventDefault();

    var result = collectAndValidate();
    if (!result.valid) {
      var el = document.getElementById(result.first) ||
               document.querySelector('[data-error-for="' + result.first + '"]');
      if (el) {
        el.scrollIntoView({ behavior: 'smooth', block: 'center' });
        if (el.focus) el.focus({ preventScroll: true });
      }
      return;
    }

    analyzeBtn.disabled = true;
    startOverlay();

    var startedAt = Date.now();

    Api.analyze(result.payload)
      .then(function (response) {
        // Keep the animation on screen long enough to read.
        var elapsed = Date.now() - startedAt;
        var wait = Math.max(0, window.APP_CONFIG.MIN_ANALYZING_MS - elapsed);

        window.setTimeout(function () {
          renderSteps(STEP_KEYS.length - 1);
          try {
            sessionStorage.setItem(
              window.APP_CONFIG.RESULT_KEY, JSON.stringify(response)
            );
          } catch (err) { /* storage disabled; result page will refetch */ }

          window.location.href = 'result.html?id=' + encodeURIComponent(response.analysis_id);
        }, wait);
      })
      .catch(function (err) {
        stopOverlay();
        analyzeBtn.disabled = false;
        formAlert.textContent = err.message || I18n.t('errGeneric');
        formAlert.classList.remove('hidden');
        formAlert.scrollIntoView({ behavior: 'smooth', block: 'center' });
      });
  });

  /* ---------------- reset ---------------- */
  // Clears the form and any temporary result state.
  // It never touches saved history in MySQL.

  document.getElementById('resetBtn').addEventListener('click', function () {
    form.reset();
    clearErrors();
    cropCombo.reset();
    soilCombo.reset();

    var acre = Array.prototype.filter.call(landUnitSelect.options, function (o) {
      return o.value === 'acre';
    })[0];
    landUnitSelect.value = acre ? 'acre' : '';

    try { sessionStorage.removeItem(window.APP_CONFIG.RESULT_KEY); } catch (e) { /* ignore */ }
    document.getElementById('nitrogen').focus();
  });

  /* ---------------- boot ---------------- */

  analyzeBtn.disabled = true;
  paintStatics();
  loadOptions();

  document.addEventListener('page:relabel', function () {
    paintStatics();
    // Re-label the land unit placeholder without losing the selection.
    var current = landUnitSelect.value;
    if (landUnitSelect.options.length) {
      landUnitSelect.options[0].textContent = I18n.t('selectOption');
      landUnitSelect.value = current;
    }
  });
})();
