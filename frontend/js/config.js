/* ==========================================================
   config.js  -  single source of truth for frontend config
   ==========================================================
   If the frontend is served by FastAPI itself (SERVE_FRONTEND=true)
   leave API_BASE_URL as '' so requests go to the same origin.
   If you serve the frontend separately (e.g. Live Server on :5500),
   set it to the FastAPI origin, e.g. 'http://127.0.0.1:8000'.
   ========================================================== */

window.APP_CONFIG = {
  // Same-origin by default. Change only if the API runs elsewhere.
  API_BASE_URL: '',

  // All API routes live under this prefix.
  API_PREFIX: '/api',

  // localStorage keys. The token is a real JWT issued by FastAPI;
  // it is NOT a substitute for authentication, just client storage.
  TOKEN_KEY: 'soil_auth_token',
  USER_KEY: 'soil_auth_user',
  LANG_KEY: 'soil_lang',

  // Key used to hand the freshly-computed result to result.html.
  RESULT_KEY: 'soil_current_result',

  // Minimum time the analysing animation is shown, in ms.
  // The real request usually finishes sooner; this keeps the
  // progress steps readable rather than flashing past.
  MIN_ANALYZING_MS: 1800,

  DEFAULT_LANG: 'en'
};
