import { icon, $, esc } from './icons.js';
const code = (text) =>
  `<div class="codeblock"><pre>${esc(text)}</pre><button class="icon copy" aria-label="Copy command" title="Copy">${icon('copy')}</button></div>`;
const warn = (text) => `<div class="callout">${text}</div>`;
const calibrationButton = `<button class="btn" data-page="calibration">${icon('calibrate')}Calibration tools</button>`;
const sheet = `<a class="btn primary" download href="/TidyBot-grid-A4.pdf">${icon('download', 16)}Download A4 grids</a>`;
const json = `<a class="btn" download href="/bench.example.json">${icon('download', 16)}Configuration template</a>`;
const roam = !!window.studioRequest;
const steps = [
  [
    'Desktop setup',
    'Prepare this checkout',
    `<p>Run Studio from the full TidyBot repository on the desktop. From the repository root:</p>${code('cd software/models/astra_amp\nuv sync --frozen --extra bench\n.venv/bin/tidybot preflight --geometry full --profile mobile\n.venv/bin/tidybot-studio' + (roam ? ' --roam' : ''))}<p>${roam ? 'Open Home → TidyBot Studio → Studio workspace in Roam.' : 'Use <code>http://127.0.0.1:8740</code> in the desktop browser.'} Subsequent commands assume another terminal in <code>software/models/astra_amp</code> unless noted.</p><h3>Watch a simulation</h3>${code('.venv/bin/tidybot run --profile mobile --geometry full --scenario tray --publish')}<p>Select <strong>Simulation → Watch live</strong> before starting. After the test finishes choose <strong>Run history → Refresh</strong> for the recorded trace. The default provider is offline. For a Pi agent run, see <code>software/docs/PI_HARNESS.md</code> for session authorization or API budget setup.</p><h3>Alternative subscription provider</h3><p>Add <code>--provider subscription</code> only for an intentional Astra 6.3 call. That uses ChatGPT subscription quota. First install Node.js ≥22.19 and npm, then sign in from a private terminal on the same desktop:</p>${code('npm ci --ignore-scripts\n.venv/bin/python -m astra_amp.subscription login\n.venv/bin/python -m astra_amp.subscription check')}<p>Open the OpenAI link in your desktop browser. The local check does not send a model request.</p><h3>How to debug</h3><p>Drag to orbit, scroll to zoom, and use Layers to inspect collision geometry. Select a timeline position or event to inspect sensor captures, measured angles and the proposed Python. A rejection is a refused proposal, not a motor fault.</p>`,
  ],
  [
    'USB connections',
    'Identify the three devices',
    `${warn('No powered motion is authorized. Secure and support the arm first. Confirm supply isolation, an independent stop, and torque disabled before opening the servo bus. USB data is not an arm power supply.')}<p>Use a fixed mount, the direct servo-HAT USB data interface (not the wheel controller), Orbbec Gemini 335 and Waveshare IMX335 5MP USB Camera (B) on the wrist. Leave the wheels disconnected.</p>${code('.venv/bin/tidybot preflight --backend bench\nmkdir -p -m 700 ../../runs/astra_amp/my-bench\ncp calibration/bench.example.json ../../runs/astra_amp/my-bench/devices.json')}<p>Preflight is a local inventory, not a connection test. Expect a nonzero exit if device classes are missing. With the arm isolated, disconnect and reconnect one cable at a time to identify the actual aliases. Do not assume video0 is the wrist camera.</p><ul><li><code>arm</code>: complete <code>/dev/serial/by-id/…</code> alias of the direct bus.</li><li><code>wrist</code>: complete <code>/dev/v4l/by-id/…-video-index0</code> capture alias.</li><li><code>gemini_serial</code>: exact serial of the intended 335.</li></ul><p>Fill the private <code>devices.json</code> outside source control. Do not guess a missing identity or grant broad device permissions.</p><div class="row wrap">${json}</div>`,
  ],
  [
    'Arm servos',
    'Reference the five arm servos',
    `<p>First confirm the physical bus is Feetech STS3215, 1 Mbaud, single turn, with IDs <strong>1 shoulder lift · 2 elbow · 3 wrist flex · 4 wrist roll · 5 gripper</strong>. There is no shoulder pan.</p>${warn('This is a feedback-only procedure. Do not use hard stops as zeroes, force a powered joint, or let an unsupported arm fall. Never set torque_off_confirmed until physically verified.')}<ol><li>Set <code>torque_off_confirmed</code> to true only after the checks above. Use new folders for every reading.</li><li>With a supported, independently measured reference angle, read the raw counts. A tick value of 2048 is not automatically zero.</li></ol>${code('.venv/bin/tidybot-calibrate ticks --config ../../runs/astra_amp/my-bench/devices.json --out ../../runs/astra_amp/my-bench/reference-01')}<ol start="3"><li>Record a second distinct known angle, then a third independent check for each joint. The calibration calculator below checks direction, expected travel and rollover. Verify against the CAD conventions: positive pitch down, roll about negative tool axis, positive grip angle opens.</li><li>Enter the five <code>zero_ticks</code> and <code>directions</code> in ID order. Confirm roll independently: the grid alone cannot distinguish its index from the wrist camera rotation.</li><li>Run ticks with the nominal references. Measure at least three ElRobot rim-to-rim gaps (0–54 mm, not the recessed faces) spanning ≥25 mm; enter <code>jaw_samples</code> as pairs of [nominal gripper radians, measured metres]. No clamping command is needed.</li></ol>${calibrationButton}`,
  ],
  [
    'Print & align',
    'Build the calibration corner',
    `<div class="row wrap">${sheet}</div><h3>Two A4 sheets · 96 distinct tags</h3><p>Print single-sided on matte stock, actual size 100%, without borderless expansion or scaling. Each 100 mm bar must measure 99.5–100.5 mm; check the trim is 190 × 144 mm on both axes. Trim the borders and label the backs. Use a rigid, flat backing.</p><ol><li>Mount the upright sheet facing the robot. Join the far edge of the floor sheet to the bottom of the upright sheet. No overlap or gap. A rigid bookend and a square work; no printed stand required.</li><li>Center the seam on the zero-roll gripper centerline. Measure forward from the floor projection of the shoulder axis, not the camera. Nominal seam 285 mm, shoulder height 141.2 mm above the printed surface. Different height? Revise the model before fitting.</li><li>Check 90° between printed surfaces. Record <code>seam_m</code> in metres, the checked <code>scale_mm</code> and <code>square_checked</code> in the configuration. Keep supports behind the upright sheet.</li></ol><p>Use the floor panel loose for the next two lens stages. Restore the surveyed corner for the arm poses.</p>`,
  ],
  [
    'Camera lenses',
    'Calibrate both camera lenses',
    `<p>Fix focus at the operating distance and keep both camera mounts stationary. For each lens present only the flat FLOOR print. Vary distance, both tilt axes and all corners of the image. Hold still, type <code>capture</code> and collect at least 12 distinct views with at least eight tags each. Type <code>finish</code> to fit.</p>${code('cd ../../runs/astra_amp/my-bench\nCAL=../../../models/astra_amp/.venv/bin/tidybot-calibrate\n$CAL guide --config devices.json --stage front --out session\n$CAL guide --config devices.json --stage wrist --out session')}<p>Use that same directory and shell for the next stage. Cameras open only from an explicit terminal command. Gemini: MJPG 1280 × 720 plus Y16 640 × 480 aligned to color. Wrist: MJPG 1920 × 1080. Both request 30 Hz. Failures do not substitute another resolution or camera.</p>${warn('Use a new session if focus, camera modes, mounts or reference positions change. Do not run the watcher and calibration tool on the same devices at once.')}`,
  ],
  [
    'Hand–eye fit',
    'Estimate and check the arm alignment',
    `<p>Restore the surveyed corner. Use the <code>my-bench</code> shell from the lens step. Independently support at least ten distinct static poses. Each camera needs ≥3 tags from each panel. Training spans must exceed 0.22 / 0.28 / 0.20 / 0.55 rad for the first four joints. Reserve two new poses for validation.</p>${code('$CAL guide --config devices.json --stage pose --out session\n$CAL solve --config devices.json --out session')}<p>To enable Astra guidance, append <code>--coach subscription</code> to the guide command. Only counts, marker coverage and joint spans go to the model, never USB images. It chooses a measurement prompt, not a movement. The host estimates offsets and applies the thresholds locally.</p><h3>Verify on another pose</h3>${code('$CAL check --config devices.json --candidate session/candidate-HASH.json --out unseen-01')}<p>Replace HASH with the printed suffix. Compare the local overlays and CAD twin: green markers, cyan jaw A and yellow jaw B. Require held-out p95 reprojection ≤2.5 px, depth and wrist-plane error ≤5 mm, and jaw gap residual ≤2 mm. A candidate never enables motion.</p>${calibrationButton}`,
  ],
  [
    'Local monitor',
    'Watch the USB bench',
    `<p>Stop any previous capture. Back in <code>software/models/astra_amp</code>, start a read-only producer in a second terminal. Only the selected source opens. Use <code>ticks</code> for arm readings, <code>front</code> or <code>wrist</code> individually, or <code>pose</code> for both cameras and arm.</p>${code('.venv/bin/tidybot-watch --source ticks --config ../../runs/astra_amp/my-bench/devices.json')}<p>For combined feedback use a reviewed candidate, replacing HASH:</p>${code('.venv/bin/tidybot-watch --source pose --config ../../runs/astra_amp/my-bench/devices.json --candidate ../../runs/astra_amp/my-bench/session/candidate-HASH.json')}<p>Select Local USB. A feed older than two seconds is marked stale. Without joint data the robot is a reference, not the measured pose. Check observations and raw ticks in Telemetry. Ctrl-C stops the producer. The watcher is a monitor, not a synchronization source for control.</p>`,
  ],
  [
    'Raspberry Pi',
    'Connect a Raspberry Pi over SSH',
    roam
      ? `<p>Install the monitor-only Raspberry Pi service following <code>software/robot/README.md</code>. Keep actuator power disconnected. On the desktop, from the checkout root, open the private SSH tunnel:</p>${code('software/robot/connect.sh robot@tidybot-01.local')}<p>Replace the hostname with your verified Pi. Leave the tunnel running. Select Raspberry Pi for read-only status from the same socket as the Physical robot tab. The service only reports images and joints if a separate sensor producer is running. Synchronize both clocks.</p><h3>Alternative: standalone telemetry relay</h3><p>For the older read-only relay, use a separate SSH loopback forward to port 8741 and restart the workspace service with <code>--roam --pi-port 8741</code>. That explicitly selects the relay instead of the robot socket.</p>`
      : `<p>The Pi relay needs only Python 3 and the standalone <code>telemetry.py</code> file. Run on the Pi from <code>software/models/astra_amp</code>:</p>${code('python3 astra_amp/telemetry.py --port 8741')}<p>The relay serves local inventory, load and thermal status. To add measurements, use a compatible read-only producer publishing <code>~/.local/state/tidybot/robot.json</code>. With the bench dependencies installed, the optional <code>tidybot-watch --target robot</code> uses the same disarmed source and device checks as Local USB. Pi motion is not supported.</p><h3>On this desktop</h3><p>Replace the SSH host with your own trusted Pi. Leave the tunnel open. Restart Studio with the port option instead of starting a second server.</p>${code('ssh -N -L 127.0.0.1:8741:127.0.0.1:8741 pi@raspberrypi.local')}${code('.venv/bin/tidybot-studio --pi-port 8741')}<p>Select Raspberry Pi, then Status. Use matching port numbers and synchronized system clocks. No public listener or password in the app. The relay never receives motion or calibration commands.</p>`,
  ],
];
function copyHandlers(toast) {
  $('detail')
    .querySelectorAll('.copy')
    .forEach(
      (b) =>
        (b.onclick = async () => {
          try {
            await navigator.clipboard.writeText(b.parentElement.querySelector('pre').textContent);
            toast('Copied command');
          } catch {
            const r = document.createRange();
            r.selectNodeContents(b.parentElement.querySelector('pre'));
            getSelection().removeAllRanges();
            getSelection().addRange(r);
            toast('Select Copy to copy the highlighted text');
          }
        }),
    );
}
export function setup(mode, port, toast) {
  const id = `studio-setup-v1-${mode}`;
  const storage = window.studioStorage ?? localStorage;
  let done = JSON.parse(storage.getItem(id) || '[]');
  let i = mode === 'pi' ? 7 : mode === 'usb' ? 1 : 0;
  function show() {
    const [, title, body] = steps[i];
    $('detail').innerHTML =
      `<div class="layout guide"><div class="doc-steps panel">${steps.map(([l], n) => `<button class="${n === i ? 'active' : ''}" data-step="${n}"><span>${done.includes(n) ? icon('check', 15) : n + 1}</span>${l}</button>`).join('')}</div><article class="doc panel"><div class="footnote">STEP ${i + 1} OF ${steps.length} &nbsp; / &nbsp; ${done.length} checked locally</div><h2>${title}</h2>${body}<div class="navrow"><label class="guide-check"><input type="checkbox" id="done" ${done.includes(i) ? 'checked' : ''}>Reviewed on this browser</label><div class="row"><button class="btn" id="prevstep" ${i ? '' : 'disabled'}>Previous</button><button class="btn primary" id="nextstep">${i === 7 ? 'Monitor' : 'Next step'}${icon('arrow', 16)}</button></div></div></article></div>`;
    $('detail')
      .querySelectorAll('[data-step]')
      .forEach(
        (b) =>
          (b.onclick = () => {
            i = +b.dataset.step;
            show();
          }),
      );
    $('done').onchange = () => {
      done = done.includes(i) ? done.filter((n) => n !== i) : [...done, i];
      storage.setItem(id, JSON.stringify(done));
      show();
    };
    $('prevstep').onclick = () => {
      i--;
      show();
    };
    $('nextstep').onclick = () => {
      if (i === 7) document.querySelector('[data-page="monitor"]').click();
      else {
        i++;
        show();
      }
    };
    copyHandlers(toast);
    window.scrollTo(0, 0);
  }
  show();
}
export function estimate(values) {
  if (values.length !== 6 || !values.every(Number.isFinite))
    throw Error('Enter three complete reference readings.');
  const [a, b, c, d, e, f] = values,
    wrap = (x) => ((((x + 2048) % 4096) + 4096) % 4096) - 2048;
  if (
    ![a, c, e].every((x) => Number.isInteger(x) && x >= 0 && x < 4096) ||
    [b, d, f].some((x) => Math.abs(x) > 180)
  )
    throw Error('Use raw integer ticks 0–4095 and angles within ±180°.');
  if (
    Math.abs(b - d) < 10 ||
    Math.abs(b - d) > 150 ||
    Math.min(Math.abs(f - b), Math.abs(f - d)) < 3
  )
    throw Error(
      'Use distinct measured angles. Separate the first two by 10°–150° and the check by ≥3°.',
    );
  const delta = wrap(c - a),
    direction = Math.sign(delta * (d - b));
  if (Math.abs((delta * direction * 360) / 4096 - (d - b)) > 1)
    throw Error(
      'Measured travel disagrees with the 4096-count reference by more than 1°. Check joint identity, reference angles and wrap.',
    );
  const zero = (Math.round(a - (direction * b * 4096) / 360) + 4096) % 4096;
  const error = Math.abs((wrap(e - zero - (direction * f * 4096) / 360) * 360) / 4096);
  if (error > 1)
    throw Error(`Independent check missed by ${error.toFixed(2)}°. Repeat measurements.`);
  return { zero, direction, error };
}
export function calibrate(mode, toast, index, current) {
  $('detail').innerHTML =
    `<div class="layout"><div class="stack"><article class="panel pad"><h2>Servo reference calculator</h2><p>Use three independent supported readings for one joint. Readings stay in this tab. This calculates an estimate, never writes to a servo.</p><form id="reference"><div class="fields">${['Reference A', 'Reference B', 'Independent check'].map((s, i) => `<label class="field">${s} · ticks<input type="number" required min="0" max="4095" name="ticks${i}" placeholder="0 – 4095"></label><label class="field">Angle · degrees<input name="angle${i}" required type="number" min="-180" max="180" step="any" placeholder="Measured angle"></label>`).join('')}</div><button class="btn primary">Calculate reference</button></form><div id="result" class="result" hidden></div></article><article class="panel pad"><h2>Calibration profile</h2><p>Open a local candidate JSON to inspect residuals. The file stays in this browser and is not applied.</p><div class="codeblock"><input type="file" id="candidate" accept="application/json" style="width:100%"></div><div id="report"></div></article></div><article class="panel doc"><h2>Camera & arm alignment</h2><p>Print both A4 sheets at 100% scale. The floor and upright panels meet at a square corner, nominally 285 mm from the shoulder projection.</p><div class="row wrap" style="margin:18px 0">${sheet}${json}</div><h3>Offline rehearsal</h3>${code('.venv/bin/tidybot-calibrate demo --out ../../runs/astra_amp/grid-rehearsal')}<p>Add <code>--coach subscription</code> to use Astra guidance. Choose a new output directory each time. Never apply simulation offsets to a physical rig.</p><h3>Acceptance checks</h3><ul><li>At least 12 images per lens, 8 arm training poses and 2 unseen checks.</li><li>At least 3 tags on each face in each camera.</li><li>2.5 px p95 reprojection and 5 mm p95 depth / plane error or better.</li><li>Three jaw gauge samples; ≤2 mm maximum residual.</li></ul>${warn('Studio is read-only. It cannot enable torque. Only use independently verified references, with torque off and the arm supported.')}<button class="btn" data-page="setup">${icon('guide')}Open setup guide</button></article></div>`;
  const reference = $('reference');
  const results = Array(5).fill(null);
  reference.insertAdjacentHTML(
    'beforebegin',
    `<label class="field" style="margin-top:16px">Servo / physical ID<select id="servo">${index.joints.map((name, i) => `<option value="${i}">${i + 1} · ${esc(name.replaceAll('_', ' '))}</option>`).join('')}</select></label><p class="footnote" id="limits"></p>`,
  );
  $('result').insertAdjacentHTML('afterend', '<div id="set"></div>');
  const joint = () => Number($('servo').value);
  function list() {
    const n = results.filter(Boolean).length;
    $('set').innerHTML =
      `<div class="footnote">${n} of 5 references calculated · cleared when you leave this page</div>` +
      (n === 5
        ? code(
            JSON.stringify(
              {
                zero_ticks: results.map((r) => r.zero),
                directions: results.map((r) => r.direction),
              },
              null,
              2,
            ),
          )
        : '');
    copyHandlers(toast);
  }
  function select() {
    reference.reset();
    $('result').hidden = true;
    const [lo, hi] = index.limits[joint()].map((v) => (v * 180) / Math.PI);
    $('limits').textContent =
      `CAD range ${lo.toFixed(1)}° to ${hi.toFixed(1)}° · do not use stops as references`;
    if (results[joint()]) {
      const values = results[joint()].values;
      reference.querySelectorAll('input').forEach((input, i) => (input.value = values[i]));
    }
  }
  if (mode !== 'sim')
    for (const input of reference.querySelectorAll('input[name^=ticks]')) {
      const btn = document.createElement('button');
      btn.className = 'textlink';
      btn.type = 'button';
      btn.textContent = 'Read current ticks';
      btn.onclick = () => {
        const f = current();
        if (!f?.ticks || f.state !== 'live' || Math.abs(Date.now() / 1000 - f.timestamp) > 0.5) {
          toast('No recent encoder reading. Start the ticks watcher first.');
          return;
        }
        input.value = f.ticks[joint()];
        input.dispatchEvent(new Event('input', { bubbles: true }));
      };
      input.after(btn);
    }
  $('servo').onchange = select;
  select();
  list();
  reference.onsubmit = (e) => {
    e.preventDefault();
    const result = $('result');
    result.hidden = false;
    try {
      const values = [...new FormData(e.target).values()].map(Number);
      const [lo, hi] = index.limits[joint()];
      if (values.some((v, i) => i % 2 && ((v * Math.PI) / 180 < lo || (v * Math.PI) / 180 > hi)))
        throw Error('A reference is outside this joint’s CAD travel. Check axis and units.');
      const r = estimate(values);
      results[joint()] = { ...r, values };
      list();
      result.innerHTML = `<p class="green">Reference estimate · verify independently</p><div class="codeblock"><pre>zero_ticks: ${r.zero}\ndirection: ${r.direction}\ncheck error: ${r.error.toFixed(3)}°</pre></div>`;
    } catch (err) {
      result.innerHTML = warn(esc(err.message));
    }
  };
  reference.oninput = () => {
    results[joint()] = null;
    list();
    $('result').hidden = true;
  };
  $('candidate').onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      if (file.size > 100000) throw Error();
      const data = JSON.parse(await file.text());
      if (
        data.schema !== 2 ||
        data.motion_enabled !== false ||
        !Array.isArray(data.joint_add_rad) ||
        data.joint_add_rad.length !== 5 ||
        !data.joint_add_rad.every(Number.isFinite)
      )
        throw Error();
      const entries = [
        ['Front reprojection', data.validation_p95.front_px, 2.5, 'px'],
        ['Wrist reprojection', data.validation_p95.wrist_px, 2.5, 'px'],
        ['Depth', data.validation_p95.depth_mm, 5, 'mm'],
        ['Wrist plane', data.validation_p95.wrist_plane_mm, 5, 'mm'],
        ['Jaw error', data.jaw_max_mm, 2, 'mm'],
      ];
      $('report').innerHTML =
        entries
          .map(([key, v, limit, unit]) => {
            if (!Number.isFinite(v) || v < 0) throw Error();
            return `<div class="row between device-item">${key}<code class="${v <= limit ? 'green' : 'gold'}">${v.toFixed(3)} ${unit} / ${limit}</code></div>`;
          })
          .join('') +
        `<p class="footnote">Display only. Use the CLI check for device binding, profile integrity and an independent pose.</p>`;
    } catch {
      $('report').textContent = 'Invalid or unsupported calibration profile.';
    }
  };
  copyHandlers(toast);
}
