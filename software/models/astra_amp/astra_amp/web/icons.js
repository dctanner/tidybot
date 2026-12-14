const paths = {
  map: 'M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16m6-14v16',
  monitor: 'M3 5h18v12H3zM8 21h8m-4-4v4M6 11h2l2-3 3 6 2-3h3',
  camera: 'M2 7h13v12H2zM15 11l7-4v12l-7-4',
  graph: 'M3 18l6-7 4 4 8-10M3 4v16h18',
  history: 'M3 12a9 9 0 1 0 2.4-6.1L3 8m0-5v5h5m4-1v5l3 2',
  guide: 'M12 6C9 4 5 4 2 5v14c3-1 7-1 10 1 3-2 7-2 10-1V5c-3-1-7-1-10 1v14',
  gauge: 'M3 18v-5a9 9 0 0 1 18 0v5H3zm9-3 5-7M6 13h1m10 0h1',
  calibrate: 'M3 8V3h5m8 0h5v5m0 8v5h-5M8 21H3v-5M12 7v10m-5-5h10',
  cube: 'M12 2 3 7v10l9 5 9-5V7zM3 7l9 5 9-5m-9 5v10',
  usb: 'M12 21V3l-3 3m3-3 3 3M12 17l-6-5V9m6 5 6-5V6m-13 3h2m10-3h2M11 21h2',
  pi: 'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3m0 14v3m-6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
  sparkle: 'M11 3C10 10 9 11 2 12c7 1 8 2 9 9 1-7 2-8 9-9-7-1-8-2-9-9ZM19 2v6m-3-3h6',
  lock: 'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3',
  info: 'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18ZM12 11v5m0-9v.5',
  chevron: 'm6 9 6 6 6-6',
  right: 'm9 6 6 6-6 6',
  arrow: 'M5 12h14m-6-6 6 6-6 6',
  expand: 'M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5',
  reset: 'M3 12a9 9 0 1 1 3 6m-3 1v-6h6',
  layers: 'm2 7 10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
  grid: 'M4 4h16v16H4zM4 12h16M12 4v16',
  play: 'M6 4l13 8-13 8z',
  pause: 'M8 5v14m8-14v14',
  back: 'M5 5v14m14-14L9 12l10 7z',
  next: 'M19 5v14M5 5l10 7-10 7z',
  check: 'm5 12 5 5L20 7',
  close: 'm6 6 12 12M18 6 6 18',
  menu: 'M3 6h18M3 12h18M3 18h18',
  filter: 'M3 6h6m4 0h8M3 12h12m4 0h2M3 18h3m4 0h11M9 4v4m6 2v4m-7 2v4',
  download: 'M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4',
  copy: 'M9 9h11v12H9zM15 6V3H4v12h2',
  clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18Zm0 4v5l4 2',
  code: 'M8 6l-6 6 6 6m8 0 6-6-6-6m-3-3-2 18',
  search: 'M10 3a7 7 0 1 0 0 14 7 7 0 1 0 0-14ZM15 15l6 6',
  warning: 'M12 3 2 21h20zM12 9v5m0 3v.25',
  dot: 'M12 4a8 8 0 1 0 0 16 8 8 0 1 0 0-16ZM12 10v4m-2-2h4',
  live: 'M9 8a6 6 0 0 0 0 8m6-8a6 6 0 0 1 0 8M6 4a10 10 0 0 0 0 16M18 4a10 10 0 0 1 0 16M12 12h.1',
  folder: 'M3 5h7l2 3h9v12H3z',
  eye: 'M2 12q10-16 20 0-10 16-20 0ZM12 9a3 3 0 1 0 0 6 3 3 0 1 0 0-6Z',
};
export const icon = (name, size = 18) =>
  `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="${name === 'play' ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="${name === 'pause' ? 3.5 : 1.7}" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name] || paths.dot}"/></svg>`;
export const button = (id, label, kind, cls = 'icon') =>
  `<button id="${id}" title="${label}" aria-label="${label}" class="${cls}">${icon(kind)}</button>`;
export const esc = (x) =>
  String(x ?? '').replace(
    /[<>&"']/g,
    (m) => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', '"': '&quot;', "'": '&#39;' })[m],
  );
export const $ = (id) => document.getElementById(id);
