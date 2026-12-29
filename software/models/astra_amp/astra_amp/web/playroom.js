import { $, esc, icon } from './icons.js';

async function request(path = '') {
  const res = await (window.studioRequest ?? fetch)('/api/maps' + path, { cache: 'no-store' });
  if (!res.ok) throw Error('Could not read that survey. Check its version and map ID.');
  return res.json();
}
const round = (n) => Math.round(n * 1000) / 1000;
const reasons = {
  invalid_bounds: 'Use ordered limits inside the grid, more than 0.66 m apart.',
  start_outside_bounds: 'The box must include the full turning circle at the start.',
  goal_outside_bounds: 'A goal is outside the inset. Keep 33 cm from every boundary.',
  start_not_clear: 'The starting footprint is not clear on this map.',
  unknown_or_blocked_goal: 'A goal is too close to an obstacle or unobserved space.',
  no_safe_route: 'There is no safe path inside this box. Change the goals or bounds.',
};
const colors = ['#19232d', '#385561', '#c9dbe0'];
const legend = (color, text) =>
  `<span class="row"><i class="dot" style="color:${color}"></i>${text}</span>`;
function render(canvas, map, box, goals, path, run, frame, showRaw) {
  const ctx = canvas.getContext('2d');
  const { rows, origin, cell_m: cell } = map;
  const [W, H] = [canvas.width, canvas.height];
  const scale = Math.min(W / 4.6, H / 3.7);
  const X = (x) => W / 2 + (x - 0.4) * scale,
    Y = (y) => H / 2 - y * scale;
  ctx.fillStyle = colors[0];
  ctx.fillRect(0, 0, W, H);
  const tiles = run?.observed_rows || rows;
  tiles.forEach((line, j) => {
    for (let i = 0; i < line.length; i++) {
      const v = +line[i];
      if (v === 0) continue;
      ctx.fillStyle = colors[v];
      ctx.fillRect(
        Math.round(X((i - origin - 0.5) * cell)),
        Math.round(Y((j - origin + 0.5) * cell)),
        Math.ceil(scale * cell),
        Math.ceil(scale * cell),
      );
    }
  });
  ctx.lineWidth = 1;
  ctx.strokeStyle = '#b8d5eb24';
  ctx.beginPath();
  for (let k = -14; k <= 14; k++) {
    const t = k / 4;
    ctx.moveTo(0, Y(t));
    ctx.lineTo(W, Y(t));
    ctx.moveTo(X(t), 0);
    ctx.lineTo(X(t), H);
  }
  ctx.stroke();
  ctx.font = '17px monospace';
  ctx.fillStyle = '#d5e9ff';
  ctx.textAlign = 'center';
  for (let j = -3; j <= 4; j++) ctx.fillText((j / 2).toFixed(1), X(j / 2), H - 13);
  for (let j = -3; j <= 3; j++) ctx.fillText((j / 2).toFixed(1), 27, Y(j / 2) + 5);
  ctx.fillText('+x (m)', W - 45, H - 13);
  ctx.fillText('+y (m)', 49, 24);
  const [x1, y1, x2, y2] = box;
  if (box.every(Number.isFinite) && x2 > x1 && y2 > y1) {
    const rect = (d) => [
      X(x1 + d),
      Y(y2 - d),
      scale * (x2 - x1 - 2 * d),
      scale * (y2 - y1 - 2 * d),
    ];
    ctx.fillStyle = '#060c1466';
    ctx.beginPath();
    ctx.rect(0, 0, W, H);
    ctx.rect(...rect(0));
    ctx.fill('evenodd');
    ctx.lineWidth = 3;
    ctx.strokeStyle = '#f5b862';
    ctx.strokeRect(...rect(0));
    ctx.fillStyle = '#f5b862';
    for (const x of [x1, x2]) for (const y of [y1, y2]) ctx.fillRect(X(x) - 5, Y(y) - 5, 10, 10);
    if (x2 - x1 > 2 * map.clearance_m && y2 - y1 > 2 * map.clearance_m) {
      ctx.lineWidth = 2;
      ctx.setLineDash([9, 7]);
      ctx.strokeRect(...rect(map.clearance_m));
      ctx.setLineDash([]);
    }
  }
  const track = (pts, color, dash = false) => {
    if (pts.length < 2) return;
    ctx.lineJoin = 'round';
    ctx.strokeStyle = color;
    ctx.lineWidth = dash ? 3 : 5;
    ctx.setLineDash(dash ? [10, 7] : []);
    ctx.beginPath();
    for (const [x, y] of pts) ctx.lineTo(X(x), Y(y));
    ctx.stroke();
    ctx.setLineDash([]);
  };
  if (!run) track(path, '#51efbc');
  if (run) {
    const partial = run.trace.slice(0, frame + 1);
    if (showRaw)
      track(
        partial.map((v) => v.encoders),
        '#fe9095',
        true,
      );
    track(
      partial.map((v) => v.estimate),
      '#51efbc',
    );
  }
  function pin(x, y, label, color) {
    ctx.beginPath();
    ctx.arc(X(x), Y(y), 16, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();
    ctx.fillStyle = '#122125';
    ctx.font = 'bold 18px sans-serif';
    ctx.fillText(label, X(x), Y(y) + 6);
  }
  goals.forEach(([x, y], i) => pin(x, y, i + 1, '#6cf1c8'));
  pin(0, 0, 'S', '#eff7fc');
  const [x, y, a] = run?.trace?.[frame]?.estimate || [0, 0, 0];
  ctx.translate(X(x), Y(y));
  ctx.rotate(-a);
  ctx.strokeStyle = '#7acedf';
  ctx.fillStyle = '#7acedf1e';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(0, 0, 0.28 * scale, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(0.28 * scale, 0);
  ctx.lineTo(0.19 * scale, -10);
  ctx.lineTo(0.19 * scale, 10);
  ctx.closePath();
  ctx.fillStyle = '#9ee4ff';
  ctx.fill();
  ctx.resetTransform();
  return (ev) => {
    const r = canvas.getBoundingClientRect();
    return [
      round((((ev.clientX - r.left) / r.width - 0.5) * W) / scale + 0.4),
      round(((0.5 - (ev.clientY - r.top) / r.height) * H) / scale),
    ];
  };
}

export async function playroom(mode) {
  const parent = $('detail');
  let map,
    run = null,
    box,
    goals = [],
    path = [],
    draw = false,
    frame = 0,
    click,
    drag = null,
    timer,
    ticket = 0,
    serial = 0;
  $('actions').innerHTML =
    `<button id="reloadMap" class="btn">${icon('reset', 16)}Refresh</button>`;
  $('reloadMap').onclick = () => playroom(mode);
  const root = document.createElement('div');
  parent.replaceChildren(root);
  if (mode !== 'sim') {
    root.innerHTML =
      '<article class="panel doc"><h2>Simulation only</h2><p>Physical drive is disabled. Playroom mapping and mission editing currently use simulated camera and wheel measurements.</p><button data-mode="sim" class="btn primary" style="margin-top:16px">View simulation maps</button></article>';
    return;
  }
  try {
    const catalog = await request();
    if (!root.isConnected) return;
    if (!catalog.maps.length) {
      root.innerHTML =
        '<article class="panel doc"><h2>Survey a playroom first</h2><p>In a terminal from software/models/astra_amp, run:</p><div class="codeblock"><pre>.venv/bin/tidybot-nav survey --out ../../runs/astra_amp/map-studio</pre></div><p>When the 360° scan finishes, refresh this page.</p></article>';
      return;
    }
    root.innerHTML = `<div class="map-layout"><div class="stack"><article class="panel"><div class="panelhead wrap"><div class="headtitle">${icon('map')}Depth survey <span class="pill">Simulation</span></div><select id="survey" aria-label="Survey">${catalog.maps.map((m) => `<option value="${esc(m.name)}" ${m.layout === 'studio' && m === catalog.maps.find((v) => v.layout === 'studio') ? 'selected' : ''}>${esc(m.name)}</option>`).join('')}</select></div>
 <canvas id="floorplan" width="1104" height="888" aria-label="Room map: drag a rectangle or click to add goals"></canvas>
 <div class="map-key">${legend('#51efbc', 'Route')}${legend('#f5b862', 'Boundary & inset')}${legend('#c9dbe0', 'Occupied')}${legend('#385561', 'Observed free')}${legend('#718397', 'Dark: unknown')}</div></article>
 <div class="panel pad"><div class="row between wrap"><h2>Navigation trace</h2><select id="route" aria-label="Recorded route"></select></div><div id="route-info"></div></div></div>
 <section class="panel pad"><div class="row between"><h2>Permitted area</h2><button id="resetBox" class="textlink">Reset</button></div><p>Coordinates in metres from the starting axle. The dashed inset reserves 33 cm for the whole robot and its safety margin.</p>
 <div class="fields">${['X min', 'Y min', 'X max', 'Y max'].map((n, i) => `<label class="field">${n}<input type="number" id="bound${i}" step="0.001" min="-3.5" max="3.5"></label>`).join('')}</div>
 <div class="row wrap"><button class="btn" id="drawBox">${icon('calibrate', 16)}Draw box</button><button class="btn" id="addGoal">${icon('dot', 16)}Add goals</button></div><p id="hint" class="footnote"></p>
 <div class="row between"><h3>Waypoints</h3><button id="homeGoal" class="textlink">Return to start</button></div><div id="goals"></div>
 <div id="preview" role="status" class="subtle"></div><div class="row wrap" style="margin-top:14px"><button id="exportMission" class="btn primary" disabled>${icon('download', 16)}Export mission</button><button id="clearGoals" class="textlink">Clear</button></div>
 <p class="footnote">This editor never drives the robot. Save the JSON, then run the simulation from the project directory.</p><div class="codeblock"><pre id="navCommand"></pre></div></section></div>`;
    const canvas = $('floorplan');
    const fields = [0, 1, 2, 3].map((i) => $('bound' + i));
    function show() {
      click = render(canvas, map, box, goals, path, run, frame, $('enc')?.checked);
      if (run) {
        const v = run.trace[frame];
        $('poses').textContent = v
          ? `x ${v.estimate[0].toFixed(3)} m · y ${v.estimate[1].toFixed(3)} m · yaw ${((Math.atan2(Math.sin(v.estimate[2]), Math.cos(v.estimate[2])) * 180) / Math.PI).toFixed(1)}°`
          : '';
      }
    }
    function sync() {
      fields.forEach((f, i) => (f.value = box[i]));
      $('goals').innerHTML =
        goals
          .map(
            ([x, y], i) =>
              `<div class="device-item row"><span class="num">${i + 1}</span><code>${x.toFixed(3)}, ${y.toFixed(3)}</code><button class="icon" style="margin-left:auto" data-remove="${i}" aria-label="Remove waypoint ${i + 1}">${icon('close', 14)}</button></div>`,
          )
          .join('') || '<p class="footnote">No waypoints</p>';
      show();
    }
    function payload() {
      return { schema: 1, map_id: map.id, bounds: box, goals };
    }
    function preview() {
      clearTimeout(timer);
      const id = ++ticket;
      path = [];
      $('exportMission').disabled = true;
      show();
      const note = $('preview');
      note.className = 'subtle';
      if (!box.every(Number.isFinite)) {
        note.textContent = 'Enter all four limits.';
        return;
      }
      if (!goals.length) {
        note.textContent = 'Click the map to place a goal.';
        return;
      }
      note.textContent = 'Checking footprint…';
      timer = setTimeout(async () => {
        try {
          const result = await request(
            '/' + $('survey').value + '?preview=' + encodeURIComponent(JSON.stringify(payload())),
          );
          if (!root.isConnected || id !== ticket) return;
          if (result.error) {
            note.textContent = reasons[result.error] || 'Invalid mission';
            note.className = 'callout';
            return;
          }
          path = result.points;
          let length = 0;
          path
            .slice(1)
            .forEach(([x, y], i) => (length += Math.hypot(x - path[i][0], y - path[i][1])));
          note.innerHTML = `<span class="green">Clear on survey</span> · ${length.toFixed(2)} m · live checks still required`;
          $('exportMission').disabled = false;
          show();
        } catch {
          if (root.isConnected && ticket === id) note.textContent = 'Could not check this route.';
        }
      }, 100);
    }
    function editing() {
      ++serial;
      run = null;
      $('route').value = '';
      $('route-info').innerHTML =
        '<p class="footnote">Start at S, facing +x. Refresh after launching a route to follow its position fixes, or select a completed run to replay. Edits affect only the next exported mission.</p>';
    }
    function tool(d) {
      draw = d;
      $('drawBox').classList.toggle('active', draw);
      $('addGoal').classList.toggle('active', !draw);
      $('hint').textContent = d
        ? 'Drag from one corner to the opposite corner.'
        : 'Click the map to add a destination. Up to 12 per mission.';
    }
    async function pickMap() {
      const id = ++serial;
      ++ticket;
      drag = null;
      map = null;
      canvas.style.pointerEvents = 'none';
      $('route').disabled = true;
      root.querySelector('.map-layout > section').inert = true;
      $('exportMission').disabled = true;
      const name = $('survey').value;
      const data = await request('/' + name);
      if (!root.isConnected || id !== serial) return;
      map = data;
      canvas.style.pointerEvents = 'auto';
      $('route').disabled = false;
      root.querySelector('.map-layout > section').inert = false;
      $('route').innerHTML =
        '<option value="">Plan a route</option>' +
        catalog.runs
          .filter((v) => v.id === map.id && v.layout === map.layout)
          .map((v) => `<option value="${esc(v.name)}">${esc(v.name)} · ${esc(v.status)}</option>`)
          .join('');
      $('navCommand').textContent =
        `.venv/bin/tidybot-nav go --layout ${map.layout} --map ../../runs/astra_amp/${name}/map.json --mission ~/Downloads/playroom.json --out ../../runs/astra_amp/my-route`;
      editing();
      tool(false);
      box = map.bounds.slice();
      goals = [];
      sync();
      preview();
    }
    async function pickRun() {
      if (!$('route').value) {
        editing();
        sync();
        preview();
        return;
      }
      const id = ++serial;
      ++ticket;
      const key = $('route').value;
      $('exportMission').disabled = true;
      const data = await request('/' + key);
      if (!root.isConnected || id !== serial || data.map_id !== map.id) return;
      run = data;
      goals = run.goals.slice();
      box = run.bounds.slice();
      frame = Math.max(0, run.trace.length - 1);
      $('route-info').innerHTML =
        `<p class="footnote" id="route-state"></p><input type="range" id="stepMap" min="0" max="${frame}" value="${frame}" aria-label="Route step" style="width:100%"><p id="poses" class="footnote mono"></p><label class="guide-check"><input type="checkbox" id="enc">Compare wheel odometry (pink)</label>`;
      function report() {
        const live = run.status === 'running';
        $('stepMap').disabled = live;
        $('route-state').textContent =
          run.status +
          (live
            ? ` · following ${run.segments} steps`
            : run.max_error_m != null
              ? ` · max position error ${(run.max_error_m * 1000).toFixed(1)} mm · minimum body margin ${(run.min_body_margin_m * 1000).toFixed(1)} mm`
              : '');
        if (live)
          setTimeout(async () => {
            if (!root.isConnected || id !== serial) return;
            try {
              const latest = await request('/' + key);
              if (!root.isConnected || id !== serial || latest.map_id !== map.id) return;
              run = latest;
              frame = run.trace.length - 1;
              $('stepMap').max = frame;
              $('stepMap').value = frame;
              report();
              show();
            } catch {
              if (root.isConnected && id === serial)
                $('route-state').textContent = 'Feed unavailable · refresh to reconnect';
            }
          }, 650);
      }
      report();
      $('stepMap').oninput = (e) => {
        frame = +e.target.value;
        show();
      };
      $('enc').onchange = show;
      sync();
      preview();
    }
    $('survey').onchange = pickMap;
    $('route').onchange = pickRun;
    fields.forEach(
      (f) =>
        (f.oninput = () => {
          editing();
          box = fields.map((v) => v.valueAsNumber);
          preview();
        }),
    );
    $('resetBox').onclick = () => {
      editing();
      box = map.bounds.slice();
      sync();
      preview();
    };
    $('drawBox').onclick = () => tool(true);
    $('addGoal').onclick = () => tool(false);
    function add(pt) {
      if (goals.length >= 12) return;
      editing();
      goals.push(pt);
      sync();
      preview();
    }
    $('homeGoal').onclick = () => add([0, 0]);
    $('clearGoals').onclick = () => {
      editing();
      goals = [];
      sync();
      preview();
    };
    $('goals').onclick = (e) => {
      const b = e.target.closest('[data-remove]');
      if (b) {
        editing();
        goals.splice(+b.dataset.remove, 1);
        sync();
        preview();
      }
    };
    canvas.onpointerdown = (e) => {
      if (!map || !e.isPrimary) return;
      if (!draw) {
        add(click(e));
        return;
      }
      editing();
      drag = click(e);
      canvas.setPointerCapture(e.pointerId);
      $('exportMission').disabled = true;
      ticket++;
    };
    function resize(e) {
      const [x, y] = click(e);
      box = [
        Math.min(x, drag[0]),
        Math.min(y, drag[1]),
        Math.max(x, drag[0]),
        Math.max(y, drag[1]),
      ];
      path = [];
      sync();
    }
    canvas.onpointermove = (e) => {
      if (drag) resize(e);
    };
    canvas.onpointerup = (e) => {
      if (!drag) return;
      resize(e);
      drag = null;
      tool(false);
      preview();
    };
    canvas.onpointercancel = () => {
      drag = null;
      preview();
    };
    $('exportMission').onclick = () => {
      const url = URL.createObjectURL(
        new Blob([JSON.stringify(payload(), null, 2)], { type: 'application/json' }),
      );
      const link = document.createElement('a');
      link.href = url;
      link.download = 'playroom.json';
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    };
    await pickMap();
  } catch (err) {
    if (root.isConnected) root.textContent = err.message;
  }
}
