/* ==========================================================
   ui.js  -  shared UI: icons, navbar, footer, toasts, modal,
             and the searchable Combobox used for Crop / Soil.
   ========================================================== */

(function (window, document) {
  'use strict';

  /* ---------------- Inline icons (lucide-style paths) ---------------- */

  var ICONS = {
    sprout: '<path d="M7 20h10"/><path d="M10 20c5.5-2.5.8-6.4 3-10"/><path d="M9.5 9.4c1.1.8 1.8 2.2 2.3 3.7-2 .4-3.5.4-4.8-.3-1.2-.6-2.3-1.9-3-4.2 2.8-.5 4.4 0 5.5.8z"/><path d="M14.1 6a7 7 0 0 0-1.1 4c1.9-.1 3.3-.6 4.3-1.4 1-1 1.6-2.3 1.7-4.6-2.7.1-4 1-4.9 2z"/>',
    leaf: '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/>',
    flask: '<path d="M10 2v7.31"/><path d="M14 9.3V1.99"/><path d="M8.5 2h7"/><path d="M14 9.3a6.5 6.5 0 1 1-4 0"/><path d="M5.52 16h12.96"/>',
    history: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>',
    printer: '<path d="M6 9V2h12v7"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect width="12" height="8" x="6" y="14"/>',
    logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" x2="9" y1="12" y2="12"/>',
    login: '<path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/><polyline points="10 17 15 12 10 7"/><line x1="15" x2="3" y1="12" y2="12"/>',
    userPlus: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><line x1="19" x2="19" y1="8" y2="14"/><line x1="22" x2="16" y1="11" y2="11"/>',
    arrowRight: '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    arrowLeft: '<path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>',
    chevronDown: '<path d="m6 9 6 6 6-6"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    checkCircle: '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m9 11 3 3L22 4"/>',
    plus: '<path d="M5 12h14"/><path d="M12 5v14"/>',
    trash: '<path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    eye: '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
    inbox: '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
    rotate: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M3 21v-5h5"/>',
    sparkles: '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3Z"/>',
    globe: '<circle cx="12" cy="12" r="10"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/><path d="M2 12h20"/>',
    droplet: '<path d="M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5C6 11.1 5 13 5 15a7 7 0 0 0 7 7z"/>',
    activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>',
    thermometer: '<path d="M14 4v10.54a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0Z"/>',
    ruler: '<path d="M21.3 8.7 8.7 21.3a1 1 0 0 1-1.4 0l-4.6-4.6a1 1 0 0 1 0-1.4L15.3 2.7a1 1 0 0 1 1.4 0l4.6 4.6a1 1 0 0 1 0 1.4Z"/><path d="m7.5 10.5 2 2"/><path d="m10.5 7.5 2 2"/><path d="m13.5 4.5 2 2"/><path d="m4.5 13.5 2 2"/>',
    alert: '<circle cx="12" cy="12" r="10"/><line x1="12" x2="12" y1="8" y2="12"/><line x1="12" x2="12.01" y1="16" y2="16"/>',
    barChart: '<line x1="12" x2="12" y1="20" y2="10"/><line x1="18" x2="18" y1="20" y2="4"/><line x1="6" x2="6" y1="20" y2="16"/>',
    fileText: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    save: '<path d="M15.2 3a2 2 0 0 1 1.4.6l3.8 3.8a2 2 0 0 1 .6 1.4V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M17 21v-7a1 1 0 0 0-1-1H8a1 1 0 0 0-1 1v7"/><path d="M7 3v4a1 1 0 0 0 1 1h7"/>',
    wheat: '<path d="M2 22 16 8"/><path d="M3.47 12.53 5 11l1.53 1.53a3.5 3.5 0 0 1 0 4.94L5 19l-1.53-1.53a3.5 3.5 0 0 1 0-4.94Z"/><path d="M7.47 8.53 9 7l1.53 1.53a3.5 3.5 0 0 1 0 4.94L9 15l-1.53-1.53a3.5 3.5 0 0 1 0-4.94Z"/><path d="M11.47 4.53 13 3l1.53 1.53a3.5 3.5 0 0 1 0 4.94L13 11l-1.53-1.53a3.5 3.5 0 0 1 0-4.94Z"/>'
  };

  function icon(name, size, cls) {
    var path = ICONS[name] || '';
    return '<svg xmlns="http://www.w3.org/2000/svg" width="' + (size || 20) + '" height="' + (size || 20) +
      '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" ' +
      'stroke-linecap="round" stroke-linejoin="round" class="' + (cls || '') + '" aria-hidden="true">' +
      path + '</svg>';
  }

  /* ---------------- HTML escaping ---------------- */

  function escapeHtml(value) {
    if (value === null || value === undefined) return '';
    return String(value)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  /* ---------------- Toasts ---------------- */

  var toastStack = null;

  function toast(message, kind, timeout) {
    if (!toastStack) {
      toastStack = document.createElement('div');
      toastStack.className = 'toast-stack no-print';
      toastStack.setAttribute('role', 'status');
      toastStack.setAttribute('aria-live', 'polite');
      document.body.appendChild(toastStack);
    }
    var el = document.createElement('div');
    el.className = 'toast ' + (kind || 'info');
    var ic = kind === 'error' ? 'alert' : (kind === 'success' ? 'checkCircle' : 'leaf');
    el.innerHTML = icon(ic, 18) + '<span>' + escapeHtml(message) + '</span>';
    toastStack.appendChild(el);

    window.setTimeout(function () {
      el.classList.add('leaving');
      window.setTimeout(function () {
        if (el.parentNode) el.parentNode.removeChild(el);
      }, 200);
    }, timeout || 3600);
  }

  /* ---------------- Confirm modal ---------------- */

  function confirmDialog(opts) {
    return new Promise(function (resolve) {
      var backdrop = document.createElement('div');
      backdrop.className = 'modal-backdrop no-print';
      backdrop.innerHTML =
        '<div class="modal" role="dialog" aria-modal="true">' +
        '<h3 class="modal-title">' + escapeHtml(opts.title || '') + '</h3>' +
        '<p class="modal-body">' + escapeHtml(opts.body || '') + '</p>' +
        '<div class="modal-actions">' +
        '<button class="btn btn-ghost" data-act="cancel">' + escapeHtml(opts.cancelText || I18n.t('cancel')) + '</button>' +
        '<button class="btn btn-danger" data-act="ok">' + escapeHtml(opts.okText || I18n.t('delete')) + '</button>' +
        '</div></div>';

      function close(result) {
        if (backdrop.parentNode) backdrop.parentNode.removeChild(backdrop);
        document.removeEventListener('keydown', onKey);
        resolve(result);
      }
      function onKey(e) { if (e.key === 'Escape') close(false); }

      backdrop.addEventListener('click', function (e) {
        if (e.target === backdrop) return close(false);
        var act = e.target.closest('[data-act]');
        if (!act) return;
        close(act.getAttribute('data-act') === 'ok');
      });
      document.addEventListener('keydown', onKey);
      document.body.appendChild(backdrop);
      backdrop.querySelector('[data-act="ok"]').focus();
    });
  }

  /* ---------------- Navbar / footer ---------------- */

  function renderNavbar(active) {
    var host = document.querySelector('[data-navbar]');
    if (!host) return;

    var authed = Api.auth.isAuthenticated();
    var links = '';

    if (authed) {
      links =
        '<button class="nav-link' + (active === 'analyze' ? ' active' : '') + '" data-nav="analysis.html">' +
        icon('flask', 16) + '<span class="label" data-i18n="analyze"></span></button>' +
        '<button class="nav-link' + (active === 'history' ? ' active' : '') + '" data-nav="history.html">' +
        icon('history', 16) + '<span class="label" data-i18n="history"></span></button>';
    } else {
      links =
        '<button class="nav-link" data-nav="login.html">' + icon('login', 16) +
        '<span class="label" data-i18n="login"></span></button>';
    }

    host.className = 'navbar no-print';
    host.innerHTML =
      '<div class="container navbar-inner">' +
      '<button class="brand" data-nav="' + (authed ? 'analysis.html' : 'index.html') + '">' +
      '<span class="brand-mark">' + icon('sprout', 18) + '</span>' +
      '<span><span class="brand-text" data-i18n="brand"></span>' +
      '<span class="brand-sub" data-i18n="brandSub"></span></span></button>' +
      '<div class="nav-links">' +
      '<button class="nav-link" data-langtoggle title="Language">' + icon('globe', 16) +
      '<span class="label" id="langLabel"></span></button>' +
      links +
      (authed
        ? '<button class="nav-link nav-link-danger" data-logout>' + icon('logout', 16) +
          '<span class="label" data-i18n="logout"></span></button>'
        : '<button class="nav-link" data-nav="signup.html">' + icon('userPlus', 16) +
          '<span class="label" data-i18n="signup"></span></button>') +
      '</div></div>';

    // renderNavbar runs again on every language change. The handler is
    // therefore bound only once, otherwise listeners would stack up and
    // a single click would fire the toggle repeatedly (en -> hi -> en),
    // leaving the language apparently stuck.
    if (!host.dataset.bound) {
      host.dataset.bound = '1';
      host.addEventListener('click', function (e) {
        var nav = e.target.closest('[data-nav]');
        if (nav) { window.location.href = nav.getAttribute('data-nav'); return; }

        if (e.target.closest('[data-langtoggle]')) {
          I18n.setLang(I18n.getLang() === 'en' ? 'hi' : 'en');
          updateLangLabel();
          return;
        }

        if (e.target.closest('[data-logout]')) {
          Api.logout().then(function () {
            window.location.href = 'index.html';
          });
        }
      });
    }

    updateLangLabel();
    I18n.apply(host);
  }

  function updateLangLabel() {
    var el = document.getElementById('langLabel');
    if (el) el.textContent = I18n.getLang() === 'en' ? 'EN' : 'हि';
  }

  function renderFooter() {
    var host = document.querySelector('[data-footer]');
    if (!host) return;
    host.className = 'footer no-print';
    host.innerHTML =
      '<div class="container footer-inner">' +
      '<div class="footer-brand"><span class="footer-mark">' + icon('leaf', 16) + '</span>' +
      '<span style="font-family:var(--font-display);font-weight:700" data-i18n="brand"></span></div>' +
      '<p class="footer-text" data-i18n="landingFooter"></p></div>';
    I18n.apply(host);
  }

  /* ==========================================================
     Combobox: searchable, scrollable, keyboard accessible,
     bottom-sheet on mobile. Used for Crop Type and Soil Type
     so the farmer can never type an unsupported value.
     ========================================================== */

  function Combobox(root, options) {
    this.root = root;
    this.opts = options || {};
    this.items = [];
    this.value = null;
    this.open = false;
    this.highlight = -1;
    this._build();
  }

  Combobox.prototype._build = function () {
    var self = this;
    var id = this.root.getAttribute('data-combo');

    this.root.classList.add('combo');
    this.root.innerHTML =
      '<div class="combo-backdrop" hidden></div>' +
      '<button type="button" class="combo-trigger is-placeholder" ' +
      'id="' + id + '" aria-haspopup="listbox" aria-expanded="false">' +
      '<span class="combo-value"></span>' +
      '<span class="chev">' + icon('chevronDown', 16) + '</span>' +
      '</button>' +
      '<div class="combo-panel" hidden>' +
      '<span class="combo-sheet-title"></span>' +
      '<div class="combo-search-wrap">' +
      '<input type="text" class="combo-search" autocomplete="off" ' +
      'aria-label="' + escapeHtml(this.opts.searchLabel || 'Search') + '">' +
      '</div>' +
      '<ul class="combo-list" role="listbox" tabindex="-1"></ul>' +
      '</div>';

    this.trigger = this.root.querySelector('.combo-trigger');
    this.valueEl = this.root.querySelector('.combo-value');
    this.panel = this.root.querySelector('.combo-panel');
    this.search = this.root.querySelector('.combo-search');
    this.list = this.root.querySelector('.combo-list');
    this.backdrop = this.root.querySelector('.combo-backdrop');
    this.sheetTitle = this.root.querySelector('.combo-sheet-title');

    this.trigger.addEventListener('click', function () { self.toggle(); });
    this.backdrop.addEventListener('click', function () { self.close(); });
    this.search.addEventListener('input', function () { self.render(); });

    this.trigger.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown' || e.key === 'Enter' || e.key === ' ') {
        e.preventDefault(); self.show();
      }
    });

    this.search.addEventListener('keydown', function (e) {
      var visible = self._visible();
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        self.highlight = Math.min(self.highlight + 1, visible.length - 1);
        self.render(true);
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        self.highlight = Math.max(self.highlight - 1, 0);
        self.render(true);
      } else if (e.key === 'Enter') {
        e.preventDefault();
        if (visible[self.highlight]) self.select(visible[self.highlight].value);
      } else if (e.key === 'Escape') {
        e.preventDefault(); self.close(); self.trigger.focus();
      } else if (e.key === 'Tab') {
        self.close();
      }
    });

    this.list.addEventListener('click', function (e) {
      var btn = e.target.closest('.combo-option');
      if (btn) self.select(btn.getAttribute('data-value'));
    });

    this._onDocClick = function (e) {
      if (self.open && !self.root.contains(e.target)) self.close();
    };
    document.addEventListener('mousedown', this._onDocClick);
  };

  Combobox.prototype.setItems = function (items) {
    this.items = items || [];
    this.render();
  };

  Combobox.prototype._visible = function () {
    var q = (this.search.value || '').trim().toLowerCase();
    if (!q) return this.items;
    return this.items.filter(function (it) {
      return it.label.toLowerCase().indexOf(q) !== -1;
    });
  };

  Combobox.prototype.render = function (keepHighlight) {
    var self = this;
    var visible = this._visible();

    if (!keepHighlight) {
      this.highlight = visible.length ? 0 : -1;
    }

    if (!visible.length) {
      this.list.innerHTML = '<li class="combo-empty">' +
        escapeHtml(I18n.t('noMatches')) + '</li>';
      return;
    }

    this.list.innerHTML = visible.map(function (it, i) {
      var selected = self.value === it.value;
      return '<li role="option" aria-selected="' + (selected ? 'true' : 'false') + '">' +
        '<button type="button" class="combo-option' +
        (selected ? ' selected' : '') + (i === self.highlight ? ' highlighted' : '') +
        '" data-value="' + escapeHtml(it.value) + '">' +
        '<span>' + escapeHtml(it.label) + '</span>' +
        (selected ? icon('check', 16) : '') +
        '</button></li>';
    }).join('');

    var hi = this.list.querySelector('.highlighted');
    if (hi && this.open) hi.scrollIntoView({ block: 'nearest' });
  };

  Combobox.prototype.show = function () {
    this.open = true;
    this.root.classList.add('open');
    this.panel.hidden = false;
    this.backdrop.hidden = false;
    this.trigger.setAttribute('aria-expanded', 'true');
    this.sheetTitle.textContent = this.opts.title || '';
    this.search.value = '';
    this.render();
    var self = this;
    window.setTimeout(function () { self.search.focus(); }, 30);
  };

  Combobox.prototype.close = function () {
    this.open = false;
    this.root.classList.remove('open');
    this.panel.hidden = true;
    this.backdrop.hidden = true;
    this.trigger.setAttribute('aria-expanded', 'false');
  };

  Combobox.prototype.toggle = function () {
    this.open ? this.close() : this.show();
  };

  Combobox.prototype.select = function (value) {
    var item = this.items.filter(function (i) { return i.value === value; })[0];
    if (!item) return;
    this.value = item.value;
    this.valueEl.textContent = item.label;
    this.trigger.classList.remove('is-placeholder');
    this.trigger.classList.remove('is-error');
    this.close();
    this.trigger.focus();
    if (this.opts.onChange) this.opts.onChange(item);
  };

  Combobox.prototype.getValue = function () { return this.value; };

  Combobox.prototype.reset = function () {
    this.value = null;
    this.valueEl.textContent = this.opts.placeholder || '';
    this.trigger.classList.add('is-placeholder');
    this.trigger.classList.remove('is-error');
  };

  Combobox.prototype.setPlaceholder = function (text) {
    this.opts.placeholder = text;
    if (!this.value) this.valueEl.textContent = text;
  };

  Combobox.prototype.markError = function (on) {
    this.trigger.classList.toggle('is-error', !!on);
  };

  /* ---------------- Page bootstrap ---------------- */

  /* Entry animations leave a transform on the element, which would
     become the containing block for any position:fixed child (the
     mobile bottom sheet). Once each animation ends we clear it. */
  function releaseAnimationTransforms(root) {
    (root || document).querySelectorAll('.animate-fade-up,.animate-scale-in,.animate-fade-in')
      .forEach(function (el) {
        el.addEventListener('animationend', function () {
          el.classList.add('anim-done');
        }, { once: true });
        // Safety net if the animation never fires (reduced motion, etc.)
        window.setTimeout(function () { el.classList.add('anim-done'); }, 1200);
      });
  }

  function initPage(active) {
    renderNavbar(active);
    renderFooter();
    I18n.apply();
    releaseAnimationTransforms();

    // Registered once per page load for the same reason as the navbar
    // click handler above.
    if (!document.body.dataset.langBound) {
      document.body.dataset.langBound = '1';
      document.addEventListener('languagechange', function () {
        renderNavbar(active);
        renderFooter();
        I18n.apply();
        releaseAnimationTransforms();
        document.dispatchEvent(new CustomEvent('page:relabel'));
      });
    }
  }

  window.UI = {
    icon: icon,
    releaseAnimationTransforms: releaseAnimationTransforms,
    escapeHtml: escapeHtml,
    toast: toast,
    confirm: confirmDialog,
    renderNavbar: renderNavbar,
    renderFooter: renderFooter,
    initPage: initPage,
    Combobox: Combobox
  };
})(window, document);
