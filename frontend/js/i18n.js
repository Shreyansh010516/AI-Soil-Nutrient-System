/* ==========================================================
   i18n.js  -  English / Hindi
   ==========================================================
   The original project's bilingual support is preserved.
   Existing keys keep their original wording; new keys were
   added for the fields the finalized backend actually uses
   (temperature, humidity, soil moisture, crop type) and for
   the new result/history/print labels.

   Usage:
     data-i18n="key"            -> sets textContent
     data-i18n-placeholder="k"  -> sets placeholder
     data-i18n-title="k"        -> sets title
     I18n.t('key')              -> returns the string
   ========================================================== */

(function (window) {
  'use strict';

  var STRINGS = {
    en: {
      brand: 'AgriTech', brandSub: 'Soil Analyzer',
      home: 'Home', analyze: 'Analyze Soil', history: 'History',
      login: 'Login', signup: 'Create Account', logout: 'Logout',
      back: 'Back', cancel: 'Cancel', save: 'Save', delete: 'Delete',
      reset: 'Reset', print: 'Print Report', loading: 'Loading...',
      language: 'Language', english: 'English', hindi: 'हिन्दी',
      close: 'Close', confirm: 'Confirm', retry: 'Retry',

      landingHeroTitle: 'AI-Powered Soil Analysis for Smarter Farming',
      landingHeroSubtitle: 'Get instant fertilizer recommendations based on your soil nutrient profile. Make every acre more productive with data-driven decisions.',
      landingCtaPrimary: 'Start Analyzing',
      landingCtaSecondary: 'Create Free Account',
      landingFeature1Title: 'Nutrient Analysis',
      landingFeature1Desc: 'Nitrogen, phosphorus and potassium assessed against your crop\u2019s actual requirement.',
      landingFeature2Title: 'Fertilizer Recommendations',
      landingFeature2Desc: 'Precise, crop-relevant fertilizer doses calculated for your exact land area.',
      landingFeature3Title: 'History Tracking',
      landingFeature3Desc: 'Every analysis is saved to your account so you can track soil health over time.',
      landingFeature4Title: 'Printable Reports',
      landingFeature4Desc: 'Produce a clean, professional report you can print or keep for your records.',
      landingHowItWorks: 'How It Works',
      landingStep1: 'Enter Your Soil Data',
      landingStep1Desc: 'Select your crop and soil type, then enter NPK, weather readings and land size.',
      landingStep2: 'AI Analyzes Your Soil',
      landingStep2Desc: 'Trained machine learning models evaluate your soil against crop nutrient requirements.',
      landingStep3: 'Get Recommendations',
      landingStep3Desc: 'Receive nutrient-wise fertilizer quantities with organic alternatives.',
      landingStat1: '27 Crops', landingStat1Label: 'Supported',
      landingStat2: '12 Soil Types', landingStat2Label: 'Recognised',
      landingStat3: 'N-P-K', landingStat3Label: 'Analyzed',
      landingFooter: 'Empowering farmers with data-driven soil intelligence.',
      landingCaptionTitle: 'Data-Driven Decisions',
      landingCaptionSub: 'Optimize inputs, maximize yields',
      heroBadge: 'AI-Powered Soil Intelligence',

      loginTitle: 'Welcome Back',
      loginSubtitle: 'Sign in to continue analyzing your soil',
      signupTitle: 'Create Your Account',
      signupSubtitle: 'Start getting personalised fertilizer recommendations',
      fullName: 'Full Name', email: 'Email Address', phone: 'Phone (optional)',
      password: 'Password', confirmPassword: 'Confirm Password',
      loginBtn: 'Sign In', signupBtn: 'Create Account',
      noAccount: "Don't have an account?", haveAccount: 'Already have an account?',
      fillFields: 'Please fill in all required fields',
      passwordMismatch: 'Passwords do not match',
      passwordTooShort: 'Password must be at least 8 characters',
      invalidEmail: 'Please enter a valid email address',
      loginSuccess: 'Signed in successfully',
      accountCreated: 'Account created successfully',
      loggedOut: 'You have been signed out',
      sessionExpired: 'Your session expired. Please sign in again.',

      soilInputTitle: 'Soil Analysis',
      soilInputSubtitle: 'Enter your soil test results to get a personalised fertilizer recommendation',
      soilInputBadge: 'Soil Input Parameters',
      cropType: 'Crop Type', soilType: 'Soil Type',
      selectCrop: 'Select Crop Type', selectSoil: 'Select Soil Type',
      searchCrop: 'Search crops...', searchSoil: 'Search soil types...',
      noMatches: 'No matches found',
      nitrogen: 'Nitrogen (N)', phosphorus: 'Phosphorus (P)', potassium: 'Potassium (K)',
      temperature: 'Temperature', humidity: 'Humidity', soilMoisture: 'Soil Moisture',
      landSize: 'Land Size', landUnit: 'Land Unit',
      selectOption: 'Select...',
      analyzeBtn: 'Analyze',
      sectionCropSoil: 'Crop & Soil',
      sectionNutrients: 'Soil Nutrients',
      sectionConditions: 'Field Conditions',
      sectionLand: 'Land Details',
      unitKgHa: 'kg/ha', unitCelsius: '\u00B0C', unitPercent: '%',

      valRequired: 'This field is required',
      valSelectRequired: 'Please select an option',
      valPositive: 'Enter a valid positive number',
      valLandSize: 'Land size must be greater than 0',
      valRange: 'Value must be between {min} and {max}',
      valNumber: 'Please enter a number',

      analyzingTitle: 'Analyzing Your Soil',
      analyzingStep1: 'Checking your inputs...',
      analyzingStep2: 'Analyzing nutrient levels...',
      analyzingStep3: 'Finding the best fertilizer...',
      analyzingStep4: 'Generating your recommendation...',

      resultTitle: 'Recommendation Result',
      resultReportTitle: 'Soil Nutrient Analysis Report',
      resultSummary: 'Analysis Summary',
      resultCrop: 'Crop', resultLand: 'Land Size', resultDate: 'Analysis Date',
      resultNutrientAnalysis: 'Nutrient Analysis',
      resultRecommendedFertilizers: 'Recommended Fertilizers',
      organicAlternative: 'Organic Alternative',
      noFertilizerNeeded: 'No additional fertilizer required.',
      statusLow: 'Low', statusHigh: 'High', statusSufficient: 'Sufficient',
      newAnalysis: 'New Analysis',
      savedToHistory: 'Saved to your history',
      alreadySaved: 'This analysis is already saved in your history',
      backToForm: 'Back to Form',
      inputSummary: 'Your Inputs',

      historyTitle: 'Analysis History', historySubtitle: 'Your saved soil analyses',
      historyEmpty: 'No saved analyses yet. Run an analysis to see it here.',
      historyView: 'View',
      historyDeleteConfirm: 'Delete this analysis? This cannot be undone.',
      historyDeleteTitle: 'Delete Analysis',
      historyDeleted: 'Analysis deleted',
      historyLoadError: 'Could not load your history',
      startAnalysis: 'Start an Analysis',

      errGeneric: 'Something went wrong. Please try again.',
      errNetwork: 'Could not reach the server. Please check your connection.',
      errLoadOptions: 'Could not load the crop and soil lists. Please refresh the page.',
      notFoundTitle: 'Page Not Found',
      notFoundDesc: "The page you're looking for doesn't exist.",
      goHome: 'Go Home',
      poweredBy: 'AI Based Soil Nutrient Analysis and Fertilizer Recommendation System',
      printGenerated: 'Report generated on'
    },

    hi: {
      brand: 'एग्रीटेक', brandSub: 'मृदा विश्लेषक',
      home: 'होम', analyze: 'मृदा विश्लेषण', history: 'इतिहास',
      login: 'लॉगिन', signup: 'खाता बनाएं', logout: 'लॉगआउट',
      back: 'वापस', cancel: 'रद्द करें', save: 'सहेजें', delete: 'हटाएं',
      reset: 'रीसेट', print: 'रिपोर्ट प्रिंट करें', loading: 'लोड हो रहा है...',
      language: 'भाषा', english: 'English', hindi: 'हिन्दी',
      close: 'बंद करें', confirm: 'पुष्टि करें', retry: 'पुनः प्रयास करें',

      landingHeroTitle: 'स्मार्ट खेती के लिए एआई-आधारित मृदा विश्लेषण',
      landingHeroSubtitle: 'अपनी मृदा के पोषक तत्वों के आधार पर तुरंत उर्वरक सुझाव पाएं। डेटा-आधारित निर्णयों से हर एकड़ को अधिक उत्पादक बनाएं।',
      landingCtaPrimary: 'विश्लेषण शुरू करें',
      landingCtaSecondary: 'मुफ्त खाता बनाएं',
      landingFeature1Title: 'पोषक तत्व विश्लेषण',
      landingFeature1Desc: 'नाइट्रोजन, फॉस्फोरस और पोटेशियम का आपकी फसल की वास्तविक आवश्यकता से मूल्यांकन।',
      landingFeature2Title: 'उर्वरक सुझाव',
      landingFeature2Desc: 'आपके सटीक भूमि क्षेत्र के लिए गणना की गई फसल-संबंधी उर्वरक खुराक।',
      landingFeature3Title: 'इतिहास ट्रैकिंग',
      landingFeature3Desc: 'हर विश्लेषण आपके खाते में सहेजा जाता है ताकि आप मृदा स्वास्थ्य ट्रैक कर सकें।',
      landingFeature4Title: 'प्रिंट योग्य रिपोर्ट',
      landingFeature4Desc: 'एक साफ, पेशेवर रिपोर्ट बनाएं जिसे आप प्रिंट कर सकते हैं या रिकॉर्ड के लिए रख सकते हैं।',
      landingHowItWorks: 'यह कैसे काम करता है',
      landingStep1: 'अपना मृदा डेटा दर्ज करें',
      landingStep1Desc: 'अपनी फसल और मृदा प्रकार चुनें, फिर एनपीके, मौसम और भूमि आकार दर्ज करें।',
      landingStep2: 'एआई आपकी मृदा का विश्लेषण करता है',
      landingStep2Desc: 'प्रशिक्षित मशीन लर्निंग मॉडल आपकी मृदा का फसल पोषक आवश्यकताओं से मूल्यांकन करते हैं।',
      landingStep3: 'सुझाव पाएं',
      landingStep3Desc: 'जैविक विकल्पों के साथ पोषक-वार उर्वरक मात्रा प्राप्त करें।',
      landingStat1: '27 फसलें', landingStat1Label: 'समर्थित',
      landingStat2: '12 मृदा प्रकार', landingStat2Label: 'पहचाने गए',
      landingStat3: 'एन-पी-के', landingStat3Label: 'विश्लेषित',
      landingFooter: 'डेटा-आधारित मृदा बुद्धिमत्ता के साथ किसानों को सशक्त बनाना।',
      landingCaptionTitle: 'डेटा-आधारित निर्णय',
      landingCaptionSub: 'इनपुट अनुकूलित करें, उपज बढ़ाएं',
      heroBadge: 'एआई-संचालित मृदा बुद्धिमत्ता',

      loginTitle: 'वापसी पर स्वागत है',
      loginSubtitle: 'मृदा विश्लेषण जारी रखने के लिए साइन इन करें',
      signupTitle: 'अपना खाता बनाएं',
      signupSubtitle: 'व्यक्तिगत उर्वरक सुझाव पाना शुरू करें',
      fullName: 'पूरा नाम', email: 'ईमेल पता', phone: 'फ़ोन (वैकल्पिक)',
      password: 'पासवर्ड', confirmPassword: 'पासवर्ड की पुष्टि करें',
      loginBtn: 'साइन इन करें', signupBtn: 'खाता बनाएं',
      noAccount: 'खाता नहीं है?', haveAccount: 'पहले से खाता है?',
      fillFields: 'कृपया सभी आवश्यक फ़ील्ड भरें',
      passwordMismatch: 'पासवर्ड मेल नहीं खाते',
      passwordTooShort: 'पासवर्ड कम से कम 8 अक्षर का होना चाहिए',
      invalidEmail: 'कृपया एक वैध ईमेल पता दर्ज करें',
      loginSuccess: 'सफलतापूर्वक साइन इन किया गया',
      accountCreated: 'खाता सफलतापूर्वक बनाया गया',
      loggedOut: 'आप साइन आउट हो गए हैं',
      sessionExpired: 'आपका सत्र समाप्त हो गया। कृपया फिर से साइन इन करें।',

      soilInputTitle: 'मृदा विश्लेषण',
      soilInputSubtitle: 'व्यक्तिगत उर्वरक सुझाव पाने के लिए अपने मृदा परीक्षण परिणाम दर्ज करें',
      soilInputBadge: 'मृदा इनपुट पैरामीटर',
      cropType: 'फसल प्रकार', soilType: 'मृदा प्रकार',
      selectCrop: 'फसल प्रकार चुनें', selectSoil: 'मृदा प्रकार चुनें',
      searchCrop: 'फसल खोजें...', searchSoil: 'मृदा प्रकार खोजें...',
      noMatches: 'कोई मेल नहीं मिला',
      nitrogen: 'नाइट्रोजन (N)', phosphorus: 'फॉस्फोरस (P)', potassium: 'पोटेशियम (K)',
      temperature: 'तापमान', humidity: 'आर्द्रता', soilMoisture: 'मृदा नमी',
      landSize: 'भूमि क्षेत्र', landUnit: 'भूमि इकाई',
      selectOption: 'चुनें...',
      analyzeBtn: 'विश्लेषण करें',
      sectionCropSoil: 'फसल और मृदा',
      sectionNutrients: 'मृदा पोषक तत्व',
      sectionConditions: 'खेत की स्थिति',
      sectionLand: 'भूमि विवरण',
      unitKgHa: 'कि.ग्रा./हे.', unitCelsius: '\u00B0C', unitPercent: '%',

      valRequired: 'यह फ़ील्ड आवश्यक है',
      valSelectRequired: 'कृपया एक विकल्प चुनें',
      valPositive: 'एक वैध सकारात्मक संख्या दर्ज करें',
      valLandSize: 'भूमि क्षेत्र 0 से बड़ा होना चाहिए',
      valRange: 'मान {min} और {max} के बीच होना चाहिए',
      valNumber: 'कृपया एक संख्या दर्ज करें',

      analyzingTitle: 'आपकी मृदा का विश्लेषण हो रहा है',
      analyzingStep1: 'आपके इनपुट जांचे जा रहे हैं...',
      analyzingStep2: 'पोषक स्तरों का विश्लेषण हो रहा है...',
      analyzingStep3: 'सर्वोत्तम उर्वरक खोजा जा रहा है...',
      analyzingStep4: 'आपका सुझाव तैयार किया जा रहा है...',

      resultTitle: 'सुझाव परिणाम',
      resultReportTitle: 'मृदा पोषक विश्लेषण रिपोर्ट',
      resultSummary: 'विश्लेषण सारांश',
      resultCrop: 'फसल', resultLand: 'भूमि क्षेत्र', resultDate: 'विश्लेषण तिथि',
      resultNutrientAnalysis: 'पोषक तत्व विश्लेषण',
      resultRecommendedFertilizers: 'अनुशंसित उर्वरक',
      organicAlternative: 'जैविक विकल्प',
      noFertilizerNeeded: 'अतिरिक्त उर्वरक की आवश्यकता नहीं है।',
      statusLow: 'कम', statusHigh: 'अधिक', statusSufficient: 'पर्याप्त',
      newAnalysis: 'नया विश्लेषण',
      savedToHistory: 'आपके इतिहास में सहेजा गया',
      alreadySaved: 'यह विश्लेषण पहले से आपके इतिहास में सहेजा गया है',
      backToForm: 'फ़ॉर्म पर वापस',
      inputSummary: 'आपके इनपुट',

      historyTitle: 'विश्लेषण इतिहास', historySubtitle: 'आपके सहेजे गए मृदा विश्लेषण',
      historyEmpty: 'अभी तक कोई सहेजा गया विश्लेषण नहीं। विश्लेषण चलाएं।',
      historyView: 'देखें',
      historyDeleteConfirm: 'यह विश्लेषण हटाएं? इसे पूर्ववत नहीं किया जा सकता।',
      historyDeleteTitle: 'विश्लेषण हटाएं',
      historyDeleted: 'विश्लेषण हटाया गया',
      historyLoadError: 'आपका इतिहास लोड नहीं हो सका',
      startAnalysis: 'विश्लेषण शुरू करें',

      errGeneric: 'कुछ गलत हो गया। कृपया पुनः प्रयास करें।',
      errNetwork: 'सर्वर से संपर्क नहीं हो सका। कृपया अपना कनेक्शन जांचें।',
      errLoadOptions: 'फसल और मृदा सूची लोड नहीं हो सकी। कृपया पेज रीफ़्रेश करें।',
      notFoundTitle: 'पृष्ठ नहीं मिला',
      notFoundDesc: 'आप जो पृष्ठ ढूंढ रहे हैं वह मौजूद नहीं है।',
      goHome: 'होम पर जाएं',
      poweredBy: 'एआई आधारित मृदा पोषक विश्लेषण एवं उर्वरक सुझाव प्रणाली',
      printGenerated: 'रिपोर्ट तैयार की गई'
    }
  };

  var current = window.APP_CONFIG.DEFAULT_LANG;
  try {
    var stored = localStorage.getItem(window.APP_CONFIG.LANG_KEY);
    if (stored && STRINGS[stored]) current = stored;
  } catch (e) { /* storage disabled */ }

  function t(key, vars) {
    var dict = STRINGS[current] || STRINGS.en;
    var value = dict[key] !== undefined ? dict[key] : (STRINGS.en[key] !== undefined ? STRINGS.en[key] : key);
    if (vars) {
      Object.keys(vars).forEach(function (k) {
        value = value.replace(new RegExp('\\{' + k + '\\}', 'g'), vars[k]);
      });
    }
    return value;
  }

  function apply(root) {
    root = root || document;

    root.querySelectorAll('[data-i18n]').forEach(function (el) {
      el.textContent = t(el.getAttribute('data-i18n'));
    });
    root.querySelectorAll('[data-i18n-placeholder]').forEach(function (el) {
      el.setAttribute('placeholder', t(el.getAttribute('data-i18n-placeholder')));
    });
    root.querySelectorAll('[data-i18n-title]').forEach(function (el) {
      el.setAttribute('title', t(el.getAttribute('data-i18n-title')));
      el.setAttribute('aria-label', t(el.getAttribute('data-i18n-title')));
    });

    document.documentElement.setAttribute('lang', current);
  }

  function setLang(lang) {
    if (!STRINGS[lang]) return;
    current = lang;
    try { localStorage.setItem(window.APP_CONFIG.LANG_KEY, lang); } catch (e) { /* ignore */ }
    apply();
    document.dispatchEvent(new CustomEvent('languagechange', { detail: { lang: lang } }));
  }

  window.I18n = {
    t: t,
    apply: apply,
    setLang: setLang,
    getLang: function () { return current; },
    languages: [
      { code: 'en', native: 'English' },
      { code: 'hi', native: 'हिन्दी' }
    ]
  };
})(window);
