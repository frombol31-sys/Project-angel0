// Пиктограммы снаряжения: простые линейные рисунки, цвет берут из currentColor
const S = (body) => `<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
export const ICONS = {
  chalk: S('<path d="M13 19h22l3 21a3 3 0 0 1-3 3H13a3 3 0 0 1-3-3z"/><path d="M15 19c0-5 18-5 18 0"/><path d="M24 12v-4M19 13l-2-3M29 13l2-3"/><path d="M16 30h16" stroke-dasharray="2 4"/>'),
  glove: S('<path d="M15 42V21a3 3 0 0 1 6 0v6-11a3 3 0 0 1 6 0v11-9a3 3 0 0 1 6 0v11l2-4a3 3 0 0 1 5 3l-5 12c-2 4-5 6-9 6h-5c-4 0-6-2-6-6"/><path d="M15 36h18"/>'),
  glove2: S('<path d="M15 42V21a3 3 0 0 1 6 0v6-11a3 3 0 0 1 6 0v11-9a3 3 0 0 1 6 0v11l2-4a3 3 0 0 1 5 3l-5 12c-2 4-5 6-9 6h-5c-4 0-6-2-6-6"/><path d="M19 24h4M25 22h4M31 24h2M15 36h18M15 39h18"/>'),
  hook: S('<path d="M20 7h9a8 8 0 0 1 8 8v18a8 8 0 0 1-8 8h-7a8 8 0 0 1-8-8V15"/><path d="M14 15l8 6"/><path d="M22 21V13"/><path d="M33 41l4 4"/>'),
  shoe: S('<path d="M5 34c0-7 2-15 4-19h9l4 8 13 4c5 1 8 3 8 7v3H5z"/><path d="M5 37h38M22 23l-3 4M26 24l-2 4M30 25l-1 4"/>'),
  coat: S('<path d="M18 7h12l2 5 8 7-3 7-4-3v20H15V23l-4 3-3-7 8-7z"/><path d="M18 7c0 5 12 5 12 0M24 14v29M20 32h-2M30 32h-2"/>'),
  pads: S('<rect x="12" y="8" width="24" height="32" rx="10"/><path d="M12 20h24M12 28h24"/><path d="M8 14v20M40 14v20"/>'),
  boot: S('<path d="M15 6h12v20l11 6c3 1 5 3 5 6v3H15z"/><path d="M15 36h28M15 13h12M15 19h12"/><path d="M33 10l-4 7h4l-4 7" stroke-width="2"/>'),
  suit: S('<path d="M24 5l15 6v11c0 10-6 17-15 21-9-4-15-11-15-21V11z"/><path d="M26 13l-6 11h6l-4 11 9-14h-6l3-8z"/>'),
  helmet: S('<path d="M8 32a16 16 0 0 1 32 0"/><path d="M5 32h38v4H5z"/><path d="M24 16v-3M20 17l2 15M28 17l-2 15"/>'),
  cam: S('<rect x="7" y="14" width="34" height="22" rx="3"/><circle cx="26" cy="25" r="7"/><circle cx="26" cy="25" r="2.5"/><path d="M11 18h5M36 10h-6"/>'),
  cam360: S('<circle cx="24" cy="24" r="9"/><circle cx="24" cy="24" r="3"/><ellipse cx="24" cy="24" rx="20" ry="7"/><path d="M40 21l3 3-4 2"/>'),
  can: S('<path d="M16 9h16l-1 4v26l1 4H16l1-4V13z"/><path d="M17 13h14M17 39h14"/><path d="M26 19l-4 7h5l-4 7" stroke-width="2"/>'),
  med: S('<rect x="7" y="13" width="34" height="26" rx="3"/><path d="M18 13V9h12v4"/><path d="M24 20v12M18 26h12"/>'),
};
