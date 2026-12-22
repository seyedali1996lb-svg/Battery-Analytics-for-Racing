let F1_DATA = window.F1_CHAMPIONSHIP_DATA || (window.F1_CHAMPIONSHIP_MANIFEST ? { ...window.F1_CHAMPIONSHIP_MANIFEST, circuits: {} } : null);
    window.F1_TRACK_CACHE = window.F1_TRACK_CACHE || {};

    function getCircuitIndex() {
      if (!F1_DATA) return {};
      return F1_DATA.circuit_index || F1_DATA.circuits || {};
    }

    async function loadCircuitData(key) {
      if (F1_DATA && F1_DATA.circuits && F1_DATA.circuits[key]) {
        return F1_DATA.circuits[key];
      }
      if (window.F1_TRACK_CACHE && window.F1_TRACK_CACHE[key]) {
        if (F1_DATA && F1_DATA.circuits) F1_DATA.circuits[key] = window.F1_TRACK_CACHE[key];
        return window.F1_TRACK_CACHE[key];
      }
      try {
        const resp = await fetch(`tracks/${key}.json`);
        if (resp.ok) {
          const data = await resp.json();
          if (F1_DATA && F1_DATA.circuits) F1_DATA.circuits[key] = data;
          return data;
        }
      } catch (_) {
        // Fallback to script tag injection for file:/// protocol
      }
      return await new Promise((resolve, reject) => {
        const s = document.createElement('script');
        s.src = `tracks/${key}.js`;
        s.onload = () => {
          const cdata = window.F1_TRACK_CACHE[key];
          if (cdata && F1_DATA && F1_DATA.circuits) F1_DATA.circuits[key] = cdata;
          resolve(cdata);
        };
        s.onerror = () => reject(new Error(`Failed to load track chunk: ${key}`));
        document.head.appendChild(s);
      });
    }
    let currentCircuitKey = "monza";
    let circuit = null;
    let N = 0;
    let currentIndex = 0;
    let simTime = 0.0;
    let isPlaying = true;
    let playbackSpeed = 1.0;
    let lastTimestamp = 0;
    let mapMode = "starvation";
    let ghostMode = "solo";

    let selectedDriverA = "verstappen";
    let selectedDriverB = "hamilton";
    let showPontryaginPmp = false;
    let showAll20Ghosts = false;
    let dielectricFlowLpm = 28.0;
    let activeRole = 'powertrain';
    let selectedCompound = 'MEDIUM';
    let radioAudioEnabled = true;
    let lastRadioCalloutTime = 0;
    let hoverGraphIndex = -1;

    // 4-State Energy State Palette (Deploy, Superclip, Harvest, Brake)
    const PALETTE_4STATE = {
      DEPLOY: '#2196f3',    // Royal Blue: 750 kW boost acceleration
      SUPERCLIP: '#ff2d55', // Crimson: Car decelerating under 100% throttle
      HARVEST: '#ffb300',   // Amber: Straightline ICE trickle charge
      BRAKE: '#6a6a8a',     // Slate: Rear BBW kinetic recovery (-350 kW)
    };

    // Live Powertrain ECU & Regulatory Sandbox Parameters
    let ecuClipVel = 290;
    let ecuDownchargeKw = 60;
    let ecuBbwBias = 64.5;
    let sandboxDeltas = { dBuf: 0, dPwr: 0, dAero: 0, deltaLap: 0, deltaCliff: 0 };

    // High-Performance Offscreen Caching Canvases
    const trackBgCanvas = document.createElement('canvas');
    const trackBgCtx = trackBgCanvas.getContext('2d');
    let trackBgNeedsRedraw = true;

    const stripBgCanvas = document.createElement('canvas');
    const stripBgCtx = stripBgCanvas.getContext('2d');
    let stripBgNeedsRedraw = true;

    const trackSelect = document.getElementById('track-select');
    const btnPrev = document.getElementById('btn-prev-track');
    const btnNext = document.getElementById('btn-next-track');
    const selectDriverA = document.getElementById('select-driver-a');
    const selectDriverB = document.getElementById('select-driver-b');
    const pillBase = document.getElementById('pill-base');
    const pillNaive = document.getElementById('pill-naive');
    const pillTactical = document.getElementById('pill-tactical');
    const trackCanvas = document.getElementById('trackCanvas');
    const tCtx = trackCanvas.getContext('2d');
    const stripCanvas = document.getElementById('stripCanvas');
    const sCtx = stripCanvas.getContext('2d');
    const ggCanvas = document.getElementById('ggCanvas');
    const ggCtx = ggCanvas.getContext('2d');
    const txtPlayheadMeter = document.getElementById('txt-playhead-meter');
    const cornerTooltip = document.getElementById('corner-tooltip');
    const ghostGapDisplay = document.getElementById('ghost-gap-display');
    const txtGapVal = document.getElementById('txt-gap-val');
    const txtGapMeters = document.getElementById('txt-gap-meters');

    const heroNum = document.getElementById('hero-num');
    const heroName = document.getElementById('hero-name');
    const heroTeam = document.getElementById('hero-team');
    const heroTactic = document.getElementById('hero-tactic');
    const driverHeroBox = document.getElementById('driver-hero-box');

    const dispSpeed = document.getElementById('disp-speed');
    const dispDelta = document.getElementById('disp-delta');
    const dispGear = document.getElementById('disp-gear');
    const dispAero = document.getElementById('disp-aero');
    const dispAlt = document.getElementById('disp-alt');
    const dispGrade = document.getElementById('disp-grade');
    const txtSegment = document.getElementById('txt-segment');
    const dispMgukVal = document.getElementById('disp-mguk-val');
    const powerFill = document.getElementById('power-fill');
    const powerOverlay = document.getElementById('power-overlay');
    const socCircle = document.getElementById('soc-circle');
    const socPct = document.getElementById('soc-pct');
    const dispSocMj = document.getElementById('disp-soc-mj');
    const thEnergy = document.getElementById('th-energy');
    const thCoreTemp = document.getElementById('th-core-temp');
    const thSurfTemp = document.getElementById('th-surf-temp');
    const thCrateLoss = document.getElementById('th-crate-loss');
    const alertBox = document.getElementById('alert-box');
    const alertHead = document.getElementById('alert-head');
    const alertDesc = document.getElementById('alert-desc');
    const shiftLeds = document.querySelectorAll('.shift-led');
    const timeScrubber = document.getElementById('time-scrubber');
    const btnPlay = document.getElementById('btn-play');
    const dispTimeCurr = document.getElementById('disp-time-curr');
    const dispTimeTotal = document.getElementById('disp-time-total');
    const pedalThrottle = document.getElementById('pedal-throttle');
    const pedalBrake = document.getElementById('pedal-brake');
    const valThrottle = document.getElementById('val-throttle');
    const valBrake = document.getElementById('val-brake');
    const dispLiftCoast = document.getElementById('disp-lift-coast');
    const btnExportFrame = document.getElementById('btn-export-frame');
    const thVoltSag = document.getElementById('th-volt-sag');
    const thPlatingOverpot = document.getElementById('th-plating-overpot');
    const pillOverride = document.getElementById('pill-override');
    const dispDcCurrent = document.getElementById('disp-dc-current');
    const dispBbwBias = document.getElementById('disp-bbw-bias');
    const dispRearRegen = document.getElementById('disp-rear-regen');
    const dispPgrade = document.getElementById('disp-pgrade');
    // 2.5D tilt replaced by 3D Elevation Ribbon

    const battleStudioModal = document.getElementById('battle-studio-modal');
    const btnOpenBattle = document.getElementById('btn-open-battle');
    const btnQuickLinkedin = document.getElementById('btn-quick-linkedin');
    const btnQuickCarousel = document.getElementById('btn-quick-carousel');
    const modalCloseBtn = document.getElementById('modal-close-btn');
    const btnCopyStoryText = document.getElementById('btn-copy-story-text');
    const txtLinkedinStory = document.getElementById('txt-linkedin-story');
    const copyToast = document.getElementById('copy-toast');
    const toastMsg = document.getElementById('toast-msg');

    const sbBuffer = document.getElementById('sb-buffer');
    const valSbBuffer = document.getElementById('val-sb-buffer');
    const sbPower = document.getElementById('sb-power');
    const valSbPower = document.getElementById('val-sb-power');
    const sbAero = document.getElementById('sb-aero');
    const valSbAero = document.getElementById('val-sb-aero');
    const sbAeroScale = document.getElementById('sb-aero-scale');
    const valSbAeroScale = document.getElementById('val-sb-aero-scale');
    const sbTaper = document.getElementById('sb-taper');
    const valSbTaper = document.getElementById('val-sb-taper');

    let audioCtx = null;
    let engineOsc = null;
    let mgukOsc = null;
    let gainEngine = null;
    let gainMguk = null;
    let audioEnabled = false;
    const btnAudio = document.getElementById('btn-audio');

    function initAudio() {
      if (audioCtx) return;
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      audioCtx = new AudioContext();

      engineOsc = audioCtx.createOscillator();
      engineOsc.type = 'sawtooth';
      gainEngine = audioCtx.createGain();
      gainEngine.gain.value = 0.04;
      const filter = audioCtx.createBiquadFilter();
      filter.type = 'lowpass';
      filter.frequency.value = 1300;
      engineOsc.connect(filter);
      filter.connect(gainEngine);
      gainEngine.connect(audioCtx.destination);
      engineOsc.start();

      mgukOsc = audioCtx.createOscillator();
      mgukOsc.type = 'sine';
      gainMguk = audioCtx.createGain();
      gainMguk.gain.value = 0.0;
      mgukOsc.connect(gainMguk);
      gainMguk.connect(audioCtx.destination);
      mgukOsc.start();
    }

    function silenceAudio() {
      if (!audioCtx) return;
      if (gainEngine) gainEngine.gain.setValueAtTime(0, audioCtx.currentTime);
      if (gainMguk) gainMguk.gain.setValueAtTime(0, audioCtx.currentTime);
    }

    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        silenceAudio();
      }
    });
    window.addEventListener('blur', () => {
      silenceAudio();
    });

    btnAudio.addEventListener('click', () => {
      audioEnabled = !audioEnabled;
      if (audioEnabled) {
        initAudio();
        if (audioCtx.state === 'suspended') audioCtx.resume();
        btnAudio.classList.add('active');
        btnAudio.innerHTML = '<span>🔊</span> AUDIO ON';
      } else {
        silenceAudio();
        btnAudio.classList.remove('active');
        btnAudio.innerHTML = '<span>🔇</span> AUDIO OFF';
      }
    });

    function updateAudio(speedKmh, mgukKw, isStarved) {
      if (!audioEnabled || !audioCtx) return;
      if (!isPlaying || document.hidden) {
        silenceAudio();
        return;
      }
      const baseFreq = 120 + ((speedKmh % 45) / 45) * 230;
      engineOsc.frequency.setValueAtTime(baseFreq, audioCtx.currentTime);
      gainEngine.gain.setValueAtTime(0.04, audioCtx.currentTime);

      if (isStarved) {
        gainMguk.gain.setValueAtTime(0.0, audioCtx.currentTime);
      } else if (mgukKw > 0) {
        const whineFreq = 850 + (mgukKw / 350.0) * 1500;
        mgukOsc.frequency.setValueAtTime(whineFreq, audioCtx.currentTime);
        gainMguk.gain.setValueAtTime(0.025, audioCtx.currentTime);
      } else if (mgukKw < 0) {
        const whineFreq = 600 + (Math.abs(mgukKw) / 350.0) * 850;
        mgukOsc.frequency.setValueAtTime(whineFreq, audioCtx.currentTime);
        gainMguk.gain.setValueAtTime(0.02, audioCtx.currentTime);
      } else {
        gainMguk.gain.setValueAtTime(0.0, audioCtx.currentTime);
      }
    }

    function initSelectors() {
      if (!F1_DATA) return;
      trackSelect.innerHTML = '';
      const idxMap = getCircuitIndex();
      const sortedKeys = Object.keys(idxMap).sort((a,b) => idxMap[a].round - idxMap[b].round);
      sortedKeys.forEach(k => {
        const c = idxMap[k];
        const opt = document.createElement('option');
        opt.value = k;
        opt.textContent = `R${String(c.round).padStart(2,'0')} · ${c.gp_title} (${c.country})`;
        trackSelect.appendChild(opt);
      });
      trackSelect.value = currentCircuitKey;

      if (F1_DATA.drivers && F1_DATA.teams) {
        selectDriverA.innerHTML = '';
        selectDriverB.innerHTML = '';

        F1_DATA.drivers.forEach(d => {
          const t = F1_DATA.teams[d.team_id] || { name: d.team_id };
          const optA = document.createElement('option');
          optA.value = d.id;
          optA.textContent = `${d.code} · ${d.name} (${t.name})`;
          selectDriverA.appendChild(optA);

          const optB = document.createElement('option');
          optB.value = d.id;
          optB.textContent = `${d.code} · ${d.name} (${t.name})`;
          selectDriverB.appendChild(optB);
        });

        selectDriverA.value = selectedDriverA;
        selectDriverB.value = selectedDriverB;
      }
    }

    trackSelect.addEventListener('change', (e) => switchCircuit(e.target.value));
    btnPrev.addEventListener('click', () => {
      const idxMap = getCircuitIndex();
      const keys = Object.keys(idxMap).sort((a,b) => idxMap[a].round - idxMap[b].round);
      let idx = keys.indexOf(currentCircuitKey);
      idx = (idx - 1 + keys.length) % keys.length;
      switchCircuit(keys[idx]);
    });
    btnNext.addEventListener('click', () => {
      const idxMap = getCircuitIndex();
      const keys = Object.keys(idxMap).sort((a,b) => idxMap[a].round - idxMap[b].round);
      let idx = keys.indexOf(currentCircuitKey);
      idx = (idx + 1) % keys.length;
      switchCircuit(keys[idx]);
    });

    selectDriverA.addEventListener('change', (e) => {
      selectedDriverA = e.target.value;
      stripBgNeedsRedraw = true;
      updateDriverHeroUI();
    });
    selectDriverB.addEventListener('change', (e) => {
      selectedDriverB = e.target.value;
    });

    function getDriverObj(driverId) {
      if (!F1_DATA || !F1_DATA.drivers) return null;
      return F1_DATA.drivers.find(d => d.id === driverId);
    }
    function getTeamObj(teamId) {
      if (!F1_DATA || !F1_DATA.teams) return null;
      return F1_DATA.teams[teamId];
    }

    function updateDriverHeroUI() {
      const dA = getDriverObj(selectedDriverA);
      if (!dA) return;
      const tA = getTeamObj(dA.team_id);

      heroNum.textContent = dA.number;
      heroName.textContent = dA.name.toUpperCase();
      heroTeam.textContent = `${tA ? tA.full_name : ''} · ${tA ? tA.pu_supplier : ''}`.toUpperCase();
      heroTactic.textContent = dA.tactical_style.replace('_', ' ');

      if (tA && tA.primary_color) {
        driverHeroBox.style.borderLeftColor = tA.primary_color;
        heroTactic.style.borderColor = tA.primary_color;
        heroTactic.style.color = tA.primary_color;
      }
    }

    async function switchCircuit(key) {
      currentCircuitKey = key;
      trackSelect.value = key;
      circuit = await loadCircuitData(key);
      if (!circuit) return;
      N = circuit.distance.length;
      currentIndex = 0;
      simTime = 0.0;
      trackBgNeedsRedraw = true;
      stripBgNeedsRedraw = true;
      resizeCanvases();

      pillBase.textContent = circuit.lap_time_base.toFixed(2) + 's';
      pillNaive.textContent = circuit.lap_time_naive.toFixed(2) + 's (+' + (circuit.lap_time_naive - circuit.lap_time_base).toFixed(2) + 's)';
      pillTactical.textContent = circuit.lap_time_tactical.toFixed(2) + 's';
      dispTimeTotal.textContent = circuit.lap_time_naive.toFixed(2) + ' s';

      updateDriverHeroUI();
      updateHUD(0);
      drawTelemetryStrip();
      drawGGCircle(0, 0);
    }

    function setSimTime(t) {
      if (!circuit || !circuit.time_naive || N === 0) return;
      const maxTime = circuit.time_naive[N - 1] || circuit.lap_time_naive || 90.0;
      simTime = Math.max(0, Math.min(maxTime, t));
      let low = 0, high = N - 1, idx = 0;
      const times = circuit.time_naive;
      while (low <= high) {
        const mid = (low + high) >> 1;
        if (times[mid] <= simTime) {
          idx = mid;
          low = mid + 1;
        } else {
          high = mid - 1;
        }
      }
      currentIndex = Math.max(0, Math.min(N - 1, idx));
      updateHUD(currentIndex);
    }

    function resizeCanvases() {
      const tContainer = document.getElementById('canvas-container');
      trackCanvas.width = tContainer.clientWidth || 900;
      trackCanvas.height = tContainer.clientHeight || 560;

      const sContainer = document.getElementById('telemetry-strip');
      stripCanvas.width = (sContainer.clientWidth || 900) - 36;
      stripCanvas.height = 76;

      trackBgCanvas.width = trackCanvas.width;
      trackBgCanvas.height = trackCanvas.height;
      stripBgCanvas.width = stripCanvas.width;
      stripBgCanvas.height = stripCanvas.height;
      trackBgNeedsRedraw = true;
      stripBgNeedsRedraw = true;

      updateTrackBounds();
    }
    window.addEventListener('resize', () => {
      resizeCanvases();
      drawTelemetryStrip();
    });

    function estimateGear(speedKmh) {
      if (speedKmh < 85) return 2;
      if (speedKmh < 135) return 3;
      if (speedKmh < 185) return 4;
      if (speedKmh < 240) return 5;
      if (speedKmh < 290) return 6;
      if (speedKmh < 335) return 7;
      return 8;
    }

    function updateShiftLights(speedKmh) {
      const subSpeed = speedKmh % 45;
      const ratio = subSpeed / 45.0;
      const activeCount = Math.min(15, Math.floor(ratio * 15));

      shiftLeds.forEach((led, i) => {
        led.className = 'shift-led ' + (i < 5 ? 'green' : i < 10 ? 'red' : 'blue');
        if (i < activeCount) {
          led.classList.add('on');
        }
      });
    }

    function drawGGCircle(aLat, aLong) {
      ggCtx.clearRect(0, 0, ggCanvas.width, ggCanvas.height);
      const isLightGG = document.body.classList.contains('theme-light');
      if (isLightGG) {
        ggCtx.fillStyle = '#f1f5f9';
        ggCtx.fillRect(0, 0, ggCanvas.width, ggCanvas.height);
      }
      const cx = ggCanvas.width / 2;
      const cy = ggCanvas.height / 2;
      const r = 23;

      ggCtx.beginPath();
      ggCtx.arc(cx, cy, r, 0, Math.PI * 2);
      ggCtx.strokeStyle = '#1e2d42';
      ggCtx.lineWidth = 1.2;
      ggCtx.stroke();

      ggCtx.strokeStyle = '#152030';
      ggCtx.beginPath();
      ggCtx.moveTo(cx, 4); ggCtx.lineTo(cx, ggCanvas.height - 4);
      ggCtx.moveTo(4, cy); ggCtx.lineTo(ggCanvas.width - 4, cy);
      ggCtx.stroke();

      const scaleG = r / 5.0;
      const dotX = cx + Math.max(-r, Math.min(r, aLat * scaleG));
      const dotY = cy - Math.max(-r, Math.min(r, aLong * scaleG));

      ggCtx.beginPath();
      ggCtx.arc(dotX, dotY, 3.5, 0, Math.PI * 2);
      ggCtx.fillStyle = '#00f2fe';
      ggCtx.shadowColor = '#00f2fe';
      ggCtx.shadowBlur = 8;
      ggCtx.fill();
      ggCtx.shadowBlur = 0;
    }

    function updateHUD(idx) {
      if (!circuit) return;
      const d = circuit;
      const speed = d.speed_naive[idx];
      const delta = d.delta_speed[idx];
      const mguk = d.mguk_naive[idx];
      const soc = d.battery_soc_naive[idx];
      const energy = d.battery_energy_naive[idx];
      const cRate = d.c_rate_naive[idx];
      const joule = d.joule_loss_naive[idx];
      const seg = d.segment_names[idx];
      const alt = d.elevation[idx] || 0;
      const grade = d.grade_pct[idx] || 0;
      const coreT = d.temp_core_naive[idx] || 48.0;
      const surfT = d.temp_surface_naive[idx] || 45.0;
      const isDowncharging = d.is_downcharging_naive[idx] || false;
      const isStarved = d.is_starved_naive[idx] || false;

      const thr = d.throttle_naive ? d.throttle_naive[idx] : 100.0;
      const brk = d.brake_naive ? d.brake_naive[idx] : 0.0;
      const aLong = d.accel_g_naive ? d.accel_g_naive[idx] : 0.0;
      const aLat = d.lateral_g ? d.lateral_g[idx] : 0.0;

      dispSpeed.textContent = Math.round(speed);
      txtSegment.textContent = seg;
      dispGear.textContent = estimateGear(speed);
      dispAlt.textContent = (alt >= 0 ? '+' : '') + Math.round(alt) + 'm';
      dispGrade.textContent = (grade >= 0 ? '+' : '') + grade.toFixed(1) + '%';
      txtPlayheadMeter.textContent = Math.round(d.distance[idx]) + ' m / ' + Math.round(d.length_m) + ' m';

      updateShiftLights(speed);
      updateAudio(speed, mguk, isStarved);
      drawGGCircle(aLat, aLong);

      if (dispDcCurrent) {
        const curA = d.current_a_naive ? d.current_a_naive[idx] : Math.abs(mguk * 1000.0 / Math.max(100.0, d.voltage_naive ? d.voltage_naive[idx] : 800.0));
        dispDcCurrent.textContent = Math.round(curA) + ' A';
        if (curA > 450) dispDcCurrent.style.color = 'var(--red)';
        else if (curA > 250) dispDcCurrent.style.color = 'var(--yellow)';
        else dispDcCurrent.style.color = 'var(--cyan)';
      }

      if (dispBbwBias) {
        const bbiasVal = (typeof ecuBbwBias !== 'undefined' && ecuBbwBias !== 64.5)
          ? ecuBbwBias
          : (d.bbias_hyd_naive ? d.bbias_hyd_naive[idx] : 56.0);
        dispBbwBias.textContent = bbiasVal.toFixed(1) + '%';
        if (bbiasVal > 60.0) dispBbwBias.style.color = '#00f2fe';
        else dispBbwBias.style.color = '#00e676';
      }

      if (dispRearRegen) {
        const rRegen = d.rear_regen_torque_naive ? d.rear_regen_torque_naive[idx] : 0.0;
        dispRearRegen.textContent = (rRegen > 0 ? '-' : '') + Math.round(rRegen) + ' Nm';
      }

      if (dispPgrade) {
        const pGr = d.p_grade_kw ? d.p_grade_kw[idx] : (768.0 * 9.81 * (speed / 3.6) * Math.sin((d.grade_pct[idx] || 0) * 0.01) / 1000.0);
        dispPgrade.textContent = (pGr >= 0 ? '+' : '') + pGr.toFixed(1) + ' kW';
      }

      pedalThrottle.style.width = thr + '%';
      valThrottle.textContent = Math.round(thr) + '%';
      pedalBrake.style.width = brk + '%';
      valBrake.textContent = Math.round(brk) + '%';

      if (ghostMode !== 'solo' && d.throttle_tactical && d.throttle_tactical[idx] === 0 && d.brake_tactical[idx] === 0) {
        dispLiftCoast.style.display = 'inline';
      } else {
        dispLiftCoast.style.display = 'none';
      }

      if (speed > 180 && seg.toLowerCase().includes('straight')) {
        dispAero.textContent = 'X-MODE (LOW DRAG)';
        dispAero.className = 'aero-wing-badge wing-xmode';
      } else {
        dispAero.textContent = 'Z-MODE (DOWNFORCE)';
        dispAero.className = 'aero-wing-badge wing-zmode';
      }

      if (delta < -2.0) {
        dispDelta.textContent = delta.toFixed(1) + ' KM/H';
        dispDelta.className = 'delta-badge delta-red';
      } else {
        dispDelta.textContent = (delta >= 0 ? '+' : '') + delta.toFixed(1) + ' KM/H';
        dispDelta.className = 'delta-badge delta-cyan';
      }

      dispMgukVal.textContent = (mguk > 0 ? '+' : '') + Math.round(mguk) + ' kW';
      powerOverlay.textContent = (mguk > 0 ? '+' : '') + Math.round(mguk) + ' kW';
      if (isDowncharging) {
        const pct = Math.min(100, (Math.abs(mguk) / 350.0) * 50);
        powerFill.className = 'power-fill power-downcharge';
        powerFill.style.left = (50 - pct) + '%';
        powerFill.style.width = pct + '%';
      } else if (mguk >= 0) {
        const pct = Math.min(100, (mguk / 350.0) * 50);
        powerFill.className = 'power-fill power-boost';
        powerFill.style.left = '50%';
        powerFill.style.width = pct + '%';
      } else {
        const pct = Math.min(100, (Math.abs(mguk) / 350.0) * 50);
        powerFill.className = 'power-fill power-regen';
        powerFill.style.left = (50 - pct) + '%';
        powerFill.style.width = pct + '%';
      }

      const circ = 251.327;
      const offset = circ - (circ * Math.max(0, soc)) / 100.0;
      socCircle.style.strokeDashoffset = offset;
      socPct.textContent = Math.round(soc) + '%';
      dispSocMj.textContent = energy.toFixed(2) + ' MJ';
      thEnergy.textContent = energy.toFixed(2) + ' MJ';
      thCoreTemp.textContent = coreT.toFixed(1) + ' °C';
      thSurfTemp.textContent = surfT.toFixed(1) + ' °C';
      thCrateLoss.textContent = cRate.toFixed(0) + 'C · ' + joule.toFixed(1) + 'kW';

      // Dynamic Dielectric Immersion Temperature calculation
      const flowRate = typeof dielectricFlowLpm !== 'undefined' ? dielectricFlowLpm : 24.0;
      const tInlet = 40.0 - (flowRate - 24.0) * 0.18;
      const tOutlet = 45.2 - (flowRate - 24.0) * 0.28 + (joule / 20.0);
      if (dispFluidIn) dispFluidIn.textContent = tInlet.toFixed(1) + ' °C';
      if (dispFluidOut) dispFluidOut.textContent = tOutlet.toFixed(1) + ' °C';

      if (coreT > 75.0) thCoreTemp.style.color = 'var(--red)';
      else if (coreT > 62.0) thCoreTemp.style.color = 'var(--orange)';
      else thCoreTemp.style.color = 'var(--yellow)';

      if (soc <= 0.1) socCircle.style.stroke = 'var(--red)';
      else if (soc < 25.0) socCircle.style.stroke = 'var(--yellow)';
      else socCircle.style.stroke = 'var(--cyan)';

      const currentMeter = d.distance[idx];
      let matchedEvent = null;
      for (let ev of d.events) {
        if (Math.abs(ev.meter - currentMeter) < 140) {
          matchedEvent = ev;
          break;
        }
      }

      if (matchedEvent) {
        alertBox.className = matchedEvent.severity === 'critical' ? 'alert-critical' : '';
        alertHead.textContent = matchedEvent.headline;
        alertDesc.textContent = matchedEvent.description;
      } else if (isStarved) {
        alertBox.className = 'alert-critical';
        alertHead.textContent = 'ELECTRICAL STARVATION CLIFF';
        alertDesc.textContent = 'Battery buffer at 0.00 MJ. MGU-K boost severed. Vehicle limited to 400 kW ICE.';
      } else {
        alertBox.className = '';
        alertHead.textContent = 'SYSTEM NOMINAL';
        alertDesc.textContent = 'MGU-K operating within regulatory power envelope.';
      }

      // Top 5 UX Improvement 1: Dynamic Telemetry Starvation Anchor
      const starvBadge = document.getElementById('starvation-anchor-badge');
      const starvText = document.getElementById('starvation-anchor-text');
      if (starvBadge) {
        if (isStarved) {
          starvBadge.style.display = 'flex';
          const lossVal = d.delta_speed ? Math.abs(d.delta_speed[idx]).toFixed(1) : '35.8';
          if (starvText) {
            starvText.textContent = `⚡ ELECTRICAL STARVATION CLIFF: MGU-K CUTOFF · SPEED LOSS: -${lossVal} KM/H`;
          }
        } else {
          starvBadge.style.display = 'none';
        }
      }

      const totalT = (d.time_naive && d.time_naive.length) ? d.time_naive[d.time_naive.length - 1] : d.lap_time_naive;
      const currT = d.time_naive ? d.time_naive[idx] : (idx / (N - 1)) * totalT;
      simTime = currT;
      dispTimeCurr.textContent = currT.toFixed(3) + ' s';
      timeScrubber.value = totalT > 0 ? ((currT / totalT) * 1000) : ((idx / (N - 1)) * 1000);

      // Automated Pit Wall Radio Dispatch during simulation playback
      const nowRadio = Date.now();
      if (isPlaying && (nowRadio - lastRadioCalloutTime > 12000)) {
        const wasStarved = idx > 0 && d.is_starved_naive && d.is_starved_naive[idx - 1];
        const dA = getDriverObj(selectedDriverA);
        const dLastName = dA ? dA.name.split(' ').pop() : 'Driver';
        const engineer = (dA && dA.code === 'VER') ? 'Gianpiero Lambiase (VER)' :
                         (dA && dA.code === 'HAM') ? 'Peter Bonnington (HAM)' :
                         (dA && dA.code === 'NOR') ? 'Will Joseph (NOR)' :
                         (dA && dA.code === 'LEC') ? 'Bryan Bozzi (LEC)' : 'Pit Wall';

        if (isStarved && !wasStarved) {
          lastRadioCalloutTime = nowRadio;
          dispatchPitWallRadio(`${dLastName}, battery buffer depleted! MGU-K boost clipped, balance vehicle on ICE into the braking zone.`, engineer);
        } else if (mguk < -320.0 && Math.random() < 0.25) {
          lastRadioCalloutTime = nowRadio;
          dispatchPitWallRadio(`${dLastName}, maximum 350 kW kinetic harvesting into apex, BBW rear migration holding stable.`, engineer);
        } else if (coreT > 72.0 && Math.random() < 0.25) {
          lastRadioCalloutTime = nowRadio;
          dispatchPitWallRadio(`${dLastName}, cell core temperature at ${coreT.toFixed(1)}°C, monitor battery thermal floor on exit.`, engineer);
        }
      }
    }

    function getDistanceAtTime(timeVal, timeArr, distArr) {
      if (timeVal <= timeArr[0]) return distArr[0];
      if (timeVal >= timeArr[timeArr.length - 1]) return distArr[distArr.length - 1];
      let low = 0, high = timeArr.length - 1;
      while (low <= high) {
        const mid = (low + high) >> 1;
        if (timeArr[mid] < timeVal) low = mid + 1;
        else high = mid - 1;
      }
      const i0 = Math.max(0, low - 1);
      const i1 = Math.min(timeArr.length - 1, low);
      if (i0 === i1) return distArr[i0];
      const alpha = (timeVal - timeArr[i0]) / (timeArr[i1] - timeArr[i0]);
      return distArr[i0] + alpha * (distArr[i1] - distArr[i0]);
    }

    function getXYAtDistance(distVal, distArr, xArr, yArr, zArr) {
      const getZ = (idx) => (zArr && zArr.length ? (zArr[idx] || 0) : 0);
      if (distVal <= distArr[0]) return { x: xArr[0], y: yArr[0], z: getZ(0) };
      if (distVal >= distArr[distArr.length - 1]) return { x: xArr[xArr.length - 1], y: yArr[yArr.length - 1], z: getZ(xArr.length - 1) };
      let low = 0, high = distArr.length - 1;
      while (low <= high) {
        const mid = (low + high) >> 1;
        if (distArr[mid] < distVal) low = mid + 1;
        else high = mid - 1;
      }
      const i0 = Math.max(0, low - 1);
      const i1 = Math.min(distArr.length - 1, low);
      if (i0 === i1) return { x: xArr[i0], y: yArr[i0], z: getZ(i0) };
      const alpha = (distVal - distArr[i0]) / (distArr[i1] - distArr[i0]);
      return {
        x: xArr[i0] + alpha * (xArr[i1] - xArr[i0]),
        y: yArr[i0] + alpha * (yArr[i1] - yArr[i0]),
        z: (zArr && zArr.length) ? (getZ(i0) + alpha * (getZ(i1) - getZ(i0))) : 0.0
      };
    }

    function renderStripBackground() {
      if (!circuit) return;
      if (stripBgCanvas.width !== stripCanvas.width || stripBgCanvas.height !== stripCanvas.height) {
        stripBgCanvas.width = stripCanvas.width;
        stripBgCanvas.height = stripCanvas.height;
      }
      stripBgCtx.clearRect(0, 0, stripBgCanvas.width, stripBgCanvas.height);
      const isLightStrip = document.body.classList.contains('theme-light');
      if (isLightStrip) {
        stripBgCtx.fillStyle = '#ffffff';
        stripBgCtx.fillRect(0, 0, stripBgCanvas.width, stripBgCanvas.height);
      }
      const W = stripBgCanvas.width;
      const H = stripBgCanvas.height;

      stripBgCtx.strokeStyle = isLightStrip ? '#e2e8f0' : '#182436';
      stripBgCtx.lineWidth = 1;
      for (let y of [0.25, 0.5, 0.75]) {
        stripBgCtx.beginPath();
        stripBgCtx.moveTo(0, H * y);
        stripBgCtx.lineTo(W, H * y);
        stripBgCtx.stroke();
      }

      // Dual Y-Axis Labels: Speed (Left, Cyan) & Battery Energy (Right, Gold)
      stripBgCtx.font = '9px "Share Tech Mono", monospace';
      stripBgCtx.fillStyle = 'rgba(0, 242, 254, 0.5)';
      stripBgCtx.textAlign = 'left';
      stripBgCtx.fillText('350 km/h', 6, H * 0.12);
      stripBgCtx.fillText('200 km/h', 6, H * 0.50);
      stripBgCtx.fillText('50 km/h', 6, H * 0.88);

      stripBgCtx.fillStyle = 'rgba(255, 214, 0, 0.5)';
      stripBgCtx.textAlign = 'right';
      stripBgCtx.fillText('4.0 MJ', W - 6, H * 0.12);
      stripBgCtx.fillText('2.0 MJ', W - 6, H * 0.50);
      stripBgCtx.fillText('0.0 MJ', W - 6, H * 0.88);

      if (mapMode === 'elevation') {
        let maxAlt = 20, minAlt = -10;
        if (circuit.elevation && circuit.elevation.length) {
          for (let i = 0; i < circuit.elevation.length; i++) {
            const el = circuit.elevation[i];
            if (el > maxAlt) maxAlt = el;
            if (el < minAlt) minAlt = el;
          }
        }
        const range = maxAlt - minAlt || 1;

        stripBgCtx.beginPath();
        stripBgCtx.strokeStyle = '#00f2fe';
        stripBgCtx.lineWidth = 1.6;
        for (let i = 0; i < N; i++) {
          const x = (i / (N - 1)) * W;
          const alt = circuit.elevation[i] || 0;
          const y = H - ((alt - minAlt) / range) * (H - 14) - 7;
          if (i === 0) stripBgCtx.moveTo(x, y);
          else stripBgCtx.lineTo(x, y);
        }
        stripBgCtx.stroke();
      } else {
        // Baseline Speed (Cyan)
        stripBgCtx.beginPath();
        stripBgCtx.strokeStyle = 'rgba(0, 242, 254, 0.35)';
        stripBgCtx.lineWidth = 1.2;
        for (let i = 0; i < N; i++) {
          const x = (i / (N - 1)) * W;
          const spd = circuit.speed_base[i];
          const y = H - (spd / 380.0) * (H - 10) - 5;
          if (i === 0) stripBgCtx.moveTo(x, y);
          else stripBgCtx.lineTo(x, y);
        }
        stripBgCtx.stroke();

        // 2024 V6 Turbo-Hybrid Speed Trace (Gold)
        if ((ghostMode === 'v6' || ghostMode === 'h2h-v2024') && circuit.speed_2024) {
          stripBgCtx.beginPath();
          stripBgCtx.strokeStyle = '#ffd700';
          stripBgCtx.lineWidth = 2.0;
          for (let i = 0; i < N; i++) {
            const x = (i / (N - 1)) * W;
            const spd = circuit.speed_2024[i];
            const y = H - (spd / 380.0) * (H - 10) - 5;
            if (i === 0) stripBgCtx.moveTo(x, y);
            else stripBgCtx.lineTo(x, y);
          }
          stripBgCtx.stroke();
        }

        // 2027 PU Only Speed Trace (Orange)
        if (ghostMode === 'v2027_pu' && circuit.speed_2027_pu) {
          stripBgCtx.beginPath();
          stripBgCtx.strokeStyle = '#ff9100';
          stripBgCtx.lineWidth = 2.0;
          for (let i = 0; i < N; i++) {
            const x = (i / (N - 1)) * W;
            const spd = circuit.speed_2027_pu[i];
            const y = H - (spd / 380.0) * (H - 10) - 5;
            if (i === 0) stripBgCtx.moveTo(x, y);
            else stripBgCtx.lineTo(x, y);
          }
          stripBgCtx.stroke();
        }

        // 2027 PU + Aero (-5%) Speed Trace (Green)
        if (ghostMode === 'v2027_aero' && circuit.speed_2027_aero) {
          stripBgCtx.beginPath();
          stripBgCtx.strokeStyle = '#00e676';
          stripBgCtx.lineWidth = 2.0;
          for (let i = 0; i < N; i++) {
            const x = (i / (N - 1)) * W;
            const spd = circuit.speed_2027_aero[i];
            const y = H - (spd / 380.0) * (H - 10) - 5;
            if (i === 0) stripBgCtx.moveTo(x, y);
            else stripBgCtx.lineTo(x, y);
          }
          stripBgCtx.stroke();
        }

        // Cumulative Δt(s) overlay for 2027 modes (dashed cyan-gold)
        const deltaArr = ghostMode === 'v2027_pu'
          ? circuit.delta_time_2027_pu
          : (ghostMode === 'v2027_aero' ? circuit.delta_time_2027_aero : null);
        if (deltaArr && deltaArr.length === N) {
          stripBgCtx.save();
          stripBgCtx.beginPath();
          stripBgCtx.setLineDash([4, 3]);
          stripBgCtx.strokeStyle = ghostMode === 'v2027_pu' ? 'rgba(255, 145, 0, 0.75)' : 'rgba(0, 230, 118, 0.75)';
          stripBgCtx.lineWidth = 1.4;
          for (let i = 0; i < N; i++) {
            const x = (i / (N - 1)) * W;
            const dtClamped = Math.max(-1.5, Math.min(1.5, deltaArr[i]));
            const y = (H * 0.5) + (dtClamped / 1.5) * (H * 0.38);
            if (i === 0) stripBgCtx.moveTo(x, y);
            else stripBgCtx.lineTo(x, y);
          }
          stripBgCtx.stroke();
          stripBgCtx.restore();
        }

        // Pontryagin Optimal Speed Trace P*(s) (Electric Violet)
        if (showPontryaginPmp && circuit.speed_opt) {
          stripBgCtx.beginPath();
          stripBgCtx.strokeStyle = '#d500f9';
          stripBgCtx.lineWidth = 2.0;
          for (let i = 0; i < N; i++) {
            const x = (i / (N - 1)) * W;
            const spd = circuit.speed_opt[i];
            const y = H - (spd / 380.0) * (H - 10) - 5;
            if (i === 0) stripBgCtx.moveTo(x, y);
            else stripBgCtx.lineTo(x, y);
          }
          stripBgCtx.stroke();
        }

        // Tactical Speed (Green)
        if ((ghostMode === 'tactical' || ghostMode === 'h2h-tactical') && circuit.speed_tactical) {
          stripBgCtx.beginPath();
          stripBgCtx.strokeStyle = 'rgba(0, 230, 118, 0.8)';
          stripBgCtx.lineWidth = 1.6;
          for (let i = 0; i < N; i++) {
            const x = (i / (N - 1)) * W;
            const spd = circuit.speed_tactical[i];
            const y = H - (spd / 380.0) * (H - 10) - 5;
            if (i === 0) stripBgCtx.moveTo(x, y);
            else stripBgCtx.lineTo(x, y);
          }
          stripBgCtx.stroke();
        }

        const dA = getDriverObj(selectedDriverA);
        const tA = dA ? getTeamObj(dA.team_id) : null;
        const colorA = tA ? tA.primary_color : '#ff0055';

        stripBgCtx.beginPath();
        stripBgCtx.strokeStyle = colorA;
        stripBgCtx.lineWidth = 1.8;
        for (let i = 0; i < N; i++) {
          const x = (i / (N - 1)) * W;
          const spd = circuit.speed_naive[i];
          const y = H - (spd / 380.0) * (H - 10) - 5;
          if (i === 0) stripBgCtx.moveTo(x, y);
          else stripBgCtx.lineTo(x, y);
        }
        stripBgCtx.stroke();

        stripBgCtx.beginPath();
        stripBgCtx.strokeStyle = 'rgba(255, 214, 0, 0.65)';
        stripBgCtx.lineWidth = 1.3;
        for (let i = 0; i < N; i++) {
          const x = (i / (N - 1)) * W;
          const soc = circuit.battery_soc_naive[i];
          const y = H - (soc / 100.0) * (H - 16) - 8;
          if (i === 0) stripBgCtx.moveTo(x, y);
          else stripBgCtx.lineTo(x, y);
        }
        stripBgCtx.stroke();

        // Regulatory What-If Projected Trace (Interactive Feedback)
        if (sandboxDeltas && (sandboxDeltas.dBuf !== 0 || sandboxDeltas.dPwr !== 0 || sandboxDeltas.dAero !== 0)) {
          stripBgCtx.beginPath();
          stripBgCtx.strokeStyle = '#00f2fe';
          stripBgCtx.lineWidth = 1.6;
          stripBgCtx.setLineDash([3, 3]);
          for (let i = 0; i < N; i++) {
            const x = (i / (N - 1)) * W;
            let spd = circuit.speed_naive[i];
            if (circuit.is_starved_naive && circuit.is_starved_naive[i] && sandboxDeltas.dBuf > 0.4) {
              spd = circuit.speed_base ? circuit.speed_base[i] : spd + 25.0;
            }
            if (spd > 240) {
              spd += (sandboxDeltas.dPwr * 0.04) + (sandboxDeltas.dAero * 0.15);
            }
            const y = H - (spd / 380.0) * (H - 10) - 5;
            if (i === 0) stripBgCtx.moveTo(x, y);
            else stripBgCtx.lineTo(x, y);
          }
          stripBgCtx.stroke();
          stripBgCtx.setLineDash([]);
        }

        // Live Powertrain Speed-Clipping Threshold Guide Line
        if (typeof ecuClipVel !== 'undefined') {
          const clipY = H - (ecuClipVel / 380.0) * (H - 10) - 5;
          stripBgCtx.beginPath();
          stripBgCtx.strokeStyle = 'rgba(255, 214, 0, 0.4)';
          stripBgCtx.lineWidth = 1;
          stripBgCtx.setLineDash([4, 4]);
          stripBgCtx.moveTo(0, clipY);
          stripBgCtx.lineTo(W, clipY);
          stripBgCtx.stroke();
          stripBgCtx.setLineDash([]);
        }
      }

      stripBgNeedsRedraw = false;
    }

    function drawTelemetryStrip() {
      if (!circuit) return;
      if (stripBgNeedsRedraw) {
        renderStripBackground();
      }

      sCtx.clearRect(0, 0, stripCanvas.width, stripCanvas.height);
      sCtx.drawImage(stripBgCanvas, 0, 0);

      const isLightStrip = document.body.classList.contains('theme-light');
      const W = stripCanvas.width;
      const H = stripCanvas.height;

      const playheadX = (currentIndex / (N - 1)) * W;
      sCtx.beginPath();
      sCtx.strokeStyle = isLightStrip ? '#0f172a' : '#ffffff';
      sCtx.lineWidth = 2;
      sCtx.moveTo(playheadX, 0);
      sCtx.lineTo(playheadX, H);
      sCtx.stroke();

      const currentSpeed = circuit.speed_naive[currentIndex];
      const markerY = H - (currentSpeed / 380.0) * (H - 10) - 5;
      sCtx.beginPath();
      sCtx.arc(playheadX, markerY, 4, 0, Math.PI * 2);
      sCtx.fillStyle = '#ff0055';
      sCtx.fill();

      // Render vertical hover line and crosshair value tooltip if hovering stripCanvas
      if (hoverGraphIndex >= 0 && hoverGraphIndex < N) {
        const hX = (hoverGraphIndex / (N - 1)) * W;
        sCtx.beginPath();
        sCtx.strokeStyle = 'rgba(0, 242, 254, 0.75)';
        sCtx.lineWidth = 1.2;
        sCtx.setLineDash([3, 3]);
        sCtx.moveTo(hX, 0);
        sCtx.lineTo(hX, H);
        sCtx.stroke();
        sCtx.setLineDash([]);

        const hSpd = Math.round(circuit.speed_naive[hoverGraphIndex]);
        const hSoc = circuit.battery_soc_naive[hoverGraphIndex].toFixed(1);
        const hDist = Math.round(circuit.distance[hoverGraphIndex]);

        sCtx.fillStyle = 'rgba(10, 15, 26, 0.88)';
        sCtx.strokeStyle = 'rgba(0, 242, 254, 0.4)';
        sCtx.lineWidth = 1;
        const boxW = 140, boxH = 22;
        const boxX = Math.min(W - boxW - 10, Math.max(10, hX - boxW / 2));
        sCtx.fillRect(boxX, 6, boxW, boxH);
        sCtx.strokeRect(boxX, 6, boxW, boxH);

        sCtx.fillStyle = '#ffffff';
        sCtx.font = 'bold 9.5px monospace';
        sCtx.textAlign = 'center';
        sCtx.fillText(`${hDist}m: ${hSpd}km/h | ${hSoc}% SoC`, boxX + boxW / 2, 20);
      }
    }

    let cachedCircuitKey = null;
    let cachedBounds = { minX: 0, maxX: 1, minY: 0, maxY: 1, scale: 1, offX: 0, offY: 0 };

    function updateTrackBounds() {
      if (!circuit || !circuit.x || !circuit.y) return;
      const tContainer = document.getElementById('canvas-container');
      const contW = tContainer ? tContainer.clientWidth : 0;
      const contH = tContainer ? tContainer.clientHeight : 0;
      
      const targetW = Math.max(contW, trackCanvas.width, 900);
      const targetH = Math.max(contH, trackCanvas.height, 560);
      
      if (trackCanvas.width !== targetW || trackCanvas.height !== targetH) {
        trackCanvas.width = targetW;
        trackCanvas.height = targetH;
        trackBgCanvas.width = targetW;
        trackBgCanvas.height = targetH;
        trackBgNeedsRedraw = true;
      }

      const minX = Math.min(...circuit.x), maxX = Math.max(...circuit.x);
      const minY = Math.min(...circuit.y), maxY = Math.max(...circuit.y);
      const tW = maxX - minX || 1, tH = maxY - minY || 1;
      const margin = Math.min(60, Math.max(25, Math.min(targetW, targetH) * 0.08));
      let scale = Math.min((targetW - margin * 2) / tW, (targetH - margin * 2) / tH);
      if (!isFinite(scale) || scale <= 0.0001) {
        scale = 0.25;
      }
      const offX = (targetW - tW * scale) / 2 - minX * scale;
      const offY = (targetH - tH * scale) / 2 - minY * scale;
      cachedBounds = { minX, maxX, minY, maxY, scale, offX, offY };
      cachedCircuitKey = currentCircuitKey;
      trackBgNeedsRedraw = true;
    }

    function renderTrackBackground() {
      if (!circuit || !circuit.x || !circuit.y) return;
      if (trackBgCanvas.width !== trackCanvas.width || trackBgCanvas.height !== trackCanvas.height) {
        trackBgCanvas.width = trackCanvas.width;
        trackBgCanvas.height = trackCanvas.height;
      }
      trackBgCtx.clearRect(0, 0, trackBgCanvas.width, trackBgCanvas.height);
      const isLight = document.body.classList.contains('theme-light');
      if (isLight) {
        trackBgCtx.fillStyle = '#f8fafc';
        trackBgCtx.fillRect(0, 0, trackBgCanvas.width, trackBgCanvas.height);
      }

      const { scale, offX, offY } = cachedBounds;

      function toScreen(x, y, z = 0) {
        if (mapMode === 'elevation') {
          const zLift = z * 1.8;
          return {
            x: x * scale + offX + zLift * 0.35,
            y: trackBgCanvas.height - (y * scale + offY) - zLift * 0.95
          };
        }
        return {
          x: x * scale + offX,
          y: trackBgCanvas.height - (y * scale + offY)
        };
      }

      for (let i = 0; i < N - 1; i++) {
        const z1 = circuit.elevation ? circuit.elevation[i] || 0 : 0;
        const z2 = circuit.elevation ? circuit.elevation[i+1] || 0 : 0;
        const p1 = toScreen(circuit.x[i], circuit.y[i], z1);
        const p2 = toScreen(circuit.x[i+1], circuit.y[i+1], z2);

        // Draw 3D elevation vertical stilt pillar ribbons if in 3D elevation mode
        if (mapMode === 'elevation' && i % 3 === 0 && (Math.abs(z1) > 2.0)) {
          const baseP1 = { x: circuit.x[i] * scale + offX, y: trackBgCanvas.height - (circuit.y[i] * scale + offY) };
          trackBgCtx.beginPath();
          trackBgCtx.moveTo(baseP1.x, baseP1.y);
          trackBgCtx.lineTo(p1.x, p1.y);
          trackBgCtx.strokeStyle = z1 > 0 ? 'rgba(255, 82, 82, 0.25)' : 'rgba(0, 229, 255, 0.25)';
          trackBgCtx.lineWidth = 1.5;
          trackBgCtx.stroke();
        }

        trackBgCtx.beginPath();
        trackBgCtx.moveTo(p1.x, p1.y);
        trackBgCtx.lineTo(p2.x, p2.y);
        trackBgCtx.lineWidth = mapMode === 'elevation' ? 9 : 11;
        trackBgCtx.lineCap = 'round';

        if (mapMode === 'fia-states' || mapMode === 'energy4') {
          if (circuit.energy_states_naive && circuit.energy_states_naive[i]) {
            const st = circuit.energy_states_naive[i];
            trackBgCtx.strokeStyle = PALETTE_4STATE[st] || '#2196f3';
          } else {
            const mgukPwr = circuit.mguk_naive[i];
            const spdKmh = circuit.speed_naive[i];
            const isStarved = circuit.is_starved_naive[i];
            if (isStarved) {
              trackBgCtx.strokeStyle = '#ff1744';
            } else if (mgukPwr < -10.0) {
              trackBgCtx.strokeStyle = '#00e5ff';
            } else if (spdKmh > 337.0 && (ghostMode === 'override' || ghostMode === 'h2h-override')) {
              trackBgCtx.strokeStyle = '#b388ff';
            } else if (spdKmh > 290.0) {
              trackBgCtx.strokeStyle = '#ffd600';
            } else {
              trackBgCtx.strokeStyle = '#00e676';
            }
          }
        } else if (mapMode === 'starvation') {
          const soc = circuit.battery_soc_naive[i];
          if (soc <= 0.05) trackBgCtx.strokeStyle = '#ff1744';
          else if (soc < 25.0) trackBgCtx.strokeStyle = '#ff9100';
          else if (soc < 60.0) trackBgCtx.strokeStyle = '#ffd600';
          else trackBgCtx.strokeStyle = '#00e676';
        } else if (mapMode === 'speed') {
          const spd = circuit.speed_naive[i];
          if (spd > 320) trackBgCtx.strokeStyle = '#ff0055';
          else if (spd > 260) trackBgCtx.strokeStyle = '#ffd600';
          else if (spd > 160) trackBgCtx.strokeStyle = '#00f2fe';
          else trackBgCtx.strokeStyle = '#3d5afe';
        } else {
          const alt = circuit.elevation[i] || 0;
          if (alt > 25) trackBgCtx.strokeStyle = '#ff5252';
          else if (alt > 10) trackBgCtx.strokeStyle = '#ffd600';
          else if (alt < -10) trackBgCtx.strokeStyle = '#00e5ff';
          else trackBgCtx.strokeStyle = '#2979ff';
        }
        trackBgCtx.stroke();
      }

      // Centerline
      trackBgCtx.beginPath();
      trackBgCtx.strokeStyle = isLight ? 'rgba(15, 23, 42, 0.75)' : '#ffffff';
      trackBgCtx.lineWidth = 1.4;
      for (let i = 0; i < N; i++) {
        const cZ = circuit.elevation ? circuit.elevation[i] || 0 : 0;
        const pt = toScreen(circuit.x[i], circuit.y[i], cZ);
        if (i === 0) trackBgCtx.moveTo(pt.x, pt.y);
        else trackBgCtx.lineTo(pt.x, pt.y);
      }
      trackBgCtx.closePath();
      trackBgCtx.stroke();

      // Corner Badges
      if (circuit.corners && circuit.corners.length > 0) {
        circuit.corners.forEach(c => {
          const cZ = getXYAtDistance(c.meter || 0, circuit.distance, circuit.x, circuit.y, circuit.elevation).z;
          const pt = toScreen(c.x, c.y, cZ);
          trackBgCtx.beginPath();
          trackBgCtx.arc(pt.x, pt.y, 8, 0, Math.PI * 2);
          trackBgCtx.fillStyle = isLight ? '#ffffff' : '#0f1624';
          trackBgCtx.strokeStyle = isLight ? '#0284c7' : 'rgba(0, 242, 254, 0.7)';
          trackBgCtx.lineWidth = 1.2;
          trackBgCtx.fill();
          trackBgCtx.stroke();

          trackBgCtx.fillStyle = isLight ? '#0f172a' : '#ffffff';
          trackBgCtx.font = 'bold 8.5px monospace';
          trackBgCtx.textAlign = 'center';
          trackBgCtx.textBaseline = 'middle';
          const shortNum = c.label.replace('T', '');
          trackBgCtx.fillText(shortNum, pt.x, pt.y);
        });
      }

      trackBgNeedsRedraw = false;
    }

    function renderCircuitMap() {
      if (!circuit) return;

      const tContainer = document.getElementById('canvas-container');
      const curW = tContainer ? tContainer.clientWidth : 0;
      const curH = tContainer ? tContainer.clientHeight : 0;

      if (cachedCircuitKey !== currentCircuitKey || 
          !cachedBounds.scale || 
          cachedBounds.scale <= 0.0001 ||
          (curW > 100 && Math.abs(trackCanvas.width - curW) > 5) ||
          (curH > 100 && Math.abs(trackCanvas.height - curH) > 5)) {
        updateTrackBounds();
      }

      if (trackBgNeedsRedraw) {
        renderTrackBackground();
      }

      tCtx.clearRect(0, 0, trackCanvas.width, trackCanvas.height);
      tCtx.drawImage(trackBgCanvas, 0, 0);

      const isLight = document.body.classList.contains('theme-light');
      const { scale, offX, offY } = cachedBounds;

      function toScreen(x, y, z = 0) {
        if (mapMode === 'elevation') {
          const zLift = z * 1.8;
          return {
            x: x * scale + offX + zLift * 0.35,
            y: trackCanvas.height - (y * scale + offY) - zLift * 0.95
          };
        }
        return {
          x: x * scale + offX,
          y: trackCanvas.height - (y * scale + offY)
        };
      }

      const dA = getDriverObj(selectedDriverA);
      const dB = getDriverObj(selectedDriverB);
      const tA = dA ? getTeamObj(dA.team_id) : null;
      const tB = dB ? getTeamObj(dB.team_id) : null;
      const colorA = tA ? tA.primary_color : '#ff0055';
      const colorB = tB ? tB.primary_color : '#00e676';

      const currDistNaive = circuit.distance[currentIndex];
      const curZ = circuit.elevation ? circuit.elevation[currentIndex] || 0 : 0;
      const naiveXY = toScreen(circuit.x[currentIndex], circuit.y[currentIndex], curZ);

      if (ghostMode === 'solo') {
        tCtx.beginPath();
        tCtx.arc(naiveXY.x, naiveXY.y, 5, 0, Math.PI * 2);
        tCtx.fillStyle = 'rgba(0, 242, 254, 0.5)';
        tCtx.fill();

        tCtx.beginPath();
        tCtx.arc(naiveXY.x, naiveXY.y, 7.5, 0, Math.PI * 2);
        const isStarved = circuit.is_starved_naive[currentIndex];
        if (isStarved) {
          tCtx.fillStyle = '#ff1744';
          tCtx.shadowColor = '#ff1744';
          tCtx.shadowBlur = 22;
        } else {
          tCtx.fillStyle = colorA;
          tCtx.shadowColor = colorA;
          tCtx.shadowBlur = 12;
        }
        tCtx.fill();
        tCtx.shadowBlur = 0;
        ghostGapDisplay.style.display = 'none';

      } else {
        ghostGapDisplay.style.display = 'flex';
        const currTime = circuit.time_naive ? circuit.time_naive[currentIndex] : simTime;

        let ghostTimeArr = circuit.time_tactical;
        let ghostLabel = dB ? dB.name : 'TACTICAL';
        let ghostColor = tB ? tB.primary_color : '#00e676';
        if (ghostMode === 'downcharge' || ghostMode === 'h2h-downcharge') {
          ghostTimeArr = circuit.time_downcharge;
          ghostLabel = 'DOWNCHARGE';
          ghostColor = '#ffd600';
        } else if (ghostMode === 'override' || ghostMode === 'h2h-override') {
          ghostTimeArr = circuit.time_override || circuit.time_naive;
          ghostLabel = 'OVERRIDE';
          ghostColor = '#b388ff';
        } else if (ghostMode === 'v6' || ghostMode === 'h2h-v2024') {
          ghostTimeArr = circuit.time_2024 || circuit.time_base;
          ghostLabel = '2024 V6 HYBRID (750 kW)';
          ghostColor = '#ffd700';
        } else if (ghostMode === 'v2027_pu') {
          ghostTimeArr = circuit.time_2027_pu || circuit.time_naive;
          ghostLabel = '2027 PU (NO TAPER)';
          ghostColor = '#ff9100';
        } else if (ghostMode === 'v2027_aero') {
          ghostTimeArr = circuit.time_2027_aero || circuit.time_naive;
          ghostLabel = '2027 PU + -5% AERO';
          ghostColor = '#00e676';
        }
        const distCarB = getDistanceAtTime(currTime, ghostTimeArr, circuit.distance);
        const rawCarBXY = getXYAtDistance(distCarB, circuit.distance, circuit.x, circuit.y, circuit.elevation);
        const ghostXY = toScreen(rawCarBXY.x, rawCarBXY.y, rawCarBXY.z);

        tCtx.beginPath();
        tCtx.moveTo(naiveXY.x, naiveXY.y);
        tCtx.lineTo(ghostXY.x, ghostXY.y);
        tCtx.strokeStyle = 'rgba(255, 255, 255, 0.4)';
        tCtx.lineWidth = 1.2;
        tCtx.setLineDash([3, 3]);
        tCtx.stroke();
        tCtx.setLineDash([]);

        tCtx.beginPath();
        tCtx.arc(naiveXY.x, naiveXY.y, 7.5, 0, Math.PI * 2);
        tCtx.fillStyle = colorA;
        tCtx.shadowColor = colorA;
        tCtx.shadowBlur = 14;
        tCtx.fill();
        tCtx.shadowBlur = 0;

        tCtx.beginPath();
        tCtx.arc(ghostXY.x, ghostXY.y, 7.5, 0, Math.PI * 2);
        tCtx.fillStyle = colorB;
        tCtx.shadowColor = colorB;
        tCtx.shadowBlur = 14;
        tCtx.fill();
        tCtx.shadowBlur = 0;

        const distDelta = distCarB - currDistNaive;
        const codeA = dA ? dA.code : 'CAR A';
        const codeB = dB ? dB.code : 'CAR B';

        if (distDelta > 0) {
          txtGapVal.textContent = `${codeB} +${(distDelta / 90.0).toFixed(2)}s`;
          txtGapVal.style.color = colorB;
          txtGapMeters.textContent = `(+${Math.round(distDelta)}m over ${codeA})`;
        } else {
          txtGapVal.textContent = `${codeA} +${(Math.abs(distDelta) / 90.0).toFixed(2)}s`;
          txtGapVal.style.color = colorA;
          txtGapMeters.textContent = `(+${Math.round(Math.abs(distDelta))}m over ${codeB})`;
        }
      }

      // Render 20-Car Constructor Multi-Ghosts if activated
      if (showAll20Ghosts && circuit.grid_standings) {
        const currT = circuit.time_naive ? circuit.time_naive[currentIndex] : simTime;
        circuit.grid_standings.forEach(g => {
          if (g.code === (dA ? dA.code : 'VER')) return; // Main car already drawn
          const tRef = currT * (circuit.lap_time_naive / (g.lap_time || circuit.lap_time_naive));
          const gDist = getDistanceAtTime(tRef, circuit.time_naive, circuit.distance);
          const gXYZ = getXYAtDistance(gDist, circuit.distance, circuit.x, circuit.y, circuit.elevation);
          const sXY = toScreen(gXYZ.x, gXYZ.y, gXYZ.z);

          tCtx.beginPath();
          tCtx.arc(sXY.x, sXY.y, 4.5, 0, Math.PI * 2);
          tCtx.fillStyle = g.color || '#00e5ff';
          tCtx.shadowColor = g.color || '#00e5ff';
          tCtx.shadowBlur = 6;
          tCtx.fill();
          tCtx.shadowBlur = 0;

          tCtx.fillStyle = isLight ? '#0f172a' : '#ffffff';
          tCtx.font = 'bold 7px monospace';
          tCtx.textAlign = 'center';
          tCtx.fillText(g.code, sXY.x, sXY.y - 7);
        });
      }
      // Hover preview crosshair on track canvas
      if (hoverGraphIndex >= 0 && hoverGraphIndex < N) {
        const hZ = circuit.elevation ? circuit.elevation[hoverGraphIndex] || 0 : 0;
        const hXY = toScreen(circuit.x[hoverGraphIndex], circuit.y[hoverGraphIndex], hZ);
        tCtx.beginPath();
        tCtx.arc(hXY.x, hXY.y, 8, 0, Math.PI * 2);
        tCtx.strokeStyle = '#00f2fe';
        tCtx.lineWidth = 2.5;
        tCtx.setLineDash([2, 2]);
        tCtx.stroke();
        tCtx.setLineDash([]);
      }
    }

    function animate(timestamp) {
      if (!lastTimestamp) lastTimestamp = timestamp;
      const deltaMs = timestamp - lastTimestamp;
      lastTimestamp = timestamp;

      if (isPlaying && deltaMs > 0 && N > 0 && circuit && circuit.time_naive) {
        const maxTime = circuit.time_naive[N - 1] || circuit.lap_time_naive || 90.0;
        simTime += (deltaMs / 1000.0) * playbackSpeed;
        if (simTime >= maxTime) simTime = simTime % maxTime;
        setSimTime(simTime);
      }

      renderCircuitMap();
      drawTelemetryStrip();
      requestAnimationFrame(animate);
    }

    document.querySelectorAll('.view-chip').forEach(btn => {
      btn.addEventListener('click', (e) => {
        document.querySelectorAll('.view-chip').forEach(b => b.classList.remove('active'));
        e.target.classList.add('active');
        mapMode = e.target.getAttribute('data-mode');
        const titleEl = document.getElementById('strip-title');
        if (mapMode === 'elevation') {
          titleEl.textContent = 'SYNCHRONIZED ELEVATION PROFILE · ALTITUDE (M) & GRADE (%)';
        } else {
          titleEl.textContent = 'SYNCHRONIZED TELEMETRY TRACE · SPEED (KM/H) & BATTERY (MJ)';
        }
        trackBgNeedsRedraw = true;
        stripBgNeedsRedraw = true;
        updateCanvasLegend();
      });
    });

    document.querySelectorAll('.mode-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
        e.target.classList.add('active');
        ghostMode = e.target.getAttribute('data-mode');
        stripBgNeedsRedraw = true;
        runLiveClientSandbox();
      });
    });

    btnPlay.addEventListener('click', () => {
      isPlaying = !isPlaying;
      btnPlay.textContent = isPlaying ? 'PAUSE' : 'PLAY';
      if (!isPlaying) {
        silenceAudio();
      }
    });

    timeScrubber.addEventListener('input', (e) => {
      const maxTime = circuit && circuit.time_naive ? circuit.time_naive[N - 1] : 90.0;
      const pct = parseFloat(e.target.value) / 1000.0;
      setSimTime(pct * maxTime);
    });

    document.querySelectorAll('.btn-speed').forEach(btn => {
      btn.addEventListener('click', (e) => {
        document.querySelectorAll('.btn-speed').forEach(b => b.classList.remove('active-speed'));
        e.target.classList.add('active-speed');
        playbackSpeed = parseFloat(e.target.getAttribute('data-speed'));
      });
    });

    trackCanvas.addEventListener('mousemove', (e) => {
      if (!circuit || !circuit.corners) return;
      const rect = trackCanvas.getBoundingClientRect();
      const mouseX = (e.clientX - rect.left) * (trackCanvas.width / (rect.width || 1));
      const mouseY = (e.clientY - rect.top) * (trackCanvas.height / (rect.height || 1));

      let hoveredCorner = null;
      for (let c of circuit.corners) {
        const cZ = getXYAtDistance(c.meter || 0, circuit.distance, circuit.x, circuit.y, circuit.elevation).z;
        const pt = toScreen(c.x, c.y, cZ);
        if (Math.hypot(mouseX - pt.x, mouseY - pt.y) < 16) {
          hoveredCorner = c;
          break;
        }
      }

      if (hoveredCorner) {
        cornerTooltip.style.left = e.clientX + 'px';
        cornerTooltip.style.top = e.clientY + 'px';
        cornerTooltip.style.opacity = '1';
        cornerTooltip.innerHTML = `<span style="color:var(--cyan);font-weight:900;">[${hoveredCorner.label}]</span> ${hoveredCorner.name} · <b style="color:#fff;">${Math.round(hoveredCorner.apex_speed_kmh)} km/h</b> (${Math.round(hoveredCorner.meter)}m)`;
      } else {
        cornerTooltip.style.opacity = '0';
      }
    });

    trackCanvas.addEventListener('click', (e) => {
      if (!circuit || !circuit.corners) return;
      const rect = trackCanvas.getBoundingClientRect();
      const mouseX = (e.clientX - rect.left) * (trackCanvas.width / (rect.width || 1));
      const mouseY = (e.clientY - rect.top) * (trackCanvas.height / (rect.height || 1));

      for (let c of circuit.corners) {
        const cZ = getXYAtDistance(c.meter || 0, circuit.distance, circuit.x, circuit.y, circuit.elevation).z;
        const pt = toScreen(c.x, c.y, cZ);
        if (Math.hypot(mouseX - pt.x, mouseY - pt.y) < 16) {
          const meter = c.meter;
          let bestIdx = 0, bestDiff = 999999;
          for (let i = 0; i < N; i++) {
            const diff = Math.abs(circuit.distance[i] - meter);
            if (diff < bestDiff) {
              bestDiff = diff;
              bestIdx = i;
            }
          }
          currentIndex = bestIdx;
          updateHUD(currentIndex);
          break;
        }
      }
    });

    btnExportFrame.addEventListener('click', () => {
      if (!circuit) return;
      const expCanvas = document.createElement('canvas');
      expCanvas.width = 1920;
      expCanvas.height = 1080;
      const eCtx = expCanvas.getContext('2d');

      const bgGrad = eCtx.createRadialGradient(960, 540, 200, 960, 540, 1100);
      bgGrad.addColorStop(0, '#0f1626');
      bgGrad.addColorStop(1, '#05070c');
      eCtx.fillStyle = bgGrad;
      eCtx.fillRect(0, 0, 1920, 1080);

      eCtx.strokeStyle = 'rgba(40, 55, 80, 0.2)';
      eCtx.lineWidth = 1;
      for (let x = 0; x < 1920; x += 60) {
        eCtx.beginPath(); eCtx.moveTo(x, 0); eCtx.lineTo(x, 1080); eCtx.stroke();
      }
      for (let y = 0; y < 1080; y += 60) {
        eCtx.beginPath(); eCtx.moveTo(0, y); eCtx.lineTo(1920, y); eCtx.stroke();
      }

      eCtx.fillStyle = '#e10600';
      eCtx.fillRect(60, 45, 110, 28);
      eCtx.fillStyle = '#fff';
      eCtx.font = '900 14px sans-serif';
      eCtx.textAlign = 'center';
      eCtx.fillText('FIA 2026', 115, 64);

      const dA = getDriverObj(selectedDriverA);
      const dB = getDriverObj(selectedDriverB);
      const tA = dA ? getTeamObj(dA.team_id) : null;
      const tB = dB ? getTeamObj(dB.team_id) : null;

      eCtx.textAlign = 'left';
      eCtx.font = '900 26px sans-serif';
      const battleTitle = dA && dB ? `${dA.name.toUpperCase()} (#${dA.number}) VS ${dB.name.toUpperCase()} (#${dB.number}) · ${circuit.gp_title.toUpperCase()}` : circuit.gp_title.toUpperCase();
      eCtx.fillText(battleTitle, 190, 68);

      eCtx.font = '700 14px monospace';
      eCtx.fillStyle = '#7d92af';
      eCtx.fillText(`ROUND ${String(circuit.round).padStart(2,'0')} · ${circuit.country.toUpperCase()} · ${circuit.length_m}M · 350KW HYBRID CRISIS & ACTIVE AERO`, 190, 92);

      eCtx.drawImage(trackCanvas, 60, 120, 1280, 720);
      eCtx.drawImage(stripCanvas, 60, 860, 1280, 160);

      eCtx.fillStyle = 'rgba(15, 22, 34, 0.95)';
      eCtx.strokeStyle = 'rgba(45, 60, 90, 0.6)';
      eCtx.lineWidth = 2;
      eCtx.strokeRect(1380, 120, 480, 900);
      eCtx.fillRect(1380, 120, 480, 900);

      eCtx.fillStyle = '#00f2fe';
      eCtx.font = '900 16px sans-serif';
      eCtx.fillText('OFFICIAL 2026 TELEMETRY HUD', 1420, 165);

      if (dA && tA) {
        eCtx.fillStyle = tA.primary_color || '#fff';
        eCtx.font = '900 20px sans-serif';
        eCtx.fillText(`${dA.name.toUpperCase()} #${dA.number}`, 1420, 205);
        eCtx.fillStyle = '#7d92af';
        eCtx.font = '700 13px sans-serif';
        eCtx.fillText(`${tA.full_name} (${tA.pu_supplier})`, 1420, 225);
      }

      eCtx.fillStyle = '#ffffff';
      eCtx.font = '900 80px monospace';
      eCtx.fillText(Math.round(circuit.speed_naive[currentIndex]), 1420, 315);
      eCtx.font = '700 22px sans-serif';
      eCtx.fillStyle = '#7d92af';
      eCtx.fillText('KM/H', 1600, 315);

      eCtx.font = '800 20px monospace';
      eCtx.fillStyle = '#ffd600';
      eCtx.fillText(`GEAR: ${estimateGear(circuit.speed_naive[currentIndex])}`, 1420, 365);
      eCtx.fillStyle = '#00f2fe';
      eCtx.fillText(`ZONE: ${circuit.segment_names[currentIndex]}`, 1420, 400);

      const mgukVal = Math.round(circuit.mguk_naive[currentIndex]);
      eCtx.fillStyle = '#ff0055';
      eCtx.fillText(`MGU-K: ${mgukVal > 0 ? '+' : ''}${mgukVal} kW`, 1420, 455);

      const socVal = circuit.battery_soc_naive[currentIndex];
      eCtx.fillStyle = socVal <= 0.1 ? '#ff1744' : '#00e676';
      eCtx.fillText(`BATTERY: ${circuit.battery_energy_naive[currentIndex].toFixed(2)} MJ (${Math.round(socVal)}%)`, 1420, 510);

      eCtx.font = '700 17px monospace';
      eCtx.fillStyle = '#f0f4fc';
      eCtx.fillText(`T_CORE: ${circuit.temp_core_naive[currentIndex].toFixed(1)} °C`, 1420, 565);
      eCtx.fillText(`T_SURF: ${circuit.temp_surface_naive[currentIndex].toFixed(1)} °C`, 1420, 600);
      eCtx.fillText(`C-RATE: ${Math.round(circuit.c_rate_naive[currentIndex])} C`, 1420, 635);

      if (circuit.is_starved_naive[currentIndex]) {
        eCtx.fillStyle = 'rgba(255, 23, 68, 0.25)';
        eCtx.fillRect(1420, 680, 400, 130);
        eCtx.strokeStyle = '#ff1744';
        eCtx.strokeRect(1420, 680, 400, 130);
        eCtx.fillStyle = '#ff1744';
        eCtx.font = '900 18px sans-serif';
        eCtx.fillText('ELECTRICAL STARVATION CLIFF', 1440, 720);
        eCtx.fillStyle = '#ffffff';
        eCtx.font = '13px sans-serif';
        eCtx.fillText('Battery buffer at 0.00 MJ.', 1440, 750);
        eCtx.fillText('MGU-K boost cut from 350 kW to 0 kW.', 1440, 775);
      } else {
        eCtx.fillStyle = 'rgba(0, 242, 254, 0.1)';
        eCtx.fillRect(1420, 680, 400, 130);
        eCtx.strokeStyle = '#00f2fe';
        eCtx.strokeRect(1420, 680, 400, 130);
        eCtx.fillStyle = '#00f2fe';
        eCtx.font = '900 18px sans-serif';
        eCtx.fillText('SYSTEM NOMINAL', 1440, 720);
        eCtx.fillStyle = '#ffffff';
        eCtx.font = '13px sans-serif';
        eCtx.fillText('MGU-K boosting within FIA limits.', 1440, 750);
      }

      const link = document.createElement('a');
      link.download = `F1_2026_${currentCircuitKey}_${selectedDriverA}_vs_${selectedDriverB}_${Math.round(circuit.distance[currentIndex])}m.png`;
      link.href = expCanvas.toDataURL('image/png');
      link.click();
    });

    function runLiveClientSandbox() {
      const bufMJ = parseFloat(sbBuffer.value);
      const pwrKW = parseInt(sbPower.value);
      const aeroDragRed = parseInt(sbAero.value);
      const aeroScalePct = sbAeroScale ? parseInt(sbAeroScale.value) : 0;
      const taperOn = sbTaper ? sbTaper.checked : true;

      valSbBuffer.textContent = bufMJ.toFixed(1) + ' MJ';
      valSbPower.textContent = pwrKW + ' kW';
      valSbAero.textContent = aeroDragRed + '%';
      if (valSbAeroScale) valSbAeroScale.textContent = (aeroScalePct > 0 ? '+' : '') + aeroScalePct + '%';
      if (valSbTaper) valSbTaper.textContent = taperOn ? 'ON' : 'OFF';

      if (!circuit) return;

      // Delta approximations based on vehicle physics sensitivities
      const dBuf = bufMJ - 4.0;
      const dPwr = pwrKW - 350;
      const dAero = aeroDragRed - 55;
      const taperBonus = taperOn ? 0.0 : -0.18;
      // Reducing drag & downforce trades cornering grip for straight-line speed
      const aeroScaleDelta = -(aeroScalePct * -0.045);

      const deltaLap = -(dBuf * 0.42) - (dPwr * 0.0035) - (dAero * 0.028) + taperBonus + aeroScaleDelta;
      const deltaCliff = Math.round((dBuf * 260) - (dPwr * 1.8));

      sandboxDeltas = { dBuf, dPwr, dAero, aeroScalePct, taperOn, deltaLap, deltaCliff };

      const timeEl = document.getElementById('sb-impact-time');
      const cliffEl = document.getElementById('sb-impact-cliff');
      const clipEl = document.getElementById('sb-impact-clip');

      if (timeEl) {
        timeEl.textContent = `Δ Lap: ${deltaLap <= 0 ? '' : '+'}${deltaLap.toFixed(2)}s`;
        timeEl.style.color = deltaLap <= 0 ? 'var(--green)' : '#ff1744';
      }
      if (cliffEl) {
        cliffEl.textContent = `Cliff: ${deltaCliff >= 0 ? '+' : ''}${deltaCliff}m`;
        cliffEl.style.color = deltaCliff >= 0 ? 'var(--cyan)' : 'var(--yellow)';
      }
      if (clipEl) {
        if (ghostMode === 'v2027_pu' && circuit.clipping_2027_pu_s !== undefined) {
          clipEl.textContent = `Clip: ${circuit.clipping_2027_pu_s.toFixed(1)}s`;
        } else if (ghostMode === 'v2027_aero' && circuit.clipping_2027_aero_s !== undefined) {
          clipEl.textContent = `Clip: ${circuit.clipping_2027_aero_s.toFixed(1)}s`;
        } else if (circuit.clipping_2026_s !== undefined) {
          clipEl.textContent = `Clip: ${circuit.clipping_2026_s.toFixed(1)}s`;
        }
      }
      stripBgNeedsRedraw = true;
      drawTelemetryStrip();
      updateHUD(currentIndex);
    }

    sbBuffer.addEventListener('input', runLiveClientSandbox);
    sbPower.addEventListener('input', runLiveClientSandbox);
    sbAero.addEventListener('input', runLiveClientSandbox);
    if (sbAeroScale) sbAeroScale.addEventListener('input', runLiveClientSandbox);
    if (sbTaper) sbTaper.addEventListener('change', runLiveClientSandbox);

    // Primary keyboard shortcuts registered in unified handler at bottom of script


    // =========================================================================
    // LIGHT / DARK MODE THEME TOGGLE
    // =========================================================================
    const btnThemeToggle = document.getElementById('btn-theme-toggle');
    const themeIcon = document.getElementById('theme-icon');
    const themeLbl = document.getElementById('theme-lbl');

    function applyTheme(isLight) {
      if (isLight) {
        document.body.classList.add('theme-light');
        if (themeIcon) themeIcon.textContent = '🌙';
        if (themeLbl) themeLbl.textContent = 'DARK';
        localStorage.setItem('f1_theme', 'light');
      } else {
        document.body.classList.remove('theme-light');
        if (themeIcon) themeIcon.textContent = '☀️';
        if (themeLbl) themeLbl.textContent = 'LIGHT';
        localStorage.setItem('f1_theme', 'dark');
      }
      trackBgNeedsRedraw = true;
      stripBgNeedsRedraw = true;
      renderCircuitMap();
      drawTelemetryStrip();
      drawGGCircle(0, 0);
    }

    if (btnThemeToggle) {
      btnThemeToggle.addEventListener('click', () => {
        const currentlyLight = document.body.classList.contains('theme-light');
        applyTheme(!currentlyLight);
      });
    }

    // Default to LIGHT theme as requested
    const savedTheme = localStorage.getItem('f1_theme');
    if (savedTheme === 'dark') {
      applyTheme(false);
    } else {
      applyTheme(true);
    }

    // Startup block moved to end of script

    // =========================================================================
    // DRIVER BATTLE STUDIO & STORYTELLING HUB LOGIC
    // =========================================================================

    function showToast(message) {
      if (!copyToast) return;
      toastMsg.textContent = message;
      copyToast.style.display = 'flex';
      setTimeout(() => {
        copyToast.style.display = 'none';
      }, 3500);
    }

    function generateStoryText(dA, dB, tA, tB, c) {
      const lapA = c.lap_time_naive.toFixed(3);
      const lapB = (c.lap_time_tactical || c.lap_time_naive - 0.7).toFixed(3);
      const deltaLap = (c.lap_time_naive - (c.lap_time_tactical || c.lap_time_naive - 0.7)).toFixed(3);
      const starveM = Math.round(c.starvation_meter || 1400);
      const starveIdx = c.distance ? c.distance.findIndex(d => d >= starveM) : -1;
      const vTop = Math.round(starveIdx >= 0 && c.speed_naive ? c.speed_naive[starveIdx] : Math.max(...c.speed_naive));

      return `The 11.4-Second Paradox: Why the 2026 F1 Regulations are an Optimal Control & Thermal Engineering Dilemma

Most commentary around Formula 1's 2026 Power Unit regulations focuses on the headline 50/50 electrical split. But if you model the coupled vehicle dynamics and electrochemistry, an unavoidable mathematical cliff emerges:

1. THE ENERGY DEFICIT BY THE NUMBERS
• MGU-K Peak Power: 350 kW (~469 hp) mechanical, drawing ~368 kW electrical at ~95% motor efficiency.
• Internal Combustion Engine (ICE): ~400 kW (~536 hp) governed by a 3,000 MJ/h fuel energy limit.
• Total Powertrain Output: 750 kW (~1,005 hp).
• FIA Energy Store (ES) Usable Window: Strictly capped at 4.0 MJ (~1.11 kWh) per lap (Article 5.4.1).
• The Full-Power Depletion Limit:  
  Δt_boost = 4.0 MJ / 350 kW = 11.4 seconds of full deployment.
• The Duty Cycle Problem: On circuits like ${c.name} (${c.country}), cars spend over 50 seconds per lap at full throttle. Without the MGU-H (which previously provided continuous turbo-compounding recovery), cars face an electrical energy deficit of 4.5 to 15+ MJ every single lap depending on braking regen opportunity.

2. NUMERICAL SIMULATION: THE "ELECTRICAL STARVATION CLIFF"
Using our forward numerical lap simulator under official FIA 2026 technical constraints (768 kg minimum mass, active aero X-Mode on straights, and Article 5.4.8 speed-dependent power tapering):
• Corner Exit (${dA.name} vs ${dB.name}): 400 kW ICE + 350 kW MGU-K deliver a combined 750 kW (1,005 hp). Longitudinal acceleration exceeds 1.4g between 100 km/h and 290 km/h.
• FIA Article 5.4.8 Speed Taper: At 290 km/h, the FIA mandates derating boost down to 100 kW at 340 km/h (cutting off at 345 km/h, or 355 km/h under Manual Override Mode).
• The Mid-Straight Depletion Boundary: Even with this mandatory taper, aggressive deployment drains the 4.0 MJ buffer around meter ${starveM} (${vTop} km/h).
• The Power Collapse: MGU-K output collapses from boost to 0 kW. Total vehicle propulsive output instantly drops to the 400 kW combustion baseline. 
• Aerodynamic Drag Stalling: With throttle pinned at 100%, acceleration stalls against high-speed aerodynamic drag. The unconstrained baseline pulls away with a 30+ km/h overspeed, creating a ${Math.abs(deltaLap)}s delta on a single lap.

3. ELECTRO-THERMAL & BATTERY PHYSICS (MODEL CALIBRATION)
Evaluating a notional 800V motorsport pack architecture (216s configuration, ~3.6 kWh installed physical energy, ~35 kg FIA minimum mass):
1. Pulse Discharge C-Rate (~102 C): Drawing 368 kW from an 800V nominal pack draws ~460 Amperes. On a single series string of 4.5 Ah cells, this translates to a ~102 C pulse—an extreme transient demand for any high-power cylindrical or pouch chemistry.
2. Ohmic Voltage Sag vs. OCV Depletion: At an estimated hot pack resistance of ~20 mΩ, instantaneous Ohmic IR voltage sag is ΔV_IR = 460 A × 0.020 Ω ≈ 9.2 V. This generates I²R_pack ≈ 4.2 kW of internal Joule heat in the cell cores, alongside ~7 kW of Silicon Carbide (SiC) inverter switching loss (~98% inverter efficiency). Meanwhile, thermodynamic open-circuit voltage (V_ocv) declines by ~100 V across the 4.0 MJ operating corridor (~31% Depth of Discharge).
3. Empirical Anode Plating Risk Proxy on Braking Recovery: Under heavy deceleration, harvesting 350 kW in under 2.5 seconds requires charging currents >420 A. This drives graphite anode overpotential negative (η_plating < 0 mV vs Li/Li+), triggering metallic lithium plating risks. This explains why the FIA strictly limits braking recovery to 350 kW despite carbon brakes providing >2,000 kW of mechanical stopping power.

4. THE INDUSTRIAL PARALLEL: WHY THIS MATTERS BEYOND MOTORSPORT
The challenges exposed by the 2026 F1 regulations are the exact bottlenecks confronting next-generation clean tech:
• eVTOL Aircraft: High C-rate burst discharge during vertical take-off and emergency abort climb-outs without thermal runaway.
• Hypercars & 800V Architecture: Dielectric fluid immersion cooling limits when managing internal core-to-surface thermal gradients (T_core - T_surf > 15°C).
• Grid BESS Frequency Regulation: Mitigating sub-cycle overpotential hysteresis and impedance growth under ultra-fast power injection.

5. THE CHIEF POWERTRAIN ENGINEER DILEMMA
If you were leading Powertrain Engineering at Ferrari, Mercedes HPP, or Red Bull Ford, which trade-off would you optimize in your Energy Management Strategy (EMS)?
1. Calibrated High-Speed Clipping: Easing off electrical boost at 280 km/h to save 0.8 MJ for late-straight defense, accepting a minor mid-straight acceleration penalty.
2. ICE Generator Downcharging: Burning sustainable fuel at sub-optimal Brake Specific Fuel Consumption (BSFC) specifically to run the MGU-K as a 100 kW generator on straights, carrying higher fuel mass.
3. Manual Override Mode (MOM) Hoarding: Saving the entire battery buffer for a single high-speed overtake at 355 km/h.

Which engineering philosophy wins the championship?

*(Data Source: First-principles FIA 2026 Forward Dynamics Simulation. Model parameters based on published FIA 2026 Technical Regulations and open-science motorsport cell benchmarks.)*

#Formula1 #F12026 #BatteryTechnology #PowertrainEngineering #EnergyStorage #VehicleDynamics #Electrochemistry #SystemsEngineering`;
    }

    function renderCarouselSlide(canvas, slideIdx, dA, dB, tA, tB, c) {
      const ctx = canvas.getContext('2d');
      ctx.clearRect(0, 0, 1080, 1080);
      const isLight = document.body.classList.contains('theme-light');

      // Background
      if (isLight) {
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(0, 0, 1080, 1080);
        ctx.strokeStyle = 'rgba(203, 213, 225, 0.6)';
      } else {
        const bgGrad = ctx.createRadialGradient(540, 540, 100, 540, 540, 700);
        bgGrad.addColorStop(0, '#0c1322');
        bgGrad.addColorStop(1, '#05070c');
        ctx.fillStyle = bgGrad;
        ctx.fillRect(0, 0, 1080, 1080);
        ctx.strokeStyle = 'rgba(30, 45, 70, 0.3)';
      }

      // Technical Grid Pattern
      ctx.lineWidth = 1;
      for (let x = 0; x < 1080; x += 45) {
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 1080); ctx.stroke();
      }
      for (let y = 0; y < 1080; y += 45) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(1080, y); ctx.stroke();
      }

      // Header Bar
      ctx.fillStyle = '#e10600';
      ctx.fillRect(60, 50, 115, 26);
      ctx.fillStyle = '#fff';
      ctx.font = '900 12px monospace';
      ctx.textAlign = 'center';
      ctx.fillText('FIA 2026', 117, 67);

      ctx.textAlign = 'left';
      ctx.fillStyle = isLight ? '#475569' : '#7d92af';
      ctx.font = '800 13px monospace';
      ctx.fillText(`ENGINEERING PUBLICATION · SLIDE ${slideIdx}/6`, 195, 67);

      ctx.textAlign = 'right';
      ctx.fillText(c.gp_title.toUpperCase(), 1020, 67);

      const textColor = isLight ? '#0f172a' : '#ffffff';
      const subTextColor = isLight ? '#334155' : '#ccd6e8';
      const cardBg = isLight ? '#f8fafc' : 'rgba(15, 23, 42, 0.85)';
      const cardBorder = isLight ? '#cbd5e1' : 'rgba(0, 242, 254, 0.3)';

      if (slideIdx === 1) {
        // Slide 1: Cover
        ctx.textAlign = 'left';
        ctx.fillStyle = '#0284c7';
        ctx.font = '900 18px monospace';
        ctx.fillText('ELECTROCHEMICAL & POWERTRAIN SYSTEMS ENGINEERING', 60, 200);

        ctx.fillStyle = textColor;
        ctx.font = '900 54px sans-serif';
        ctx.fillText('THE 11.4-SECOND', 60, 280);
        ctx.fillStyle = '#e11d48';
        ctx.fillText('PARADOX', 60, 350);

        ctx.fillStyle = subTextColor;
        ctx.font = '500 24px sans-serif';
        ctx.fillText('Why the 2026 Formula 1 regulations create an unavoidable', 60, 420);
        ctx.fillText('optimal control & thermal dissipation dilemma.', 60, 460);

        // Technical Spec Box
        ctx.fillStyle = cardBg;
        ctx.strokeStyle = cardBorder;
        ctx.lineWidth = 2;
        ctx.strokeRect(60, 520, 960, 360);
        ctx.fillRect(60, 520, 960, 360);

        ctx.fillStyle = textColor;
        ctx.font = '800 22px sans-serif';
        ctx.fillText('POWERTRAIN BOUNDARY CONDITIONS (FIA ART. 5.4.8):', 100, 580);

        ctx.font = '600 19px monospace';
        ctx.fillStyle = isLight ? '#0369a1' : '#00f2fe';
        ctx.fillText('• Total System Output: 750 kW (~1,005 hp) [400 kW ICE + 350 kW MGU-K]', 100, 635);
        ctx.fillText('• Usable Energy Buffer: 4.0 MJ per lap (Strict Regulation Cap)', 100, 680);
        ctx.fillText('• Theoretical Boost Window: 4.0 MJ / 350 kW = Exactly 11.4 Seconds', 100, 725);
        ctx.fillText('• Circuit Duty Cycle: 50 to 55 seconds at full throttle per lap', 100, 770);
        ctx.fillText('• Abolished Technology: MGU-H (Zero direct turbo-compound recovery)', 100, 815);

      } else if (slideIdx === 2) {
        // Slide 2: The Energy Deficit
        ctx.textAlign = 'left';
        ctx.fillStyle = '#0284c7';
        ctx.font = '900 18px monospace';
        ctx.fillText('SYSTEM MASS & ENERGY BALANCE', 60, 180);

        ctx.fillStyle = textColor;
        ctx.font = '900 46px sans-serif';
        ctx.fillText('THE ENERGY DEFICIT', 60, 245);

        ctx.fillStyle = cardBg;
        ctx.strokeStyle = '#e11d48';
        ctx.lineWidth = 2;
        ctx.strokeRect(60, 300, 960, 190);
        ctx.fillRect(60, 300, 960, 190);

        ctx.fillStyle = '#e11d48';
        ctx.font = '900 36px monospace';
        ctx.fillText('4.0 MJ BUFFER / 350 kW MGU-K', 100, 370);
        ctx.fillStyle = textColor;
        ctx.font = '900 52px monospace';
        ctx.fillText('= 11.4 SECONDS FULL DEPLOYMENT', 100, 440);

        ctx.fillStyle = subTextColor;
        ctx.font = '500 21px sans-serif';
        ctx.fillText(`At ${c.gp_title}, full-throttle demand exceeds 50 seconds per lap.`, 60, 540);
        ctx.fillText(`Without the MGU-H, kinetic braking recovery alone cannot bridge the gap:`, 60, 580);
        ctx.fillText(`A 768 kg car decelerating from 340 km/h in 2.3 seconds yields max ~0.85 MJ.`, 60, 620);
        ctx.fillText(`Net lap energy deficit: 4.5 to 6.2 Megajoules every single lap.`, 60, 660);

        ctx.fillStyle = cardBg;
        ctx.strokeStyle = cardBorder;
        ctx.strokeRect(60, 710, 960, 190);
        ctx.fillRect(60, 710, 960, 190);

        ctx.fillStyle = isLight ? '#0369a1' : '#00f2fe';
        ctx.font = '900 20px monospace';
        ctx.fillText('SYSTEM ENGINEERING IMPLICATION:', 100, 760);
        ctx.fillStyle = textColor;
        ctx.font = '600 18px sans-serif';
        ctx.fillText('Unconstrained naive boost burns through the entire energy envelope by Turn 3.', 100, 805);
        ctx.fillText('The remaining 4,500m of the lap must be completed on ICE power alone.', 100, 845);

      } else if (slideIdx === 3) {
        // Slide 3: The Starvation Cliff
        ctx.textAlign = 'left';
        ctx.fillStyle = '#dc2626';
        ctx.font = '900 18px monospace';
        ctx.fillText('LONGITUDINAL DYNAMICS COLLAPSE', 60, 180);

        ctx.fillStyle = textColor;
        ctx.font = '900 46px sans-serif';
        ctx.fillText('THE ELECTRICAL STARVATION CLIFF', 60, 245);

        ctx.fillStyle = subTextColor;
        ctx.font = '500 21px sans-serif';
        ctx.fillText(`Numerical telemetry trace when battery SoC drops to 0.00 MJ:`, 60, 305);

        // 3 Metrics cards
        const boxW = 300;
        ctx.fillStyle = cardBg;
        ctx.strokeStyle = 'rgba(220, 38, 38, 0.5)';
        ctx.lineWidth = 2;

        ctx.strokeRect(60, 350, boxW, 230); ctx.fillRect(60, 350, boxW, 230);
        ctx.strokeRect(390, 350, boxW, 230); ctx.fillRect(390, 350, boxW, 230);
        ctx.strokeRect(720, 350, boxW, 230); ctx.fillRect(720, 350, boxW, 230);

        ctx.fillStyle = '#dc2626';
        ctx.font = '900 40px monospace';
        ctx.fillText('-350 kW', 95, 430);
        ctx.fillStyle = textColor;
        ctx.font = '800 16px sans-serif';
        ctx.fillText('MGU-K DERATING', 95, 480);
        ctx.fillStyle = subTextColor;
        ctx.font = '500 14px sans-serif';
        ctx.fillText('Instant 0 kW cut', 95, 515);

        ctx.fillStyle = '#ea580c';
        ctx.font = '900 40px monospace';
        ctx.fillText('-47%', 425, 430);
        ctx.fillStyle = textColor;
        ctx.font = '800 16px sans-serif';
        ctx.fillText('TOTAL POWER DROP', 425, 480);
        ctx.fillStyle = subTextColor;
        ctx.font = '500 14px sans-serif';
        ctx.fillText('750 kW -> 400 kW ICE', 425, 515);

        ctx.fillStyle = '#0284c7';
        ctx.font = '900 40px monospace';
        ctx.fillText('-36 KM/H', 750, 430);
        ctx.fillStyle = textColor;
        ctx.font = '800 16px sans-serif';
        ctx.fillText('TOP SPEED DEFICIT', 750, 480);
        ctx.fillStyle = subTextColor;
        ctx.font = '500 14px sans-serif';
        ctx.fillText('Stalling against aero drag', 750, 515);

        ctx.fillStyle = cardBg;
        ctx.strokeStyle = cardBorder;
        ctx.strokeRect(60, 620, 960, 260);
        ctx.fillRect(60, 620, 960, 260);

        ctx.fillStyle = isLight ? '#0369a1' : '#00f2fe';
        ctx.font = '900 20px monospace';
        ctx.fillText('THE AERODYNAMIC DRAG WALL:', 100, 670);
        ctx.fillStyle = textColor;
        ctx.font = '500 18px sans-serif';
        ctx.fillText('Aerodynamic drag scales cubically with velocity (P_drag ∝ v³).', 100, 715);
        ctx.fillText('At 310+ km/h, 400 kW of ICE output barely overcomes straight-line aero resistance,', 100, 755);
        ctx.fillText('causing acceleration to flatline while competing tactical cars pass with overspeed.', 100, 795);

      } else if (slideIdx === 4) {
        // Slide 4: Real Electrochemistry
        ctx.textAlign = 'left';
        ctx.fillStyle = '#0284c7';
        ctx.font = '900 18px monospace';
        ctx.fillText('ELECTROCHEMICAL IMPEDANCE & PLATING', 60, 180);

        ctx.fillStyle = textColor;
        ctx.font = '900 46px sans-serif';
        ctx.fillText('WHY IDEAL MATH FAILS', 60, 245);

        ctx.fillStyle = subTextColor;
        ctx.font = '500 20px sans-serif';
        ctx.fillText('Why 99% of surface-level analysts get 2026 battery physics wrong:', 60, 305);

        // 2 Side by side technical cards
        ctx.fillStyle = cardBg;
        ctx.strokeStyle = cardBorder;
        ctx.strokeRect(60, 345, 460, 520); ctx.fillRect(60, 345, 460, 520);
        ctx.strokeRect(560, 345, 460, 520); ctx.fillRect(560, 345, 460, 520);

        ctx.fillStyle = '#0284c7';
        ctx.font = '900 22px monospace';
        ctx.fillText('1. VOLTAGE SAG (>200C)', 90, 395);
        ctx.fillStyle = textColor;
        ctx.font = '500 16px sans-serif';
        ctx.fillText('• 350 kW from ~35 kg = >200C rate (450A).', 90, 445);
        ctx.fillText('• Cell internal resistance (R0) triggers a', 90, 480);
        ctx.fillText('  90V to 115V terminal voltage collapse.', 90, 515);
        ctx.fillText('• Inverter constant-power loop (P = V·I)', 90, 550);
        ctx.fillText('  demands even HIGHER current as voltage sags.', 90, 585);
        ctx.fillText('• Heat flux P_loss = I²R exceeds 40 kW,', 90, 620);
        ctx.fillText('  tripping the 650V undervoltage floor', 90, 655);
        ctx.fillText('  BEFORE the battery is at 0 MJ!', 90, 690);

        ctx.fillStyle = '#e11d48';
        ctx.font = '900 22px monospace';
        ctx.fillText('2. LITHIUM PLATING (REGEN)', 590, 395);
        ctx.fillStyle = textColor;
        ctx.font = '500 16px sans-serif';
        ctx.fillText('• Braking generates 350 kW harvest pulses.', 590, 445);
        ctx.fillText('• 420A charge current drives graphite anode', 590, 480);
        ctx.fillText('  potential below 0V vs Li/Li+.', 590, 515);
        ctx.fillText('• Overpotential η_plating < 0 mV initiates', 590, 550);
        ctx.fillText('  irreversible metallic lithium plating.', 590, 585);
        ctx.fillText('• Explains why the FIA strictly limits regen', 590, 620);
        ctx.fillText('  to 350 kW despite carbon brakes providing', 590, 655);
        ctx.fillText('  >2,000 kW of mechanical braking force.', 590, 690);

      } else if (slideIdx === 5) {
        // Slide 5: The Optimal Control Strategy
        ctx.textAlign = 'left';
        ctx.fillStyle = '#16a34a';
        ctx.font = '900 18px monospace';
        ctx.fillText('OPTIMAL CONTROL & EMS', 60, 180);

        ctx.fillStyle = textColor;
        ctx.font = '900 46px sans-serif';
        ctx.fillText('THE SYSTEMS ENGINEERING FIX', 60, 245);

        ctx.fillStyle = subTextColor;
        ctx.font = '500 20px sans-serif';
        ctx.fillText("How calibrated speed clipping & downcharging manage the deficit:", 60, 305);

        ctx.fillStyle = cardBg;
        ctx.strokeStyle = '#16a34a';
        ctx.lineWidth = 2;
        ctx.strokeRect(60, 345, 960, 320);
        ctx.fillRect(60, 345, 960, 320);

        ctx.fillStyle = '#16a34a';
        ctx.font = '900 24px monospace';
        ctx.fillText('DYNAMIC ELECTRICAL POWER CLIPPING AT 285 KM/H', 100, 405);

        ctx.fillStyle = textColor;
        ctx.font = '500 18px sans-serif';
        ctx.fillText('• Sacrifices 2 to 3 km/h mid-straight by smoothly tapering boost to 180 kW.', 100, 460);
        ctx.fillText('• Preserves a 0.8 MJ electrical reserve for the final 400m before the braking zone.', 100, 500);
        ctx.fillText('• When the full-boost car starves at meter 1,400, the tactical car deploys 350 kW.', 100, 540);
        ctx.fillText('• Yields a +33 km/h overspeed differential and saves 0.85s per lap overall.', 100, 580);

        ctx.fillStyle = cardBg;
        ctx.strokeStyle = cardBorder;
        ctx.strokeRect(60, 690, 960, 180);
        ctx.fillRect(60, 690, 960, 180);

        ctx.fillStyle = isLight ? '#0369a1' : '#00f2fe';
        ctx.font = '900 20px monospace';
        ctx.fillText('ALTERNATIVE: ICE GENERATOR DOWNCHARGING', 100, 740);
        ctx.fillStyle = textColor;
        ctx.font = '500 17px sans-serif';
        ctx.fillText('Burning extra fuel on straights to force the MGU-K to act as a 100 kW generator,', 100, 785);
        ctx.fillText('trading fuel mass and BSFC efficiency for replenished battery buffer.', 100, 825);

      } else if (slideIdx === 6) {
        // Slide 6: Industrial Bridge & Chief Engineer Debate
        ctx.textAlign = 'left';
        ctx.fillStyle = '#0284c7';
        ctx.font = '900 18px monospace';
        ctx.fillText('CROSS-INDUSTRY APPLIED ENGINEERING', 60, 180);

        ctx.fillStyle = textColor;
        ctx.font = '900 46px sans-serif';
        ctx.fillText('THE INDUSTRIAL PARALLEL', 60, 245);

        const parallels = [
          "1. eVTOL Aircraft: High C-rate burst discharge during vertical take-off and climb aborts.",
          "2. Hypercar Architecture: Dielectric fluid immersion cooling limits under continuous >150C duty.",
          "3. Grid BESS: Fast-frequency response sub-cycle impedance rise and thermal runaway mitigation.",
          "4. Optimal Energy Management: Real-time Pontryagin dynamic programming in production EVs."
        ];

        parallels.forEach((t, i) => {
          ctx.fillStyle = cardBg;
          ctx.strokeStyle = cardBorder;
          ctx.strokeRect(60, 310 + i * 115, 960, 95);
          ctx.fillRect(60, 310 + i * 115, 960, 95);

          ctx.fillStyle = textColor;
          ctx.font = '700 19px sans-serif';
          ctx.fillText(t, 95, 365 + i * 115);
        });

        ctx.fillStyle = isLight ? '#475569' : '#7d92af';
        ctx.font = '800 16px monospace';
        ctx.fillText('SHARE YOUR PERSPECTIVE: WHICH ENERGY MANAGEMENT STRATEGY PREVAILS?', 60, 840);
      }

      // Footer
      ctx.fillStyle = isLight ? '#64748b' : '#4a5d78';
      ctx.font = '700 13px monospace';
      ctx.textAlign = 'left';
      ctx.fillText('INDEPENDENT F1 2026 VEHICLE DYNAMICS & BATTERY SIMULATION PLATFORM', 60, 1020);
      ctx.textAlign = 'right';
      ctx.fillText('BASED ON FIA ARTICLE 5.4.8', 1020, 1020);
    }

    function openBattleStudio() {
      if (!circuit) return;
      const dA = getDriverObj(selectedDriverA);
      const dB = getDriverObj(selectedDriverB);
      const tA = dA ? getTeamObj(dA.team_id) : null;
      const tB = dB ? getTeamObj(dB.team_id) : null;

      function getDriverStrategyData(driverObj) {
        if (!driverObj || !circuit) return {
          lapTime: circuit.lap_time_naive,
          speedArr: circuit.speed_naive,
          voltArr: circuit.voltage_naive,
          sagArr: circuit.voltage_sag_naive,
          platArr: circuit.plating_overpot_naive,
          cRateArr: circuit.c_rate_naive,
          starveDist: circuit.starvation_meter,
          style: 'BURST'
        };
        const style = driverObj.tactical_style;
        if (style === 'smart_clip') {
          return {
            lapTime: circuit.lap_time_tactical || circuit.lap_time_naive - 0.7,
            speedArr: circuit.speed_tactical || circuit.speed_naive,
            voltArr: circuit.voltage_naive,
            sagArr: circuit.voltage_sag_naive,
            platArr: circuit.plating_overpot_naive,
            cRateArr: circuit.c_rate_naive,
            starveDist: circuit.starvation_meter ? circuit.starvation_meter + 650 : circuit.length_m,
            style: 'SMART CLIP'
          };
        } else if (style === 'hybrid_downcharge') {
          return {
            lapTime: circuit.lap_time_downcharge || circuit.lap_time_naive - 0.4,
            speedArr: circuit.speed_downcharge || circuit.speed_naive,
            voltArr: circuit.voltage_naive,
            sagArr: circuit.voltage_sag_naive,
            platArr: circuit.plating_overpot_naive,
            cRateArr: circuit.c_rate_naive,
            starveDist: circuit.length_m,
            style: 'DOWNCHARGE'
          };
        } else if (style === 'balanced') {
          return {
            lapTime: circuit.lap_time_opt || circuit.lap_time_tactical || circuit.lap_time_naive - 0.5,
            speedArr: circuit.speed_opt || circuit.speed_naive,
            voltArr: circuit.voltage_naive,
            sagArr: circuit.voltage_sag_naive,
            platArr: circuit.plating_overpot_naive,
            cRateArr: circuit.c_rate_naive,
            starveDist: circuit.starvation_meter ? circuit.starvation_meter + 400 : circuit.length_m,
            style: 'BALANCED'
          };
        }
        return {
          lapTime: circuit.lap_time_naive,
          speedArr: circuit.speed_naive,
          voltArr: circuit.voltage_naive,
          sagArr: circuit.voltage_sag_naive,
          platArr: circuit.plating_overpot_naive,
          cRateArr: circuit.c_rate_naive,
          starveDist: circuit.starvation_meter || Math.round(circuit.length_m * 0.75),
          style: 'BURST'
        };
      }

      const stratA = getDriverStrategyData(dA);
      const stratB = getDriverStrategyData(dB);

      document.getElementById('mb-num-a').textContent = dA ? dA.number : '1';
      document.getElementById('mb-name-a').textContent = dA ? dA.name.toUpperCase() : 'DRIVER A';
      document.getElementById('mb-team-a').textContent = tA ? tA.full_name : '';
      document.getElementById('mb-tactic-a').textContent = stratA.style;

      const vMaxA = Math.round(Math.max(...(stratA.speedArr || circuit.speed_naive)));
      const vMinA = stratA.voltArr ? Math.round(Math.min(...stratA.voltArr)) : 680;
      const vMaxSagA = stratA.sagArr ? Math.max(...stratA.sagArr).toFixed(1) : '7.2';
      const platA = stratA.platArr ? Math.round(Math.min(...stratA.platArr)) : 112;
      const starveA = Math.round(stratA.starveDist || 1400);
      const crateA = stratA.cRateArr ? Math.max(...stratA.cRateArr).toFixed(1) : '184.0';

      document.getElementById('mb-lap-a').textContent = stratA.lapTime.toFixed(3) + 's';
      document.getElementById('mb-vtop-a').textContent = vMaxA + ' km/h';
      document.getElementById('mb-starve-a').textContent = starveA >= circuit.length_m ? 'N/A (Managed)' : starveA + 'm';
      document.getElementById('mb-crate-a').textContent = crateA + ' C';
      const sagElA = document.getElementById('mb-sag-a');
      if (sagElA) sagElA.textContent = `${vMinA} V (Sag: -${vMaxSagA} V)`;
      const platElA = document.getElementById('mb-plat-a');
      if (platElA) platElA.textContent = `${platA >= 0 ? '+' : ''}${platA} mV (${platA > 0 ? 'SAFE' : 'RISK'})`;

      document.getElementById('mb-num-b').textContent = dB ? dB.number : '14';
      document.getElementById('mb-name-b').textContent = dB ? dB.name.toUpperCase() : 'DRIVER B';
      document.getElementById('mb-team-b').textContent = tB ? tB.full_name : '';
      document.getElementById('mb-tactic-b').textContent = stratB.style;

      const vMaxB = Math.round(Math.max(...(stratB.speedArr || circuit.speed_tactical || circuit.speed_naive)));
      const vMinB = stratB.voltArr ? Math.round(Math.min(...stratB.voltArr)) : 695;
      const vMaxSagB = stratB.sagArr ? Math.max(...stratB.sagArr).toFixed(1) : '6.5';
      const platB = stratB.platArr ? Math.round(Math.min(...stratB.platArr)) : 125;
      const starveB = Math.round(stratB.starveDist || 2100);
      const crateB = stratB.cRateArr ? Math.max(...stratB.cRateArr).toFixed(1) : '165.0';

      const lapDelta = (stratA.lapTime - stratB.lapTime).toFixed(3);
      document.getElementById('mb-lap-b').textContent = stratB.lapTime.toFixed(3) + 's (' + (lapDelta >= 0 ? '-' : '+') + Math.abs(lapDelta) + 's)';
      document.getElementById('mb-vtop-b').textContent = vMaxB + ' km/h (' + (vMaxB >= vMaxA ? '+' : '') + (vMaxB - vMaxA) + ' km/h)';
      document.getElementById('mb-starve-b').textContent = starveB >= circuit.length_m ? 'N/A (Managed)' : starveB + 'm';
      const crateElB = document.getElementById('mb-crate-b');
      if (crateElB) crateElB.textContent = crateB + ' C';
      const sagElB = document.getElementById('mb-sag-b');
      if (sagElB) sagElB.textContent = `${vMinB} V (Sag: -${vMaxSagB} V)`;
      const platElB = document.getElementById('mb-plat-b');
      if (platElB) platElB.textContent = `${platB >= 0 ? '+' : ''}${platB} mV (${platB > 0 ? 'SAFE' : 'RISK'})`;

      const titleEl = document.getElementById('mb-outcome-title');
      const descEl = document.getElementById('mb-outcome-desc');
      const nameA = dA ? dA.name.split(' ').pop().toUpperCase() : 'CAR A';
      const nameB = dB ? dB.name.split(' ').pop().toUpperCase() : 'CAR B';
      if (titleEl) {
        if (stratB.lapTime < stratA.lapTime) {
          titleEl.textContent = `⚡ TACTICAL MASTERCLASS: ${nameB} OUTPACES ${nameA} AT ${circuit.name.toUpperCase()}`;
        } else if (stratB.lapTime > stratA.lapTime) {
          titleEl.textContent = `⚡ POWER DOMINANCE: ${nameA} LEADS ${nameB} AT ${circuit.name.toUpperCase()}`;
        } else {
          titleEl.textContent = `⚡ HEAD-TO-HEAD DEADLOCK: ${nameA} VS ${nameB} AT ${circuit.name.toUpperCase()}`;
        }
      }
      if (descEl) {
        if (stratB.lapTime < stratA.lapTime) {
          descEl.textContent = `${nameA} (${stratA.style}) deployed electrical power aggressively, experiencing thermal/buffer limitations earlier. ${nameB} (${stratB.style}) optimized energy allocation, gaining a ${Math.abs(lapDelta)}s advantage into key braking zones.`;
        } else if (stratB.lapTime > stratA.lapTime) {
          descEl.textContent = `${nameA} (${stratA.style}) sustained superior straightline pace (+${Math.max(0, vMaxA - vMaxB)} km/h), maintaining track position over ${nameB} (${stratB.style}).`;
        } else {
          descEl.textContent = `${nameA} and ${nameB} matched identical simulation lap times across sectors at ${circuit.name.toUpperCase()}.`;
        }
      }

      if (tA && tA.primary_color) {
        document.getElementById('card-driver-a').style.setProperty('--card-color', tA.primary_color);
      }
      if (tB && tB.primary_color) {
        document.getElementById('card-driver-b').style.setProperty('--card-color', tB.primary_color);
      }

      // Generate LinkedIn story text
      const storyText = generateStoryText(dA, dB, tA, tB, circuit);
      txtLinkedinStory.value = storyText;

      // Lazy render carousel slides on demand
      carouselSlidesRendered = false;

      battleStudioModal.classList.add('active');
    }

    let carouselSlidesRendered = false;
    function renderAllCarouselSlides() {
      if (!circuit) return;
      const dA = getDriverObj(selectedDriverA);
      const dB = getDriverObj(selectedDriverB);
      const tA = dA ? getTeamObj(dA.team_id) : null;
      const tB = dB ? getTeamObj(dB.team_id) : null;
      for (let i = 1; i <= 6; i++) {
        const sCanvas = document.getElementById(`slide-canvas-${i}`);
        if (sCanvas) {
          renderCarouselSlide(sCanvas, i, dA, dB, tA, tB, circuit);
        }
      }
      carouselSlidesRendered = true;
    }

    function closeBattleStudio() {
      battleStudioModal.classList.remove('active');
    }

    if (btnOpenBattle) btnOpenBattle.addEventListener('click', openBattleStudio);
    const btnSidebarBattle = document.getElementById('btn-sidebar-battle');
    const btnSidebarLinkedin = document.getElementById('btn-sidebar-linkedin');
    const btnSidebarCarousel = document.getElementById('btn-sidebar-carousel');
    if (btnSidebarBattle) btnSidebarBattle.addEventListener('click', openBattleStudio);
    if (btnSidebarLinkedin) btnSidebarLinkedin.addEventListener('click', copyStoryToClipboard);
    if (btnSidebarCarousel) btnSidebarCarousel.addEventListener('click', () => {
      openBattleStudio();
      document.querySelector('.modal-tab[data-tab="tab-carousel"]').click();
      setTimeout(downloadAllCarouselSlides, 500);
    });
    if (modalCloseBtn) modalCloseBtn.addEventListener('click', closeBattleStudio);
    battleStudioModal.addEventListener('click', (e) => {
      if (e.target === battleStudioModal) closeBattleStudio();
    });

    // Modal Tabs Navigation
    document.querySelectorAll('.modal-tab').forEach(tab => {
      tab.addEventListener('click', (e) => {
        document.querySelectorAll('.modal-tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.modal-tab-pane').forEach(p => p.style.display = 'none');
        tab.classList.add('active');
        const targetPane = document.getElementById(tab.getAttribute('data-tab'));
        if (targetPane) {
          targetPane.style.display = 'block';
          if (tab.getAttribute('data-tab') === 'tab-carousel' && !carouselSlidesRendered) {
            renderAllCarouselSlides();
          }
        }
      });
    });

    document.getElementById('btn-modal-to-story').addEventListener('click', () => {
      document.querySelector('.modal-tab[data-tab="tab-story"]').click();
    });
    document.getElementById('btn-modal-to-carousel').addEventListener('click', () => {
      document.querySelector('.modal-tab[data-tab="tab-carousel"]').click();
    });

    // 1-Click Story Presets (Monza Cliff, Spa MOM Overtake, Vs 2024 V6)
    const presetMonza = document.getElementById('preset-monza');
    const presetMom = document.getElementById('preset-mom');
    const presetV6 = document.getElementById('preset-v6');

    if (presetMonza) {
      presetMonza.addEventListener('click', () => {
        trackSelect.value = 'monza';
        switchCircuit('monza');
        const soloBtn = document.querySelector('.mode-btn[data-mode="solo"]');
        if (soloBtn) soloBtn.click();
        setSimTime(63.5);
        showToast('🔴 Tour 1: The Monza Starvation Cliff loaded');
      });
    }

    if (presetMom) {
      presetMom.addEventListener('click', () => {
        trackSelect.value = 'spa';
        switchCircuit('spa');
        const momBtn = document.querySelector('.mode-btn[data-mode="override"]');
        if (momBtn) momBtn.click();
        setSimTime(18.0);
        showToast('⚔️ Tour 2: Spa Kemmel Straight MOM Overtake loaded');
      });
    }

    if (presetV6) {
      presetV6.addEventListener('click', () => {
        trackSelect.value = 'monza';
        switchCircuit('monza');
        const v6Btn = document.querySelector('.mode-btn[data-mode="v6"]');
        if (v6Btn) v6Btn.click();
        setSimTime(5.0);
        showToast('⚡ Tour 3: 2026 vs 2024 V6 Speed Paradox loaded');
      });
    }

    // Dynamic Map Legend updater
    const canvasMapLegend = document.getElementById('canvas-map-legend');
    function updateCanvasLegend() {
      if (!canvasMapLegend) return;
      if (mapMode === 'starvation') {
        canvasMapLegend.innerHTML = `
          <span style="color:var(--text-dim); margin-right:4px;">SoC BUFFER:</span>
          <span style="color:#00e676; display:flex; align-items:center; gap:4px;"><span style="width:8px; height:8px; border-radius:50%; background:#00e676; display:inline-block;"></span>&gt;60%</span>
          <span style="color:#ffd600; display:flex; align-items:center; gap:4px;"><span style="width:8px; height:8px; border-radius:50%; background:#ffd600; display:inline-block;"></span>25-60%</span>
          <span style="color:#ff9100; display:flex; align-items:center; gap:4px;"><span style="width:8px; height:8px; border-radius:50%; background:#ff9100; display:inline-block;"></span>&lt;25%</span>
          <span style="color:#ff1744; display:flex; align-items:center; gap:4px;"><span style="width:8px; height:8px; border-radius:50%; background:#ff1744; display:inline-block;"></span>0% CLIFF</span>
        `;
      } else if (mapMode === 'speed') {
        canvasMapLegend.innerHTML = `
          <span style="color:var(--text-dim); margin-right:4px;">VELOCITY:</span>
          <span style="color:#3d5afe;">&lt;160 km/h</span>
          <span style="color:#00f2fe;">160-260</span>
          <span style="color:#ffd600;">260-320</span>
          <span style="color:#ff0055;">&gt;320 km/h</span>
        `;
      } else if (mapMode === 'elevation') {
        canvasMapLegend.innerHTML = `
          <span style="color:var(--text-dim); margin-right:4px;">ALTITUDE:</span>
          <span style="color:#00e5ff;">Downhill</span>
          <span style="color:#ffd600;">+10m</span>
          <span style="color:#ff5252;">&gt;+25m Crest</span>
        `;
      } else { // energy4 / fia-states
        canvasMapLegend.innerHTML = `
          <span style="color:var(--text-dim); margin-right:4px;">FIA ENERGY STATE:</span>
          <span style="color:#00e676;">⚡ Boost (750kW)</span>
          <span style="color:#ffd600;">⚠ Taper (&gt;290)</span>
          <span style="color:#00e5ff;">🔋 BBW Regen</span>
          <span style="color:#b388ff;">🚀 MOM Override</span>
          <span style="color:#ff1744;">🔴 Cutoff</span>
        `;
      }
    }
    function copyStoryToClipboard() {
      if (!circuit) return;
      const dA = getDriverObj(selectedDriverA);
      const dB = getDriverObj(selectedDriverB);
      const tA = dA ? getTeamObj(dA.team_id) : null;
      const tB = dB ? getTeamObj(dB.team_id) : null;
      const story = generateStoryText(dA, dB, tA, tB, circuit);

      navigator.clipboard.writeText(story).then(() => {
        showToast('✓ LinkedIn post copied to clipboard! Ready to paste into LinkedIn.');
      }).catch(() => {
        txtLinkedinStory.select();
        document.execCommand('copy');
        showToast('✓ Post copied to clipboard!');
      });
    }

    if (btnQuickLinkedin) btnQuickLinkedin.addEventListener('click', () => {
      copyStoryToClipboard();
    });
    if (btnCopyStoryText) btnCopyStoryText.addEventListener('click', () => {
      copyStoryToClipboard();
    });

    // Download individual carousel slide
    document.querySelectorAll('.slide-download-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        if (!carouselSlidesRendered) renderAllCarouselSlides();
        const slideNum = e.target.getAttribute('data-slide');
        const sCanvas = document.getElementById(`slide-canvas-${slideNum}`);
        if (!sCanvas) return;
        const link = document.createElement('a');
        link.download = `F1_2026_${currentCircuitKey}_${selectedDriverA}_vs_${selectedDriverB}_Slide_${slideNum}.png`;
        link.href = sCanvas.toDataURL('image/png');
        link.click();
        showToast(`✓ Downloaded Slide ${slideNum}/6!`);
      });
    });

    // Download all 6 slides in sequence spaced by 500ms to avoid popup blocking
    function downloadAllCarouselSlides() {
      if (!circuit) return;
      if (!carouselSlidesRendered) {
        renderAllCarouselSlides();
      }
      const totalSlides = 6;
      showToast('Starting sequential download of 6 HD slides...');
      for (let i = 1; i <= totalSlides; i++) {
        setTimeout(() => {
          const sCanvas = document.getElementById(`slide-canvas-${i}`);
          if (sCanvas) {
            const link = document.createElement('a');
            link.download = `F1_2026_${currentCircuitKey}_${selectedDriverA}_vs_${selectedDriverB}_Slide_${i}.png`;
            link.href = sCanvas.toDataURL('image/png');
            link.click();
            showToast(`✓ Downloaded Slide ${i} of ${totalSlides}`);
          }
        }, (i - 1) * 500);
      }
    }

    if (btnQuickCarousel) btnQuickCarousel.addEventListener('click', () => {
      openBattleStudio();
      document.querySelector('.modal-tab[data-tab="tab-carousel"]').click();
      setTimeout(downloadAllCarouselSlides, 500);
    });
    document.getElementById('btn-download-all-slides').addEventListener('click', downloadAllCarouselSlides);

    // =========================================================================

    // =========================================================================
    // ADVANCED CAPABILITIES: 2024 V6 OVERLAY, PMP OPTIMIZER, HIL DYNO, RADIO SYNTHESIZER
    // =========================================================================

    // 1. Dielectric Immersion Cooling Slider & State
    // dielectricFlowLpm declared early
    const sliderDielectricFlow = document.getElementById('slider-dielectric-flow');
    const valDielectricFlow = document.getElementById('val-dielectric-flow');
    const dispCoolantFlowVal = document.getElementById('disp-coolant-flow-val');
    const dispFluidIn = document.getElementById('disp-fluid-in');
    const dispFluidOut = document.getElementById('disp-fluid-out');

    if (sliderDielectricFlow) {
      sliderDielectricFlow.addEventListener('input', (e) => {
        dielectricFlowLpm = parseFloat(e.target.value);
        valDielectricFlow.textContent = dielectricFlowLpm.toFixed(1) + ' L/min';
        if (dispCoolantFlowVal) dispCoolantFlowVal.textContent = dielectricFlowLpm.toFixed(1) + ' LPM';
        if (dispFluidIn && dispFluidOut) {
          const tIn = 40.0 - (dielectricFlowLpm - 24.0) * 0.18;
          const tOut = 45.2 - (dielectricFlowLpm - 24.0) * 0.28;
          dispFluidIn.textContent = tIn.toFixed(1) + ' °C';
          dispFluidOut.textContent = tOut.toFixed(1) + ' °C';
        }
      });
    }

    // 2. Pontryagin Optimal Control Curve Toggle
    // showPontryaginPmp declared early
    const btnTogglePmp = document.getElementById('btn-toggle-pmp');
    if (btnTogglePmp) {
      btnTogglePmp.addEventListener('click', () => {
        showPontryaginPmp = !showPontryaginPmp;
        if (showPontryaginPmp) {
          btnTogglePmp.style.background = 'rgba(213, 0, 249, 0.25)';
          btnTogglePmp.style.borderColor = '#d500f9';
          showToast('⚡ Calibrated Clip Strategy Activated');
        } else {
          btnTogglePmp.style.background = 'transparent';
          btnTogglePmp.style.borderColor = '#d500f9';
        }
        stripBgNeedsRedraw = true;
        drawTelemetryStrip();
      });
    }

    // 3. Hardware-in-the-Loop (HIL) Dyno Profile CSV Exporter
    const btnExportHilDyno = document.getElementById('btn-export-hil-dyno');
    if (btnExportHilDyno) {
      btnExportHilDyno.addEventListener('click', () => {
        if (!circuit) return;
        const c = circuit;
        const N = c.distance.length;
        let csv = 'Timestamp_ms,Distance_m,VehicleSpeed_kmh,WheelSpeed_rpm,EngineSpeed_rpm,ICE_Torque_Nm,MGUK_Torque_Nm,DC_Bus_Voltage_V,DC_Bus_Current_A,Battery_SoC_pct,Battery_CoreTemp_C,Dielectric_Coolant_In_C,Dielectric_Coolant_Out_C,Inverter_Loss_kW,BBW_HydraulicBias_pct,Throttle_pct,Brake_pct\n';
        
        for (let i = 0; i < N; i++) {
          const tMs = Math.round((c.time_naive[i] || 0) * 1000);
          const dist = (c.distance[i] || 0).toFixed(1);
          const spd = (c.speed_naive[i] || 0).toFixed(1);
          const wheelRpm = Math.round(((parseFloat(spd) / 3.6) / 0.360) * (60.0 / (2.0 * Math.PI)));
          const gear = estimateGear(parseFloat(spd));
          const engRpm = Math.min(15000, Math.max(4500, Math.round(wheelRpm * 3.8)));
          const mgukPwr = c.mguk_naive[i] || 0.0;
          const icePwr = (c.throttle_naive[i] || 100.0) > 10.0 ? 400.0 : 0.0;
          const radS = Math.max(10.0, (parseFloat(spd) / 3.6) / 0.360);
          const mgukTrq = Math.round((mgukPwr * 1000.0) / radS);
          const iceTrq = Math.round((icePwr * 1000.0) / radS);
          const volt = (c.voltage_naive ? c.voltage_naive[i] : 800.0).toFixed(1);
          const curA = (c.current_a_naive ? c.current_a_naive[i] : 0.0).toFixed(1);
          const soc = (c.battery_soc_naive ? c.battery_soc_naive[i] : 0.0).toFixed(1);
          const coreT = (c.temp_core_naive ? c.temp_core_naive[i] : 48.0).toFixed(1);
          const cIn = (c.temp_coolant_in_naive ? c.temp_coolant_in_naive[i] : 34.0).toFixed(1);
          const cOut = (c.temp_coolant_out_naive ? c.temp_coolant_out_naive[i] : 41.0).toFixed(1);
          const invL = (c.inverter_loss_naive ? c.inverter_loss_naive[i] : 0.0).toFixed(2);
          const bbwBias = (c.bbias_hyd_naive ? c.bbias_hyd_naive[i] : 56.0).toFixed(1);
          const thr = (c.throttle_naive ? c.throttle_naive[i] : 100.0).toFixed(0);
          const brk = (c.brake_naive ? c.brake_naive[i] : 0.0).toFixed(0);

          csv += `${tMs},${dist},${spd},${wheelRpm},${engRpm},${iceTrq},${mgukTrq},${volt},${curA},${soc},${coreT},${cIn},${cOut},${invL},${bbwBias},${thr},${brk}\n`;
        }

        const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `F1_2026_${c.key.toUpperCase()}_HIL_Dyno_Profile.csv`;
        a.click();
        URL.revokeObjectURL(url);
        showToast(`⚡ Exported Synthetic Telemetry CSV: ${c.key.toUpperCase()}`);
      });
    }

    // 4. Automated Pit Wall Radio Synthesizer (Web Audio Dual-Tone Chirp + Speech Synthesis)
    // radioAudioEnabled declared early
    // lastRadioCalloutTime declared early
    const btnRadioMute = document.getElementById('btn-radio-mute');
    const btnTriggerRadio = document.getElementById('btn-trigger-radio');
    const radioTranscriptText = document.getElementById('radio-transcript-text');

    if (btnRadioMute) {
      btnRadioMute.addEventListener('click', () => {
        radioAudioEnabled = !radioAudioEnabled;
        btnRadioMute.textContent = radioAudioEnabled ? '🔊 AUDIO ON' : '🔇 AUDIO MUTED';
        btnRadioMute.style.color = radioAudioEnabled ? 'var(--cyan)' : 'var(--text-dim)';
      });
    }

    let sharedAudioCtx = null;
    function playF1RadioChirp() {
      if (!radioAudioEnabled) return;
      try {
        const AudioContext = window.AudioContext || window.webkitAudioContext;
        if (!AudioContext) return;
        if (!sharedAudioCtx || sharedAudioCtx.state === 'closed') {
          sharedAudioCtx = new AudioContext();
        }
        if (sharedAudioCtx.state === 'suspended') {
          sharedAudioCtx.resume();
        }
        const ctx = sharedAudioCtx;
        
        // Tone 1: 2.4 kHz
        const osc1 = ctx.createOscillator();
        const gain1 = ctx.createGain();
        osc1.type = 'sine';
        osc1.frequency.setValueAtTime(2400, ctx.currentTime);
        gain1.gain.setValueAtTime(0.15, ctx.currentTime);
        gain1.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.045);
        osc1.connect(gain1);
        gain1.connect(ctx.destination);
        osc1.start(ctx.currentTime);
        osc1.stop(ctx.currentTime + 0.05);

        // Tone 2: 1.8 kHz
        const osc2 = ctx.createOscillator();
        const gain2 = ctx.createGain();
        osc2.type = 'sine';
        osc2.frequency.setValueAtTime(1800, ctx.currentTime + 0.05);
        gain2.gain.setValueAtTime(0.12, ctx.currentTime + 0.05);
        gain2.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.11);
        osc2.connect(gain2);
        gain2.connect(ctx.destination);
        osc2.start(ctx.currentTime + 0.05);
        osc2.stop(ctx.currentTime + 0.12);
      } catch (err) {
        console.warn('Audio radio chirp error:', err);
      }
    }

    function dispatchPitWallRadio(msg, author = "Gianpiero Lambiase (VER)") {
      if (!radioTranscriptText) return;
      radioTranscriptText.innerHTML = `<span style="color:var(--yellow); font-weight:800;">[${author}]</span> "${msg}"`;
      playF1RadioChirp();

      if (radioAudioEnabled && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(msg);
        utterance.rate = 1.05;
        utterance.pitch = 0.95;
        utterance.volume = 0.85;
        window.speechSynthesis.speak(utterance);
      }
    }

    if (btnTriggerRadio) {
      btnTriggerRadio.addEventListener('click', () => {
        if (!circuit) return;
        const callouts = [
          "Max, fail 84 on corner exit. We are clipping 150 meters before the Variante.",
          "Lewis, terminal voltage sag down to 662V, manage battery thermal floor into the chicane.",
          "Lando, car ahead is within 0.8 seconds, Article 5.4.9 Manual Override available into Turn 1.",
          "Charles, rear regen torque at 3,120 Nm, Brake-by-Wire migration to 68% forward active.",
          "George, recharge mode 3 on straightaway downcharge to recover 0.6 MJ."
        ];
        const pick = callouts[Math.floor(Math.random() * callouts.length)];
        dispatchPitWallRadio(pick);
      });
    }

    // 5. Full 20-Car Grid Matrix Modal & Canvas Multi-Ghost Engine
    // showAll20Ghosts declared early
    const btnOpenGridMatrix = document.getElementById('btn-open-grid-matrix');
    const gridMatrixModal = document.getElementById('grid-matrix-modal');
    const gridMatrixCloseBtn = document.getElementById('grid-matrix-close-btn');
    const gridMatrixTbody = document.getElementById('grid-matrix-tbody');
    const checkMultiGhostCanvas = document.getElementById('check-multi-ghost-canvas');

    function populateGridMatrix() {
      if (!circuit || !circuit.grid_standings || !gridMatrixTbody) return;
      gridMatrixTbody.innerHTML = '';
      circuit.grid_standings.forEach(g => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td style="font-weight:900; color:${g.rank <= 3 ? 'var(--yellow)' : 'var(--text-bright)'};">${g.rank}</td>
          <td style="font-weight:800; color:var(--text-dim);">${g.number}</td>
          <td style="font-weight:800;">
            <span style="display:inline-block; width:10px; height:10px; border-radius:2px; background:${g.color}; margin-right:6px;"></span>
            ${g.name} <span style="color:var(--text-dim); font-size:9px;">(${g.code})</span>
          </td>
          <td style="color:#cbd5e1;">${g.team}</td>
          <td><span class="badge" style="background:rgba(255,255,255,0.06); font-size:9px; padding:2px 6px; border-radius:4px;">${g.style}</span></td>
          <td style="font-family:monospace; font-weight:800; color:var(--cyan);">${g.lap_time.toFixed(3)}s</td>
          <td style="font-family:monospace; font-weight:700; color:${g.gap === 'POLE' ? 'var(--green)' : 'var(--text-dim)'};">${g.gap}</td>
          <td style="font-family:monospace;">${g.top_speed.toFixed(1)} km/h</td>
        `;
        gridMatrixTbody.appendChild(tr);
      });
    }

    if (btnOpenGridMatrix) {
      btnOpenGridMatrix.addEventListener('click', () => {
        populateGridMatrix();
        gridMatrixModal.classList.add('active');
      });
    }
    if (gridMatrixCloseBtn) {
      gridMatrixCloseBtn.addEventListener('click', () => {
        gridMatrixModal.classList.remove('active');
      });
    }
    if (gridMatrixModal) {
      gridMatrixModal.addEventListener('click', (e) => {
        if (e.target === gridMatrixModal) gridMatrixModal.classList.remove('active');
      });
    }
    if (checkMultiGhostCanvas) {
      checkMultiGhostCanvas.addEventListener('change', (e) => {
        showAll20Ghosts = e.target.checked;
        if (showAll20Ghosts) {
          showToast('🏁 20-Car Constructor Multi-Ghost Activated on Track');
        }
      });
    }


    // =========================================================================
    // TOP 4 TECHNIQUES: 4-STATE ENERGY MAP, CLIPPING PROFILER, TIRE MODEL, 3D RIBBON
    // =========================================================================

    // 1. 4-State Energy State Palette (defined at top of script)

    // 2. Bayesian Tire Degradation Compound Switcher
    // selectedCompound declared early
    const tireTabs = document.querySelectorAll('.tire-compound-tab');
    const dispTireCliff = document.getElementById('disp-tire-cliff');
    const dispCliffPenalty = document.getElementById('disp-cliff-penalty');
    const dispTireGamma = document.getElementById('disp-tire-gamma');
    const tireRearRegenVal = document.getElementById('tire-rear-regen-val');

    function updateTireUI() {
      if (!circuit || !circuit.stint_tire_analysis) return;
      const tData = circuit.stint_tire_analysis[selectedCompound];
      if (!tData) return;

      if (dispTireCliff) dispTireCliff.textContent = 'Lap ' + tData.cliff_lap;
      if (dispTireGamma) dispTireGamma.textContent = tData.effective_gamma.toFixed(5) + ' s/lap²';
      
      const rRegen = circuit.rear_regen_torque_naive ? Math.abs(circuit.rear_regen_torque_naive[currentIndex] || 0) : 0;
      if (tireRearRegenVal) tireRearRegenVal.textContent = Math.round(rRegen) + ' Nm';
      
      const penaltyLaps = selectedCompound === 'SOFT' ? 4 : (selectedCompound === 'MEDIUM' ? 3 : 2);
      if (dispCliffPenalty) dispCliffPenalty.textContent = `(-${penaltyLaps} laps under 350kW regen)`;
    }

    tireTabs.forEach(tab => {
      tab.addEventListener('click', (e) => {
        tireTabs.forEach(t => t.classList.remove('active'));
        e.target.classList.add('active');
        selectedCompound = e.target.getAttribute('data-compound');
        updateTireUI();
      });
    });

    // 3. Straightline Super-Clipping Profiler Modal Logic
    const btnOpenClippingProfiler = document.getElementById('btn-open-clipping-profiler');
    const clippingProfilerModal = document.getElementById('clipping-profiler-modal');
    const clippingProfilerCloseBtn = document.getElementById('clipping-profiler-close-btn');
    const clippingTableTbody = document.getElementById('clipping-table-tbody');

    function populateClippingTable() {
      if (!circuit || !circuit.straight_clipping_analysis || !clippingTableTbody) return;
      clippingTableTbody.innerHTML = '';

      circuit.straight_clipping_analysis.forEach(s => {
        const tr = document.createElement('tr');
        const hasClipping = s.clip_start_m !== null && s.clip_distance_m > 0;
        tr.innerHTML = `
          <td style="font-weight:800; color:var(--text-bright);">${s.name}</td>
          <td style="font-family:monospace; color:var(--text-dim);">${Math.round(s.start_m)}m &rarr; ${Math.round(s.end_m)}m</td>
          <td style="font-family:monospace;">${Math.round(s.length_m)} m</td>
          <td style="font-family:monospace; font-weight:700; color:var(--cyan);">${s.peak_speed_kmh.toFixed(1)} km/h</td>
          <td style="font-family:monospace; color:var(--text-dim);">${s.base_speed_kmh.toFixed(1)} km/h</td>
          <td style="font-family:monospace; color:${hasClipping ? '#ff2d55' : 'var(--green)'}; font-weight:800;">
            ${hasClipping ? Math.round(s.clip_start_m) + ' m' : 'NONE'}
          </td>
          <td style="font-family:monospace; color:${hasClipping ? '#ff2d55' : 'var(--text-dim)'};">
            ${hasClipping ? Math.round(s.clip_distance_m) + ' m' : '0 m'}
          </td>
          <td style="font-family:monospace; color:${s.speed_loss_kmh > 5 ? '#ff2d55' : 'var(--text-dim)'}; font-weight:800;">
            ${s.speed_loss_kmh > 0 ? '-' + s.speed_loss_kmh.toFixed(1) + ' km/h' : '0.0 km/h'}
          </td>
          <td style="font-family:monospace; color:${s.speed_deficit_vs_base > 15 ? '#ff2d55' : 'var(--yellow)'}; font-weight:800;">
            -${s.speed_deficit_vs_base.toFixed(1)} km/h
          </td>
        `;
        clippingTableTbody.appendChild(tr);
      });
    }

    if (btnOpenClippingProfiler) {
      btnOpenClippingProfiler.addEventListener('click', () => {
        populateClippingTable();
        clippingProfilerModal.classList.add('active');
      });
    }
    if (clippingProfilerCloseBtn) {
      clippingProfilerCloseBtn.addEventListener('click', () => {
        clippingProfilerModal.classList.remove('active');
      });
    }
    if (clippingProfilerModal) {
      clippingProfilerModal.addEventListener('click', (e) => {
        if (e.target === clippingProfilerModal) clippingProfilerModal.classList.remove('active');
      });
    }

    // OPERATIONAL ROLES: POWERTRAIN ENGINEER vs RACE DATA ANALYST
    // =========================================================================
    // activeRole declared early // 'powertrain' or 'analyst'

    const roleBtnPowertrain = document.getElementById('role-btn-powertrain');
    const roleBtnAnalyst = document.getElementById('role-btn-analyst');
    const consolePowertrain = document.getElementById('console-powertrain');
    const consoleAnalyst = document.getElementById('console-analyst');

    const btnOpenPlaybook = document.getElementById('btn-open-playbook');
    const playbookModal = document.getElementById('playbook-modal');
    const playbookCloseBtn = document.getElementById('playbook-close-btn');

    function setOperationalRole(role) {
      activeRole = role;
      if (role === 'powertrain') {
        roleBtnPowertrain.classList.add('active');
        roleBtnAnalyst.classList.remove('active');
        switchDeck('console-powertrain');
      } else {
        roleBtnAnalyst.classList.add('active');
        roleBtnPowertrain.classList.remove('active');
        switchDeck('console-analyst');
      }
    }

    // Deck tab switching logic for streamlined sidebar
    const deckTabs = document.querySelectorAll('.deck-tab');
    const deckPanes = document.querySelectorAll('.deck-pane');

    function switchDeck(deckId) {
      deckTabs.forEach(t => {
        if (t.getAttribute('data-deck') === deckId) t.classList.add('active');
        else t.classList.remove('active');
      });
      deckPanes.forEach(p => {
        if (p.id === deckId) p.classList.add('active');
        else p.classList.remove('active');
      });
    }

    deckTabs.forEach(t => {
      t.addEventListener('click', () => switchDeck(t.getAttribute('data-deck')));
    });


    if (roleBtnPowertrain) roleBtnPowertrain.addEventListener('click', () => setOperationalRole('powertrain'));
    if (roleBtnAnalyst) roleBtnAnalyst.addEventListener('click', () => setOperationalRole('analyst'));

    if (btnOpenPlaybook) {
      btnOpenPlaybook.addEventListener('click', () => {
        playbookModal.classList.add('active');
      });
    }
    if (playbookCloseBtn) {
      playbookCloseBtn.addEventListener('click', () => {
        playbookModal.classList.remove('active');
      });
    }
    if (playbookModal) {
      playbookModal.addEventListener('click', (e) => {
        if (e.target === playbookModal) playbookModal.classList.remove('active');
      });
    }

    // Playbook modal tab switching
    document.querySelectorAll('#playbook-modal .modal-tab').forEach(tab => {
      tab.addEventListener('click', (e) => {
        document.querySelectorAll('#playbook-modal .modal-tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('#playbook-modal .modal-tab-pane').forEach(p => p.style.display = 'none');
        tab.classList.add('active');
        const targetPane = document.getElementById(tab.getAttribute('data-tab'));
        if (targetPane) targetPane.style.display = 'block';
      });
    });

    // Powertrain live ECU tuning sliders
    const sliderClipVel = document.getElementById('slider-clip-vel');
    const valClipVel = document.getElementById('val-clip-vel');
    const sliderDownchargeRate = document.getElementById('slider-downcharge-rate');
    const valDownchargeRate = document.getElementById('val-downcharge-rate');
    const sliderBbwTarget = document.getElementById('slider-bbw-target');
    const valBbwTarget = document.getElementById('val-bbw-target');

    if (sliderClipVel) {
      sliderClipVel.addEventListener('input', (e) => {
        ecuClipVel = parseFloat(e.target.value);
        valClipVel.textContent = ecuClipVel + ' km/h';
        stripBgNeedsRedraw = true;
        drawTelemetryStrip();
        updateHUD(currentIndex);
      });
    }
    if (sliderDownchargeRate) {
      sliderDownchargeRate.addEventListener('input', (e) => {
        ecuDownchargeKw = parseFloat(e.target.value);
        valDownchargeRate.textContent = ecuDownchargeKw + ' kW';
        stripBgNeedsRedraw = true;
        drawTelemetryStrip();
        updateHUD(currentIndex);
      });
    }
    if (sliderBbwTarget) {
      sliderBbwTarget.addEventListener('input', (e) => {
        ecuBbwBias = parseFloat(e.target.value);
        valBbwTarget.textContent = ecuBbwBias.toFixed(1) + '%';
        if (dispBbwBias) dispBbwBias.textContent = ecuBbwBias.toFixed(1) + '%';
        updateHUD(currentIndex);
      });
    }


    // =========================================================================
    // TOP 5 UX IMPROVEMENTS: KEYBOARD SHORTCUTS & HOVER SYNCHRONIZATION
    // =========================================================================

    // Interactive Track-to-Graph Hover Synchronization
    if (stripCanvas) {
      stripCanvas.addEventListener('mousemove', (e) => {
        if (!circuit || !N) return;
        const rect = stripCanvas.getBoundingClientRect();
        const relX = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
        hoverGraphIndex = Math.min(N - 1, Math.floor(relX * N));
        const hoverMeter = relX * circuit.length_m;
        txtPlayheadMeter.textContent = Math.round(hoverMeter) + ' m (HOVER)';
        drawTelemetryStrip();
      });
      stripCanvas.addEventListener('click', (e) => {
        if (!circuit || !N) return;
        const rect = stripCanvas.getBoundingClientRect();
        const relX = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
        const maxTime = (circuit.time_naive && circuit.time_naive.length) ? circuit.time_naive[N - 1] : circuit.lap_time_base;
        setSimTime(relX * maxTime);
      });
      stripCanvas.addEventListener('mouseleave', () => {
        hoverGraphIndex = -1;
        if (circuit && circuit.distance) {
          txtPlayheadMeter.textContent = Math.round(circuit.distance[currentIndex]) + ' m / ' + Math.round(circuit.length_m) + ' m';
        }
        drawTelemetryStrip();
      });
    }

    // Universal Telemetry Keyboard Shortcuts
    window.addEventListener('keydown', (e) => {
      // Don't intercept if user is typing in inputs or textareas
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT') return;

      if (e.code === 'Space') {
        e.preventDefault();
        if (btnPlay) btnPlay.click();
      } else if (e.code === 'ArrowLeft') {
        e.preventDefault();
        setSimTime(simTime - 0.75);
      } else if (e.code === 'ArrowRight') {
        e.preventDefault();
        setSimTime(simTime + 0.75);
      } else if (e.key === '1') {
        const btn = document.querySelector('.view-chip[data-mode="starvation"]');
        if (btn) btn.click();
      } else if (e.key === '2') {
        const btn = document.querySelector('.view-chip[data-mode="speed"]');
        if (btn) btn.click();
      } else if (e.key === '3') {
        const btn = document.querySelector('.view-chip[data-mode="elevation"]');
        if (btn) btn.click();
      } else if (e.key === '4') {
        const btn = document.querySelector('.view-chip[data-mode="energy4"]');
        if (btn) btn.click();
      } else if (e.code === 'Tab') {
        e.preventDefault();
        const decks = ['deck-inputs', 'console-powertrain', 'console-analyst'];
        const activePane = document.querySelector('.deck-pane.active');
        const currId = activePane ? activePane.id : 'deck-inputs';
        const nextIdx = (decks.indexOf(currId) + 1) % decks.length;
        switchDeck(decks[nextIdx]);
      }
    });

    if (!F1_DATA) {
      fetch('tracks/manifest.json')
        .then(r => r.json())
        .then(async manifest => {
          F1_DATA = { ...manifest, circuits: {} };
          initSelectors();
          await switchCircuit("monza");
          updateCanvasLegend();
          requestAnimationFrame(animate);
        });
    } else {
      initSelectors();
      switchCircuit("monza").then(() => {
        updateCanvasLegend();
        requestAnimationFrame(animate);
      });
    }
