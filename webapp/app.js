/**
 * app.js — LuckyGuy Mini App
 * Lógica principal: detección IP, Telegram WebApp SDK, selector de país,
 * carga de casas de apuestas y guardado de preferencias.
 */

// ──────────────────────────────────────────────
// Datos embebidos (sin necesidad de petición extra)
// ──────────────────────────────────────────────

const COUNTRIES = {
  PE:{"name":"Perú","flag":"🇵🇪","currency_code":"PEN","currency_symbol":"S/","language":"es"},
  MX:{"name":"México","flag":"🇲🇽","currency_code":"MXN","currency_symbol":"$","language":"es"},
  CO:{"name":"Colombia","flag":"🇨🇴","currency_code":"COP","currency_symbol":"$","language":"es"},
  AR:{"name":"Argentina","flag":"🇦🇷","currency_code":"ARS","currency_symbol":"$","language":"es"},
  CL:{"name":"Chile","flag":"🇨🇱","currency_code":"CLP","currency_symbol":"$","language":"es"},
  EC:{"name":"Ecuador","flag":"🇪🇨","currency_code":"USD","currency_symbol":"$","language":"es"},
  BO:{"name":"Bolivia","flag":"🇧🇴","currency_code":"BOB","currency_symbol":"Bs","language":"es"},
  PY:{"name":"Paraguay","flag":"🇵🇾","currency_code":"PYG","currency_symbol":"₲","language":"es"},
  UY:{"name":"Uruguay","flag":"🇺🇾","currency_code":"UYU","currency_symbol":"$U","language":"es"},
  VE:{"name":"Venezuela","flag":"🇻🇪","currency_code":"USD","currency_symbol":"$","language":"es"},
  GT:{"name":"Guatemala","flag":"🇬🇹","currency_code":"GTQ","currency_symbol":"Q","language":"es"},
  HN:{"name":"Honduras","flag":"🇭🇳","currency_code":"HNL","currency_symbol":"L","language":"es"},
  SV:{"name":"El Salvador","flag":"🇸🇻","currency_code":"USD","currency_symbol":"$","language":"es"},
  NI:{"name":"Nicaragua","flag":"🇳🇮","currency_code":"NIO","currency_symbol":"C$","language":"es"},
  CR:{"name":"Costa Rica","flag":"🇨🇷","currency_code":"CRC","currency_symbol":"₡","language":"es"},
  PA:{"name":"Panamá","flag":"🇵🇦","currency_code":"USD","currency_symbol":"$","language":"es"},
  DO:{"name":"Rep. Dominicana","flag":"🇩🇴","currency_code":"DOP","currency_symbol":"RD$","language":"es"},
  CU:{"name":"Cuba","flag":"🇨🇺","currency_code":"CUP","currency_symbol":"$","language":"es"},
  BR:{"name":"Brasil","flag":"🇧🇷","currency_code":"BRL","currency_symbol":"R$","language":"pt"},
  ES:{"name":"España","flag":"🇪🇸","currency_code":"EUR","currency_symbol":"€","language":"es"},
  GB:{"name":"United Kingdom","flag":"🇬🇧","currency_code":"GBP","currency_symbol":"£","language":"en"},
  FR:{"name":"France","flag":"🇫🇷","currency_code":"EUR","currency_symbol":"€","language":"fr"},
  DE:{"name":"Germany","flag":"🇩🇪","currency_code":"EUR","currency_symbol":"€","language":"de"},
  IT:{"name":"Italy","flag":"🇮🇹","currency_code":"EUR","currency_symbol":"€","language":"en"},
  PT:{"name":"Portugal","flag":"🇵🇹","currency_code":"EUR","currency_symbol":"€","language":"pt"},
  NL:{"name":"Netherlands","flag":"🇳🇱","currency_code":"EUR","currency_symbol":"€","language":"en"},
  BE:{"name":"Belgium","flag":"🇧🇪","currency_code":"EUR","currency_symbol":"€","language":"fr"},
  SE:{"name":"Sweden","flag":"🇸🇪","currency_code":"SEK","currency_symbol":"kr","language":"en"},
  NO:{"name":"Norway","flag":"🇳🇴","currency_code":"NOK","currency_symbol":"kr","language":"en"},
  DK:{"name":"Denmark","flag":"🇩🇰","currency_code":"DKK","currency_symbol":"kr","language":"en"},
  FI:{"name":"Finland","flag":"🇫🇮","currency_code":"EUR","currency_symbol":"€","language":"en"},
  PL:{"name":"Poland","flag":"🇵🇱","currency_code":"PLN","currency_symbol":"zł","language":"en"},
  RO:{"name":"Romania","flag":"🇷🇴","currency_code":"RON","currency_symbol":"lei","language":"en"},
  GR:{"name":"Greece","flag":"🇬🇷","currency_code":"EUR","currency_symbol":"€","language":"en"},
  US:{"name":"United States","flag":"🇺🇸","currency_code":"USD","currency_symbol":"$","language":"en"},
  CA:{"name":"Canada","flag":"🇨🇦","currency_code":"CAD","currency_symbol":"$","language":"en"},
  AU:{"name":"Australia","flag":"🇦🇺","currency_code":"AUD","currency_symbol":"$","language":"en"},
  NZ:{"name":"New Zealand","flag":"🇳🇿","currency_code":"NZD","currency_symbol":"$","language":"en"},
  NG:{"name":"Nigeria","flag":"🇳🇬","currency_code":"NGN","currency_symbol":"₦","language":"en"},
  ZA:{"name":"South Africa","flag":"🇿🇦","currency_code":"ZAR","currency_symbol":"R","language":"en"},
  KE:{"name":"Kenya","flag":"🇰🇪","currency_code":"KES","currency_symbol":"Ksh","language":"en"},
  GH:{"name":"Ghana","flag":"🇬🇭","currency_code":"GHS","currency_symbol":"₵","language":"en"},
  OTHER:{"name":"Otro / Other","flag":"🌍","currency_code":"USD","currency_symbol":"$","language":"en"},
};

const LANGUAGES = {
  es:{name:"Español",flag:"🇪🇸"},
  en:{name:"English",flag:"🇬🇧"},
  pt:{name:"Português",flag:"🇧🇷"},
  fr:{name:"Français",flag:"🇫🇷"},
  de:{name:"Deutsch",flag:"🇩🇪"},
};

// URL del backend (misma origen si FastAPI sirve todo, o URL externa)
const API_BASE = window.location.origin;

// ──────────────────────────────────────────────
// Estado de la aplicación
// ──────────────────────────────────────────────
const state = {
  detectedCountry: "OTHER",
  selectedCountry: "OTHER",
  selectedLanguage: "es",
  initData: "",
  sportsbooks: [],
};

// ──────────────────────────────────────────────
// Telegram WebApp SDK
// ──────────────────────────────────────────────
const tg = window.Telegram?.WebApp;

function initTelegram() {
  if (!tg) {
    console.warn("Telegram WebApp SDK no disponible — modo desarrollo");
    return;
  }
  tg.ready();
  tg.expand(); // Forzar pantalla completa

  // Adaptar colores al tema de Telegram
  document.documentElement.style.setProperty(
    "--bg-deep",
    tg.themeParams?.bg_color || "#07070f"
  );

  // initData para autenticación en el backend
  state.initData = tg.initData || "";
}

// ──────────────────────────────────────────────
// Detección de país por IP
// ──────────────────────────────────────────────
async function detectCountryByIP() {
  try {
    // Primero intentamos con ipapi.co (gratuito, 1k/día)
    const res = await Promise.race([
      fetch("https://ipapi.co/json/", { signal: AbortSignal.timeout(4000) }),
      new Promise((_, rej) => setTimeout(() => rej(new Error("timeout")), 4000)),
    ]);
    if (!res.ok) throw new Error("ipapi fail");
    const data = await res.json();
    const code = data.country_code?.toUpperCase();
    if (code && COUNTRIES[code]) return code;
  } catch {
    // Fallback: ip-api.com
    try {
      const res = await fetch("https://ip-api.com/json/?fields=countryCode", {
        signal: AbortSignal.timeout(4000),
      });
      if (!res.ok) throw new Error("ip-api fail");
      const data = await res.json();
      const code = data.countryCode?.toUpperCase();
      if (code && COUNTRIES[code]) return code;
    } catch {
      console.warn("No se pudo detectar IP — usando fallback OTHER");
    }
  }
  return "OTHER";
}

// ──────────────────────────────────────────────
// Poblar select de países
// ──────────────────────────────────────────────
function populateCountrySelect(selectedCode) {
  const sel = document.getElementById("select-country");
  sel.innerHTML = "";

  // Orden: LATAM primero, luego Europa, luego resto
  const priority = [
    "PE","MX","CO","AR","CL","EC","BO","PY","UY","VE",
    "GT","HN","SV","NI","CR","PA","DO","CU","BR",
    "ES","GB","FR","DE","IT","PT","NL","BE","SE","NO","DK","FI","PL","RO","GR",
    "US","CA","AU","NZ","NG","ZA","KE","GH","OTHER",
  ];

  for (const code of priority) {
    const info = COUNTRIES[code];
    if (!info) continue;
    const opt = document.createElement("option");
    opt.value = code;
    opt.textContent = `${info.flag} ${info.name}`;
    if (code === selectedCode) opt.selected = true;
    sel.appendChild(opt);
  }
}

// ──────────────────────────────────────────────
// Actualizar UI de preview (moneda / idioma)
// ──────────────────────────────────────────────
function updatePreview(countryCode, langCode) {
  const country = COUNTRIES[countryCode] || COUNTRIES["OTHER"];
  const lang    = LANGUAGES[langCode]    || LANGUAGES["es"];

  document.getElementById("preview-currency-text").textContent =
    `${country.currency_code} (${country.currency_symbol})`;
  document.getElementById("preview-lang-text").textContent =
    `${lang.flag} ${lang.name}`;

  // Pequeña animación de feedback
  ["preview-currency","preview-lang-chip"].forEach(id => {
    const el = document.getElementById(id);
    el.classList.add("updated");
    setTimeout(() => el.classList.remove("updated"), 600);
  });
}

// ──────────────────────────────────────────────
// Cargar casas de apuestas desde el backend
// ──────────────────────────────────────────────
async function loadSportsbooks(countryCode) {
  const list = document.getElementById("sportsbooks-list");

  // Mostrar skeletons
  list.innerHTML = `
    <div class="sb-skeleton"></div>
    <div class="sb-skeleton"></div>
    <div class="sb-skeleton"></div>
  `;

  try {
    const res = await fetch(`${API_BASE}/api/sportsbooks/${countryCode}`, {
      signal: AbortSignal.timeout(5000),
    });
    if (!res.ok) throw new Error("API error");
    const data = await res.json();
    state.sportsbooks = data.sportsbooks || [];
    renderSportsbooks(state.sportsbooks, data);
  } catch {
    // Fallback con datos embebidos genéricos
    state.sportsbooks = getEmbeddedSportsbooks(countryCode);
    renderSportsbooks(state.sportsbooks, { country_name: COUNTRIES[countryCode]?.name, flag: COUNTRIES[countryCode]?.flag });
  }
}

function renderSportsbooks(books, meta) {
  const list = document.getElementById("sportsbooks-list");
  const countryName = meta?.country_name || COUNTRIES[state.selectedCountry]?.name || "";
  const flag        = meta?.flag         || COUNTRIES[state.selectedCountry]?.flag || "";

  document.getElementById("sb-country-name").textContent = countryName;
  document.getElementById("sb-flag").textContent = flag;

  if (!books.length) {
    list.innerHTML = `<p style="color:var(--text-muted);text-align:center;padding:20px 0">
      No hay casas disponibles para este país aún.</p>`;
    return;
  }

  list.innerHTML = books.map(bm => `
    <a class="sb-card" href="${bm.url}" target="_blank" rel="noopener noreferrer"
       aria-label="Registrarse en ${bm.name}">
      <div class="sb-logo">${bm.logo}</div>
      <div class="sb-info">
        <p class="sb-name">${bm.name}</p>
        <p class="sb-bonus">${bm.bonus}</p>
      </div>
      <span class="sb-arrow">↗</span>
    </a>
  `).join("");
}

// Datos embebidos para fallback (subset de los más populares)
function getEmbeddedSportsbooks(code) {
  const LATAM = ["PE","MX","CO","AR","CL","EC","BO","PY","UY","VE","GT","HN","SV","NI","CR","PA","DO","CU"];
  if (LATAM.includes(code)) {
    return [
      {name:"Bet365",  url:"https://www.bet365.com", bonus:"Bono de bienvenida", logo:"🎯"},
      {name:"1xBet",   url:"https://1xbet.com/es",   bonus:"100% primer depósito",logo:"🏆"},
      {name:"Betsson", url:"https://www.betsson.com", bonus:"100% hasta $200",   logo:"⭐"},
      {name:"Betway",  url:"https://www.betway.com",  bonus:"100% hasta $100",   logo:"🌊"},
    ];
  }
  return [
    {name:"Bet365",      url:"https://www.bet365.com",  bonus:"Welcome bonus",     logo:"🎯"},
    {name:"1xBet",       url:"https://1xbet.com",       bonus:"100% first deposit",logo:"🏆"},
    {name:"William Hill",url:"https://williamhill.com", bonus:"Free bets",         logo:"👑"},
  ];
}

// ──────────────────────────────────────────────
// Guardar preferencias en el backend
// ──────────────────────────────────────────────
async function savePreferences() {
  const country  = state.selectedCountry;
  const language = state.selectedLanguage;
  const countryInfo = COUNTRIES[country] || COUNTRIES["OTHER"];

  const payload = {
    init_data:       state.initData,
    country:         country,
    language:        language,
    currency_code:   countryInfo.currency_code,
    currency_symbol: countryInfo.currency_symbol,
  };

  const res = await fetch(`${API_BASE}/api/preferences`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal: AbortSignal.timeout(8000),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Error del servidor");
  }

  return res.json();
}

// ──────────────────────────────────────────────
// Navegación entre pantallas
// ──────────────────────────────────────────────
function showScreen(id) {
  document.querySelectorAll(".screen").forEach(s => s.classList.add("hidden"));
  const target = document.getElementById(id);
  target.classList.remove("hidden");
  // Re-trigger animation
  target.style.animation = "none";
  target.offsetHeight; // reflow
  target.style.animation = "";
}

// ──────────────────────────────────────────────
// Main
// ──────────────────────────────────────────────
async function main() {
  initTelegram();
  showScreen("screen-loading");

  // Detectar país por IP
  const loaderText = document.getElementById("loader-text");
  loaderText.textContent = "Detectando tu ubicación…";
  const detected = await detectCountryByIP();

  state.detectedCountry = detected;
  state.selectedCountry = detected;
  state.selectedLanguage = COUNTRIES[detected]?.language || "es";

  // Actualizar detect card
  const countryInfo = COUNTRIES[detected] || COUNTRIES["OTHER"];
  document.getElementById("detect-flag").textContent = countryInfo.flag;
  document.getElementById("detect-country-name").textContent = countryInfo.name;
  document.getElementById("detect-chip").textContent =
    detected !== "OTHER" ? "✓ Detectado por IP" : "⚠ No detectado";

  // Poblar select
  populateCountrySelect(detected);
  const langSel = document.getElementById("select-language");
  langSel.value = state.selectedLanguage;

  // Preview inicial
  updatePreview(detected, state.selectedLanguage);

  // Mostrar pantalla 2
  showScreen("screen-confirm");

  // ── Event listeners ──────────────────────────────────────

  // Cambio de país
  document.getElementById("select-country").addEventListener("change", e => {
    state.selectedCountry = e.target.value;
    const info = COUNTRIES[state.selectedCountry] || COUNTRIES["OTHER"];
    state.selectedLanguage = info.language;
    document.getElementById("select-language").value = state.selectedLanguage;

    // Actualizar detect card
    document.getElementById("detect-flag").textContent = info.flag;
    document.getElementById("detect-country-name").textContent = info.name;
    document.getElementById("detect-chip").textContent =
      state.selectedCountry === state.detectedCountry ? "✓ Detectado por IP" : "✎ Seleccionado";
    document.getElementById("detect-chip").className =
      "chip " + (state.selectedCountry === state.detectedCountry ? "chip-green" : "chip-gold");

    updatePreview(state.selectedCountry, state.selectedLanguage);
  });

  // Cambio de idioma
  document.getElementById("select-language").addEventListener("change", e => {
    state.selectedLanguage = e.target.value;
    updatePreview(state.selectedCountry, state.selectedLanguage);
  });

  // Botón "Ver casas de apuestas"
  document.getElementById("btn-next").addEventListener("click", async () => {
    showScreen("screen-sportsbooks");
    await loadSportsbooks(state.selectedCountry);
  });

  // Botón "Volver"
  document.getElementById("btn-back").addEventListener("click", () => {
    showScreen("screen-confirm");
  });

  // Botón "Confirmar y Continuar"
  document.getElementById("btn-confirm").addEventListener("click", async () => {
    const btnText    = document.getElementById("btn-confirm-text");
    const btnSpinner = document.getElementById("btn-spinner");
    const btnConfirm = document.getElementById("btn-confirm");

    btnConfirm.disabled = true;
    btnText.textContent = "Guardando…";
    btnSpinner.classList.remove("hidden");

    try {
      await savePreferences();

      // Mostrar pantalla de éxito
      const info = COUNTRIES[state.selectedCountry] || COUNTRIES["OTHER"];
      const lang = LANGUAGES[state.selectedLanguage] || LANGUAGES["en"];

      document.getElementById("success-country-chip").textContent =
        `${info.flag} ${info.name}`;
      document.getElementById("success-currency-chip").textContent =
        `💰 ${info.currency_code} (${info.currency_symbol})`;
      document.getElementById("success-lang-chip").textContent =
        `${lang.flag} ${lang.name}`;

      showScreen("screen-success");

    } catch (err) {
      console.error("Error guardando preferencias:", err);
      btnText.textContent = "✅ Confirmar y Continuar";
      btnSpinner.classList.add("hidden");
      btnConfirm.disabled = false;

      // Toast de error simple
      const toast = document.createElement("div");
      toast.textContent = "⚠️ Error al guardar. Intenta de nuevo.";
      Object.assign(toast.style, {
        position:"fixed", bottom:"24px", left:"50%",
        transform:"translateX(-50%)",
        background:"rgba(239,68,68,0.9)", color:"#fff",
        padding:"12px 20px", borderRadius:"12px",
        fontSize:"0.85rem", fontFamily:"var(--font)",
        zIndex:"9999", whiteSpace:"nowrap",
      });
      document.body.appendChild(toast);
      setTimeout(() => toast.remove(), 3000);
    }
  });

  // Botón "Cerrar" en pantalla de éxito
  document.getElementById("btn-close").addEventListener("click", () => {
    if (tg) {
      tg.close();
    } else {
      window.close();
    }
  });
}

// Arrancar
document.addEventListener("DOMContentLoaded", main);
