import { Viewer } from './viewer.js';
import { icon, $, button, esc } from './icons.js';
import { setup, calibrate } from './setup.js';
import { playroom } from './playroom.js';
const modes = {
  sim: ['cube', 'Simulation'],
  usb: ['usb', 'Local USB'],
  pi: ['pi', 'Raspberry Pi'],
};
const pages = {
  monitor: ['monitor', 'Robot monitor'],
  map: ['map', 'Playroom map'],
  cameras: ['camera', 'Cameras'],
  telemetry: ['graph', 'Telemetry'],
  history: ['history', 'Run history'],
  setup: ['guide', 'Setup guide'],
  calibration: ['calibrate', 'Calibration'],
};
const names = ['Shoulder', 'Elbow', 'Wrist flex', 'Wrist roll', 'Gripper'],
  colors = ['#50dcba', '#76a9ff', '#b194f9', '#e8b45b', '#ee829c'];
const parts = location.hash.slice(1).split('/');
let mode = Object.hasOwn(modes, parts[0]) ? parts[0] : 'sim',
  page = Object.hasOwn(pages, parts[1]) ? parts[1] : 'monitor';
let index,
  run,
  record,
  viewer,
  vals,
  time = 0,
  duration = 0,
  playing = false,
  speed = 1,
  previous = 0,
  epoch = 0,
  feed = null,
  following = false,
  probeTimer,
  meshId,
  mesh,
  sceneId = '',
  currentFrame = '',
  events = [],
  samples = [],
  lastSeq = -1,
  metric = 'angle',
  hide = new Set(),
  hoverTime = null,
  clock = 0;
const fmt = (n, d = 1) => (Number.isFinite(n) ? n.toFixed(d) : '—'),
  rad = (n) => (n * 180) / Math.PI;
const stamp = (v) =>
  !Number.isFinite(v)
    ? '—'
    : `${String(Math.floor(v / 60)).padStart(2, '0')}:${Math.floor(v % 60)
        .toString()
        .padStart(2, '0')}.${Math.floor(v * 10) % 10}`;
const date = (t) =>
  new Date(t * 1000).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
const pill = (text, kind = '') => `<span class="pill ${kind}">${esc(text)}</span>`;
const status = (s, kind) => `<i class="dot ${kind}"></i>${esc(s)}`;
const metricBox = (name, value) =>
  `<div class="panel metric"><small>${name}</small><b>${esc(value)}</b></div>`;
const table = (headers, rows) =>
  `<div class="scroll"><table class="data"><thead><tr>${headers.map((x) => `<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
const info = (items) =>
  `<dl class="summary">${items.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v ?? '—')}</dd>`).join('')}</dl>`;
const empty = (text, i = 'info') => `<div class="empty">${icon(i, 26)}${esc(text)}</div>`;
const when = (id, fn) => {
  if ($(id)) $(id).onclick = fn;
};
const isReplay = () => mode === 'sim' && !following && !!record;
const latest = () =>
  index.runs.find((r) => r.success && r.geometry === 'full' && r.model === index.model) ||
  index.runs.find((r) => r.success) ||
  index.runs[0];
const frameAt = (t) => Math.min(record.trace.count - 1, Math.max(0, Math.round(t / 0.02)));
const rowAt = (t) => {
  const n = record.trace.stride,
    i = n * frameAt(t);
  return vals.subarray(i, i + n);
};
const exposure = () => record?.views?.filter((v) => v.time <= time + 0.001).at(-1);
function toast(text) {
  $('toast').textContent = text;
  $('toast').hidden = false;
  clearTimeout(clock);
  clock = setTimeout(() => ($('toast').hidden = true), 2700);
}
function modal(title, html) {
  $('drawer').querySelector('h2').textContent = title;
  $('content').innerHTML = html;
  $('drawer').showModal();
  $('drawer').scrollTop = 0;
}
function notice(text) {
  $('banner').hidden = !text;
  $('banner').innerHTML = text ? icon('warning', 16) + esc(text) : '';
}
async function get(path, binary = false) {
  const r = await (window.studioRequest ?? fetch)(path, {
    cache: 'no-store',
    signal: AbortSignal.timeout(path.startsWith('/api/state/') ? 1600 : 15000),
  });
  if (!r.ok) throw Error('Unable to load this data. Check the run and server.');
  return binary ? r.arrayBuffer() : r.json();
}
function updateHash() {
  if (window.studioRequest) return;
  history.replaceState(null, '', `#${mode}/${page}${isReplay() ? '/' + run.key : ''}`);
}
function nav() {
  $('environments').innerHTML = Object.entries(modes)
    .map(
      ([key, [i, text]]) =>
        `<button class="${mode === key ? 'active' : ''}" data-mode="${key}" aria-pressed="${key === mode}">${icon(i)}${text}</button>`,
    )
    .join('');
  $('nav').innerHTML = Object.entries(pages)
    .map(
      ([key, [i, title]]) =>
        `${key === 'monitor' ? '<div class="nav-title">Workspace</div>' : key === 'setup' ? '<div class="nav-title">Commissioning</div>' : ''}<button data-page="${key}" class="${key === page ? 'active' : ''}">${icon(i)}${title === 'Robot monitor' ? 'Monitor' : title}</button>`,
    )
    .join('');
  $('title').textContent = pages[page][1];
  $('modelName').textContent = index.model.replace(/gpt-([\d.]+)-astra/, 'Astra $1');
}
function connection() {
  const replay = isReplay(),
    state = feed?.state;
  const c = replay
    ? ['Replay loaded', 'green']
    : state === 'live'
      ? ['Receiving data', 'green']
      : state === 'stale'
        ? ['Stale feed', 'gold']
        : state === 'invalid'
          ? ['Invalid feed', 'gold']
          : state === 'unconfigured'
            ? ['Not configured', 'dim']
            : mode === 'sim' && !following
              ? ['Local simulator', 'green']
              : ['No live feed', 'dim'];
  $('connection').innerHTML = page === 'map' ? status('Simulation map', 'green') : status(...c);
  $('badge').innerHTML = ['monitor', 'cameras', 'telemetry'].includes(page)
    ? replay
      ? pill('Replay')
      : state === 'live'
        ? pill('Live', 'green')
        : pill(mode === 'sim' && !following ? 'Preview' : 'Offline', 'dim')
    : '';
}
function setPage(id) {
  if (!Object.hasOwn(pages, id)) return;
  page = id;
  document.body.classList.remove('nav-open');
  window.scrollTo(0, 0);
  nav();
  connection();
  updateHash();
  $('monitor').hidden = page !== 'monitor';
  if (page !== 'monitor') {
    $('plot').replaceChildren();
    $('cams').replaceChildren();
    $('playback').replaceChildren();
  }
  $('detail').hidden = page === 'monitor';
  $('detail').innerHTML = '';
  const replay = isReplay();
  $('actions').innerHTML = '';
  if (['monitor', 'telemetry', 'cameras'].includes(page)) {
    if (mode === 'sim') {
      $('actions').innerHTML =
        `<button id="runpick" class="btn">${icon('folder', 16)}<span>${esc(replay ? run.name : 'Select a run')}</span>${icon('chevron', 14)}</button><button class="btn ${following ? 'active' : ''}" id="follow">${icon('live', 16)}${following ? 'Exit live' : 'Watch live'}</button>`;
      when('runpick', () => showRuns(true));
      when('follow', () => switchMode('sim', !following));
    } else {
      $('actions').innerHTML =
        `<button class="btn" data-page="setup">${icon('guide', 16)}Connect devices</button><button class="btn" id="details">${icon('info', 15)}Status</button>`;
      when('details', () => modal('Connection details', devices()));
    }
  }
  if (page === 'monitor') {
    $('geometry').textContent = replay
      ? `${run.profile === 'mobile' ? 'Mobile' : 'Fixed'} · ${run.geometry === 'full' ? 'Full CAD' : run.geometry === 'cad' ? 'CAD arm' : 'Proxy'}`
      : modes[mode][1];
    cameraPanel($('cams'));
    player();
    plot($('plot'));
    eventPanel();
    viewer?.invalidate();
  } else if (page === 'history') {
    pause();
    $('actions').innerHTML =
      `<button class="btn" id="refresh">${icon('reset', 16)}Refresh</button>`;
    when('refresh', async () => {
      index = await get('/api/index');
      showRuns();
    });
    showRuns();
  } else if (page === 'cameras') {
    $('detail').innerHTML =
      '<div class="stack"><div class="layout camera-grid" id="widecams"></div><div id="exposures" class="panel pad"></div></div>';
    cameraPanel($('widecams'));
    exposures();
  } else if (page === 'telemetry') {
    $('detail').innerHTML =
      '<div class="stack"><div class="metrics" id="metrics"></div><article class="panel plot long-chart" id="widechart"></article><article class="panel" id="joints"></article><div class="panel pad" id="diagnostics"></div></div>';
    plot($('widechart'));
    diagnostics();
  } else {
    pause();
    if (page === 'map') playroom(mode);
    else if (page === 'setup') setup(mode, index.piPort, toast);
    else calibrate(mode, toast, index, () => feed);
  }
  currentFrame = '';
  update();
}
function devices() {
  const h = feed?.host;
  const msg =
    mode === 'pi'
      ? window.studioRequest && !index.piPort
        ? 'Read-only status from the Physical robot SSH tunnel. Start the service and tunnel in Setup guide.'
        : `The desktop reads only a loopback SSH tunnel${index.piPort ? ' on port ' + index.piPort : ''}. Start the relay on the Pi and forward the port.`
      : 'Only the explicit terminal watcher can open a camera or read the servo bus. USB names do not prove device identity.';
  return (
    `<p class="explain">${msg}</p>` +
    (h
      ? ['uvc', 'orbbec', 'adapters']
          .map(
            (k, i) =>
              `<div class="device-item"><strong>${['UVC devices', 'Orbbec devices', 'Serial adapters'][i]}</strong>${Array.isArray(h[k]) && h[k].length ? h[k].map((v) => `<code>${esc(v)}</code>`).join('') : '<small>Not detected</small>'}</div>`,
          )
          .join('') +
        info([
          ['Host load', fmt(h.load, 2)],
          ['Thermal zone', h.temperature == null ? 'Unavailable' : `${fmt(h.temperature)} °C`],
        ])
      : empty('No host telemetry. Check the setup guide.', 'usb'))
  );
}
function diagnostics() {
  if (!$('diagnostics')) return;
  $('diagnostics').innerHTML = isReplay()
    ? `<h2>Episode diagnostics</h2>${info([
        ['Run', run.name],
        ['Model', run.model],
        ['Transport', run.transport],
        ['Outcome', run.reason],
        ['Peak lift', fmt(run.peak_rise_m * 1000) + ' mm'],
        ['Verified hold', fmt(run.hold_s, 2) + ' s'],
        ['Proposals rejected', run.rejected],
        ['Missed ticks', run.missed],
        ['Peak loop lag', fmt(run.max_lag_s * 1000, 2) + ' ms'],
        ['Calibration', record.calibration],
        [
          'Physics replay',
          record.trace.verified ? 'Verified to 1 µrad' : 'Mismatch — recorded arm only',
        ],
      ])}<button class="btn" id="inspectlog">${icon('code', 16)}Inspect program log</button>`
    : mode === 'sim'
      ? '<h2>Simulation stream</h2><p>Use <code>--publish</code> on a simulator run to follow the robot here.</p>'
      : devices();
  when('inspectlog', () => eventLog());
}
function showRuns(dialog = false) {
  const html = `<div class="filters"><input id="search" type="search" placeholder="Filter runs, models or scenarios…" aria-label="Filter runs"><select id="verdict" aria-label="Outcome"><option value="all">All outcomes</option><option value="pass">Successful</option><option value="stop">Not completed</option></select><select id="profile" aria-label="Arm profile"><option value="all">All profiles</option><option value="fixed">Fixed</option><option value="mobile">Mobile</option></select></div><div id="runlist"></div>`;
  if (dialog) modal('Open simulation run', html);
  else $('detail').innerHTML = `<div class="panel">${html}</div>`;
  function filter() {
    const term = $('search').value.toLowerCase(),
      test = $('verdict').value,
      prof = $('profile').value;
    const list = index.runs.filter(
      (r) =>
        (prof === 'all' || r.profile === prof) &&
        (test === 'all' || r.success === (test === 'pass')) &&
        [r.name, r.model, r.scenario, r.reason].join(' ').toLowerCase().includes(term),
    );
    $('runlist').innerHTML = list.length
      ? table(
          ['Run / time', 'Scenario', 'Model', 'Result', ''],
          list.map(
            (r) =>
              `<tr class="pick ${r.key === run?.key ? 'selection' : ''}"><td><button class="openrun" data-run="${r.key}">${esc(r.name)}</button><small>${date(r.date)}</small></td><td>${esc(r.scenario)}<small>${esc(r.profile)} · ${esc(r.geometry)}</small></td><td>${esc(r.model)}<small>${fmt(r.elapsed_s)} s</small></td><td>${r.success ? pill('Passed', 'green') : pill('Not completed', 'gold')}<small>${esc((r.reason || '').split(':')[0])}</small></td><td>${icon('right', 15)}</td></tr>`,
          ),
        )
      : empty('No matching simulations.', 'search');
    $('runlist')
      .querySelectorAll('tr.pick')
      .forEach(
        (tr) =>
          (tr.onclick = () => {
            const id = tr.querySelector('button').dataset.run;
            $('drawer').close();
            page = 'monitor';
            openRun(id);
          }),
      );
  }
  ['search', 'verdict', 'profile'].forEach((id) => ($(id).oninput = filter));
  filter();
}
function makeEvents() {
  events = record.calls.map((c, i) => {
    const t = record.views.find((v) => Number(v.seq) === c.seq)?.time || 0;
    const rejected = c.result?.rejected;
    const steps = c.steps || [],
      last = steps.at(-1);
    let name = c.tool.replaceAll('_', ' ');
    if (rejected) name = 'Plan rejected · ' + rejected.split(':')[0].replaceAll('_', ' ');
    else if (c.tool === 'run_program')
      name =
        last?.[0] === 'base'
          ? `Drive ${fmt(last[1] * 1000, 0)} mm`
          : steps.some((s) => s[0] === 'jaw')
            ? steps.find((s) => s[0] === 'jaw')[1] < 0.03
              ? 'Grasp and lift'
              : 'Release and retract'
            : `Arm segment · ${steps.length} waypoint${steps.length === 1 ? '' : 's'}`;
    else name = name.charAt(0).toUpperCase() + name.slice(1);
    return {
      time: Math.min(duration, t + (c.latency || 0)),
      name,
      call: c,
      color: rejected ? 'gold' : 'dim',
    };
  });
  for (const event of record.events)
    events.push({
      ...event,
      name:
        { lift: 'Lift detected', drop: 'Drop detected', released: 'Object released' }[event.name] ||
        event.name,
      color: event.name === 'drop' ? 'bad' : 'green',
    });
  events.push(
    { time: 0, name: 'Simulation started', color: 'green' },
    {
      time: duration,
      name: run.success ? 'Trial verified' : run.reason,
      color: run.success ? 'green' : 'gold',
    },
  );
  events.sort((a, b) => a.time - b.time);
}
function listEvent(e) {
  return `<button class="event-row ${e === events.filter((v) => v.time <= time).at(-1) ? 'selected' : ''}" data-event="${events.indexOf(e)}"><time>${stamp(e.time)}</time><i class="dot ${e.color}"></i><span class="event-label">${esc(e.name)}</span>${icon('right', 14)}</button>`;
}
function eventLog() {
  modal('Episode events', events.map(listEvent).join(''));
}
function inspectEvent(e) {
  pause();
  seek(e.time);
  const c = e.call;
  if (!c) {
    modal(
      e.name,
      info([
        ['Time', stamp(e.time)],
        ['Source', 'Simulator / independent evaluator'],
        ['Run', run.name],
      ]),
    );
    return;
  }
  modal(
    `Turn ${c.turn} · ${e.name}`,
    info([
      ['Time', stamp(e.time)],
      ['Tool', c.tool],
      ['Response', fmt(c.latency, 2) + ' s'],
      ['Snapshot', c.seq],
    ]) +
      `<h3>${c.args.source ? 'Proposed Python' : 'Tool arguments'}</h3><div class="codeblock"><pre>${esc(c.args.source || JSON.stringify(c.args, null, 2))}</pre></div><h3>Host result</h3><div class="codeblock"><pre>${esc(JSON.stringify(c.result, null, 2))}</pre></div>`,
  );
}
let eventPosition;
function eventPanel() {
  eventPosition = null;
  if (isReplay()) {
    $('events').innerHTML =
      '<div class="panelhead"><h2>Event log</h2><button class="textlink" id="allevents">View all ' +
      icon('arrow', 14) +
      '</button></div><div id="eventlist" class="events-list"></div>';
    when('allevents', () => {
      pause();
      eventLog();
    });
  } else
    $('events').innerHTML =
      '<div class="panelhead"><h2>Source status</h2></div><div class="pad" id="liveStatus"></div>';
}
function hasDepth() {
  return isReplay() ? record.trace.verified : !!feed?.depth;
}
function cameraPanel(parent) {
  parent.innerHTML = ['front', 'wrist']
    .map(
      (name, i) =>
        `<article class="panel camera"><div class="panelhead"><div class="headtitle">${icon('camera', 17)}${i ? 'Wrist' : 'Front'} camera <span class="dim">${i ? 'RGB' : 'RGB-D'}</span></div><div class="row">${!i && hasDepth() ? '<button class="textlink" id="depthToggle">Depth</button>' : ''}<button class="icon" data-view="${name}" aria-label="Expand ${name} camera">${icon('expand', 16)}</button></div></div><button class="cam-view" data-view="${name}" aria-label="View ${name} image"><img alt="${name} sensor view" hidden><span class="capture" hidden></span>${empty('No frame', 'camera')}</button></article>`,
    )
    .join('');
  parent.querySelectorAll('[data-view]').forEach(
    (el) =>
      (el.onclick = () => {
        const view = el.dataset.view,
          img = parent.querySelector(`button.cam-view[data-view=${view}] img`);
        if (img.hidden) return;
        pause();
        modal(
          view === 'front' ? 'Front camera' : 'Wrist camera',
          `<img alt="Sensor capture"><div class="footnote">${esc(img.parentElement.querySelector('.capture').textContent)} · ${depthOn && view === 'front' && hasDepth() ? (isReplay() ? 'Reconstructed depth from verified physics. ' : 'Depth preview. ') + 'Near is warm; cool colors saturate at 1.5 m.' : isReplay() ? 'Recorded observation, not a continuous video' : 'Monitor preview, not for control'}</div>`,
        );
        $('content').querySelector('img').src = img.src;
      }),
  );
  when('depthToggle', () => {
    depthOn = !depthOn;
    currentFrame = '';
    update();
  });
}
let depthOn = false;
function exposures() {
  if (!$('exposures')) return;
  const data = exposure();
  $('exposures').innerHTML = isReplay()
    ? `<h2>Recorded observations</h2><p>Pick a capture to inspect both cameras at the same decision point.</p><div class="capture-list">${record.views.map((v, i) => `<button data-exposure="${i}" class="btn ${data === v ? 'active' : ''}">${stamp(v.time)}</button>`).join('')}</div><div id="measure" class="footnote"></div>`
    : `<h2>${mode === 'sim' ? 'Simulation' : 'Physical'} monitor</h2><p>Frames appear only when the selected producer publishes them. ${mode !== 'sim' ? 'Depth preview: near is warm, far is cool; saturated at 1.5 m. This view does not start acquisition.' : 'Simulation images are the most recent decision snapshots.'}</p>`;
  $('exposures')
    .querySelectorAll('[data-exposure]')
    .forEach(
      (b) =>
        (b.onclick = () => {
          pause();
          seek(record.views[+b.dataset.exposure].time);
        }),
    );
  if (data)
    $('measure').innerHTML = info([
      ['Capture time', stamp(data.time)],
      ['Age at decision', fmt(data.age * 1000) + ' ms'],
      ['Depth clusters', data.objects.length],
      [
        'Tray center',
        data.dock ? data.dock.map((x) => fmt(x * 1000)).join(', ') + ' mm' : 'Not measured',
      ],
      [
        'Odometry',
        data.odom
          ? fmt(data.odom[0] * 1000) + ' mm / ' + fmt(rad(data.odom[1])) + '°'
          : 'Not measured',
      ],
    ]);
}
function cameras() {
  const shot = isReplay() ? exposure() : null,
    key = isReplay() ? shot?.seq || 'none' : `${feed?.state}${feed?.seq}${depthOn}`;
  if (currentFrame === key) return;
  currentFrame = key;
  const parent = $(page === 'monitor' ? 'cams' : 'widecams');
  if (!parent) return;
  if (hasDepth() !== !!parent.querySelector('#depthToggle')) cameraPanel(parent);
  if ($('depthToggle')) $('depthToggle').textContent = depthOn ? 'RGB' : 'Depth';
  for (const node of parent.querySelectorAll('button.cam-view')) {
    const img = node.querySelector('img'),
      label = node.querySelector('.capture'),
      view = node.dataset.view;
    const raw = feed?.[view === 'front' && depthOn && feed?.depth ? 'depth' : view];
    const src = shot
      ? depthOn && hasDepth() && view === 'front'
        ? `/api/depth/${run.key}/${shot.seq}`
        : `/api/frame/${run.key}/${shot.seq}-${view}.png`
      : raw
        ? `data:image/${raw.startsWith('/9j') ? 'jpeg' : 'png'};base64,${raw}`
        : '';
    node.querySelector('.empty').hidden = !!src;
    label.hidden = img.hidden = !src;
    node.disabled = !src;
    delete img.dataset.version;
    if (src) {
      img.onerror = () => {
        img.hidden = label.hidden = true;
        node.querySelector('.empty').hidden = false;
        node.disabled = true;
      };
      if (shot && window.studioRequest) {
        const version = (img.dataset.version = src);
        img.removeAttribute('src');
        img.hidden = true;
        window.studioRequest(src)
          .then((url) => {
            if (img.dataset.version !== version || !img.isConnected) return;
            img.src = url;
            img.hidden = false;
          })
          .catch(() => {
            if (img.dataset.version === version) img.onerror();
          });
      } else img.src = src;
      label.textContent = shot
        ? `${depthOn && hasDepth() && view === 'front' ? 'Depth · ' : ''}${stamp(shot.time)}`
        : feed.image_time
          ? `Capture ${new Date(feed.image_time * 1000).toLocaleTimeString()}`
          : feed.state === 'preview'
            ? 'Preview'
            : `#${feed.seq}`;
    } else img.removeAttribute('src');
  }
  if (page === 'cameras') exposures();
}
function pause() {
  playing = false;
  previous = 0;
  if ($('play')) {
    $('play').innerHTML = icon('play', 15);
    $('play').title = 'Play';
    $('play').setAttribute('aria-label', 'Play');
  }
}
function seek(t) {
  time = Math.max(0, Math.min(t, duration));
  update();
}
function animate(now) {
  if (!playing) return;
  if (previous) time = Math.min(duration, time + Math.min((now - previous) / 1000, 0.15) * speed);
  previous = now;
  update();
  if (time >= duration) pause();
  else requestAnimationFrame(animate);
}
function togglePlay() {
  if (!isReplay()) return;
  if (playing) {
    pause();
    return;
  }
  if (time >= duration) time = 0;
  playing = true;
  if ($('play')) {
    $('play').innerHTML = icon('pause', 15);
    $('play').title = 'Pause';
    $('play').setAttribute('aria-label', 'Pause');
  }
  requestAnimationFrame(animate);
}
function player() {
  $('viewport').style.setProperty('--bar', isReplay() ? '72px' : '54px');
  if (!isReplay()) {
    $('playback').innerHTML = '<div class="row between" id="sourceName"></div>';
    $('playback').style.minHeight = '54px';
    return;
  }
  $('playback').style.minHeight = '';
  $('playback').innerHTML =
    `<div class="timeline"><input type="range" id="scrub" aria-label="Replay position" min="0" max="${duration}" step="0.02">${events
      .filter((e) => e.call || (e.time > 0 && e.time < duration))
      .map(
        (e) =>
          `<span class="tick ${e.color === 'gold' ? 'rejected' : ''}" style="left:${(100 * e.time) / duration}%"></span>`,
      )
      .join(
        '',
      )}</div><div class="player-line">${button('prev', 'Previous capture', 'back')}${button('play', playing ? 'Pause' : 'Play', playing ? 'pause' : 'play')}${button('next', 'Next capture', 'next')}<div class="timestamp" id="counter"></div><span class="play-label" id="phase"></span><select aria-label="Playback speed" id="speed">${[0.25, 0.5, 1, 2, 4, 8].map((x) => `<option ${x === speed ? 'selected' : ''} value="${x}">${x}×</option>`).join('')}</select></div>`;
  $('scrub').oninput = (e) => {
    pause();
    seek(+e.target.value);
  };
  $('speed').onchange = (e) => (speed = +e.target.value);
  when('play', togglePlay);
  when('prev', () => {
    pause();
    seek(record.views.filter((v) => v.time < time - 0.02).at(-1)?.time ?? 0);
  });
  when('next', () => {
    pause();
    seek(record.views.find((v) => v.time > time + 0.02)?.time ?? duration);
  });
}
function plot(parent) {
  parent.innerHTML = `<div class="panelhead"><h2>Joint telemetry</h2><select id="quantity" aria-label="Telemetry metric">${[
    ['angle', 'Position · °'],
    ['load', 'Torque · Nm'],
    ['error', 'Tracking error · °'],
  ]
    .map(([v, name]) => `<option value="${v}" ${metric === v ? 'selected' : ''}>${name}</option>`)
    .join(
      '',
    )}</select></div><div class="legend">${names.map((n, i) => `<button data-curve="${i}" class="${hide.has(i) ? 'off' : ''}"><b style="background:${colors[i]}"></b>${n}</button>`).join('')}</div><div class="chart"><canvas aria-label="Telemetry over time. Select a point to seek."></canvas></div>`;
  parent.querySelector('select').onchange = (e) => {
    metric = e.target.value;
    draw();
  };
  parent.querySelectorAll('[data-curve]').forEach(
    (b) =>
      (b.onclick = () => {
        const i = +b.dataset.curve;
        if (hide.has(i)) hide.delete(i);
        else hide.add(i);
        b.classList.toggle('off', hide.has(i));
        draw();
      }),
  );
  const canvas = parent.querySelector('canvas');
  const pointer = (e) =>
    duration * Math.min(1, Math.max(0, (e.offsetX - 38) / (canvas.clientWidth - 55)));
  canvas.onpointermove = (e) => {
    if (isReplay()) {
      hoverTime = pointer(e);
      if (e.buttons === 1) {
        pause();
        seek(hoverTime);
      } else draw();
    }
  };
  canvas.onpointerleave = () => {
    hoverTime = null;
    draw();
  };
  canvas.onclick = (e) => {
    if (isReplay()) {
      pause();
      seek(pointer(e));
    }
  };
}
const plotted = (a, i) =>
  metric === 'load' ? a[11 + i] : metric === 'error' ? rad(a[1 + i] - a[6 + i]) : rad(a[1 + i]);
function draw() {
  const canvas = $(page === 'monitor' ? 'plot' : 'widechart')?.querySelector('canvas');
  if (!canvas || !canvas.clientWidth) return;
  const scale = Math.min(2, devicePixelRatio),
    w = canvas.clientWidth,
    h = canvas.clientHeight,
    ctx = canvas.getContext('2d');
  if (canvas.width !== Math.floor(w * scale) || canvas.height !== Math.floor(h * scale)) {
    canvas.width = w * scale;
    canvas.height = h * scale;
  }
  ctx.setTransform(scale, 0, 0, scale, 0, 0);
  ctx.clearRect(0, 0, w, h);
  ctx.font = '11px monospace';
  ctx.textAlign = 'right';
  ctx.textBaseline = 'middle';
  const replay = isReplay();
  const n = replay ? record.trace.count : samples.length;
  const getRow = (i) =>
    replay ? vals.subarray(i * record.trace.stride, (i + 1) * record.trace.stride) : samples[i];
  const axes = names.map((_, i) => i).filter((i) => !hide.has(i));
  let min = 0,
    max = 0,
    found = false;
  for (let j = 0; j < n; j++) {
    const row = getRow(j);
    for (const i of axes) {
      const v = plotted(row, i);
      if (!Number.isFinite(v)) continue;
      min = Math.min(min, v);
      max = Math.max(max, v);
      found = true;
    }
  }
  if (!found) {
    ctx.textAlign = 'center';
    ctx.fillStyle = '#8493a5';
    ctx.fillText(!axes.length ? 'Select a joint' : 'No samples available', w / 2, h / 2);
    return;
  }
  const step = metric === 'load' ? 0.25 : Math.max(0.5, Math.ceil((max - min) / 40) * 5);
  min = Math.floor(min / step) * step;
  max = Math.max(min + step, Math.ceil(max / step) * step);
  const length = replay ? duration : Math.max(1, samples.at(-1)[0] - samples[0][0]);
  const X = (t) => 38 + ((w - 55) * t) / length,
    Y = (v) => 10 + ((h - 45) * (max - v)) / (max - min);
  for (let i = 0; i <= 4; i++) {
    let v = min + ((max - min) * i) / 4;
    ctx.fillStyle = '#8794a6';
    ctx.fillText(+v.toFixed(metric === 'load' ? 2 : 1), 33, Y(v));
    ctx.strokeStyle = '#29323e';
    ctx.beginPath();
    ctx.moveTo(X(0), Y(v));
    ctx.lineTo(X(length), Y(v));
    ctx.stroke();
  }
  const splits = w > 470 ? 6 : 4;
  for (let i = 0; i <= splits; i++) {
    const t = (i * length) / splits;
    ctx.fillStyle = '#8794a6';
    ctx.textAlign = 'center';
    ctx.fillText(`${+t.toFixed(1)}s`, X(t), h - 17);
  }
  for (const i of axes) {
    ctx.strokeStyle = colors[i];
    ctx.lineWidth = 1.7;
    ctx.beginPath();
    for (let j = 0; j < n; j++) {
      const row = getRow(j),
        v = plotted(row, i);
      if (Number.isFinite(v)) ctx.lineTo(X(row[0] - getRow(0)[0]), Y(v));
    }
    ctx.stroke();
  }
  if (!replay) return;
  const cursor = hoverTime ?? time,
    x = X(cursor);
  ctx.strokeStyle = '#a1acba';
  ctx.lineWidth = 1;
  ctx.setLineDash([3, 3]);
  ctx.beginPath();
  ctx.moveTo(x, 5);
  ctx.lineTo(x, h - 31);
  ctx.stroke();
  ctx.setLineDash([]);
  for (const i of axes) {
    ctx.fillStyle = colors[i];
    ctx.beginPath();
    ctx.arc(x, Y(plotted(rowAt(cursor), i)), 3, 0, Math.PI * 2);
    ctx.fill();
  }
  if (hoverTime !== null) {
    const left = x > w - 160 ? x - 154 : x + 9;
    ctx.fillStyle = '#0b1016eb';
    ctx.fillRect(left, 0, 145, 22 + axes.length * 17);
    ctx.textAlign = 'left';
    ctx.fillStyle = 'white';
    ctx.fillText(stamp(cursor), left + 8, 11);
    axes.forEach((i, j) => {
      ctx.fillStyle = colors[i];
      ctx.fillText(names[i], left + 8, 28 + j * 17);
      ctx.textAlign = 'right';
      ctx.fillText(fmt(plotted(rowAt(cursor), i), 2), left + 136, 28 + j * 17);
      ctx.textAlign = 'left';
    });
  }
}
function update() {
  const replay = isReplay(),
    a = replay ? rowAt(time) : samples.at(-1);
  if (page === 'monitor') {
    if (viewer && a)
      viewer.update(
        replay ? a.subarray(17) : feed?.qpos,
        a.slice(1, 6),
        !replay || record.trace.verified,
      );
    if (replay && $('scrub')) {
      $('scrub').value = time;
      $('scrub').style.setProperty('--progress', `${(100 * time) / duration}%`);
      $('counter').innerHTML = `${stamp(time)} <span>/ ${stamp(duration)}</span>`;
      const pos = events.filter((e) => e.time <= time).length;
      if (pos !== eventPosition) {
        eventPosition = pos;
        const start = Math.max(0, Math.min(events.length - 5, pos - 3));
        $('eventlist').innerHTML = events
          .slice(start, start + 5)
          .map(listEvent)
          .join('');
        $('phase').textContent = events[pos - 1]?.name || '';
      }
    } else if (!replay && $('sourceName')) {
      $('sourceName').innerHTML =
        `<span class="dim">${feed?.state === 'live' ? `Sample ${feed.seq} · ${fmt(feed.age * 1000, 0)} ms old` : 'Reference pose · not measured'}</span><button class="textlink" data-page="setup">Setup guide ${icon('right', 14)}</button>`;
      $('liveStatus').innerHTML = info([
        ['Connection', feed?.state || 'Idle'],
        ['Joint feedback', feed?.q ? 'Available' : feed?.ticks ? 'Raw ticks' : 'Unavailable'],
        ['Camera feeds', [feed?.front, feed?.wrist].filter(Boolean).length + ' / 2'],
        ['Pose', feed?.calibrated ? 'Calibrated' : feed?.q ? 'Nominal' : 'Reference'],
        ...(feed?.odom
          ? [['Odometry', `${fmt(feed.odom[0], 3)} m / ${fmt(rad(feed.odom[1]))}°`]]
          : []),
      ]);
    }
  }
  if (page === 'monitor' || page === 'cameras') cameras();
  if (page === 'monitor' || page === 'telemetry') draw();
  if (page === 'telemetry' && $('metrics')) {
    const stats = replay
      ? [
          ['Replay time', stamp(time)],
          ['Aperture', fmt(a[16]) + ' mm'],
          ['Arm rate', '50 Hz'],
          ['Proposals rejected', run.rejected],
        ]
      : [
          ['Feed', feed?.state || 'Idle'],
          ['Sample', feed?.seq ?? '—'],
          ['Age', feed?.age == null ? '—' : fmt(feed.age * 1000, 0) + ' ms'],
          ['Aperture', Number.isFinite(a?.[16]) ? fmt(a[16]) + ' mm' : '—'],
        ];
    $('metrics').innerHTML = stats.map((v) => metricBox(...v)).join('');
    $('joints').innerHTML =
      `<div class="panelhead"><h2>Arm feedback</h2><small>Joint angles in degrees</small></div>` +
      table(
        ['Joint', 'Range', 'Position', 'Target', 'Torque', 'Raw ticks'],
        names.map((name, i) => {
          const [lo, hi] = index.limits[i],
            q = a?.[1 + i];
          return `<tr><td><span class="row"><i class="dot" style="color:${colors[i]}"></i>${name}</span></td><td><div class="meter"><i style="background:${colors[i]};width:${Number.isFinite(q) ? Math.max(0, Math.min(100, (100 * (q - lo)) / (hi - lo))) : 0}%"></i></div><small>${fmt(rad(lo), 0)}° to ${fmt(rad(hi), 0)}°</small></td><td>${fmt(rad(q))}</td><td>${fmt(rad(a?.[6 + i]))}</td><td>${fmt(a?.[11 + i], 3)} Nm</td><td>${esc(feed?.ticks?.[i] ?? '—')}</td></tr>`;
        }),
      );
  }
}
async function setScene(data, id) {
  if (!viewer) return;
  try {
    const s = data.scene;
    const raw = s.meshId === meshId ? mesh : await get('/api/mesh/' + s.meshId, true);
    if (id !== epoch) return;
    mesh = raw;
    meshId = s.meshId;
    viewer.setScene(s, raw);
    if (data.home) viewer.update(data.pose, data.home);
    $('overlay').hidden = true;
  } catch {
    notice('3D data unavailable. Refresh the run or review its camera captures and telemetry.');
    $('overlay').textContent = 'Geometry unavailable';
    $('overlay').hidden = false;
  }
}
function clear() {
  epoch++;
  clearTimeout(probeTimer);
  pause();
  sceneId = '';
  feed = null;
  samples = [];
  lastSeq = -1;
  run = record = vals = null;
  time = duration = 0;
  hoverTime = null;
  events = [];
  depthOn = false;
  notice('');
  $('overlay').className = 'overlay';
  $('overlay').hidden = false;
  $('overlay').textContent = viewer
    ? 'Loading robot geometry…'
    : 'WebGL unavailable. Use Cameras or Telemetry.';
  return epoch;
}
async function openRun(key) {
  const choice = index.runs.find((r) => r.key === key) || latest();
  if (!choice) {
    switchMode('sim');
    return;
  }
  const id = clear();
  mode = 'sim';
  following = false;
  run = choice;
  setPage(page);
  try {
    const result = await get('/api/run/' + run.key);
    if (id !== epoch) return;
    record = result;
    const bytes = Uint8Array.from(atob(record.trace.values), (s) => s.charCodeAt(0));
    vals = new Float32Array(bytes.buffer);
    duration = record.trace.duration;
    const held = record.views.find(
      (v) => v.time > (record.events.find((e) => e.name === 'lift')?.time ?? 1e9),
    );
    time = held?.time ?? record.views[0]?.time ?? 0;
    makeEvents();
    await setScene(record, id);
    if (id !== epoch) return;
    if (!record.trace.verified)
      notice(
        'Replay differs from this simulator revision. Only recorded joint readings and sensor captures are shown.',
      );
    // Loading an unrelated replay must not erase a map edit or a pending export.
    if (page !== 'map') setPage(page);
  } catch (e) {
    if (id !== epoch) return;
    notice(e.message);
    $('overlay').textContent = 'Run unavailable';
    $('actions').innerHTML = '<button class="btn" data-page="history">Choose another run</button>';
  }
}
async function poll(id) {
  if (id !== epoch) return;
  const prior = feed?.state;
  try {
    const obj = await get('/api/state/' + mode);
    if (id !== epoch) return;
    feed = obj;
    if (following && obj.meta?.id && sceneId !== obj.meta.id) {
      const scene = await get('/api/live-scene');
      if (id !== epoch) return;
      if (scene.id === obj.meta.id) {
        await setScene(scene, id);
        sceneId = scene.id;
        lastSeq = -1;
        samples = [];
      }
    }
    if (id !== epoch) return;
    if (obj.state === 'live' && obj.seq !== lastSeq) {
      if (obj.seq < lastSeq) samples = [];
      lastSeq = obj.seq;
      const missing = [NaN, NaN, NaN, NaN, NaN];
      samples.push([
        obj.timestamp,
        ...(obj.q ?? missing),
        ...(obj.command ?? missing),
        ...(obj.torque ?? missing),
        obj.aperture ?? NaN,
      ]);
      if (samples.length > 300) samples.shift();
    }
  } catch {
    if (id !== epoch) return;
    feed = { state: 'offline' };
  }
  if (feed.state !== 'live' || !feed.q) {
    samples = [];
    lastSeq = -1;
  }
  connection();
  if (viewer) {
    $('overlay').hidden = !!feed.q;
    $('overlay').className = 'overlay reference';
    $('overlay').textContent = 'Reference only · no joint data';
    if (!feed.q) viewer.update([], index.home, false);
  }
  if (prior !== feed.state) {
    notice(
      feed.state === 'live'
        ? ''
        : mode === 'sim'
          ? 'No active simulation feed. Run with --publish or open a saved replay.'
          : feed.state === 'stale'
            ? 'Stream expired. Last readings have been cleared.'
            : mode === 'pi'
              ? 'Pi offline. Check the relay and SSH tunnel in Setup guide.'
              : 'No USB stream. Open Setup guide to bind devices and start the watcher.',
    );
    diagnostics();
  }
  update();
  probeTimer = setTimeout(() => poll(id), feed.state === 'live' ? 180 : 1800);
}
async function switchMode(next, follow = false) {
  if (next === 'sim' && !follow && latest()) return openRun(run?.key || latest().key);
  const id = clear();
  mode = next;
  following = follow;
  setPage(page);
  try {
    const ref = await get('/api/reference/' + (following ? 'pi' : mode));
    if (id !== epoch) return;
    await setScene(ref, id);
    if (id !== epoch) return;
    if (mode !== 'sim' || following) poll(id);
    else {
      feed = { state: 'preview', front: ref.front, wrist: ref.wrist };
      notice(
        'Static MuJoCo preview. Start a mock simulation in Setup guide to record your first replay.',
      );
      update();
    }
  } catch {
    if (id === epoch) notice('Could not load the reference model.');
  }
}
function about() {
  modal(
    'TidyBot Studio',
    `<div class="doc"><h2>Read-only robot debugger</h2><p>Studio displays simulation recordings and telemetry from explicitly enabled publishers. It has no motion, power, shell or calibration-write endpoints. Live USB and Pi previews are not timing guarantees for control.</p><p>Recorded simulation frames are synchronized to the last camera decision, not interpolated video. The 3D view uses local geometry and verified MuJoCo replay where available. The wireframe shows collision proxies.</p>${info(
      [
        ['Configured model', index.model],
        ['MuJoCo version', index.mujoco],
        ['Saved episodes', index.runs.length],
        ['Pi forward', index.piPort ?? (window.studioRequest ? 'SSH socket' : 'Not configured')],
      ],
    )}<a class="textlink" href="/LICENSE-three.txt" target="_blank">Three.js license</a></div>`,
  );
}
async function boot() {
  document.querySelectorAll('[data-icon]').forEach((el) => (el.innerHTML = icon(el.dataset.icon)));
  try {
    viewer = new Viewer($('scene'));
  } catch (e) {
    console.warn('WebGL unavailable', e);
  }
  $('viewbar').innerHTML =
    `<select id="viewmode" aria-label="View angle"><option value="perspective">Perspective</option><option value="front">Front</option><option value="side">Side</option><option value="top">Top</option></select>` +
    button('grid', 'Toggle grid', 'grid') +
    button('wire', 'Collision geometry', 'layers') +
    button('reset', 'Reset camera', 'reset') +
    button('expand', 'Fullscreen', 'expand');
  if (!viewer) $('viewbar').hidden = true;
  $('viewmode').onchange = (e) => viewer.reset(e.target.value);
  $('grid').classList.add('active');
  for (const kind of ['grid', 'wire'])
    when(kind, () => $(kind).classList.toggle('active', viewer.toggle(kind)));
  when('reset', () => {
    $('viewmode').value = 'perspective';
    viewer.reset();
  });
  when('expand', () =>
    document.fullscreenElement ? document.exitFullscreen() : $('viewport').requestFullscreen(),
  );
  when('menu', () => document.body.classList.toggle('nav-open'));
  when('close', () => $('drawer').close());
  when('about', about);
  when('privacy', about);
  $('drawer').onclick = (e) => {
    if (e.target === $('drawer')) $('drawer').close();
  };
  index = await get('/api/index');
  document.addEventListener('click', (e) => {
    if (document.body.classList.contains('nav-open') && !e.target.closest('#sidebar,#menu')) {
      document.body.classList.remove('nav-open');
      return;
    }
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.mode) switchMode(b.dataset.mode);
    if (b.dataset.page) setPage(b.dataset.page);
    if (b.dataset.event != null) inspectEvent(events[+b.dataset.event]);
  });
  window.addEventListener('resize', draw);
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') document.body.classList.remove('nav-open');
    if (
      e.code === 'Space' &&
      !$('drawer').open &&
      e.target === document.body &&
      page === 'monitor'
    ) {
      e.preventDefault();
      togglePlay();
    }
  });
  if (mode === 'sim' && latest()) openRun(parts[2]);
  else switchMode(mode);
}
boot().catch((e) => notice(e.message));
