/* ==========================================================
   history.js  -  MySQL-backed analysis history
   ----------------------------------------------------------
   History comes from GET /api/history and is scoped to the
   signed-in farmer by the backend (the user id is taken from
   the JWT, never from the client), so one farmer can never
   see another's records.
   ========================================================== */

(function () {
  'use strict';

  if (!Api.auth.requireAuth()) return;

  UI.initPage('history');

  var listHost = document.getElementById('listHost');
  var errorBox = document.getElementById('errorBox');
  var records = [];

  function paintStatics() {
    document.getElementById('pageBadge').innerHTML =
      UI.icon('history', 16) + '<span>' + UI.escapeHtml(I18n.t('historyTitle')) + '</span>';
    document.getElementById('backIcon').innerHTML = UI.icon('arrowLeft', 16);
    renderList();
  }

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
    return s || '-';
  }

  function formatDate(value) {
    var d = new Date(value);
    if (isNaN(d.getTime())) return String(value || '');
    return d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }) +
      ' \u00B7 ' + d.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
  }

  function renderEmpty() {
    listHost.innerHTML =
      '<div class="empty-state animate-fade-up">' +
      '<span class="empty-icon">' + UI.icon('inbox', 32) + '</span>' +
      '<p class="mt-4 muted" style="max-width:24rem">' +
      UI.escapeHtml(I18n.t('historyEmpty')) + '</p>' +
      '<div class="mt-6"><button class="btn btn-primary" id="emptyCta">' +
      UI.escapeHtml(I18n.t('startAnalysis')) + '</button></div></div>';

    var cta = document.getElementById('emptyCta');
    if (cta) {
      cta.addEventListener('click', function () {
        window.location.href = 'analysis.html';
      });
    }
  }

  function renderList() {
    if (!records.length) { renderEmpty(); return; }

    listHost.innerHTML = records.map(function (r, i) {
      var statuses = [
        ['N', r.nitrogen_status],
        ['P', r.phosphorus_status],
        ['K', r.potassium_status]
      ].map(function (s) {
        return '<span class="status-pill ' + statusClass(s[1]) + '">' +
          s[0] + ': ' + UI.escapeHtml(statusLabel(s[1])) + '</span>';
      }).join('');

      var land = r.land_size + ' ' + r.land_unit;

      return '<div class="history-item animate-fade-up' + (i < 4 ? ' d' + i : '') + '">' +
        '<div class="history-left">' +
        '<span class="history-avatar">' + UI.icon('wheat', 22) + '</span>' +
        '<div style="min-width:0">' +
        '<div class="history-crop">' + UI.escapeHtml(r.crop_type) + '</div>' +
        '<div class="history-meta">' + UI.escapeHtml(formatDate(r.created_at)) +
        ' \u00B7 ' + UI.escapeHtml(land) + ' \u00B7 ' + UI.escapeHtml(r.soil_type) + '</div>' +
        '<div class="history-statuses">' + statuses + '</div>' +
        '</div></div>' +
        '<div class="history-actions">' +
        '<button class="btn btn-outline btn-sm" data-view="' + r.analysis_id + '">' +
        UI.icon('eye', 15) + '<span>' + UI.escapeHtml(I18n.t('historyView')) + '</span></button>' +
        '<button class="btn btn-ghost btn-sm" style="color:var(--error-600)" ' +
        'data-delete="' + r.analysis_id + '">' +
        UI.icon('trash', 15) + '<span>' + UI.escapeHtml(I18n.t('delete')) + '</span></button>' +
        '</div></div>';
    }).join('');

    UI.releaseAnimationTransforms(listHost);
  }

  function load() {
    errorBox.classList.add('hidden');
    return Api.history(100, 0).then(function (data) {
      records = data.items || [];
      renderList();
    }).catch(function (err) {
      listHost.innerHTML = '';
      errorBox.textContent = err.message || I18n.t('historyLoadError');
      errorBox.classList.remove('hidden');
    });
  }

  listHost.addEventListener('click', function (e) {
    var view = e.target.closest('[data-view]');
    if (view) {
      // Clear any cached result so result.html fetches this record.
      try { sessionStorage.removeItem(window.APP_CONFIG.RESULT_KEY); } catch (err) { /* ignore */ }
      window.location.href = 'result.html?id=' +
        encodeURIComponent(view.getAttribute('data-view'));
      return;
    }

    var del = e.target.closest('[data-delete]');
    if (!del) return;

    var id = del.getAttribute('data-delete');
    UI.confirm({
      title: I18n.t('historyDeleteTitle'),
      body: I18n.t('historyDeleteConfirm'),
      okText: I18n.t('delete'),
      cancelText: I18n.t('cancel')
    }).then(function (ok) {
      if (!ok) return;
      del.disabled = true;
      Api.historyDelete(id).then(function () {
        UI.toast(I18n.t('historyDeleted'), 'success');
        return load();
      }).catch(function (err) {
        del.disabled = false;
        UI.toast(err.message || I18n.t('errGeneric'), 'error');
      });
    });
  });

  document.getElementById('backBtn').addEventListener('click', function () {
    window.location.href = 'analysis.html';
  });

  paintStatics();
  load();

  document.addEventListener('page:relabel', paintStatics);
})();
