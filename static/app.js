const MIN_CLIP_SEG = 30;
const MAX_CLIP_SEG = 180;

const DEFAULT_VOICE_COLORS = ["#ffffff", "#22d3ee", "#4edea3", "#f472b6"];

function defaultSpeakerStyles() {
  return {
    0: { color: DEFAULT_VOICE_COLORS[0], font: "" },
    1: { color: DEFAULT_VOICE_COLORS[1], font: "" },
    2: { color: DEFAULT_VOICE_COLORS[2], font: "" },
    3: { color: DEFAULT_VOICE_COLORS[3], font: "" },
  };
}

// Catálogo de 63 fuentes (53 Google Fonts OFL/Apache libres para web comercial + 10 clásicas de sistema)
const FUENTES_CATALOGO = [
  "Montserrat", "Poppins", "Bebas Neue", "Anton", "Oswald", "Inter", "Plus Jakarta Sans",
  "Roboto", "Rubik", "Archivo Black", "Bangers", "Bungee", "Fredoka", "Space Grotesk",
  "Syne", "Kanit", "Outfit", "DM Sans", "Manrope", "Sora", "Raleway", "Playfair Display",
  "Cinzel", "Abril Fatface", "Righteous", "Permanent Marker", "Luckiest Guy",
  "Press Start 2P", "Orbitron", "Chakra Petch", "Teko", "Barlow Condensed", "Fjalla One",
  "Titan One", "Lilita One", "Boogaloo", "Caveat", "Pacifico", "Lobster", "Russo One",
  "Silkscreen", "JetBrains Mono", "Merriweather", "Lora", "Work Sans", "Nunito",
  "Quicksand", "Comfortaa", "Josefin Sans", "Exo 2", "Rajdhani", "Creepster", "Black Ops One",
  "Arial Black", "Impact", "Georgia", "Arial", "Consolas", "Comic Sans MS",
  "Trebuchet MS", "Verdana", "Times New Roman", "Tahoma",
];

const ESTILOS_CATALOGO = [
  { id: "dinamico", nombre: "Dinámico", desc: "Pop cinético amarillo", fuente: "Arial Black", tamano: 64, color: "#facc15", color_activo: "#ffffff", contorno: 4, sombra: 2, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 4 },
  { id: "hormozi", nombre: "Hormozi", desc: "Palabra activa resaltada", fuente: "Impact", tamano: 74, color: "#ffffff", color_activo: "#22d3ee", contorno: 5, sombra: 3, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: true, negrita: true, max_palabras_linea: 3 },
  { id: "bounce_pop", nombre: "Bounce Pop", desc: "Rebote elástico por palabra", fuente: "Montserrat", tamano: 66, color: "#ffffff", color_activo: "#facc15", contorno: 5, sombra: 3, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 3 },
  { id: "zoom_punch", nombre: "Zoom Punch", desc: "Golpe zoom-in por palabra", fuente: "Anton", tamano: 74, color: "#ffffff", color_activo: "#fde047", contorno: 6, sombra: 3, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: true, negrita: true, max_palabras_linea: 3 },
  { id: "glitch_cyber", nombre: "Glitch Cyber", desc: "Neón cian/rosa + giro", fuente: "Orbitron", tamano: 56, color: "#22d3ee", color_activo: "#f472b6", contorno: 4, sombra: 3, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 3 },
  { id: "wave_rgb", nombre: "Wave RGB", desc: "Palabra activa multicolor", fuente: "Rubik", tamano: 64, color: "#ffffff", color_activo: "#4edea3", contorno: 5, sombra: 2, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 4 },
  { id: "highlight_pill", nombre: "Brillo Esmeralda", desc: "Halo verde en palabra activa", fuente: "Plus Jakarta Sans", tamano: 62, color: "#ffffff", color_activo: "#4edea3", contorno: 4, sombra: 2, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 3 },
  { id: "mrbeast_bold", nombre: "Mega Punch", desc: "Inclinación alterna + trazo", fuente: "Bangers", tamano: 74, color: "#ffffff", color_activo: "#fde047", contorno: 6, sombra: 4, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: true, negrita: true, max_palabras_linea: 3 },
  { id: "arcade_pixel", nombre: "Arcade 8-Bit", desc: "Retro pixel dinámico", fuente: "Press Start 2P", tamano: 42, color: "#fde047", color_activo: "#22d3ee", contorno: 4, sombra: 2, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: true, negrita: true, max_palabras_linea: 3 },
  { id: "horror_shake", nombre: "Tensión / Susto", desc: "Temblor rojo hardcore", fuente: "Creepster", tamano: 68, color: "#ffffff", color_activo: "#ef4444", contorno: 5, sombra: 4, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 4 },
  { id: "comic_slam", nombre: "Cómic Slam", desc: "Golpe estilo cómic", fuente: "Luckiest Guy", tamano: 66, color: "#fff9c4", color_activo: "#f472b6", contorno: 5, sombra: 3, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: true, negrita: true, max_palabras_linea: 3 },
  { id: "minimal_blur", nombre: "Reveal Blur", desc: "Enfoque suave moderno", fuente: "Outfit", tamano: 60, color: "#ffffff", color_activo: "#adc6ff", contorno: 3, sombra: 2, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 4 },
  { id: "podcast_pro", nombre: "Podcast Pro", desc: "Caja limpia + acento vivo", fuente: "Inter", tamano: 56, color: "#ffffff", color_activo: "#4edea3", contorno: 9, sombra: 0, fondo_color: "#0f172a", fondo_opacidad: 80, mayusculas: false, negrita: true, max_palabras_linea: 4 },
  { id: "caja", nombre: "Caja Pill", desc: "Fondo sólido legible", fuente: "Arial Black", tamano: 58, color: "#ffffff", color_activo: "#fde047", contorno: 10, sombra: 0, fondo_color: "#0f172a", fondo_opacidad: 80, mayusculas: false, negrita: true, max_palabras_linea: 4 },
  { id: "karaoke", nombre: "Karaoke", desc: "Barrido progresivo", fuente: "Arial Black", tamano: 64, color: "#38bdf8", color_activo: "#ffffff", contorno: 4, sombra: 2, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 4 },
  { id: "pop", nombre: "Pop Rebote", desc: "Escala con rebote rápido", fuente: "Arial Black", tamano: 66, color: "#facc15", color_activo: "#ffffff", contorno: 5, sombra: 3, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 4 },
  { id: "typer", nombre: "Máquina Typer", desc: "Aparece palabra a palabra", fuente: "Consolas", tamano: 58, color: "#6ee7b7", color_activo: "#ffffff", contorno: 3, sombra: 2, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 4 },
  { id: "neon", nombre: "Neón Glow", desc: "Brillo neón nocturno", fuente: "Arial Black", tamano: 62, color: "#f472b6", color_activo: "#fef08a", contorno: 5, sombra: 4, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 4 },
  { id: "limpio", nombre: "Limpio", desc: "Minimalista nítido", fuente: "Arial", tamano: 58, color: "#ffffff", color_activo: "#e2e8f0", contorno: 3, sombra: 2, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 5 },
  { id: "impacto", nombre: "Impacto", desc: "Bloque grueso naranja", fuente: "Impact", tamano: 72, color: "#fb923c", color_activo: "#ffffff", contorno: 5, sombra: 3, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: true, negrita: true, max_palabras_linea: 3 },
  { id: "sunset", nombre: "Sunset", desc: "Tono cálido gamer", fuente: "Arial Black", tamano: 66, color: "#fb923c", color_activo: "#fde047", contorno: 4, sombra: 2, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 4 },
  { id: "crafty", nombre: "Crafty", desc: "Estilo casual divertido", fuente: "Comic Sans MS", tamano: 62, color: "#60a5fa", color_activo: "#fde047", contorno: 5, sombra: 3, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 4 },
  { id: "storytelling", nombre: "Storytelling", desc: "Itálica + brillo rojo viral", fuente: "Georgia", tamano: 60, color: "#ffffff", color_activo: "#ef4444", contorno: 3, sombra: 4, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, italica: true, max_palabras_linea: 2 },
  { id: "editorial", nombre: "Editorial", desc: "Limpio alto contraste", fuente: "Arial Black", tamano: 58, color: "#f8fafc", color_activo: "#ef4444", contorno: 3, sombra: 2, fondo_color: "#090d16", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 3 },
  { id: "marca", nombre: "Marca Pro", desc: "Elegante con acento", fuente: "Georgia", tamano: 60, color: "#ffffff", color_activo: "#4edea3", contorno: 3, sombra: 2, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 3 },
  { id: "minecraft", nombre: "Minecraft", desc: "Estética blocky clásica", fuente: "Righteous", tamano: 58, color: "#fde047", color_activo: "#ffffff", contorno: 5, sombra: 3, fondo_color: "#0f172a", fondo_opacidad: 0, mayusculas: false, negrita: true, max_palabras_linea: 4 },
];

const state = {
  project: null,
  activeClipId: null,
  perfiles: {},
  estiloDefecto: "dinamico",
  estilosCustom: {},
  appConfig: {},
  videoW: 1920,
  videoH: 1080,
  videoDuration: 3600,
  browserPlayable: true,
  fallbackImg: new Image(),
  hasFallbackImg: false,
  camBox: { x: 12, y: 632, w: 600, h: 410 },
  gameBox: { x: 0, y: 0, w: 1920, h: 1080 },
  dragCrop: null,
  dragSubBox: null,
  saveTimer: null,
  analysisPoller: null,
  renderPoller: null,
  rafId: null,
  mmImageCache: {},
  mmMusicAudio: new Audio(),
  mmLastRelT: 0,
  mmSfxFired: new Set(),
  filtroTipo: "todos",
  appMode: "shorts",
  activeRecapSceneId: null,
  recapPoller: null,
  recapPlanPoller: null,
  recapAutoPlay: true,
  recapLastSceneAdvanceMs: 0,
  recapTransitionFX: null,
  recapLastFrameCanvas: null,
  recapBufferCanvas: null,
  recapForceAdvanceOnce: false,
  recapOverlayBoxes: [],
  gameProfiles: {},
  showSafeZones916: false,
  vodZoomSpanSec: 0,
  vodViewStart: 0,
  timelineMode: "range",
  selectedLayer: null,
  dragCanvasItem: null,
  canvasOverlayBoxes: [],
  user: null,
  plans: {},
  socialProviders: {},
  oauthConfigured: {},
  authMode: "login",
  proyectosCache: [],
  proyectosDropdownFilter: "all",
  shareSelectedProvider: "",
  twitchVodsCache: [],
  twitchVideoType: "videos",
  viroVariantSeed: 0,
  headless: false,
  billingEnforced: false,
  uploadChunkSize: 8 * 1024 * 1024,
  uploadIsShortClip: false,
};

function fmtSeg(seg) {
  const s = Math.max(0, Math.floor(Number(seg) || 0));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}

function fmtMMSS(seg) {
  const s = Math.max(0, Number(seg) || 0);
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}

function fmtSegDec(seg) {
  const s = Math.max(0, Number(seg) || 0);
  const m = Math.floor(s / 60);
  const sec = (s % 60).toFixed(2).padStart(5, "0");
  return `${String(m).padStart(2, "0")}:${sec}`;
}

function parseTiempo(txt) {
  const clean = String(txt || "").trim();
  if (/^\d+(\.\d+)?$/.test(clean)) return Math.max(0, Number(clean));
  const parts = clean.split(":").map(Number);
  if (parts.length === 3 && parts.every((n) => !Number.isNaN(n))) {
    return Math.max(0, parts[0] * 3600 + parts[1] * 60 + parts[2]);
  }
  if (parts.length === 2 && parts.every((n) => !Number.isNaN(n))) {
    return Math.max(0, parts[0] * 60 + parts[1]);
  }
  return 0;
}

function parseCropStr(str, fallback) {
  const p = String(str || "").split(":").map(Number);
  if (p.length === 4 && p.every((n) => !Number.isNaN(n))) {
    return { w: Math.max(40, p[0]), h: Math.max(40, p[1]), x: Math.max(0, p[2]), y: Math.max(0, p[3]) };
  }
  return { ...fallback };
}

function boxToCropStr(b) {
  return `${Math.round(b.w)}:${Math.round(b.h)}:${Math.round(b.x)}:${Math.round(b.y)}`;
}

function activeClip() {
  if (!state.project || !Array.isArray(state.project.clips)) return null;
  return state.project.clips.find((c) => c.id === state.activeClipId) || null;
}

function currentStyleId() {
  const clip = activeClip();
  return (clip && clip.settings && clip.settings.estilo) || state.estiloDefecto || "dinamico";
}

function getEffectiveStyleProps(styleId) {
  const base = ESTILOS_CATALOGO.find((e) => e.id === styleId) || ESTILOS_CATALOGO[0];
  const custom = state.estilosCustom[styleId] || {};
  return { ...base, ...custom };
}

function abrirModal(id) {
  document.getElementById(id).classList.remove("hidden");
  if (id === "modalVideo") cargarListaProyectos();
}

function cerrarModal(id) {
  document.getElementById(id).classList.add("hidden");
}

function cambiarTabInspector(tab) {
  const map = {
    ajustar: ["tabBtnAjustar", "paneAjustar"],
    encuadre: ["tabBtnEncuadre", "paneEncuadre"],
    subtitulos: ["tabBtnSubtitulos", "paneSubtitulos"],
    transcripcion: ["tabBtnTranscripcion", "paneTranscripcion"],
    multimedia: ["tabBtnMultimedia", "paneMultimedia"],
  };
  Object.entries(map).forEach(([k, [btnId, paneId]]) => {
    document.getElementById(btnId).classList.toggle("active", k === tab);
    document.getElementById(paneId).classList.toggle("active", k === tab);
  });
  if (tab === "transcripcion") renderListaTranscripcion();
  if (tab === "multimedia") renderPanelMultimedia();
}

function ajustarProporcionesStage() {
  const stage = document.querySelector(".stage-container");
  const card916 = document.getElementById("cardPreview916");
  const cardCrop = document.getElementById("cardCrop169");
  const canvas916 = document.getElementById("preview916");
  const canvas169 = document.getElementById("lienzo");
  if (!stage || !card916 || !cardCrop || !canvas916 || !canvas169) return;

  const availW = stage.clientWidth;
  const availH = stage.clientHeight;
  if (availW <= 0 || availH <= 0) return;

  const modo = state.vistaCentralModo || "both";
  const h1 = card916.querySelector(".stage-card-head")?.offsetHeight || 24;
  const h2 = cardCrop.querySelector(".stage-card-head")?.offsetHeight || 24;
  const t1 = card916.querySelector(".stage-card-hint")?.offsetHeight || 16;
  const t2 = cardCrop.querySelector(".stage-card-hint")?.offsetHeight || 16;
  const chromeH = Math.max(h1, h2) + Math.max(t1, t2) + 34;
  const cardPadW = 20; // p-2 (16px) + bordes + margen interno

  const srcRatio = Math.max(0.45, Math.min(2.4, (state.videoW || 1280) / Math.max(1, state.videoH || 720)));
  const targetBw = srcRatio < 1 ? 540 : 1280;
  const targetBh = Math.max(360, Math.round(targetBw / srcRatio));
  if (canvas169.width !== targetBw || canvas169.height !== targetBh) {
    canvas169.width = targetBw;
    canvas169.height = targetBh;
  }

  if (modo === "both") {
    const gap = 12;
    const maxWTotal = Math.max(220, availW - (cardPadW * 2 + gap));
    const maxH = Math.max(120, availH - chromeH);
    const ratioSum = (9 / 16) + srcRatio;
    const sharedH = Math.max(110, Math.floor(Math.min(maxH, maxWTotal / ratioSum)));
    const w916 = Math.round((sharedH * 9) / 16);
    const wSrc = Math.round(sharedH * srcRatio);

    canvas916.style.width = `${w916}px`;
    canvas916.style.height = `${sharedH}px`;
    canvas169.style.width = `${wSrc}px`;
    canvas169.style.height = `${sharedH}px`;

    card916.style.width = `${w916 + cardPadW}px`;
    cardCrop.style.width = `${wSrc + cardPadW}px`;
    card916.style.height = "";
    cardCrop.style.height = "";
  } else if (modo === "916") {
    const maxH = Math.max(160, availH - chromeH);
    const maxW = Math.max(120, availW - cardPadW);
    const h916 = Math.floor(Math.min(maxH, (maxW * 16) / 9));
    const w916 = Math.round((h916 * 9) / 16);

    canvas916.style.width = `${w916}px`;
    canvas916.style.height = `${h916}px`;
    card916.style.width = `${w916 + cardPadW}px`;
    card916.style.height = "";
  } else {
    const maxH = Math.max(160, availH - chromeH);
    const maxW = Math.max(220, availW - cardPadW);
    const hSrc = Math.floor(Math.min(maxH, maxW / srcRatio));
    const wSrc = Math.round(hSrc * srcRatio);

    canvas169.style.width = `${wSrc}px`;
    canvas169.style.height = `${hSrc}px`;
    cardCrop.style.width = `${wSrc + cardPadW}px`;
    cardCrop.style.height = "";
  }
}

function cambiarModoVistaCentral(modo) {
  state.vistaCentralModo = modo;
  document.getElementById("btnView916").classList.toggle("active", modo === "916");
  document.getElementById("btnViewCrop").classList.toggle("active", modo === "crop");
  document.getElementById("btnViewBoth").classList.toggle("active", modo === "both");

  const card916 = document.getElementById("cardPreview916");
  const cardCrop = document.getElementById("cardCrop169");
  if (modo === "916") {
    card916.style.display = "flex";
    cardCrop.classList.remove("visible");
  } else if (modo === "crop") {
    card916.style.display = "none";
    cardCrop.classList.add("visible");
    if (!state.browserPlayable && !state.hasFallbackImg) cargarFrameActual();
  } else {
    card916.style.display = "flex";
    cardCrop.classList.add("visible");
  }
  requestAnimationFrame(ajustarProporcionesStage);
}

async function initApp() {
  try {
    const res = await fetch("/api/estado");
    const data = await res.json();
    state.perfiles = data.perfiles || {};
    state.estiloDefecto = data.estilo_defecto || "dinamico";
    state.estilosCustom = data.estilos_custom || {};
    state.appConfig = data.config || {};
    state.gameProfiles = data.game_profiles || {};
    llenarConfigModal();
    llenarSelectPerfiles();
    llenarSelectFuentes();
    llenarSelectoresJuego();
    renderCatalogoEstilos();
    cambiarModoVistaCentral("both");
    setupVodPlayheadScrub();
    setupRecapCanvasFocus();
    window.addEventListener("resize", ajustarProporcionesStage);
    const stageEl = document.querySelector(".stage-container");
    if (stageEl && typeof ResizeObserver !== "undefined") {
      new ResizeObserver(() => ajustarProporcionesStage()).observe(stageEl);
    }
    await cargarListaProyectos();
    await cargarEstadoAuth();
    await cargarOAuthClients();

    const qsInit = new URLSearchParams(window.location.search || "");
    if (qsInit.get("open_feedback") === "1") {
      abrirModalFeedback("bug");
    } else if (qsInit.get("open_faq") === "1") {
      abrirModalLegal("faq");
    }

    if (data.analisis && data.analisis.running) {
      monitorearAnalisis();
    }
  } catch (e) {
    console.error("Error inicializando app:", e);
  }
  iniciarLoopPreview();
}

function llenarSelectFuentes() {
  const sel = document.getElementById("propFuente");
  if (!sel) return;
  const prev = sel.value || "Arial Black";
  sel.innerHTML = "";
  FUENTES_CATALOGO.forEach((f) => {
    const opt = document.createElement("option");
    opt.value = f;
    opt.textContent = f;
    opt.style.fontFamily = `"${f}", sans-serif`;
    sel.appendChild(opt);
  });
  sel.value = FUENTES_CATALOGO.includes(prev) ? prev : FUENTES_CATALOGO[0];
}

function llenarSelectoresJuego() {
  const gp = state.gameProfiles || {};
  ["anaGameProfile", "recapGameProfile", "viroSelProfile"].forEach((selId) => {
    const sel = document.getElementById(selId);
    if (!sel) return;
    const prev = sel.value || "auto";
    sel.innerHTML = `<option value="auto">Auto-detectar por audio/video</option>`;
    Object.values(gp).forEach((p) => {
      const opt = document.createElement("option");
      opt.value = p.id;
      opt.textContent = p.label || p.game;
      if (p.rules_summary) opt.title = p.rules_summary;
      sel.appendChild(opt);
    });
    sel.value = (prev === "auto" || gp[prev]) ? prev : "auto";
  });
}

function llenarConfigModal() {
  const c = state.appConfig || {};
  document.getElementById("cfgLlmEnabled").checked = c.enabled !== false;
  document.getElementById("cfgProvider").value = c.provider || "ollama";
  document.getElementById("cfgModel").value = c.model || "qwen2.5:7b";
  document.getElementById("cfgBaseUrl").value = c.base_url || "http://127.0.0.1:11434";
  document.getElementById("cfgRetentionDays").value = c.retention_days || 45;
  document.getElementById("cfgEditorialPrompt").value = c.editorial_prompt || "";
  document.getElementById("cfgRecapPrompt").value = c.recap_prompt || "";
  document.getElementById("modalRetentionDays").textContent = String(c.retention_days || 45);
}

async function guardarConfigApp() {
  const payload = {
    enabled: document.getElementById("cfgLlmEnabled").checked,
    provider: document.getElementById("cfgProvider").value,
    model: document.getElementById("cfgModel").value.trim(),
    base_url: document.getElementById("cfgBaseUrl").value.trim(),
    retention_days: Number(document.getElementById("cfgRetentionDays").value) || 45,
    editorial_prompt: document.getElementById("cfgEditorialPrompt").value.trim(),
    recap_prompt: document.getElementById("cfgRecapPrompt").value.trim(),
  };
  const res = await fetch("/api/config", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (data.ok) {
    state.appConfig = data.config;
    llenarConfigModal();
    cerrarModal("modalConfig");
  }
}

async function restaurarPromptEditorial() {
  const res = await fetch("/api/config", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ editorial_prompt: "" }),
  });
  const data = await res.json();
  if (data.ok) {
    state.appConfig = data.config;
    document.getElementById("cfgEditorialPrompt").value = data.config.editorial_prompt || "";
  }
}

async function restaurarPromptRecap() {
  const res = await fetch("/api/config", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ recap_prompt: "" }),
  });
  const data = await res.json();
  if (data.ok) {
    state.appConfig = data.config;
    document.getElementById("cfgRecapPrompt").value = data.config.recap_prompt || "";
  }
}

async function probarConexionLlm() {
  const out = document.getElementById("cfgLlmTestOut");
  out.style.display = "block";
  out.textContent = "Probando conexión...";
  const payload = {
    provider: document.getElementById("cfgProvider").value,
    model: document.getElementById("cfgModel").value.trim(),
    base_url: document.getElementById("cfgBaseUrl").value.trim(),
  };
  const res = await fetch("/api/llm/test", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  out.textContent = data.message || JSON.stringify(data);
}

async function cargarListaProyectos() {
  const cont = document.getElementById("listaProyectosRecientes");
  try {
    const res = await fetch("/api/proyectos");
    const data = await res.json();
    document.getElementById("modalRetentionDays").textContent = String(data.retention_days || 45);
    const items = data.proyectos || [];
    if (!items.length) {
      cont.innerHTML = `<p class="hint">No hay proyectos guardados aún.</p>`;
      return;
    }
    cont.innerHTML = "";
    items.forEach((p) => {
      const row = document.createElement("div");
      row.className = "proj-row";
      row.innerHTML = `
        <div style="min-width:0; flex:1;">
          <div style="font-weight:700; font-size:12px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escapeHtml(p.video_name)}</div>
          <div class="meta-line">${p.clips_count} clips · ${fmtMMSS(p.duration)} · Expira en ${p.expires_in_days}d</div>
        </div>
        <div style="display:flex; gap:5px;">
          <button class="btn-mini" ${p.video_exists ? "" : "disabled"} onclick="cargarProyectoId('${p.id}')">Abrir</button>
          <button class="btn-mini" onclick="eliminarProyectoId('${p.id}')">✕</button>
        </div>
      `;
      cont.appendChild(row);
    });
  } catch (e) {
    cont.innerHTML = `<p class="hint">Error cargando proyectos.</p>`;
  }
}

async function cargarProyectoId(id) {
  const res = await fetch("/api/proyecto/cargar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id }),
  });
  const data = await res.json();
  if (data.ok && data.project) {
    aplicarProyectoCargado(data.project);
    cerrarModal("modalVideo");
  } else {
    mostrarErrorModal(data.error || "No se pudo abrir el proyecto.");
  }
}

async function eliminarProyectoId(id) {
  await fetch("/api/proyecto/eliminar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id }),
  });
  cargarListaProyectos();
}

function mostrarErrorModal(msg) {
  const el = document.getElementById("modalError");
  el.style.display = msg ? "block" : "none";
  el.textContent = msg || "";
}

function abrirSelectorArchivoNavegador(isShortClip = false) {
  state.uploadIsShortClip = Boolean(isShortClip);
  const inp = document.getElementById("videoUploadFileInput");
  if (inp) {
    inp.value = "";
    inp.click();
  }
}

async function onFileSelectedUpload(files, forcedShort = null) {
  const file = files && files[0];
  if (!file) return;
  const isShort = forcedShort !== null ? Boolean(forcedShort) : Boolean(state.uploadIsShortClip);
  await subirVideoPorChunks(file, isShort);
}

async function subirVideoPorChunks(file, isShortClip = false) {
  mostrarErrorModal("");
  const wrap = document.getElementById("uploadChunkWrap");
  const txt = document.getElementById("uploadChunkText");
  const pctEl = document.getElementById("uploadChunkPct");
  const fill = document.getElementById("uploadChunkFill");
  if (wrap) { wrap.classList.remove("hidden"); wrap.classList.add("flex"); }
  if (txt) txt.textContent = `Iniciando subida: ${file.name}...`;
  if (pctEl) pctEl.textContent = "0%";
  if (fill) fill.style.width = "0%";

  try {
    const initRes = await fetch("/api/upload/init", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: file.name, total_size: file.size }),
    });
    const initData = await initRes.json();
    if (!initData.ok) throw new Error(initData.error || "No se pudo iniciar la subida.");

    const uploadId = initData.upload_id;
    const chunkSize = Number(initData.chunk_size || state.uploadChunkSize || (8 * 1024 * 1024));
    const totalChunks = Math.max(1, Math.ceil(file.size / chunkSize));

    for (let idx = 0; idx < totalChunks; idx += 1) {
      const start = idx * chunkSize;
      const slice = file.slice(start, Math.min(file.size, start + chunkSize));
      let sent = false;
      let lastErr = "";
      for (let attempt = 0; attempt < 3 && !sent; attempt += 1) {
        try {
          const putRes = await fetch(`/api/upload/chunk?upload_id=${encodeURIComponent(uploadId)}&index=${idx}`, {
            method: "PUT",
            headers: { "Content-Type": "application/octet-stream" },
            body: slice,
          });
          const putData = await putRes.json();
          if (!putData.ok) throw new Error(putData.error || `Error en fragmento ${idx + 1}`);
          sent = true;
        } catch (err) {
          lastErr = err.message;
        }
      }
      if (!sent) throw new Error(lastErr || `No se pudo subir el fragmento ${idx + 1}.`);
      const pct = Math.min(99, Math.round(((idx + 1) / totalChunks) * 100));
      if (pctEl) pctEl.textContent = `${pct}%`;
      if (fill) fill.style.width = `${pct}%`;
      if (txt) txt.textContent = `Subiendo ${file.name} (${idx + 1}/${totalChunks})...`;
    }

    if (txt) txt.textContent = "Ensamblando y analizando metadatos del video...";
    const compRes = await fetch("/api/upload/complete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ upload_id: uploadId, is_short_clip: isShortClip }),
    });
    const compData = await compRes.json();
    if (!compData.ok || !compData.project) throw new Error(compData.error || "Error finalizando subida.");

    if (pctEl) pctEl.textContent = "100%";
    if (fill) fill.style.width = "100%";
    const proj = compData.project;
    if (isShortClip) {
      proj.solo_multimedia = true;
      const dur = Math.max(1, Math.round((proj.video_meta && proj.video_meta.duration) || 30));
      const vw = Number((proj.video_meta && proj.video_meta.width) || state.videoW || 1080);
      const vh = Number((proj.video_meta && proj.video_meta.height) || state.videoH || 1920);
      const camDef = `${Math.max(80, Math.round(vw * 0.32))}:${Math.max(80, Math.round(vh * 0.34))}:${Math.round(vw * 0.02)}:${Math.round(vh * 0.56)}`;
      proj.clips = [{
        id: "clip_edit_mm", rank: 1, title: `${proj.video_name} (editado)`,
        start: 0, end: dur, duration: dur, rate: 0, clip_type: "Edición Directa",
        hook: "", reason: "Clip cargado desde navegador", alt_title: "", tags: ["Editado"],
        big_caption: "", exported_path: "",
        settings: {
          modo: "gameplay", cam_pos: "top", split_ratio: 0.333,
          blur_sigma: 24, blur_zoom: 1.0, blur_dim: -0.18,
          cam_crop: camDef, game_crop: `${vw}:${vh}:0:0`,
          estilo: state.estiloDefecto || "dinamico", subtitulos: false,
          sub_margin_v: 280, sub_margin_l: 60, sub_margin_r: 60,
        },
        multimedia: { text_behind: false, music: null, images: [], titles: [], sfx: [], zooms: [], intro: null, outro: null, smart_overlays: [], motion_graphics: [], hooks_mixtos: [], hook_clip: null, storyboard: [] },
      }];
      proj.transcript = proj.transcript || [];
    } else {
      proj.solo_multimedia = false;
    }
    aplicarProyectoCargado(proj);
    cerrarModal("modalVideo");
  } catch (e) {
    mostrarErrorModal(e.message || "Error subiendo archivo.");
  } finally {
    if (wrap) setTimeout(() => { wrap.classList.add("hidden"); wrap.classList.remove("flex"); }, 1200);
  }
}

async function elegirVideo() {
  mostrarErrorModal("");
  if (state.headless) {
    abrirSelectorArchivoNavegador(false);
    return;
  }
  const res = await fetch("/api/elegir-video");
  const data = await res.json();
  if (data.headless) {
    state.headless = true;
    abrirSelectorArchivoNavegador(false);
    return;
  }
  if (data.cancelado) return;
  if (!data.ok) {
    mostrarErrorModal(data.error || "Error seleccionando video.");
    return;
  }
  data.project.solo_multimedia = false;
  aplicarProyectoCargado(data.project);
  cerrarModal("modalVideo");
}

async function elegirClipYaRecortado() {
  mostrarErrorModal("");
  if (state.headless) {
    abrirSelectorArchivoNavegador(true);
    return;
  }
  const pick = await fetch("/api/elegir-archivo?tipo=clip");
  const pData = await pick.json();
  if (pData.headless) {
    state.headless = true;
    abrirSelectorArchivoNavegador(true);
    return;
  }
  if (pData.cancelado) return;
  if (!pData.ok) {
    mostrarErrorModal(pData.error || "Error seleccionando clip.");
    return;
  }
  const res = await fetch("/api/abrir-video", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ruta: pData.ruta }),
  });
  const data = await res.json();
  if (!data.ok) {
    mostrarErrorModal(data.error || "No se pudo abrir el clip.");
    return;
  }
  const proj = data.project;
  proj.solo_multimedia = true;
  const dur = Math.max(1, Math.round((proj.video_meta && proj.video_meta.duration) || 30));
  const vw = Number((proj.video_meta && proj.video_meta.width) || state.videoW || 1080);
  const vh = Number((proj.video_meta && proj.video_meta.height) || state.videoH || 1920);
  const camDef = `${Math.max(80, Math.round(vw * 0.32))}:${Math.max(80, Math.round(vh * 0.34))}:${Math.round(vw * 0.02)}:${Math.round(vh * 0.56)}`;
  proj.clips = [{
    id: "clip_edit_mm",
    rank: 1,
    title: `${proj.video_name} (editado)`,
    start: 0,
    end: dur,
    duration: dur,
    rate: 0,
    tags: ["Post-producción"],
    exported_path: "",
    settings: { ...construirDefaultSettings(), modo: "gameplay", subtitulos: false, game_crop: `${vw}:${vh}:0:0`, cam_crop: camDef },
    multimedia: { images: [], titles: [], music: null, sfx: [], orig_volume: 1.0 },
  }];
  aplicarProyectoCargado(proj);
  cerrarModal("modalVideo");
  cambiarTabInspector("multimedia");
  cambiarModoTimeline("tracks");
}

async function abrirVideoPorRuta() {
  mostrarErrorModal("");
  const ruta = document.getElementById("rutaManualInput").value.trim();
  if (!ruta) return;
  const res = await fetch("/api/abrir-video", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ruta }),
  });
  const data = await res.json();
  if (!data.ok) {
    mostrarErrorModal(data.error || "No se pudo abrir esa ruta.");
    return;
  }
  aplicarProyectoCargado(data.project);
  cerrarModal("modalVideo");
}

function aplicarProyectoCargado(project) {
  state.project = project;
  const meta = project.video_meta || {};
  state.videoW = Number(meta.width) || 1920;
  state.videoH = Number(meta.height) || 1080;
  state.videoDuration = Math.max(30, Number(meta.duration) || 3600);
  state.browserPlayable = meta.browser_playable !== false;
  state.hasFallbackImg = false;

  document.getElementById("nombreProyecto").textContent = project.video_name || "Video";
  document.getElementById("metaVideoInfo").textContent = `${fmtSeg(state.videoDuration)} · ${state.videoW}×${state.videoH} · ${(meta.video_codec || "").toUpperCase() || "VIDEO"}`;
  const hName = document.getElementById("headerVideoName");
  const hMeta = document.getElementById("headerVideoMeta");
  if (hName) hName.textContent = project.video_name || "Video";
  if (hMeta) hMeta.textContent = `${state.videoW}×${state.videoH} · ${fmtMMSS(state.videoDuration)}`;

  // Configurar <video> en tiempo real
  const videoEl = document.getElementById("videoSource");
  videoEl.src = `/api/video-stream?path=${encodeURIComponent(project.video_path)}`;
  videoEl.volume = Number(document.getElementById("playerVolume").value) || 0.9;
  videoEl.onerror = () => {
    state.browserPlayable = false;
    cargarFrameActual();
  };
  videoEl.onloadedmetadata = () => {
    if (videoEl.videoWidth > 0) {
      state.browserPlayable = true;
      state.videoW = videoEl.videoWidth;
      state.videoH = videoEl.videoHeight;
      if (videoEl.duration && Number.isFinite(videoEl.duration)) {
        state.videoDuration = videoEl.duration;
      }
      state.gameBox = clampCropBox(state.gameBox);
      state.camBox = clampCropBox(state.camBox);
      const gIn = document.getElementById("gameCropInput");
      const cIn = document.getElementById("camCropInput");
      if (gIn) gIn.value = boxToCropStr(state.gameBox);
      if (cIn) cIn.value = boxToCropStr(state.camBox);
      requestAnimationFrame(ajustarProporcionesStage);
      actualizarLimitesTimeline();
      irInicioClip();
    } else {
      state.browserPlayable = false;
      cargarFrameActual();
    }
  };

  if (!state.browserPlayable) {
    cargarFrameActual();
  }

  // Asegurar que exista al menos 1 clip manual si aún no se analiza
  if (!Array.isArray(project.clips) || project.clips.length === 0) {
    project.clips = [construirClipBase("clip_manual_1", "Clip manual #1", 0, Math.min(60, Math.floor(state.videoDuration)))];
  }

  const info = project.analysis_info || {};
  if (project.analyzed) {
    const scCtx = info.story_context || project.story_context;
    const gameTag = scCtx && scCtx.game ? ` · ${scCtx.game} (${scCtx.mode || scCtx.genre || ""})` : "";
    document.getElementById("infoAnalisisResumen").textContent =
      `Whisper ${info.whisper_model || "small"} (${info.whisper_device || ""}) · ${info.llm_used ? "LLM híbrido activo" : "Señales locales"}${gameTag}`;
  } else {
    document.getElementById("infoAnalisisResumen").textContent = "Sin análisis viral todavía.";
  }

  state.activeRecapSceneId = (project.recap && Array.isArray(project.recap.scenes) && project.recap.scenes[0])
    ? project.recap.scenes[0].id
    : null;
  const ctxEl = document.getElementById("recapContextHint");
  if (ctxEl) {
    ctxEl.value = (project.recap && project.recap.user_context) || (project.story_context && project.story_context.user_hint) || "";
  }

  actualizarLimitesTimeline();
  renderListaClips();
  seleccionarClip(project.clips[0].id);
  renderRecapWorkspace();
  if (state.appMode !== "recap") {
    cambiarModoVistaCentral("both");
  }
}

function clampCropBox(box) {
  const vw = Math.max(160, Number(state.videoW) || 1920);
  const vh = Math.max(160, Number(state.videoH) || 1080);
  if (!box || Number(box.w) > vw * 1.15 || Number(box.h) > vh * 1.15) {
    return {
      x: 0,
      y: 0,
      w: Math.min(vw, Math.max(80, Math.round(Number((box && box.w) || vw)))),
      h: Math.min(vh, Math.max(80, Math.round(Number((box && box.h) || vh)))),
    };
  }
  const minSz = Math.min(80, vw, vh);
  let x = Math.max(0, Math.min(vw - minSz, Math.round(Number(box.x) || 0)));
  let y = Math.max(0, Math.min(vh - minSz, Math.round(Number(box.y) || 0)));
  let w = Math.max(minSz, Math.min(vw - x, Math.round(Number(box.w) || vw)));
  let h = Math.max(minSz, Math.min(vh - y, Math.round(Number(box.h) || vh)));
  return { x, y, w, h };
}

function construirDefaultSettings() {
  const def = state.perfiles.Default || {};
  const vw = Math.max(160, Number(state.videoW) || 1920);
  const vh = Math.max(160, Number(state.videoH) || 1080);
  const gBox = clampCropBox(parseCropStr(def.game_crop, { x: 0, y: 0, w: vw, h: vh }));
  const cBox = clampCropBox(parseCropStr(def.cam_crop, {
    x: Math.round(vw * 0.01),
    y: Math.round(vh * 0.58),
    w: Math.round(vw * 0.31),
    h: Math.round(vh * 0.38),
  }));
  return {
    modo: def.modo || "split",
    cam_pos: def.cam_pos || "top",
    split_ratio: def.split_ratio ?? 0.333,
    blur_sigma: def.blur_sigma ?? 24,
    blur_zoom: def.blur_zoom ?? 1.0,
    blur_dim: def.blur_dim ?? -0.18,
    cam_crop: boxToCropStr(cBox),
    game_crop: boxToCropStr(gBox),
    estilo: state.estiloDefecto || "dinamico",
    subtitulos: true,
    multi_voice: Boolean(def.multi_voice),
    speaker_styles: def.speaker_styles || defaultSpeakerStyles(),
    sub_margin_v: def.sub_margin_v ?? 280,
    sub_margin_l: def.sub_margin_l ?? 60,
    sub_margin_r: def.sub_margin_r ?? 60,
  };
}

function construirClipBase(id, title, start, end) {
  return {
    id,
    rank: 1,
    title,
    start,
    end,
    duration: Math.max(1, end - start),
    rate: 0,
    tags: ["Manual"],
    reason: "Creado manualmente",
    exported_path: "",
    settings: construirDefaultSettings(),
  };
}

function crearClipManual() {
  if (!state.project) return;
  const videoEl = document.getElementById("videoSource");
  const cur = Math.floor(videoEl.currentTime || 0);
  const maxDur = Math.floor(state.videoDuration);
  const start = Math.max(0, Math.min(cur, Math.max(0, maxDur - MIN_CLIP_SEG)));
  const end = Math.min(maxDur, start + 60);
  const id = `clip_m_${Date.now().toString(36)}`;
  const n = (state.project.clips || []).length + 1;
  const clip = construirClipBase(id, `Clip manual #${n}`, start, end);
  state.project.clips.push(clip);
  renderListaClips();
  seleccionarClip(id);
  programarGuardadoProyecto();
}

function setFiltroTipoClip(tipo, btnEl) {
  state.filtroTipo = tipo || "todos";
  document.querySelectorAll("#filtrosClipsBar .filter-chip").forEach((b) => b.classList.remove("active"));
  if (btnEl) btnEl.classList.add("active");
  renderListaClips();
}

function ajustarBordeClip(cual, delta) {
  const clip = activeClip();
  if (!clip) return;
  const maxS = Math.floor(state.videoDuration);
  if (cual === "start") {
    const ni = Math.max(0, Math.min(clip.end - Math.min(MIN_CLIP_SEG, maxS), clip.start + delta));
    clip.start = ni;
  } else {
    const nf = Math.min(maxS, Math.max(clip.start + Math.min(MIN_CLIP_SEG, maxS), clip.end + delta));
    clip.end = nf;
  }
  clip.duration = clip.end - clip.start;
  sincronizarSlidersTiempo(clip.start, clip.end);
  irInicioClip();
  renderListaClips();
  renderListaTranscripcion();
  programarGuardadoProyecto();
}

function renderListaClips() {
  const cont = document.getElementById("listaClips");
  const allClips = (state.project && state.project.clips) || [];
  const clips = state.filtroTipo === "todos"
    ? allClips
    : allClips.filter((c) => (c.clip_type || "").toLowerCase() === state.filtroTipo.toLowerCase());
  document.getElementById("contadorClips").textContent = String(clips.length);
  if (!clips.length) {
    cont.innerHTML = `<p class="hint" style="padding:8px;">No hay clips en esta vista.</p>`;
    return;
  }
  cont.innerHTML = "";
  clips.forEach((c) => {
    const idx = allClips.indexOf(c);
    const card = document.createElement("div");
    card.className = "clip-card" + (c.id === state.activeClipId ? " active" : "");
    card.onclick = () => seleccionarClip(c.id);
    const rate = Number(c.rate) || 0;
    const score10 = (rate / 10).toFixed(1);
    const rateHtml = rate > 0
      ? `<span class="rate-badge ${rate < 70 ? "mid" : ""}">★ ${score10}</span>`
      : `<span class="tag-chip">Manual</span>`;
    const typeHtml = c.clip_type ? `<span class="tag-chip" style="color:#adc6ff;">${escapeHtml(c.clip_type)}</span>` : "";
    const tagsHtml = (c.tags || []).slice(0, 2).map((t) => `<span class="tag-chip">${escapeHtml(t)}</span>`).join("");
    const doneHtml = c.exported_path ? `<span class="tag-chip done">Listo</span>` : "";

    card.innerHTML = `
      <div class="clip-top">
        <span class="clip-rank">#${idx + 1} · ${fmtMMSS(c.end - c.start)}</span>
        ${rateHtml}
      </div>
      <div class="clip-title">${escapeHtml(c.title || `Clip #${idx + 1}`)}</div>
      <div class="clip-meta">
        <span>${fmtSeg(c.start)} → ${fmtSeg(c.end)}</span>
      </div>
      <div class="clip-tags">${doneHtml}${typeHtml}${tagsHtml}</div>
    `;
    cont.appendChild(card);
  });
}

function seleccionarClip(clipId) {
  state.activeClipId = clipId;
  state.selectedLayer = null;
  state.mmMusicAudio.pause();
  state.mmSfxFired.clear();
  const clip = activeClip();
  if (!clip) return;
  if (!clip.settings) clip.settings = construirDefaultSettings();

  renderListaClips();
  document.getElementById("clipTitleTop").value = clip.title || "";

  const s = clip.settings;
  document.getElementById("modoEncuadre").value = s.modo || "split";
  document.getElementById("camPos").value = s.cam_pos || "top";
  document.getElementById("splitRatio").value = Math.round((s.split_ratio ?? 0.333) * 100);
  document.getElementById("blurZoom").value = s.blur_zoom ?? 1.0;
  document.getElementById("blurSigma").value = s.blur_sigma ?? 24;
  document.getElementById("blurDim").value = Math.round((s.blur_dim ?? -0.18) * 100);
  document.getElementById("checkSubtitulos").checked = s.subtitulos !== false;
  document.getElementById("subMarginV").value = s.sub_margin_v ?? 280;
  document.getElementById("subMarginL").value = s.sub_margin_l ?? 60;
  document.getElementById("subMarginR").value = s.sub_margin_r ?? 60;

  state.camBox = clampCropBox(parseCropStr(s.cam_crop, { x: 12, y: 632, w: 600, h: 410 }));
  state.gameBox = clampCropBox(parseCropStr(s.game_crop, { x: 0, y: 0, w: state.videoW, h: state.videoH }));
  document.getElementById("camCropInput").value = boxToCropStr(state.camBox);
  document.getElementById("gameCropInput").value = boxToCropStr(state.gameBox);

  actualizarVisibilidadModoEncuadre();
  actualizarEtiquetasSubArea();
  renderCatalogoEstilos();
  cargarPropiedadesEstiloEnEditor(currentStyleId());
  const chkMV = document.getElementById("checkMultiVoice");
  if (chkMV) chkMV.checked = Boolean(s.multi_voice);
  renderMultiVoiceControls();

  sincronizarSlidersTiempo(clip.start, clip.end);
  irInicioClip();
  renderListaTranscripcion();
  renderPanelMultimedia();
  renderViroTimeline();

  document.getElementById("salidaLinkBox").textContent = clip.exported_path ? `Último export: ${clip.exported_path}` : "";
  actualizarFichaEditorial(clip);
}

function actualizarFichaEditorial(clip) {
  const box = document.getElementById("fichaEditorialBox");
  if (!clip || (!clip.hook && !clip.narrative && !clip.clip_type)) {
    box.style.display = "none";
    return;
  }
  box.style.display = "flex";
  document.getElementById("edTipoBadge").textContent = `${clip.clip_type || "Clip"} · ${clip.priority_tag || ""}`.trim();
  document.getElementById("edHookLine").textContent = clip.hook ? `Hook: ${clip.hook}` : "";
  document.getElementById("edNarrativeLine").textContent = clip.narrative ? `Arco: ${clip.narrative}` : "";
  document.getElementById("edReasonLine").textContent = clip.reason ? `Por qué viraliza: ${clip.reason}` : "";
  const altRow = document.getElementById("edAltTitleRow");
  if (clip.alt_title) {
    altRow.style.display = "flex";
    const scoreTag = clip.title_score ? `vidIQ ${clip.title_score}/100` : "Alt";
    document.getElementById("edAltTitleText").textContent = `${scoreTag} · Alt: ${clip.alt_title}`;
  } else {
    altRow.style.display = "none";
  }
}

function usarTituloAlternativo() {
  const clip = activeClip();
  if (!clip || !clip.alt_title) return;
  clip.title = clip.alt_title;
  document.getElementById("clipTitleTop").value = clip.title;
  renderListaClips();
  programarGuardadoProyecto();
}

function abrirResumenEditorial() {
  const clips = (state.project && state.project.clips) || [];
  const wrap = document.getElementById("tablaResumenWrap");
  const priorWrap = document.getElementById("priorizacionFinalWrap");
  if (!clips.length) {
    wrap.innerHTML = `<p class="hint">Aún no hay clips detectados.</p>`;
    priorWrap.innerHTML = "";
    abrirModal("modalResumenEditorial");
    return;
  }

  const rows = clips.map((c, i) => {
    const score10 = Math.max(1, Math.min(10, Math.round((Number(c.rate) || 50) / 10)));
    return `<tr onclick="seleccionarClip('${c.id}'); cerrarModal('modalResumenEditorial');">
      <td>#${i + 1}</td>
      <td>${fmtSeg(c.start)} - ${fmtSeg(c.end)}</td>
      <td>${escapeHtml(c.title || "")}</td>
      <td>${escapeHtml(c.clip_type || "-")}</td>
      <td><strong>${score10}/10</strong> (${c.rate || 0})</td>
      <td>${escapeHtml(c.risk || "-")}</td>
      <td>${c.has_payoff ? "Sí" : "No"}</td>
      <td>${escapeHtml(c.priority_tag || "-")}</td>
    </tr>`;
  }).join("");

  wrap.innerHTML = `
    <table class="summary-table">
      <thead>
        <tr>
          <th>#</th><th>Timecode</th><th>Título</th><th>Tipo</th><th>Viral</th><th>Riesgo</th><th>Payoff</th><th>Prioridad</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;

  const grupos = [
    ["Top Editar Primero", (c) => (c.priority_tag || "").includes("Editar") || (c.rate >= 85)],
    ["Más Graciosos / Fails", (c) => ["Fail", "Troleo", "Rage"].includes(c.clip_type)],
    ["Mayor Habilidad / Clutch", (c) => c.clip_type === "Clutch"],
    ["Sorpresa / Bugs", (c) => ["Bug", "Secreto"].includes(c.clip_type)],
    ["Mejores Teasers", (c) => (c.priority_tag || "").includes("Teaser") || c.clip_type === "Reto"],
  ];

  priorWrap.innerHTML = grupos.map(([titulo, pred]) => {
    const top3 = clips.filter(pred).slice(0, 3);
    const items = top3.length
      ? top3.map((c) => `<div class="meta-line" style="cursor:pointer; color:#e2e8f0;" onclick="seleccionarClip('${c.id}'); cerrarModal('modalResumenEditorial');">• ${escapeHtml(c.title || c.id)}</div>`).join("")
      : `<div class="meta-line">Sin clips en esta categoría</div>`;
    return `<div class="prior-card"><h5>${titulo}</h5>${items}</div>`;
  }).join("");

  abrirModal("modalResumenEditorial");
}

function getVodViewportBounds() {
  const maxS = Math.max(MIN_CLIP_SEG, Math.floor(state.videoDuration || 60));
  const spanReq = Number(state.vodZoomSpanSec || 0);
  if (!spanReq || maxS <= spanReq) {
    state.vodViewStart = 0;
    return { vStart: 0, vEnd: maxS, span: maxS, maxS };
  }
  const span = Math.max(MIN_CLIP_SEG, Math.min(maxS, spanReq));
  const vStart = Math.max(0, Math.min(maxS - span, Math.round(state.vodViewStart || 0)));
  state.vodViewStart = vStart;
  return { vStart, vEnd: vStart + span, span, maxS };
}

function setVodZoomSpan(spanSec, btnEl) {
  state.vodZoomSpanSec = Number(spanSec || 0);
  document.querySelectorAll(".vod-zoom-chip").forEach((b) => b.classList.remove("active"));
  if (btnEl) {
    btnEl.classList.add("active");
  } else {
    const mapBtn = { 0: "btnVodZoomAll", 7200: "btnVodZoom2h", 3600: "btnVodZoom1h", 900: "btnVodZoom15m" };
    document.getElementById(mapBtn[state.vodZoomSpanSec] || "btnVodZoomAll")?.classList.add("active");
  }
  const clip = activeClip();
  const videoEl = document.getElementById("videoSource");
  const curT = (state.browserPlayable && videoEl && videoEl.readyState >= 1)
    ? videoEl.currentTime
    : (clip ? (clip.start + clip.end) * 0.5 : 0);
  if (state.vodZoomSpanSec > 0) {
    const maxS = Math.max(MIN_CLIP_SEG, Math.floor(state.videoDuration || 60));
    state.vodViewStart = Math.max(0, Math.min(maxS - state.vodZoomSpanSec, Math.round(curT - state.vodZoomSpanSec * 0.5)));
  } else {
    state.vodViewStart = 0;
  }
  if (clip) {
    sincronizarSlidersTiempo(clip.start, clip.end, false);
  } else {
    actualizarLimitesTimeline();
  }
}

function panVodWindow(dir) {
  const { vStart, span, maxS } = getVodViewportBounds();
  if (span >= maxS) return;
  const step = Math.max(30, Math.round(span * 0.5));
  state.vodViewStart = Math.max(0, Math.min(maxS - span, vStart + dir * step));
  const clip = activeClip();
  if (clip) {
    sincronizarSlidersTiempo(clip.start, clip.end, false);
  } else {
    actualizarLimitesTimeline();
  }
}

function renderVodTickLabels(vStart, vEnd) {
  const row = document.getElementById("vodTickLabels");
  const winLbl = document.getElementById("vodWindowLabel");
  if (winLbl) winLbl.textContent = `Ventana: ${fmtSeg(vStart)} – ${fmtSeg(vEnd)}`;
  if (!row) return;
  const spans = row.querySelectorAll("span");
  const steps = Math.max(2, spans.length);
  for (let idx = 0; idx < spans.length; idx++) {
    const t = vStart + ((vEnd - vStart) * idx) / (steps - 1);
    spans[idx].textContent = fmtSeg(Math.round(t));
  }
}

function fijarBordeEnPlayhead(cual) {
  const clip = activeClip();
  if (!clip) return;
  const videoEl = document.getElementById("videoSource");
  const cur = (state.browserPlayable && videoEl && videoEl.readyState >= 1)
    ? Math.round(videoEl.currentTime)
    : Math.round(clip.start);
  const maxS = Math.max(MIN_CLIP_SEG, Math.floor(state.videoDuration || 60));
  const minEff = Math.min(MIN_CLIP_SEG, maxS);
  let i = Number(clip.start);
  let f = Number(clip.end);
  if (cual === "start") {
    i = Math.max(0, Math.min(maxS - minEff, cur));
    if (f - i < minEff) f = Math.min(maxS, i + minEff);
    if (f - i > MAX_CLIP_SEG) f = i + MAX_CLIP_SEG;
  } else {
    f = Math.min(maxS, Math.max(minEff, cur));
    if (f - i < minEff) i = Math.max(0, f - minEff);
    if (f - i > MAX_CLIP_SEG) i = f - MAX_CLIP_SEG;
  }
  clip.start = i;
  clip.end = f;
  clip.duration = f - i;
  sincronizarSlidersTiempo(i, f);
  renderListaClips();
  renderListaTranscripcion();
  programarGuardadoProyecto();
}

function setupVodPlayheadScrub() {
  const wrap = document.getElementById("vodTrackWrap");
  if (!wrap || wrap.dataset.scrubInit) return;
  wrap.dataset.scrubInit = "1";

  const seekFromClientX = (clientX, forceFrame = false) => {
    const rect = wrap.getBoundingClientRect();
    const pct = Math.max(0, Math.min(1, (clientX - rect.left) / Math.max(1, rect.width)));
    const { vStart, vEnd } = getVodViewportBounds();
    const targetSec = vStart + pct * (vEnd - vStart);
    const videoEl = document.getElementById("videoSource");
    if (state.browserPlayable && videoEl && videoEl.readyState >= 1) {
      videoEl.currentTime = Math.max(0, Math.min(state.videoDuration, targetSec));
    } else if (forceFrame) {
      cargarFrameActual(targetSec);
    }
    const ph = document.getElementById("playheadLine");
    if (ph) ph.style.left = `${(pct * 100).toFixed(2)}%`;
  };

  wrap.addEventListener("mousedown", (e) => {
    // Si hace clic directo en un thumb de sliderInicio/sliderFin, respetar ajuste de borde
    const isThumb = (e.target && (e.target.id === "sliderInicio" || e.target.id === "sliderFin"));
    if (isThumb) return;
    e.preventDefault();
    seekFromClientX(e.clientX, false);
    const onMove = (ev) => seekFromClientX(ev.clientX, false);
    const onUp = (ev) => {
      seekFromClientX(ev.clientX, true);
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
  });
}

function actualizarLimitesTimeline() {
  const { vStart, vEnd, maxS } = getVodViewportBounds();
  const slI = document.getElementById("sliderInicio");
  const slF = document.getElementById("sliderFin");
  const slPan = document.getElementById("sliderDesplazar");
  if (slI) { slI.min = String(vStart); slI.max = String(vEnd); }
  if (slF) { slF.min = String(vStart); slF.max = String(vEnd); }
  if (slPan) { slPan.max = String(maxS); }
  renderVodTickLabels(vStart, vEnd);
}

function sincronizarSlidersTiempo(inicio, fin, autoFocusWindow = true) {
  const maxS = Math.max(MIN_CLIP_SEG, Math.floor(state.videoDuration));
  const i = Math.max(0, Math.min(Math.round(inicio), Math.max(0, maxS - 10)));
  const f = Math.max(i + Math.min(MIN_CLIP_SEG, maxS), Math.min(maxS, Math.round(fin)));

  if (autoFocusWindow && state.vodZoomSpanSec > 0 && maxS > state.vodZoomSpanSec) {
    const curBounds = getVodViewportBounds();
    if (i < curBounds.vStart || f > curBounds.vEnd) {
      state.vodViewStart = Math.max(0, Math.min(maxS - state.vodZoomSpanSec, Math.round((i + f) * 0.5 - state.vodZoomSpanSec * 0.5)));
    }
  }
  const { vStart, vEnd, span } = getVodViewportBounds();
  const slI = document.getElementById("sliderInicio");
  const slF = document.getElementById("sliderFin");
  if (slI) {
    slI.min = String(vStart);
    slI.max = String(vEnd);
    slI.value = String(Math.max(vStart, Math.min(vEnd, i)));
  }
  if (slF) {
    slF.min = String(vStart);
    slF.max = String(vEnd);
    slF.value = String(Math.max(vStart, Math.min(vEnd, f)));
  }
  document.getElementById("inputInicio").value = fmtSeg(i);
  document.getElementById("inputFin").value = fmtSeg(f);

  const dur = f - i;
  document.getElementById("etiquetaRangoSeg").textContent = `${fmtSeg(i)} → ${fmtSeg(f)}`;
  document.getElementById("duracionBadge").textContent = `${dur}s`;

  const slPan = document.getElementById("sliderDesplazar");
  slPan.max = String(Math.max(0, maxS - dur));
  slPan.value = String(i);

  const pctStart = Math.max(0, Math.min(100, ((i - vStart) / Math.max(1, span)) * 100));
  const pctEnd = Math.max(0, Math.min(100, ((f - vStart) / Math.max(1, span)) * 100));
  const bloque = document.getElementById("rangoActivo");
  bloque.style.left = `${pctStart}%`;
  bloque.style.width = `${Math.max(0.5, pctEnd - pctStart)}%`;
  renderVodTickLabels(vStart, vEnd);
}

function onSliderCambio(cual) {
  const clip = activeClip();
  if (!clip) return;
  const maxS = Math.max(MIN_CLIP_SEG, Math.floor(state.videoDuration));
  const minEff = Math.min(MIN_CLIP_SEG, maxS);
  let i = Number(document.getElementById("sliderInicio").value);
  let f = Number(document.getElementById("sliderFin").value);

  if (cual === "inicio") {
    if (f - i < minEff) f = Math.min(maxS, i + minEff);
    if (f - i > MAX_CLIP_SEG) f = i + MAX_CLIP_SEG;
    if (f > maxS) { f = maxS; i = Math.max(0, f - minEff); }
  } else {
    if (f - i < minEff) i = Math.max(0, f - minEff);
    if (f - i > MAX_CLIP_SEG) i = f - MAX_CLIP_SEG;
  }
  clip.start = i;
  clip.end = f;
  clip.duration = f - i;
  sincronizarSlidersTiempo(i, f);
  renderListaClips();
  renderListaTranscripcion();
  programarGuardadoProyecto();
}

function onSliderDesplazarCambio() {
  const clip = activeClip();
  if (!clip) return;
  const dur = Math.max(10, clip.end - clip.start);
  const nuevoInicio = Number(document.getElementById("sliderDesplazar").value);
  clip.start = nuevoInicio;
  clip.end = nuevoInicio + dur;
  sincronizarSlidersTiempo(clip.start, clip.end);
  irInicioClip();
  renderListaClips();
  renderListaTranscripcion();
  programarGuardadoProyecto();
}

function desplazarBloqueSeg(delta) {
  const clip = activeClip();
  if (!clip) return;
  const dur = Math.max(10, clip.end - clip.start);
  const maxI = Math.max(0, Math.floor(state.videoDuration) - dur);
  const ni = Math.max(0, Math.min(maxI, clip.start + delta));
  clip.start = ni;
  clip.end = ni + dur;
  sincronizarSlidersTiempo(clip.start, clip.end);
  irInicioClip();
  renderListaClips();
  renderListaTranscripcion();
  programarGuardadoProyecto();
}

function onInputTiempoManual() {
  const clip = activeClip();
  if (!clip) return;
  let i = parseTiempo(document.getElementById("inputInicio").value);
  let f = parseTiempo(document.getElementById("inputFin").value);
  if (f <= i) f = i + MIN_CLIP_SEG;
  if (f - i > MAX_CLIP_SEG) f = i + MAX_CLIP_SEG;
  clip.start = Math.round(i);
  clip.end = Math.min(Math.floor(state.videoDuration), Math.round(f));
  clip.duration = clip.end - clip.start;
  sincronizarSlidersTiempo(clip.start, clip.end);
  irInicioClip();
  renderListaClips();
  renderListaTranscripcion();
  programarGuardadoProyecto();
}

function onEditarTituloClip(val) {
  const clip = activeClip();
  if (!clip) return;
  clip.title = val;
  renderListaClips();
  programarGuardadoProyecto();
}

/* Reproducción de video en tiempo real */
function irInicioClip() {
  const clip = activeClip();
  const videoEl = document.getElementById("videoSource");
  if (!clip) return;
  if (state.browserPlayable && videoEl.readyState >= 1) {
    videoEl.currentTime = clip.start;
  } else {
    cargarFrameActual(clip.start);
  }
}

function togglePlayClip() {
  const videoEl = document.getElementById("videoSource");
  const clip = activeClip();
  if (!clip || !state.browserPlayable) return;
  if (videoEl.paused) {
    if (videoEl.currentTime < clip.start || videoEl.currentTime >= clip.end) {
      videoEl.currentTime = clip.start;
    }
    state.mmSfxFired.clear();
    state.mmLastRelT = Math.max(0, videoEl.currentTime - clip.start);
    sincronizarAudioMultimedia(true);
    videoEl.play();
    document.getElementById("btnPlayPause").textContent = "❚❚ Pausar";
  } else {
    videoEl.pause();
    sincronizarAudioMultimedia(false);
    document.getElementById("btnPlayPause").textContent = "▶ Reproducir";
  }
}

function saltarSegundos(delta) {
  const videoEl = document.getElementById("videoSource");
  const clip = activeClip();
  if (!clip) return;
  if (state.browserPlayable && videoEl.readyState >= 1) {
    videoEl.currentTime = Math.max(0, Math.min(state.videoDuration, videoEl.currentTime + delta));
  } else {
    cargarFrameActual(Math.max(0, clip.start + delta));
  }
}

function saltarATiempoExacto(seg) {
  const videoEl = document.getElementById("videoSource");
  if (state.browserPlayable && videoEl.readyState >= 1) {
    videoEl.currentTime = Math.max(0, seg);
    if (videoEl.paused) {
      videoEl.play();
      document.getElementById("btnPlayPause").textContent = "❚❚ Pausar";
    }
  } else {
    cargarFrameActual(seg);
  }
}

function onCambioVolumen() {
  const videoEl = document.getElementById("videoSource");
  videoEl.volume = Number(document.getElementById("playerVolume").value) || 0;
}

async function cargarFrameActual(segOverride = null) {
  if (!state.project || !state.project.video_path) return;
  const videoEl = document.getElementById("videoSource");
  const clip = activeClip();
  const seg = segOverride !== null
    ? segOverride
    : (state.browserPlayable && videoEl.readyState >= 1 ? videoEl.currentTime : (clip ? clip.start : 0));
  const res = await fetch(`/api/frame?video=${encodeURIComponent(state.project.video_path)}&tiempo=${encodeURIComponent(fmtSeg(seg))}`);
  const data = await res.json();
  if (data.ok) {
    state.fallbackImg.onload = () => {
      state.hasFallbackImg = true;
    };
    state.fallbackImg.src = `/preview.png?t=${Date.now()}`;
  }
}

/* Encuadre y propiedades */
function actualizarVisibilidadModoEncuadre() {
  const modo = document.getElementById("modoEncuadre").value;
  document.getElementById("grupoSplitOpts").style.display = modo === "split" ? "flex" : "none";
  document.getElementById("grupoBlurOpts").style.display = modo === "gameplay_blur" ? "flex" : "none";
  document.getElementById("valSplitRatio").textContent = `${document.getElementById("splitRatio").value}%`;
  document.getElementById("valBlurZoom").textContent = `${Number(document.getElementById("blurZoom").value).toFixed(2)}×`;
  document.getElementById("valBlurSigma").textContent = `${document.getElementById("blurSigma").value}px`;
  document.getElementById("valBlurDim").textContent = `${document.getElementById("blurDim").value}%`;
}

function onCambioEncuadre() {
  actualizarVisibilidadModoEncuadre();
  const clip = activeClip();
  if (!clip) return;
  clip.settings.modo = document.getElementById("modoEncuadre").value;
  clip.settings.cam_pos = document.getElementById("camPos").value;
  clip.settings.split_ratio = Number(document.getElementById("splitRatio").value) / 100;
  clip.settings.blur_zoom = Number(document.getElementById("blurZoom").value);
  clip.settings.blur_sigma = Number(document.getElementById("blurSigma").value);
  clip.settings.blur_dim = Number(document.getElementById("blurDim").value) / 100;
  programarGuardadoProyecto();
}

function onInputCropManual() {
  state.camBox = clampCropBox(parseCropStr(document.getElementById("camCropInput").value, state.camBox));
  state.gameBox = clampCropBox(parseCropStr(document.getElementById("gameCropInput").value, state.gameBox));
  document.getElementById("camCropInput").value = boxToCropStr(state.camBox);
  document.getElementById("gameCropInput").value = boxToCropStr(state.gameBox);
  const clip = activeClip();
  if (clip) {
    clip.settings.cam_crop = boxToCropStr(state.camBox);
    clip.settings.game_crop = boxToCropStr(state.gameBox);
    programarGuardadoProyecto();
  }
}

function onCambioSubtitulos() {
  const clip = activeClip();
  if (!clip) return;
  clip.settings.subtitulos = document.getElementById("checkSubtitulos").checked;
  programarGuardadoProyecto();
}

function ensureSpeakerStyles(settings) {
  if (!settings.speaker_styles || typeof settings.speaker_styles !== "object") {
    settings.speaker_styles = defaultSpeakerStyles();
  }
  for (let i = 0; i < 4; i++) {
    if (!settings.speaker_styles[i]) {
      settings.speaker_styles[i] = { color: DEFAULT_VOICE_COLORS[i], font: "" };
    }
  }
  return settings.speaker_styles;
}

function onToggleMultiVoice() {
  const clip = activeClip();
  if (!clip) return;
  clip.settings.multi_voice = Boolean(document.getElementById("checkMultiVoice")?.checked);
  ensureSpeakerStyles(clip.settings);
  renderMultiVoiceControls();
  programarGuardadoProyecto();
}

function onEditarSpeakerStyle(spkIdx, campo, val) {
  const clip = activeClip();
  if (!clip) return;
  const st = ensureSpeakerStyles(clip.settings);
  st[spkIdx] = st[spkIdx] || { color: DEFAULT_VOICE_COLORS[spkIdx], font: "" };
  st[spkIdx][campo] = val;
  programarGuardadoProyecto();
}

function renderMultiVoiceControls() {
  const grid = document.getElementById("multiVoiceGrid");
  const badge = document.getElementById("badgeVocesDetectadas");
  if (!grid) return;
  const clip = activeClip();
  if (!clip || !clip.settings || !clip.settings.multi_voice) {
    grid.innerHTML = "";
    if (badge) badge.textContent = "";
    return;
  }
  const st = ensureSpeakerStyles(clip.settings);
  const segs = obtenerSegmentosDelClip();
  const distinct = new Set(segs.map((sg) => Number(sg.speaker || 0)));
  if (badge) {
    badge.textContent = segs.length
      ? `${Math.max(1, distinct.size)} voz(ces) asignadas en este clip (editable en Guion)`
      : "Pulsa 'Detectar voces (IA)' para identificar hablantes.";
  }

  grid.innerHTML = "";
  const fontOpts = [`<option value="">Misma del estilo</option>`]
    .concat(FUENTES_CATALOGO.map((f) => `<option value="${escapeAttr(f)}">${escapeHtml(f)}</option>`))
    .join("");
  for (let i = 0; i < 4; i++) {
    const cfg = st[i] || { color: DEFAULT_VOICE_COLORS[i], font: "" };
    const row = document.createElement("div");
    row.className = "flex items-center gap-1.5 text-[11px]";
    row.innerHTML = `
      <span class="font-bold w-11 shrink-0" style="color:${escapeAttr(cfg.color)};">Voz ${i + 1}</span>
      <input type="color" value="${escapeAttr(cfg.color || DEFAULT_VOICE_COLORS[i])}" style="width:28px; height:24px; padding:0;" oninput="onEditarSpeakerStyle(${i}, 'color', this.value)" />
      <select class="flex-1 text-[11px]" onchange="onEditarSpeakerStyle(${i}, 'font', this.value)">${fontOpts}</select>
    `;
    const sel = row.querySelector("select");
    if (sel) sel.value = cfg.font || "";
    grid.appendChild(row);
  }
}

async function detectarVocesClip() {
  const clip = activeClip();
  if (!state.project || !clip) return;
  const btn = document.getElementById("btnDetectarVoces");
  const badge = document.getElementById("badgeVocesDetectadas");
  if (btn) btn.disabled = true;
  if (badge) badge.textContent = "Analizando huellas vocales...";
  try {
    const res = await fetch("/api/clip/detectar-voces", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        project_id: state.project.id,
        clip_id: clip.id,
        video_path: state.project.video_path,
        start: clip.start,
        end: clip.end,
        pista: Number(document.getElementById("pistaAudio")?.value) || 0,
        idioma: document.getElementById("idiomaClip")?.value || "es",
        transcript: state.project.transcript || [],
      }),
    });
    const data = await res.json();
    if (!data.ok) throw new Error(data.error || "No se pudieron detectar voces");
    if (Array.isArray(data.transcript)) {
      state.project.transcript = data.transcript;
    }
    clip.settings.multi_voice = true;
    const chkMV = document.getElementById("checkMultiVoice");
    if (chkMV) chkMV.checked = true;
    ensureSpeakerStyles(clip.settings);
    renderMultiVoiceControls();
    renderListaTranscripcion();
    if (badge) badge.textContent = `✓ ${data.num_speakers || 1} voz(ces) distintas detectadas.`;
    programarGuardadoProyecto();
  } catch (e) {
    alert(e.message);
  } finally {
    if (btn) btn.disabled = false;
    if (btnRemix) btnRemix.disabled = false;
  }
}

function cambiarSpeakerSeg(segId, spkVal) {
  const seg = (state.project && state.project.transcript || []).find((s) => s.id === segId);
  if (!seg) return;
  seg.speaker = Math.max(0, Math.min(3, Number(spkVal) || 0));
  renderMultiVoiceControls();
  renderListaTranscripcion();
  programarGuardadoProyecto();
}

function actualizarEtiquetasSubArea() {
  document.getElementById("valMarginV").textContent = document.getElementById("subMarginV").value;
  document.getElementById("valMarginL").textContent = document.getElementById("subMarginL").value;
  document.getElementById("valMarginR").textContent = document.getElementById("subMarginR").value;
}

function onCambioAreaSub() {
  actualizarEtiquetasSubArea();
  const clip = activeClip();
  if (!clip) return;
  clip.settings.sub_margin_v = Number(document.getElementById("subMarginV").value);
  clip.settings.sub_margin_l = Number(document.getElementById("subMarginL").value);
  clip.settings.sub_margin_r = Number(document.getElementById("subMarginR").value);
  programarGuardadoProyecto();
}

function renderCatalogoEstilos() {
  const cont = document.getElementById("catalogoEstilos");
  const activo = currentStyleId();
  const isFree = Boolean(state.user?.plan?.id === "free");
  const freeStyles = state.user?.plan?.allowed_sub_styles || ["dinamico", "limpio", "caja"];
  cont.innerHTML = "";
  ESTILOS_CATALOGO.forEach((st) => {
    const props = getEffectiveStyleProps(st.id);
    const locked = isFree && !freeStyles.includes(st.id);
    const btn = document.createElement("button");
    btn.className = "style-pill" + (st.id === activo ? " active" : "") + (locked ? " opacity-55" : "");
    btn.onclick = () => seleccionarEstiloSub(st.id);
    btn.innerHTML = `
      <div class="style-pill-name" style="color:${props.color};">${escapeHtml(st.nombre)}${locked ? ' <span class="text-[9px] text-primary">🔒 Pro</span>' : ""}</div>
      <div class="style-pill-desc">${escapeHtml(st.desc)}</div>
    `;
    cont.appendChild(btn);
  });
}

function seleccionarEstiloSub(styleId) {
  const isFree = Boolean(state.user?.plan?.id === "free");
  const freeStyles = state.user?.plan?.allowed_sub_styles || ["dinamico", "limpio", "caja"];
  if (isFree && !freeStyles.includes(styleId)) {
    abrirModalCuenta();
    _showStatusBox("cuentaLinkMsg", `El estilo "${styleId}" está disponible en Plan Plus o Pro.`, true);
    return;
  }
  const clip = activeClip();
  if (clip) {
    clip.settings.estilo = styleId;
    programarGuardadoProyecto();
  }
  renderCatalogoEstilos();
  cargarPropiedadesEstiloEnEditor(styleId);
}

function cargarPropiedadesEstiloEnEditor(styleId) {
  const p = getEffectiveStyleProps(styleId);
  document.getElementById("propFuente").value = p.fuente;
  document.getElementById("propTamano").value = p.tamano;
  document.getElementById("propColor").value = p.color;
  document.getElementById("propColorActivo").value = p.color_activo || "#22d3ee";
  document.getElementById("propFondoColor").value = p.fondo_color || "#0f172a";
  document.getElementById("propContorno").value = p.contorno;
  document.getElementById("propSombra").value = p.sombra;
  document.getElementById("propFondoOp").value = p.fondo_opacidad ?? 0;
  document.getElementById("propMaxPal").value = p.max_palabras_linea ?? 4;
  document.getElementById("propMayus").checked = !!p.mayusculas;
  document.getElementById("propNegrita").checked = p.negrita !== false;

  document.getElementById("valTamSub").textContent = String(p.tamano);
  document.getElementById("valContornoSub").textContent = String(p.contorno);
  document.getElementById("valSombraSub").textContent = String(p.sombra);
  document.getElementById("valFondoOp").textContent = String(p.fondo_opacidad ?? 0);
}

function leerPropsEditor() {
  return {
    fuente: document.getElementById("propFuente").value,
    tamano: Number(document.getElementById("propTamano").value),
    color: document.getElementById("propColor").value,
    color_activo: document.getElementById("propColorActivo").value,
    fondo_color: document.getElementById("propFondoColor").value,
    contorno: Number(document.getElementById("propContorno").value),
    sombra: Number(document.getElementById("propSombra").value),
    fondo_opacidad: Number(document.getElementById("propFondoOp").value),
    max_palabras_linea: Number(document.getElementById("propMaxPal").value) || 4,
    mayusculas: document.getElementById("propMayus").checked,
    negrita: document.getElementById("propNegrita").checked,
  };
}

function onEditarPropEstilo() {
  const id = currentStyleId();
  const props = leerPropsEditor();
  state.estilosCustom[id] = props;
  document.getElementById("valTamSub").textContent = String(props.tamano);
  document.getElementById("valContornoSub").textContent = String(props.contorno);
  document.getElementById("valSombraSub").textContent = String(props.sombra);
  document.getElementById("valFondoOp").textContent = String(props.fondo_opacidad);
  renderCatalogoEstilos();
}

async function guardarPropiedadesEstilo() {
  const id = currentStyleId();
  const props = leerPropsEditor();
  const res = await fetch("/api/estilo-propiedades", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ estilo_id: id, propiedades: props }),
  });
  const data = await res.json();
  if (data.ok) state.estilosCustom = data.estilos_custom || {};
}

async function resetPropiedadesEstilo() {
  const id = currentStyleId();
  const res = await fetch("/api/estilo-propiedades", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ estilo_id: id, propiedades: {}, reset: true }),
  });
  const data = await res.json();
  if (data.ok) {
    state.estilosCustom = data.estilos_custom || {};
    cargarPropiedadesEstiloEnEditor(id);
    renderCatalogoEstilos();
  }
}

async function establecerEstiloDefecto() {
  const id = currentStyleId();
  const res = await fetch("/api/estilo-defecto", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ estilo_defecto: id }),
  });
  const data = await res.json();
  if (data.ok) state.estiloDefecto = data.estilo_defecto;
}

/* Perfiles */
function llenarSelectPerfiles() {
  const sel = document.getElementById("selectPerfil");
  sel.innerHTML = "";
  Object.keys(state.perfiles).forEach((nombre) => {
    const opt = document.createElement("option");
    opt.value = nombre;
    opt.textContent = nombre;
    sel.appendChild(opt);
  });
}

function aplicarPerfilSeleccionado() {
  const nombre = document.getElementById("selectPerfil").value;
  const p = state.perfiles[nombre];
  const clip = activeClip();
  if (!p || !clip) return;
  clip.settings = { ...clip.settings, ...p };
  seleccionarClip(clip.id);
  programarGuardadoProyecto();
}

async function guardarPerfilActual() {
  const clip = activeClip();
  if (!clip) return;
  const nuevo = document.getElementById("nuevoNombrePerfil").value.trim();
  const nombre = nuevo || document.getElementById("selectPerfil").value || "Default";
  const s = clip.settings;
  const res = await fetch("/api/perfil", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      nombre,
      modo: s.modo,
      cam_pos: s.cam_pos,
      split_ratio: s.split_ratio,
      blur_sigma: s.blur_sigma,
      blur_zoom: s.blur_zoom,
      blur_dim: s.blur_dim,
      cam_crop: boxToCropStr(state.camBox),
      game_crop: boxToCropStr(state.gameBox),
      estilo: s.estilo,
      sub_margin_v: s.sub_margin_v,
      sub_margin_l: s.sub_margin_l,
      sub_margin_r: s.sub_margin_r,
    }),
  });
  const data = await res.json();
  if (data.ok) {
    state.perfiles = data.perfiles || {};
    llenarSelectPerfiles();
    document.getElementById("selectPerfil").value = nombre;
    document.getElementById("nuevoNombrePerfil").value = "";
  }
}

/* Transcripción editable (frases + palabras + tiempos) */
function obtenerSegmentosDelClip() {
  const clip = activeClip();
  if (!clip || !state.project) return [];
  const list = state.project.transcript || [];
  return list.filter((seg) => seg.end >= clip.start && seg.start <= clip.end);
}

function renderListaTranscripcion() {
  const cont = document.getElementById("listaTranscripcion");
  const segs = obtenerSegmentosDelClip();
  if (!segs.length) {
    cont.innerHTML = `<p class="hint">No hay frases transcritas dentro de este rango. Analiza el video o añade una frase manual.</p>`;
    return;
  }
  cont.innerHTML = "";
  segs.forEach((seg) => {
    const item = document.createElement("div");
    item.className = "seg-item";
    item.dataset.segId = String(seg.id);

    const wordsHtml = (seg.words || []).map((w, wIdx) => `
      <span class="word-chip">
        <span class="word-t" title="Ir a ${w.start.toFixed(2)}s" onclick="saltarATiempoExacto(${w.start})">${w.start.toFixed(1)}s</span>
        <input type="text" value="${escapeAttr(w.word)}" onchange="editarPalabra(${seg.id}, ${wIdx}, this.value)" />
      </span>
    `).join("");

    const spk = Math.max(0, Math.min(3, Number(seg.speaker || 0)));
    const spkCol = DEFAULT_VOICE_COLORS[spk] || "#ffffff";
    item.innerHTML = `
      <div class="seg-head">
        <span class="seg-time-badge" onclick="saltarATiempoExacto(${seg.start})">${fmtSegDec(seg.start)} → ${fmtSegDec(seg.end)}</span>
        <select onchange="cambiarSpeakerSeg(${seg.id}, this.value)" style="width:auto; padding:1px 4px; font-size:10px; color:${spkCol}; font-weight:700;" title="Hablante asignado">
          <option value="0" ${spk === 0 ? "selected" : ""}>Voz 1</option>
          <option value="1" ${spk === 1 ? "selected" : ""}>Voz 2</option>
          <option value="2" ${spk === 2 ? "selected" : ""}>Voz 3</option>
          <option value="3" ${spk === 3 ? "selected" : ""}>Voz 4</option>
        </select>
        <div style="display:flex; gap:4px; align-items:center;">
          <input type="number" step="0.1" value="${Number(seg.start).toFixed(2)}" style="width:62px; padding:2px 4px;" onchange="editarTiempoSeg(${seg.id}, 'start', this.value)" />
          <input type="number" step="0.1" value="${Number(seg.end).toFixed(2)}" style="width:62px; padding:2px 4px;" onchange="editarTiempoSeg(${seg.id}, 'end', this.value)" />
          <button class="btn-mini" title="Eliminar frase" onclick="eliminarSegmento(${seg.id})">✕</button>
        </div>
      </div>
      <textarea class="seg-text-input" onchange="editarTextoSegmento(${seg.id}, this.value)">${escapeHtml(seg.text)}</textarea>
      ${wordsHtml ? `<div class="words-wrap">${wordsHtml}</div>` : ""}
    `;
    cont.appendChild(item);
  });
}

function editarTextoSegmento(segId, nuevoTexto) {
  const seg = (state.project.transcript || []).find((s) => s.id === segId);
  if (!seg) return;
  const limpio = nuevoTexto.trim();
  seg.text = limpio;
  const tokens = limpio.split(/\s+/).filter(Boolean);
  if (tokens.length > 0) {
    const paso = Math.max(0.08, (seg.end - seg.start) / tokens.length);
    seg.words = tokens.map((tok, i) => ({
      start: Number((seg.start + i * paso).toFixed(3)),
      end: Number((seg.start + (i + 1) * paso).toFixed(3)),
      word: tok,
    }));
  } else {
    seg.words = [];
  }
  renderListaTranscripcion();
  programarGuardadoProyecto();
}

function editarPalabra(segId, wIdx, nuevoVal) {
  const seg = (state.project.transcript || []).find((s) => s.id === segId);
  if (!seg || !seg.words || !seg.words[wIdx]) return;
  seg.words[wIdx].word = nuevoVal.trim();
  seg.words = seg.words.filter((w) => w.word.length > 0);
  seg.text = seg.words.map((w) => w.word).join(" ").trim();
  renderListaTranscripcion();
  programarGuardadoProyecto();
}

function editarTiempoSeg(segId, campo, valor) {
  const seg = (state.project.transcript || []).find((s) => s.id === segId);
  if (!seg) return;
  const v = Math.max(0, Number(valor) || 0);
  seg[campo] = v;
  if (seg.end <= seg.start) seg.end = Number((seg.start + 0.4).toFixed(2));
  if (seg.words && seg.words.length) {
    const paso = (seg.end - seg.start) / seg.words.length;
    seg.words.forEach((w, i) => {
      w.start = Number((seg.start + i * paso).toFixed(3));
      w.end = Number((seg.start + (i + 1) * paso).toFixed(3));
    });
  }
  programarGuardadoProyecto();
}

function eliminarSegmento(segId) {
  if (!state.project) return;
  state.project.transcript = (state.project.transcript || []).filter((s) => s.id !== segId);
  renderListaTranscripcion();
  programarGuardadoProyecto();
}

function agregarFraseManual() {
  if (!state.project) return;
  const clip = activeClip();
  const videoEl = document.getElementById("videoSource");
  const cur = (state.browserPlayable && videoEl.readyState >= 1) ? videoEl.currentTime : (clip ? clip.start : 0);
  const start = Number(cur.toFixed(2));
  const end = Number((start + 2.2).toFixed(2));
  const id = Date.now();
  const nuevo = {
    id,
    start,
    end,
    text: "Nueva frase",
    words: [
      { start, end: Number((start + 1.0).toFixed(2)), word: "Nueva" },
      { start: Number((start + 1.0).toFixed(2)), end, word: "frase" },
    ],
  };
  state.project.transcript = state.project.transcript || [];
  state.project.transcript.push(nuevo);
  state.project.transcript.sort((a, b) => a.start - b.start);
  renderListaTranscripcion();
  programarGuardadoProyecto();
}

/* Análisis viral en segundo plano */
async function iniciarAnalisisViral() {
  if (!state.project || !state.project.video_path) {
    abrirModal("modalVideo");
    return;
  }
  const btn = document.getElementById("btnAnalizar");
  btn.disabled = true;
  document.getElementById("wrapProgresoAnalisis").style.display = "block";
  document.getElementById("fillProgresoAnalisis").style.width = "5%";
  document.getElementById("msgProgresoAnalisis").textContent = "Iniciando análisis...";

  const res = await fetch("/api/analizar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      project_id: state.project.id,
      video: state.project.video_path,
      num_clips: Number(document.getElementById("anaNumClips").value) || 12,
      min_dur: MIN_CLIP_SEG,
      target_dur: Number(document.getElementById("anaTargetDur").value) || 60,
      max_dur: MAX_CLIP_SEG,
      whisper_model: document.getElementById("anaWhisperModel").value,
      idioma: document.getElementById("anaIdioma").value,
      pista_audio: Number(document.getElementById("anaPistaAudio")?.value) || 0,
      pista_juego: document.getElementById("anaPistaJuego")?.value || "auto",
      game_profile_id: document.getElementById("anaGameProfile")?.value || "auto",
      user_context: (document.getElementById("anaUserContext")?.value || "").trim(),
      avoid_existing: Boolean(document.getElementById("anaExcludeExisting")?.checked),
    }),
  });
  const data = await res.json();
  if (!data.ok) {
    btn.disabled = false;
    document.getElementById("msgProgresoAnalisis").textContent = data.error || "No se pudo iniciar.";
    return;
  }
  monitorearAnalisis(data.job_id || "");
}

function monitorearAnalisis(jobId = "") {
  if (state.analysisPoller) clearInterval(state.analysisPoller);
  state.analysisPoller = setInterval(async () => {
    const endpoint = jobId ? `/api/jobs/${encodeURIComponent(jobId)}` : "/api/analisis-estado";
    const res = await fetch(endpoint);
    const raw = await res.json();
    const st = raw.job ? { ...raw.job, project: raw.project } : raw;
    document.getElementById("wrapProgresoAnalisis").style.display = "block";
    document.getElementById("fillProgresoAnalisis").style.width = `${st.progress || 0}%`;
    document.getElementById("msgProgresoAnalisis").textContent = st.message || "";

    if (!st.running) {
      clearInterval(state.analysisPoller);
      state.analysisPoller = null;
      document.getElementById("btnAnalizar").disabled = false;
      if (st.error) {
        document.getElementById("msgProgresoAnalisis").textContent = `Error: ${st.error}`;
      } else if (st.project) {
        aplicarProyectoCargado(st.project);
      }
    }
  }, 1200);
}

/* Generación del clip seleccionado (1 clip a la vez) */
async function generarClipActual(dlOpts = null) {
  const clip = activeClip();
  if (!state.project || !clip) return { ok: false, error: "Sin clip seleccionado" };
  const s = clip.settings;
  const btn = document.getElementById("btnGenerar");
  btn.disabled = true;
  const resTarget = (dlOpts && dlOpts.resolution) || "1080p";
  const fpsTarget = (dlOpts && dlOpts.fps) ? Number(dlOpts.fps) : null;
  document.getElementById("logRender").textContent = `Iniciando renderizado ${resTarget}...\n`;

  const transClip = obtenerSegmentosDelClip();
  const payload = {
    project_id: state.project.id,
    clip_id: clip.id,
    titulo: clip.title || "",
    video: state.project.video_path,
    inicio: fmtSeg(clip.start),
    fin: fmtSeg(clip.end),
    pista: Number(document.getElementById("pistaAudio").value) || 0,
    idioma: document.getElementById("idiomaClip").value,
    modo: s.modo,
    cam_pos: s.cam_pos,
    split_ratio: s.split_ratio,
    blur_sigma: s.blur_sigma,
    blur_zoom: s.blur_zoom,
    blur_dim: s.blur_dim,
    cam_crop: boxToCropStr(state.camBox),
    game_crop: boxToCropStr(state.gameBox),
    estilo: s.estilo,
    estilo_custom: {
      ...getEffectiveStyleProps(s.estilo),
      multi_voice: Boolean(s.multi_voice),
      speaker_styles: s.speaker_styles || defaultSpeakerStyles(),
    },
    subtitulos: s.subtitulos !== false,
    sub_margin_v: s.sub_margin_v,
    sub_margin_l: s.sub_margin_l,
    sub_margin_r: s.sub_margin_r,
    transcripcion: transClip,
    multimedia: clip.multimedia || null,
    solo_multimedia: Boolean(state.project && state.project.solo_multimedia),
    resolution: resTarget,
    fps: fpsTarget,
  };

  const res = await fetch("/api/generar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!data.ok) {
    btn.disabled = false;
    document.getElementById("logRender").textContent = data.error || "Error lanzando render.";
    if (data.upgrade_required) alert(data.error);
    return { ok: false, error: data.error || "Error lanzando render." };
  }

  return await new Promise((resolve) => {
    if (state.renderPoller) clearInterval(state.renderPoller);
    const jobId = data.job_id || "";
    state.renderPoller = setInterval(async () => {
      const r = await fetch(jobId ? `/api/jobs/${encodeURIComponent(jobId)}` : "/api/estado");
      const raw = await r.json();
      const st = raw.job ? {
        running: raw.job.running,
        log: `${raw.job.message || "Procesando..."} (${raw.job.progress || 0}%)`,
        error: raw.job.error,
        ultima_salida: (raw.job.result && raw.job.result.ultima_salida) || "",
      } : raw;
      const logEl = document.getElementById("logRender");
      logEl.textContent = st.log || "";
      logEl.scrollTop = logEl.scrollHeight;
      if (!st.running) {
        clearInterval(state.renderPoller);
        state.renderPoller = null;
        btn.disabled = false;
        if (!st.error && st.ultima_salida) {
          clip.exported_path = st.ultima_salida;
          document.getElementById("salidaLinkBox").textContent = `Clip guardado: ${st.ultima_salida}`;
          renderListaClips();
          resolve({ ok: true, path: st.ultima_salida });
        } else {
          resolve({ ok: false, error: st.error || "Falló la exportación." });
        }
      }
    }, 1000);
  });
}

async function abrirCarpetaSalida() {
  await fetch("/api/abrir-carpeta", { method: "POST" });
}

/* Auto-guardado del proyecto */
function programarGuardadoProyecto() {
  if (!state.project) return;
  document.getElementById("estadoGuardado").textContent = "Guardando...";
  if (state.saveTimer) clearTimeout(state.saveTimer);
  state.saveTimer = setTimeout(async () => {
    try {
      const res = await fetch("/api/proyecto/guardar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project: state.project }),
      });
      const data = await res.json();
      if (data.ok) {
        document.getElementById("estadoGuardado").textContent = "Guardado automático ✓";
      }
    } catch {
      document.getElementById("estadoGuardado").textContent = "Sin guardar";
    }
  }, 700);
}

/* Render loop en tiempo real para Vista Previa 9:16 + Lienzo 16:9 */
function iniciarLoopPreview() {
  const loop = () => {
    if (state.appMode === "recap") {
      actualizarPlayheadRecap();
      dibujarPreview169();
    } else {
      actualizarPlayhead();
      dibujarPreview916();
      dibujarLienzo169();
    }
    state.rafId = requestAnimationFrame(loop);
  };
  state.rafId = requestAnimationFrame(loop);
}

function actualizarPlayhead() {
  const clip = activeClip();
  const videoEl = document.getElementById("videoSource");
  if (!clip) return;

  if (state.browserPlayable && !videoEl.paused && videoEl.currentTime >= clip.end) {
    videoEl.currentTime = clip.start;
    state.mmSfxFired.clear();
    state.mmLastRelT = 0;
    if (state.mmMusicAudio.src) state.mmMusicAudio.currentTime = 0;
  }

  const cur = (state.browserPlayable && videoEl.readyState >= 1) ? videoEl.currentTime : clip.start;
  const { vStart, span } = getVodViewportBounds();
  const phEl = document.getElementById("playheadLine");
  if (phEl) {
    const pctPh = Math.max(0, Math.min(100, ((cur - vStart) / Math.max(1, span)) * 100));
    phEl.style.left = `${pctPh}%`;
  }

  const relCur = Math.max(0, cur - clip.start);
  const clipDur = Math.max(1, clip.end - clip.start);
  document.getElementById("playerTimeLabel").textContent = `${fmtMMSS(relCur)} / ${fmtMMSS(clipDur)}`;
  const tlHead = document.getElementById("tlPlayhead");
  const tlRuler = document.getElementById("tlRuler");
  if (tlHead && tlRuler && tlRuler.clientWidth > 10) {
    const pct = Math.max(0, Math.min(1, relCur / clipDur));
    tlHead.style.left = `${70 + pct * tlRuler.clientWidth}px`;
  }

  if (state.browserPlayable && !videoEl.paused) {
    const mm = ensureMultimedia(clip);
    videoEl.volume = Math.min(1.0, (Number(document.getElementById("playerVolume").value) || 0.9) * Number(mm.orig_volume ?? 1.0));
    (mm.sfx || []).forEach((s, idx) => {
      const key = `${clip.id}_${idx}_${s.start}`;
      if (!state.mmSfxFired.has(key) && relCur >= Number(s.start) && state.mmLastRelT <= Number(s.start) + 0.35) {
        state.mmSfxFired.add(key);
        const a = new Audio(`/api/media-file?path=${encodeURIComponent(s.path)}`);
        a.volume = Math.min(1.0, Number(s.volume ?? 0.9));
        a.play().catch(() => {});
      }
    });
    state.mmLastRelT = relCur;
  }
}

function obtenerFuenteVisual() {
  const videoEl = document.getElementById("videoSource");
  if (state.browserPlayable && videoEl.readyState >= 2 && videoEl.videoWidth > 0) {
    return { el: videoEl, w: videoEl.videoWidth, h: videoEl.videoHeight };
  }
  if (state.hasFallbackImg && state.fallbackImg.naturalWidth > 0) {
    return { el: state.fallbackImg, w: state.fallbackImg.naturalWidth, h: state.fallbackImg.naturalHeight };
  }
  return null;
}

function drawCover(ctx, src, box, dx, dy, dw, dh) {
  const scaleX = src.w / Math.max(1, state.videoW || src.w);
  const scaleY = src.h / Math.max(1, state.videoH || src.h);
  const sx = Math.max(0, Math.min(src.w - 1, box.x * scaleX));
  const sy = Math.max(0, Math.min(src.h - 1, box.y * scaleY));
  const sw = Math.max(10, Math.min(src.w - sx, box.w * scaleX));
  const sh = Math.max(10, Math.min(src.h - sy, box.h * scaleY));

  const targetRatio = dw / dh;
  const srcRatio = sw / sh;
  let rx = sx, ry = sy, rw = sw, rh = sh;
  if (srcRatio > targetRatio) {
    rw = sh * targetRatio;
    rx = sx + (sw - rw) / 2;
  } else {
    rh = sw / targetRatio;
    ry = sy + (sh - rh) / 2;
  }
  ctx.drawImage(src.el, rx, ry, rw, rh, dx, dy, dw, dh);
}

function getSubBoxRectCanvas(cw, ch) {
  const clip = activeClip();
  const s = (clip && clip.settings) || {};
  const mV = Number(s.sub_margin_v ?? 280);
  const mL = Number(s.sub_margin_l ?? 60);
  const mR = Number(s.sub_margin_r ?? 60);

  const scaleX = cw / 1080;
  const scaleY = ch / 1920;
  const x = mL * scaleX;
  const w = Math.max(60, (1080 - mL - mR) * scaleX);
  const h = 68;
  const bottomY = ch - mV * scaleY;
  const y = Math.max(8, Math.min(ch - h - 8, bottomY - h));
  return { x, y, w, h, bottomY };
}

function obtenerBloqueSubActual(tAbs) {
  const clip = activeClip();
  if (!clip || !state.project || !clip.settings || clip.settings.subtitulos === false) return null;
  const segs = obtenerSegmentosDelClip();
  const props = getEffectiveStyleProps(currentStyleId());
  const maxWords = Math.max(1, Number(props.max_palabras_linea) || 4);

  for (const seg of segs) {
    if (tAbs < seg.start || tAbs > seg.end) continue;
    const words = (seg.words && seg.words.length)
      ? seg.words
      : (seg.text || "").split(/\s+/).filter(Boolean).map((w, i, arr) => {
          const step = (seg.end - seg.start) / arr.length;
          return { start: seg.start + i * step, end: seg.start + (i + 1) * step, word: w };
        });

    for (let i = 0; i < words.length; i += maxWords) {
      const chunk = words.slice(i, i + maxWords);
      const cs = chunk[0].start;
      const ce = chunk[chunk.length - 1].end;
      if (tAbs >= cs && tAbs <= ce + 0.08) {
        return { chunk, cs, ce, speaker: Math.max(0, Math.min(3, Number(seg.speaker || 0))) };
      }
    }
  }
  return null;
}

function dibujarPreview916() {
  const canvas = document.getElementById("preview916");
  const ctx = canvas.getContext("2d");
  const cw = canvas.width;
  const ch = canvas.height;
  ctx.fillStyle = "#000";
  ctx.fillRect(0, 0, cw, ch);

  const clip = activeClip();
  const s = (clip && clip.settings) || construirDefaultSettings();
  const src = obtenerFuenteVisual();
  const videoElPrev = document.getElementById("videoSource");
  const tAbsPrev = (state.browserPlayable && videoElPrev.readyState >= 1) ? videoElPrev.currentTime : (clip ? clip.start : 0);
  const relTPrev = clip ? Math.max(0, tAbsPrev - clip.start) : 0;

  // Auto-Zooms dinámicos en vista previa (soporta direction "in" | "out")
  let zoomScale = 1.0;
  let zoomFx = 0.5;
  let zoomFy = 0.5;
  let activeZoomIdx = -1;
  let activeZoomObj = null;
  if (clip && clip.multimedia && Array.isArray(clip.multimedia.zooms)) {
    for (let zi = 0; zi < clip.multimedia.zooms.length; zi++) {
      const zm = clip.multimedia.zooms[zi];
      const zs = Number(zm.start ?? 0);
      const ze = Number(zm.end ?? 0);
      if (relTPrev >= zs && relTPrev <= ze && ze > zs + 0.1) {
        const zmax = Math.max(1.04, Math.min(1.85, Number(zm.zoom ?? 1.24)));
        const dir = String(zm.direction || "in").toLowerCase();
        let r = 1;
        if (dir === "out") {
          r = Math.max(0, 1 - (relTPrev - zs) / Math.max(0.25, ze - zs));
        } else {
          const ramp = Math.max(0.15, Math.min(0.35, (ze - zs) / 3));
          r = Math.min(1, (relTPrev - zs) / ramp, (ze - relTPrev) / ramp);
        }
        zoomScale = 1 + (zmax - 1) * r;
        zoomFx = Math.max(0.15, Math.min(0.85, Number(zm.focus_x_pct ?? 50) / 100));
        zoomFy = Math.max(0.15, Math.min(0.85, Number(zm.focus_y_pct ?? 35) / 100));
        activeZoomIdx = zi;
        activeZoomObj = zm;
        break;
      }
    }
  }
  state.canvasOverlayBoxes = [];

  ctx.save();
  if (zoomScale > 1.002) {
    ctx.translate(cw * zoomFx, ch * zoomFy);
    ctx.scale(zoomScale, zoomScale);
    ctx.translate(-cw * zoomFx, -ch * zoomFy);
  }
  if (src) {
    if (s.modo === "split") {
      const ratio = Math.max(0.2, Math.min(0.5, Number(s.split_ratio ?? 0.333)));
      const camH = Math.round(ch * ratio);
      const gameH = ch - camH;
      if (s.cam_pos === "bottom") {
        drawCover(ctx, src, state.gameBox, 0, 0, cw, gameH);
        drawCover(ctx, src, state.camBox, 0, gameH, cw, camH);
      } else {
        drawCover(ctx, src, state.camBox, 0, 0, cw, camH);
        drawCover(ctx, src, state.gameBox, 0, camH, cw, gameH);
      }
    } else if (s.modo === "gameplay_blur") {
      const sigma = Math.max(2, Math.round((Number(s.blur_sigma ?? 24) * cw) / 1080));
      ctx.save();
      ctx.filter = `blur(${sigma}px) brightness(${Math.max(0.35, 1 + Number(s.blur_dim ?? -0.18))})`;
      drawCover(ctx, src, state.gameBox, -20, -20, cw + 40, ch + 40);
      ctx.restore();

      const zoom = Number(s.blur_zoom ?? 1.0);
      const gRatio = state.gameBox.w / Math.max(1, state.gameBox.h);
      const fgW = cw * zoom;
      const fgH = fgW / gRatio;
      const fgX = (cw - fgW) / 2;
      const fgY = (ch - fgH) / 2;
      ctx.save();
      ctx.beginPath();
      ctx.rect(0, 0, cw, ch);
      ctx.clip();
      ctx.drawImage(
        src.el,
        state.gameBox.x, state.gameBox.y, state.gameBox.w, state.gameBox.h,
        fgX, fgY, fgW, fgH
      );
      ctx.restore();
    } else {
      drawCover(ctx, src, state.gameBox, 0, 0, cw, ch);
    }
  } else {
    ctx.fillStyle = "#64748b";
    ctx.font = "13px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("Cargando video / frame...", cw / 2, ch / 2);
  }
  ctx.restore();

  // Overlays multimedia en vivo: Imágenes / Stickers + Títulos en pantalla
  if (clip && clip.multimedia) {
    const videoEl = document.getElementById("videoSource");
    const tAbsM = (state.browserPlayable && videoEl.readyState >= 1) ? videoEl.currentTime : clip.start;
    const relT = Math.max(0, tAbsM - clip.start);

    (clip.multimedia.images || []).forEach((im, idx) => {
      if (relT < Number(im.start ?? 0) || relT > Number(im.end ?? 9999)) return;
      if (!im.path) return;
      let imgObj = state.mmImageCache[im.path];
      if (!imgObj) {
        imgObj = new Image();
        imgObj.src = `/api/media-file?path=${encodeURIComponent(im.path)}`;
        state.mmImageCache[im.path] = imgObj;
      }
      if (imgObj.complete && imgObj.naturalWidth > 0) {
        const wPx = (Number(im.width ?? 320) * cw) / 1080;
        const hPx = (wPx * imgObj.naturalHeight) / Math.max(1, imgObj.naturalWidth);
        const cx = (Number(im.x_pct ?? 50) / 100) * cw;
        const cy = (Number(im.y_pct ?? 25) / 100) * ch;
        ctx.save();
        ctx.globalAlpha = Math.max(0.05, Math.min(1, Number(im.opacity ?? 1)));
        ctx.drawImage(imgObj, cx - wPx / 2, cy - hPx / 2, wPx, hPx);
        ctx.restore();
        state.canvasOverlayBoxes.push({ key: "images", idx, x: cx - wPx / 2, y: cy - hPx / 2, w: wPx, h: hPx, resizable: true });
      }
    });

    (clip.multimedia.titles || []).forEach((tit, idx) => {
      if (relT < Number(tit.start ?? 0) || relT > Number(tit.end ?? 9999)) return;
      const txt = String(tit.text || "").trim();
      if (!txt) return;
      const fSize = Math.max(10, Math.round((Number(tit.size ?? 56) * cw) / 1080));
      const cx = (Number(tit.x_pct ?? 50) / 100) * cw;
      const cy = (Number(tit.y_pct ?? 14) / 100) * ch;
      ctx.save();
      ctx.font = `900 ${fSize}px "${tit.font || "Arial Black"}", Arial, sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      const mw = Math.min(cw - 16, ctx.measureText(txt).width + 20);
      const mh = fSize + 14;
      const bgOp = Number(tit.bg_opacity ?? 75) / 100;
      if (bgOp > 0) {
        ctx.save();
        ctx.globalAlpha = bgOp;
        ctx.fillStyle = tit.bg_color || "#0f172a";
        ctx.beginPath();
        ctx.roundRect(cx - mw / 2, cy - mh / 2, mw, mh, 6);
        ctx.fill();
        ctx.restore();
      }
      ctx.lineWidth = 2.5;
      ctx.strokeStyle = "#000000";
      ctx.strokeText(txt, cx, cy);
      ctx.fillStyle = tit.color || "#ffffff";
      ctx.fillText(txt, cx, cy);
      ctx.restore();
      state.canvasOverlayBoxes.push({ key: "titles", idx, x: cx - mw / 2, y: cy - mh / 2, w: mw, h: mh, resizable: true });
    });

    // Hooks Mixtos de 3 líneas (estilo Viro)
    (clip.multimedia.hooks_mixtos || []).forEach((h, idx) => {
      if (relT < Number(h.start ?? 0) || relT > Number(h.end ?? 9999)) return;
      const cx = (Number(h.x_pct ?? 50) / 100) * cw;
      const cy = (Number(h.y_pct ?? 30) / 100) * ch;
      const szMid = Math.max(13, Math.round((Number(h.size ?? 70) * cw) / 1080));
      const szSide = Math.max(10, Math.round(szMid * 0.62));
      const gap = Math.round(szMid * 0.92);
      ctx.save();
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      if (h.top) {
        ctx.font = `italic 700 ${szSide}px "Georgia", serif`;
        ctx.lineWidth = 3;
        ctx.strokeStyle = "#000000";
        ctx.strokeText(String(h.top), cx, cy - gap);
        ctx.fillStyle = "#ffffff";
        ctx.fillText(String(h.top), cx, cy - gap);
      }
      if (h.mid) {
        ctx.font = `900 ${szMid}px "Impact", "Arial Black", sans-serif`;
        ctx.lineWidth = 4;
        ctx.strokeStyle = "#090d16";
        ctx.shadowColor = h.accent_color || "#ef4444";
        ctx.shadowBlur = 10;
        ctx.strokeText(String(h.mid).toUpperCase(), cx, cy);
        ctx.fillStyle = h.accent_color || "#ef4444";
        ctx.fillText(String(h.mid).toUpperCase(), cx, cy);
      }
      if (h.bot) {
        ctx.shadowBlur = 0;
        ctx.font = `italic 700 ${szSide}px "Georgia", serif`;
        ctx.lineWidth = 3;
        ctx.strokeStyle = "#000000";
        ctx.strokeText(String(h.bot), cx, cy + gap);
        ctx.fillStyle = "#ffffff";
        ctx.fillText(String(h.bot), cx, cy + gap);
      }
      if (clip.multimedia.text_behind && s.modo === "split") {
        ctx.shadowBlur = 0;
        ctx.font = "bold 9px sans-serif";
        ctx.fillStyle = "rgba(78, 222, 163, 0.92)";
        ctx.fillText("◈ DETRÁS DE CÁMARA AL EXPORTAR", cx, cy + gap + szSide);
      }
      ctx.restore();
      const boxW = Math.min(cw - 24, cw * 0.84);
      const boxH = Math.max(54, gap * 2 + szSide + 14);
      state.canvasOverlayBoxes.push({ key: "hooks_mixtos", idx, x: cx - boxW / 2, y: cy - boxH / 2, w: boxW, h: boxH, resizable: true });
    });

    // Smart Overlays (Apple Glass / Neon Glow / Editorial Mono / Apple Light)
    (clip.multimedia.smart_overlays || []).forEach((ov, idx) => {
      if (relT < Number(ov.start ?? 0) || relT > Number(ov.end ?? 9999)) return;
      const cx = (Number(ov.x_pct ?? 50) / 100) * cw;
      const cy = (Number(ov.y_pct ?? 36) / 100) * ch;
      const cardW = Math.min(cw - 24, (Number(ov.width ?? 780) * cw) / 1080);
      const cardH = (ov.tags && ov.tags.length) || ov.stat ? 64 : 48;
      const theme = String(ov.theme || "apple_glass");
      let fill = "rgba(24, 32, 44, 0.84)";
      let stroke = "rgba(148, 163, 184, 0.5)";
      let txtCol = "#ffffff";
      let accCol = "#4edea3";
      if (theme === "neon_glow") {
        fill = "rgba(58, 18, 76, 0.85)";
        stroke = "#d946ef";
        accCol = "#22d3ee";
      } else if (theme === "editorial_mono") {
        fill = "rgba(18, 18, 18, 0.90)";
        stroke = "#e5e7eb";
        accCol = "#ef4444";
      } else if (theme === "apple_light") {
        fill = "rgba(241, 245, 249, 0.92)";
        stroke = "#cbd5e1";
        txtCol = "#0f172a";
        accCol = "#2563eb";
      }
      const x0 = cx - cardW / 2;
      const y0 = cy - cardH / 2;
      ctx.save();
      ctx.fillStyle = fill;
      ctx.strokeStyle = stroke;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.roundRect(x0, y0, cardW, cardH, 10);
      ctx.fill();
      ctx.stroke();
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      if (ov.kicker) {
        ctx.fillStyle = accCol;
        ctx.font = "bold 8px sans-serif";
        ctx.fillText(`● ${String(ov.kicker).toUpperCase().slice(0, 34)}`, x0 + 12, y0 + 13);
      }
      if (ov.title) {
        ctx.fillStyle = txtCol;
        ctx.font = "900 12px sans-serif";
        ctx.fillText(String(ov.title).slice(0, 32), x0 + 12, y0 + 30);
      }
      if (ov.stat) {
        ctx.textAlign = "right";
        ctx.fillStyle = accCol;
        ctx.font = "900 17px sans-serif";
        ctx.fillText(String(ov.stat), x0 + cardW - 12, cy - 3);
      }
      if (ov.tags && ov.tags.length) {
        ctx.textAlign = "left";
        ctx.fillStyle = accCol;
        ctx.font = "600 8px sans-serif";
        ctx.fillText(ov.tags.join("  ·  ").slice(0, 44), x0 + 12, y0 + cardH - 12);
      }
      ctx.restore();
      state.canvasOverlayBoxes.push({ key: "smart_overlays", idx, x: x0, y: y0, w: cardW, h: cardH, resizable: true });
    });

    if (activeZoomObj && activeZoomIdx >= 0) {
      const zcx = zoomFx * cw;
      const zcy = zoomFy * ch;
      state.canvasOverlayBoxes.push({ key: "zooms", idx: activeZoomIdx, x: zcx - 24, y: zcy - 24, w: 48, h: 48, resizable: false });
      if (state.selectedLayer && state.selectedLayer.key === "zooms" && state.selectedLayer.idx === activeZoomIdx) {
        ctx.save();
        ctx.strokeStyle = "#22d3ee";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(zcx, zcy, 18, 0, Math.PI * 2);
        ctx.moveTo(zcx - 24, zcy); ctx.lineTo(zcx + 24, zcy);
        ctx.moveTo(zcx, zcy - 24); ctx.lineTo(zcx, zcy + 24);
        ctx.stroke();
        ctx.fillStyle = "#22d3ee";
        ctx.font = "bold 9px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(`FOCO ZOOM ${(activeZoomObj.direction || "in").toUpperCase()}`, zcx, zcy - 24);
        ctx.restore();
      }
    }

    // Dibujar marco de selección activo sobre elemento seleccionado en Canvas
    if (state.selectedLayer) {
      const selBox = state.canvasOverlayBoxes.find(
        (b) => b.key === state.selectedLayer.key && b.idx === state.selectedLayer.idx
      );
      if (selBox && selBox.key !== "zooms") {
        ctx.save();
        ctx.strokeStyle = "#22d3ee";
        ctx.lineWidth = 2;
        ctx.setLineDash([5, 3]);
        ctx.strokeRect(selBox.x - 2, selBox.y - 2, selBox.w + 4, selBox.h + 4);
        ctx.setLineDash([]);
        if (selBox.resizable) {
          ctx.fillStyle = "#22d3ee";
          ctx.fillRect(selBox.x + selBox.w - 5, selBox.y + selBox.h - 5, 10, 10);
        }
        ctx.restore();
      }
    }

    // Motion Graphics cinéticos (pantalla completa Editorial B/N / Cinemático Oscuro)
    (clip.multimedia.motion_graphics || []).forEach((mg) => {
      if (relT < Number(mg.start ?? 0) || relT > Number(mg.end ?? 9999)) return;
      const isDark = mg.style === "cinematic_dark";
      ctx.save();
      ctx.fillStyle = isDark ? "rgba(10, 15, 26, 0.96)" : "rgba(229, 231, 235, 0.96)";
      ctx.fillRect(0, 0, cw, ch);
      const acc = isDark ? "#2563eb" : "#e11d48";
      ctx.fillStyle = acc;
      ctx.beginPath();
      ctx.roundRect(cw / 2 - 70, ch / 2 - 76, 140, 4, 2);
      ctx.fill();
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      if (mg.subtext) {
        ctx.fillStyle = isDark ? "#cbd5e1" : "#374151";
        ctx.font = "600 14px sans-serif";
        ctx.fillText(String(mg.subtext).slice(0, 34), cw / 2, ch / 2 - 46);
      }
      if (mg.headline) {
        ctx.fillStyle = isDark ? "#f8fafc" : "#111827";
        ctx.font = '900 22px "Arial Black", sans-serif';
        ctx.fillText(String(mg.headline).slice(0, 26), cw / 2, ch / 2 - 14);
      }
      if (mg.badge) {
        const bw = Math.min(cw - 40, Math.max(120, String(mg.badge).length * 11 + 30));
        ctx.fillStyle = acc;
        ctx.beginPath();
        ctx.roundRect(cw / 2 - bw / 2, ch / 2 + 16, bw, 34, 8);
        ctx.fill();
        ctx.fillStyle = "#ffffff";
        ctx.font = '900 16px "Arial Black", sans-serif';
        ctx.fillText(String(mg.badge).slice(0, 26), cw / 2, ch / 2 + 33);
      }
      ctx.restore();
    });
  }

  // Subtítulos en vivo + cuadro interactivo arrastrable
  if (s.subtitulos !== false && clip) {
    const box = getSubBoxRectCanvas(cw, ch);
    const videoEl = document.getElementById("videoSource");
    const tAbs = (state.browserPlayable && videoEl.readyState >= 1) ? videoEl.currentTime : clip.start;
    const activeBlk = obtenerBloqueSubActual(tAbs);
    const props = getEffectiveStyleProps(currentStyleId());
    const styleId = currentStyleId();
    const spkId = activeBlk ? (activeBlk.speaker || 0) : 0;
    const useMultiVoice = Boolean(s.multi_voice);
    const spkCfg = useMultiVoice ? ((s.speaker_styles && s.speaker_styles[spkId]) || { color: DEFAULT_VOICE_COLORS[spkId], font: "" }) : null;
    const effFont = (spkCfg && spkCfg.font) ? spkCfg.font : props.fuente;
    const effBaseColor = (spkCfg && spkCfg.color) ? spkCfg.color : props.color;

    const fontSize = Math.max(11, Math.round((props.tamano * cw) / 1080));
    const weight = props.negrita !== false ? "900" : "400";
    const italicPref = (styleId === "storytelling" || props.italica) ? "italic " : "";
    ctx.font = `${italicPref}${weight} ${fontSize}px "${effFont}", Arial, sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    const wordsToDraw = activeBlk
      ? activeBlk.chunk
      : [{ start: 0, end: 1, word: "VISTA" }, { start: 1, end: 2, word: "PREVIA" }, { start: 2, end: 3, word: "SUBTÍTULOS" }];

    let textWords = wordsToDraw.map((w) => ({
      ...w,
      txt: props.mayusculas ? w.word.toUpperCase() : w.word,
    }));

    if (styleId === "typer" && activeBlk) {
      const shown = textWords.filter((w) => tAbs >= w.start);
      textWords = shown.length ? shown : [textWords[0]];
    }

    const lineStr = textWords.map((w) => w.txt).join(" ");
    const cy = box.y + box.h / 2;
    const cx = box.x + box.w / 2;

    if (styleId === "caja" || styleId === "podcast_pro" || (props.fondo_opacidad || 0) > 0) {
      const op = (styleId === "caja" || styleId === "podcast_pro") && !props.fondo_opacidad ? 0.8 : (props.fondo_opacidad || 0) / 100;
      const metrics = ctx.measureText(lineStr);
      const pw = Math.min(box.w, metrics.width + 20);
      const ph = fontSize + 14;
      ctx.save();
      ctx.globalAlpha = op;
      ctx.fillStyle = props.fondo_color || "#0f172a";
      ctx.beginPath();
      ctx.roundRect(cx - pw / 2, cy - ph / 2, pw, ph, 6);
      ctx.fill();
      ctx.restore();
    }

    // Dibujar palabra por palabra con soporte para estilos dinámicos y múltiples voces
    const totalW = ctx.measureText(lineStr).width;
    let cursorX = cx - Math.min(box.w - 12, totalW) / 2;
    const scaleDown = totalW > box.w - 12 ? (box.w - 12) / totalW : 1;

    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(scaleDown, scaleDown);
    if (styleId === "mrbeast_bold") {
      ctx.rotate(-0.045);
    } else if (styleId === "comic_slam") {
      ctx.rotate(-0.03);
    }
    ctx.translate(-cx, -cy);

    const spaceW = ctx.measureText(" ").width;
    cursorX = cx - totalW / 2;
    const waveCols = ["#38bdf8", "#f472b6", "#4edea3", "#facc15"];
    const dynWordStyles = new Set([
      "hormozi", "storytelling", "editorial", "marca", "bounce_pop", "zoom_punch",
      "glitch_cyber", "wave_rgb", "highlight_pill", "mrbeast_bold", "arcade_pixel",
      "comic_slam", "podcast_pro",
    ]);

    textWords.forEach((w, wIdx) => {
      const ww = ctx.measureText(w.txt).width;
      const wx = cursorX + ww / 2;
      const isActive = activeBlk ? (tAbs >= w.start && tAbs <= w.end) : (w.txt === "PREVIA");
      const isPassed = activeBlk ? (tAbs >= w.start) : true;

      let fill = effBaseColor;
      if (dynWordStyles.has(styleId) && isActive) {
        fill = styleId === "wave_rgb" ? waveCols[wIdx % waveCols.length] : (props.color_activo || "#22d3ee");
      }
      if (styleId === "karaoke" && isPassed) fill = props.color_activo || "#ffffff";

      ctx.save();
      if (isActive && dynWordStyles.has(styleId)) {
        const wScale = styleId === "zoom_punch" ? 1.18 : (styleId === "bounce_pop" ? 1.15 : 1.10);
        ctx.translate(wx, cy);
        ctx.scale(wScale, wScale);
        if (styleId === "glitch_cyber") ctx.rotate(wIdx % 2 === 0 ? 0.05 : -0.05);
        ctx.translate(-wx, -cy);
      } else if (styleId === "horror_shake") {
        const shake = Math.sin(performance.now() * 0.03 + wIdx) * 1.6;
        ctx.translate(shake, 0);
      }

      ctx.lineWidth = Math.max(1, (props.contorno * cw) / 540);
      ctx.strokeStyle = (styleId === "storytelling" && isActive) ? "#450a0a" : (styleId === "highlight_pill" && isActive ? "#059669" : "#000000");
      ctx.shadowColor = (styleId === "storytelling" && isActive) ? "#ef4444" : ((styleId === "highlight_pill" && isActive) ? "#4edea3" : "rgba(0,0,0,0.8)");
      ctx.shadowBlur = (styleId === "storytelling" || styleId === "glitch_cyber" || styleId === "highlight_pill") && isActive ? 14 : (props.sombra || 0);
      if (props.contorno > 0) ctx.strokeText(w.txt, wx, cy);
      ctx.fillStyle = fill;
      ctx.fillText(w.txt, wx, cy);
      ctx.restore();
      cursorX += ww + spaceW;
    });
    ctx.restore();

    // Marco guía interactivo del cuadro de subtítulos
    ctx.save();
    ctx.strokeStyle = "rgba(250, 204, 21, 0.72)";
    ctx.lineWidth = 1.5;
    ctx.setLineDash([5, 4]);
    ctx.strokeRect(box.x, box.y, box.w, box.h);
    ctx.setLineDash([]);
    ctx.fillStyle = "#facc15";
    ctx.fillRect(box.x - 4, box.y + box.h / 2 - 6, 8, 12);
    ctx.fillRect(box.x + box.w - 4, box.y + box.h / 2 - 6, 8, 12);
    ctx.restore();
  }

  // Safe Zones 9:16 (TikTok / Reels / Shorts) - solo vista previa
  if (state.showSafeZones916) {
    ctx.save();
    ctx.fillStyle = "rgba(239, 68, 68, 0.22)";
    ctx.fillRect(0, 0, cw, ch * 0.11); // Barra superior
    ctx.fillRect(cw * 0.80, ch * 0.44, cw * 0.20, ch * 0.36); // Columna botones derecha
    ctx.fillRect(0, ch * 0.80, cw, ch * 0.20); // Zona descripción / música inferior

    ctx.strokeStyle = "rgba(78, 222, 163, 0.88)";
    ctx.lineWidth = 1.5;
    ctx.setLineDash([4, 4]);
    ctx.strokeRect(cw * 0.06, ch * 0.11, cw * 0.74, ch * 0.69);
    ctx.setLineDash([]);

    ctx.fillStyle = "rgba(255, 255, 255, 0.86)";
    ctx.font = "bold 9px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("ZONA SUPERIOR UI (TikTok / Shorts)", cw / 2, ch * 0.055);
    ctx.fillText("DESCRIPCIÓN / AUDIO / UI INFERIOR", cw * 0.42, ch * 0.90);
    ctx.fillStyle = "#4edea3";
    ctx.fillText("ZONA SEGURA", cw * 0.43, ch * 0.135);
    ctx.restore();
  }
}

/* Interacción directa sobre preview916 (Capas Viro, Imágenes, Títulos, Zooms y Subtítulos) */
(function setupSubBoxDrag() {
  const canvas = document.getElementById("preview916");
  const toCanvas = (e) => {
    const r = canvas.getBoundingClientRect();
    return {
      x: ((e.clientX - r.left) * canvas.width) / r.width,
      y: ((e.clientY - r.top) * canvas.height) / r.height,
    };
  };

  canvas.addEventListener("mousedown", (e) => {
    const clip = activeClip();
    if (!clip) return;
    const p = toCanvas(e);
    const mm = ensureMultimedia(clip);

    // 1. Probar overlays multimedia / Viro visibles (de arriba hacia abajo)
    const boxes = [...(state.canvasOverlayBoxes || [])].reverse();
    for (const b of boxes) {
      const onCorner = b.resizable && Math.abs(p.x - (b.x + b.w)) <= 12 && Math.abs(p.y - (b.y + b.h)) <= 12;
      const insideOv = p.x >= b.x && p.x <= b.x + b.w && p.y >= b.y && p.y <= b.y + b.h;
      if (onCorner || insideOv) {
        const item = (mm[b.key] || [])[b.idx];
        if (!item) continue;
        seleccionarCapaTimeline(b.key, b.idx, false);
        state.dragCanvasItem = {
          key: b.key,
          idx: b.idx,
          mode: onCorner ? "resize" : "move",
          startX: p.x,
          startY: p.y,
          origXPct: Number(b.key === "zooms" ? (item.focus_x_pct ?? 50) : (item.x_pct ?? 50)),
          origYPct: Number(b.key === "zooms" ? (item.focus_y_pct ?? 35) : (item.y_pct ?? 30)),
          origSize: Number(item.size ?? 64),
          origWidth: Number(item.width ?? 760),
        };
        return;
      }
    }

    // 2. Cuadro de subtítulos
    if (!clip.settings || clip.settings.subtitulos === false) return;
    const box = getSubBoxRectCanvas(canvas.width, canvas.height);

    const nearLeft = Math.abs(p.x - box.x) <= 12 && p.y >= box.y && p.y <= box.y + box.h;
    const nearRight = Math.abs(p.x - (box.x + box.w)) <= 12 && p.y >= box.y && p.y <= box.y + box.h;
    const inside = p.x >= box.x && p.x <= box.x + box.w && p.y >= box.y && p.y <= box.y + box.h;

    if (nearLeft || nearRight || inside) {
      enfocarElementoInspector("_sub", 0);
      state.dragSubBox = {
        mode: nearLeft ? "left" : nearRight ? "right" : "move",
        startX: p.x,
        startY: p.y,
        origV: Number(clip.settings.sub_margin_v ?? 280),
        origL: Number(clip.settings.sub_margin_l ?? 60),
        origR: Number(clip.settings.sub_margin_r ?? 60),
      };
    }
  });

  window.addEventListener("mousemove", (e) => {
    const clip = activeClip();
    if (!clip) return;
    const p = toCanvas(e);

    if (state.dragCanvasItem) {
      const d = state.dragCanvasItem;
      const mm = ensureMultimedia(clip);
      const item = (mm[d.key] || [])[d.idx];
      if (!item) return;
      const dxPct = ((p.x - d.startX) / canvas.width) * 100;
      const dyPct = ((p.y - d.startY) / canvas.height) * 100;
      if (d.mode === "move") {
        const nx = Math.max(8, Math.min(92, Math.round(d.origXPct + dxPct)));
        const ny = Math.max(8, Math.min(92, Math.round(d.origYPct + dyPct)));
        if (d.key === "zooms") {
          item.focus_x_pct = nx;
          item.focus_y_pct = ny;
        } else {
          item.x_pct = nx;
          item.y_pct = ny;
        }
      } else {
        const dxPx1080 = ((p.x - d.startX) * 1080) / canvas.width;
        if (d.key === "images" || d.key === "smart_overlays") {
          item.width = Math.max(120, Math.min(1020, Math.round(d.origWidth + dxPx1080 * 2)));
        } else {
          item.size = Math.max(24, Math.min(120, Math.round(d.origSize + dxPx1080 * 0.25)));
        }
      }
      renderSelectedLayerBar();
      return;
    }

    if (!state.dragSubBox) return;
    const dx1080 = ((p.x - state.dragSubBox.startX) * 1080) / canvas.width;
    const dy1920 = ((p.y - state.dragSubBox.startY) * 1920) / canvas.height;
    const s = clip.settings;

    if (state.dragSubBox.mode === "move") {
      const boxW = 1080 - state.dragSubBox.origL - state.dragSubBox.origR;
      const newL = Math.max(20, Math.min(1060 - boxW, Math.round(state.dragSubBox.origL + dx1080)));
      const newR = Math.max(20, 1080 - newL - boxW);
      const newV = Math.max(50, Math.min(1650, Math.round(state.dragSubBox.origV - dy1920)));
      s.sub_margin_l = newL;
      s.sub_margin_r = newR;
      s.sub_margin_v = newV;
    } else if (state.dragSubBox.mode === "left") {
      s.sub_margin_l = Math.max(20, Math.min(820 - state.dragSubBox.origR, Math.round(state.dragSubBox.origL + dx1080)));
    } else if (state.dragSubBox.mode === "right") {
      s.sub_margin_r = Math.max(20, Math.min(820 - state.dragSubBox.origL, Math.round(state.dragSubBox.origR - dx1080)));
    }

    document.getElementById("subMarginV").value = s.sub_margin_v;
    document.getElementById("subMarginL").value = s.sub_margin_l;
    document.getElementById("subMarginR").value = s.sub_margin_r;
    actualizarEtiquetasSubArea();
  });

  window.addEventListener("mouseup", () => {
    if (state.dragCanvasItem) {
      state.dragCanvasItem = null;
      renderPanelMultimedia();
      renderViroTimeline();
      programarGuardadoProyecto();
    }
    if (state.dragSubBox) {
      state.dragSubBox = null;
      programarGuardadoProyecto();
    }
  });
})();

/* Lienzo de recorte (Cámara + Juego) */
function dibujarLienzo169() {
  const card = document.getElementById("cardCrop169");
  if (!card.classList.contains("visible")) return;
  const canvas = document.getElementById("lienzo");
  const ctx = canvas.getContext("2d");
  const cw = canvas.width;
  const ch = canvas.height;
  ctx.fillStyle = "#000";
  ctx.fillRect(0, 0, cw, ch);

  const src = obtenerFuenteVisual();
  if (src) {
    ctx.drawImage(src.el, 0, 0, cw, ch);
  }
  state.gameBox = clampCropBox(state.gameBox);
  state.camBox = clampCropBox(state.camBox);
  const sx = cw / Math.max(1, state.videoW);
  const sy = ch / Math.max(1, state.videoH);

  const drawBox = (box, color, label) => {
    const rawX = box.x * sx;
    const rawY = box.y * sy;
    const rawW = box.w * sx;
    const rawH = box.h * sy;
    // Mantener trazo y asas siempre dentro del área visible aunque el recuadro esté en los bordes 0..videoW
    const x = Math.max(2, Math.min(cw - 6, rawX));
    const y = Math.max(2, Math.min(ch - 6, rawY));
    const w = Math.max(14, Math.min(cw - x - 2, rawW - Math.max(0, x - rawX)));
    const h = Math.max(14, Math.min(ch - y - 2, rawH - Math.max(0, y - rawY)));

    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = 3;
    ctx.strokeRect(x, y, w, h);

    const lblY = y >= 24 ? y - 22 : y + 2;
    ctx.fillStyle = color;
    ctx.fillRect(x, lblY, Math.min(92, w), 22);
    ctx.fillStyle = "#fff";
    ctx.font = "bold 12px sans-serif";
    ctx.fillText(label, x + 6, lblY + 15);

    // 4 asas de esquina bien visibles dentro del marco
    const hs = 12;
    ctx.fillStyle = color;
    ctx.strokeStyle = "#fff";
    ctx.lineWidth = 1.5;
    [[x, y], [x + w - hs, y], [x, y + h - hs], [x + w - hs, y + h - hs]].forEach(([hx, hy]) => {
      ctx.fillRect(hx, hy, hs, hs);
      ctx.strokeRect(hx, hy, hs, hs);
    });
    ctx.restore();
  };

  drawBox(state.gameBox, "#3b82f6", "GAMEPLAY");
  if (document.getElementById("modoEncuadre").value === "split") {
    drawBox(state.camBox, "#10b981", "CÁMARA");
  }
}

(function setupCropDrag169() {
  const canvas = document.getElementById("lienzo");
  const toVid = (e) => {
    const r = canvas.getBoundingClientRect();
    return {
      x: ((e.clientX - r.left) * state.videoW) / Math.max(1, r.width),
      y: ((e.clientY - r.top) * state.videoH) / Math.max(1, r.height),
    };
  };

  canvas.addEventListener("mousedown", (e) => {
    const p = toVid(e);
    const tol = Math.max(44, Math.round(Math.max(state.videoW, state.videoH) * 0.04));
    const targets = document.getElementById("modoEncuadre").value === "split"
      ? [["cam", state.camBox], ["game", state.gameBox]]
      : [["game", state.gameBox]];

    for (const [name, box] of targets) {
      const nearL = Math.abs(p.x - box.x) <= tol;
      const nearR = Math.abs(p.x - (box.x + box.w)) <= tol;
      const nearT = Math.abs(p.y - box.y) <= tol;
      const nearB = Math.abs(p.y - (box.y + box.h)) <= tol;
      let corner = null;
      if (nearR && nearB) corner = "br";
      else if (nearL && nearB) corner = "bl";
      else if (nearR && nearT) corner = "tr";
      else if (nearL && nearT) corner = "tl";

      const inside = p.x >= box.x && p.x <= box.x + box.w && p.y >= box.y && p.y <= box.y + box.h;
      if (corner || inside) {
        state.dragCrop = {
          name,
          mode: corner ? `resize_${corner}` : "move",
          sx: p.x,
          sy: p.y,
          orig: { ...box },
        };
        return;
      }
    }
  });

  window.addEventListener("mousemove", (e) => {
    if (!state.dragCrop) return;
    const p = toVid(e);
    const dx = p.x - state.dragCrop.sx;
    const dy = p.y - state.dragCrop.sy;
    const box = state.dragCrop.name === "cam" ? state.camBox : state.gameBox;
    const orig = state.dragCrop.orig;
    const vw = Math.max(160, Number(state.videoW) || 1920);
    const vh = Math.max(160, Number(state.videoH) || 1080);
    const minSz = Math.min(80, vw, vh);
    const m = state.dragCrop.mode;

    if (m === "move") {
      box.x = Math.max(0, Math.min(vw - box.w, Math.round(orig.x + dx)));
      box.y = Math.max(0, Math.min(vh - box.h, Math.round(orig.y + dy)));
    } else if (m === "resize_br") {
      box.w = Math.max(minSz, Math.min(vw - orig.x, Math.round(orig.w + dx)));
      box.h = Math.max(minSz, Math.min(vh - orig.y, Math.round(orig.h + dy)));
    } else if (m === "resize_bl") {
      const nx = Math.max(0, Math.min(orig.x + orig.w - minSz, Math.round(orig.x + dx)));
      box.w = orig.x + orig.w - nx;
      box.x = nx;
      box.h = Math.max(minSz, Math.min(vh - orig.y, Math.round(orig.h + dy)));
    } else if (m === "resize_tr") {
      box.w = Math.max(minSz, Math.min(vw - orig.x, Math.round(orig.w + dx)));
      const ny = Math.max(0, Math.min(orig.y + orig.h - minSz, Math.round(orig.y + dy)));
      box.h = orig.y + orig.h - ny;
      box.y = ny;
    } else if (m === "resize_tl") {
      const nx = Math.max(0, Math.min(orig.x + orig.w - minSz, Math.round(orig.x + dx)));
      const ny = Math.max(0, Math.min(orig.y + orig.h - minSz, Math.round(orig.y + dy)));
      box.w = orig.x + orig.w - nx;
      box.h = orig.y + orig.h - ny;
      box.x = nx;
      box.y = ny;
    }
    document.getElementById("camCropInput").value = boxToCropStr(state.camBox);
    document.getElementById("gameCropInput").value = boxToCropStr(state.gameBox);
  });

  window.addEventListener("mouseup", () => {
    if (state.dragCrop) {
      const clip = activeClip();
      if (clip) {
        clip.settings.cam_crop = boxToCropStr(state.camBox);
        clip.settings.game_crop = boxToCropStr(state.gameBox);
        programarGuardadoProyecto();
      }
      state.dragCrop = null;
    }
  });
})();

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function escapeAttr(str) {
  return escapeHtml(str).replace(/'/g, "&#39;");
}

/* Multimedia: Imágenes, Títulos, Música, SFX y Capas Viro */
function ensureMultimedia(clip) {
  const base = {
    images: [],
    titles: [],
    music: null,
    sfx: [],
    orig_volume: 1.0,
    hooks_mixtos: [],
    smart_overlays: [],
    motion_graphics: [],
    zooms: [],
    hook_clip: null,
    storyboard: [],
    text_behind: false,
  };
  if (!clip) return base;
  if (!clip.multimedia) {
    clip.multimedia = base;
  } else {
    clip.multimedia.images = clip.multimedia.images || [];
    clip.multimedia.titles = clip.multimedia.titles || [];
    clip.multimedia.sfx = clip.multimedia.sfx || [];
    clip.multimedia.hooks_mixtos = clip.multimedia.hooks_mixtos || [];
    clip.multimedia.smart_overlays = clip.multimedia.smart_overlays || [];
    clip.multimedia.motion_graphics = clip.multimedia.motion_graphics || [];
    clip.multimedia.zooms = clip.multimedia.zooms || [];
    clip.multimedia.storyboard = clip.multimedia.storyboard || [];
    clip.multimedia.text_behind = Boolean(clip.multimedia.text_behind);
  }
  return clip.multimedia;
}

function toggleSafeZones916() {
  state.showSafeZones916 = !state.showSafeZones916;
  const btn = document.getElementById("btnSafeZones916");
  if (btn) {
    btn.classList.toggle("bg-secondary/20", state.showSafeZones916);
    btn.classList.toggle("text-secondary", state.showSafeZones916);
  }
}

function onToggleTextBehindMM(checked) {
  const clip = activeClip();
  if (!clip) return;
  const mm = ensureMultimedia(clip);
  mm.text_behind = Boolean(checked);
  if (mm.text_behind && Array.isArray(mm.hooks_mixtos)) {
    mm.hooks_mixtos.forEach((h) => {
      if (Number(h.y_pct ?? 30) > 26) h.y_pct = 19;
    });
  }
  renderViroTimeline();
  programarGuardadoProyecto();
}

function renderStoryboardBox(mm) {
  const box = document.getElementById("viroStoryboardBox");
  if (!box) return;
  const sb = (mm && Array.isArray(mm.storyboard)) ? mm.storyboard : [];
  if (!sb.length) {
    box.style.display = "none";
    box.innerHTML = "";
    return;
  }
  box.style.display = "flex";
  box.innerHTML = `<div class="text-[10px] font-bold text-primary uppercase">Storyboard de Edición Dinámica</div>`;
  sb.forEach((step) => {
    const row = document.createElement("button");
    row.type = "button";
    row.className = "text-left bg-surface-container-low hover:bg-surface-container-high border border-outline-variant/25 rounded-lg p-1.5 text-[10px] transition";
    row.innerHTML = `
      <div class="flex justify-between gap-1 text-secondary font-semibold"><span>${escapeHtml(step.label)}</span><span class="font-mono text-tertiary">${escapeHtml(step.time)}</span></div>
      ${step.voice_cue ? `<div class="text-on-surface truncate">"${escapeHtml(step.voice_cue)}"</div>` : ""}
      <div class="text-on-surface-variant">${escapeHtml(step.reason || "")}</div>
    `;
    row.onclick = () => {
      const m = String(step.time || "").match(/(\d+(?:\.\d+)?)s/);
      const rel = m ? Number(m[1]) : 0;
      const clip = activeClip();
      const videoEl = document.getElementById("videoSource");
      if (clip && state.browserPlayable) {
        videoEl.currentTime = Math.min(clip.end, Math.max(clip.start, clip.start + rel + 0.05));
      }
    };
    box.appendChild(row);
  });
}

async function aplicarAutoEdicionViro(remix = false) {
  const clip = activeClip();
  if (!clip) {
    alert("Selecciona o carga un clip primero.");
    return;
  }
  const btn = document.getElementById("btnAutoEditarViro");
  const btnRemix = document.getElementById("btnRemezclarViro");
  const msgEl = document.getElementById("viroStatusMsg");
  if (btn) btn.disabled = true;
  if (btnRemix) btnRemix.disabled = true;
  if (remix) {
    state.viroVariantSeed = (Number(state.viroVariantSeed) || 0) + 1;
  } else {
    state.viroVariantSeed = 0;
  }
  if (msgEl) {
    msgEl.textContent = remix
      ? `Generando variación #${state.viroVariantSeed + 1} (LORE/META, hook y zooms)...`
      : "Analizando voz, subtítulos, LORE/META y clímax de audio...";
    msgEl.style.display = "block";
  }
  try {
    const options = {
      profile_id: document.getElementById("viroSelProfile")?.value || "auto",
      user_goal: document.getElementById("viroUserContext")?.value?.trim() || "",
      idioma: document.getElementById("idiomaClip")?.value || "es",
      hook_cold_open: document.getElementById("viroChkHookColdOpen")?.checked !== false,
      hook_zoom: document.getElementById("viroSelHookZoom")?.value || "zoom_in",
      hook_mixto: document.getElementById("viroChkHook")?.checked !== false,
      smart_overlays: document.getElementById("viroChkOverlays")?.checked !== false,
      overlay_theme: document.getElementById("viroSelOverlayTheme")?.value || "apple_glass",
      motion_graphics: document.getElementById("viroChkMG")?.checked !== false,
      mg_style: document.getElementById("viroSelMGStyle")?.value || "editorial_bn",
      auto_zooms: document.getElementById("viroChkZooms")?.checked !== false,
      sfx: document.getElementById("viroChkSfx")?.checked !== false,
      apply_storytelling: document.getElementById("viroChkStorytelling")?.checked !== false,
      text_behind: Boolean(document.getElementById("viroChkTextBehind")?.checked),
      intensity: document.getElementById("viroSelIntensity")?.value || "dinamico",
      variant_seed: Number(state.viroVariantSeed) || 0,
    };
    const res = await fetch("/api/clip/auto-editar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        project_id: (state.project && state.project.id) || "",
        clip_id: clip.id,
        video_path: (state.project && state.project.video_path) || "",
        clip,
        options,
      }),
    });
    const data = await res.json();
    if (!data.ok) throw new Error(data.error || "Error aplicando Edición Dinámica");
    clip.multimedia = data.multimedia;
    if (Array.isArray(data.transcript) && data.transcript.length && state.project) {
      state.project.transcript = data.transcript;
      renderListaTranscripcion();
    }
    if (data.story_context && state.project) {
      state.project.story_context = data.story_context;
    }
    if (data.estilo && clip.settings) {
      clip.settings.estilo = data.estilo;
      clip.settings.subtitulos = true;
      const chkSub = document.getElementById("checkSubtitulos");
      if (chkSub) chkSub.checked = true;
      renderCatalogoEstilos();
      cargarPropiedadesEstiloEnEditor(data.estilo);
    }
    state.mmSfxFired = new Set();
    renderPanelMultimedia();
    renderStoryboardBox(clip.multimedia);
    cambiarModoTimeline("tracks");
    programarGuardadoProyecto();
    if (msgEl) {
      const ctxLbl = (data.story_context && data.story_context.label) || "Perfil detectado";
      msgEl.textContent = `✓ Storyboard listo (${ctxLbl}). Haz clic en cualquier capa del Cronograma o Vista Previa para ajustarla.`;
      msgEl.style.display = "block";
    }
  } catch (e) {
    alert(e.message);
  } finally {
    if (btn) btn.disabled = false;
    if (btnRemix) btnRemix.disabled = false;
  }
}

/* ==================== CRONOGRAMA MULTI-PISTA ESTILO FILMORA ==================== */
function cambiarModoTimeline(mode) {
  state.timelineMode = mode === "tracks" ? "tracks" : "range";
  document.getElementById("btnTlModeRange")?.classList.toggle("active", state.timelineMode === "range");
  document.getElementById("btnTlModeTracks")?.classList.toggle("active", state.timelineMode === "tracks");
  const rp = document.getElementById("tlRangePanel");
  const tp = document.getElementById("tlTracksPanel");
  if (rp) rp.style.display = state.timelineMode === "range" ? "block" : "none";
  if (tp) tp.style.display = state.timelineMode === "tracks" ? "flex" : "none";
  if (state.timelineMode === "tracks") {
    renderViroTimeline();
  }
}

function enfocarElementoInspector(key, idx = 0) {
  document.querySelectorAll(".inspector-focus-highlight").forEach((el) => el.classList.remove("inspector-focus-highlight"));
  if (!key) return;

  if (key === "_sub") {
    cambiarTabInspector("subtitulos");
    const card = document.getElementById("cardSubsEstilo");
    if (card) {
      card.classList.add("inspector-focus-highlight");
      card.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    return;
  }

  cambiarTabInspector("multimedia");
  renderPanelMultimedia();

  const cardMap = {
    hook_clip: "cardCapasDinamicas",
    hooks_mixtos: "cardCapasDinamicas",
    smart_overlays: "cardCapasDinamicas",
    motion_graphics: "cardCapasDinamicas",
    zooms: "cardCapasDinamicas",
    images: "cardImagenesMM",
    titles: "cardTitulosMM",
    _mus: "cardMusicaMM",
    sfx: "cardSfxMM",
  };
  const cardEl = document.getElementById(cardMap[key] || "cardCapasDinamicas");
  if (cardEl) cardEl.classList.add("inspector-focus-highlight");

  requestAnimationFrame(() => {
    const rowEl = key === "_mus"
      ? document.getElementById("cardMusicaMM")
      : document.querySelector(`#paneMultimedia [data-layer-key="${key}"][data-layer-idx="${idx}"]`);
    if (rowEl) {
      rowEl.classList.add("inspector-focus-highlight");
      rowEl.scrollIntoView({ behavior: "smooth", block: "center" });
    } else if (cardEl) {
      cardEl.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  });
}

function seleccionarCapaTimeline(key, idx, seekToStart = true) {
  state.selectedLayer = key ? { key, idx } : null;
  const clip = activeClip();
  const videoEl = document.getElementById("videoSource");
  if (seekToStart && clip && key && state.browserPlayable) {
    const mm = ensureMultimedia(clip);
    if (key === "hook_clip" && mm.hook_clip) {
      videoEl.currentTime = Math.min(clip.end, clip.start + Number(mm.hook_clip.src_start || 0));
    } else if (Array.isArray(mm[key]) && mm[key][idx]) {
      const s = Number(mm[key][idx].start ?? 0);
      videoEl.currentTime = Math.min(clip.end, clip.start + s + 0.08);
    }
  }
  renderViroTimeline();
  if (key) enfocarElementoInspector(key, idx);
}

function renderSelectedLayerBar() {
  const bar = document.getElementById("tlSelectedBar");
  if (!bar) return;
  const clip = activeClip();
  if (!clip || !state.selectedLayer) {
    bar.innerHTML = `<span class="text-on-surface-variant">Haz clic en un bloque del cronograma o directamente sobre un elemento de la vista previa 9:16.</span>`;
    return;
  }
  const mm = ensureMultimedia(clip);
  const { key, idx } = state.selectedLayer;
  if (key === "hook_clip" && mm.hook_clip) {
    const hc = mm.hook_clip;
    bar.innerHTML = `
      <strong class="text-secondary">🎣 Hook Cold-Open</strong>
      <label class="flex items-center gap-1"><input type="checkbox" ${hc.enabled ? "checked" : ""} onchange="editarHookClipCampo('enabled', this.checked)" /> Activo</label>
      <span>Origen:</span>
      <input type="number" step="0.2" min="0" value="${hc.src_start}" style="width:52px;" onchange="editarHookClipCampo('src_start', Number(this.value))" />
      <span>→</span>
      <input type="number" step="0.2" min="0.5" value="${hc.src_end}" style="width:52px;" onchange="editarHookClipCampo('src_end', Number(this.value))" />
      <select onchange="editarHookClipCampo('zoom', this.value)" style="width:auto;">
        <option value="zoom_in" ${hc.zoom === "zoom_in" ? "selected" : ""}>Zoom In</option>
        <option value="zoom_out" ${hc.zoom === "zoom_out" ? "selected" : ""}>Zoom Out</option>
        <option value="none" ${hc.zoom === "none" ? "selected" : ""}>Sin Zoom</option>
      </select>
      <span class="text-on-surface-variant truncate max-w-[180px]" title="${escapeAttr(hc.reason || "")}">${escapeHtml(hc.cue_text || "")}</span>
    `;
    return;
  }
  const item = Array.isArray(mm[key]) ? mm[key][idx] : null;
  if (!item) {
    state.selectedLayer = null;
    bar.innerHTML = `<span class="text-on-surface-variant">Capa no encontrada.</span>`;
    return;
  }
  const dur = Math.max(1, clip.end - clip.start);
  let extra = "";
  if (key === "hooks_mixtos") {
    extra = `<input type="text" value="${escapeAttr(item.mid || "")}" placeholder="Frase Hook" style="flex:1; min-width:110px;" onchange="editarItemMM('hooks_mixtos', ${idx}, 'mid', this.value)" />
             <input type="color" value="${item.accent_color || "#ef4444"}" style="width:26px; height:22px; padding:0;" oninput="editarItemMM('hooks_mixtos', ${idx}, 'accent_color', this.value)" />`;
  } else if (key === "smart_overlays") {
    extra = `<input type="text" value="${escapeAttr(item.title || "")}" placeholder="Título Card" style="flex:1; min-width:110px;" onchange="editarItemMM('smart_overlays', ${idx}, 'title', this.value)" />
             <select onchange="editarItemMM('smart_overlays', ${idx}, 'theme', this.value)" style="width:auto;">
               <option value="apple_glass" ${item.theme === "apple_glass" ? "selected" : ""}>Apple Glass</option>
               <option value="neon_glow" ${item.theme === "neon_glow" ? "selected" : ""}>Neon Glow</option>
               <option value="editorial_mono" ${item.theme === "editorial_mono" ? "selected" : ""}>Editorial</option>
               <option value="apple_light" ${item.theme === "apple_light" ? "selected" : ""}>Apple Claro</option>
             </select>`;
  } else if (key === "motion_graphics") {
    extra = `<input type="text" value="${escapeAttr(item.headline || "")}" placeholder="Titular MG" style="flex:1; min-width:110px;" onchange="editarItemMM('motion_graphics', ${idx}, 'headline', this.value)" />`;
  } else if (key === "titles") {
    extra = `<input type="text" value="${escapeAttr(item.text || "")}" placeholder="Texto título" style="flex:1; min-width:110px;" onchange="editarItemMM('titles', ${idx}, 'text', this.value)" />`;
  } else if (key === "zooms") {
    extra = `<select onchange="editarItemMM('zooms', ${idx}, 'direction', this.value)" style="width:auto;">
               <option value="in" ${(item.direction || "in") === "in" ? "selected" : ""}>Zoom In</option>
               <option value="out" ${item.direction === "out" ? "selected" : ""}>Zoom Out</option>
             </select>
             <input type="number" step="0.05" min="1.05" max="1.8" value="${item.zoom || 1.24}" style="width:52px;" onchange="editarItemMM('zooms', ${idx}, 'zoom', Number(this.value))" />`;
  } else {
    extra = `<span class="text-on-surface truncate">${escapeHtml(item.name || key)}</span>`;
  }

  bar.innerHTML = `
    <span class="text-primary font-bold shrink-0">${escapeHtml(key)}</span>
    ${extra}
    <span class="text-on-surface-variant">In:</span>
    <input type="number" step="0.1" min="0" max="${dur}" value="${Number(item.start ?? 0).toFixed(1)}" style="width:50px;" onchange="editarItemMM('${key}', ${idx}, 'start', Number(this.value))" />
    <span class="text-on-surface-variant">Fin:</span>
    <input type="number" step="0.1" min="0.2" max="${dur}" value="${Number(item.end ?? Math.min(dur, Number(item.start ?? 0) + 0.5)).toFixed(1)}" style="width:50px;" onchange="editarItemMM('${key}', ${idx}, 'end', Number(this.value))" />
    <button type="button" class="btn-mini text-error" onclick="eliminarItemMM('${key}', ${idx}); state.selectedLayer=null; renderViroTimeline();">Borrar</button>
  `;
}

function editarHookClipCampo(campo, valor) {
  const clip = activeClip();
  if (!clip) return;
  const mm = ensureMultimedia(clip);
  mm.hook_clip = mm.hook_clip || { enabled: false, src_start: 0, src_end: 1.6, zoom: "zoom_in", transition: "fadewhite" };
  mm.hook_clip[campo] = valor;
  renderSelectedLayerBar();
  renderViroTimeline();
  programarGuardadoProyecto();
}

function renderViroTimeline() {
  const trackList = document.getElementById("tlTrackList");
  const ruler = document.getElementById("tlRuler");
  if (!trackList || !ruler) return;
  const clip = activeClip();
  if (!clip) {
    trackList.innerHTML = "";
    ruler.innerHTML = "";
    return;
  }
  const dur = Math.max(1, clip.end - clip.start);
  const mm = ensureMultimedia(clip);
  renderSelectedLayerBar();
  renderStoryboardBox(mm);

  // Regla de segundos
  ruler.innerHTML = "";
  const step = dur <= 15 ? 2 : dur <= 45 ? 5 : 10;
  for (let t = 0; t <= dur; t += step) {
    const tick = document.createElement("span");
    tick.style.cssText = `position:absolute; left:${(t / dur) * 100}%; top:2px; transform:translateX(-50%); pointer-events:none;`;
    tick.textContent = `${t}s`;
    ruler.appendChild(tick);
  }
  ruler.onmousedown = (e) => {
    const r = ruler.getBoundingClientRect();
    const seek = (clientX) => {
      const pct = Math.max(0, Math.min(1, (clientX - r.left) / Math.max(1, r.width)));
      const videoEl = document.getElementById("videoSource");
      if (state.browserPlayable) {
        videoEl.currentTime = clip.start + pct * dur;
      }
    };
    seek(e.clientX);
    const onMove = (ev) => seek(ev.clientX);
    const onUp = () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
  };

  // Bloques por pista estilo Filmora
  const segsClip = ((state.project && state.project.transcript) || []).filter(
    (s) => s.end >= clip.start && s.start <= clip.end
  );
  const tracks = [
    {
      label: "🎣 Hook",
      blocks: [
        ...(mm.hook_clip && mm.hook_clip.enabled ? [{
          key: "hook_clip", idx: 0, start: Number(mm.hook_clip.src_start || 0), end: Number(mm.hook_clip.src_end || 1.6),
          text: `Clímax (${mm.hook_clip.zoom || "zoom_in"})`, color: "#7c3aed", lock: true,
        }] : []),
        ...(mm.hooks_mixtos || []).map((h, i) => ({
          key: "hooks_mixtos", idx: i, start: Number(h.start ?? 0), end: Number(h.end ?? 3),
          text: `3L: ${h.mid || "Hook"}`, color: "#be123c",
        })),
      ],
    },
    {
      label: "💬 Subs",
      blocks: segsClip.slice(0, 40).map((s, i) => ({
        key: "_sub", idx: i,
        start: Math.max(0, s.start - clip.start),
        end: Math.min(dur, Math.max(s.start - clip.start + 0.4, s.end - clip.start)),
        text: s.text || "",
        color: "#0284c7",
        lock: true,
      })),
    },
    {
      label: "⚡ Zoom/MG",
      blocks: [
        ...(mm.zooms || []).map((z, i) => ({
          key: "zooms", idx: i, start: Number(z.start ?? 0), end: Number(z.end ?? 2),
          text: `Zoom ${(z.direction || "in").toUpperCase()}`, color: "#0d9488",
        })),
        ...(mm.motion_graphics || []).map((m, i) => ({
          key: "motion_graphics", idx: i, start: Number(m.start ?? 0), end: Number(m.end ?? 2),
          text: `MG: ${m.headline || m.style}`, color: "#d97706",
        })),
      ],
    },
    {
      label: "🧊 Overlays",
      blocks: [
        ...(mm.smart_overlays || []).map((o, i) => ({
          key: "smart_overlays", idx: i, start: Number(o.start ?? 0), end: Number(o.end ?? 3),
          text: o.title || "Card", color: "#2563eb",
        })),
        ...(mm.titles || []).map((t, i) => ({
          key: "titles", idx: i, start: Number(t.start ?? 0), end: Number(t.end ?? 2),
          text: t.text || "Título", color: "#059669",
        })),
        ...(mm.images || []).map((im, i) => ({
          key: "images", idx: i, start: Number(im.start ?? 0), end: Number(im.end ?? 3),
          text: im.name || "Sticker", color: "#4f46e5",
        })),
      ],
    },
    {
      label: "🔊 Audio/SFX",
      blocks: [
        ...(mm.music && mm.music.path ? [{
          key: "_mus", idx: 0, start: 0, end: dur,
          text: `🎵 ${mm.music.name || "Música"} (${Math.round(Number(mm.music.volume ?? 0.1) * 100)}%)`,
          color: "#0f766e", lock: true,
        }] : []),
        ...(mm.sfx || []).map((sx, i) => ({
          key: "sfx", idx: i, start: Number(sx.start ?? 0), end: Math.min(dur, Number(sx.start ?? 0) + 0.8),
          text: `🔊 ${sx.name || "SFX"}`, color: "#9333ea",
        })),
      ],
    },
  ];

  trackList.innerHTML = "";
  tracks.forEach((tr) => {
    const row = document.createElement("div");
    row.className = "tl-row";
    const lbl = document.createElement("div");
    lbl.className = "tl-label";
    lbl.textContent = tr.label;
    const lane = document.createElement("div");
    lane.className = "tl-lane";

    tr.blocks.forEach((blk) => {
      const s = Math.max(0, Math.min(dur - 0.2, blk.start));
      const e = Math.max(s + 0.3, Math.min(dur, blk.end));
      const leftPct = (s / dur) * 100;
      const widthPct = Math.max(2.5, ((e - s) / dur) * 100);
      const isSel = state.selectedLayer && state.selectedLayer.key === blk.key && state.selectedLayer.idx === blk.idx;

      const el = document.createElement("div");
      el.className = "tl-clip" + (isSel ? " selected" : "");
      el.style.left = `${leftPct}%`;
      el.style.width = `${widthPct}%`;
      el.style.background = blk.color;
      el.title = `${blk.text} (${s.toFixed(1)}s - ${e.toFixed(1)}s)`;
      el.textContent = blk.text;

      if (!blk.lock) {
        const hL = document.createElement("span");
        hL.className = "tl-handle left";
        hL.dataset.mode = "left";
        const hR = document.createElement("span");
        hR.className = "tl-handle right";
        hR.dataset.mode = "right";
        el.appendChild(hL);
        el.appendChild(hR);
      }

      el.onmousedown = (ev) => {
        ev.stopPropagation();
        if (blk.key === "_sub" || blk.key === "_mus") {
          const videoEl = document.getElementById("videoSource");
          if (state.browserPlayable) videoEl.currentTime = clip.start + s;
          enfocarElementoInspector(blk.key, blk.idx);
          return;
        }
        seleccionarCapaTimeline(blk.key, blk.idx, blk.key === "hook_clip" || ev.detail >= 2);
        if (blk.lock) return;

        const targetMode = (ev.target && ev.target.dataset && ev.target.dataset.mode) || "move";
        const item = (mm[blk.key] || [])[blk.idx];
        if (!item) return;
        const laneRect = lane.getBoundingClientRect();
        const startX = ev.clientX;
        const origS = Number(item.start ?? s);
        const origE = Number(item.end ?? e);

        const onMove = (me) => {
          const dt = ((me.clientX - startX) / Math.max(1, laneRect.width)) * dur;
          if (targetMode === "move") {
            const len = Math.max(0.4, origE - origS);
            const ns = Math.max(0, Math.min(dur - len, origS + dt));
            item.start = Number(ns.toFixed(2));
            if (blk.key !== "sfx") item.end = Number((ns + len).toFixed(2));
          } else if (targetMode === "left") {
            const ns = Math.max(0, Math.min(origE - 0.3, origS + dt));
            item.start = Number(ns.toFixed(2));
          } else {
            const ne = Math.min(dur, Math.max(origS + 0.3, origE + dt));
            item.end = Number(ne.toFixed(2));
          }
          el.style.left = `${(Number(item.start ?? 0) / dur) * 100}%`;
          if (blk.key !== "sfx") {
            el.style.width = `${Math.max(2.5, ((Number(item.end ?? e) - Number(item.start ?? 0)) / dur) * 100)}%`;
          }
          renderSelectedLayerBar();
        };
        const onUp = () => {
          window.removeEventListener("mousemove", onMove);
          window.removeEventListener("mouseup", onUp);
          renderPanelMultimedia();
          renderViroTimeline();
          programarGuardadoProyecto();
        };
        window.addEventListener("mousemove", onMove);
        window.addEventListener("mouseup", onUp);
      };

      lane.appendChild(el);
    });

    row.appendChild(lbl);
    row.appendChild(lane);
    trackList.appendChild(row);
  });
}

function agregarViroElementoManual(tipo) {
  const clip = activeClip();
  if (!clip) return;
  const mm = ensureMultimedia(clip);
  const dur = Math.max(2, clip.end - clip.start);
  const videoEl = document.getElementById("videoSource");
  const relCur = (state.browserPlayable && videoEl.readyState >= 1) ? Math.max(0, videoEl.currentTime - clip.start) : 1.0;
  const s = Number(relCur.toFixed(1));
  const e = Number(Math.min(dur, s + 2.6).toFixed(1));

  if (tipo === "hooks_mixtos") {
    mm.hooks_mixtos.push({
      top: "Por qué nadie",
      mid: "SE DA CUENTA DE ESTO",
      bot: "mira el detalle",
      start: 0.1,
      end: Math.min(dur, 3.3),
      x_pct: 50,
      y_pct: mm.text_behind ? 19 : 30,
      size: 68,
      accent_color: "#ef4444",
    });
  } else if (tipo === "smart_overlays") {
    mm.smart_overlays.push({
      theme: document.getElementById("viroSelOverlayTheme")?.value || "apple_glass",
      kicker: "INSIGHT DEL CLIP",
      title: "Momento decisivo",
      tags: ["Gameplay", "Highlight"],
      stat: "95%",
      start: s,
      end: e,
      x_pct: 50,
      y_pct: 36,
      width: 780,
    });
  } else if (tipo === "motion_graphics") {
    mm.motion_graphics.push({
      style: document.getElementById("viroSelMGStyle")?.value || "editorial_bn",
      subtext: "Momento clave",
      headline: "¿Qué acaba de pasar?",
      badge: "¡IMPOSIBLE!",
      start: s,
      end: Number(Math.min(dur, s + 2.0).toFixed(1)),
    });
  } else if (tipo === "zooms") {
    mm.zooms.push({ start: s, end: e, zoom: 1.25, direction: "in", focus_x_pct: 50, focus_y_pct: 32 });
  }
  renderPanelMultimedia();
  renderViroTimeline();
  programarGuardadoProyecto();
}

function sincronizarAudioMultimedia(playing) {
  const clip = activeClip();
  const mm = ensureMultimedia(clip);
  if (!playing || !mm.music || !mm.music.path) {
    state.mmMusicAudio.pause();
    return;
  }
  const url = `/api/media-file?path=${encodeURIComponent(mm.music.path)}`;
  if (!state.mmMusicAudio.src.endsWith(url)) {
    state.mmMusicAudio.src = url;
  }
  state.mmMusicAudio.loop = true;
  state.mmMusicAudio.volume = Math.max(0, Math.min(1, Number(mm.music.volume ?? 0.10)));
  state.mmMusicAudio.play().catch(() => {});
}

function editarSmartOverlayTags(idx, rawVal) {
  const clip = activeClip();
  if (!clip) return;
  const mm = ensureMultimedia(clip);
  if (!mm.smart_overlays || !mm.smart_overlays[idx]) return;
  mm.smart_overlays[idx].tags = String(rawVal || "").split(",").map((s) => s.trim()).filter(Boolean).slice(0, 4);
  renderViroTimeline();
  programarGuardadoProyecto();
}

function renderPanelMultimedia() {
  const clip = activeClip();
  const mm = ensureMultimedia(clip);
  const dur = clip ? Math.max(1, clip.end - clip.start) : 60;

  // Sincronizar checkbox de Texto detrás de cámara y capas de Edición Dinámica
  const chkBehind = document.getElementById("viroChkTextBehind");
  if (chkBehind) chkBehind.checked = Boolean(mm.text_behind);

  const viroCont = document.getElementById("listaViroElementosMM");
  if (viroCont) {
    const items = [];
    if (mm.hook_clip) items.push({ tipo: "hook_clip", label: "Hook Clímax (Cold Open)", i: 0, item: mm.hook_clip });
    (mm.hooks_mixtos || []).forEach((h, i) => items.push({ tipo: "hooks_mixtos", label: "Hook 3 líneas", i, item: h }));
    (mm.smart_overlays || []).forEach((o, i) => items.push({ tipo: "smart_overlays", label: "Smart Overlay", i, item: o }));
    (mm.motion_graphics || []).forEach((m, i) => items.push({ tipo: "motion_graphics", label: "Motion Graphic", i, item: m }));
    (mm.zooms || []).forEach((z, i) => items.push({ tipo: "zooms", label: `Auto-Zoom ${i + 1}`, i, item: z }));

    viroCont.innerHTML = items.length ? "" : `<span class="meta-line">Sin capas de Edición Dinámica activas</span>`;
    items.forEach(({ tipo, label, i, item }) => {
      const row = document.createElement("div");
      row.className = "seg-item";
      row.dataset.layerKey = tipo;
      row.dataset.layerIdx = String(i);
      const isSel = state.selectedLayer && state.selectedLayer.key === tipo && state.selectedLayer.idx === i;
      if (isSel) row.classList.add("inspector-focus-highlight");

      if (tipo === "hook_clip") {
        row.innerHTML = `
          <div class="seg-head">
            <span class="text-[10px] font-bold text-secondary shrink-0">🎣 ${escapeHtml(label)}</span>
            <label class="flex items-center gap-1 text-[11px] m-0"><input type="checkbox" ${item.enabled ? "checked" : ""} onchange="editarHookClipCampo('enabled', this.checked)" /> Activo</label>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Origen Inicio (s)</label><input type="number" step="0.1" min="0" max="${dur}" value="${Number(item.src_start ?? 0).toFixed(1)}" onchange="editarHookClipCampo('src_start', Number(this.value))" /></div>
            <div class="field-col"><label>Origen Fin (s)</label><input type="number" step="0.1" min="0.5" max="${dur}" value="${Number(item.src_end ?? 1.6).toFixed(1)}" onchange="editarHookClipCampo('src_end', Number(this.value))" /></div>
            <div class="field-col"><label>Zoom</label>
              <select onchange="editarHookClipCampo('zoom', this.value)">
                <option value="zoom_in" ${(item.zoom || "zoom_in") === "zoom_in" ? "selected" : ""}>Zoom In</option>
                <option value="zoom_out" ${item.zoom === "zoom_out" ? "selected" : ""}>Zoom Out</option>
                <option value="none" ${item.zoom === "none" ? "selected" : ""}>Corte limpio</option>
              </select>
            </div>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Transición</label>
              <select onchange="editarHookClipCampo('transition', this.value)">
                <option value="fadewhite" ${(item.transition || "fadewhite") === "fadewhite" ? "selected" : ""}>Flash blanco</option>
                <option value="fade" ${item.transition === "fade" ? "selected" : ""}>Fade suave</option>
                <option value="cut" ${item.transition === "cut" ? "selected" : ""}>Corte directo</option>
              </select>
            </div>
            <div class="field-col"><label>Referencia voz</label><input type="text" value="${escapeAttr(item.cue_text || "")}" onchange="editarHookClipCampo('cue_text', this.value)" /></div>
          </div>
        `;
      } else if (tipo === "hooks_mixtos") {
        row.innerHTML = `
          <div class="seg-head">
            <span class="text-[10px] font-bold text-primary shrink-0">🎯 ${escapeHtml(label)}</span>
            <input type="color" value="${item.accent_color || "#ef4444"}" title="Color acento" style="width:28px; height:22px; padding:0;" oninput="editarItemMM('hooks_mixtos', ${i}, 'accent_color', this.value)" />
            <button class="btn-mini" onclick="eliminarItemMM('hooks_mixtos', ${i})">✕</button>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Línea superior</label><input type="text" value="${escapeAttr(item.top || "")}" onchange="editarItemMM('hooks_mixtos', ${i}, 'top', this.value)" /></div>
            <div class="field-col"><label>Línea inferior</label><input type="text" value="${escapeAttr(item.bot || "")}" onchange="editarItemMM('hooks_mixtos', ${i}, 'bot', this.value)" /></div>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Frase central (impacto)</label><input type="text" value="${escapeAttr(item.mid || "")}" onchange="editarItemMM('hooks_mixtos', ${i}, 'mid', this.value)" /></div>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Inicio (s)</label><input type="number" step="0.1" min="0" max="${dur}" value="${item.start ?? 0}" onchange="editarItemMM('hooks_mixtos', ${i}, 'start', Number(this.value))" /></div>
            <div class="field-col"><label>Fin (s)</label><input type="number" step="0.1" min="0.2" max="${dur}" value="${item.end ?? 2}" onchange="editarItemMM('hooks_mixtos', ${i}, 'end', Number(this.value))" /></div>
            <div class="field-col"><label>Tamaño</label><input type="number" step="2" min="28" max="110" value="${item.size ?? 68}" onchange="editarItemMM('hooks_mixtos', ${i}, 'size', Number(this.value))" /></div>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Pos X %</label><input type="range" min="10" max="90" value="${item.x_pct ?? 50}" oninput="editarItemMM('hooks_mixtos', ${i}, 'x_pct', Number(this.value))" /></div>
            <div class="field-col"><label>Pos Y %</label><input type="range" min="10" max="88" value="${item.y_pct ?? 30}" oninput="editarItemMM('hooks_mixtos', ${i}, 'y_pct', Number(this.value))" /></div>
          </div>
        `;
      } else if (tipo === "smart_overlays") {
        row.innerHTML = `
          <div class="seg-head">
            <span class="text-[10px] font-bold text-primary shrink-0">🧊 ${escapeHtml(label)}</span>
            <select onchange="editarItemMM('smart_overlays', ${i}, 'theme', this.value)" style="width:auto;">
              <option value="apple_glass" ${(item.theme || "apple_glass") === "apple_glass" ? "selected" : ""}>Apple Glass</option>
              <option value="neon_glow" ${item.theme === "neon_glow" ? "selected" : ""}>Neon Glow</option>
              <option value="editorial_mono" ${item.theme === "editorial_mono" ? "selected" : ""}>Editorial Mono</option>
              <option value="apple_light" ${item.theme === "apple_light" ? "selected" : ""}>Apple Claro</option>
            </select>
            <button class="btn-mini" onclick="eliminarItemMM('smart_overlays', ${i})">✕</button>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Etiqueta</label><input type="text" value="${escapeAttr(item.kicker || "")}" onchange="editarItemMM('smart_overlays', ${i}, 'kicker', this.value)" /></div>
            <div class="field-col"><label>Dato / %</label><input type="text" value="${escapeAttr(item.stat || "")}" onchange="editarItemMM('smart_overlays', ${i}, 'stat', this.value)" /></div>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Título</label><input type="text" value="${escapeAttr(item.title || "")}" onchange="editarItemMM('smart_overlays', ${i}, 'title', this.value)" /></div>
            <div class="field-col"><label>Tags (coma)</label><input type="text" value="${escapeAttr((item.tags || []).join(", "))}" onchange="editarSmartOverlayTags(${i}, this.value)" /></div>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Inicio (s)</label><input type="number" step="0.1" min="0" max="${dur}" value="${item.start ?? 0}" onchange="editarItemMM('smart_overlays', ${i}, 'start', Number(this.value))" /></div>
            <div class="field-col"><label>Fin (s)</label><input type="number" step="0.1" min="0.2" max="${dur}" value="${item.end ?? 2}" onchange="editarItemMM('smart_overlays', ${i}, 'end', Number(this.value))" /></div>
            <div class="field-col"><label>Ancho px</label><input type="number" step="20" min="500" max="1000" value="${item.width ?? 780}" onchange="editarItemMM('smart_overlays', ${i}, 'width', Number(this.value))" /></div>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Pos X %</label><input type="range" min="15" max="85" value="${item.x_pct ?? 50}" oninput="editarItemMM('smart_overlays', ${i}, 'x_pct', Number(this.value))" /></div>
            <div class="field-col"><label>Pos Y %</label><input type="range" min="12" max="88" value="${item.y_pct ?? 36}" oninput="editarItemMM('smart_overlays', ${i}, 'y_pct', Number(this.value))" /></div>
          </div>
        `;
      } else if (tipo === "motion_graphics") {
        row.innerHTML = `
          <div class="seg-head">
            <span class="text-[10px] font-bold text-primary shrink-0">⚡ ${escapeHtml(label)}</span>
            <select onchange="editarItemMM('motion_graphics', ${i}, 'style', this.value)" style="width:auto;">
              <option value="editorial_bn" ${(item.style || "editorial_bn") === "editorial_bn" ? "selected" : ""}>Editorial B/N</option>
              <option value="cinematic_dark" ${item.style === "cinematic_dark" ? "selected" : ""}>Cinemático Oscuro</option>
            </select>
            <button class="btn-mini" onclick="eliminarItemMM('motion_graphics', ${i})">✕</button>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Subtítulo</label><input type="text" value="${escapeAttr(item.subtext || "")}" onchange="editarItemMM('motion_graphics', ${i}, 'subtext', this.value)" /></div>
            <div class="field-col"><label>Pastilla / Badge</label><input type="text" value="${escapeAttr(item.badge || "")}" onchange="editarItemMM('motion_graphics', ${i}, 'badge', this.value)" /></div>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Titular principal</label><input type="text" value="${escapeAttr(item.headline || "")}" onchange="editarItemMM('motion_graphics', ${i}, 'headline', this.value)" /></div>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Inicio (s)</label><input type="number" step="0.1" min="0" max="${dur}" value="${item.start ?? 0}" onchange="editarItemMM('motion_graphics', ${i}, 'start', Number(this.value))" /></div>
            <div class="field-col"><label>Fin (s)</label><input type="number" step="0.1" min="0.2" max="${dur}" value="${item.end ?? 2}" onchange="editarItemMM('motion_graphics', ${i}, 'end', Number(this.value))" /></div>
          </div>
        `;
      } else {
        row.innerHTML = `
          <div class="seg-head">
            <span class="text-[10px] font-bold text-primary shrink-0">🔍 ${escapeHtml(label)}</span>
            <select onchange="editarItemMM('zooms', ${i}, 'direction', this.value)" style="width:auto;">
              <option value="in" ${(item.direction || "in") === "in" ? "selected" : ""}>Zoom In</option>
              <option value="out" ${item.direction === "out" ? "selected" : ""}>Zoom Out</option>
            </select>
            <button class="btn-mini" onclick="eliminarItemMM('zooms', ${i})">✕</button>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Inicio (s)</label><input type="number" step="0.1" min="0" max="${dur}" value="${item.start ?? 0}" onchange="editarItemMM('zooms', ${i}, 'start', Number(this.value))" /></div>
            <div class="field-col"><label>Fin (s)</label><input type="number" step="0.1" min="0.2" max="${dur}" value="${item.end ?? 2}" onchange="editarItemMM('zooms', ${i}, 'end', Number(this.value))" /></div>
            <div class="field-col"><label>Factor</label><input type="number" step="0.04" min="1.05" max="1.85" value="${item.zoom || 1.24}" onchange="editarItemMM('zooms', ${i}, 'zoom', Number(this.value))" /></div>
          </div>
          <div class="field-row">
            <div class="field-col"><label>Foco X %</label><input type="range" min="15" max="85" value="${item.focus_x_pct ?? 50}" oninput="editarItemMM('zooms', ${i}, 'focus_x_pct', Number(this.value))" /></div>
            <div class="field-col"><label>Foco Y %</label><input type="range" min="15" max="85" value="${item.focus_y_pct ?? 35}" oninput="editarItemMM('zooms', ${i}, 'focus_y_pct', Number(this.value))" /></div>
          </div>
        `;
      }
      viroCont.appendChild(row);
    });
  }

  // Imágenes
  const imgCont = document.getElementById("listaImagenesMM");
  imgCont.innerHTML = (mm.images || []).length ? "" : `<span class="meta-line">Sin imágenes agregadas</span>`;
  (mm.images || []).forEach((im, idx) => {
    const row = document.createElement("div");
    row.className = "seg-item";
    row.dataset.layerKey = "images";
    row.dataset.layerIdx = String(idx);
    if (state.selectedLayer && state.selectedLayer.key === "images" && state.selectedLayer.idx === idx) {
      row.classList.add("inspector-focus-highlight");
    }
    row.innerHTML = `
      <div class="seg-head">
        <strong style="font-size:11px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${escapeHtml(im.name || "Imagen")}</strong>
        <button class="btn-mini" onclick="eliminarItemMM('images', ${idx})">✕</button>
      </div>
      <div class="field-row">
        <div class="field-col"><label>Inicio (s)</label><input type="number" step="0.5" min="0" max="${dur}" value="${im.start}" onchange="editarItemMM('images', ${idx}, 'start', Number(this.value))" /></div>
        <div class="field-col"><label>Fin (s)</label><input type="number" step="0.5" min="0.5" max="${dur}" value="${im.end}" onchange="editarItemMM('images', ${idx}, 'end', Number(this.value))" /></div>
        <div class="field-col"><label>Ancho px</label><input type="number" step="20" min="60" max="1080" value="${im.width}" onchange="editarItemMM('images', ${idx}, 'width', Number(this.value))" /></div>
      </div>
      <div class="field-row">
        <div class="field-col"><label>Pos X %</label><input type="range" min="5" max="95" value="${im.x_pct}" oninput="editarItemMM('images', ${idx}, 'x_pct', Number(this.value))" /></div>
        <div class="field-col"><label>Pos Y %</label><input type="range" min="5" max="95" value="${im.y_pct}" oninput="editarItemMM('images', ${idx}, 'y_pct', Number(this.value))" /></div>
        <div class="field-col"><label>Opacidad</label><input type="range" min="0.1" max="1" step="0.05" value="${im.opacity}" oninput="editarItemMM('images', ${idx}, 'opacity', Number(this.value))" /></div>
      </div>
    `;
    imgCont.appendChild(row);
  });

  // Títulos
  const titCont = document.getElementById("listaTitulosMM");
  titCont.innerHTML = (mm.titles || []).length ? "" : `<span class="meta-line">Sin títulos agregados</span>`;
  (mm.titles || []).forEach((t, idx) => {
    const row = document.createElement("div");
    row.className = "seg-item";
    row.dataset.layerKey = "titles";
    row.dataset.layerIdx = String(idx);
    if (state.selectedLayer && state.selectedLayer.key === "titles" && state.selectedLayer.idx === idx) {
      row.classList.add("inspector-focus-highlight");
    }
    row.innerHTML = `
      <div class="seg-head">
        <input type="text" value="${escapeAttr(t.text)}" style="flex:1;" onchange="editarItemMM('titles', ${idx}, 'text', this.value)" />
        <button class="btn-mini" onclick="eliminarItemMM('titles', ${idx})">✕</button>
      </div>
      <div class="field-row">
        <div class="field-col"><label>Inicio (s)</label><input type="number" step="0.5" min="0" max="${dur}" value="${t.start}" onchange="editarItemMM('titles', ${idx}, 'start', Number(this.value))" /></div>
        <div class="field-col"><label>Fin (s)</label><input type="number" step="0.5" min="0.5" max="${dur}" value="${t.end}" onchange="editarItemMM('titles', ${idx}, 'end', Number(this.value))" /></div>
        <div class="field-col"><label>Tamaño</label><input type="number" step="2" min="24" max="110" value="${t.size}" onchange="editarItemMM('titles', ${idx}, 'size', Number(this.value))" /></div>
      </div>
      <div class="field-row">
        <div class="field-col"><label>Color</label><input type="color" value="${t.color || "#ffffff"}" style="height:28px; padding:1px;" oninput="editarItemMM('titles', ${idx}, 'color', this.value)" /></div>
        <div class="field-col"><label>Fondo</label><input type="color" value="${t.bg_color || "#0f172a"}" style="height:28px; padding:1px;" oninput="editarItemMM('titles', ${idx}, 'bg_color', this.value)" /></div>
        <div class="field-col"><label>Pos Y %</label><input type="range" min="6" max="90" value="${t.y_pct}" oninput="editarItemMM('titles', ${idx}, 'y_pct', Number(this.value))" /></div>
      </div>
    `;
    titCont.appendChild(row);
  });

  // Música
  const musInfo = document.getElementById("musicaInfoMM");
  const musCtrls = document.getElementById("musicaControlesMM");
  if (mm.music && mm.music.path) {
    musInfo.textContent = `🎵 ${mm.music.name || mm.music.path}`;
    musCtrls.style.display = "flex";
    const vm = Math.round(Number(mm.music.volume ?? 0.10) * 100);
    const vo = Math.round(Number(mm.orig_volume ?? 1.0) * 100);
    document.getElementById("mmVolMusica").value = String(vm);
    document.getElementById("valVolMusica").textContent = String(vm);
    document.getElementById("mmVolOrig").value = String(vo);
    document.getElementById("valVolOrig").textContent = String(vo);
  } else {
    musInfo.textContent = "Sin música de fondo";
    musCtrls.style.display = "none";
  }

  // SFX
  const sfxCont = document.getElementById("listaSfxMM");
  sfxCont.innerHTML = (mm.sfx || []).length ? "" : `<span class="meta-line">Sin efectos de sonido</span>`;
  (mm.sfx || []).forEach((s, idx) => {
    const row = document.createElement("div");
    row.className = "seg-item";
    row.dataset.layerKey = "sfx";
    row.dataset.layerIdx = String(idx);
    if (state.selectedLayer && state.selectedLayer.key === "sfx" && state.selectedLayer.idx === idx) {
      row.classList.add("inspector-focus-highlight");
    }
    row.innerHTML = `
      <div class="seg-head">
        <strong style="font-size:11px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">🔊 ${escapeHtml(s.name || "SFX")}</strong>
        <button class="btn-mini" onclick="eliminarItemMM('sfx', ${idx})">✕</button>
      </div>
      <div class="field-row">
        <div class="field-col"><label>Segundo exacto</label><input type="number" step="0.2" min="0" max="${dur}" value="${s.start}" onchange="editarItemMM('sfx', ${idx}, 'start', Number(this.value))" /></div>
        <div class="field-col"><label>Volumen (${Math.round(Number(s.volume ?? 0.9) * 100)}%)</label><input type="range" min="0.1" max="1.5" step="0.05" value="${s.volume ?? 0.9}" oninput="editarItemMM('sfx', ${idx}, 'volume', Number(this.value)); renderPanelMultimedia();" /></div>
      </div>
    `;
    sfxCont.appendChild(row);
  });

  // Intro / Salida
  const introEl = document.getElementById("introInfoMM");
  const outroEl = document.getElementById("outroInfoMM");
  introEl.textContent = (mm.intro && mm.intro.path) ? `🎬 Intro: ${mm.intro.name || mm.intro.path}` : "Sin video de intro";
  outroEl.textContent = (mm.outro && mm.outro.path) ? `🎬 Salida: ${mm.outro.name || mm.outro.path}` : "Sin video de salida";
}

async function agregarImagenDesdePC() {
  const clip = activeClip();
  if (!clip) return;
  const res = await fetch("/api/elegir-archivo?tipo=imagen");
  const data = await res.json();
  if (!data.ok || data.cancelado) return;
  const mm = ensureMultimedia(clip);
  const dur = Math.max(1, clip.end - clip.start);
  mm.images.push({
    path: data.ruta,
    name: data.nombre,
    start: 0,
    end: Math.min(dur, 6),
    x_pct: 50,
    y_pct: 25,
    width: 340,
    opacity: 1.0,
  });
  renderPanelMultimedia();
  programarGuardadoProyecto();
}

function agregarTituloMM() {
  const clip = activeClip();
  if (!clip) return;
  const mm = ensureMultimedia(clip);
  const dur = Math.max(1, clip.end - clip.start);
  mm.titles.push({
    text: clip.big_caption || "NO TE CREO LO QUE PASÓ",
    start: 0,
    end: Math.min(dur, 4.5),
    x_pct: 50,
    y_pct: 14,
    font: "Arial Black",
    size: 56,
    color: "#ffffff",
    bg_color: "#0f172a",
    bg_opacity: 78,
  });
  renderPanelMultimedia();
  programarGuardadoProyecto();
}

async function elegirMusicaDesdePC() {
  const clip = activeClip();
  if (!clip) return;
  const res = await fetch("/api/elegir-archivo?tipo=audio");
  const data = await res.json();
  if (!data.ok || data.cancelado) return;
  const mm = ensureMultimedia(clip);
  mm.music = { path: data.ruta, name: data.nombre, volume: 0.10, offset: 0 };
  renderPanelMultimedia();
  renderViroTimeline();
  programarGuardadoProyecto();
}

function onCambioMusicaMM() {
  const clip = activeClip();
  if (!clip) return;
  const mm = ensureMultimedia(clip);
  const vm = Number(document.getElementById("mmVolMusica").value) || 0;
  const vo = Number(document.getElementById("mmVolOrig").value) || 100;
  document.getElementById("valVolMusica").textContent = String(vm);
  document.getElementById("valVolOrig").textContent = String(vo);
  if (mm.music) mm.music.volume = vm / 100;
  mm.orig_volume = vo / 100;
  state.mmMusicAudio.volume = Math.max(0, Math.min(1, vm / 100));
  renderViroTimeline();
  programarGuardadoProyecto();
}

function quitarMusicaMM() {
  const clip = activeClip();
  if (!clip) return;
  const mm = ensureMultimedia(clip);
  mm.music = null;
  state.mmMusicAudio.pause();
  renderPanelMultimedia();
  renderViroTimeline();
  programarGuardadoProyecto();
}

async function agregarSfxDesdePC() {
  const clip = activeClip();
  if (!clip) return;
  const res = await fetch("/api/elegir-archivo?tipo=audio");
  const data = await res.json();
  if (!data.ok || data.cancelado) return;
  const mm = ensureMultimedia(clip);
  const videoEl = document.getElementById("videoSource");
  const relCur = (state.browserPlayable && videoEl.readyState >= 1) ? Math.max(0, videoEl.currentTime - clip.start) : 1.5;
  mm.sfx.push({
    path: data.ruta,
    name: data.nombre,
    start: Number(relCur.toFixed(1)),
    volume: 0.9,
  });
  renderPanelMultimedia();
  renderViroTimeline();
  programarGuardadoProyecto();
}

function editarItemMM(listaKey, idx, campo, valor) {
  const clip = activeClip();
  if (!clip) return;
  const mm = ensureMultimedia(clip);
  if (mm[listaKey] && mm[listaKey][idx]) {
    mm[listaKey][idx][campo] = valor;
    renderViroTimeline();
    programarGuardadoProyecto();
  }
}

function eliminarItemMM(listaKey, idx) {
  const clip = activeClip();
  if (!clip) return;
  const mm = ensureMultimedia(clip);
  if (Array.isArray(mm[listaKey])) {
    mm[listaKey].splice(idx, 1);
    renderPanelMultimedia();
    renderViroTimeline();
    programarGuardadoProyecto();
  }
}

async function elegirVideoIntroOutro(cual) {
  const clip = activeClip();
  if (!clip) return;
  const res = await fetch("/api/elegir-archivo?tipo=clip");
  const data = await res.json();
  if (!data.ok || data.cancelado) return;
  const mm = ensureMultimedia(clip);
  mm[cual] = { path: data.ruta, name: data.nombre };
  renderPanelMultimedia();
  programarGuardadoProyecto();
}

function quitarVideoIntroOutro(cual) {
  const clip = activeClip();
  if (!clip) return;
  const mm = ensureMultimedia(clip);
  mm[cual] = null;
  renderPanelMultimedia();
  programarGuardadoProyecto();
}

function aplicarIntroOutroATodos() {
  const clip = activeClip();
  if (!clip || !state.project || !Array.isArray(state.project.clips)) return;
  const mmSrc = ensureMultimedia(clip);
  state.project.clips.forEach((c) => {
    const mmDst = ensureMultimedia(c);
    mmDst.intro = mmSrc.intro ? { ...mmSrc.intro } : null;
    mmDst.outro = mmSrc.outro ? { ...mmSrc.outro } : null;
  });
  programarGuardadoProyecto();
}

/* ==================== MODO 2: RESUMEN YOUTUBE 16:9 ==================== */
function cambiarAppMode(mode) {
  state.appMode = mode === "recap" ? "recap" : "shorts";
  const videoEl = document.getElementById("videoSource");
  if (!videoEl.paused) videoEl.pause();
  state.mmMusicAudio.pause();

  document.getElementById("workspaceShorts").style.display = state.appMode === "shorts" ? "flex" : "none";
  document.getElementById("workspaceRecap").style.display = state.appMode === "recap" ? "flex" : "none";
  document.getElementById("railModeShorts").classList.toggle("active", state.appMode === "shorts");
  document.getElementById("railModeRecap").classList.toggle("active", state.appMode === "recap");

  if (state.appMode === "recap") {
    renderRecapWorkspace();
  }
}

function onHeaderExportClick() {
  abrirModalCompartir();
}

function ensureRecap() {
  if (!state.project) return null;
  if (!state.project.recap) {
    state.project.recap = {
      target_duration: 600,
      silence_threshold: 1.5,
      include_hook: true,
      default_transition: "fade",
      sub_mode: "catchy",
      sub_style: "dinamico",
      sub_override: {},
      music: null,
      orig_volume: 1.0,
      exported_path: "",
      scenes: [],
    };
  }
  return state.project.recap;
}

function activeRecapScene() {
  const recap = ensureRecap();
  if (!recap || !Array.isArray(recap.scenes)) return null;
  return recap.scenes.find((s) => s.id === state.activeRecapSceneId) || recap.scenes[0] || null;
}

function cambiarTabRecap(tab) {
  const map = {
    escena: ["recapTabBtnEscena", "recapPaneEscena"],
    hooks: ["recapTabBtnHooks", "recapPaneHooks"],
    subs: ["recapTabBtnSubs", "recapPaneSubs"],
    guion: ["recapTabBtnGuion", "recapPaneGuion"],
  };
  Object.entries(map).forEach(([k, [bId, pId]]) => {
    document.getElementById(bId).classList.toggle("active", k === tab);
    document.getElementById(pId).classList.toggle("active", k === tab);
  });
  if (tab === "guion") renderGuionRecap();
  if (tab === "hooks") renderHooksYMediaRecap();
}

async function cargarVideo169Externo() {
  const pick = await fetch("/api/elegir-archivo?tipo=clip");
  const pData = await pick.json();
  if (!pData.ok || pData.cancelado) return;
  const res = await fetch("/api/abrir-video", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ruta: pData.ruta }),
  });
  const data = await res.json();
  if (!data.ok) return;
  const proj = data.project;
  const dur = Math.max(5, Math.round((proj.video_meta && proj.video_meta.duration) || 60));
  if (!proj.recap || !proj.recap.scenes || !proj.recap.scenes.length) {
    proj.recap = {
      target_duration: dur,
      silence_threshold: 1.5,
      include_hook: false,
      default_transition: "fade",
      sub_mode: "catchy",
      sub_style: "dinamico",
      sub_override: {},
      music: null,
      orig_volume: 1.0,
      exported_path: "",
      scenes: [{
        id: "recap_ext_1",
        title: proj.video_name || "Video 16:9",
        is_hook: false,
        start: 0,
        end: dur,
        trim_silences: false,
        kept_ranges: [[0, dur]],
        net_duration: dur,
        silence_cuts: 0,
        rate: 80,
        clip_type: "Video 16:9",
        transition: "cut",
        transition_dur: 0.45,
        transition_sfx: null,
        hooks: [],
        images: [],
        titles: [],
        sfx: [],
      }],
    };
  }
  aplicarProyectoCargado(proj);
  cambiarAppMode("recap");
}

async function generarPlanResumen() {
  if (!state.project) {
    abrirModal("modalVideo");
    return;
  }
  const btn = document.getElementById("btnGenerarPlanRecap");
  const wrap = document.getElementById("wrapProgresoPlanRecap");
  const fill = document.getElementById("fillProgresoPlanRecap");
  const msgEl = document.getElementById("msgProgresoPlanRecap");
  btn.disabled = true;
  btn.textContent = "Analizando...";
  if (wrap) wrap.style.display = "flex";
  if (fill) fill.style.width = "5%";
  if (msgEl) msgEl.textContent = "Preparando resumen narrativo...";

  try {
    const ctxHint = (document.getElementById("recapContextHint")?.value || "").trim();
    const res = await fetch("/api/resumen/generar-plan-async", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        project_id: state.project.id,
        target_duration: (Number(document.getElementById("recapTargetMin").value) || 10) * 60,
        silence_threshold: Number(document.getElementById("recapSilenceThr").value) || 1.5,
        include_hook: document.getElementById("recapIncludeHook").checked,
        default_transition: document.getElementById("recapDefaultTrans").value,
        user_context: ctxHint,
        whisper_model: document.getElementById("anaWhisperModel")?.value || "small",
        idioma: document.getElementById("anaIdioma")?.value || "es",
        game_profile_id: document.getElementById("recapGameProfile")?.value || "auto",
        clip_reuse_mode: document.getElementById("recapExcludeClipsMode")?.value || "auto",
        auto_transcribe: true,
      }),
    });
    const data = await res.json();
    if (!data.ok) {
      if (msgEl) msgEl.textContent = data.error || "No se pudo iniciar.";
      btn.disabled = false;
      btn.innerHTML = `<span class="material-symbols-outlined text-[17px]">auto_awesome</span><span>Armar resumen IA</span>`;
      return;
    }

    if (state.recapPlanPoller) clearInterval(state.recapPlanPoller);
    const rpJobId = data.job_id || "";
    state.recapPlanPoller = setInterval(async () => {
      try {
        const r = await fetch(rpJobId ? `/api/jobs/${encodeURIComponent(rpJobId)}` : "/api/resumen/plan-estado");
        const raw = await r.json();
        const st = raw.job ? { ...raw.job, project: raw.project, recap: raw.recap } : raw;
        if (fill) fill.style.width = `${st.progress || 0}%`;
        if (msgEl) msgEl.textContent = st.message || "";
        if (!st.running) {
          clearInterval(state.recapPlanPoller);
          state.recapPlanPoller = null;
          btn.disabled = false;
          btn.innerHTML = `<span class="material-symbols-outlined text-[17px]">auto_awesome</span><span>Armar resumen IA</span>`;
          if (st.error) {
            if (msgEl) msgEl.textContent = `Error: ${st.error}`;
          } else if (st.project) {
            state.project = st.project;
            state.activeRecapSceneId = (st.recap && st.recap.scenes && st.recap.scenes[0] && st.recap.scenes[0].id) || null;
            renderRecapWorkspace();
            renderListaClips();
          }
        }
      } catch {}
    }, 1000);
  } catch (e) {
    btn.disabled = false;
    btn.innerHTML = `<span class="material-symbols-outlined text-[17px]">auto_awesome</span><span>Armar resumen IA</span>`;
  }
}

function randomizarTransicionesRecap() {
  const recap = ensureRecap();
  if (!recap || !Array.isArray(recap.scenes) || recap.scenes.length < 2) return;
  const pool = ["fade", "fadewhite", "slideleft", "slideright", "wipeleft", "circleopen", "dissolve"];
  let prev = "";
  recap.scenes.forEach((sc, idx) => {
    if (idx === recap.scenes.length - 1) {
      sc.transition = "cut";
      return;
    }
    const opts = pool.filter((t) => t !== prev);
    const chosen = opts[Math.floor(Math.random() * opts.length)] || "fade";
    sc.transition = chosen;
    sc.transition_dur = Number(sc.transition_dur || 0.45);
    prev = chosen;
  });
  const act = activeRecapScene();
  if (act) {
    document.getElementById("recapSceneTransition").value = act.transition || "fade";
  }
  renderEscenasRecap();
  programarGuardadoProyecto();
}

function probarTransicionEscenaRecap() {
  const recap = ensureRecap();
  const sc = activeRecapScene();
  const videoEl = document.getElementById("videoSource");
  if (!recap || !sc || !state.browserPlayable) return;
  const idx = (recap.scenes || []).findIndex((s) => s.id === sc.id);
  if (idx < 0 || idx + 1 >= recap.scenes.length) {
    alert("Esta es la última escena; no tiene corte siguiente.");
    return;
  }
  const ranges = (sc.trim_silences !== false && Array.isArray(sc.kept_ranges) && sc.kept_ranges.length)
    ? sc.kept_ranges
    : [[sc.start, sc.end]];
  const endT = Math.min(sc.end, Number(ranges[ranges.length - 1][1] ?? sc.end));
  const lastStart = Number(ranges[ranges.length - 1][0] ?? sc.start);
  const previewStart = Math.max(lastStart, endT - 1.45);

  state.recapForceAdvanceOnce = true;
  state.recapTransitionFX = null;
  state.recapLastSceneAdvanceMs = Date.now();
  videoEl.currentTime = previewStart;
  sincronizarMusicaRecap(true);
  videoEl.play().catch(() => {});
  const btnPlay = document.getElementById("btnPlayPauseRecap");
  if (btnPlay) btnPlay.textContent = "❚❚ Pausar";
}

function renderRecapStoryCard() {
  const recap = ensureRecap();
  const ctx = (recap && recap.story_context) || (state.project && state.project.story_context) || null;
  const card = document.getElementById("recapStoryCard");
  if (!card) return;
  if (!ctx || (!ctx.game && !ctx.premise)) {
    card.style.display = "none";
    return;
  }
  card.style.display = "flex";
  document.getElementById("recapStoryBadge").textContent = `${ctx.game || "Juego"} · ${ctx.mode || ctx.genre || "Gameplay"}`;
  const parts = [];
  if (Number(recap?.excluded_clips_count || 0) > 0) {
    parts.push(`<b class="text-secondary">✓ Omitidos ${recap.excluded_clips_count} clips previos</b> (priorizando momentos nuevos)`);
  }
  if (ctx.rules_summary) parts.push(`<b>Reglas aplicadas:</b> ${escapeHtml(ctx.rules_summary.slice(0, 115))}...`);
  if (ctx.premise) parts.push(`<b>Inicio:</b> ${escapeHtml(ctx.premise.slice(0, 95))}`);
  if (ctx.ending) parts.push(`<b>Desenlace:</b> ${escapeHtml(ctx.ending.slice(0, 95))}`);
  document.getElementById("recapStoryArcInfo").innerHTML = parts.join("<br>");
  const rSel = document.getElementById("recapGameProfile");
  if (rSel && ctx.profile_id && state.gameProfiles?.[ctx.profile_id]) {
    rSel.value = ctx.profile_id;
  }
}

function renderRecapWorkspace() {
  if (!state.project) return;
  const recap = ensureRecap();
  document.getElementById("recapTargetMin").value = String(Math.max(2, Math.round((recap.target_duration || 600) / 60)));
  document.getElementById("recapSilenceThr").value = String(recap.silence_threshold ?? 1.5);
  document.getElementById("recapIncludeHook").checked = recap.include_hook !== false;
  document.getElementById("recapDefaultTrans").value = recap.default_transition || "fade";
  document.getElementById("recapSubMode").value = recap.sub_mode || "catchy";
  document.getElementById("recapSubStyle").value = recap.sub_style || "dinamico";

  const ctxEl = document.getElementById("recapContextHint");
  if (ctxEl && recap.user_context !== undefined && !ctxEl.value) {
    ctxEl.value = recap.user_context || "";
  }
  const exSel = document.getElementById("recapExcludeClipsMode");
  if (exSel && recap.clip_reuse_mode) {
    exSel.value = recap.clip_reuse_mode;
  }
  const autoCb = document.getElementById("recapAutoPlayNext");
  const autoVal = recap.auto_play !== false;
  state.recapAutoPlay = autoVal;
  if (autoCb) autoCb.checked = autoVal;
  renderRecapStoryCard();

  const musInfo = document.getElementById("recapMusicInfo");
  const musWrap = document.getElementById("recapMusicVolWrap");
  if (recap.music && recap.music.path) {
    musInfo.textContent = `🎵 ${recap.music.name || recap.music.path}`;
    musWrap.style.display = "block";
    const vm = Math.round(Number(recap.music.volume ?? 0.10) * 100);
    document.getElementById("recapMusVol").value = String(vm);
    document.getElementById("valRecapMusVol").textContent = String(vm);
  } else {
    musInfo.textContent = "Sin música de fondo";
    musWrap.style.display = "none";
  }

  document.getElementById("recapSalidaBox").textContent = recap.exported_path ? `Último export: ${recap.exported_path}` : "";
  renderEscenasRecap();
  const sc = activeRecapScene();
  if (sc) seleccionarEscenaRecap(sc.id);
}

function renderEscenasRecap(scrollActive = false) {
  const recap = ensureRecap();
  const cont = document.getElementById("listaEscenasRecap");
  const scenes = (recap && recap.scenes) || [];
  const sumRawNet = scenes.reduce((acc, s) => acc + Number(s.net_duration || (s.end - s.start) || 0), 0);
  const sumOverlap = scenes.slice(0, -1).reduce((acc, s) => {
    const tr = s.transition || "cut";
    return acc + (tr === "cut" ? 0 : Math.min(1.0, Number(s.transition_dur ?? 0.45)));
  }, 0);
  const totalNet = Math.max(0, sumRawNet - sumOverlap);
  document.getElementById("recapTotalDurBadge").textContent = fmtMMSS(totalNet);

  if (!scenes.length) {
    cont.innerHTML = `<p class="hint p-2">Pulsa <strong>Armar resumen IA</strong> o añade escenas manuales.</p>`;
    return;
  }

  const scActive = activeRecapScene();
  if (scActive) state.activeRecapSceneId = scActive.id;

  cont.innerHTML = "";
  let activeEl = null;
  scenes.forEach((sc, idx) => {
    const card = document.createElement("div");
    const isAct = sc.id === state.activeRecapSceneId;
    card.className = "clip-card" + (isAct ? " active" : "");
    card.onclick = () => seleccionarEscenaRecap(sc.id);
    if (isAct) activeEl = card;

    const badge = sc.is_hook
      ? `<span class="rate-badge">HOOK</span>`
      : `<span class="clip-rank">#${idx + 1} · ${fmtMMSS(sc.net_duration || (sc.end - sc.start))}</span>`;
    const roleTag = sc.arc_label || (sc.arc_role === "inicio" ? "INICIO" : sc.arc_role === "desenlace" ? "DESENLACE" : "");
    const trLabel = sc.transition && sc.transition !== "cut" ? `→ ${sc.transition}` : "Corte";
    const silLabel = sc.silence_cuts ? `${sc.silence_cuts} sil. cortados` : "";

    card.innerHTML = `
      <div class="clip-top">
        ${badge}
        <div class="flex gap-1" onclick="event.stopPropagation()">
          <button class="btn-mini px-1.5" title="Subir en el orden" onclick="moverEscenaRecap(${idx}, -1)">↑</button>
          <button class="btn-mini px-1.5" title="Bajar en el orden" onclick="moverEscenaRecap(${idx}, 1)">↓</button>
          <button class="btn-mini px-1.5" title="Eliminar escena" onclick="eliminarEscenaRecap(${idx})">✕</button>
        </div>
      </div>
      <div class="clip-title">${escapeHtml(sc.title || `Escena ${idx + 1}`)}</div>
      <div class="clip-meta"><span>${fmtSeg(sc.start)} → ${fmtSeg(sc.end)}</span></div>
      <div class="clip-tags">
        ${roleTag ? `<span class="tag-chip">${escapeHtml(roleTag)}</span>` : ""}
        <span class="tag-chip">${trLabel}</span>
        ${silLabel ? `<span class="tag-chip done">${silLabel}</span>` : ""}
      </div>
    `;
    cont.appendChild(card);
  });
  if (scrollActive && activeEl) {
    activeEl.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }
}

function _capturarFrameRecap() {
  const srcCanvas = state.recapLastFrameCanvas || document.getElementById("preview169");
  if (!srcCanvas) return null;
  const snap = document.createElement("canvas");
  snap.width = srcCanvas.width;
  snap.height = srcCanvas.height;
  snap.getContext("2d").drawImage(srcCanvas, 0, 0);
  return snap;
}

function seleccionarEscenaRecap(sceneId, opts = {}) {
  state.activeRecapSceneId = sceneId;
  const sc = activeRecapScene();
  if (!sc) return;
  renderEscenasRecap(Boolean(opts.scrollActive));

  if (!opts.keepTransition) {
    state.recapTransitionFX = null;
  }

  document.getElementById("recapSceneTitleTop").value = sc.title || "";
  document.getElementById("recapInputInicio").value = fmtSeg(sc.start);
  document.getElementById("recapInputFin").value = fmtSeg(sc.end);
  document.getElementById("recapSceneTrim").checked = sc.trim_silences !== false;
  document.getElementById("recapSilencesInfo").textContent = `${sc.silence_cuts || 0} silencios removidos (${fmtMMSS(sc.net_duration || (sc.end - sc.start))} neto)`;
  document.getElementById("recapSceneTransition").value = sc.transition || "fade";
  document.getElementById("recapSceneTransDur").value = String(sc.transition_dur ?? 0.45);
  document.getElementById("recapTransSfxInfo").textContent = (sc.transition_sfx && sc.transition_sfx.path)
    ? `🔊 ${sc.transition_sfx.name || sc.transition_sfx.path}`
    : "Sin sonido de transición";

  const maxS = Math.max(30, Math.floor(state.videoDuration));
  document.getElementById("recapSliderInicio").max = String(maxS);
  document.getElementById("recapSliderFin").max = String(maxS);
  document.getElementById("recapSliderInicio").value = String(Math.round(sc.start));
  document.getElementById("recapSliderFin").value = String(Math.round(sc.end));
  document.getElementById("recapRangeText").textContent = `${fmtSeg(sc.start)} → ${fmtSeg(sc.end)}`;

  state.mmSfxFired.clear();
  const startAt = (sc.trim_silences !== false && Array.isArray(sc.kept_ranges) && sc.kept_ranges.length)
    ? Number(sc.kept_ranges[0][0])
    : Number(sc.start || 0);
  state.mmLastRelT = Math.max(0, startAt - sc.start);

  const videoEl = document.getElementById("videoSource");
  if (state.browserPlayable && videoEl.readyState >= 1) {
    state.recapLastSceneAdvanceMs = Date.now();
    videoEl.currentTime = startAt;
    if (opts.preservePlayback && videoEl.paused) {
      videoEl.play().catch(() => {});
    }
  }
  const btnPlay = document.getElementById("btnPlayPauseRecap");
  if (btnPlay) {
    btnPlay.textContent = (opts.preservePlayback || (state.browserPlayable && !videoEl.paused)) ? "❚❚ Pausar" : "▶ Reproducir";
  }
  renderHooksYMediaRecap();
  renderGuionRecap();
}

function agregarEscenaRecap() {
  if (!state.project) return;
  const recap = ensureRecap();
  const videoEl = document.getElementById("videoSource");
  const cur = Math.floor(videoEl.currentTime || 0);
  const s = Math.max(0, Math.min(cur, Math.max(0, Math.floor(state.videoDuration) - 10)));
  const e = Math.min(Math.floor(state.videoDuration), s + 45);
  const id = `recap_m_${Date.now().toString(36)}`;
  recap.scenes.push({
    id,
    title: `Escena ${recap.scenes.length + 1}`,
    is_hook: false,
    start: s,
    end: e,
    trim_silences: true,
    kept_ranges: [[s, e]],
    net_duration: e - s,
    silence_cuts: 0,
    rate: 75,
    clip_type: "Manual",
    transition: recap.default_transition || "fade",
    transition_dur: 0.45,
    transition_sfx: null,
    hooks: [],
    images: [],
    titles: [],
    sfx: [],
  });
  seleccionarEscenaRecap(id);
  programarGuardadoProyecto();
}

function moverEscenaRecap(idx, delta) {
  const recap = ensureRecap();
  const ni = idx + delta;
  if (!recap || ni < 0 || ni >= recap.scenes.length) return;
  const [item] = recap.scenes.splice(idx, 1);
  recap.scenes.splice(ni, 0, item);
  renderEscenasRecap();
  programarGuardadoProyecto();
}

function eliminarEscenaRecap(idx) {
  const recap = ensureRecap();
  if (!recap) return;
  recap.scenes.splice(idx, 1);
  state.activeRecapSceneId = (recap.scenes[0] && recap.scenes[0].id) || null;
  renderRecapWorkspace();
  programarGuardadoProyecto();
}

function onEditarTituloEscenaRecap(val) {
  const sc = activeRecapScene();
  if (!sc) return;
  sc.title = val;
  renderEscenasRecap();
  programarGuardadoProyecto();
}

function onRecapSliderCambio(cual) {
  const sc = activeRecapScene();
  if (!sc) return;
  let s = Number(document.getElementById("recapSliderInicio").value);
  let e = Number(document.getElementById("recapSliderFin").value);
  if (cual === "start" && e <= s + 3) e = Math.min(Math.floor(state.videoDuration), s + 3);
  if (cual === "end" && s >= e - 3) s = Math.max(0, e - 3);
  sc.start = s;
  sc.end = e;
  sc.kept_ranges = [[s, e]];
  sc.net_duration = e - s;
  document.getElementById("recapInputInicio").value = fmtSeg(s);
  document.getElementById("recapInputFin").value = fmtSeg(e);
  document.getElementById("recapRangeText").textContent = `${fmtSeg(s)} → ${fmtSeg(e)}`;
  renderEscenasRecap();
  programarGuardadoProyecto();
}

function onRecapTiempoManual() {
  const sc = activeRecapScene();
  if (!sc) return;
  const s = Math.round(parseTiempo(document.getElementById("recapInputInicio").value));
  const e = Math.max(s + 3, Math.min(Math.floor(state.videoDuration), Math.round(parseTiempo(document.getElementById("recapInputFin").value))));
  sc.start = s;
  sc.end = e;
  sc.kept_ranges = [[s, e]];
  sc.net_duration = e - s;
  seleccionarEscenaRecap(sc.id);
  programarGuardadoProyecto();
}

function onToggleRecapTrim() {
  const sc = activeRecapScene();
  if (!sc) return;
  sc.trim_silences = document.getElementById("recapSceneTrim").checked;
  if (!sc.trim_silences) {
    sc.net_duration = Number((sc.end - sc.start).toFixed(2));
  }
  renderEscenasRecap();
  programarGuardadoProyecto();
}

async function recalcularSilenciosEscena() {
  const sc = activeRecapScene();
  if (!sc || !state.project) return;
  const thr = Number(document.getElementById("recapSilenceThr").value) || 1.5;
  const res = await fetch("/api/resumen/recalcular-silencios", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_id: state.project.id, start: sc.start, end: sc.end, silence_threshold: thr }),
  });
  const data = await res.json();
  if (data.ok) {
    sc.kept_ranges = data.kept_ranges;
    sc.net_duration = data.net_duration;
    sc.silence_cuts = data.silence_cuts;
    seleccionarEscenaRecap(sc.id);
    programarGuardadoProyecto();
  }
}

function onCambioTransicionEscena() {
  const sc = activeRecapScene();
  if (!sc) return;
  sc.transition = document.getElementById("recapSceneTransition").value;
  sc.transition_dur = Number(document.getElementById("recapSceneTransDur").value) || 0.45;
  renderEscenasRecap();
  programarGuardadoProyecto();
}

async function elegirSonidoTransicionRecap() {
  const sc = activeRecapScene();
  if (!sc) return;
  const res = await fetch("/api/elegir-archivo?tipo=audio");
  const data = await res.json();
  if (!data.ok || data.cancelado) return;
  sc.transition_sfx = { path: data.ruta, name: data.nombre, volume: 0.75 };
  seleccionarEscenaRecap(sc.id);
  programarGuardadoProyecto();
}

function quitarSonidoTransicionRecap() {
  const sc = activeRecapScene();
  if (!sc) return;
  sc.transition_sfx = null;
  seleccionarEscenaRecap(sc.id);
  programarGuardadoProyecto();
}

async function elegirMusicaRecap() {
  const recap = ensureRecap();
  if (!recap) return;
  const res = await fetch("/api/elegir-archivo?tipo=audio");
  const data = await res.json();
  if (!data.ok || data.cancelado) return;
  recap.music = { path: data.ruta, name: data.nombre, volume: 0.10 };
  renderRecapWorkspace();
  programarGuardadoProyecto();
}

function quitarMusicaRecap() {
  const recap = ensureRecap();
  if (!recap) return;
  recap.music = null;
  renderRecapWorkspace();
  programarGuardadoProyecto();
}

function onCambioMusicaRecap() {
  const recap = ensureRecap();
  if (!recap || !recap.music) return;
  const raw = Number(document.getElementById("recapMusVol").value);
  const v = Number.isNaN(raw) ? 10 : raw;
  document.getElementById("valRecapMusVol").textContent = String(v);
  recap.music.volume = v / 100;
  programarGuardadoProyecto();
}

function onCambioSubRecap() {
  const recap = ensureRecap();
  if (!recap) return;
  recap.sub_mode = document.getElementById("recapSubMode").value;
  recap.sub_style = document.getElementById("recapSubStyle").value;
  programarGuardadoProyecto();
}

function agregarHookZoomRecap() {
  const sc = activeRecapScene();
  if (!sc) return;
  sc.hooks = sc.hooks || [];
  const dur = Math.max(1, sc.end - sc.start);
  sc.hooks.push({ type: "zoom_in", zoom: 1.35, focus_x_pct: 50, focus_y_pct: 50, start: 0.5, end: Math.min(dur, 3.0) });
  renderHooksYMediaRecap();
  programarGuardadoProyecto();
}

function agregarHookChecklistRecap() {
  const sc = activeRecapScene();
  if (!sc) return;
  sc.hooks = sc.hooks || [];
  const dur = Math.max(1, sc.end - sc.start);
  sc.hooks.push({
    type: "checklist",
    title: "PASOS CLAVE",
    items: ["Paso 1: Revisa el mapa", "Paso 2: Asegura el loot", "Paso 3: Roto y victoria"],
    x_pct: 6,
    y_pct: 18,
    start: 0.5,
    end: Math.min(dur, 6.5),
    step_delay: 0.65,
  });
  renderHooksYMediaRecap();
  programarGuardadoProyecto();
}

function agregarTituloRecap() {
  const sc = activeRecapScene();
  if (!sc) return;
  sc.titles = sc.titles || [];
  const dur = Math.max(1, sc.end - sc.start);
  sc.titles.push({ text: "MOMENTO CLAVE", start: 0.2, end: Math.min(dur, 4.0), x_pct: 50, y_pct: 14, font: "Arial Black", size: 54, color: "#facc15", bg_color: "#051424", bg_opacity: 80 });
  renderHooksYMediaRecap();
  programarGuardadoProyecto();
}

async function agregarImagenRecap() {
  const sc = activeRecapScene();
  if (!sc) return;
  const res = await fetch("/api/elegir-archivo?tipo=imagen");
  const data = await res.json();
  if (!data.ok || data.cancelado) return;
  sc.images = sc.images || [];
  const dur = Math.max(1, sc.end - sc.start);
  sc.images.push({ path: data.ruta, name: data.nombre, start: 0.2, end: Math.min(dur, 5.0), x_pct: 80, y_pct: 25, width: 260, opacity: 1.0 });
  renderHooksYMediaRecap();
  programarGuardadoProyecto();
}

async function agregarSfxRecap() {
  const sc = activeRecapScene();
  if (!sc) return;
  const res = await fetch("/api/elegir-archivo?tipo=audio");
  const data = await res.json();
  if (!data.ok || data.cancelado) return;
  sc.sfx = sc.sfx || [];
  const videoEl = document.getElementById("videoSource");
  const relT = (state.browserPlayable && videoEl.readyState >= 1) ? Math.max(0, videoEl.currentTime - sc.start) : 1.0;
  sc.sfx.push({ path: data.ruta, name: data.nombre, start: Number(relT.toFixed(1)), volume: 0.9 });
  renderHooksYMediaRecap();
  programarGuardadoProyecto();
}

function renderHooksYMediaRecap() {
  const sc = activeRecapScene();
  if (!sc) return;
  const hooks = sc.hooks || [];

  // Zooms
  const zCont = document.getElementById("recapListaZooms");
  const zooms = hooks.map((h, i) => [h, i]).filter(([h]) => h.type === "zoom_in");
  zCont.innerHTML = zooms.length ? "" : `<span class="meta-line">Sin zooms</span>`;
  zooms.forEach(([h, idx]) => {
    const row = document.createElement("div");
    row.className = "seg-item";
    row.dataset.recapKey = "zooms";
    row.dataset.recapIdx = String(idx);
    row.innerHTML = `
      <div class="seg-head"><span>Zoom ${h.zoom}×</span><button class="btn-mini" onclick="eliminarHookRecap(${idx})">✕</button></div>
      <div class="grid grid-cols-3 gap-1">
        <div><label class="field-lbl">Inicio</label><input type="number" step="0.2" value="${h.start}" onchange="editarHookRecap(${idx}, 'start', Number(this.value))" class="w-full" /></div>
        <div><label class="field-lbl">Fin</label><input type="number" step="0.2" value="${h.end}" onchange="editarHookRecap(${idx}, 'end', Number(this.value))" class="w-full" /></div>
        <div><label class="field-lbl">Zoom</label><input type="number" step="0.05" min="1.1" max="2.0" value="${h.zoom}" onchange="editarHookRecap(${idx}, 'zoom', Number(this.value))" class="w-full" /></div>
      </div>
      <div class="grid grid-cols-2 gap-1">
        <div><label class="field-lbl">Enfoque X%</label><input type="range" min="10" max="90" value="${h.focus_x_pct}" oninput="editarHookRecap(${idx}, 'focus_x_pct', Number(this.value))" class="w-full" /></div>
        <div><label class="field-lbl">Enfoque Y%</label><input type="range" min="10" max="90" value="${h.focus_y_pct}" oninput="editarHookRecap(${idx}, 'focus_y_pct', Number(this.value))" class="w-full" /></div>
      </div>
    `;
    zCont.appendChild(row);
  });

  // Checklists
  const cCont = document.getElementById("recapListaChecklists");
  const checks = hooks.map((h, i) => [h, i]).filter(([h]) => h.type === "checklist");
  cCont.innerHTML = checks.length ? "" : `<span class="meta-line">Sin checklists</span>`;
  checks.forEach(([h, idx]) => {
    const row = document.createElement("div");
    row.className = "seg-item";
    row.dataset.recapKey = "checklists";
    row.dataset.recapIdx = String(idx);
    row.innerHTML = `
      <div class="seg-head"><input type="text" value="${escapeAttr(h.title || "PASOS")}" style="flex:1;" onchange="editarHookRecap(${idx}, 'title', this.value)" /><button class="btn-mini" onclick="eliminarHookRecap(${idx})">✕</button></div>
      <textarea rows="3" class="w-full" onchange="editarHookRecap(${idx}, 'items', this.value.split('\\n').filter(Boolean))">${escapeHtml((h.items || []).join("\n"))}</textarea>
      <div class="grid grid-cols-2 gap-1">
        <div><label class="field-lbl">Inicio (s)</label><input type="number" step="0.2" value="${h.start}" onchange="editarHookRecap(${idx}, 'start', Number(this.value))" class="w-full" /></div>
        <div><label class="field-lbl">Fin (s)</label><input type="number" step="0.2" value="${h.end}" onchange="editarHookRecap(${idx}, 'end', Number(this.value))" class="w-full" /></div>
      </div>
    `;
    cCont.appendChild(row);
  });

  // Títulos
  const tCont = document.getElementById("recapListaTitulos");
  const tits = sc.titles || [];
  tCont.innerHTML = tits.length ? "" : `<span class="meta-line">Sin títulos</span>`;
  tits.forEach((t, idx) => {
    const row = document.createElement("div");
    row.className = "seg-item";
    row.dataset.recapKey = "titles";
    row.dataset.recapIdx = String(idx);
    row.innerHTML = `
      <div class="seg-head"><input type="text" value="${escapeAttr(t.text)}" style="flex:1;" onchange="editarMediaRecap('titles', ${idx}, 'text', this.value)" /><button class="btn-mini" onclick="eliminarMediaRecap('titles', ${idx})">✕</button></div>
      <div class="grid grid-cols-2 gap-1">
        <div><label class="field-lbl">Inicio</label><input type="number" step="0.2" value="${t.start}" onchange="editarMediaRecap('titles', ${idx}, 'start', Number(this.value))" class="w-full" /></div>
        <div><label class="field-lbl">Fin</label><input type="number" step="0.2" value="${t.end}" onchange="editarMediaRecap('titles', ${idx}, 'end', Number(this.value))" class="w-full" /></div>
      </div>
    `;
    tCont.appendChild(row);
  });

  // Stickers y SFX
  const mCont = document.getElementById("recapListaMedia");
  const imgs = sc.images || [];
  const sfxs = sc.sfx || [];
  mCont.innerHTML = (imgs.length || sfxs.length) ? "" : `<span class="meta-line">Sin stickers ni SFX</span>`;
  imgs.forEach((im, idx) => {
    const row = document.createElement("div");
    row.className = "seg-item";
    row.dataset.recapKey = "images";
    row.dataset.recapIdx = String(idx);
    row.innerHTML = `
      <div class="seg-head"><span>🖼️ ${escapeHtml(im.name || "Imagen")}</span><button class="btn-mini" onclick="eliminarMediaRecap('images', ${idx})">✕</button></div>
      <div class="grid grid-cols-3 gap-1">
        <div><label class="field-lbl">Inicio</label><input type="number" step="0.2" value="${im.start}" onchange="editarMediaRecap('images', ${idx}, 'start', Number(this.value))" class="w-full" /></div>
        <div><label class="field-lbl">Fin</label><input type="number" step="0.2" value="${im.end}" onchange="editarMediaRecap('images', ${idx}, 'end', Number(this.value))" class="w-full" /></div>
        <div><label class="field-lbl">Ancho</label><input type="number" step="20" value="${im.width}" onchange="editarMediaRecap('images', ${idx}, 'width', Number(this.value))" class="w-full" /></div>
      </div>
    `;
    mCont.appendChild(row);
  });
  sfxs.forEach((sx, idx) => {
    const row = document.createElement("div");
    row.className = "seg-item";
    row.innerHTML = `
      <div class="seg-head"><span>🔊 ${escapeHtml(sx.name || "SFX")}</span><button class="btn-mini" onclick="eliminarMediaRecap('sfx', ${idx})">✕</button></div>
      <div class="grid grid-cols-2 gap-1">
        <div><label class="field-lbl">Segundo</label><input type="number" step="0.2" value="${sx.start}" onchange="editarMediaRecap('sfx', ${idx}, 'start', Number(this.value))" class="w-full" /></div>
        <div><label class="field-lbl">Volumen</label><input type="range" min="0.1" max="1.5" step="0.05" value="${sx.volume ?? 0.9}" oninput="editarMediaRecap('sfx', ${idx}, 'volume', Number(this.value))" class="w-full" /></div>
      </div>
    `;
    mCont.appendChild(row);
  });
}

function editarHookRecap(idx, k, val) {
  const sc = activeRecapScene();
  if (!sc || !sc.hooks || !sc.hooks[idx]) return;
  sc.hooks[idx][k] = val;
  programarGuardadoProyecto();
}

function eliminarHookRecap(idx) {
  const sc = activeRecapScene();
  if (!sc || !sc.hooks) return;
  sc.hooks.splice(idx, 1);
  renderHooksYMediaRecap();
  programarGuardadoProyecto();
}

function editarMediaRecap(key, idx, field, val) {
  const sc = activeRecapScene();
  if (!sc || !sc[key] || !sc[key][idx]) return;
  sc[key][idx][field] = val;
  programarGuardadoProyecto();
}

function eliminarMediaRecap(key, idx) {
  const sc = activeRecapScene();
  if (!sc || !Array.isArray(sc[key])) return;
  sc[key].splice(idx, 1);
  renderHooksYMediaRecap();
  programarGuardadoProyecto();
}

function renderGuionRecap() {
  const sc = activeRecapScene();
  const cont = document.getElementById("recapListaGuion");
  if (!sc || !state.project) {
    cont.innerHTML = "";
    return;
  }
  const segs = (state.project.transcript || []).filter((s) => s.end >= sc.start && s.start <= sc.end);
  if (!segs.length) {
    cont.innerHTML = `<p class="hint">Sin frases detectadas en esta escena.</p>`;
    return;
  }
  cont.innerHTML = "";
  segs.forEach((seg) => {
    const item = document.createElement("div");
    item.className = "seg-item";
    item.innerHTML = `
      <div class="seg-head">
        <span class="seg-time-badge" onclick="saltarATiempoExacto(${seg.start})">${fmtSegDec(seg.start)} → ${fmtSegDec(seg.end)}</span>
      </div>
      <div class="text-xs text-on-surface">${escapeHtml(seg.text)}</div>
    `;
    cont.appendChild(item);
  });
}

function onToggleRecapAutoPlay() {
  const cb = document.getElementById("recapAutoPlayNext");
  const enabled = cb ? cb.checked : true;
  state.recapAutoPlay = enabled;
  const recap = ensureRecap();
  if (recap) {
    recap.auto_play = enabled;
    programarGuardadoProyecto();
  }
}

function sincronizarMusicaRecap(reproduciendo) {
  const recap = ensureRecap();
  if (!reproduciendo || !recap || !recap.music || !recap.music.path) {
    state.mmMusicAudio.pause();
    return;
  }
  const url = `/api/media-file?path=${encodeURIComponent(recap.music.path)}`;
  if (!state.mmMusicAudio.src.endsWith(url)) {
    state.mmMusicAudio.src = url;
  }
  state.mmMusicAudio.loop = true;
  state.mmMusicAudio.volume = Math.max(0, Math.min(1, Number(recap.music.volume ?? 0.10)));
  state.mmMusicAudio.play().catch(() => {});
}

function togglePlayRecap() {
  const videoEl = document.getElementById("videoSource");
  const sc = activeRecapScene();
  if (!sc || !state.browserPlayable) return;
  if (videoEl.paused) {
    if (videoEl.currentTime < sc.start || videoEl.currentTime >= sc.end - 0.05) {
      const startAt = (sc.trim_silences !== false && Array.isArray(sc.kept_ranges) && sc.kept_ranges.length)
        ? Number(sc.kept_ranges[0][0])
        : Number(sc.start || 0);
      videoEl.currentTime = startAt;
    }
    state.recapLastSceneAdvanceMs = Date.now();
    state.mmSfxFired.clear();
    state.mmLastRelT = Math.max(0, videoEl.currentTime - sc.start);
    sincronizarMusicaRecap(true);
    videoEl.play().catch(() => {});
    document.getElementById("btnPlayPauseRecap").textContent = "❚❚ Pausar";
  } else {
    videoEl.pause();
    sincronizarMusicaRecap(false);
    document.getElementById("btnPlayPauseRecap").textContent = "▶ Reproducir";
  }
}

function saltarSegundosRecap(delta) {
  const videoEl = document.getElementById("videoSource");
  if (state.browserPlayable && videoEl.readyState >= 1) {
    state.recapLastSceneAdvanceMs = Date.now();
    videoEl.currentTime = Math.max(0, Math.min(state.videoDuration, videoEl.currentTime + delta));
  }
}

function actualizarPlayheadRecap() {
  const sc = activeRecapScene();
  const recap = ensureRecap();
  const videoEl = document.getElementById("videoSource");
  if (!sc || !recap) return;

  const scenes = recap.scenes || [];
  const scIdx = scenes.findIndex((s) => s.id === sc.id);
  const ranges = (sc.trim_silences !== false && Array.isArray(sc.kept_ranges) && sc.kept_ranges.length)
    ? sc.kept_ranges
    : [[sc.start, sc.end]];
  const sceneEnd = Math.min(sc.end, Number(ranges[ranges.length - 1][1] ?? sc.end));
  const nowMs = Date.now();

  if (state.browserPlayable && !videoEl.paused && !videoEl.seeking && (nowMs - state.recapLastSceneAdvanceMs) > 280) {
    const curT = videoEl.currentTime;

    // Si hay silencios recortados, saltar los huecos internos para simular el resultado real
    if (ranges.length > 1) {
      for (let i = 0; i < ranges.length - 1; i++) {
        const gStart = Number(ranges[i][1]);
        const gEnd = Number(ranges[i + 1][0]);
        if (curT > gStart + 0.08 && curT < gEnd - 0.12) {
          state.recapLastSceneAdvanceMs = nowMs;
          videoEl.currentTime = gEnd;
          return;
        }
      }
    }

    if (curT >= Math.max(sc.start + 0.25, sceneEnd - 0.05)) {
      const cb = document.getElementById("recapAutoPlayNext");
      const autoNext = state.recapForceAdvanceOnce || (cb ? cb.checked : (state.recapAutoPlay !== false));
      const wasForcedTest = state.recapForceAdvanceOnce;
      state.recapForceAdvanceOnce = false;

      if (autoNext && scIdx >= 0 && scIdx + 1 < scenes.length) {
        if (sc.transition_sfx && sc.transition_sfx.path) {
          const tSfx = new Audio(`/api/media-file?path=${encodeURIComponent(sc.transition_sfx.path)}`);
          tSfx.volume = Math.min(1.0, Number(sc.transition_sfx.volume ?? 0.75));
          tSfx.play().catch(() => {});
        }
        const trType = sc.transition || "cut";
        const trDur = Math.max(0.1, Math.min(1.2, Number(sc.transition_dur ?? 0.45)));
        const snap = _capturarFrameRecap();
        if (snap && trType !== "cut") {
          state.recapTransitionFX = {
            type: trType,
            dur: trDur,
            startedAt: null,
            waitingSeek: true,
            fromCanvas: snap,
          };
        } else {
          state.recapTransitionFX = null;
        }
        seleccionarEscenaRecap(scenes[scIdx + 1].id, {
          preservePlayback: true,
          scrollActive: true,
          keepTransition: Boolean(state.recapTransitionFX),
        });
        if (wasForcedTest && cb && !cb.checked) {
          setTimeout(() => {
            const vEl = document.getElementById("videoSource");
            if (vEl && !vEl.paused && !document.getElementById("recapAutoPlayNext")?.checked) {
              vEl.pause();
              sincronizarMusicaRecap(false);
              const bp = document.getElementById("btnPlayPauseRecap");
              if (bp) bp.textContent = "▶ Reproducir";
            }
          }, Math.round((trDur + 1.1) * 1000));
        }
        return;
      } else {
        videoEl.pause();
        sincronizarMusicaRecap(false);
        videoEl.currentTime = Number(ranges[0][0] ?? sc.start);
        const btnPlay = document.getElementById("btnPlayPauseRecap");
        if (btnPlay) btnPlay.textContent = "▶ Reproducir";
      }
    } else {
      const relCur = Math.max(0, curT - sc.start);
      (sc.sfx || []).forEach((s, idx) => {
        const key = `${sc.id}_${idx}_${s.start}`;
        if (!state.mmSfxFired.has(key) && relCur >= Number(s.start) && state.mmLastRelT <= Number(s.start) + 0.35) {
          state.mmSfxFired.add(key);
          const a = new Audio(`/api/media-file?path=${encodeURIComponent(s.path)}`);
          a.volume = Math.min(1.0, Number(s.volume ?? 0.9));
          a.play().catch(() => {});
        }
      });
      state.mmLastRelT = relCur;
    }
  }

  const cur = (state.browserPlayable && videoEl.readyState >= 1) ? videoEl.currentTime : sc.start;
  const scTag = scIdx >= 0 ? ` · Esc. ${scIdx + 1}/${scenes.length}` : "";
  document.getElementById("recapTimeLabel").textContent = `${fmtMMSS(Math.max(0, cur - sc.start))} / ${fmtMMSS(Math.max(1, sc.end - sc.start))}${scTag}`;
}

function _renderScene169Contenido(ctx, cw, ch, sc, recap, tAbs, relT) {
  ctx.fillStyle = "#000";
  ctx.fillRect(0, 0, cw, ch);
  const src = obtenerFuenteVisual();
  if (src) {
    let sx = 0, sy = 0, sw = src.w, sh = src.h;
    if (sc && Array.isArray(sc.hooks)) {
      const zHook = sc.hooks.find((h) => h.type === "zoom_in" && relT >= Number(h.start) && relT <= Number(h.end));
      if (zHook) {
        const z = Math.max(1.1, Number(zHook.zoom || 1.35));
        const fx = Number(zHook.focus_x_pct ?? 50) / 100;
        const fy = Number(zHook.focus_y_pct ?? 50) / 100;
        sw = src.w / z;
        sh = src.h / z;
        sx = Math.max(0, Math.min(src.w - sw, src.w * fx - sw / 2));
        sy = Math.max(0, Math.min(src.h - sh, src.h * fy - sh / 2));
      }
    }
    ctx.drawImage(src.el, sx, sy, sw, sh, 0, 0, cw, ch);
  }

  if (!sc) return;
  state.recapOverlayBoxes = [];

  // Checklists animados
  (sc.hooks || []).forEach((h, hIdx) => {
    if (h.type !== "checklist" || relT < Number(h.start) || relT > Number(h.end)) return;
    const xPx = (Number(h.x_pct ?? 6) / 100) * cw;
    const yPx = (Number(h.y_pct ?? 18) / 100) * ch;
    const items = h.items || [];
    const delay = Math.max(0.25, Number(h.step_delay ?? 0.65));
    const boxH = 38 + items.length * 26;
    state.recapOverlayBoxes.push({ key: "checklists", idx: hIdx, x: xPx - 10, y: yPx - 12, w: 320, h: boxH });

    ctx.save();
    ctx.fillStyle = "rgba(5, 20, 36, 0.84)";
    ctx.beginPath();
    ctx.roundRect(xPx - 10, yPx - 12, 320, boxH, 10);
    ctx.fill();
    ctx.fillStyle = "#4edea3";
    ctx.font = "bold 16px 'Plus Jakarta Sans', Arial, sans-serif";
    ctx.fillText(h.title || "PASOS CLAVE", xPx, yPx + 10);

    items.forEach((it, i) => {
      const itStart = Number(h.start) + 0.35 + i * delay;
      if (relT >= itStart) {
        const iy = yPx + 38 + i * 24;
        ctx.fillStyle = "#4edea3";
        ctx.font = "bold 14px Arial";
        ctx.fillText("✓", xPx, iy);
        ctx.fillStyle = "#ffffff";
        ctx.fillText(String(it), xPx + 20, iy);
      }
    });
    ctx.restore();
  });

  // Stickers & Títulos
  (sc.images || []).forEach((im, imIdx) => {
    if (relT < Number(im.start ?? 0) || relT > Number(im.end ?? 9999) || !im.path) return;
    let imgObj = state.mmImageCache[im.path];
    if (!imgObj) {
      imgObj = new Image();
      imgObj.src = `/api/media-file?path=${encodeURIComponent(im.path)}`;
      state.mmImageCache[im.path] = imgObj;
    }
    if (imgObj.complete && imgObj.naturalWidth > 0) {
      const wPx = (Number(im.width ?? 260) * cw) / 1920;
      const hPx = (wPx * imgObj.naturalHeight) / Math.max(1, imgObj.naturalWidth);
      const cx = (Number(im.x_pct ?? 80) / 100) * cw;
      const cy = (Number(im.y_pct ?? 25) / 100) * ch;
      state.recapOverlayBoxes.push({ key: "images", idx: imIdx, x: cx - wPx / 2, y: cy - hPx / 2, w: wPx, h: hPx });
      ctx.save();
      ctx.globalAlpha = Math.max(0.05, Math.min(1, Number(im.opacity ?? 1)));
      ctx.drawImage(imgObj, cx - wPx / 2, cy - hPx / 2, wPx, hPx);
      ctx.restore();
    }
  });

  (sc.titles || []).forEach((t, tIdx) => {
    if (relT < Number(t.start ?? 0) || relT > Number(t.end ?? 9999)) return;
    const txt = String(t.text || "").trim();
    if (!txt) return;
    const fz = Math.max(12, Math.round((Number(t.size ?? 54) * cw) / 1920));
    const cx = (Number(t.x_pct ?? 50) / 100) * cw;
    const cy = (Number(t.y_pct ?? 14) / 100) * ch;
    ctx.save();
    ctx.font = `900 ${fz}px "${t.font || "Arial Black"}", Arial, sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const mw = Math.min(cw - 24, ctx.measureText(txt).width + 20);
    state.recapOverlayBoxes.push({ key: "titles", idx: tIdx, x: cx - mw / 2, y: cy - fz * 0.7, w: mw, h: fz * 1.4 });
    ctx.fillStyle = "rgba(5, 20, 36, 0.8)";
    ctx.beginPath();
    ctx.roundRect(cx - mw / 2, cy - fz * 0.7, mw, fz * 1.4, 8);
    ctx.fill();
    ctx.fillStyle = t.color || "#facc15";
    ctx.fillText(txt, cx, cy);
    ctx.restore();
  });

  // Subtítulos 16:9
  if (recap && recap.sub_mode !== "off") {
    const segs = (state.project && state.project.transcript) || [];
    const seg = segs.find((s) => tAbs >= s.start && tAbs <= s.end);
    if (seg) {
      const show = recap.sub_mode === "all" || /[!?¡¿]/.test(seg.text) || /(clutch|no mames|qué|que|bug|cuidado|ganamos)/i.test(seg.text);
      if (show) {
        const props = getEffectiveStyleProps(recap.sub_style || "dinamico");
        const fz = Math.max(14, Math.round((props.tamano * 0.85 * cw) / 1920));
        state.recapOverlayBoxes.push({ key: "_recap_subs", idx: 0, x: cw * 0.15, y: ch - 72, w: cw * 0.70, h: 48 });
        ctx.save();
        ctx.font = `900 ${fz}px "${props.fuente}", Arial, sans-serif`;
        ctx.textAlign = "center";
        ctx.lineWidth = 3;
        ctx.strokeStyle = "#000";
        ctx.strokeText(seg.text, cw / 2, ch - 42);
        ctx.fillStyle = props.color || "#facc15";
        ctx.fillText(seg.text, cw / 2, ch - 42);
        ctx.restore();
      }
    }
  }
}

function enfocarElementoRecapInspector(key, idx = 0) {
  document.querySelectorAll(".inspector-focus-highlight").forEach((el) => el.classList.remove("inspector-focus-highlight"));
  if (key === "_recap_subs") {
    cambiarTabRecap("subs");
    const pane = document.getElementById("recapPaneSubs");
    const card = pane ? pane.querySelector(".stitch-card") : null;
    if (card) {
      card.classList.add("inspector-focus-highlight");
      card.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    return;
  }
  cambiarTabRecap("hooks");
  renderHooksYMediaRecap();
  const cardMap = {
    zooms: "recapCardZooms",
    checklists: "recapCardChecklists",
    titles: "recapCardTitulos",
    images: "recapCardMedia",
  };
  const cardEl = document.getElementById(cardMap[key] || "recapCardMedia");
  if (cardEl) cardEl.classList.add("inspector-focus-highlight");
  requestAnimationFrame(() => {
    const row = document.querySelector(`#recapPaneHooks [data-recap-key="${key}"][data-recap-idx="${idx}"]`);
    if (row) {
      row.classList.add("inspector-focus-highlight");
      row.scrollIntoView({ behavior: "smooth", block: "center" });
    } else if (cardEl) {
      cardEl.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  });
}

function setupRecapCanvasFocus() {
  const canvas = document.getElementById("preview169");
  if (!canvas || canvas.dataset.focusInit) return;
  canvas.dataset.focusInit = "1";
  canvas.addEventListener("mousedown", (e) => {
    const r = canvas.getBoundingClientRect();
    const x = ((e.clientX - r.left) * canvas.width) / Math.max(1, r.width);
    const y = ((e.clientY - r.top) * canvas.height) / Math.max(1, r.height);
    const boxes = [...(state.recapOverlayBoxes || [])].reverse();
    for (const b of boxes) {
      if (x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h) {
        enfocarElementoRecapInspector(b.key, b.idx);
        return;
      }
    }
  });
}

function dibujarPreview169() {
  const canvas = document.getElementById("preview169");
  const ctx = canvas.getContext("2d");
  const cw = canvas.width;
  const ch = canvas.height;
  const sc = activeRecapScene();
  const recap = ensureRecap();
  const videoEl = document.getElementById("videoSource");
  const fx = state.recapTransitionFX;

  // Evitar parpadeo/frame erróneo mientras el navegador busca el nuevo timestamp al cambiar de escena
  if (state.browserPlayable && videoEl.seeking) {
    if (fx && fx.fromCanvas) {
      ctx.drawImage(fx.fromCanvas, 0, 0, cw, ch);
      return;
    }
    if (state.recapLastFrameCanvas) {
      ctx.drawImage(state.recapLastFrameCanvas, 0, 0, cw, ch);
      return;
    }
  }

  const tAbs = (state.browserPlayable && videoEl.readyState >= 1) ? videoEl.currentTime : (sc ? sc.start : 0);
  const relT = sc ? Math.max(0, tAbs - sc.start) : 0;

  if (fx && fx.fromCanvas && (!state.browserPlayable || !videoEl.seeking)) {
    if (fx.waitingSeek) {
      fx.waitingSeek = false;
      fx.startedAt = performance.now();
    }
    const elapsed = (performance.now() - fx.startedAt) / 1000.0;
    const p = Math.max(0, Math.min(1, elapsed / Math.max(0.1, fx.dur)));
    if (p >= 1) {
      state.recapTransitionFX = null;
    } else {
      if (!state.recapBufferCanvas) {
        state.recapBufferCanvas = document.createElement("canvas");
        state.recapBufferCanvas.width = cw;
        state.recapBufferCanvas.height = ch;
      }
      const bCtx = state.recapBufferCanvas.getContext("2d");
      _renderScene169Contenido(bCtx, cw, ch, sc, recap, tAbs, relT);

      ctx.save();
      if (fx.type === "slideleft") {
        ctx.drawImage(fx.fromCanvas, -p * cw, 0, cw, ch);
        ctx.drawImage(state.recapBufferCanvas, (1 - p) * cw, 0, cw, ch);
      } else if (fx.type === "slideright") {
        ctx.drawImage(fx.fromCanvas, p * cw, 0, cw, ch);
        ctx.drawImage(state.recapBufferCanvas, -(1 - p) * cw, 0, cw, ch);
      } else if (fx.type === "wipeleft") {
        ctx.drawImage(state.recapBufferCanvas, 0, 0, cw, ch);
        const remW = Math.max(0, (1 - p) * cw);
        if (remW > 0) {
          ctx.drawImage(fx.fromCanvas, 0, 0, remW, ch, 0, 0, remW, ch);
        }
      } else if (fx.type === "circleopen") {
        ctx.drawImage(fx.fromCanvas, 0, 0, cw, ch);
        const maxR = Math.hypot(cw / 2, ch / 2);
        ctx.beginPath();
        ctx.arc(cw / 2, ch / 2, p * maxR, 0, Math.PI * 2);
        ctx.clip();
        ctx.drawImage(state.recapBufferCanvas, 0, 0, cw, ch);
      } else if (fx.type === "fadewhite") {
        if (p < 0.5) {
          ctx.drawImage(fx.fromCanvas, 0, 0, cw, ch);
          ctx.fillStyle = `rgba(255,255,255,${(p * 2).toFixed(3)})`;
          ctx.fillRect(0, 0, cw, ch);
        } else {
          ctx.drawImage(state.recapBufferCanvas, 0, 0, cw, ch);
          ctx.fillStyle = `rgba(255,255,255,${((1 - p) * 2).toFixed(3)})`;
          ctx.fillRect(0, 0, cw, ch);
        }
      } else {
        // fade / dissolve
        ctx.drawImage(fx.fromCanvas, 0, 0, cw, ch);
        ctx.globalAlpha = p;
        ctx.drawImage(state.recapBufferCanvas, 0, 0, cw, ch);
      }
      ctx.restore();
      return;
    }
  }

  _renderScene169Contenido(ctx, cw, ch, sc, recap, tAbs, relT);
  if (!state.browserPlayable || !videoEl.seeking) {
    if (!state.recapLastFrameCanvas) {
      state.recapLastFrameCanvas = document.createElement("canvas");
      state.recapLastFrameCanvas.width = cw;
      state.recapLastFrameCanvas.height = ch;
    }
    state.recapLastFrameCanvas.getContext("2d").drawImage(canvas, 0, 0);
  }
}

async function exportarResumen169(dlOpts = null) {
  if (!state.project) return { ok: false, error: "Sin proyecto activo" };
  const recap = ensureRecap();
  if (!recap || !recap.scenes || !recap.scenes.length) {
    alert("Agrega o genera al menos una escena en el resumen.");
    return { ok: false, error: "Sin escenas en el resumen" };
  }
  const btn = document.getElementById("btnExportarResumen");
  btn.disabled = true;
  document.getElementById("wrapProgresoResumen").style.display = "flex";
  document.getElementById("fillProgresoResumen").style.width = "3%";
  document.getElementById("msgProgresoResumen").textContent = "Iniciando render 16:9...";

  const res = await fetch("/api/resumen/exportar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      project_id: state.project.id,
      video: state.project.video_path,
      pista: Number(document.getElementById("pistaAudio").value) || 0,
      recap,
      transcript: state.project.transcript || [],
      resolution: (dlOpts && dlOpts.resolution) || "1080p",
      fps: (dlOpts && dlOpts.fps) ? Number(dlOpts.fps) : null,
    }),
  });
  const data = await res.json();
  if (!data.ok) {
    btn.disabled = false;
    document.getElementById("msgProgresoResumen").textContent = data.error || "Error lanzando exportación.";
    return { ok: false, error: data.error || "Error lanzando exportación." };
  }

  return await new Promise((resolve) => {
    if (state.recapPoller) clearInterval(state.recapPoller);
    const recJobId = data.job_id || "";
    state.recapPoller = setInterval(async () => {
      const r = await fetch(recJobId ? `/api/jobs/${encodeURIComponent(recJobId)}` : "/api/resumen/estado");
      const raw = await r.json();
      const st = raw.job ? { ...raw.job, ultima_salida: (raw.job.result && raw.job.result.ultima_salida) || "" } : raw;
      document.getElementById("fillProgresoResumen").style.width = `${st.progress || 0}%`;
      document.getElementById("msgProgresoResumen").textContent = st.message || "";
      if (!st.running) {
        clearInterval(state.recapPoller);
        state.recapPoller = null;
        btn.disabled = false;
        if (st.ultima_salida) {
          recap.exported_path = st.ultima_salida;
          document.getElementById("recapSalidaBox").textContent = `Resumen guardado: ${st.ultima_salida}`;
          resolve({ ok: true, path: st.ultima_salida });
        } else {
          resolve({ ok: false, error: st.error || "Error exportando resumen" });
        }
      }
    }, 1100);
  });
}

initApp();

/* ==================== SAAS AUTH, LANDING, PLANES, PROYECTOS DROPDOWN, TWITCH VODS & COMPARTIR ==================== */

function _showStatusBox(id, msg, isErr = false) {
  const el = document.getElementById(id);
  if (!el) return;
  if (!msg) {
    el.style.display = "none";
    el.textContent = "";
    return;
  }
  el.style.display = "block";
  el.style.borderColor = isErr ? "rgba(255,180,171,0.5)" : "rgba(78,222,163,0.45)";
  el.style.color = isErr ? "#ffb4ab" : "#d4e4fa";
  el.textContent = msg;
}

async function cargarEstadoAuth() {
  try {
    const res = await fetch("/api/auth/me");
    const data = await res.json();
    state.plans = data.plans || {};
    state.socialProviders = data.social_providers || {};
    state.oauthConfigured = data.oauth_configured || {};
    state.headless = Boolean(data.headless);
    state.billingEnforced = Boolean(data.billing_enforced);
    if (data.upload_chunk_size) state.uploadChunkSize = Number(data.upload_chunk_size);
    state.user = data.authenticated ? data.user : null;

    const manWrap = document.getElementById("localManualPathWrap");
    if (manWrap) manWrap.classList.toggle("hidden", state.headless);
    const stPortal = document.getElementById("btnStripePortal");
    if (stPortal) stPortal.classList.toggle("hidden", !Boolean(state.user?.stripe_customer_id));

    const landing = document.getElementById("landingAuthScreen");
    if (landing) {
      landing.classList.toggle("hidden", Boolean(state.user));
    }
    actualizarHeaderCuenta();
    applyPlanFeatureGatesUI();
  } catch (e) {
    console.error("Error cargando sesión SaaS:", e);
  }
}

function actualizarHeaderCuenta() {
  const lbl = document.getElementById("headerAccountLabel");
  const railTag = document.getElementById("railPlanTag");
  if (!state.user) {
    if (lbl) lbl.textContent = "Entrar / Planes";
    if (railTag) railTag.textContent = "Cuenta";
    return;
  }
  const u = state.user;
  const pName = u.plan_id === "pro" ? "Pro" : (u.plan_id === "plus" ? "Plus" : "Gratis");
  if (lbl) lbl.textContent = `${u.name} · ${pName} (${Math.round(u.minutes_used_month)}/${u.minutes_limit}m)`;
  if (railTag) railTag.textContent = pName;
  const twInp = document.getElementById("twitchChannelInput");
  if (twInp && !twInp.value && u.twitch_login) {
    twInp.value = u.twitch_login;
  }
}

function switchAuthMode(mode) {
  state.authMode = mode === "register" ? "register" : "login";
  document.getElementById("authTabLogin").classList.toggle("active", state.authMode === "login");
  document.getElementById("authTabRegister").classList.toggle("active", state.authMode === "register");
  const nameW = document.getElementById("authNameWrap");
  const planW = document.getElementById("authPlanSelectWrap");
  if (nameW) nameW.classList.toggle("hidden", state.authMode !== "register");
  if (nameW) nameW.classList.toggle("flex", state.authMode === "register");
  if (planW) planW.classList.toggle("hidden", state.authMode !== "register");
  if (planW) planW.classList.toggle("flex", state.authMode === "register");
  document.getElementById("authSubmitBtn").textContent =
    state.authMode === "register" ? "Crear cuenta en ClipsBot" : "Entrar a ClipsBot Studio";
  _showStatusBox("authErrorBox", "");
}

function elegirPlanDesdeLanding(planId) {
  if (state.user) {
    cambiarPlanUsuario(planId);
    return;
  }
  switchAuthMode("register");
  const sel = document.getElementById("authPlanInput");
  if (sel) sel.value = planId;
  document.getElementById("authEmailInput")?.focus();
}

async function submitAuthForm() {
  const email = (document.getElementById("authEmailInput")?.value || "").trim();
  const password = document.getElementById("authPassInput")?.value || "";
  const name = (document.getElementById("authNameInput")?.value || "").trim();
  const plan_id = document.getElementById("authPlanInput")?.value || "free";
  _showStatusBox("authErrorBox", "");

  const endpoint = state.authMode === "register" ? "/api/auth/register" : "/api/auth/login";
  const res = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password, name, plan_id }),
  });
  const data = await res.json();
  if (!data.ok) {
    _showStatusBox("authErrorBox", data.error || "No se pudo autenticar.", true);
    return;
  }
  state.user = data.user;
  document.getElementById("landingAuthScreen").classList.add("hidden");
  actualizarHeaderCuenta();
  applyPlanFeatureGatesUI();
}

async function iniciarLoginSocial(provider) {
  const plan_id = document.getElementById("authPlanInput")?.value || "free";
  try {
    const startRes = await fetch(`/api/oauth/start?provider=${encodeURIComponent(provider)}&purpose=login`);
    const startData = await startRes.json();
    if (startData.real_oauth && startData.auth_url) {
      window.open(startData.auth_url, "clipsbot_oauth", "width=540,height=680");
      return;
    }
  } catch (e) {}

  let handle = provider === "twitch" ? "StreamerDemo" : "CreadorGoogle";
  if (provider === "twitch") {
    const p = window.prompt("Modo Sandbox Twitch OAuth: ingresa tu canal de Twitch para vincular tus VODs:", "alexgamer_tv");
    if (p === null) return;
    handle = p.trim() || "alexgamer_tv";
  }
  const res = await fetch("/api/auth/oauth-demo", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ provider, handle, name: handle, plan_id }),
  });
  const data = await res.json();
  if (data.ok) {
    state.user = data.user;
    document.getElementById("landingAuthScreen").classList.add("hidden");
    actualizarHeaderCuenta();
    applyPlanFeatureGatesUI();
  }
}

async function demoQuickLogin() {
  const res = await fetch("/api/auth/oauth-demo", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ provider: "twitch", handle: "DemoStreamer", name: "Demo Streamer", plan_id: "plus" }),
  });
  const data = await res.json();
  if (data.ok) {
    state.user = data.user;
    document.getElementById("landingAuthScreen").classList.add("hidden");
    actualizarHeaderCuenta();
    applyPlanFeatureGatesUI();
  }
}

async function cerrarSesionUsuario() {
  await fetch("/api/auth/logout", { method: "POST" });
  state.user = null;
  cerrarModal("modalCuenta");
  document.getElementById("landingAuthScreen").classList.remove("hidden");
  actualizarHeaderCuenta();
}

function abrirModalCuenta() {
  if (!state.user) {
    document.getElementById("landingAuthScreen").classList.remove("hidden");
    return;
  }
  renderModalCuenta();
  abrirModal("modalCuenta");
}

function renderModalCuenta() {
  const u = state.user;
  if (!u) return;
  document.getElementById("cuentaUserTitle").textContent = u.name || u.email;
  document.getElementById("cuentaUserSub").textContent = `${u.email} · Acceso: ${u.auth_provider}`;
  document.getElementById("cuentaPlanBadge").textContent = u.plan?.name || u.plan_id;
  document.getElementById("cuentaQuotaText").textContent = `${Math.round(u.minutes_used_month)} / ${u.minutes_limit} min`;
  const pct = Math.min(100, Math.round((Number(u.minutes_used_month) / Math.max(1, Number(u.minutes_limit))) * 100));
  document.getElementById("cuentaQuotaBar").style.width = `${pct}%`;
  document.getElementById("cuentaPlanSummary").textContent = u.plan?.summary || "";
  document.getElementById("cuentaSocialQuota").textContent = `Redes: ${u.social_accounts_used} / ${u.social_accounts_limit}`;

  const wrap = document.getElementById("listaCuentasVinculadas");
  const accs = u.linked_accounts || [];
  if (!accs.length) {
    wrap.innerHTML = `<p class="hint col-span-2">Aún no tienes cuentas vinculadas. Agrega Twitch para VODs o tus redes según tu plan.</p>`;
    return;
  }
  wrap.innerHTML = accs.map((a) => `
    <div class="bg-surface-container-low border border-outline-variant/30 rounded-xl p-2 flex items-center justify-between gap-2">
      <div class="min-w-0">
        <div class="text-xs font-bold text-on-surface truncate">${escapeHtml(a.provider.toUpperCase())} · ${escapeHtml(a.account_handle)}</div>
        <div class="text-[10px] ${a.is_demo ? "text-error" : "text-secondary"}">${a.is_social ? "Red social" : "Fuente VOD"} · ${a.is_demo ? "Sandbox (NO publica en vivo)" : "OAuth Real conectado ✓"}</div>
      </div>
      <button class="btn-mini text-error" onclick="desvincularCuentaPerfil('${a.id}')">Quitar</button>
    </div>
  `).join("");
}

async function vincularCuentaOAuthReal() {
  const provider = document.getElementById("linkProviderSelect").value;
  const provMap = { twitch_vod: "twitch" };
  const target = provMap[provider] || provider;
  _showStatusBox("cuentaLinkMsg", "");
  try {
    const res = await fetch(`/api/oauth/start?provider=${encodeURIComponent(target)}&purpose=link`);
    const data = await res.json();
    if (!data.real_oauth || !data.auth_url) {
      _showStatusBox(
        "cuentaLinkMsg",
        data.message || `Faltan credenciales OAuth de ${target}. Configúralas en IA/OAuth (engranaje superior) -> Credenciales OAuth 2.0.`,
        true
      );
      return;
    }
    window.open(data.auth_url, "clipsbot_oauth", "width=560,height=700");
    _showStatusBox("cuentaLinkMsg", `Completa la autorización de ${target} en la ventana emergente...`);
  } catch (e) {
    _showStatusBox("cuentaLinkMsg", `Error iniciando OAuth: ${e.message}`, true);
  }
}

window.addEventListener("message", async (ev) => {
  if (!ev || !ev.data || ev.data.type !== "clipsbot_oauth_done") return;
  await cargarEstadoAuth();
  if (state.user) renderModalCuenta();
  if (ev.data.ok) {
    _showStatusBox("cuentaLinkMsg", `✓ Cuenta ${ev.data.provider || ""} conectada vía OAuth Real.`);
  } else if (ev.data.error) {
    _showStatusBox("cuentaLinkMsg", `Error OAuth: ${ev.data.error}`, true);
  }
});

async function cambiarPlanUsuario(planId) {
  if (planId !== "free" && state.billingEnforced) {
    const chk = await fetch("/api/billing/checkout", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ plan_id: planId }),
    });
    const chkData = await chk.json();
    if (!chkData.ok) {
      _showStatusBox("cuentaLinkMsg", chkData.error || "Error iniciando Stripe Checkout.", true);
      return;
    }
    if (chkData.checkout_url) {
      window.location.href = chkData.checkout_url;
      return;
    }
    if (chkData.user) {
      state.user = chkData.user;
      actualizarHeaderCuenta();
      renderModalCuenta();
      applyPlanFeatureGatesUI();
      _showStatusBox("cuentaLinkMsg", chkData.message || `Plan actualizado.`);
      return;
    }
  }
  const res = await fetch("/api/plans/select", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ plan_id: planId }),
  });
  const data = await res.json();
  if (data.use_checkout) {
    return cambiarPlanUsuario(planId);
  }
  if (data.ok && data.user) {
    state.user = data.user;
    actualizarHeaderCuenta();
    renderModalCuenta();
    applyPlanFeatureGatesUI();
    _showStatusBox("cuentaLinkMsg", `Plan actualizado a ${data.user.plan.name}.`);
  } else {
    _showStatusBox("cuentaLinkMsg", data.error || "No se pudo cambiar el plan.", true);
  }
}

async function abrirPortalStripe() {
  const res = await fetch("/api/billing/portal", { method: "POST" });
  const data = await res.json();
  if (data.ok && data.portal_url) {
    window.open(data.portal_url, "_blank");
  } else {
    _showStatusBox("cuentaLinkMsg", data.error || "No se pudo abrir el portal Stripe.", true);
  }
}

function abrirModalLegal(doc = "terminos") {
  const mode = String(doc || "terminos").toLowerCase();
  const isPriv = mode === "privacidad";
  const isFaq = mode === "faq";
  const url = isFaq ? "/faq" : (isPriv ? "/privacidad" : "/terminos");
  const titleEl = document.getElementById("modalLegalTitle");
  const linkEl = document.getElementById("modalLegalExternalLink");
  const frameEl = document.getElementById("modalLegalFrame");
  if (titleEl) {
    titleEl.textContent = isFaq
      ? "Preguntas Frecuentes (FAQ) · ClipsBot Studio"
      : (isPriv ? "Política de Privacidad · ClipsBot Studio" : "Términos y Condiciones · ClipsBot Studio");
  }
  if (linkEl) linkEl.href = url;
  if (frameEl) frameEl.src = url;
  abrirModal("modalLegal");
}

async function abrirModalFeedback(defaultCat = "bug") {
  const catEl = document.getElementById("fbCategory");
  if (catEl && defaultCat) catEl.value = defaultCat;
  const nameEl = document.getElementById("fbName");
  const emailEl = document.getElementById("fbEmail");
  if (state.user) {
    if (nameEl && !nameEl.value) nameEl.value = state.user.name || "";
    if (emailEl && !emailEl.value) emailEl.value = state.user.email || "";
  }
  _showStatusBox("fbStatusBox", "");
  abrirModal("modalFeedback");
  await cargarMisReportesFeedback();
}

async function cargarMisReportesFeedback() {
  const wrap = document.getElementById("fbUserHistoryWrap");
  const listEl = document.getElementById("fbUserHistoryList");
  if (!wrap || !listEl) return;
  if (!state.user) {
    wrap.classList.add("hidden");
    listEl.innerHTML = "";
    return;
  }
  try {
    const res = await fetch("/api/feedback");
    const data = await res.json();
    const reports = (data.ok && Array.isArray(data.reports)) ? data.reports : [];
    if (!reports.length) {
      wrap.classList.add("hidden");
      listEl.innerHTML = "";
      return;
    }
    wrap.classList.remove("hidden");
    const catLabels = { bug: "Bug", improvement: "Mejora", suggestion: "Sugerencia", question: "Duda" };
    const statusLabels = { open: "Recibido", reviewing: "En revisión", resolved: "Resuelto" };
    listEl.innerHTML = reports.map((r) => `
      <div class="flex items-center justify-between gap-2 bg-surface-container-low px-2.5 py-1.5 rounded-lg border border-outline-variant/25">
        <div class="min-w-0">
          <div class="font-semibold text-on-surface truncate">${escapeHtml(r.title)}</div>
          <div class="text-[10px] text-on-surface-variant">#${escapeHtml(r.id)} · ${escapeHtml(catLabels[r.category] || r.category)} · ${escapeHtml(r.module || "general")}</div>
        </div>
        <span class="shrink-0 text-[10px] font-bold px-2 py-0.5 rounded-full bg-primary/15 text-primary">${escapeHtml(statusLabels[r.status] || r.status)}</span>
      </div>
    `).join("");
  } catch (_) {}
}

async function enviarFeedbackPublico() {
  const category = document.getElementById("fbCategory")?.value || "bug";
  const moduleName = document.getElementById("fbModule")?.value || "general";
  const severity = document.getElementById("fbSeverity")?.value || "normal";
  const contactName = (document.getElementById("fbName")?.value || "").trim();
  const contactEmail = (document.getElementById("fbEmail")?.value || "").trim();
  const title = (document.getElementById("fbTitle")?.value || "").trim();
  const description = (document.getElementById("fbDescription")?.value || "").trim();
  const includeCtx = Boolean(document.getElementById("fbIncludeContext")?.checked);

  if (title.length < 4) {
    _showStatusBox("fbStatusBox", "El asunto debe tener al menos 4 caracteres.", true);
    return;
  }
  if (description.length < 10) {
    _showStatusBox("fbStatusBox", "Describe con más detalle tu reporte o sugerencia (mínimo 10 caracteres).", true);
    return;
  }

  const context = includeCtx ? {
    app_mode: state.appMode || "shorts",
    plan_id: state.user?.plan_id || "anon",
    project_id: state.project?.id || "",
    viewport: `${window.innerWidth}x${window.innerHeight}`,
    user_agent: (navigator.userAgent || "").slice(0, 180),
  } : {};

  const btn = document.getElementById("fbSubmitBtn");
  if (btn) btn.disabled = true;
  _showStatusBox("fbStatusBox", "Enviando...");
  try {
    const res = await fetch("/api/feedback", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        category,
        module: moduleName,
        severity,
        contact_name: contactName,
        contact_email: contactEmail,
        title,
        description,
        context,
      }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      _showStatusBox("fbStatusBox", data.error || "No se pudo registrar el reporte.", true);
      return;
    }
    _showStatusBox("fbStatusBox", data.message || "¡Enviado correctamente!");
    const tEl = document.getElementById("fbTitle");
    const dEl = document.getElementById("fbDescription");
    if (tEl) tEl.value = "";
    if (dEl) dEl.value = "";
    await cargarMisReportesFeedback();
  } catch (err) {
    _showStatusBox("fbStatusBox", `Error de red: ${err.message}`, true);
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function vincularCuentaPerfil() {
  const provider = document.getElementById("linkProviderSelect").value;
  const account_handle = (document.getElementById("linkHandleInput").value || "").trim();
  _showStatusBox("cuentaLinkMsg", "");
  const res = await fetch("/api/accounts/link", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ provider, account_handle, account_name: account_handle, is_demo: true }),
  });
  const data = await res.json();
  if (!data.ok) {
    _showStatusBox("cuentaLinkMsg", data.error || "No se pudo vincular.", true);
    return;
  }
  state.user = data.user;
  document.getElementById("linkHandleInput").value = "";
  actualizarHeaderCuenta();
  renderModalCuenta();
  _showStatusBox("cuentaLinkMsg", `Cuenta ${provider} (${account_handle}) vinculada al perfil.`);
}

async function desvincularCuentaPerfil(accountId) {
  const res = await fetch("/api/accounts/unlink", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ account_id: accountId }),
  });
  const data = await res.json();
  if (data.ok && data.user) {
    state.user = data.user;
    actualizarHeaderCuenta();
    renderModalCuenta();
  }
}

function applyPlanFeatureGatesUI() {
  const plan = state.user?.plan || null;
  const isFree = Boolean(plan && plan.id === "free");

  // Ajustar selector de calidad y FPS según plan
  const selRes = document.getElementById("shareDlResolution");
  const selFps = document.getElementById("shareDlFps");
  if (selRes) {
    const maxR = plan?.max_resolution || "2160p";
    const rOrder = { "720p": 1, "1080p": 2, "1440p": 3, "2160p": 4 };
    Array.from(selRes.options).forEach((opt) => {
      opt.disabled = isFree ? opt.value !== "720p" : (rOrder[opt.value] || 2) > (rOrder[maxR] || 2);
    });
    if (isFree) selRes.value = "720p";
  }
  if (selFps) {
    Array.from(selFps.options).forEach((opt) => {
      opt.disabled = isFree && Number(opt.value) > 30;
    });
    if (isFree) selFps.value = "30";
  }

  // Bloqueo visual en controles Pro dentro del editor 9:16 para Plan Gratuito
  const modoSel = document.getElementById("modoEncuadre");
  if (modoSel) {
    Array.from(modoSel.options).forEach((opt) => {
      opt.disabled = isFree && opt.value === "gameplay_blur";
    });
    if (isFree && modoSel.value === "gameplay_blur") modoSel.value = "split";
  }
  const tbCheck = document.getElementById("viroChkTextBehind");
  if (tbCheck) {
    tbCheck.disabled = isFree;
    if (isFree) tbCheck.checked = false;
  }
  const btnAutoViro = document.getElementById("btnAutoEditarViro");
  if (btnAutoViro) {
    btnAutoViro.disabled = isFree;
    btnAutoViro.title = isFree ? "Edición Dinámica reservada para Plan Plus / Pro" : "Aplicar Edición Dinámica IA";
  }
  renderCatalogoEstilos();
}

/* ==================== DESPLEGABLE DE PROYECTOS (RAIL IZQUIERDO) ==================== */
function toggleProyectosDropdown() {
  const dd = document.getElementById("proyectosDropdown");
  if (!dd) return;
  const willOpen = dd.classList.contains("hidden");
  if (willOpen) {
    dd.classList.remove("hidden");
    dd.classList.add("flex");
    document.getElementById("railBtnProyectos")?.classList.add("active");
    cargarDropdownProyectos();
  } else {
    cerrarProyectosDropdown();
  }
}

function cerrarProyectosDropdown() {
  const dd = document.getElementById("proyectosDropdown");
  if (dd) {
    dd.classList.add("hidden");
    dd.classList.remove("flex");
  }
  document.getElementById("railBtnProyectos")?.classList.remove("active");
}

function filtrarProyectosDropdown(filter, btn) {
  state.proyectosDropdownFilter = filter || "all";
  if (btn && btn.parentElement) {
    Array.from(btn.parentElement.querySelectorAll(".filter-chip")).forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
  }
  renderDropdownProyectos();
}

async function cargarDropdownProyectos() {
  try {
    const res = await fetch("/api/proyectos");
    const data = await res.json();
    state.proyectosCache = data.proyectos || [];
    renderDropdownProyectos();
  } catch (e) {
    const el = document.getElementById("proyectosDropdownList");
    if (el) el.innerHTML = `<p class="hint">Error cargando historial de proyectos.</p>`;
  }
}

function renderDropdownProyectos() {
  const wrap = document.getElementById("proyectosDropdownList");
  if (!wrap) return;
  const f = state.proyectosDropdownFilter || "all";
  const list = (state.proyectosCache || []).filter((p) => {
    if (f === "shorts") return p.clips_count > 0 || p.project_type === "shorts" || p.project_type === "both";
    if (f === "recap") return p.has_recap || p.project_type === "recap" || p.project_type === "both";
    return true;
  });
  if (!list.length) {
    wrap.innerHTML = `<p class="hint">No hay proyectos recientes en esta categoría.</p>`;
    return;
  }
  wrap.innerHTML = list.map((p) => {
    const isRecapDef = p.project_type === "recap";
    const badges = [];
    if (p.clips_count > 0) badges.push(`<span class="bg-primary/15 text-primary px-1.5 py-0.5 rounded text-[9px] font-bold">${p.clips_count} Clips</span>`);
    if (p.has_recap) badges.push(`<span class="bg-secondary/15 text-secondary px-1.5 py-0.5 rounded text-[9px] font-bold">YouTube ${p.recap_scenes_count || ""}</span>`);
    if (p.source_origin === "twitch_vod") badges.push(`<span class="bg-[#9146FF]/20 text-primary px-1.5 py-0.5 rounded text-[9px] font-bold">Twitch VOD</span>`);
    const targetMode = f === "recap" ? "recap" : (f === "shorts" ? "shorts" : (isRecapDef ? "recap" : "shorts"));
    return `
      <div class="bg-surface-container hover:bg-surface-container-high border border-outline-variant/25 rounded-xl p-2 flex flex-col gap-1.5 transition-all">
        <div class="flex items-center justify-between gap-2">
          <strong class="text-xs text-on-surface truncate flex-1" title="${escapeHtml(p.video_name)}">${escapeHtml(p.video_name)}</strong>
          <span class="text-[10px] font-mono text-on-surface-variant shrink-0">${fmtMMSS(p.duration)}</span>
        </div>
        <div class="flex items-center justify-between gap-1.5">
          <div class="flex flex-wrap gap-1">${badges.join("") || '<span class="text-[9px] text-outline">Nuevo VOD</span>'}</div>
          <div class="flex gap-1 shrink-0">
            ${p.project_type === "both" ? `
              <button class="btn-mini" ${p.video_exists ? "" : "disabled"} onclick="abrirProyectoDesdeDropdown('${p.id}', 'shorts')">Clips</button>
              <button class="btn-mini text-secondary" ${p.video_exists ? "" : "disabled"} onclick="abrirProyectoDesdeDropdown('${p.id}', 'recap')">YouTube</button>
            ` : `
              <button class="btn-mini text-primary" ${p.video_exists ? "" : "disabled"} onclick="abrirProyectoDesdeDropdown('${p.id}', '${targetMode}')">Continuar</button>
            `}
          </div>
        </div>
      </div>
    `;
  }).join("");
}

async function abrirProyectoDesdeDropdown(id, targetMode) {
  const res = await fetch("/api/proyecto/cargar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id }),
  });
  const data = await res.json();
  if (data.ok && data.project) {
    aplicarProyectoCargado(data.project);
    cerrarProyectosDropdown();
    cambiarAppMode(targetMode === "recap" ? "recap" : "shorts");
  }
}

/* ==================== FUENTES DE VIDEO: TWITCH VODS + DRIVE / ONEDRIVE ==================== */
function cambiarFuenteVideoTab(tab, btn) {
  ["local", "twitch", "cloud"].forEach((t) => {
    const pane = document.getElementById(`srcPane${t.charAt(0).toUpperCase() + t.slice(1)}`);
    if (pane) {
      pane.classList.toggle("hidden", t !== tab);
      if (t !== "local") pane.classList.toggle("flex", t === tab);
    }
  });
  if (btn && btn.parentElement) {
    Array.from(btn.parentElement.querySelectorAll(".tab-btn")).forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
  }
  const recWrap = document.getElementById("modalRecientesSection");
  if (recWrap) recWrap.classList.toggle("hidden", tab !== "local");

  if (tab === "twitch") {
    renderTwitchRecentChips();
    const inp = document.getElementById("twitchChannelInput");
    if (inp && !inp.value.trim()) {
      const twAcc = (state.user?.linked_accounts || []).find((a) => a.provider === "twitch" || a.provider === "twitch_vod");
      if (twAcc && twAcc.account_handle) inp.value = String(twAcc.account_handle).replace(/^@/, "");
    }
    if (inp && inp.value.trim()) cargarTwitchVods();
  }
}

function _getTwitchRecents() {
  try {
    return JSON.parse(localStorage.getItem("clipsbot_twitch_recents") || "[]") || [];
  } catch (e) {
    return [];
  }
}

function _saveTwitchRecent(login) {
  const clean = String(login || "").trim().replace(/^@/, "").toLowerCase();
  if (!clean) return;
  const list = [clean, ..._getTwitchRecents().filter((x) => x !== clean)].slice(0, 6);
  localStorage.setItem("clipsbot_twitch_recents", JSON.stringify(list));
  renderTwitchRecentChips();
}

function renderTwitchRecentChips() {
  const wrap = document.getElementById("twitchRecentWrap");
  const chipsEl = document.getElementById("twitchRecentChips");
  if (!wrap || !chipsEl) return;
  const list = _getTwitchRecents();
  if (!list.length) {
    wrap.classList.add("hidden");
    wrap.classList.remove("flex");
    chipsEl.innerHTML = "";
    return;
  }
  wrap.classList.remove("hidden");
  wrap.classList.add("flex");
  chipsEl.innerHTML = list.map((ch) => `
    <span class="inline-flex items-center gap-1 bg-surface-container border border-outline-variant/40 rounded-full px-2.5 py-0.5 text-[11px] text-on-surface">
      <button type="button" class="hover:text-primary" onclick="seleccionarChipTwitch('${escapeHtml(ch)}')">${escapeHtml(ch)}</button>
      <button type="button" class="text-on-surface-variant hover:text-error text-[12px]" onclick="eliminarChipTwitch('${escapeHtml(ch)}')">×</button>
    </span>
  `).join("");
}

function seleccionarChipTwitch(ch) {
  const inp = document.getElementById("twitchChannelInput");
  if (inp) inp.value = ch;
  cargarTwitchVods();
}

function eliminarChipTwitch(ch) {
  const list = _getTwitchRecents().filter((x) => x !== ch);
  localStorage.setItem("clipsbot_twitch_recents", JSON.stringify(list));
  renderTwitchRecentChips();
}

function limpiarBusquedaTwitch() {
  const inp = document.getElementById("twitchChannelInput");
  if (inp) {
    inp.value = "";
    inp.focus();
  }
}

function cambiarTipoTwitchVod(videoType) {
  state.twitchVideoType = videoType === "clips" ? "clips" : "videos";
  const bVid = document.getElementById("btnTwTypeVideos");
  const bCli = document.getElementById("btnTwTypeClips");
  if (bVid && bCli) {
    const isVid = state.twitchVideoType === "videos";
    bVid.className = `px-3 py-1 rounded-md text-xs font-bold transition-all ${isVid ? "bg-on-surface text-surface" : "text-on-surface-variant hover:text-on-surface"}`;
    bCli.className = `px-3 py-1 rounded-md text-xs font-bold transition-all ${!isVid ? "bg-on-surface text-surface" : "text-on-surface-variant hover:text-on-surface"}`;
  }
  if (document.getElementById("twitchChannelInput")?.value?.trim()) {
    cargarTwitchVods(state.twitchVideoType);
  }
}

async function cargarTwitchVods(forcedType = null) {
  if (forcedType) state.twitchVideoType = forcedType === "clips" ? "clips" : "videos";
  const vtype = state.twitchVideoType || "videos";
  const login = (document.getElementById("twitchChannelInput")?.value || "").trim().replace(/^@/, "");
  const wrap = document.getElementById("listaTwitchVods");
  const stTxt = document.getElementById("twitchVodStatusTxt");
  const hdrTxt = document.getElementById("twitchHeaderCanalTxt");
  const loadEl = document.getElementById("twitchLoadingAnim");
  const loadTxt = document.getElementById("twitchLoadingText");
  if (!login) {
    if (wrap) wrap.innerHTML = `<p class="hint col-span-full">Escribe tu usuario de Twitch (ej. osalrara) y pulsa Buscar.</p>`;
    return;
  }
  _saveTwitchRecent(login);
  if (hdrTxt) hdrTxt.textContent = vtype === "clips" ? `Clips de ${login}` : `Vídeos de ${login}`;
  if (state.user) {
    fetch("/api/accounts/link", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ provider: "twitch_vod", account_handle: login, is_demo: true }),
    }).then((r) => r.json()).then((d) => { if (d.ok && d.user) state.user = d.user; }).catch(() => {});
  }

  if (loadEl) {
    loadEl.classList.remove("hidden");
    loadEl.classList.add("flex");
  }
  if (loadTxt) loadTxt.textContent = `Buscando ${vtype === "clips" ? "clips" : "directos publicados"} de @${login} en Twitch...`;
  if (wrap) wrap.innerHTML = "";

  try {
    const res = await fetch(`/api/twitch/vods?login=${encodeURIComponent(login)}&type=${encodeURIComponent(vtype)}`);
    const data = await res.json();
    if (!data.ok) {
      if (wrap) wrap.innerHTML = `<p class="hint col-span-full text-error">${escapeHtml(data.error || "No se pudieron obtener los VODs.")}</p>`;
      return;
    }
    if (stTxt && data.note) stTxt.textContent = data.note;
    const vods = data.vods || [];
    state.twitchVodsCache = vods;
    if (!vods.length) {
      if (wrap) wrap.innerHTML = `<p class="hint col-span-full">No se encontraron ${vtype === "clips" ? "clips" : "VODs públicos"} para @${escapeHtml(login)}.</p>`;
      return;
    }
    if (wrap) {
      wrap.innerHTML = vods.map((v, idx) => {
        const dur = v.duration_str || fmtMMSS(v.duration_sec);
        const thumbHtml = v.thumbnail_url
          ? `<img src="${escapeHtml(v.thumbnail_url)}" alt="${escapeHtml(v.title)}" class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300" loading="lazy" />`
          : `<div class="w-full h-full flex items-center justify-center bg-surface-container-highest text-[#9146FF]"><span class="material-symbols-outlined text-[32px]">live_tv</span></div>`;
        return `
          <div class="group relative rounded-xl overflow-hidden border border-outline-variant/30 bg-surface-container aspect-video flex flex-col justify-end shadow-sm hover:border-primary/70 transition-all">
            <div class="absolute inset-0 bg-black">${thumbHtml}</div>
            <div class="absolute inset-0 bg-gradient-to-t from-black/95 via-black/45 to-black/15"></div>
            <div class="absolute top-1.5 left-1.5 right-1.5 flex items-center justify-between gap-1 z-10">
              <span class="bg-black/75 backdrop-blur-sm text-white font-mono text-[10px] px-1.5 py-0.5 rounded font-bold">${escapeHtml(dur)}</span>
              <button type="button" class="bg-black/75 hover:bg-primary text-white text-[10px] px-2 py-0.5 rounded font-semibold flex items-center gap-0.5" title="Previsualizar vídeo" onclick="previsualizarTwitchVod(${idx})">
                <span class="material-symbols-outlined text-[12px]">play_circle</span> Ver
              </button>
            </div>
            <div class="relative z-10 px-2 pb-1.5 pt-2 flex flex-col gap-1">
              <div class="flex items-center justify-center gap-1 opacity-95">
                <button type="button" class="px-2 py-1 rounded-lg bg-gradient-to-r from-[#d946ef]/85 to-[#f472b6]/85 hover:brightness-110 text-white text-[10px] font-bold shadow-md flex items-center gap-1" onclick="importarTwitchVod(${idx}, 'shorts')">
                  <span class="material-symbols-outlined text-[12px]">auto_awesome</span> Sacar clips
                </button>
                <button type="button" class="px-2 py-1 rounded-lg bg-surface-container/90 hover:bg-secondary hover:text-surface text-on-surface text-[10px] font-bold border border-white/15" onclick="importarTwitchVod(${idx}, 'recap')">
                  YT 16:9
                </button>
              </div>
              <div class="text-[11px] font-bold text-white truncate leading-tight" title="${escapeHtml(v.title)}">${escapeHtml(v.title)}</div>
              <div class="text-[10px] text-white/75 truncate">${escapeHtml(login)}${v.created_at ? ` · ${escapeHtml(v.created_at)}` : ""}${v.view_count ? ` · ${Number(v.view_count).toLocaleString()} vistas` : ""}</div>
            </div>
          </div>
        `;
      }).join("");
    }
  } catch (e) {
    if (wrap) wrap.innerHTML = `<p class="hint col-span-full text-error">Error consultando Twitch: ${escapeHtml(e.message)}</p>`;
  } finally {
    if (loadEl) {
      loadEl.classList.add("hidden");
      loadEl.classList.remove("flex");
    }
  }
}

function previsualizarTwitchVod(idx) {
  const v = (state.twitchVodsCache || [])[idx];
  if (!v) return;
  const box = document.getElementById("twitchVodPreviewBox");
  const titleEl = document.getElementById("twitchPreviewTitle");
  const mediaEl = document.getElementById("twitchPreviewMedia");
  box.classList.remove("hidden");
  box.classList.add("flex");
  titleEl.textContent = `${v.title} (${v.duration_str || fmtMMSS(v.duration_sec)})`;
  const parentHost = window.location.hostname || "127.0.0.1";
  if (!v.is_demo && v.kind === "clip" && v.embed_id) {
    mediaEl.innerHTML = `<iframe src="https://clips.twitch.tv/embed?clip=${encodeURIComponent(v.embed_id)}&parent=${encodeURIComponent(parentHost)}&autoplay=false" class="w-full h-full border-0" allowfullscreen></iframe>`;
  } else if (!v.is_demo && /^\d+$/.test(String(v.embed_id || v.id))) {
    const vid = String(v.embed_id || v.id);
    mediaEl.innerHTML = `<iframe src="https://player.twitch.tv/?video=${encodeURIComponent(vid)}&parent=${encodeURIComponent(parentHost)}&autoplay=false" class="w-full h-full border-0" allowfullscreen></iframe>`;
  } else {
    mediaEl.innerHTML = `
      <div class="p-4 text-center flex flex-col items-center gap-1.5">
        <span class="material-symbols-outlined text-primary text-[32px]">smart_display</span>
        <div class="font-bold text-xs text-on-surface">${escapeHtml(v.title)}</div>
        <div class="text-[11px] text-secondary">Publicado · Duración ${escapeHtml(v.duration_str)} · Listo para importar a Clips o YouTube 16:9</div>
      </div>
    `;
  }
}

async function importarTwitchVod(idx, targetMode) {
  const v = (state.twitchVodsCache || [])[idx];
  if (!v) return;
  mostrarErrorModal("Importando VOD de Twitch...");
  const res = await fetch("/api/twitch/import-vod", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ vod_id: v.id, url: v.url, title: v.title, is_demo: Boolean(v.is_demo), target_mode: targetMode }),
  });
  const data = await res.json();
  if (!data.ok) {
    mostrarErrorModal(data.error || "Error importando VOD.");
    return;
  }
  mostrarErrorModal("");
  aplicarProyectoCargado(data.project);
  cerrarModal("modalVideo");
  cambiarAppMode(targetMode === "recap" ? "recap" : "shorts");
}

async function _loadGooglePickerSdk() {
  if (window.google?.picker) return true;
  await new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "https://apis.google.com/js/api.js";
    s.onload = resolve;
    s.onerror = () => reject(new Error("No se pudo cargar Google Picker SDK"));
    document.head.appendChild(s);
  });
  await new Promise((resolve, reject) => {
    window.gapi.load("picker", { callback: resolve, onerror: reject });
  });
  return Boolean(window.google?.picker);
}

async function abrirPickerNube(provider) {
  const isGd = provider === "google_drive";
  if (!isGd) {
    _showStatusBox(
      "modalError",
      "Microsoft OneDrive Picker v8: pega el enlace de descarga/compartido de OneDrive abajo (o usa 'Probar con video Demo en la nube'). Configura Microsoft Client ID en IA/OAuth."
    );
    return;
  }
  try {
    const r = await fetch("/api/oauth/google-picker-session");
    const sess = await r.json();
    if (r.ok && sess.ok && sess.picker_ready) {
      _showStatusBox("modalError", "Abriendo Google Drive Picker (permiso limitado drive.file)...");
      await _loadGooglePickerSdk();
      const view = new window.google.picker.DocsView(window.google.picker.ViewId.DOCS_VIDEOS);
      view.setMimeTypes("video/mp4,video/quicktime,video/x-matroska,video/webm,video/avi");
      const picker = new window.google.picker.PickerBuilder()
        .addView(view)
        .setOAuthToken(sess.access_token)
        .setDeveloperKey(sess.api_key)
        .setOrigin(`${window.location.protocol}//${window.location.host}`)
        .setCallback(async (data) => {
          if (data.action === window.google.picker.Action.PICKED && data.docs?.[0]) {
            const doc = data.docs[0];
            const dlUrl = `https://www.googleapis.com/drive/v3/files/${encodeURIComponent(doc.id)}?alt=media`;
            await importarDesdeUrlNube(dlUrl, doc.name || "drive_video.mp4");
          }
        })
        .build();
      picker.setVisible(true);
      return;
    }
  } catch (err) {
    console.warn("Fallback manual Google Drive:", err);
  }
  _showStatusBox(
    "modalError",
    "Google Drive Picker (scope drive.file sin auditoría CASA): conecta Google Drive en tu cuenta o pega un enlace compartido abajo (o usa 'Probar con video Demo en la nube'). Configura Google Client ID + API Key en IA/OAuth para el selector nativo."
  );
}

async function importarDesdeUrlNube(forcedUrl = "", forcedName = "") {
  const url = forcedUrl || (document.getElementById("cloudFileUrlInput")?.value || "").trim();
  if (!url) {
    mostrarErrorModal("Ingresa un enlace de Google Drive / OneDrive o usa el botón de video Demo.");
    return;
  }
  const prov = url.includes("onedrive") || url.includes("1drv.ms") ? "onedrive" : "google_drive";
  mostrarErrorModal("Descargando video desde la nube...");
  const res = await fetch("/api/cloud/import", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ provider: prov, url, file_name: forcedName || "video_nube.mp4" }),
  });
  const data = await res.json();
  if (!data.ok) {
    mostrarErrorModal(data.error || "No se pudo importar desde la nube.");
    return;
  }
  mostrarErrorModal("");
  aplicarProyectoCargado(data.project);
  cerrarModal("modalVideo");
}

async function cargarOAuthClients() {
  try {
    const res = await fetch("/api/oauth/clients");
    const data = await res.json();
    const c = data.clients || {};
    const map = {
      oauthGoogleClientId: "google_client_id",
      oauthGoogleClientSecret: "google_client_secret",
      oauthGoogleApiKey: "google_api_key",
      oauthTwitchClientId: "twitch_client_id",
      oauthTwitchClientSecret: "twitch_client_secret",
      oauthMicrosoftClientId: "microsoft_client_id",
      oauthTiktokClientKey: "tiktok_client_key",
      oauthTiktokClientSecret: "tiktok_client_secret",
      oauthMetaAppId: "meta_app_id",
      oauthMetaAppSecret: "meta_app_secret",
      oauthPublicBaseUrl: "public_base_url",
    };
    Object.entries(map).forEach(([elId, key]) => {
      const el = document.getElementById(elId);
      if (el && c[key] && c[key] !== "***") el.value = c[key];
    });
  } catch (e) {}
}

async function guardarOAuthClients() {
  const payload = {
    google_client_id: document.getElementById("oauthGoogleClientId")?.value || "",
    google_client_secret: document.getElementById("oauthGoogleClientSecret")?.value || "",
    google_api_key: document.getElementById("oauthGoogleApiKey")?.value || "",
    twitch_client_id: document.getElementById("oauthTwitchClientId")?.value || "",
    twitch_client_secret: document.getElementById("oauthTwitchClientSecret")?.value || "",
    microsoft_client_id: document.getElementById("oauthMicrosoftClientId")?.value || "",
    tiktok_client_key: document.getElementById("oauthTiktokClientKey")?.value || "",
    tiktok_client_secret: document.getElementById("oauthTiktokClientSecret")?.value || "",
    meta_app_id: document.getElementById("oauthMetaAppId")?.value || "",
    meta_app_secret: document.getElementById("oauthMetaAppSecret")?.value || "",
    public_base_url: document.getElementById("oauthPublicBaseUrl")?.value || "http://127.0.0.1:8765",
  };
  const res = await fetch("/api/oauth/clients", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  _showStatusBox("cfgLlmTestOut", data.ok ? "Credenciales OAuth guardadas correctamente." : "Error guardando credenciales.", !data.ok);
}

/* ==================== COMPARTIR EN REDES Y DESCARGA (CALIDAD/FPS) ==================== */
function _getShareMediaContext() {
  if (state.appMode === "recap") {
    const recap = ensureRecap();
    const netSec = (recap?.scenes || []).reduce((acc, s) => acc + Number(s.net_duration || (s.end - s.start) || 0), 0);
    return {
      mode: "16:9",
      title: `${state.project?.story_context?.game || "Gameplay"}: Resumen Completo`,
      duration_sec: Math.max(10, netSec || 60),
      exported_path: recap?.exported_path || "",
      source_path: state.project?.video_path || "",
      game: state.project?.story_context?.game || "Gaming",
    };
  }
  const clip = activeClip();
  return {
    mode: "9:16",
    title: clip?.title || "Clip Viral",
    duration_sec: clip ? Math.max(5, Number(clip.end) - Number(clip.start)) : 60,
    exported_path: clip?.exported_path || "",
    source_path: state.project?.video_path || "",
    game: state.project?.story_context?.game || "Gaming",
  };
}

function abrirModalCompartir() {
  if (!state.project) {
    abrirModal("modalVideo");
    return;
  }
  const ctx = _getShareMediaContext();
  const isOver3m = ctx.duration_sec > 180;
  document.getElementById("shareTargetInfo").textContent =
    `${ctx.mode === "16:9" ? "Video YouTube 16:9" : "Clip 9:16"} · ${ctx.title} (${fmtMMSS(ctx.duration_sec)})${isOver3m ? " · +3 min" : ""}`;

  // Restaurar última preferencia de calidad/FPS
  const prefs = state.user?.download_prefs || JSON.parse(localStorage.getItem("clipsbot_dl_prefs") || "{}");
  if (prefs.resolution) document.getElementById("shareDlResolution").value = prefs.resolution;
  if (prefs.fps) document.getElementById("shareDlFps").value = String(prefs.fps);
  document.getElementById("shareRememberPrefs").checked = Boolean(prefs.remember);
  applyPlanFeatureGatesUI();

  const plan = state.user?.plan;
  document.getElementById("sharePlanDlNotice").textContent = plan
    ? (plan.watermark ? `${plan.name}: máx ${plan.max_resolution} ${plan.max_fps}fps (con marca de agua)` : `${plan.name}: hasta ${plan.max_resolution} ${plan.max_fps}fps sin marca`)
    : "Exportación local 1080p";

  // Poblar ÚNICAMENTE redes vinculadas en el perfil
  const netWrap = document.getElementById("shareLinkedNetworksList");
  const formWrap = document.getElementById("shareNetworkFormWrap");
  formWrap.classList.add("hidden");
  _showStatusBox("shareDlStatus", "");
  _showStatusBox("sharePublishStatus", "");

  const socialLinked = (state.user?.linked_accounts || []).filter((a) => a.is_social);
  if (!state.user) {
    netWrap.innerHTML = `<p class="hint">Inicia sesión para publicar en tus cuentas vinculadas de YouTube, TikTok, Instagram, Facebook, Twitch o X.</p>`;
  } else if (Number(state.user.social_accounts_limit || 0) <= 0) {
    netWrap.innerHTML = `<p class="hint">Tu Plan Gratuito solo permite descarga local. Actualiza a <strong>Plus</strong> (3 redes) o <strong>Pro</strong> (6 redes) para publicar directamente.</p>`;
  } else if (!socialLinked.length) {
    netWrap.innerHTML = `<p class="hint">No tienes redes sociales vinculadas en tu perfil aún. Pulsa <strong>Gestionar cuentas</strong> para conectar YouTube, TikTok, Instagram, etc.</p>`;
  } else {
    netWrap.innerHTML = socialLinked.map((acc) => `
      <button class="flex items-center gap-2 px-3 py-2 rounded-xl bg-surface-container-low hover:bg-surface-container-high border border-outline-variant/40 text-xs font-bold text-on-surface" onclick="seleccionarRedCompartir('${acc.provider}')">
        <span>${escapeHtml((state.socialProviders[acc.provider]?.name || acc.provider))}</span>
        <span class="text-[10px] text-secondary font-normal">@${escapeHtml(acc.account_handle)}</span>
        <span class="text-[9px] px-1.5 py-0.5 rounded ${acc.is_demo ? "bg-error/15 text-error" : "bg-secondary/15 text-secondary"}">${acc.is_demo ? "Sandbox" : "OAuth ✓"}</span>
      </button>
    `).join("");
  }

  abrirModal("modalCompartir");
}

async function descargarVideoConOpciones() {
  const resolution = document.getElementById("shareDlResolution").value;
  const fps = Number(document.getElementById("shareDlFps").value) || 30;
  const remember = Boolean(document.getElementById("shareRememberPrefs").checked);

  if (remember) {
    localStorage.setItem("clipsbot_dl_prefs", JSON.stringify({ resolution, fps, remember: true }));
  } else {
    localStorage.removeItem("clipsbot_dl_prefs");
  }
  await fetch("/api/download-prefs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ resolution, fps, remember }),
  }).then((r) => r.json()).then((d) => { if (d.ok && d.user) state.user = d.user; }).catch(() => {});

  const btn = document.getElementById("btnShareDownload");
  btn.disabled = true;
  _showStatusBox("shareDlStatus", `Renderizando video en ${resolution} @ ${fps} FPS...`);

  const resRender = state.appMode === "recap"
    ? await exportarResumen169({ resolution, fps })
    : await generarClipActual({ resolution, fps });

  btn.disabled = false;
  if (!resRender || !resRender.ok || !resRender.path) {
    _showStatusBox("shareDlStatus", resRender?.error || "Error al renderizar descarga.", true);
    return;
  }
  _showStatusBox("shareDlStatus", `Listo (${resolution} ${fps}fps). Iniciando descarga...`);
  const dlLink = document.createElement("a");
  dlLink.href = `/api/descargar-export?path=${encodeURIComponent(resRender.path)}`;
  dlLink.download = "";
  document.body.appendChild(dlLink);
  dlLink.click();
  dlLink.remove();
}

function _syncTikTokCommercialPolicyUI() {
  const fieldsEl = document.getElementById("shareFormDynamicFields");
  if (!fieldsEl) return;
  const qPub = (id) => fieldsEl.querySelector(`#${id}`);
  const commOn = Boolean(qPub("pubTtCommercialToggle")?.checked);
  const optsBox = qPub("pubTtCommercialOpts");
  if (optsBox) optsBox.classList.toggle("hidden", !commOn);

  const yourBrand = Boolean(qPub("pubTtYourBrand")?.checked);
  const branded = Boolean(qPub("pubTtBrandedContent")?.checked);
  const privSel = qPub("pubPrivacy");
  const selfOpt = privSel ? privSel.querySelector('option[value="SELF_ONLY"]') : null;
  if (selfOpt) {
    selfOpt.disabled = commOn && branded;
    selfOpt.textContent = (commOn && branded)
      ? "Solo yo (no disponible para contenido patrocinado)"
      : "Solo yo (Privado)";
  }
  if (commOn && branded && privSel?.value === "SELF_ONLY") {
    privSel.value = "";
  }

  const hintEl = qPub("pubTtCommercialHint");
  if (hintEl) {
    if (!commOn) {
      hintEl.textContent = "";
    } else if (yourBrand && branded) {
      hintEl.textContent = 'Se etiquetará como "Colaboración pagada" en TikTok (no puede ser privado).';
    } else if (branded) {
      hintEl.textContent = 'Se etiquetará como "Colaboración pagada" en TikTok y requiere visibilidad Pública o Amigos.';
    } else if (yourBrand) {
      hintEl.textContent = 'Se etiquetará como "Contenido promocional" en TikTok.';
    } else {
      hintEl.textContent = "Selecciona al menos una opción: 'Tu propia marca' o 'Contenido patrocinado'.";
    }
  }

  const legalEl = qPub("pubTtMusicPolicyText");
  if (legalEl) {
    legalEl.innerHTML = (commOn && branded)
      ? 'Al publicar, aceptas la <a href="https://www.tiktok.com/legal/page/global/music-usage-confirmation/en" target="_blank" rel="noopener" class="text-primary underline">Confirmación de Uso de Música de TikTok</a> (<em>By posting, you agree to TikTok\'s Music Usage Confirmation</em>) y la <a href="https://www.tiktok.com/legal/page/global/bc-policy/en" target="_blank" rel="noopener" class="text-primary underline">Política de Contenido Patrocinado</a>.'
      : 'Al publicar, aceptas la <a href="https://www.tiktok.com/legal/page/global/music-usage-confirmation/en" target="_blank" rel="noopener" class="text-primary underline">Confirmación de Uso de Música de TikTok</a> (<em>By posting, you agree to TikTok\'s Music Usage Confirmation</em>).';
  }
}

function _renderTikTokFormHTML(ctx, defDesc, isLongTT, creatorInfo) {
  const privLabels = {
    PUBLIC_TO_EVERYONE: "Público (Todos)",
    MUTUAL_FOLLOW_FRIENDS: "Amigos (Seguidores mutuos)",
    FOLLOWER_OF_CREATOR: "Seguidores",
    SELF_ONLY: "Solo yo (Privado)",
  };
  const privOpts = (creatorInfo?.privacy_level_options || ["PUBLIC_TO_EVERYONE", "MUTUAL_FOLLOW_FRIENDS", "SELF_ONLY"])
    .map((v) => `<option value="${escapeHtml(v)}">${escapeHtml(privLabels[v] || v)}</option>`)
    .join("");
  const nick = creatorInfo?.creator_nickname || creatorInfo?.creator_username || "Creador TikTok";
  const handleTxt = creatorInfo?.creator_username ? `@${creatorInfo.creator_username}` : "";
  const disComment = Boolean(creatorInfo?.comment_disabled);
  const disDuet = Boolean(creatorInfo?.duet_disabled);
  const disStitch = Boolean(creatorInfo?.stitch_disabled);
  const previewSrc = ctx.exported_path || ctx.source_path;
  const maxDur = Number(creatorInfo?.max_video_post_duration_sec || 600);
  const initCaption = `${defDesc}${isLongTT ? " #storytime #gameplay" : " #fyp #clips"}`.slice(0, 2200);

  return `
    ${ctx.duration_sec > maxDur ? `<p class="hint text-error">Aviso: el video supera el límite actual del creador (${Math.round(maxDur / 60)} min). Descárgalo para subirlo en TikTok Web.</p>` : ""}
    <div class="grid grid-cols-1 sm:grid-cols-[128px_1fr] gap-3 items-start bg-surface-container p-2.5 rounded-xl border border-outline-variant/30">
      <div class="w-full sm:w-[128px] aspect-[9/16] rounded-lg overflow-hidden bg-black border border-outline-variant/30 flex items-center justify-center">
        ${previewSrc
          ? `<video src="/api/video-stream?path=${encodeURIComponent(previewSrc)}" controls muted playsinline preload="metadata" class="w-full h-full object-contain"></video>`
          : `<span class="text-[10px] text-on-surface-variant p-2 text-center">Vista previa al exportar</span>`}
      </div>
      <div class="flex flex-col gap-2 min-w-0">
        <div class="flex flex-wrap items-center justify-between gap-2 bg-surface-container-low px-2.5 py-1.5 rounded-lg border border-outline-variant/25">
          <div class="flex items-center gap-1.5 text-xs">
            <span class="text-on-surface-variant">Creador:</span>
            <strong class="text-on-surface">${escapeHtml(nick)}</strong>
            ${handleTxt ? `<span class="text-secondary text-[11px]">(${escapeHtml(handleTxt)})</span>` : ""}
          </div>
          <span class="text-[10px] px-1.5 py-0.5 rounded ${creatorInfo?.is_sandbox ? "bg-error/15 text-error" : "bg-secondary/15 text-secondary"}">${creatorInfo?.is_sandbox ? "Modo Sandbox" : "Creator Info OK"}</span>
        </div>
        <div>
          <div class="flex items-center justify-between mb-1">
            <label for="pubDesc" class="field-lbl m-0">Descripción / Caption editable</label>
            <span id="pubTtCharCount" class="text-[10px] text-on-surface-variant">${initCaption.length} / 2200</span>
          </div>
          <textarea id="pubDesc" rows="3" maxlength="2200" placeholder="Caption de TikTok (hashtags + gancho)..." oninput="const c=document.getElementById('pubTtCharCount'); if(c) c.textContent=this.value.length + ' / 2200';">${escapeHtml(initCaption)}</textarea>
        </div>
      </div>
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5 items-start">
      <div>
        <label for="pubPrivacy" class="field-lbl">Quién puede ver este video (obligatorio)</label>
        <select id="pubPrivacy" class="w-full" onchange="_syncTikTokCommercialPolicyUI()">
          <option value="" selected disabled>Selecciona privacidad de TikTok...</option>
          ${privOpts}
        </select>
      </div>
      <div class="flex flex-col gap-1">
        <span class="field-lbl">Permitir a otros usuarios (apagado por defecto)</span>
        <div class="flex flex-wrap items-center gap-3 text-xs bg-surface-container px-2.5 py-2 rounded-lg border border-outline-variant/25">
          <label class="${disComment ? "opacity-45 cursor-not-allowed" : "cursor-pointer"}" title="${disComment ? "Desactivado en tu cuenta de TikTok" : ""}">
            <input id="pubAllowComment" type="checkbox" ${disComment ? "disabled" : ""} /> Comentarios
          </label>
          <label class="${disDuet ? "opacity-45 cursor-not-allowed" : "cursor-pointer"}" title="${disDuet ? "Desactivado en tu cuenta de TikTok" : ""}">
            <input id="pubAllowDuet" type="checkbox" ${disDuet ? "disabled" : ""} /> Dúo
          </label>
          <label class="${disStitch ? "opacity-45 cursor-not-allowed" : "cursor-pointer"}" title="${disStitch ? "Desactivado en tu cuenta de TikTok" : ""}">
            <input id="pubAllowStitch" type="checkbox" ${disStitch ? "disabled" : ""} /> Pegar
          </label>
        </div>
      </div>
    </div>

    <div class="bg-surface-container p-2.5 rounded-xl border border-outline-variant/30 flex flex-col gap-2">
      <label class="flex items-center justify-between gap-2 text-xs font-semibold text-on-surface cursor-pointer">
        <span>Divulgar contenido comercial (promocional / patrocinado)</span>
        <input id="pubTtCommercialToggle" type="checkbox" onchange="_syncTikTokCommercialPolicyUI()" />
      </label>
      <div id="pubTtCommercialOpts" class="hidden flex flex-col gap-1.5 pl-2 border-l-2 border-primary/40 text-xs">
        <label class="flex items-start gap-2 cursor-pointer">
          <input id="pubTtYourBrand" type="checkbox" onchange="_syncTikTokCommercialPolicyUI()" />
          <span><strong>Tu propia marca:</strong> promocionas tu propio canal, servicio o negocio.</span>
        </label>
        <label class="flex items-start gap-2 cursor-pointer">
          <input id="pubTtBrandedContent" type="checkbox" onchange="_syncTikTokCommercialPolicyUI()" />
          <span><strong>Contenido patrocinado (Branded Content):</strong> promocionas a un tercero a cambio de valor.</span>
        </label>
        <div id="pubTtCommercialHint" class="text-[11px] text-tertiary"></div>
      </div>
    </div>

    <label class="flex items-start gap-2 text-[11px] text-on-surface-variant bg-surface-container p-2.5 rounded-xl border border-outline-variant/25 cursor-pointer">
      <input id="pubTtMusicConfirm" type="checkbox" class="mt-0.5" />
      <span id="pubTtMusicPolicyText">Al publicar, aceptas la <a href="https://www.tiktok.com/legal/page/global/music-usage-confirmation/en" target="_blank" rel="noopener" class="text-primary underline">Confirmación de Uso de Música de TikTok</a> (<em>By posting, you agree to TikTok's Music Usage Confirmation</em>).</span>
    </label>
  `;
}

async function seleccionarRedCompartir(provider) {
  state.shareSelectedProvider = provider;
  const ctx = _getShareMediaContext();
  const isOver3m = ctx.duration_sec > 180;
  const isLongYT = provider === "youtube" && (isOver3m || ctx.mode === "16:9");
  const isLongTT = provider === "tiktok" && isOver3m;

  const formWrap = document.getElementById("shareNetworkFormWrap");
  formWrap.classList.remove("hidden");
  formWrap.classList.add("flex");
  _showStatusBox("sharePublishStatus", "");

  const spec = state.socialProviders[provider] || { name: provider };
  document.getElementById("shareFormNetworkTitle").textContent = `Publicar en ${spec.name}`;
  document.getElementById("shareFormRuleNote").textContent = spec.notes || "";

  let badgeTxt = "Clip / Reel";
  if (provider === "youtube") badgeTxt = isLongYT ? "YouTube Video Largo (>3 min / 16:9)" : "YouTube Short (<=3 min)";
  else if (provider === "tiktok") badgeTxt = isLongTT ? "TikTok Video Largo (3-10 min)" : "TikTok Clip (<=3 min)";
  else if (provider === "instagram") badgeTxt = "Instagram Reel (9:16)";
  else if (provider === "facebook") badgeTxt = (isOver3m || ctx.mode === "16:9") ? "Facebook Video" : "Facebook Reel";
  else if (provider === "twitch") badgeTxt = "Twitch Clip / Highlight";
  else if (provider === "x") badgeTxt = "X Video Post";
  document.getElementById("shareFormFormatBadge").textContent = badgeTxt;

  const fieldsEl = document.getElementById("shareFormDynamicFields");
  const defDesc = `${ctx.title} · Jugando ${ctx.game} #gaming #${String(ctx.game).toLowerCase().replace(/\s+/g, "")}`;
  if (provider === "youtube") {
    fieldsEl.innerHTML = `
      <input id="pubTitle" type="text" maxlength="100" value="${escapeHtml(ctx.title)}" placeholder="Título YouTube (máx 100 chars)" />
      <textarea id="pubDesc" rows="3" placeholder="Descripción para YouTube...">${escapeHtml(isLongYT ? defDesc : `${defDesc} #Shorts`)}</textarea>
      <div class="grid grid-cols-3 gap-2">
        <select id="pubPrivacy">
          <option value="public">Público</option>
          <option value="unlisted">No listado</option>
          <option value="private">Privado</option>
        </select>
        <select id="pubCategory">
          <option value="20">Categoría: Gaming</option>
          <option value="24">Entretenimiento</option>
        </select>
        <select id="pubMadeForKids">
          <option value="false">No creado para niños</option>
          <option value="true">Sí, para niños</option>
        </select>
      </div>
      <input id="pubTags" type="text" value="${escapeHtml(ctx.game)}, gameplay, highlights" placeholder="Etiquetas separadas por coma" />
    `;
  } else if (provider === "tiktok") {
    let creatorInfo = null;
    try {
      const ciRes = await fetch("/api/tiktok/creator-info");
      const ciData = await ciRes.json();
      if (ciRes.ok && ciData.ok) creatorInfo = ciData;
    } catch (_) {}
    if (state.shareSelectedProvider !== "tiktok") return;
    fieldsEl.innerHTML = _renderTikTokFormHTML(ctx, defDesc, isLongTT, creatorInfo);
    _syncTikTokCommercialPolicyUI();
  } else if (provider === "instagram") {
    fieldsEl.innerHTML = `
      <textarea id="pubDesc" rows="3" maxlength="2200" placeholder="Caption para Instagram Reels...">${escapeHtml(defDesc + " #reels #gaming")}</textarea>
      <div class="flex items-center gap-4 text-xs">
        <label><input id="pubShareFeed" type="checkbox" checked /> Compartir también en Feed</label>
        <label class="flex items-center gap-1">Portada (seg): <input id="pubCoverTs" type="number" value="1" min="0" class="w-16" /></label>
      </div>
    `;
  } else if (provider === "facebook") {
    fieldsEl.innerHTML = `
      <input id="pubTitle" type="text" value="${escapeHtml(ctx.title)}" placeholder="Título del Reel / Video de Página" />
      <textarea id="pubDesc" rows="2" placeholder="Descripción...">${escapeHtml(defDesc)}</textarea>
      <select id="pubPrivacy"><option value="EVERYONE">Público en Página</option><option value="SELF">Solo yo</option></select>
    `;
  } else if (provider === "twitch") {
    fieldsEl.innerHTML = `
      <input id="pubTitle" type="text" maxlength="140" value="${escapeHtml(ctx.title)}" placeholder="Título del Highlight / Clip" />
      <div class="grid grid-cols-2 gap-2">
        <input id="pubGame" type="text" value="${escapeHtml(ctx.game)}" placeholder="Categoría / Juego" />
        <input id="pubTags" type="text" value="Español, Gaming" placeholder="Etiquetas" />
      </div>
    `;
  } else {
    fieldsEl.innerHTML = `
      <textarea id="pubDesc" rows="3" maxlength="280" placeholder="Texto del post en X (máx 280 chars)...">${escapeHtml(ctx.title + " 🎮 " + defDesc).slice(0, 275)}</textarea>
      <select id="pubReply"><option value="everyone">Cualquiera puede responder</option><option value="following">Seguidos</option></select>
    `;
  }
}

async function publicarEnRedSeleccionada() {
  const provider = state.shareSelectedProvider;
  if (!provider) return;
  const ctx = _getShareMediaContext();

  const fieldsEl = document.getElementById("shareFormDynamicFields");
  const qPub = (id) => (fieldsEl ? fieldsEl.querySelector(`#${id}`) : null);

  if (provider === "tiktok") {
    const ttPrivacy = (qPub("pubPrivacy")?.value || "").trim();
    const ttComm = Boolean(qPub("pubTtCommercialToggle")?.checked);
    const ttBrandOrg = Boolean(qPub("pubTtYourBrand")?.checked);
    const ttBrandCont = Boolean(qPub("pubTtBrandedContent")?.checked);
    const ttMusicOk = Boolean(qPub("pubTtMusicConfirm")?.checked);

    if (!ttPrivacy) {
      _showStatusBox("sharePublishStatus", "Debes seleccionar manualmente la configuración de privacidad en TikTok.", true);
      return;
    }
    if (ttComm && !(ttBrandOrg || ttBrandCont)) {
      _showStatusBox("sharePublishStatus", "Al divulgar contenido comercial, marca 'Tu propia marca' o 'Contenido patrocinado'.", true);
      return;
    }
    if (ttComm && ttBrandCont && ttPrivacy === "SELF_ONLY") {
      _showStatusBox("sharePublishStatus", "El contenido patrocinado (Branded Content) no puede publicarse como 'Solo yo'.", true);
      return;
    }
    if (!ttMusicOk) {
      _showStatusBox("sharePublishStatus", "Debes aceptar la Confirmación de Uso de Música de TikTok antes de publicar.", true);
      return;
    }
  }

  let mediaPath = ctx.exported_path;
  const btn = document.getElementById("btnPublishNetwork");
  btn.disabled = true;

  if (!mediaPath) {
    _showStatusBox("sharePublishStatus", "Renderizando video antes de publicar...");
    const resolution = document.getElementById("shareDlResolution").value;
    const fps = Number(document.getElementById("shareDlFps").value) || 30;
    const r = state.appMode === "recap"
      ? await exportarResumen169({ resolution, fps })
      : await generarClipActual({ resolution, fps });
    if (!r || !r.ok || !r.path) {
      btn.disabled = false;
      _showStatusBox("sharePublishStatus", r?.error || "No se pudo generar el MP4 para publicar.", true);
      return;
    }
    mediaPath = r.path;
  }

  const isTT = provider === "tiktok";
  const ttCommOn = isTT && Boolean(qPub("pubTtCommercialToggle")?.checked);
  const payload = {
    title: qPub("pubTitle")?.value || ctx.title,
    description: qPub("pubDesc")?.value || "",
    privacy: qPub("pubPrivacy")?.value || (isTT ? "" : "public"),
    category_id: qPub("pubCategory")?.value || "20",
    made_for_kids: qPub("pubMadeForKids")?.value === "true",
    tags: qPub("pubTags")?.value || "",
    allow_comment: isTT ? Boolean(qPub("pubAllowComment")?.checked) : (qPub("pubAllowComment")?.checked ?? true),
    allow_duet: isTT ? Boolean(qPub("pubAllowDuet")?.checked) : (qPub("pubAllowDuet")?.checked ?? true),
    allow_stitch: isTT ? Boolean(qPub("pubAllowStitch")?.checked) : (qPub("pubAllowStitch")?.checked ?? true),
    commercial_disclosure: ttCommOn,
    brand_organic_toggle: ttCommOn && Boolean(qPub("pubTtYourBrand")?.checked),
    brand_content_toggle: ttCommOn && Boolean(qPub("pubTtBrandedContent")?.checked),
    music_usage_confirmed: isTT ? Boolean(qPub("pubTtMusicConfirm")?.checked) : undefined,
    share_to_feed: qPub("pubShareFeed")?.checked ?? true,
    cover_sec: Number(qPub("pubCoverTs")?.value || 1),
    game: qPub("pubGame")?.value || ctx.game,
    reply_settings: qPub("pubReply")?.value || "everyone",
  };

  const res = await fetch("/api/share/publish", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      provider,
      media_path: mediaPath,
      duration_sec: ctx.duration_sec,
      aspect_mode: ctx.mode,
      payload,
    }),
  });
  const data = await res.json();
  btn.disabled = false;
  if (!data.ok) {
    _showStatusBox("sharePublishStatus", data.error || "Error al publicar.", true);
    return;
  }
  const isLive = Boolean(data.published_live);
  const urlHint = data.public_url ? ` · Enlace: ${data.public_url}` : "";
  _showStatusBox("sharePublishStatus", `${data.message}${urlHint}`, !isLive);
}
