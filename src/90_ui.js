// ===================== menus, hangar, overlays =====================
const SWATCHES = ['#d13b2e', '#f1b434', '#3f86ea', '#2fa36b', '#e07a2b', '#9b6ad6', '#e8e8e2', '#26b5b0'];
const UI = {
  prefs: null, paused: false, tab: 'online', era: 'jet', hangarPlane: null, yaw: -0.6, camPitch: 0.32, zoom: 1, dragging: false, dragX: 0, dragY: 0, idleT: 0,
  toastT: 0, bannerT: 0, lastInfo: 0, pickT: 0, boardHeld: false,
  picking: false,   // end of a round: the scoreboard is open with the aircraft for the next one. The mouse is free, the own aircraft flies on by itself
  away() { return this.paused || this.picking; },
  boardOpen: false, overShown: false,
  init(hot) {
    const S = Store.read();
    const P = this.prefs = {
      name: cleanName(S.name) || ('飛官' + String(10 + Math.floor(Math.random() * 90))),
      color: SWATCHES.includes(S.color) ? S.color : pick(SWATCHES),
      acJet: AC_BY_ID[S.acJet] && AC_BY_ID[S.acJet].era === 'jet' ? S.acJet : 'f16',
      acProp: AC_BY_ID[S.acProp] && AC_BY_ID[S.acProp].era === 'prop' ? S.acProp : 'p51',
      era: S.era === 'prop' ? 'prop' : 'jet', tab: S.tab === 'practice' ? 'practice' : 'online',
      code: Net.cleanCode(S.code) || Net.newCode(),
      sens: clamp(num(S.sens, 1), 0.3, 2.5), vol: clamp(num(S.vol, 0.7), 0, 1), invert: !!S.invert, scheme: S.scheme === 'keys' ? 'keys' : 'mouse', kmode: ['stick', 'old'].includes(S.kmode) ? S.kmode : 'easy', kinv: S.kinv === undefined ? !!S.invert : !!S.kinv, kaid: S.kaid !== false, karr: !!S.karr,
      quality: this.startLevel(S), gq: 1, lvl: Array.isArray(S.lvl) ? S.lvl : null, fps: !!S.fps, reduceMotion: !!S.reduceMotion || matchMedia('(prefers-reduced-motion: reduce)').matches,
      pMode: S.pMode === 'tdm' ? 'tdm' : 'ffa', pBots: clamp(num(S.pBots, 3) | 0, 0, 8), pDiff: clamp(num(S.pDiff, 1) | 0, 0, 2), pLim: [5, 10, 20].includes(S.pLim) ? S.pLim : 10,
      view: S.view === 1 ? 1 : 0, dist: S.dist === 1 || S.dist === 2 ? S.dist : 0, autoQ: S.autoQ !== false, say: S.say !== false, bayCam: S.bayCam !== false, hintT: clamp(num(S.hintT, 3) | 0, 0, 3), hintG: clamp(num(S.hintG, 2) | 0, 0, 2), hintH: clamp(num(S.hintH, 2) | 0, 0, 2), blur: S.blur !== false, dof: S.dof !== false,
    };
    if (hot && typeof hot === 'object') { if (hot.name) P.name = cleanName(hot.name) || P.name; if (hot.code) P.code = Net.cleanCode(hot.code) || P.code; }
    this.era = P.era; this.tab = P.tab;
    AU.vol = P.vol;
    // fields
    const nameIn = $('nameIn'); nameIn.value = P.name;
    nameIn.addEventListener('input', () => { P.name = cleanName(nameIn.value) || P.name; this.save(); });
    const sw = $('swatches');
    SWATCHES.forEach(c => { const b = document.createElement('button'); b.type = 'button'; b.className = 'swatch'; b.style.background = c; b.setAttribute('aria-label', '機尾顏色 ' + c); b.setAttribute('aria-pressed', String(c === P.color));
      b.addEventListener('click', () => { P.color = c; sw.querySelectorAll('.swatch').forEach(x => x.setAttribute('aria-pressed', String(x === b))); this.updateHangarPlane(); this.save(); }); sw.appendChild(b); });
    // an invite link carries the room code in the address (#CODE)
    let invited = '';
    try { invited = Net.cleanCode((location.hash || '').replace(/^#/, '')); } catch (e) { invited = ''; }
    if (invited.length >= 3) { P.code = invited; this.tab = P.tab = 'online'; this.invited = invited; }
    const codeIn = $('codeIn'); codeIn.value = P.code;
    codeIn.addEventListener('input', () => { const v = Net.cleanCode(codeIn.value); if (v !== codeIn.value) codeIn.value = v; P.code = v; this.save(); this.updateGo(); });
    $('newCode').addEventListener('click', () => { P.code = Net.newCode(); codeIn.value = P.code; this.invited = ''; this.save(); this.updateGo(); this.netStatus(); });
    $('inviteBtn').addEventListener('click', () => this.copyInvite(Net.cleanCode(codeIn.value) || P.code));
    $('inviteGame').addEventListener('click', () => this.copyInvite(Net.code));
    // tabs
    const setTab = t => { this.tab = P.tab = t; $('tabOnline').setAttribute('aria-selected', String(t === 'online')); $('tabPractice').setAttribute('aria-selected', String(t === 'practice'));
      $('panelOnline').hidden = t !== 'online'; $('panelPractice').hidden = t !== 'practice'; this.updateGo(); this.save(); };
    $('tabOnline').addEventListener('click', () => setTab('online')); $('tabPractice').addEventListener('click', () => setTab('practice'));
    setTab(this.tab);
    // practice options
    this.seg('pMode', P.pMode, v => { P.pMode = v; this.save(); });
    this.seg('pDiff', String(P.pDiff), v => { P.pDiff = +v; this.save(); });
    this.seg('pLim', String(P.pLim), v => { P.pLim = +v; this.save(); });
    const botOut = $('botOut'); botOut.textContent = P.pBots;
    $('botMinus').addEventListener('click', () => { P.pBots = Math.max(0, P.pBots - 1); botOut.textContent = P.pBots; this.save(); this.updateGo(); });
    $('botPlus').addEventListener('click', () => { P.pBots = Math.min(8, P.pBots + 1); botOut.textContent = P.pBots; this.save(); this.updateGo(); });
    // hangar
    $('eraJet').addEventListener('click', () => this.setEra('jet'));
    $('eraProp').addEventListener('click', () => this.setEra('prop'));
    $('prevAc').addEventListener('click', () => this.stepAc(-1));
    $('nextAc').addEventListener('click', () => this.stepAc(1));
    const stage = $('stage');
    stage.addEventListener('pointerdown', e => { if (e.target.closest('button')) return; this.dragging = true; this.dragX = e.clientX; this.dragY = e.clientY; if (this.dip) { this.camPitch = this.pitchNow; this.dip = 0; } stage.setPointerCapture(e.pointerId); });
    stage.addEventListener('pointermove', e => { if (!this.dragging) return; this.yaw += (e.clientX - this.dragX) * 0.01; this.dragX = e.clientX; this.idleT = 0;
      this.camPitch = clamp(this.camPitch + (e.clientY - this.dragY) * 0.006, -1.2, 1.4); this.dragY = e.clientY; });
    // mouse wheel: zoom in for a closer look at the details
    // (only in the wide layout: in the narrow one the whole menu scrolls and the wheel must keep doing that)
    stage.addEventListener('wheel', e => { if (innerWidth <= 900) return; e.preventDefault(); this.zoom = clamp(this.zoom * Math.exp(e.deltaY * 0.0012), 0.5, 1.5); this.idleT = 0; }, { passive: false });
    const endDrag = () => { this.dragging = false; };
    stage.addEventListener('pointerup', endDrag); stage.addEventListener('pointercancel', endDrag);
    this.setEra(this.era);
    // go
    $('goBtn').addEventListener('click', () => this.go());
    // in-game
    $('pauseBtn').addEventListener('click', () => this.togglePause(true));
    $('resumeBtn').addEventListener('click', () => this.togglePause(false));
    // in flight, keys drive the aircraft: never leave a button holding keyboard focus (Space would "click" it)
    $('ingame').addEventListener('click', e => { const b = e.target.closest('button'); if (b && !this.paused) setTimeout(() => { if (document.activeElement === b) b.blur(); }, 0); });
    $('leaveBtn').addEventListener('click', () => this.leave());
    $('boardBtn').addEventListener('click', () => this.showBoard(!this.boardOpen));
    $('boardClose').addEventListener('click', () => this.showBoard(false));
    $('deathGo').addEventListener('click', () => this.launch());
    for (const k of ['pointermove', 'pointerdown', 'wheel']) $('deathOv').addEventListener(k, e => { if (e.target.closest('.chips')) this.looking = performance.now(); }, { passive: true });
    $('swapNow').addEventListener('click', () => { const now = performance.now(), d = this.selectedFor(Game.rules.era); if (Game.swapNow(d, now)) { this.togglePause(false); this.cut(); this.toast('換上 ' + d.name); } else this.swapRow(now); });
    const sens = $('sensIn'); sens.value = P.sens; sens.addEventListener('input', () => { P.sens = +sens.value; this.save(); });
    const vol = $('volIn'); vol.value = P.vol; vol.addEventListener('input', () => { P.vol = +vol.value; AU.setVolume(P.vol); this.save(); });
    const inv = $('invIn'); inv.checked = P.invert; inv.addEventListener('change', () => { P.invert = inv.checked; this.save(); });
    const kin = $('kinvIn'); kin.checked = P.kinv; kin.addEventListener('change', () => { P.kinv = kin.checked; this.save(); });
    const aid = $('kaidIn'); aid.checked = P.kaid; aid.addEventListener('change', () => { P.kaid = aid.checked; this.save(); });
    const arr = $('karrIn'); arr.checked = P.karr; arr.addEventListener('change', () => { P.karr = arr.checked; this.scheme(); this.save(); });
    const mot = $('motionIn'); mot.checked = P.reduceMotion; mot.addEventListener('change', () => { P.reduceMotion = mot.checked; this.save(); });
    // settings and help: the same sheets from the main menu and in flight
    const sheet = (ov, open, close) => { const el = $(ov), set = on => { el.hidden = !on; if (on && Input.releaseLock) Input.releaseLock(); }; open.forEach(b => $(b).addEventListener('click', () => { set(true); AU.click(); })); $(close).addEventListener('click', () => set(false)); el.addEventListener('pointerdown', e => { if (e.target === el) set(false); }); return set; };
    this.sheets = [sheet('setOv', ['setBtn', 'setBtn2'], 'setClose'), sheet('helpOv', ['helpBtn', 'helpBtn2'], 'helpClose')];
    window.addEventListener('keydown', e => { if (e.code !== 'Escape') return; if (!$('setOv').hidden || !$('helpOv').hidden) { this.sheets.forEach(f => f(false)); e.stopImmediatePropagation(); } }, true);
    const fpsIn = $('fpsIn'); fpsIn.checked = P.fps; fpsIn.addEventListener('change', () => { P.fps = fpsIn.checked; this.save(); });
    if (document.fullscreenEnabled) for (const id of ['fullBtn', 'fullBtn2']) { $(id).hidden = false; $(id).addEventListener('click', () => this.toggleFull()); }
    document.addEventListener('fullscreenchange', () => { const on = !!document.fullscreenElement; for (const id of ['fullBtn', 'fullBtn2']) $(id).textContent = on ? '離開全螢幕' : '全螢幕'; if (!on && navigator.keyboard && navigator.keyboard.unlock) navigator.keyboard.unlock(); });
    const sayIn = $('sayIn'); sayIn.parentNode.hidden = typeof VOICE === 'undefined'; sayIn.checked = P.say; AU.say = P.say; sayIn.addEventListener('change', () => { P.say = AU.say = sayIn.checked; this.save(); });
    const bayIn = $('bayIn'); bayIn.checked = P.bayCam; bayIn.addEventListener('change', () => { P.bayCam = bayIn.checked; this.save(); });
    for (const [id, k, on] of [['blurIn', 'blur', 'blurOn'], ['dofIn', 'dof', 'dofOn']]) { const b = $(id); b.checked = Post[on] = P[k]; b.parentNode.hidden = R.direct; b.addEventListener('change', () => { P[k] = Post[on] = b.checked; this.save(); }); }
    this.seg('viewSeg', String(P.view), v => { P.view = +v; this.save(); if (Game.active) CAM.mode = P.view; }); this.seg('distSeg', String(P.dist), v => { P.dist = +v; this.save(); });
    this.seg('schemeSeg', P.scheme, v => { this.scheme(v); this.save(); });
    this.seg('kmodeSeg', P.kmode, v => { P.kmode = v; this.scheme(); this.save(); });
    this.seg('qualSeg', String(P.quality), v => { P.quality = +v; P.autoQ = false; GFX.set(P.quality); FX.budget = P.quality === 1 ? 0.5 : 1; this.qualNote(); this.save(); HD.wantAll(Game.me ? Game.me.def.id : this.selectedFor(this.era).id); });
    this.seg('teamSeg', '1', v => { const me = Game.me; if (me && Game.rules.mode === 'tdm') { me.team = +v; me.updateAccent(); if (me.alive) Game.spawnLocal(me, performance.now()); this.refreshPause(); } });
    const hostSet = (k, v) => { if (!this.canEditRules()) return; const r = {}; r[k] = v; Game.setRules(r, performance.now()); };
    this.seg('rMode', 'ffa', v => hostSet('mode', v)); this.seg('rEra', 'jet', v => hostSet('era', v));
    this.seg('rLim', '10', v => hostSet('lim', +v)); this.seg('rDiff', '1', v => hostSet('diff', +v));
    $('rBotMinus').addEventListener('click', () => hostSet('bots', Math.max(0, Game.rules.bots - 1)));
    $('rBotPlus').addEventListener('click', () => hostSet('bots', Math.min(8, Game.rules.bots + 1)));
    window.addEventListener('keydown', e => { if (e.code === 'Tab' && Game.active) { e.preventDefault(); if (!this.boardHeld) { this.boardHeld = true; this.showBoard(true); } } });
    window.addEventListener('keyup', e => { if (e.code === 'Tab' && this.boardHeld) { this.boardHeld = false; if (!(Game.rstate === 'over')) this.showBoard(false); } });
    this.scheme(P.scheme); window.addEventListener('resize', () => this.fit()); setTimeout(() => this.fit(), 0);
    FX.budget = P.quality === 1 ? 0.5 : 1;
    this.qualNote(); this.renderRooms(); this.netStatus();
  },
  // the level chosen by hand, or what suits the graphics card. gq marks settings made since the game looks at the card: older
  // ones are only ever raised, and not if the game itself had to go down to the lowest level
  startLevel(S) {
    const q = [1, 2, 3, 4].includes(S.quality) ? S.quality : 0; if (q && (S.autoQ === false || S.gq || q === 1 || window.__DF_TEST__)) return q;
    const g = window.__DF_TEST__ ? 2 : GFX.guess(); return Math.max(q, g);
  },
  // phones: keeps the buttons on the right clear of the bar at the top. pad: width they take up (the HUD stays out of it);
  // notch: what the camera cut-out takes on the left and on the right
  pad: 232, notch: [0, 0],
  fit() {
    // some browsers (Chrome on an iPhone held sideways) keep the page clear of the notch and report its width all the same
    const st = document.documentElement.style, clear = Input.touch && innerWidth > innerHeight && Math.max(screen.width, screen.height) - innerWidth > 30;
    for (const k of ['--l', '--r']) if (clear) st.setProperty(k, '0px'); else st.removeProperty(k);
    const bar = getComputedStyle(document.querySelector('.topbar')); this.notch = [bar.paddingLeft, bar.paddingRight].map(v => Input.touch ? Math.max(0, (parseFloat(v) || 14) - 14) : 0);
    const p = $('pad'); if (!Input.touch || !Game.active) return; p.style.transform = '';
    const top = $('pauseBtn').getBoundingClientRect().bottom + 8, k = clamp((innerHeight - top) / (innerHeight - $('tView').getBoundingClientRect().top), 0.6, 1);
    if (k < 1) p.style.transform = `scale(${k.toFixed(3)})`; this.pad = innerWidth - p.querySelector('.thr').getBoundingClientRect().left + 4;
  },
  qualNote() { document.body.classList.toggle('lite', this.prefs.quality === 1); const el = $('qualNote'); if (el) el.textContent = ['', '沒有獨立顯示卡或較舊的電腦適用：雲、陰影和特效用省力的畫法，精細模型只用在近距離的飛機。', '一般電腦適用：柔和的陰影、接觸陰影、環境遮蔽和景深。畫面不順時會自動微調解析度。', '有獨立顯示卡的電腦適用：螢幕的完整解析度，加上機身之間的即時反射、雲縫光束、更細的雲和陰影。', '高階顯示卡適用：用更高的解析度計算再縮小，反射、陰影和雲都是最細的。'][this.prefs.quality] || ''; this.cardNote(); },
  // graphics card, picture rate and size: a player who reports a problem can read it off here
  cardNote() { const el = $('cardNote'); if (el) el.textContent = `顯示卡：${GFX.cardName() || '瀏覽器沒有提供'}${this.rate ? `・目前每秒 ${this.rate} 幀` : ''}・畫面 ${R.cv.width} × ${R.cv.height}${R.W !== R.cv.width ? `（每幀計算 ${R.W} × ${R.H}）` : ''}${HD.off ? '' : `・精細模型 ${Object.keys(HD.models).length}／${HD_IDS.length}${HD.error && Object.keys(HD.models).length < HD_IDS.length ? `（${HD.error}）` : ''}`}`; },
  // the resolution that ran smoothly the last time on this computer is where the next visit starts
  recall() { const l = this.prefs.lvl; if (Array.isArray(l) && l[0] === GFX.q && l[1] >= 0 && l[1] < 1) GFX.setLevel(l[1]); },
  // pictures per second, counted twice a second
  count(now) { this.fN = (this.fN || 0) + 1; const t = now - (this.fT || 0); if (t < 500) return; if (Game.active && GFX.dynamic) { const l = Math.round(GFX.level * 20) / 20, o = this.prefs.lvl; if (!o || o[0] !== GFX.q || o[1] !== l) { this.prefs.lvl = [GFX.q, l]; this.save(); } } this.rate = t < 2000 ? Math.round(this.fN * 1000 / t) : 0; this.fT = now; this.fN = 0; if (!$('setOv').hidden) this.cardNote(); const o = $('fpsOut'); if (Game.active && this.prefs.fps && this.rate) { o.textContent = this.rate + ' FPS'; o.hidden = false; } else if (!o.hidden) o.hidden = true; },
  // called when even the lowest resolution of this level is too slow
  lowerQuality() { const P = this.prefs; if (!P.autoQ || P.quality <= 1) return; P.quality--; GFX.set(P.quality); FX.budget = P.quality === 1 ? 0.5 : 1; $('qualSeg')._set(String(P.quality)); this.qualNote(); this.save(); this.toast('為了保持順暢，畫質已自動調成「' + ['', '流暢', '標準', '精緻'][P.quality] + '」，可以在設定裡改回來。'); },
  boot(p, note) { const b = $('bootBar'); if (b) b.style.width = Math.round(p * 100) + '%'; if (note && $('bootNote')) $('bootNote').textContent = note; if (p >= 1) $('boot').classList.add('done'); },
  save() { const P = this.prefs; Store.write(Object.assign({}, P)); },
  // Who flies: the mouse (v = 'mouse'), or only the keys, and then the mouse turns the head (v = 'keys'). Without v: only the notes below the settings
  scheme(v) {
    const P = this.prefs, keys = (v || P.scheme) === 'keys', arr = P.kmode !== 'old' && !P.karr; if (v) { P.scheme = v; Input.scheme = Input.touch ? 'touch' : v; Input.dev = v; }
    $('schemeNote').textContent = keys ? `鍵盤飛，滑鼠${arr ? '或方向鍵' : ''}直接轉頭看（頭瞄），不用按住任何鍵；停一下、眼前沒有敵機就自己轉回前方。飛行中按 G 隨時切換。` : '飛機飛向滑鼠指的地方，鎖定用的虛線圈也跟著滑鼠走；按住右鍵可以轉頭看別的方向。飛行中按 G 換成全鍵盤。';
    $('kmodeNote').textContent = { easy: '左右是轉彎，飛機自己傾斜和拉桿，放開就改平。', stick: 'WASD 就是操縱桿：左右滾轉、上下推拉，畫面跟著飛機傾斜。', old: '方向鍵是操縱桿，W／S 油門，A／D 方向舵。' }[P.kmode]; $('kaidIn').parentNode.hidden = P.kmode !== 'easy'; $('karrIn').parentNode.hidden = P.kmode === 'old';
  },
  // G in flight: the other of the two
  flipScheme() {
    if (Input.touch) return; const keys = this.prefs.scheme !== 'keys'; $('schemeSeg')._set(keys ? 'keys' : 'mouse'); this.scheme(keys ? 'keys' : 'mouse'); this.prefs.hintG = 0; this.save(); Input.look.free = Input.look.latch = false; if (!keys) { Keys.reset(); Input.syncAim(); } Input.capture(); AU.click();
    this.toast(keys ? '全鍵盤：滑鼠和方向鍵直接轉頭看（頭瞄），不會動到飛機。再按 G 換回滑鼠瞄準' : '滑鼠瞄準：飛機飛向滑鼠指的地方');
  },
  // somebody has been flying with the keys for a while although the mouse is set to steer
  hintKeys() { if (this.prefs.hintG > 0 && !this.toastT) { this.prefs.hintG--; this.save(); this.toast('都用鍵盤飛嗎？按 G，滑鼠就變成直接轉頭看（頭瞄），不用按住右鍵'); } },
  seg(id, val, cb) {
    const el = $(id); if (!el) return;
    const set = v => el.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === String(v))));
    set(val);
    el.addEventListener('click', e => { const b = e.target.closest('button'); if (!b || b.disabled) return; set(b.dataset.v); cb(b.dataset.v); });
    el._set = set;
  },
  // ---------- hangar ----------
  list(era) { return AC_DEFS.filter(d => d.era === era); },
  selectedFor(era) { const id = era === 'prop' ? this.prefs.acProp : this.prefs.acJet; return AC_BY_ID[id] && AC_BY_ID[id].era === era ? AC_BY_ID[id] : this.list(era)[0]; },
  setEra(era) {
    this.era = this.prefs.era = era;
    $('eraJet').setAttribute('aria-pressed', String(era === 'jet')); $('eraProp').setAttribute('aria-pressed', String(era === 'prop'));
    this.renderChips($('chips'), era);
    this.updateHangarPlane(); this.renderSpec(); this.save();
  },
  // one chip for each aircraft of the era. choose: what a click does in flight (in the menu: show it in the hangar)
  renderChips(host, era, choose) {
    const cur = this.selectedFor(era), mark = d => host.querySelectorAll('.chip').forEach(x => x.setAttribute('aria-pressed', String(x.dataset.id === d.id))); host._mark = mark;
    if (host._era === era) { mark(cur); return; } host._era = era; host.textContent = '';
    for (const d of this.list(era)) {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'chip'; { const cv = document.createElement('canvas'), nm = document.createElement('span'); cv.width = cv.height = 96; Shape.show(cv, d, s => { const c = cv.getContext('2d'); c.clearRect(0, 0, 96, 96); Shape.draw(c, s, 48, 48, 92, 0, { body: 'rgba(214,230,238,0.3)', art: '#ffffff', line: '#ffffff', w: 1.5 }); }); nm.textContent = d.name.replace(/戰鬥機$/, '').replace(/^F-CK-1 /, ''); b.append(cv, nm); b.title = d.name; b.dataset.id = d.id; } b.setAttribute('aria-pressed', String(d === cur));
      b.addEventListener('click', () => {
        if (choose) { choose(d); return; }
        if (era === 'prop') this.prefs.acProp = d.id; else this.prefs.acJet = d.id;
        mark(d); this.save(); this.updateHangarPlane(); this.renderSpec(); AU.click();
      });
      host.appendChild(b);
    }
  },
  stepAc(dir) {
    const L = this.list(this.era), cur = this.selectedFor(this.era), i = (L.indexOf(cur) + dir + L.length) % L.length;
    if (this.era === 'prop') this.prefs.acProp = L[i].id; else this.prefs.acJet = L[i].id;
    this.renderChips($('chips'), this.era); this.updateHangarPlane(); this.renderSpec(); this.save();
  },
  updateHangarPlane() {
    if (!R.ok) return;
    const def = this.selectedFor(this.era);
    if (!this.hangarPlane) this.hangarPlane = new Plane({ key: 'hangar', owner: 'hangar', local: true, name: 'hangar', color: this.prefs.color, ac: def });
    const p = this.hangarPlane; p.color = this.prefs.color; p.setAircraft(def); p.alive = true; p.hp = def.st.hp; p.ctrl.thr = 0.55;
    p.mR = def.wR ? def.wR.n : 0; p.mI = def.wI ? def.wI.n : 0; p.abFuel = def.perf.abFuel;
    HD.want(def.id, true);
  },
  // The detailed model of the aircraft in view is still on its way: after a moment a better stand-in and how far the download has got
  modelNote(now) {
    const id = this.hangarPlane ? this.hangarPlane.def.id : ''; if (this.mId !== id) { this.mId = id; this.mT = now; }
    const s = HD.state[id], late = !!s && !HD.off && !HD.models[id] && now - this.mT > 700, k = HD.got[id] || 0; if (late) HD.stand(id);
    const tx = !late ? '' : s === 'failed' ? '精細模型下載失敗，先用簡化模型' : s === 'waiting' ? '下載中斷，馬上重試…' : k < 1 ? `精細模型下載中 ${Math.round(k * 100)}%` : '精細模型準備中…'; if (tx === this.mTx) return; this.mTx = tx;
    const el = $('hdNote'), bar = el.querySelector('i'), b = el.querySelector('button'); el.hidden = !tx; if (!tx) return; el.querySelector('span').textContent = tx; bar.hidden = s === 'failed' || s === 'waiting'; bar.firstChild.style.width = Math.round(k * 100) + '%'; b.hidden = s !== 'failed'; b.onclick = () => { HD.want(id, true); this.mT = now; };
  },
  renderSpec() {
    const d = this.selectedFor(this.era), el = $('spec'), L = this.list(this.era), st = d.st, jet = d.era === 'jet', E = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt !== undefined) e.textContent = txt; return e; };
    const fmt = v => Math.round(v).toLocaleString('en-US'); el.textContent = '';
    const lab = E('div', 'lab'); lab.innerHTML = '<span>Data sheet <small>規格</small></span>'; lab.append(E('small', '', `${L.indexOf(d) + 1} / ${L.length}`));
    const tags = E('div', 'tags'); [d.country, d.first + ' 年首飛', `機長 ${d.len} m`, `翼展 ${d.span} m`].concat(d.est ? ['估計值'] : []).forEach(t => tags.append(E('i', '', t)));
    // bars run from the weakest to the strongest aircraft of the era; the amber mark is the average
    const M = E('div', 'meters'), rows = [['極速', x => x.st.vab, 'km/h'], ['轉向', x => x.st.wb, '°/秒'], ['滾轉', x => x.st.roll, '°/秒'], ['加速', x => x.st.aab, 'm/s²'], ['爬升', x => x.st.vcl, 'km/h'], ['耐久', x => x.st.hp, '']];
    if (!jet) rows.push(['火力', x => x.st.gunRate * x.st.gunDmg * 1.35, '/秒']);
    for (const [k, f, u] of rows) { const all = L.map(f), lo = Math.min(...all), hi = Math.max(...all), q = v => 22 + 78 * (hi > lo ? (v - lo) / (hi - lo) : 1), bar = E('div', 'meter'), i = E('i'), m = E('u'), b = E('b', '', fmt(f(d))); i.style.width = q(f(d)) + '%'; m.style.left = q(all.reduce((a, c) => a + c, 0) / all.length) + '%'; bar.append(i, m); if (u) b.append(E('small', '', u)); M.append(E('span', '', k), bar, b); }
    const fig = E('figure'), cv = E('canvas', 'em'), cap = E('figcaption'); cv.width = 640; cv.height = 256; cap.append(E('span', '', '轉向速率（°/秒）與空速（km/h）'), E('span', '', '虛線：過載 G')); fig.append(cv, cap); this.drawEM(cv, d, L);
    el.append(lab, E('h2', '', d.name), E('div', 'en', d.en), tags, M, fig);
    if (d.wR || d.wI) {
      const box = E('div', 'loadout'), lc = E('canvas'), arms = E('div', 'arms'); lc.width = lc.height = 224; Shape.show(lc, d, () => this.drawStations(lc, d)); for (const w of [d.wR, d.wI]) if (w) { const q = E('div'), b = E('b'); b.append(E('em', '', w.n + '×'), document.createTextNode(w.m.name)); q.append(b); [`${w.m.cls}${w.m.type === 'ir' ? '紅外線' : '雷達'}彈`, `鎖定 ${w.m.lock} 公里`, `傷害 ${w.m.dmg}`, `極速 M${+w.m.mach.toFixed(1)}`, `過載 ${w.m.g} G`].forEach((s, i) => q.append(i ? '・' : '', E('span', '', s))); arms.append(q); } box.append(lc, arms); el.append(box);
    }
    const dl = E('dl', 'facts'), facts = [['機砲', st.heat ? `${d.gun}，每秒 ${st.gunRate} 發，連射 ${st.heat.t} 秒會過熱` : d.gun], ['最佳速度', `${fmt(st.vc)} km/h 附近轉得最快`], ['軍用推力', `${fmt(st.vmax)} km/h`], ['高空', `${fmt(HIGH.from)} 公尺以上快 ${HIGH.k} 倍：${jet ? '後燃' : 'WEP'} ${fmt(st.vab * HIGH.k)}、軍用推力 ${fmt(st.vmax * HIGH.k)} km/h`], ['失速', `${fmt(st.vs)} km/h`], [jet ? '後燃器' : 'WEP', `${st.abFuel} 秒，${st.abRegen} 秒回滿`]];
    if (jet) facts.push(['雷達', `${st.radar} 公里，掃描 ±${st.scan}°`], ['頭瞄', '離機頭 ' + [d.wI, d.wR].filter(Boolean).map(w => `${Math.round(W.hmsLimit({ perf: d.perf }, w.m) * RAD)}°（${w.m.type === 'ir' ? '紅外線' : '雷達'}彈）`).join('、') + '內可鎖定'], ['熱焰彈', `一次灑一整排，持續 ${st.flareDur} 秒，冷卻 ${st.flareCd} 秒`]);
    for (const [k, v] of facts) dl.append(E('dt', '', k), E('dd', '', v));
    el.append(dl, E('p', '', d.note + (d.est && !d.note.includes('估計') ? '（數值為估計值）' : '')));
    const cr = HD_CREDIT[d.id]; if (cr) el.append(E('p', 'credit', cr[1] ? `3D 模型：${cr[0]}，作者 ${cr[1]}（${cr[2]}，Sketchfab）` : `3D 模型：${cr[0]}，為這個遊戲用 Blender 自製`));
    const mc = [d.wR, d.wI].map(w => { const m = w && MSL_HD[w.m.id] && MSL_CREDIT[MSL_HD[w.m.id][0]]; return m ? `${m[0]}，作者 ${m[1]}（${m[2] || 'CC BY 4.0'}）` : ''; }).filter((v, i, a) => v && a.indexOf(v) === i);
    if (mc.length) el.append(E('p', 'credit', '飛彈模型：' + mc.join('；') + '，Sketchfab'));
  },
  // turn performance chart: this aircraft against the others of its era, with lines of equal G
  drawEM(cv, d, L) {
    const c = cv.getContext('2d'), W = cv.width, H = cv.height, vm = d.era === 'jet' ? 1600 : 760, tm = d.era === 'jet' ? 46 : 42, X = v => 46 + (W - 60) * v / vm, Y = t => H - 30 - (H - 46) * t / tm, line = (def, col, w) => { c.strokeStyle = col; c.lineWidth = w; c.beginPath(); let on = false; for (let v = def.st.vs; v <= def.st.vab; v += vm / 200) { const t = Plane.prototype.turnRate.call({ perf: def.perf }, v / 3.6) * RAD, x = X(v), y = Y(t); if (on) c.lineTo(x, y); else { c.moveTo(x, y); on = true; } } c.stroke(); };
    c.clearRect(0, 0, W, H); c.font = '17px "B612 Mono", monospace'; c.fillStyle = 'rgba(163,181,191,0.75)'; c.strokeStyle = 'rgba(168,196,214,0.13)'; c.lineWidth = 1.5; c.textAlign = 'center'; for (let v = 0; v <= vm; v += vm > 1000 ? 400 : 200) { c.beginPath(); c.moveTo(X(v), 12); c.lineTo(X(v), H - 30); c.stroke(); c.fillText(v, clamp(X(v), 24, W - 24), H - 10); } c.textAlign = 'right'; for (let t = 0; t <= tm; t += 10) { c.beginPath(); c.moveTo(46, Y(t)); c.lineTo(W - 14, Y(t)); c.stroke(); if (t) c.fillText(t, 38, Y(t) + 6); }
    c.save(); c.beginPath(); c.rect(46, 12, W - 60, H - 42); c.clip(); c.setLineDash([5, 8]); c.strokeStyle = 'rgba(168,196,214,0.34)'; c.textAlign = 'left'; for (const g of d.era === 'jet' ? [4, 8, 12] : [3, 6, 9]) { c.beginPath(); for (let v = 40; v <= vm; v += 20) { const y = Y(g * 9.81 / (v / 3.6) * RAD); if (v === 40) c.moveTo(X(v), y); else c.lineTo(X(v), y); } c.stroke(); const vx = vm * 0.9; c.fillText(g + 'G', X(vx), Y(g * 9.81 / (vx / 3.6) * RAD) - 7); } c.setLineDash([]);
    for (const o of L) if (o !== d) line(o, 'rgba(163,190,205,0.2)', 2); line(d, 'rgba(255,180,60,0.28)', 9); line(d, '#ffb43c', 3.4); c.restore();
  },
  // the outline from above with the missiles at their stations (amber = infrared, white = radar)
  drawStations(cv, d) {
    const c = cv.getContext('2d'), n = cv.width, o = Shape.of(d), m = acModel(d), k = n / 2 / (o ? o.r : m.radius) * 0.96, r = n / 2; c.clearRect(0, 0, n, n); if (o) Shape.draw(c, o, r, r, n * 0.96, 0, { art: 'rgba(196,216,226,0.8)', line: '#c4d8e2', w: 1.4 });
    const at = MFD.stations(m, k, 13); for (const [w, arr, col] of [[d.wR, m.pylR, '#f3f8fa'], [d.wI, m.pylI, '#ffb43c']]) if (w) arr.slice(0, w.n).forEach(p => { const x = r + at.get(p)[0], y = r + at.get(p)[1], l = 13; c.fillStyle = col; c.beginPath(); c.moveTo(x, y - l); c.lineTo(x + 2.6, y - l + 6); c.lineTo(x + 2.6, y + l - 5); c.lineTo(x + 6, y + l); c.lineTo(x - 6, y + l); c.lineTo(x - 2.6, y + l - 5); c.lineTo(x - 2.6, y - l + 6); c.closePath(); c.fill(); });
  },
  renderHangar(now, dt) {
    const p = this.hangarPlane; if (!p) return;
    const stage = $('stage').getBoundingClientRect();
    if (!this.dragging) { this.idleT += dt; if (this.idleT > 1.5) this.yaw += dt * 0.32; }
    const m = p.model, C = R.cam;
    const fit = Math.max(120, Math.min(stage.width * 0.78, stage.height * 1.45));
    const fov = 30 * DEG, dist = m.radius / Math.tan(fov / 2) * (R.cssH / fit) * 0.92 * this.zoom;
    // the F-22 also opens its weapon bays; as long as nobody turns the aircraft, the camera dives below it for that
    const idle = !this.dragging && this.idleT > 1.5, cyc = p.def.bays ? 20 : 10, t = (now / 1000) % cyc, bays = p.def.bays && p.hd && t > 5.2 && t < 13;
    this.dip = clamp((this.dip || 0) + (bays && idle && !this.prefs.reduceMotion ? dt : -dt) / 1.4, 0, 1); if (!this.dragging && this.idleT > 8 && this.camPitch < 0.2) this.camPitch = Math.min(0.2, this.camPitch + dt * 0.2);
    const dip = smooth(0, 1, this.dip), pitch = this.pitchNow = this.pitchOverride !== undefined ? this.pitchOverride : lerp(this.camPitch, Math.min(this.camPitch, -0.62), dip);
    C.fov = fov; C.near = 0.5; C.far = 60000;
    // the aircraft cruises slowly through the real sky; the camera flies along with it
    const H = this.home || (this.home = new V3(-2600, 2350, 5200)); H.z -= dt * 42; if (H.z < -16384) H.z += 32768;
    p.pos.copy(H); p.q.ident(); p.speed = 160;
    C.pos.set(Math.sin(this.yaw) * Math.cos(pitch) * dist, Math.sin(pitch) * dist, Math.cos(this.yaw) * Math.cos(pitch) * dist);
    C.pos.scale(1 - 0.13 * dip); C.q.lookDir(_a.copy(C.pos).scale(-1).norm(), _b.set(0, 1, 0)); const lamp = dip > 0.01 ? { x: H.x - _a.x * 12, y: H.y - _a.y * 12, z: H.z - _a.z * 12, p: 34 * dip, t: 0, life: 1, r: 1, g: 1, b: 1 } : null; C.pos.add(H);   // (the belly is in the shade: a lamp next to the camera)
    C.ox = (stage.left + stage.width / 2) - R.cssW / 2; C.oy = (stage.top + stage.height / 2) - R.cssH / 2;
    this.modelNote(now);
    // pre-flight "control check" every 10 s (stick back/forward, roll right/left, rudder right/left);
    // the F-14 also folds its wings back and spreads them again
    const o = this.ctrlOverride; // tests: [pitch, roll, yaw, speed]
    if (bays) for (let i = 0; i < 4; i++) if (t > (i < 2 ? 6.2 : 7.2) && t < 12.3) { p.bayT[i] = 0.1; p.bayV[i] = 1.5; }
    p.ctrl.pitch = o ? o[0] : t < 1.4 ? Math.sin(t / 1.4 * TAU) : 0;
    p.ctrl.roll = o ? o[1] : t >= 1.6 && t < 3 ? Math.sin((t - 1.6) / 1.4 * TAU) : 0;
    p.ctrl.yaw = o ? o[2] : t >= 3.2 && t < 4.6 ? Math.sin((t - 3.2) / 1.4 * TAU) : 0;
    if (p.def.id === 'f14') p.speed = o ? o[3] || 140 : (now / 1000) % 20 >= 10 ? 330 : 140;
    p.abOn = !p.st.prop && !o && !this.prefs.reduceMotion && (p.def.bays ? t > 14.2 && t < 18.2 : t > 5 && t < 7.8); p.ctrl.thr = p.abOn ? 1 : !o && !p.def.bays && t > 8.1 ? 0.15 : 0.62;   // and lights its afterburner, then closes the throttle (the F-15 puts out its air brake)
    p.visual(dt, now);
    R.frame++; R.turn(); R.setCamera(); Env.frame(); AO.step(4);
    Shadow.begin(); if (Shadow.on) p.castShadow(); Shadow.end();
    Env.bind(); Env.updateProbe(); FX.lights(lamp); Clouds.render();
    R.begin(); if (R.direct) R.drawSky(); p.drawBody(true); Light.run(); Clouds.drawPuffs(); p.drawFlames(now);
    Post.focus.d = dist; Post.focus.far = 6; Post.focus.near = Post.focus.air = 0; Post.run(); R.keep();
  },
  // ---------- go / leave ----------
  updateGo() {
    const online = this.tab === 'online';
    const side = $('goSide'); side.textContent = '';
    const sm = document.createElement('small'); sm.textContent = online ? '加入房間' : '單人練習';
    side.append(sm, document.createTextNode(online ? (Net.cleanCode($('codeIn').value) || '—') : `AI × ${this.prefs.pBots}`));
    $('goBtn').disabled = online && Net.status !== 'ready';
  },
  async go() {
    AU.init(); AU.setVolume(this.prefs.vol);
    const P = this.prefs; P.name = cleanName($('nameIn').value) || P.name; this.save();
    if (this.tab === 'online') {
      if (Net.status !== 'ready') { this.netStatus(); return; }
      const code = Net.cleanCode($('codeIn').value) || Net.newCode();
      $('codeIn').value = code; P.code = code; this.save();
      const room = Net.rooms.find(r => r.code === code);
      if (room && room.era !== this.era) this.setEra(room.era);
      $('goBtn').disabled = true; $('netNote').textContent = '正在加入房間 ' + code + '…';
      const ok = await Net.join(code);
      $('goBtn').disabled = false;
      if (!ok) { $('netNote').textContent = '加入失敗，請再試一次。'; return; }
      Game.start('online', { era: this.era, bots: 0 });
      $('roomCode').textContent = code;
    } else {
      Game.start('practice', { mode: P.pMode, lim: P.pLim, era: this.era, bots: P.pBots, diff: P.pDiff });
      $('roomCode').textContent = '練習';
    }
    this.enterFlight();
  },
  enterFlight() {
    $('menu').hidden = true; $('ingame').hidden = false; document.body.classList.add('flying');
    this.paused = false; this.overShown = false; CAM.mode = this.prefs.view;
    $('touch').hidden = !Input.touch; this.fit();
    this.netStatus(); this.refreshInfo(true);
    const K = this.prefs.kmode === 'old' ? '方向鍵操縱，A／D 方向舵，W／S 油門' : `A／D ${this.prefs.kmode === 'easy' ? '左右轉彎' : '左右滾轉'}，${this.prefs.kinv ? 'W 抬頭、S 低頭' : 'S 抬頭、W 低頭'}`;
    if (!Input.touch) this.toast(Input.scheme === 'mouse' ? `滑鼠指向哪裡就飛向哪裡，虛線圈套到敵機就按空白鍵發射。按住右鍵轉頭看；只想用鍵盤飛就按 G。` : `${K}。滑鼠${this.prefs.kmode !== 'old' && !this.prefs.karr ? '或方向鍵' : ''}直接轉頭看，虛線圈套到敵機就按 K 或空白鍵發射。`);
    this.cut(); Input.capture();
    if (Input.touch && innerHeight > innerWidth) $('rotateHint').hidden = false;
  },
  async leave() {
    Input.releaseLock();
    this.paused = false; $('pauseOv').hidden = true; this.picking = false; this.showBoard(false); $('deathOv').hidden = true; this.wasDown = false; this.next = null; document.body.classList.remove('down'); this.veil(false);
    const wasOnline = Game.kind === 'online';
    Game.stop();
    if (wasOnline) await Net.leave();
    $('ingame').hidden = true; $('menu').hidden = false; document.body.classList.remove('flying');
    AU.engine(false, 0, false, 0, false, 1); AU.setLock(0);
    this.updateHangarPlane(); this.netStatus(); this.renderRooms();
  },
  // ---------- in-flight overlays ----------
  togglePause(force) {
    if (!Game.active) return;
    const open = typeof force === 'boolean' ? force : !this.paused;
    this.paused = open;
    $('pauseOv').hidden = !open;
    if (!open && document.activeElement && document.activeElement.blur) document.activeElement.blur();
    if (!open) Input.capture();
    if (open) { Input.releaseLock(); this.refreshPause(); this.renderChips($('pauseChips'), Game.rules.era, d => this.choose(d)); this.swapRow(performance.now()); }
  },
  // the player picks an aircraft in flight (menu) or after being shot down (panel): it is made ready at once, in both places
  next: null,
  choose(d) {
    const era = d.era; if (era === 'prop') this.prefs.acProp = d.id; else this.prefs.acJet = d.id; this.save(); Game.pendingAc = d; AU.click();
    for (const id of ['pauseChips', 'deathChips', 'boardChips']) if ($(id)._era === era) $(id)._mark(d);
    this.ready(d); this.swapRow(performance.now());
  },
  ready(d) {
    if (this.next === d) return; this.next = d; const p = this.hangarPlane; if (!p) return; p.color = this.prefs.color; p.setAircraft(d); p.alive = true; p.hp = d.st.hp; p.mR = d.wR ? d.wR.n : 0; p.mI = d.wI ? d.wI.n : 0; HD.want(d.id, true);
    const E = (host, L) => { host.textContent = ''; for (const [n, tx] of L) { if (n) { const e = document.createElement('em'); e.textContent = n; host.append(e); } host.append(tx); } };
    $('nextName').textContent = d.name; E($('nextArms'), d.wR || d.wI ? [d.wR, d.wI].filter(Boolean).map((w, i) => [w.n + '×', w.m.name + (i ? '' : '　')]) : [['', d.gun]]);
    $('nextStat').textContent = `極速 ${Math.round(d.st.vab).toLocaleString('en-US')} km/h（高空 ${Math.round(d.st.vab * HIGH.k).toLocaleString('en-US')}）・轉向 ${Math.round(d.st.wb)}°/秒・滾轉 ${Math.round(d.st.roll)}°/秒`;
  },
  // flight menu: put the chosen aircraft on at once
  swapRow(now) {
    const me = Game.me, d = Game.active ? this.selectedFor(Game.rules.era) : null, show = !!(me && d && me.alive && me.def !== d), why = show ? Game.whyNoSwap(now) : '';
    $('swapNote').textContent = !me || !d || me.def === d && me.alive ? '點一架就能換' : me.alive ? `下次出擊時換上 ${d.name}` : `重生時換上 ${d.name}`; $('swapRow').hidden = !show; if (!show) return;
    $('swapNow').disabled = !!why; $('swapNow').textContent = '立刻換上 ' + d.name.replace(/戰鬥機$/, ''); $('swapWhy').textContent = why || '會重新從戰場外圍出擊，不算陣亡';
  },
  // full screen; where the browser allows it, Esc then opens the flight menu instead of leaving full screen (hold it to leave)
  async toggleFull() {
    try {
      if (document.fullscreenElement) { await document.exitFullscreen(); return; }
      await document.documentElement.requestFullscreen({ navigationUI: 'hide' }); if (navigator.keyboard && navigator.keyboard.lock) navigator.keyboard.lock(['Escape']).catch(() => {});
    } catch (e) { this.toast('瀏覽器不允許，請按 F11 切換全螢幕。'); }
  },
  canEditRules() { return Game.kind === 'practice' || (Game.kind === 'online' && Net.isHost(performance.now())); },
  refreshPause() {
    if (!Game.active) return;
    const r = Game.rules, edit = this.canEditRules();
    const note = Game.kind === 'online' ? `房間 ${Net.code} · ${Net.playerCount()} 位飛行員 · 第 ${Game.round} 回合` : `單人練習 · 第 ${Game.round} 回合`;
    $('pauseNote').textContent = note + (Game.kind === 'online' ? '（聯機時遊戲不會暫停）' : '');
    $('hostNote').textContent = edit ? (Game.kind === 'online' ? '你是房主，可以調整' : '練習設定') : '只有房主能調整';
    for (const id of ['rMode', 'rEra', 'rLim', 'rDiff']) $(id).querySelectorAll('button').forEach(b => { b.disabled = !edit; });
    $('rBotMinus').disabled = !edit; $('rBotPlus').disabled = !edit;
    $('rMode')._set(r.mode); $('rEra')._set(r.era); $('rLim')._set(String(r.lim)); $('rDiff')._set(String(r.diff)); $('rBotOut').textContent = r.bots;
    const tdm = r.mode === 'tdm';
    $('teamField').hidden = !tdm;
    if (tdm && Game.me) $('teamSeg')._set(String(Game.me.team));
  },
  toast(msg) { const t = $('toast'); t.textContent = msg; t.hidden = false; this.toastT = performance.now() + 3600; },
  banner(main, sub) { $('bannerMain').textContent = main; $('bannerSub').textContent = sub || ''; $('banner').hidden = false; this.bannerT = performance.now() + 2200; },
  died(killer, weapon, now) {
    $('deathOv').hidden = false;
    $('deathLab').textContent = weapon >= 2 ? (weapon === 3 ? 'OUT OF AREA' : 'CRASHED') : 'SHOT DOWN';
    $('deathMain').textContent = killer && killer !== Game.me ? `被 ${killer.name} 用${WEAPON_NAME[weapon]}擊落` : (weapon === 3 ? '脫離戰區太久' : weapon === 2 ? '墜毀了' : '被擊落');
    // the mouse comes out by itself, all aircraft are there to choose from, and the one for the next take-off is made ready meanwhile
    this.wasDown = true; this.armed = false; this.looking = -1e9; this.goAt = 0; this.diedAt = now; document.body.classList.add('down'); Input.releaseLock(); $('toast').hidden = true;
    const era = Game.rules.era, d = this.selectedFor(era); this.renderChips($('deathChips'), era, a => { this.looking = performance.now(); this.armed = false; this.choose(a); }); this.next = null; this.ready(d);
  },
  // keys while shot down or between two rounds: left and right choose, Space or Enter takes off. What is pressed in the first moment was meant for flying
  pickKey(code) {
    const early = performance.now() - (this.picking ? this.pickT + 700 : this.diedAt) < 450, step = code === 'KeyA' || code === 'ArrowLeft' ? -1 : code === 'KeyD' || code === 'ArrowRight' ? 1 : 0;
    if (step && early) return true;
    if (step) { const L = this.list(Game.rules.era), i = L.indexOf(this.selectedFor(Game.rules.era)); this.looking = performance.now(); this.armed = false; this.choose(L[(i + step + L.length) % L.length]); return true; }
    if (code === 'Space' || code === 'Enter' || code === 'NumpadEnter') { if (!early && !this.picking) this.launch(); return true; }
    return false;
  },
  // off again: at once, or as soon as the wait is over
  launch() { const me = Game.me; if (!me || me.alive) return; if (!this.armed) AU.click(); this.armed = true; },
  // The wait is over: does the take-off happen now? Whoever has not touched anything goes at once with the same aircraft; whoever is choosing gets
  // a moment after every change. The picture goes dark just before
  LOOK: 2600,
  autoRespawn(now) {
    if (this.paused || (!this.armed && now - this.looking < this.LOOK)) { if (this.goAt) { this.goAt = 0; this.veil(false); } return false; }
    if (!this.goAt) { this.goAt = now + 160; this.veil(true); } return now >= this.goAt;
  },
  // the picture goes dark for a moment (cut: at once) and comes back
  veil(on) { const v = $('veil'); v.classList.toggle('on', on); this.veilT = on ? performance.now() : 0; },
  cut() { const v = $('veil'); v.style.transition = 'none'; this.veil(true); requestAnimationFrame(() => requestAnimationFrame(() => { v.style.transition = ''; this.veil(false); })); },
  spawned() {
    $('deathOv').hidden = true; document.body.classList.remove('down'); this.veil(false); this.goAt = 0; this.next = null; Input.begin();
    if (this.wasDown) { this.wasDown = false; if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); if (!this.paused) Input.capture(); }
  },
  roundOver() { this.overShown = true; this.showBoard(true, true); },
  roundStart(n) { if (this.overShown) { this.overShown = false; this.showBoard(false); } if (n > 1) this.banner(`第 ${n} 回合`, '擊落數歸零，重新出擊'); },
  showBoard(open, over) {
    const end = open && (over || Game.rstate === 'over'), was = this.picking; this.boardOpen = open; this.picking = end; $('boardOv').hidden = !open; $('boardSwap').hidden = !end; document.body.classList.toggle('ended', end);
    if (open) this.renderBoard(end);
    if (end && !was) { this.pickT = performance.now(); this.renderChips($('boardChips'), Game.rules.era, d => this.choose(d)); Input.releaseLock(); }
    if (was && !end && !this.paused) Input.capture();
  },
  renderBoard(over) {
    const body = $('boardBody'); body.textContent = '';
    const rows = Game.planes.filter(p => p.key !== 'hangar').slice().sort((a, b) => b.kills - a.kills || a.deaths - b.deaths);
    for (const p of rows) {
      const tr = document.createElement('tr'); if (p === Game.me) tr.className = 'me';
      const n = document.createElement('td'); const sw = document.createElement('span'); sw.className = 'sw'; sw.style.background = p.team ? TEAM_COL[p.team] : p.color; n.append(sw, document.createTextNode(p.name));
      const a = document.createElement('td'); a.textContent = p.def.name;
      const k = document.createElement('td'); k.className = 'num'; k.textContent = p.kills;
      const d = document.createElement('td'); d.className = 'num'; d.textContent = p.deaths;
      tr.append(n, a, k, d);
      if (Net.kind === 'web' && Game.kind === 'online') {
        const c = document.createElement('td'); c.className = 'num';
        const info = !p.local && p.idx === 0 ? Net.peerInfo(p.owner) : null;
        c.textContent = info ? (info.route === 'p2p' ? '直連' : '轉送') + (info.ms ? ` ${info.ms}ms` : '') : '—';
        tr.appendChild(c);
      }
      body.appendChild(tr);
    }
    $('pingHead').hidden = !(Net.kind === 'web' && Game.kind === 'online');
    const tdm = Game.rules.mode === 'tdm', ts = Game.teamScores();
    $('teamSum').hidden = !tdm; if (tdm) $('teamSum').innerHTML = `<span style="color:${TEAM_COL[1]}">藍隊 ${ts[1]}</span><span style="color:${TEAM_COL[2]}">紅隊 ${ts[2]}</span>`;
    $('boardTitle').textContent = over ? `${Game.winner} 獲勝` : '計分板';
    this.boardNoteTick();
  },
  boardNoteTick() {
    const el = $('boardNote');
    if (Game.rstate === 'over') el.textContent = `下一回合 ${Math.max(0, Math.ceil((Game.nextAt - performance.now()) / 1000))} 秒後開始`;
    else el.textContent = Game.rules.mode === 'tdm' ? `先擊落 ${Game.rules.lim} 架的隊伍獲勝` : `先擊落 ${Game.rules.lim} 架的飛行員獲勝`;
  },
  refreshRoster() { if (this.boardOpen) this.renderBoard(Game.rstate === 'over'); },
  refreshInfo(force) {
    const now = performance.now();
    if (!force && now - this.lastInfo < 250) return;
    this.lastInfo = now;
    const r = Game.rules;
    let s = `第 ${Game.round} 回合 · ${r.mode === 'tdm' ? '紅藍對抗' : '個人混戰'} · 先擊落 ${r.lim}`;
    if (Game.kind === 'online') { s += ` · ${Net.playerCount()} 人` + (Net.isHost(now) ? ' · 房主' : ''); const ls = Net.linkSummary(); if (ls) s += ' · ' + ls; }
    $('roundInfo').textContent = s;
  },
  tick(now) {
    if (this.toastT && now > this.toastT) { this.toastT = 0; $('toast').hidden = true; }
    if (this.bannerT && now > this.bannerT) { this.bannerT = 0; $('banner').hidden = true; }
    const me = Game.me;
    if (me && !me.alive) {
      const T = me.respawnAt - this.diedAt, wait = this.armed ? 0 : this.looking + this.LOOK - now, left = Math.max(0, me.respawnAt - now, wait), b = $('deathGo'), tx = this.goAt ? '' : (left / 1000).toFixed(1); if (this.cTx !== tx) { this.cTx = tx; $('deathCount').textContent = tx; }
      b.style.setProperty('--p', clamp(1 - left / Math.max(1, wait > me.respawnAt - now ? this.LOOK : T), 0, 1).toFixed(3)); const id = this.next && this.next.id, k = HD.got[id] || 0, st = HD.state[id];
      const sub = this.armed ? 'CLEARED FOR TAKE-OFF' : st === 'loading' || st === 'queued' ? `模型下載中 ${Math.round(k * 100)}%` : 'REMOVE BEFORE FLIGHT'; if (this.dTx !== sub) { this.dTx = sub; $('deathSub').textContent = sub; }
    }
    if (this.paused && Game.active && now - (this.swT || 0) > 400) { this.swT = now; this.swapRow(now); }
    // a new round: another sky and another place, so the picture goes dark for a moment as well
    if (Game.rstate === 'over' && !this.veilT && !this.paused && Game.nextAt - now < 160 && Game.nextAt - now > -300) this.veil(true); if (this.veilT && !this.goAt && now - this.veilT > 900) this.veil(false);
    if (this.boardOpen && Game.rstate === 'over') this.boardNoteTick();
    this.refreshInfo(false);
    if (Input.touch) $('rotateHint').hidden = !(innerHeight > innerWidth);
  },
  toggleMute() { AU.setMuted(!AU.muted); this.toast(AU.muted ? '已靜音（M 恢復）' : '已恢復聲音'); },
  async copyInvite(code) {
    const url = Net.inviteUrl(code);
    if (!url) { this.toast('房間代碼：' + code); return; }
    let ok = false;
    try { await navigator.clipboard.writeText(url); ok = true; } catch (e) {
      try { const t = document.createElement('textarea'); t.value = url; t.style.position = 'fixed'; t.style.opacity = '0'; document.body.appendChild(t); t.select(); ok = document.execCommand('copy'); t.remove(); } catch (e2) { ok = false; }
    }
    if (Game.active) this.toast(ok ? '邀請連結已複製，貼給同學就能加入 ' + code : '複製失敗，請把這個網址傳給同學：' + url);
    else { const n = $('netNote'); n.className = 'note ok'; n.textContent = ok ? `已複製邀請連結：${url}` : `複製失敗，請手動傳這個網址：${url}`; }
  },
  netStatus() {
    const note = $('netNote'), dot = $('netDot'), web = Net.kind === 'web';
    if (note) {
      const inv = this.invited ? `已帶入邀請的房間 ${this.invited}，選好戰機按起飛就會加入。` : '';
      if (Net.status === 'checking') { note.className = 'note'; note.textContent = inv + '正在連線到多人伺服器…'; }
      else if (Net.status === 'ready') {
        note.className = 'note ok';
        note.textContent = inv || (web ? '多人連線就緒。按「複製邀請連結」傳給同學，對方點開連結就會帶入同一組房間代碼。' : '多人連線就緒。把房間代碼告訴朋友，對方在這個頁面輸入同一組代碼就能一起飛。');
      } else if (Net.status === 'reconnecting') { note.className = 'note err'; note.textContent = '多人伺服器斷線了，正在重新連線…'; }
      else {
        note.className = 'note err';
        note.textContent = web ? '連不上多人伺服器（學校或公司網路有時會擋），換個網路或開手機熱點再試；單人練習照常可以玩。'
          : '這個畫面無法連上多人房間（需要在 Claude 裡用登入的帳號開啟，並由你分享邀請）。單人練習照常可以玩。';
      }
    }
    const ib = $('inviteBtn'); if (ib) ib.hidden = !web;
    const ig = $('inviteGame'); if (ig) ig.hidden = !(web && Game.kind === 'online');
    if (dot) dot.className = 'dot' + (Game.kind === 'online' && !Net.connected ? ' warn' : '');
    this.updateGo();
  },
  renderRooms() {
    const host = $('rooms'); if (!host) return;
    host.textContent = '';
    if (!Net.rooms.length) { const p = document.createElement('p'); p.className = 'note'; p.textContent = Net.status === 'ready' ? '目前沒有其他人開的房間，直接起飛就會開一間新的。' : '—'; host.appendChild(p); return; }
    for (const r of Net.rooms) {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'room';
      const code = document.createElement('b'); code.textContent = r.code;
      const info = document.createElement('span'); info.textContent = `${r.host ? r.host + ' 的房間' : '房間'} · ${r.era === 'prop' ? '二戰螺旋槳' : '噴射機'} · ${r.mode === 'tdm' ? '紅藍對抗' : '個人混戰'}`;
      const n = document.createElement('i'); n.textContent = r.n + ' 人';
      b.append(code, info, n);
      b.addEventListener('click', () => { $('codeIn').value = r.code; this.prefs.code = r.code; if (r.era !== this.era) this.setEra(r.era); this.save(); AU.click(); });
      host.appendChild(b);
    }
  },
};
