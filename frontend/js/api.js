/* ==========================================================
   api.js  -  the ONLY place that calls fetch()
   ==========================================================
   Provides get/post/put/del plus auth and domain helpers.
   Handles JSON encoding, bearer tokens, network failures,
   422/401/503 and clean error messages for farmers.
   ========================================================== */

(function (window) {
  'use strict';

  var cfg = window.APP_CONFIG;

  function base() {
    return (cfg.API_BASE_URL || '') + cfg.API_PREFIX;
  }

  /* ---------------- token storage ---------------- */

  var Auth = {
    getToken: function () {
      try { return localStorage.getItem(cfg.TOKEN_KEY); } catch (e) { return null; }
    },
    getUser: function () {
      try {
        var raw = localStorage.getItem(cfg.USER_KEY);
        return raw ? JSON.parse(raw) : null;
      } catch (e) { return null; }
    },
    setSession: function (token, user) {
      try {
        localStorage.setItem(cfg.TOKEN_KEY, token);
        localStorage.setItem(cfg.USER_KEY, JSON.stringify(user || {}));
      } catch (e) { /* storage disabled */ }
    },
    clear: function () {
      try {
        localStorage.removeItem(cfg.TOKEN_KEY);
        localStorage.removeItem(cfg.USER_KEY);
        sessionStorage.removeItem(cfg.RESULT_KEY);
      } catch (e) { /* ignore */ }
    },
    isAuthenticated: function () { return !!Auth.getToken(); },

    /** Redirects to login if there is no token. */
    requireAuth: function () {
      if (!Auth.isAuthenticated()) {
        var here = window.location.pathname.split('/').pop() || 'index.html';
        window.location.replace('login.html?next=' + encodeURIComponent(here));
        return false;
      }
      return true;
    }
  };

  /* ---------------- error type ---------------- */

  function ApiError(message, status, payload) {
    this.name = 'ApiError';
    this.message = message;
    this.status = status || 0;
    this.payload = payload || null;
  }
  ApiError.prototype = Object.create(Error.prototype);

  /* ---------------- core request ---------------- */

  function request(method, path, body, options) {
    options = options || {};

    var headers = { 'Accept': 'application/json' };
    if (body !== undefined && body !== null) {
      headers['Content-Type'] = 'application/json';
    }

    var token = Auth.getToken();
    if (token && options.auth !== false) {
      headers['Authorization'] = 'Bearer ' + token;
    }

    var init = {
      method: method,
      headers: headers,
      body: body !== undefined && body !== null ? JSON.stringify(body) : undefined
    };

    return fetch(base() + path, init).then(function (response) {
      var contentType = response.headers.get('content-type') || '';
      var parse = contentType.indexOf('application/json') !== -1
        ? response.json().catch(function () { return null; })
        : response.text().catch(function () { return null; });

      return parse.then(function (payload) {
        if (response.ok) return payload;

        // Session expired or invalid -> clear and bounce to login.
        if (response.status === 401 && options.auth !== false) {
          Auth.clear();
          if (!options.noRedirect) {
            window.location.replace('login.html?expired=1');
          }
        }

        var detail = payload && payload.detail
          ? payload.detail
          : defaultMessage(response.status);

        throw new ApiError(detail, response.status, payload);
      });
    }, function () {
      // fetch itself rejected: offline, DNS failure, CORS, server down.
      throw new ApiError(
        'Could not reach the server. Please check your connection and try again.',
        0, null
      );
    });
  }

  function defaultMessage(status) {
    if (status === 400) return 'Some of the details you entered are not valid.';
    if (status === 401) return 'Please sign in to continue.';
    if (status === 403) return 'You do not have permission to do that.';
    if (status === 404) return 'We could not find what you were looking for.';
    if (status === 409) return 'That record already exists.';
    if (status === 422) return 'Please review the values you entered.';
    if (status === 503) return 'The service is temporarily unavailable. Please try again shortly.';
    if (status >= 500) return 'Something went wrong on our side. Please try again.';
    return 'Request failed. Please try again.';
  }

  /* ---------------- verbs ---------------- */

  var Api = {
    ApiError: ApiError,
    auth: Auth,

    get: function (p, o) { return request('GET', p, null, o); },
    post: function (p, b, o) { return request('POST', p, b, o); },
    put: function (p, b, o) { return request('PUT', p, b, o); },
    del: function (p, o) { return request('DELETE', p, null, o); },

    /* ---------- domain helpers ---------- */

    health: function () { return Api.get('/health', { auth: false, noRedirect: true }); },

    signup: function (payload) {
      return Api.post('/auth/signup', payload, { auth: false }).then(function (r) {
        Auth.setSession(r.access_token, r.user);
        return r;
      });
    },

    login: function (email, password) {
      return Api.post('/auth/login', { email: email, password: password }, { auth: false })
        .then(function (r) {
          Auth.setSession(r.access_token, r.user);
          return r;
        });
    },

    logout: function () {
      return Api.post('/auth/logout', {}, { noRedirect: true })
        .catch(function () { /* token may already be gone */ })
        .then(function () { Auth.clear(); });
    },

    me: function () { return Api.get('/auth/me'); },

    // Option lists come from the real encoders via FastAPI, so the
    // dropdowns can never drift out of sync with the model.
    crops: function () { return Api.get('/options/crops', { auth: false }); },
    soilTypes: function () { return Api.get('/options/soil-types', { auth: false }); },
    landUnits: function () { return Api.get('/options/land-units', { auth: false }); },

    analyze: function (payload) { return Api.post('/analysis', payload); },

    history: function (limit, offset) {
      return Api.get('/history?limit=' + (limit || 100) + '&offset=' + (offset || 0));
    },
    historyDetail: function (id) { return Api.get('/history/' + encodeURIComponent(id)); },
    historyDelete: function (id) { return Api.del('/history/' + encodeURIComponent(id)); }
  };

  window.Api = Api;
})(window);
