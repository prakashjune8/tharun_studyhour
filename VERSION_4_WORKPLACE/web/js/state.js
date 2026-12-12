/**
 * ScholasticPulse V4 — Central Reactive Application State
 */

export const state = {
  view: "timetable",
  examSubtab: "ledger",
  heroCollapsed: false,
  zenMode: false,

  // Data from Python backend
  appVersion: "4.0.0",
  dataDir: "",
  routine: null,
  diary: { diary_entries: [] },
  selectedDate: "",
  schedule: { evening: [], morning: [] },
  audit: null,
  errorBank: { errors: [] },
  portions: {},
  themes: [],
  audioQuotes: [],
  examDashboard: null,
  diagnostics: null,

  // Active schedule controls
  level: 1,
  selectedLanguage: "English (Language)",
  examMode: false,
  examSubject: "Mathematics",
  startTime: "19:00",
  themeIndex: 0,

  // Active Focus Timer state (persists across view switches!)
  timer: {
    slotTitle: "Core Maths Sprint 1",
    subject: "Mathematics",
    totalSeconds: 25 * 60,
    remainingSeconds: 25 * 60,
    running: false,
    intervalId: null,
    extensionsMins: 0,
  },

  undoDepth: 0,
  redoDepth: 0,
  autoSync: null,
};

export function getActiveTheme() {
  if (!state.themes.length) {
    return {
      id: "naruto_sage",
      name: "Naruto Sage Mode",
      character: "Naruto Uzumaki",
      title: "SAGE OF SIX PATHS — FOCUS SCROLL",
      jutsu: "Sage Art: Rasenshuriken of Precision",
      rank: "S-RANK MASTER",
      quote: "Finish every step cleanly.",
      portrait: "naruto/naruto_sage.jpg",
      accent: "#f97316",
      accent2: "#facc15",
      bg: "#0b1120",
      surface: "#111a2e",
      surface2: "#18243f",
    };
  }
  return state.themes[state.themeIndex % state.themes.length];
}

export function applyThemeTokens() {
  const t = getActiveTheme();
  const r = document.documentElement.style;
  r.setProperty("--accent", t.accent);
  r.setProperty("--accent-2", t.accent2);
  r.setProperty("--bg", t.bg);
  r.setProperty("--surface", t.surface);
  r.setProperty("--surface-2", t.surface2);
}
