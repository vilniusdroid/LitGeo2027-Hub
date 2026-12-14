/* LitGeo 2027 Hub — Offline-First Static PWA Engine */
(function () {
  'use strict';

  const STORAGE_KEY = 'litgeo_2027_hub_v1';
  const SW_CACHE_NAME = 'litgeo-2027-hub-v4';
  const DAY_MS = 86400000;

  const app = {
    state: {},
    plan: null,
    capitals: null,
    topo: null,
    exams: null,
    reference: null,
    manifest: null,
    objects: [],
    objectsById: {},
    worldGeo: null,
    allDecks: {},

    // Tab 2 Objects state
    objMode: 'multimedia', // multimedia | clues | map | encyclopedia
    srsQueue: [],
    currentObj: null,
    srsRevealed: false,
    srsTimerOn: true,
    srsTimerLeft: 30,
    srsTimerId: null,
    encPage: 1,
    encQuery: '',

    // Blank World Map Game state
    mapState: {
      scale: 1,
      tx: 0,
      ty: 0,
      renderedScale: 1,
      renderedTx: 0,
      renderedTy: 0,
      dragging: false,
      dragMoved: false,
      lastX: 0,
      lastY: 0,
      promptMode: 'clue', // clue | name
      target: null,
      guess: null, // { lat, lng, distKm }
      rounds: 0,
      totalKm: 0,
      greatHits: 0,
    },
    _encObserver: null,
    _mapBaseCache: null,

    // Tab 3 Trainer state
    trKey: null,
    trMode: 'flash',
    trOrder: [],
    trIdx: 0,
    trScore: 0,
    trTimerId: null,
    trLeft: 30,
    trLimit: 30,
    trOpts: [],
    trAns: '',

    // Tab 4 Schema timer
    scTimerId: null,
    scLeft: 600,

    // Modal state
    modalTaskId: null,
  };

  window.app = app;

  /* ── UTILITIES ── */
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function norm(s) {
    return String(s == null ? '' : s)
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '');
  }

  function shuf(arr) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }

  function todayKey() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  }

  function toast(msg) {
    const el = document.getElementById('toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.remove('show'), 2800);
  }

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      app.state = raw ? JSON.parse(raw) : {};
    } catch (e) {
      app.state = {};
    }
    if (!app.state.tasks) app.state.tasks = {};
    if (!app.state.schemas) app.state.schemas = {};
    if (!app.state.benchmarks) app.state.benchmarks = {};
    if (!app.state.best) app.state.best = {};
    if (!app.state.srs) app.state.srs = {};
    if (!app.state.hooks) app.state.hooks = {};
    if (!app.state.edits) app.state.edits = {};
    if (!app.state.priority) app.state.priority = {};
    if (!app.state.notes) app.state.notes = {};
    if (!app.state.dailyNew) app.state.dailyNew = {};
    if (!app.state.seminarQuestions) app.state.seminarQuestions = [];
  }

  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(app.state));
    } catch (e) {
      toast('Nepavyko išsaugoti į localStorage (galimai pilna atmintis).');
    }
  }

  function getObj(id) {
    const base = app.objectsById[id];
    if (!base) return null;
    const ed = app.state.edits[id];
    return ed ? Object.assign({}, base, ed) : base;
  }

  function getAllObjects() {
    return app.objects.map(o => (app.state.edits[o.id] ? Object.assign({}, o, app.state.edits[o.id]) : o));
  }

  async function fetchJSON(url) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}: ${url}`);
    return res.json();
  }

  function haversineKm(lat1, lng1, lat2, lng2) {
    const R = 6371;
    const toRad = d => (d * Math.PI) / 180;
    const dLat = toRad(lat2 - lat1);
    const dLng = toRad(lng2 - lng1);
    const a =
      Math.sin(dLat / 2) ** 2 +
      Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
    return Math.round(R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a)));
  }

  /* ── THEME, BACKUP & OFFLINE CACHE ── */
  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    const btn = document.getElementById('btnThemeToggle');
    if (btn) {
      btn.innerHTML = theme === 'dark'
        ? '☀️<span class="lbl-desktop"> Šviesi</span>'
        : '🌙<span class="lbl-desktop"> Tamsi</span>';
    }
    app._mapBaseCache = null;
    if (app.objMode === 'map') drawWorldMap();
  }

  function initHeaderControls() {
    const savedTheme = app.state.theme || 'light';
    applyTheme(savedTheme);

    const progBtn = document.getElementById('btnMobileProgress');
    const progStrip = document.getElementById('progressStrip');
    if (progBtn && progStrip) {
      progBtn.addEventListener('click', () => {
        const open = progStrip.classList.toggle('mobile-open');
        progBtn.classList.toggle('is-open', open);
        progBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
        progBtn.textContent = open ? 'Progresas ▴' : 'Progresas ▾';
      });
    }

    document.getElementById('btnThemeToggle').addEventListener('click', () => {
      const next = (app.state.theme || 'light') === 'light' ? 'dark' : 'light';
      app.state.theme = next;
      saveState();
      applyTheme(next);
    });

    document.getElementById('btnExportBackup').addEventListener('click', () => {
      const payload = {
        app: 'LitGeo 2027 Hub',
        storageKey: STORAGE_KEY,
        exportedAt: new Date().toISOString(),
        state: app.state,
      };
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `litgeo2027_backup_${todayKey()}.json`;
      a.click();
      URL.revokeObjectURL(url);
      toast('Atsarginė kopija atsisiųsta!');
    });

    const fileInput = document.getElementById('importFileInput');
    document.getElementById('btnImportBackup').addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', e => {
      const file = e.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        try {
          const parsed = JSON.parse(reader.result);
          const imported = parsed.state || parsed;
          if (!imported || typeof imported !== 'object') throw new Error('Blogas JSON');
          app.state = Object.assign({}, app.state, imported);
          saveState();
          loadState();
          applyTheme(app.state.theme || 'light');
          renderAll();
          toast('Pažanga sėkmingai importuota!');
        } catch (err) {
          toast('Klaida importuojant JSON failą.');
        }
      };
      reader.readAsText(file);
      fileInput.value = '';
    });

    let isCachingOffline = false;

    async function collectOfflineAssetUrls() {
      let manifest = app.manifest;
      if (!manifest || !Array.isArray(manifest.packs)) {
        manifest = await fetchJSON('./data/objects/manifest.json');
      }
      const packFiles = (manifest.packs || []).map(p => p.file).filter(Boolean);
      const packUrls = packFiles.map(f => `./data/objects/${f}`);

      let allObjects = app.objects;
      if (!allObjects || !allObjects.length) {
        const loaded = await Promise.all(
          packUrls.map(u => fetchJSON(u).catch(() => []))
        );
        allObjects = loaded.flat();
      }

      const coreUrls = Array.from(new Set([
        './',
        './index.html',
        './styles.css',
        './app.js',
        './manifest.json',
        './icon.svg',
        './data/plan.json',
        './data/capitals.json',
        './data/topo.json',
        './data/exams.json',
        './data/reference.json',
        './data/world_countries.geojson',
        './data/objects/manifest.json',
        ...packUrls,
      ]));

      const rawImages = allObjects
        .map(o => o && o.image)
        .filter(Boolean)
        .map(p => (p.startsWith('./') || p.startsWith('http') ? p : './' + p));
      rawImages.push('./images/objects/placeholder.svg');
      const imageUrls = Array.from(new Set(rawImages));

      return { coreUrls, imageUrls };
    }

    async function fetchAndCacheWithRetry(cache, fullUrl, retries = 1) {
      for (let attempt = 0; attempt <= retries; attempt++) {
        const ctrl = new AbortController();
        const tid = setTimeout(() => ctrl.abort(), 15000);
        try {
          const res = await fetch(fullUrl, { signal: ctrl.signal });
          clearTimeout(tid);
          const ct = (res.headers.get('content-type') || '').toLowerCase();
          const isFallbackSvg = !fullUrl.endsWith('.svg') && ct.includes('svg');
          if (res && res.ok && !isFallbackSvg) {
            await cache.put(fullUrl, res.clone());
            return true;
          }
        } catch (e) {
          clearTimeout(tid);
        }
        if (attempt < retries) {
          await new Promise(r => setTimeout(r, 400));
        }
      }
      return false;
    }

    async function refreshOfflineCacheStatus() {
      if (!('caches' in window) || isCachingOffline) return;
      const btn = document.getElementById('btnCacheOffline');
      const badge = document.getElementById('offlineBadge');
      if (!btn || !app.objects.length) return;
      try {
        const { imageUrls } = await collectOfflineAssetUrls();
        const cache = await caches.open(SW_CACHE_NAME);
        const keys = await cache.keys();
        const cachedSet = new Set(keys.map(r => r.url));
        const totalImgs = imageUrls.length;
        let cachedImgs = 0;
        for (const rel of imageUrls) {
          const full = new URL(rel, location.href).href;
          if (cachedSet.has(full)) cachedImgs++;
        }
        if (totalImgs > 0 && cachedImgs >= totalImgs) {
          btn.classList.add('is-done');
          btn.classList.remove('is-caching');
          btn.innerHTML = `✅<span class="lbl-desktop"> Offline paruošta</span> (${cachedImgs}/${totalImgs})`;
          if (badge) badge.textContent = `✈️ 100% Offline (${cachedImgs} nuotr.)`;
        } else if (cachedImgs > 0) {
          btn.classList.remove('is-done', 'is-caching');
          btn.innerHTML = `📥<span class="lbl-desktop"> Atsisiųsti viską offline</span> (${cachedImgs}/${totalImgs})`;
        } else {
          btn.classList.remove('is-done', 'is-caching');
          btn.innerHTML = '📥<span class="lbl-desktop"> Atsisiųsti viską offline</span><span class="lbl-mobile-only"> Offline</span>';
        }
      } catch (e) {
        // Ignore status check failures on restricted contexts
      }
    }

    app.refreshOfflineCacheStatus = refreshOfflineCacheStatus;

    document.getElementById('btnCacheOffline').addEventListener('click', async () => {
      if (isCachingOffline) return;
      if (!('caches' in window)) {
        toast('Naršyklė nepalaiko Cache API (atidaryk per HTTPS arba localhost).');
        return;
      }
      const btn = document.getElementById('btnCacheOffline');
      const badge = document.getElementById('offlineBadge');
      isCachingOffline = true;
      btn.disabled = true;
      btn.classList.remove('is-done');
      btn.classList.add('is-caching');
      btn.textContent = '⏳ Ruošiama...';

      try {
        if (navigator.storage && navigator.storage.persist) {
          navigator.storage.persist().catch(() => {});
        }
        if ('serviceWorker' in navigator && location.protocol.startsWith('http')) {
          navigator.serviceWorker.register('./sw.js').catch(() => {});
        }

        const { coreUrls, imageUrls } = await collectOfflineAssetUrls();
        const cache = await caches.open(SW_CACHE_NAME);
        const existingKeys = await cache.keys();
        const cachedSet = new Set(existingKeys.map(r => r.url));

        // 1. Ensure app shell + all JSON/GeoJSON data files are cached first
        const missingCore = coreUrls
          .map(u => new URL(u, location.href).href)
          .filter(full => !cachedSet.has(full));
        for (let i = 0; i < missingCore.length; i += 6) {
          const slice = missingCore.slice(i, i + 6);
          await Promise.allSettled(
            slice.map(async full => {
              const ok = await fetchAndCacheWithRetry(cache, full, 1);
              if (ok) cachedSet.add(full);
            })
          );
        }

        // 2. Fetch and cache ALL unique images from /data/objects/*.json with live counter
        const fullImages = imageUrls.map(u => new URL(u, location.href).href);
        const total = fullImages.length;
        let done = 0;
        let failed = 0;
        const toFetch = [];
        for (const full of fullImages) {
          if (cachedSet.has(full)) {
            done++;
          } else {
            toFetch.push(full);
          }
        }

        const updateCounter = () => {
          btn.textContent = `⏳ ${done}/${total}`;
          if (badge) badge.textContent = `Atsisiunčiama offline: ${done}/${total}`;
        };
        updateCounter();

        let cursor = 0;
        const CONCURRENCY = 8;
        const workers = Array.from({ length: Math.min(CONCURRENCY, toFetch.length) }, async () => {
          while (cursor < toFetch.length) {
            const idx = cursor++;
            const full = toFetch[idx];
            const ok = await fetchAndCacheWithRetry(cache, full, 1);
            if (ok) {
              done++;
            } else {
              failed++;
            }
            updateCounter();
          }
        });
        await Promise.all(workers);

        btn.classList.remove('is-caching');
        if (failed === 0) {
          btn.classList.add('is-done');
          btn.innerHTML = `✅<span class="lbl-desktop"> Offline paruošta</span> (${done}/${total})`;
          if (badge) badge.textContent = `✈️ 100% Offline (${done} nuotr.)`;
          toast(`Visi duomenys ir ${done}/${total} nuotraukų išsaugoti darbui be interneto!`);
        } else {
          btn.innerHTML = `⚠️ ${done}/${total}<span class="lbl-desktop"> (spausk tęsti)</span>`;
          if (badge) badge.textContent = `Talpykloje: ${done}/${total} nuotr.`;
          toast(`Išsaugota ${done}/${total} nuotraukų (${failed} nepavyko — spausk dar kartą tęsti).`);
        }
      } catch (err) {
        btn.classList.remove('is-caching');
        btn.innerHTML = '📥<span class="lbl-desktop"> Atsisiųsti viską offline</span><span class="lbl-mobile-only"> Offline</span>';
        toast('Nepavyko atsisiųsti visų failų — patikrink interneto ryšį.');
      } finally {
        isCachingOffline = false;
        btn.disabled = false;
      }
    });

    // Register Service Worker
    if ('serviceWorker' in navigator && location.protocol.startsWith('http')) {
      navigator.serviceWorker.register('./sw.js').then(() => {
        const badge = document.getElementById('offlineBadge');
        if (badge) badge.textContent = navigator.onLine ? 'PWA aktyvi · Prisijungta' : '✈️ Offline režimas';
      }).catch(() => {});
    }
    window.addEventListener('online', () => {
      const b = document.getElementById('offlineBadge');
      if (b) b.textContent = 'PWA aktyvi · Prisijungta';
    });
    window.addEventListener('offline', () => {
      const b = document.getElementById('offlineBadge');
      if (b) b.textContent = '✈️ Offline režimas';
    });
  }

  /* ── NAVIGATION & PROGRESS ── */
  function showTab(tabId) {
    document.querySelectorAll('.sect').forEach(s => s.classList.remove('active'));
    document.querySelectorAll('.nav-item, .bottom-nav-item').forEach(n => n.classList.remove('active'));
    const sect = document.getElementById('tab-' + tabId);
    if (sect) sect.classList.add('active');
    document.querySelectorAll(`.nav-item[data-tab="${tabId}"], .bottom-nav-item[data-tab="${tabId}"]`).forEach(n => {
      n.classList.add('active');
    });
    if (tabId === 'objects' && app.objMode === 'map') {
      requestAnimationFrame(() => drawWorldMap());
    }
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function updateProgress() {
    // 1. Plan progress
    const taskIds = app.plan ? Object.keys(app.plan.tasks) : [];
    const doneTasks = taskIds.filter(id => app.state.tasks[id] === 'done').length;
    const planPct = taskIds.length ? Math.round((doneTasks / taskIds.length) * 100) : 0;
    document.getElementById('pPlanFill').style.width = planPct + '%';
    document.getElementById('pPlanPct').textContent = planPct + '%';
    document.getElementById('nb-plan').textContent = `${doneTasks}/${taskIds.length}`;

    // 2. SRS progress
    const totalObj = app.objects.length;
    const learnedObj = Object.values(app.state.srs).filter(r => (r.repetitions || 0) >= 2).length;
    const srsPct = totalObj ? Math.round((learnedObj / totalObj) * 100) : 0;
    document.getElementById('pSrsFill').style.width = srsPct + '%';
    document.getElementById('pSrsPct').textContent = `${learnedObj}/${totalObj}`;
    document.getElementById('nb-objects').textContent = totalObj;

    // 3. Capitals + TOPO mastery >= 90%
    const deckKeys = Object.keys(app.allDecks);
    const mastered = deckKeys.filter(k => (app.state.best[k] || 0) >= 90).length;
    const trPct = deckKeys.length ? Math.round((mastered / deckKeys.length) * 100) : 0;
    document.getElementById('pTrFill').style.width = trPct + '%';
    document.getElementById('pTrPct').textContent = trPct + '%';
    document.getElementById('nb-capitals').textContent = `${mastered}/${deckKeys.length}`;

    // 4. Schemas
    const totalSc = app.exams ? app.exams.schemas.length : 10;
    const doneSc = app.exams ? app.exams.schemas.filter(sc => app.state.schemas[sc.id]).length : 0;
    const scPct = totalSc ? Math.round((doneSc / totalSc) * 100) : 0;
    document.getElementById('pScFill').style.width = scPct + '%';
    document.getElementById('pScPct').textContent = scPct + '%';
    document.getElementById('nb-exams').textContent = `${doneSc}/${totalSc}`;
  }

  /* ── MODAL HELPERS ── */
  function openRawModal(tagsHtml, title, bodyHtml, footerHtml) {
    document.getElementById('mTags').innerHTML = tagsHtml || '';
    document.getElementById('mTitle').textContent = title || '';
    document.getElementById('mBody').innerHTML = bodyHtml || '';
    document.getElementById('mFooter').innerHTML = footerHtml || '<button class="btn btn-dark" onclick="app.closeModal()">Uždaryti</button>';
    document.getElementById('modalOverlay').classList.add('open');
    document.body.style.overflow = 'hidden';
  }

  app.closeModal = function () {
    document.getElementById('modalOverlay').classList.remove('open');
    document.body.style.overflow = '';
    app.modalTaskId = null;
  };

  /* ══════════════════════════════════════════════
     TAB 1: PLANAS IR 16 POP-UP KONSPEKTŲ
  ══════════════════════════════════════════════ */
  function renderPlan() {
    if (!app.plan) return;
    const html = app.plan.stages
      .map(st => {
        const cards = st.tasks
          .map(tid => {
            const t = app.plan.tasks[tid];
            if (!t) return '';
            const val = app.state.tasks[tid] || '';
            const cls = val === 'done' ? ' done' : val === 'daroma' ? ' daroma' : '';
            const tags = t.tags.map(tg => `<span class="tag ${tg[1]}">${esc(tg[0])}</span>`).join('');
            return `
              <div class="task${cls}" id="card-${tid}" onclick="app.openTaskModal('${tid}')">
                <div class="checkbox" title="Keisti būseną" onclick="event.stopPropagation();app.cycleTask('${tid}')">
                  <span class="sym-done">✓</span><span class="sym-daroma">→</span>
                </div>
                <div class="task-body">
                  <div class="task-title">${esc(t.title)}</div>
                  <div class="task-meta">${esc(t.short)}</div>
                  <div class="task-tags">${tags}</div>
                </div>
                <div class="task-open-hint">Atidaryti →</div>
              </div>`;
          })
          .join('');
        return `
          <div class="stage-block ${st.cls || ''}">
            <div class="stage-head">
              <div class="stage-title">${esc(st.title)}</div>
              <div class="stage-dates">${esc(st.dates)}</div>
            </div>
            <div class="stage-desc">${esc(st.desc)}</div>
            ${cards}
          </div>`;
      })
      .join('');
    document.getElementById('planContainer').innerHTML = html;

    const noteEl = document.getElementById('note-plan');
    noteEl.value = app.state.notes['plan'] || '';
    noteEl.oninput = () => {
      app.state.notes['plan'] = noteEl.value;
      saveState();
    };
  }

  app.cycleTask = function (tid) {
    const cur = app.state.tasks[tid] || '';
    const next = cur === '' ? 'daroma' : cur === 'daroma' ? 'done' : '';
    app.state.tasks[tid] = next;
    saveState();
    const el = document.getElementById('card-' + tid);
    if (el) {
      el.classList.remove('daroma', 'done');
      if (next) el.classList.add(next);
    }
    if (app.modalTaskId === tid) app.openTaskModal(tid);
    updateProgress();
  };

  app.openTaskModal = function (tid) {
    const t = app.plan?.tasks?.[tid];
    if (!t) return;
    app.modalTaskId = tid;
    const tagsHtml = t.tags.map(tg => `<span class="tag ${tg[1]}">${esc(tg[0])}</span>`).join('');
    const bodyHtml = `
      <div class="m-sec"><div class="m-sec-lbl">📖 1. Kur tiksliai skaityti</div><div class="m-books">${t.books}</div></div>
      <div class="m-sec"><div class="m-sec-lbl">⚙️ 2. Branduolys ir mechanizmai (LT + EN)</div><ul class="m-list">${t.core.map(c => `<li>${c}</li>`).join('')}</ul></div>
      <div class="m-sec"><div class="m-sec-lbl">🌍 3. IB Case Studies (pavyzdžiai su skaičiais)</div><ul class="m-cases">${t.cases.map(c => `<li>${c}</li>`).join('')}</ul></div>
      <div class="m-sec"><div class="m-sec-lbl">🖼️ 4. Praktika / Schemos / Diagnostika</div><div class="m-diag">${t.diag}</div></div>
      <div class="m-sec"><div class="m-sec-lbl">⚠️ 5. Olimpiadiniai spąstai</div><div class="m-traps">${t.traps}</div></div>
    `;
    const st = app.state.tasks[tid] || '';
    const stateCls = st === 'done' ? 'btn-state-done' : st === 'daroma' ? 'btn-state-daroma' : '';
    const stateTxt =
      st === 'done'
        ? '✓ Atlikta (atšaukti)'
        : st === 'daroma'
          ? '→ Daroma (pažymėti atlikta)'
          : '○ Pažymėti kaip daromą';
    const deckBtns = (t.decks || [])
      .filter(dk => app.allDecks[dk])
      .slice(0, 3)
      .map(dk => `<button class="btn btn-teal btn-sm" onclick="app.closeModal();app.goTrainerDeck('${dk}')">▶ ${esc(app.allDecks[dk].title)}</button>`)
      .join('');
    const footerHtml = `
      <div class="m-foot-left">
        <button class="btn ${stateCls}" onclick="app.cycleTask('${tid}')">${stateTxt}</button>
        ${deckBtns}
      </div>
      <button class="btn btn-dark" onclick="app.closeModal()">Uždaryti</button>
    `;
    openRawModal(tagsHtml, t.title, bodyHtml, footerHtml);
  };

  /* ══════════════════════════════════════════════
     TAB 2: PASAULIO OBJEKTAI, SM-2 SRS & ŽEMĖLAPIS
  ══════════════════════════════════════════════ */
  function populateObjectFilters() {
    const objs = getAllObjects();
    const fPack = document.getElementById('fPack');
    const fCont = document.getElementById('fCont');
    const fCat = document.getElementById('fCat');

    const packOpts = ['<option value="">Visi rinkiniai (' + objs.length + ')</option>'];
    (app.manifest?.packs || []).forEach(p => {
      packOpts.push(`<option value="${esc(p.id)}">${esc(p.title)} (${p.count})</option>`);
    });
    fPack.innerHTML = packOpts.join('');

    const conts = Array.from(new Set(objs.map(o => o.continent).filter(Boolean))).sort((a, b) => a.localeCompare(b, 'lt'));
    fCont.innerHTML = '<option value="">Visi žemynai</option>' + conts.map(c => `<option value="${esc(c)}">${esc(c)}</option>`).join('');

    const cats = Array.from(new Set(objs.map(o => o.category).filter(Boolean))).sort((a, b) => a.localeCompare(b, 'lt'));
    fCat.innerHTML = '<option value="">Visos kategorijos</option>' + cats.map(c => `<option value="${esc(c)}">${esc(c)}</option>`).join('');

    if (app.state.dailyLimit) {
      document.getElementById('fDailyLimit').value = String(app.state.dailyLimit);
    }

    ['fPack', 'fCont', 'fCat', 'fDailyLimit'].forEach(id => {
      document.getElementById(id).onchange = () => {
        if (id === 'fDailyLimit') {
          app.state.dailyLimit = parseInt(document.getElementById(id).value, 10) || 20;
          saveState();
        }
        app.encPage = 1;
        app.currentObj = null;
        renderObjectsWorkspace();
      };
    });

    document.querySelectorAll('#objModeTabs .mode-tab').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('#objModeTabs .mode-tab').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        app.objMode = btn.dataset.mode;
        clearInterval(app.srsTimerId);
        app.currentObj = null;
        renderObjectsWorkspace();
      });
    });
  }

  function getFilteredObjects() {
    const pack = document.getElementById('fPack').value;
    const cont = document.getElementById('fCont').value;
    const cat = document.getElementById('fCat').value;
    return getAllObjects().filter(o => {
      if (pack && o.pack !== pack) return false;
      if (cont && o.continent !== cont) return false;
      if (cat && o.category !== cat) return false;
      return true;
    });
  }

  // Real SM-2 Algorithm
  function computeSM2(prev, quality) {
    // quality: 1=Again (1 min), 3=Hard (1 d.), 4=Good (SRS), 5=Easy (SRS+)
    const now = Date.now();
    let ef = prev?.easeFactor || 2.5;
    let reps = prev?.repetitions || 0;
    let interval = prev?.interval || 0;
    let lapses = prev?.lapses || 0;

    if (quality === 1) {
      reps = 0;
      interval = 0;
      lapses += 1;
      ef = Math.max(1.3, ef - 0.2);
      return { interval, easeFactor: Number(ef.toFixed(2)), repetitions: reps, lapses, dueDate: now + 60 * 1000 };
    }

    if (quality === 3) {
      // Hard
      reps = Math.max(1, reps);
      interval = interval <= 1 ? 1 : Math.max(1, Math.round(interval * 1.2));
      ef = Math.max(1.3, ef - 0.15);
    } else if (quality === 4) {
      // Good
      if (reps === 0) interval = 1;
      else if (reps === 1) interval = 6;
      else interval = Math.round(interval * ef);
      reps += 1;
    } else if (quality === 5) {
      // Easy
      if (reps === 0) interval = 4;
      else if (reps === 1) interval = 10;
      else interval = Math.round(interval * ef * 1.3);
      reps += 1;
      ef = Math.min(3.0, ef + 0.15);
    }
    return {
      interval,
      easeFactor: Number(ef.toFixed(2)),
      repetitions: reps,
      lapses,
      dueDate: now + interval * DAY_MS,
    };
  }

  function buildSRSQueue(filtered) {
    const now = Date.now();
    const limit = parseInt(document.getElementById('fDailyLimit').value, 10) || 20;
    const tk = todayKey();
    const usedNewToday = app.state.dailyNew[tk] || 0;
    const remNew = Math.max(0, limit - usedNewToday);

    const due = [];
    const priorityNew = [];
    const regularNew = [];

    filtered.forEach(o => {
      const rec = app.state.srs[o.id];
      if (rec) {
        if ((rec.dueDate || 0) <= now) due.push(o);
      } else {
        if (app.state.priority[o.id]) priorityNew.push(o);
        else regularNew.push(o);
      }
    });

    due.sort((a, b) => (app.state.srs[a.id].dueDate || 0) - (app.state.srs[b.id].dueDate || 0));
    const allowedNew = [...priorityNew, ...regularNew].slice(0, remNew);
    return { due, allowedNew, totalNewAvail: priorityNew.length + regularNew.length, queue: [...due, ...allowedNew] };
  }

  function updateSRSStats(filtered) {
    const { due, allowedNew } = buildSRSQueue(filtered);
    const learned = filtered.filter(o => (app.state.srs[o.id]?.repetitions || 0) >= 2).length;
    document.getElementById('stFiltered').textContent = filtered.length;
    document.getElementById('stDue').textContent = due.length;
    document.getElementById('stNew').textContent = allowedNew.length;
    document.getElementById('stLearned').textContent = learned;
  }

  function renderObjectsWorkspace() {
    clearInterval(app.srsTimerId);
    if (app._encObserver && app.objMode !== 'encyclopedia') {
      app._encObserver.disconnect();
      app._encObserver = null;
    }
    const filtered = getFilteredObjects();
    updateSRSStats(filtered);

    if (app.objMode === 'multimedia' || app.objMode === 'clues') {
      renderSRSMode(filtered);
    } else if (app.objMode === 'map') {
      renderMapMode(filtered);
    } else {
      renderEncyclopediaMode(filtered);
    }
  }

  function renderSRSMode(filtered) {
    const ws = document.getElementById('objWorkspace');
    const { queue } = buildSRSQueue(filtered);
    if (!queue.length) {
      ws.innerHTML = `
        <div class="alert a-green" style="text-align:center;padding:28px">
          <strong>🎉 Šios dienos SRS eilė šiame filtre atlikta!</strong><br>
          <span style="color:var(--mid)">Gali padidinti „Naujų kortelių limitas / d.“, pakeisti rinkinį arba treniruotis „Tuščiame žemėlapyje“.</span><br><br>
          <button class="btn btn-teal" onclick="app.practiceExtraCard()">▶ Kartoti atsitiktinę kortelę papildomai</button>
        </div>`;
      return;
    }

    if (!app.currentObj || !filtered.some(o => o.id === app.currentObj.id)) {
      app.currentObj = queue[0];
      app.srsRevealed = false;
    }
    const o = getObj(app.currentObj.id);
    const isClues = app.objMode === 'clues';
    const rec = app.state.srs[o.id];
    const gHard = computeSM2(rec, 3).interval;
    const gGood = computeSM2(rec, 4).interval;
    const gEasy = computeSM2(rec, 5).interval;
    const hookVal = app.state.hooks[o.id] || '';
    const imgSrc = o.image ? './' + o.image : './images/objects/placeholder.svg';

    ws.innerHTML = `
      <div class="srs-card">
        <div class="srs-card-top">
          <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">
            <span class="tag t-ib">${esc(o.pack)}</span>
            <span class="tag t-phys">${esc(o.category)}</span>
            ${rec ? `<span class="tag t-sprint">SRS ×${rec.repetitions} · EF ${rec.easeFactor}</span>` : '<span class="tag t-soc">Nauja kortelė</span>'}
          </div>
          <div style="display:flex;gap:8px;align-items:center">
            <label style="font-size:12px;display:flex;align-items:center;gap:4px;cursor:pointer">
              <input type="checkbox" id="chkSrsTimer" ${app.srsTimerOn ? 'checked' : ''}> 30 s laikmatis
            </label>
            <span class="timer-pill" id="srsTimerBadge" style="display:${app.srsTimerOn ? 'inline-block' : 'none'}">30 s</span>
            <button class="btn btn-sm" onclick="app.openEditObjectModal('${o.id}')">✏️ Redaguoti</button>
          </div>
        </div>

        ${
          !isClues
            ? `<div class="srs-img-wrap">
                 <img src="${esc(imgSrc)}" alt="Olimpiadinis objektas" decoding="async" onerror="this.src='./images/objects/placeholder.svg'">
               </div>`
            : `<div class="srs-clue-stage">
                 <div style="font-family:'DM Mono',monospace;font-size:11px;color:var(--teal);text-transform:uppercase;margin-bottom:8px">
                   Užuomina (20 tšk. žemėlapio formato treniruotė)
                 </div>
                 <div class="srs-clue-text">${esc(o.clue)}</div>
               </div>`
        }

        <div class="srs-body">
          ${
            !app.srsRevealed
              ? `<div style="text-align:center;padding:8px 0">
                   <p style="color:var(--mid);font-size:13px;margin-bottom:14px">
                     ${isClues ? 'Atpažink objekto pavadinimą ir šalį iš užuominos.' : 'Įvardyk objekto pavadinimą, šalį ir pagrindinį geografinį mechanizmą.'}
                   </p>
                   <button class="btn btn-dark" id="btnRevealSrs" style="padding:11px 26px;font-size:14.5px">👁️ Rodyti atsakymą (Space)</button>
                 </div>`
              : `<div class="srs-answer" style="border-top:none;padding-top:0;margin-top:0">
                   ${isClues ? `<div class="srs-img-wrap" style="border-radius:10px;margin-bottom:14px;max-height:280px"><img src="${esc(imgSrc)}" alt="${esc(o.name)}" loading="lazy" decoding="async" onerror="this.src='./images/objects/placeholder.svg'"></div>` : ''}
                   <div class="srs-ans-title">${esc(o.name)}</div>
                   <div class="srs-ans-meta">📍 ${esc(o.country)} · ${esc(o.continent)} ${o.lat != null ? `· (${o.lat}°, ${o.lng}°)` : ''}</div>
                   ${!isClues && o.clue ? `<div class="alert a-teal" style="margin-bottom:10px"><strong>Užuomina:</strong> ${esc(o.clue)}</div>` : ''}
                   <ul class="srs-facts">${(o.facts || []).map(f => `<li>${esc(f)}</li>`).join('')}</ul>

                   ${o.lat != null && o.lng != null ? `<div class="mini-map-wrap"><canvas id="miniMapCanvas"></canvas></div>` : ''}

                   <div style="margin-top:12px">
                     <label style="font-family:'DM Mono',monospace;font-size:10.5px;color:var(--muted);text-transform:uppercase;display:block;margin-bottom:4px">🪝 Mano kabliukas (asmeninė asociacija)</label>
                     <input type="text" id="hookInput" style="width:100%" value="${esc(hookVal)}" placeholder="Pvz.: Baltos kopos + lagūnos Brazilijoje, NE dykuma...">
                   </div>

                   <div class="srs-grade-bar">
                     <button class="grade-btn g-again" onclick="app.gradeSRS(1)">
                       <span class="g-main">1 · Nežinau</span><span class="g-sub">1 min.</span>
                     </button>
                     <button class="grade-btn g-hard" onclick="app.gradeSRS(3)">
                       <span class="g-main">2 · Sunkiai</span><span class="g-sub">${gHard} d.</span>
                     </button>
                     <button class="grade-btn g-good" onclick="app.gradeSRS(4)">
                       <span class="g-main">3 · Gerai</span><span class="g-sub">${gGood} d.</span>
                     </button>
                     <button class="grade-btn g-easy" onclick="app.gradeSRS(5)">
                       <span class="g-main">4 · Lengvai</span><span class="g-sub">${gEasy} d.</span>
                     </button>
                   </div>
                 </div>`
          }
        </div>
      </div>
    `;

    document.getElementById('chkSrsTimer').onchange = e => {
      app.srsTimerOn = e.target.checked;
      clearInterval(app.srsTimerId);
      const badge = document.getElementById('srsTimerBadge');
      if (badge) badge.style.display = app.srsTimerOn ? 'inline-block' : 'none';
      if (app.srsTimerOn && !app.srsRevealed) startSRSTimer();
    };

    if (!app.srsRevealed) {
      document.getElementById('btnRevealSrs').onclick = () => {
        clearInterval(app.srsTimerId);
        app.srsRevealed = true;
        renderSRSMode(filtered);
      };
      if (app.srsTimerOn) startSRSTimer();
    } else {
      const hookEl = document.getElementById('hookInput');
      if (hookEl) {
        hookEl.oninput = () => {
          app.state.hooks[o.id] = hookEl.value;
          saveState();
        };
      }
      if (o.lat != null && o.lng != null) {
        requestAnimationFrame(() => drawMiniMap('miniMapCanvas', o.lat, o.lng));
      }
    }
  }

  function startSRSTimer() {
    clearInterval(app.srsTimerId);
    app.srsTimerLeft = 30;
    const badge = document.getElementById('srsTimerBadge');
    if (badge) {
      badge.textContent = '30 s';
      badge.classList.remove('low');
    }
    app.srsTimerId = setInterval(() => {
      app.srsTimerLeft--;
      const b = document.getElementById('srsTimerBadge');
      if (b) {
        b.textContent = app.srsTimerLeft + ' s';
        b.classList.toggle('low', app.srsTimerLeft <= 8);
      }
      if (app.srsTimerLeft <= 0) {
        clearInterval(app.srsTimerId);
        app.srsRevealed = true;
        renderSRSMode(getFilteredObjects());
      }
    }, 1000);
  }

  app.gradeSRS = function (quality) {
    if (!app.currentObj) return;
    const id = app.currentObj.id;
    const prev = app.state.srs[id];
    if (!prev) {
      const tk = todayKey();
      app.state.dailyNew[tk] = (app.state.dailyNew[tk] || 0) + 1;
    }
    app.state.srs[id] = computeSM2(prev, quality);
    saveState();
    app.currentObj = null;
    app.srsRevealed = false;
    updateProgress();
    renderObjectsWorkspace();
  };

  app.practiceExtraCard = function () {
    const filtered = getFilteredObjects();
    if (!filtered.length) return;
    app.currentObj = filtered[Math.floor(Math.random() * filtered.length)];
    app.srsRevealed = false;
    renderSRSMode(filtered);
  };

  /* ── OFFLINE BLANK WORLD MAP PINPOINT GAME (MODE 3) ── */
  function project(lat, lng, w, h) {
    const x = ((lng + 180) / 360) * w;
    const y = ((90 - lat) / 180) * h;
    return [x, y];
  }

  function unproject(x, y, w, h) {
    const lng = (x / w) * 360 - 180;
    const lat = 90 - (y / h) * 180;
    return [Math.max(-85, Math.min(85, lat)), Math.max(-180, Math.min(180, lng))];
  }

  function drawGeoPolygons(ctx, w, h) {
    if (!app.worldGeo || !app.worldGeo.features) return;
    const styles = getComputedStyle(document.documentElement);
    ctx.fillStyle = styles.getPropertyValue('--map-land').trim() || '#e8e2d5';
    ctx.strokeStyle = styles.getPropertyValue('--map-stroke').trim() || '#948d80';
    ctx.lineWidth = Math.max(0.5, 0.85 / app.mapState.scale);

    for (const feat of app.worldGeo.features) {
      const g = feat.geometry;
      if (!g) continue;
      const polys = g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [];
      for (const poly of polys) {
        ctx.beginPath();
        for (const ring of poly) {
          for (let i = 0; i < ring.length; i++) {
            const [px, py] = project(ring[i][1], ring[i][0], w, h);
            if (i === 0) ctx.moveTo(px, py);
            else ctx.lineTo(px, py);
          }
          ctx.closePath();
        }
        ctx.fill();
        ctx.stroke();
      }
    }
  }

  function drawMiniMap(canvasId, lat, lng) {
    const canvas = document.getElementById(canvasId);
    if (!canvas || !app.worldGeo) return;
    const rect = canvas.parentElement.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.max(240, rect.width) * dpr;
    canvas.height = Math.max(120, rect.height) * dpr;
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    const w = Math.max(240, rect.width);
    const h = Math.max(120, rect.height);
    const styles = getComputedStyle(document.documentElement);
    ctx.fillStyle = styles.getPropertyValue('--map-ocean').trim() || '#dce8ed';
    ctx.fillRect(0, 0, w, h);

    const savedScale = app.mapState.scale;
    app.mapState.scale = 1;
    drawGeoPolygons(ctx, w, h);
    app.mapState.scale = savedScale;

    const [px, py] = project(lat, lng, w, h);
    ctx.beginPath();
    ctx.arc(px, py, 6, 0, Math.PI * 2);
    ctx.fillStyle = '#c0392b';
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = '#ffffff';
    ctx.stroke();
  }

  function clampMapTransform(w, h) {
    const ms = app.mapState;
    ms.scale = Math.max(1, Math.min(10, ms.scale));
    if (ms.scale <= 1.001) {
      ms.scale = 1;
      ms.tx = 0;
      ms.ty = 0;
      return;
    }
    const minTx = w - w * ms.scale;
    const minTy = h - h * ms.scale;
    ms.tx = Math.max(minTx, Math.min(0, ms.tx));
    ms.ty = Math.max(minTy, Math.min(0, ms.ty));
  }

  function getCachedBaseMap(w, h, dpr) {
    const theme = document.documentElement.getAttribute('data-theme') || 'light';
    const c = app._mapBaseCache;
    if (c && c.w === w && c.h === h && c.dpr === dpr && c.theme === theme) {
      return c.canvas;
    }
    // Render high-res base layer once per viewport/theme (used for fast 1x redraws)
    const off = document.createElement('canvas');
    off.width = Math.round(w * dpr);
    off.height = Math.round(h * dpr);
    const octx = off.getContext('2d');
    octx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const styles = getComputedStyle(document.documentElement);
    octx.fillStyle = styles.getPropertyValue('--map-ocean').trim() || '#dce8ed';
    octx.fillRect(0, 0, w, h);

    // Subtle graticule (equator + tropics + prime meridian)
    octx.strokeStyle = 'rgba(128,128,128,0.18)';
    octx.lineWidth = 0.7;
    [0, 23.44, -23.44, 66.56, -66.56].forEach(lat => {
      const [, y] = project(lat, 0, w, h);
      octx.beginPath();
      octx.moveTo(0, y);
      octx.lineTo(w, y);
      octx.stroke();
    });
    const [mx] = project(0, 0, w, h);
    octx.beginPath();
    octx.moveTo(mx, 0);
    octx.lineTo(mx, h);
    octx.stroke();

    const savedScale = app.mapState.scale;
    app.mapState.scale = 1;
    drawGeoPolygons(octx, w, h);
    app.mapState.scale = savedScale;

    app._mapBaseCache = { canvas: off, w, h, dpr, theme };
    return off;
  }

  function drawWorldMap() {
    const canvas = document.getElementById('worldMapCanvas');
    const stage = document.getElementById('worldMapStage');
    if (!canvas) return;
    const wrap = canvas.closest('.map-canvas-wrap') || canvas.parentElement;
    const rect = wrap.getBoundingClientRect();
    const w = Math.max(300, Math.round(rect.width));
    const h = Math.max(240, Math.round(rect.height));
    const dpr = Math.min(2, window.devicePixelRatio || 1);

    clampMapTransform(w, h);
    const ms = app.mapState;

    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
    }

    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const styles = getComputedStyle(document.documentElement);
    ctx.fillStyle = styles.getPropertyValue('--map-ocean').trim() || '#dce8ed';
    ctx.fillRect(0, 0, w, h);

    if (ms.scale === 1 && ms.tx === 0 && ms.ty === 0) {
      // Blazing fast blit from cached offscreen base map
      const base = getCachedBaseMap(w, h, dpr);
      ctx.drawImage(base, 0, 0, w, h);
    } else {
      ctx.save();
      ctx.translate(ms.tx, ms.ty);
      ctx.scale(ms.scale, ms.scale);

      ctx.strokeStyle = 'rgba(128,128,128,0.18)';
      ctx.lineWidth = 0.7 / ms.scale;
      [0, 23.44, -23.44, 66.56, -66.56].forEach(lat => {
        const [, y] = project(lat, 0, w, h);
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      });
      const [mx] = project(0, 0, w, h);
      ctx.beginPath();
      ctx.moveTo(mx, 0);
      ctx.lineTo(mx, h);
      ctx.stroke();

      drawGeoPolygons(ctx, w, h);
      ctx.restore();
    }

    // Draw guess + true pin + connecting line at crisp vector sharpness
    if (ms.guess && ms.target) {
      ctx.save();
      ctx.translate(ms.tx, ms.ty);
      ctx.scale(ms.scale, ms.scale);
      const [gx, gy] = project(ms.guess.lat, ms.guess.lng, w, h);
      const [tx, ty] = project(ms.target.lat, ms.target.lng, w, h);

      ctx.beginPath();
      ctx.setLineDash([5 / ms.scale, 4 / ms.scale]);
      ctx.moveTo(gx, gy);
      ctx.lineTo(tx, ty);
      ctx.strokeStyle = '#c0392b';
      ctx.lineWidth = 2 / ms.scale;
      ctx.stroke();
      ctx.setLineDash([]);

      // User pin
      ctx.beginPath();
      ctx.arc(gx, gy, 5.5 / ms.scale, 0, Math.PI * 2);
      ctx.fillStyle = '#c0392b';
      ctx.fill();
      ctx.lineWidth = 1.8 / ms.scale;
      ctx.strokeStyle = '#fff';
      ctx.stroke();

      // True target pin
      ctx.beginPath();
      ctx.arc(tx, ty, 6.5 / ms.scale, 0, Math.PI * 2);
      ctx.fillStyle = '#2d6a4f';
      ctx.fill();
      ctx.lineWidth = 2 / ms.scale;
      ctx.strokeStyle = '#fff';
      ctx.stroke();
      ctx.restore();
    }

    ms.renderedScale = ms.scale;
    ms.renderedTx = ms.tx;
    ms.renderedTy = ms.ty;
    if (stage) stage.style.transform = '';
  }

  function applyLiveMapTransform() {
    const stage = document.getElementById('worldMapStage');
    if (!stage) return;
    const ms = app.mapState;
    const relScale = ms.scale / (ms.renderedScale || 1);
    const relTx = ms.tx - (ms.renderedTx || 0) * relScale;
    const relTy = ms.ty - (ms.renderedTy || 0) * relScale;
    stage.style.transform = `translate3d(${relTx.toFixed(2)}px, ${relTy.toFixed(2)}px, 0) scale(${relScale.toFixed(4)})`;
  }

  function pickNextMapTarget(filtered) {
    const withCoords = filtered.filter(o => o.lat != null && o.lng != null && !(o.lat === 0 && o.lng === 0));
    if (!withCoords.length) {
      app.mapState.target = null;
      return;
    }
    app.mapState.target = withCoords[Math.floor(Math.random() * withCoords.length)];
    app.mapState.guess = null;
  }

  function renderMapMode(filtered) {
    const ws = document.getElementById('objWorkspace');
    const withCoords = filtered.filter(o => o.lat != null && o.lng != null && !(o.lat === 0 && o.lng === 0));
    if (!withCoords.length) {
      ws.innerHTML = '<div class="alert a-amber">Šiame filtre nėra objektų su tiksliomis koordinatėmis. Pasirink kitą rinkinį!</div>';
      return;
    }
    if (!app.mapState.target || !withCoords.some(o => o.id === app.mapState.target.id)) {
      pickNextMapTarget(filtered);
    }
    const ms = app.mapState;
    const t = ms.target;
    const avgKm = ms.rounds ? Math.round(ms.totalKm / ms.rounds) : 0;

    let resHtml = `<span style="color:var(--mid);font-size:12.5px">Bakstelėk tikslią vietą žemėlapyje (2 pirštais priartink, 1 — slink).</span>`;
    if (ms.guess) {
      const d = ms.guess.distKm;
      const verdict =
        d < 300
          ? `<strong style="color:var(--green)">🟢 Puiku! (${d} km)</strong>`
          : d < 800
            ? `<strong style="color:var(--amber)">🟡 Gerai (${d} km)</strong>`
            : `<strong style="color:var(--red)">🔴 Per toli (${d} km)</strong>`;
      resHtml = `
        <div style="flex:1;min-width:180px">
          ${verdict} · <strong>${esc(t.name)}</strong> (${esc(t.country)}, ${t.lat}°, ${t.lng}°)
          <div style="font-size:12px;color:var(--mid);margin-top:2px">${esc((t.facts && t.facts[0]) || '')}</div>
        </div>
        <div style="display:flex;gap:6px;flex-wrap:wrap">
          <button class="btn btn-sm" onclick="app.openObjectDetailModal('${t.id}')">ℹ️ Faktai</button>
          <button class="btn btn-dark btn-sm" id="btnNextMapTarget">Kitas objektas →</button>
        </div>`;
    }

    ws.innerHTML = `
      <div class="map-shell">
        <div class="map-prompt">
          <div style="flex:1;min-width:220px">
            <div class="map-prompt-meta" style="font-family:'DM Mono',monospace;font-size:10.5px;color:var(--teal);text-transform:uppercase;margin-bottom:4px">
              Tuščias žemėlapis (offline) · Raundai: ${ms.rounds} · Vid.: ${avgKm} km · &lt;300 km: ${ms.greatHits}
            </div>
            <div class="map-prompt-text" style="font-family:'Syne',sans-serif;font-size:16px;font-weight:700;line-height:1.4">
              ${ms.promptMode === 'clue' ? esc(t.clue) : `${esc(t.name)} <span style="font-weight:400;color:var(--mid);font-size:13px">(${esc(t.category)})</span>`}
            </div>
          </div>
          <div class="map-prompt-btns" style="display:flex;gap:6px;flex-wrap:wrap">
            <button class="btn btn-sm ${ms.promptMode === 'clue' ? 'btn-teal' : ''}" id="btnMapPromptClue">Pagal užuominą</button>
            <button class="btn btn-sm ${ms.promptMode === 'name' ? 'btn-teal' : ''}" id="btnMapPromptName">Pagal pavadinimą</button>
            <button class="btn btn-sm" id="btnMapSkip">Praleisti ↻</button>
          </div>
        </div>

        <div class="map-canvas-wrap" id="worldMapWrap">
          <div class="map-stage" id="worldMapStage">
            <canvas id="worldMapCanvas"></canvas>
          </div>
          <div class="map-zoom-ctrls">
            <button class="map-zbtn" id="btnZoomIn" title="Priartinti" aria-label="Priartinti">+</button>
            <button class="map-zbtn" id="btnZoomOut" title="Atitolinti" aria-label="Atitolinti">−</button>
            <button class="map-zbtn" id="btnZoomReset" title="Atstatyti vaizdą" aria-label="Atstatyti vaizdą">⟲</button>
          </div>
        </div>

        <div class="map-result-bar">${resHtml}</div>
      </div>
    `;

    document.getElementById('btnMapPromptClue').onclick = () => { ms.promptMode = 'clue'; renderMapMode(filtered); };
    document.getElementById('btnMapPromptName').onclick = () => { ms.promptMode = 'name'; renderMapMode(filtered); };
    document.getElementById('btnMapSkip').onclick = () => { pickNextMapTarget(filtered); renderMapMode(filtered); };
    const nextBtn = document.getElementById('btnNextMapTarget');
    if (nextBtn) nextBtn.onclick = () => { pickNextMapTarget(filtered); renderMapMode(filtered); };

    bindMapInteractions(filtered);
    requestAnimationFrame(() => drawWorldMap());
  }

  function zoomMapAt(factor, cx, cy, settleNow = true) {
    const wrap = document.getElementById('worldMapWrap');
    const ms = app.mapState;
    const oldScale = ms.scale;
    const newScale = Math.max(1, Math.min(10, oldScale * factor));
    ms.tx = cx - ((cx - ms.tx) / oldScale) * newScale;
    ms.ty = cy - ((cy - ms.ty) / oldScale) * newScale;
    ms.scale = newScale;
    if (wrap) clampMapTransform(wrap.clientWidth, wrap.clientHeight);
    if (settleNow) drawWorldMap();
    else applyLiveMapTransform();
  }

  function bindMapInteractions(filtered) {
    const canvas = document.getElementById('worldMapCanvas');
    const wrap = document.getElementById('worldMapWrap');
    if (!canvas || !wrap) return;
    const ms = app.mapState;

    document.getElementById('btnZoomIn').onclick = () => zoomMapAt(1.5, wrap.clientWidth / 2, wrap.clientHeight / 2, true);
    document.getElementById('btnZoomOut').onclick = () => zoomMapAt(1 / 1.5, wrap.clientWidth / 2, wrap.clientHeight / 2, true);
    document.getElementById('btnZoomReset').onclick = () => { ms.scale = 1; ms.tx = 0; ms.ty = 0; drawWorldMap(); };

    let wheelSettleTimer = null;
    wrap.onwheel = e => {
      e.preventDefault();
      const rect = wrap.getBoundingClientRect();
      zoomMapAt(e.deltaY < 0 ? 1.25 : 0.8, e.clientX - rect.left, e.clientY - rect.top, false);
      clearTimeout(wheelSettleTimer);
      wheelSettleTimer = setTimeout(() => drawWorldMap(), 90);
    };

    // Multi-touch state (1-finger drag pan + 2-finger pinch-to-zoom + 10px tap threshold)
    const activePointers = new Map();
    let downX = 0;
    let downY = 0;
    let maxMoveDist = 0;
    let hadPinch = false;
    let prevPinchDist = 0;
    let prevPinchMidX = 0;
    let prevPinchMidY = 0;
    let rafId = null;

    const scheduleLiveTransform = () => {
      if (rafId) return;
      rafId = requestAnimationFrame(() => {
        rafId = null;
        clampMapTransform(wrap.clientWidth, wrap.clientHeight);
        applyLiveMapTransform();
      });
    };

    const getTwoPointers = () => {
      const vals = Array.from(activePointers.values());
      return [vals[0], vals[1]];
    };

    canvas.onpointerdown = e => {
      if (e.button !== undefined && e.button !== 0 && e.pointerType === 'mouse') return;
      canvas.setPointerCapture(e.pointerId);
      activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });

      if (activePointers.size === 1) {
        ms.dragging = true;
        downX = e.clientX;
        downY = e.clientY;
        maxMoveDist = 0;
        hadPinch = false;
        ms.lastX = e.clientX;
        ms.lastY = e.clientY;
      } else if (activePointers.size === 2) {
        hadPinch = true;
        const [p1, p2] = getTwoPointers();
        prevPinchDist = Math.hypot(p2.x - p1.x, p2.y - p1.y) || 1;
        const rect = wrap.getBoundingClientRect();
        prevPinchMidX = (p1.x + p2.x) / 2 - rect.left;
        prevPinchMidY = (p1.y + p2.y) / 2 - rect.top;
      }
    };

    canvas.onpointermove = e => {
      if (!activePointers.has(e.pointerId)) return;
      activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });

      if (activePointers.size >= 2) {
        hadPinch = true;
        const [p1, p2] = getTwoPointers();
        const dist = Math.hypot(p2.x - p1.x, p2.y - p1.y) || 1;
        const rect = wrap.getBoundingClientRect();
        const midX = (p1.x + p2.x) / 2 - rect.left;
        const midY = (p1.y + p2.y) / 2 - rect.top;

        if (prevPinchDist > 0) {
          const factor = dist / prevPinchDist;
          const oldScale = ms.scale;
          const newScale = Math.max(1, Math.min(10, oldScale * factor));
          // Pan by midpoint shift, then scale around current midpoint
          ms.tx += midX - prevPinchMidX;
          ms.ty += midY - prevPinchMidY;
          ms.tx = midX - ((midX - ms.tx) / oldScale) * newScale;
          ms.ty = midY - ((midY - ms.ty) / oldScale) * newScale;
          ms.scale = newScale;
          scheduleLiveTransform();
        }
        prevPinchDist = dist;
        prevPinchMidX = midX;
        prevPinchMidY = midY;
      } else if (activePointers.size === 1 && ms.dragging) {
        const dx = e.clientX - ms.lastX;
        const dy = e.clientY - ms.lastY;
        const totalDist = Math.hypot(e.clientX - downX, e.clientY - downY);
        if (totalDist > maxMoveDist) maxMoveDist = totalDist;
        ms.lastX = e.clientX;
        ms.lastY = e.clientY;

        // Only pan visually when zoomed in or finger moved > 6px
        if (ms.scale > 1 && totalDist > 4) {
          ms.tx += dx;
          ms.ty += dy;
          scheduleLiveTransform();
        }
      }
    };

    const finishPointer = (e, cancelled) => {
      if (!activePointers.has(e.pointerId)) return;
      activePointers.delete(e.pointerId);

      if (activePointers.size === 1) {
        // Transition smoothly back to 1-finger pan after lifting 1 of 2 fingers
        const rem = Array.from(activePointers.values())[0];
        ms.lastX = rem.x;
        ms.lastY = rem.y;
        prevPinchDist = 0;
        return;
      }

      if (activePointers.size === 0) {
        ms.dragging = false;
        prevPinchDist = 0;
        if (rafId) {
          cancelAnimationFrame(rafId);
          rafId = null;
        }

        const wasGesture = hadPinch || maxMoveDist > 10;
        if (cancelled || wasGesture) {
          // Settle crisp vector redraw at new zoom/pan
          drawWorldMap();
          return;
        }

        // Clean tap (<= 10px movement, no pinch) -> place pin!
        if (ms.guess || !ms.target) return;
        const rect = wrap.getBoundingClientRect();
        const sx = (e.clientX - rect.left - ms.tx) / ms.scale;
        const sy = (e.clientY - rect.top - ms.ty) / ms.scale;
        const [lat, lng] = unproject(sx, sy, rect.width, rect.height);
        const distKm = haversineKm(lat, lng, ms.target.lat, ms.target.lng);
        ms.guess = { lat, lng, distKm };
        ms.rounds += 1;
        ms.totalKm += distKm;
        if (distKm < 300) ms.greatHits += 1;

        // Update SRS record based on map accuracy
        const q = distKm < 300 ? 5 : distKm < 800 ? 4 : 3;
        app.state.srs[ms.target.id] = computeSM2(app.state.srs[ms.target.id], q);
        saveState();
        updateProgress();
        renderMapMode(filtered);
      }
    };

    canvas.onpointerup = e => finishPointer(e, false);
    canvas.onpointercancel = e => finishPointer(e, true);
  }

  /* ── ENCYCLOPEDIA BROWSE & SEARCH (MODE 4 — PROGRESSIVE 60/120FPS RENDERING) ── */
  function buildEncCardEl(o) {
    const imgSrc = o.image ? './' + o.image : './images/objects/placeholder.svg';
    const isPrio = !!app.state.priority[o.id];
    const reps = app.state.srs[o.id]?.repetitions || 0;
    const card = document.createElement('div');
    card.className = 'enc-card';
    card.onclick = () => app.openObjectDetailModal(o.id);
    card.innerHTML = `
      <img class="enc-thumb" loading="lazy" decoding="async" src="${esc(imgSrc)}" alt="${esc(o.name)}" onerror="this.src='./images/objects/placeholder.svg'">
      <div class="enc-info">
        <div class="enc-name">${esc(o.name)}</div>
        <div class="enc-sub">📍 ${esc(o.country)} · ${esc(o.category)}</div>
      </div>
      <div class="enc-foot">
        <span style="font-family:'DM Mono',monospace;font-size:10px;color:var(--muted)">${reps ? `SRS ×${reps}` : 'Nauja'}</span>
        <button class="btn btn-sm ${isPrio ? 'btn-amber' : ''}" type="button">${isPrio ? '★ SRS' : '☆ Į SRS'}</button>
      </div>`;
    const prioBtn = card.querySelector('.enc-foot button');
    prioBtn.dataset.prioId = o.id;
    prioBtn.onclick = ev => {
      ev.stopPropagation();
      app.togglePriority(o.id);
    };
    return card;
  }

  function renderEncyclopediaMode(filtered) {
    if (app._encObserver) {
      app._encObserver.disconnect();
      app._encObserver = null;
    }

    const ws = document.getElementById('objWorkspace');
    const q = norm(app.encQuery);
    const matched = q.length >= 2
      ? filtered.filter(o => norm(`${o.name} ${o.country} ${o.continent} ${o.category} ${o.clue} ${(o.facts || []).join(' ')} ${(o.tags || []).join(' ')}`).includes(q))
      : filtered;

    const BATCH_SIZE = 36;
    let renderedCount = 0;

    ws.innerHTML = `
      <div style="display:flex;gap:8px;margin-bottom:12px;flex-wrap:wrap">
        <input type="text" id="encSearchInput" style="flex:1;min-width:200px" value="${esc(app.encQuery)}" placeholder="Filtruoti enciklopedijoje (pvz., tepui, Liushi, GERD, karstas)...">
        <button class="btn btn-sm" id="btnEncPrioOnly">⭐ Tik prioritetiniai (${Object.keys(app.state.priority).filter(k => app.state.priority[k]).length})</button>
      </div>
      <div style="font-size:12px;color:var(--muted);margin-bottom:10px">Rodoma <strong id="encShownCount">0</strong> iš ${matched.length} objektų</div>
      <div class="enc-grid" id="encGrid"></div>
      <div class="enc-sentinel" id="encSentinel"></div>
    `;

    const grid = document.getElementById('encGrid');
    const sentinel = document.getElementById('encSentinel');
    const shownCountEl = document.getElementById('encShownCount');

    const appendNextBatch = () => {
      if (renderedCount >= matched.length) return;
      const nextSlice = matched.slice(renderedCount, renderedCount + BATCH_SIZE);
      const frag = document.createDocumentFragment();
      for (const o of nextSlice) {
        frag.appendChild(buildEncCardEl(o));
      }
      grid.appendChild(frag);
      renderedCount += nextSlice.length;
      if (shownCountEl) shownCountEl.textContent = renderedCount;

      const remaining = matched.length - renderedCount;
      if (remaining > 0) {
        sentinel.innerHTML = `<button class="btn btn-dark" id="btnEncLoadMore" type="button">Rodyti daugiau (${remaining} liko)</button>`;
        const moreBtn = document.getElementById('btnEncLoadMore');
        if (moreBtn) moreBtn.onclick = appendNextBatch;
      } else {
        sentinel.innerHTML = matched.length
          ? `<span style="font-size:12px;color:var(--muted)">Parodyti visi ${matched.length} objektai</span>`
          : `<span style="font-size:13px;color:var(--muted)">Pagal šį filtrą objektų nerasta.</span>`;
        if (app._encObserver) {
          app._encObserver.disconnect();
          app._encObserver = null;
        }
      }
    };

    // Initial first 36 cards only (never all 838 at once)
    appendNextBatch();

    if (renderedCount < matched.length && 'IntersectionObserver' in window) {
      app._encObserver = new IntersectionObserver(
        entries => {
          if (entries.some(en => en.isIntersecting)) {
            appendNextBatch();
          }
        },
        { rootMargin: '420px 0px' }
      );
      app._encObserver.observe(sentinel);
    }

    const inp = document.getElementById('encSearchInput');
    inp.oninput = () => {
      app.encQuery = inp.value;
      app.encPage = 1;
      renderEncyclopediaMode(filtered);
      const refocused = document.getElementById('encSearchInput');
      if (refocused) { refocused.focus(); refocused.setSelectionRange(refocused.value.length, refocused.value.length); }
    };

    document.getElementById('btnEncPrioOnly').onclick = () => {
      const prioList = filtered.filter(o => app.state.priority[o.id]);
      if (!prioList.length) { toast('Dar nepažymėjai nė vieno prioritetinio objekto (☆ Į SRS).'); return; }
      app.encQuery = '';
      renderEncyclopediaMode(prioList);
    };
  }

  app.togglePriority = function (id) {
    app.state.priority[id] = !app.state.priority[id];
    if (!app.state.priority[id]) delete app.state.priority[id];
    saveState();
    const isPrio = !!app.state.priority[id];
    toast(isPrio ? 'Pridėta į SRS prioritetus!' : 'Pašalinta iš prioritetų.');
    // Update Encyclopedia button in-place without jumping scroll position
    document.querySelectorAll(`button[data-prio-id="${id}"]`).forEach(btn => {
      btn.classList.toggle('btn-amber', isPrio);
      btn.textContent = isPrio ? '★ SRS' : '☆ Į SRS';
    });
    const prioCountBtn = document.getElementById('btnEncPrioOnly');
    if (prioCountBtn) {
      const cnt = Object.keys(app.state.priority).filter(k => app.state.priority[k]).length;
      prioCountBtn.textContent = `⭐ Tik prioritetiniai (${cnt})`;
    }
  };

  app.openObjectDetailModal = function (id) {
    const o = getObj(id);
    if (!o) return;
    const imgSrc = o.image ? './' + o.image : './images/objects/placeholder.svg';
    const hookVal = app.state.hooks[o.id] || '';
    const isPrio = !!app.state.priority[o.id];
    const tagsHtml = `<span class="tag t-ib">${esc(o.pack)}</span><span class="tag t-phys">${esc(o.category)}</span><span class="tag t-sprint">${esc(o.continent)}</span>`;
    const bodyHtml = `
      <div class="srs-img-wrap" style="border-radius:10px;margin-bottom:14px;max-height:340px">
        <img src="${esc(imgSrc)}" alt="${esc(o.name)}" loading="lazy" decoding="async" onerror="this.src='./images/objects/placeholder.svg'">
      </div>
      <div class="srs-ans-meta">📍 ${esc(o.country)} ${o.lat != null ? `· Koordinatės: ${o.lat}°, ${o.lng}°` : ''}</div>
      <div class="alert a-teal" style="margin-bottom:12px"><strong>Užuomina:</strong> ${esc(o.clue)}</div>
      <ul class="srs-facts">${(o.facts || []).map(f => `<li>${esc(f)}</li>`).join('')}</ul>
      ${o.lat != null && o.lng != null ? `<div class="mini-map-wrap"><canvas id="modalMiniMap"></canvas></div>` : ''}
      <div style="margin-top:12px">
        <label style="font-family:'DM Mono',monospace;font-size:10.5px;color:var(--muted);text-transform:uppercase;display:block;margin-bottom:4px">🪝 Mano kabliukas</label>
        <input type="text" id="modalHookInput" style="width:100%" value="${esc(hookVal)}" placeholder="Įrašyk savo atminties kabliuką...">
      </div>
    `;
    const footerHtml = `
      <div class="m-foot-left">
        <button class="btn btn-sm ${isPrio ? 'btn-amber' : ''}" onclick="app.togglePriority('${o.id}');app.openObjectDetailModal('${o.id}')">${isPrio ? '★ Prioritetas SRS' : '☆ Prioritetas į SRS'}</button>
        <button class="btn btn-sm" onclick="app.openEditObjectModal('${o.id}')">✏️ Redaguoti kortelę</button>
      </div>
      <button class="btn btn-dark" onclick="app.closeModal()">Uždaryti</button>
    `;
    openRawModal(tagsHtml, o.name, bodyHtml, footerHtml);
    const hk = document.getElementById('modalHookInput');
    if (hk) hk.oninput = () => { app.state.hooks[o.id] = hk.value; saveState(); };
    if (o.lat != null && o.lng != null) requestAnimationFrame(() => drawMiniMap('modalMiniMap', o.lat, o.lng));
  };

  app.openEditObjectModal = function (id) {
    const o = getObj(id);
    if (!o) return;
    const bodyHtml = `
      <div style="display:grid;gap:10px">
        <label>Pavadinimas<br><input type="text" id="edName" style="width:100%" value="${esc(o.name)}"></label>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">
          <label>Šalis<br><input type="text" id="edCountry" style="width:100%" value="${esc(o.country)}"></label>
          <label>Žemynas<br><input type="text" id="edCont" style="width:100%" value="${esc(o.continent)}"></label>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">
          <label>Platuma (lat)<br><input type="number" step="0.0001" id="edLat" style="width:100%" value="${o.lat != null ? o.lat : ''}"></label>
          <label>Ilguma (lng)<br><input type="number" step="0.0001" id="edLng" style="width:100%" value="${o.lng != null ? o.lng : ''}"></label>
        </div>
        <label>Užuomina (1 sakinys)<br><textarea id="edClue" style="min-height:66px">${esc(o.clue)}</textarea></label>
        <label>Faktai (po vieną eilutėje)<br><textarea id="edFacts">${esc((o.facts || []).join('\n'))}</textarea></label>
      </div>
    `;
    const footerHtml = `
      <button class="btn btn-teal" id="btnSaveObjEdit">💾 Išsaugoti pakeitimus</button>
      <button class="btn btn-dark" onclick="app.closeModal()">Atšaukti</button>
    `;
    openRawModal('<span class="tag t-sprint">Greitasis redagavimas</span>', `Redaguoti: ${o.name}`, bodyHtml, footerHtml);
    document.getElementById('btnSaveObjEdit').onclick = () => {
      const latRaw = document.getElementById('edLat').value.trim();
      const lngRaw = document.getElementById('edLng').value.trim();
      app.state.edits[id] = {
        name: document.getElementById('edName').value.trim() || o.name,
        country: document.getElementById('edCountry').value.trim() || o.country,
        continent: document.getElementById('edCont').value.trim() || o.continent,
        lat: latRaw !== '' ? parseFloat(latRaw) : o.lat,
        lng: lngRaw !== '' ? parseFloat(lngRaw) : o.lng,
        clue: document.getElementById('edClue').value.trim(),
        facts: document.getElementById('edFacts').value.split('\n').map(s => s.trim()).filter(Boolean),
      };
      saveState();
      app.closeModal();
      toast('Objekto duomenys išsaugoti!');
      renderObjectsWorkspace();
    };
  };

  /* ══════════════════════════════════════════════
     TAB 3: SOSTINĖS IR TOPO TRENIRUOKLIS
  ══════════════════════════════════════════════ */
  function buildAllDecks() {
    app.allDecks = {};
    if (app.capitals?.decks) Object.assign(app.allDecks, app.capitals.decks);
    if (app.topo?.decks) Object.assign(app.allDecks, app.topo.decks);
  }

  function renderTrainerGrids() {
    const map = { cap: 'dg-cap', water: 'dg-water', relief: 'dg-relief', visual: 'dg-visual', lt: 'dg-lt' };
    Object.values(map).forEach(id => { const el = document.getElementById(id); if (el) el.innerHTML = ''; });

    Object.keys(app.allDecks).forEach(k => {
      const d = app.allDecks[k];
      const host = document.getElementById(map[d.group]);
      if (!host) return;
      const b = app.state.best[k];
      const pill = document.createElement('div');
      pill.className = 'deck-pill' + (app.trKey === k ? ' active' : '');
      pill.id = 'pill-' + k;
      pill.innerHTML = `<div class="dp-t">${esc(d.title)}</div><div class="dp-c">${d.cards.length} kort.${b != null ? ` · <b>${b}%</b>` : ''}</div>`;
      pill.onclick = () => selectTrainerDeck(k);
      host.appendChild(pill);
    });

    document.getElementById('mFlash').onclick = () => setTrainerMode('flash');
    document.getElementById('mQuiz').onclick = () => setTrainerMode('quiz');
  }

  function selectTrainerDeck(k) {
    app.trKey = k;
    document.querySelectorAll('.deck-pill').forEach(p => p.classList.remove('active'));
    const p = document.getElementById('pill-' + k);
    if (p) p.classList.add('active');
    document.getElementById('tname').textContent = app.allDecks[k].title;
    if (app.trMode === 'flash') startTrFlash();
    else startTrQuiz();
  }

  function setTrainerMode(m) {
    app.trMode = m;
    document.getElementById('mFlash').classList.toggle('active', m === 'flash');
    document.getElementById('mQuiz').classList.toggle('active', m === 'quiz');
    if (app.trKey) {
      if (m === 'flash') startTrFlash();
      else startTrQuiz();
    }
  }

  app.goTrainerDeck = function (k) {
    if (!app.allDecks[k]) return;
    showTab('capitals');
    selectTrainerDeck(k);
  };

  function startTrFlash() {
    clearInterval(app.trTimerId);
    app.trOrder = shuf(app.allDecks[app.trKey].cards.map((_, i) => i));
    app.trIdx = 0;
    renderTrFlash();
  }

  function renderTrFlash() {
    const c = app.allDecks[app.trKey].cards[app.trOrder[app.trIdx]];
    document.getElementById('tarea').innerHTML = `
      <div class="flash" id="fc" onclick="this.classList.toggle('flipped')">
        <div class="fq">${esc(c.q)}</div>
        <div class="fa">${esc(c.a)}</div>
        ${c.note ? `<div class="fn">${esc(c.note)}</div>` : ''}
        <div class="fh">paspausk, kad atverstum</div>
      </div>
      <div class="fnav">
        <button class="btn" id="btnTrPrev">← Atgal</button>
        <span class="fpos">${app.trIdx + 1} / ${app.trOrder.length}</span>
        <button class="btn" id="btnTrShuf">🔀 Maišyti</button>
        <button class="btn" id="btnTrNext">Toliau →</button>
      </div>`;
    document.getElementById('btnTrPrev').onclick = () => { app.trIdx = (app.trIdx - 1 + app.trOrder.length) % app.trOrder.length; renderTrFlash(); };
    document.getElementById('btnTrNext').onclick = () => { app.trIdx = (app.trIdx + 1) % app.trOrder.length; renderTrFlash(); };
    document.getElementById('btnTrShuf').onclick = () => startTrFlash();
  }

  function startTrQuiz() {
    app.trLimit = parseInt(document.getElementById('tlimit').value, 10) || 30;
    app.trOrder = shuf(app.allDecks[app.trKey].cards.map((_, i) => i));
    app.trIdx = 0;
    app.trScore = 0;
    renderTrQuestion();
  }

  function renderTrQuestion() {
    clearInterval(app.trTimerId);
    const cards = app.allDecks[app.trKey].cards;
    if (app.trIdx >= app.trOrder.length) return renderTrResult();
    const c = cards[app.trOrder[app.trIdx]];
    app.trAns = c.a;

    const seen = { [c.a]: 1 };
    const pool = [];
    shuf(cards).forEach(x => {
      if (!seen[x.a] && pool.length < 3) { seen[x.a] = 1; pool.push(x.a); }
    });
    app.trOpts = shuf([c.a, ...pool]);

    document.getElementById('tarea').innerHTML = `
      <div class="qtop">
        <div class="qscore">Taškai: ${app.trScore} / ${app.trIdx} · ${app.trIdx + 1} iš ${app.trOrder.length}</div>
        <div class="ttrack"><div class="tfill" id="tf" style="width:100%"></div></div>
      </div>
      <div class="qq">${esc(c.q)}</div>
      <div class="qopts">
        ${app.trOpts.map((o, i) => `<div class="qopt" onclick="app.pickTrOpt(${i})">${esc(o)}</div>`).join('')}
      </div>
      <div class="qfb" id="qfb"></div>
      <button class="btn btn-dark qnext" id="qn" onclick="app.nextTrQ()">Kitas klausimas →</button>
    `;

    app.trLeft = app.trLimit;
    app.trTimerId = setInterval(() => {
      app.trLeft--;
      const tf = document.getElementById('tf');
      if (tf) {
        tf.style.width = (app.trLeft / app.trLimit) * 100 + '%';
        tf.classList.toggle('low', app.trLeft <= app.trLimit / 3);
      }
      if (app.trLeft <= 0) {
        clearInterval(app.trTimerId);
        lockTrOpts(-1);
        document.getElementById('qfb').textContent = `⏱ Laikas baigėsi. Teisingas: ${app.trAns}${c.note ? ' — ' + c.note : ''}`;
      }
    }, 1000);
  }

  function lockTrOpts(chosen) {
    document.querySelectorAll('.qopt').forEach((o, i) => {
      o.classList.add('dis');
      if (app.trOpts[i] === app.trAns) o.classList.add('ok');
      else if (i === chosen) o.classList.add('bad');
    });
    const qn = document.getElementById('qn');
    if (qn) qn.style.display = 'inline-block';
  }

  app.pickTrOpt = function (i) {
    clearInterval(app.trTimerId);
    lockTrOpts(i);
    const c = app.allDecks[app.trKey].cards[app.trOrder[app.trIdx]];
    const ok = app.trOpts[i] === app.trAns;
    if (ok) app.trScore++;
    document.getElementById('qfb').textContent = (ok ? '✓ Teisingai' : `✗ Neteisingai. Teisingas: ${app.trAns}`) + (c.note ? ' — ' + c.note : '');
  };

  app.nextTrQ = function () {
    app.trIdx++;
    renderTrQuestion();
  };

  function renderTrResult() {
    const pct = Math.round((app.trScore / app.trOrder.length) * 100);
    if (app.state.best[app.trKey] == null || pct > app.state.best[app.trKey]) {
      app.state.best[app.trKey] = pct;
      saveState();
    }
    renderTrainerGrids();
    updateProgress();
    document.getElementById('tarea').innerHTML = `
      <div class="qres">
        <div class="big">${pct}%</div>
        <div style="margin:8px 0 16px;color:var(--mid);font-size:13.5px">
          ${app.trScore} iš ${app.trOrder.length} ${pct >= 90 ? '— tikslas pasiektas ✓' : '— kartok iki ≥ 90 %'}
        </div>
        <button class="btn btn-teal" onclick="app.goTrainerDeck('${app.trKey}')">🔁 Kartoti testą</button>
      </div>`;
  }

  /* ══════════════════════════════════════════════
     TAB 4: 2027 EGZAMINAI, 10 SCHEMŲ IR SEMINARAS
  ══════════════════════════════════════════════ */
  function renderExamsTab() {
    if (!app.exams) return;

    // 10 Schemas
    document.getElementById('schemaGrid').innerHTML = app.exams.schemas
      .map(sc => {
        const done = !!app.state.schemas[sc.id];
        return `
          <div class="schema-card${done ? ' done' : ''}">
            <div>
              <div class="schema-num">${esc(sc.ref)}</div>
              <div class="schema-title">${esc(sc.title)}</div>
              <ul class="schema-pts">${sc.pts.map(p => `<li>${esc(p)}</li>`).join('')}</ul>
            </div>
            <button class="schema-btn" onclick="app.toggleSchema('${sc.id}')">${done ? '✓ Nubraižiau ranka' : '○ Pažymėti: Nubraižiau ranka ✓'}</button>
          </div>`;
      })
      .join('');

    document.getElementById('btnRandSchema').onclick = () => {
      const sc = app.exams.schemas[Math.floor(Math.random() * app.exams.schemas.length)];
      document.getElementById('randSchemaAlert').innerHTML = `
        <div class="alert a-teal">
          <strong>🎲 10 min. praktinis iššūkis:</strong> nubraižyk ant popieriaus lapo <strong>${esc(sc.title)}</strong> su etapais, jėgų rodyklėmis ir legenda!
        </div>`;
      clearInterval(app.scTimerId);
      app.scLeft = 600;
      const pill = document.getElementById('schemaTimerPill');
      pill.style.display = 'inline-block';
      pill.classList.remove('low');
      const fmt = s => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
      pill.textContent = fmt(app.scLeft);
      app.scTimerId = setInterval(() => {
        app.scLeft--;
        pill.textContent = fmt(Math.max(0, app.scLeft));
        pill.classList.toggle('low', app.scLeft <= 60);
        if (app.scLeft <= 0) {
          clearInterval(app.scTimerId);
          toast('⏱ 10 minučių baigėsi! Patikrink savo schemos legendą ir rodykles.');
        }
      }, 1000);
    };

    // 2026 Benchmarks
    document.getElementById('benchmarksContainer').innerHTML = app.exams.benchmarks
      .map(bm => {
        const items = bm.items
          .map(it => {
            const chk = !!app.state.benchmarks[it.id];
            return `
              <label class="bm-item${chk ? ' checked' : ''}">
                <input type="checkbox" ${chk ? 'checked' : ''} onchange="app.toggleBenchmark('${it.id}')">
                <span>${esc(it.text)}</span>
              </label>`;
          })
          .join('');
        return `
          <div class="bm-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px">
              <span class="tag t-lt">${esc(bm.badge)}</span>
              <span style="font-family:'DM Mono',monospace;font-size:11px;color:var(--teal)">${esc(bm.weights)}</span>
            </div>
            <div style="font-family:'Syne',sans-serif;font-size:16.5px;font-weight:800;margin-bottom:3px">${esc(bm.title)}</div>
            <div style="font-size:12.5px;color:var(--mid);margin-bottom:10px">${esc(bm.subtitle)}</div>
            ${items}
          </div>`;
      })
      .join('');

    renderSeminarModule();
    renderIGeoSection();
  }

  function renderChecklistCard(bm, badgeCls) {
    const items = (bm.items || [])
      .map(it => {
        const chk = !!app.state.benchmarks[it.id];
        return `
          <label class="bm-item${chk ? ' checked' : ''}">
            <input type="checkbox" ${chk ? 'checked' : ''} onchange="app.toggleBenchmark('${it.id}')">
            <span>${esc(it.text)}</span>
          </label>`;
      })
      .join('');
    return `
      <div class="bm-card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px">
          <span class="tag ${badgeCls}">${esc(bm.badge)}</span>
          <span style="font-family:'DM Mono',monospace;font-size:11px;color:var(--teal)">${esc(bm.weights || '')}</span>
        </div>
        <div style="font-family:'Syne',sans-serif;font-size:16.5px;font-weight:800;margin-bottom:3px">${esc(bm.title)}</div>
        <div style="font-size:12.5px;color:var(--mid);margin-bottom:10px">${esc(bm.subtitle || '')}</div>
        ${items}
      </div>`;
  }

  function renderIGeoSection() {
    const host = document.getElementById('igeoContainer');
    const ig = app.exams?.igeo_2027;
    if (!host || !ig) return;

    const fs = ig.format_summary;
    const partsHtml = (fs.parts || [])
      .map(
        p => `
        <div class="igeo-part">
          <div class="igeo-part-code">${esc(p.code)}</div>
          <div class="igeo-part-name">${esc(p.name)}</div>
          <div>${esc(p.details)}</div>
        </div>`
      )
      .join('');

    const skillsHtml = (fs.skills || [])
      .map(s => `<span class="tag t-ib" style="text-transform:none;font-size:11px;padding:4px 8px">${esc(s)}</span>`)
      .join('');

    const catRows = (fs.categories || [])
      .map(
        c => `
        <tr>
          <td>${c.num}. ${esc(c.lt)}<br><span style="font-size:11px;color:var(--muted);font-weight:400">${esc(c.en)}</span></td>
          <td>${esc(c.plan_ref)}</td>
          <td><button class="btn btn-teal btn-sm" onclick="app.openTaskModal('${c.task_id}')">Konspektas →</button></td>
        </tr>`
      )
      .join('');

    const guideCard = `
      <div class="bm-card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px">
          <span class="tag t-soc">iGeo 2027 · JELGAVA · OFICIALUS FORMATAS</span>
          <span style="font-family:'DM Mono',monospace;font-size:11px;color:var(--purple)">WRT 40 % · MMT 20 % · FWE 40 %</span>
        </div>
        <div style="font-family:'Syne',sans-serif;font-size:17px;font-weight:800;margin-bottom:4px">${esc(fs.title)}</div>
        <div style="font-size:12.5px;color:var(--mid);margin-bottom:8px">${esc(fs.subtitle)}</div>
        <div class="igeo-parts-grid">${partsHtml}</div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin:10px 0 14px">${skillsHtml}</div>
        <div class="tbl-wrap" style="margin-bottom:0">
          <table class="tbl">
            <tr><th>12 oficialių iGeo kategorijų (LT / EN)</th><th>Atitikmuo tavo 2027 m. plane</th><th>Greita prieiga</th></tr>
            ${catRows}
          </table>
        </div>
      </div>`;

    const cartoCard = ig.cartography ? renderChecklistCard(ig.cartography, 't-phys') : '';
    const benchCard = ig.benchmark_2026 ? renderChecklistCard(ig.benchmark_2026, 't-soc') : '';
    host.innerHTML = guideCard + cartoCard + benchCard;
  }

  app.toggleSchema = function (id) {
    app.state.schemas[id] = !app.state.schemas[id];
    saveState();
    renderExamsTab();
    updateProgress();
  };

  app.toggleBenchmark = function (id) {
    app.state.benchmarks[id] = !app.state.benchmarks[id];
    saveState();
    renderExamsTab();
  };

  function renderSeminarModule() {
    const sem = app.exams.seminar_2027;
    const allQ = [...(sem.questions || []), ...(app.state.seminarQuestions || [])];
    const card = document.getElementById('seminarCard');
    card.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap;margin-bottom:10px">
        <div>
          <span class="tag t-sprint">Vasario 2027 · 30 tšk. Google Forms</span>
          <div style="font-family:'Syne',sans-serif;font-size:17px;font-weight:800;margin-top:5px">${esc(sem.title)}</div>
          <div style="font-size:12.5px;color:var(--mid)">${esc(sem.status)} · Įkelta klausimų: <strong>${allQ.length}</strong></div>
        </div>
        <div style="display:flex;gap:6px;flex-wrap:wrap">
          <button class="btn btn-teal btn-sm" id="btnAddSemQ">+ Pridėti klausimą</button>
          ${allQ.length ? '<button class="btn btn-dark btn-sm" id="btnRunSemQuiz">▶ Paleisti seminaro testą</button>' : ''}
        </div>
      </div>
      ${
        allQ.length
          ? `<div style="display:grid;gap:6px">${allQ.map((q, idx) => `<div style="padding:8px 11px;background:var(--surface2);border-radius:7px;font-size:12.5px"><strong>#${idx + 1}.</strong> ${esc(q.q)} → <span style="color:var(--teal);font-weight:600">${esc(q.a)}</span></div>`).join('')}</div>`
          : `<div class="alert a-amber" style="margin-bottom:0">Kol kas klausimų nėra — kai vasarį gausi 2027 m. mokytojų seminaro skaidres, spausk <strong>+ Pridėti klausimą</strong> arba įrašyk klausimus tiesiai į <code>app/data/exams.json</code> (laukelis <code>seminar_2027.questions</code>).</div>`
      }
    `;

    document.getElementById('btnAddSemQ').onclick = () => {
      const bodyHtml = `
        <div style="display:grid;gap:10px">
          <label>Klausimas / sąvoka iš seminaro skaidrių<br><input type="text" id="semQ" style="width:100%" placeholder="Pvz.: Kokia 2027 m. LitGeo pagrindinė tema?"></label>
          <label>Teisingas atsakymas<br><input type="text" id="semA" style="width:100%" placeholder="Atsakymas"></label>
          <label>Paaiškinimas / skaidrės pastaba (nebūtina)<br><input type="text" id="semN" style="width:100%"></label>
        </div>`;
      const footerHtml = `<button class="btn btn-teal" id="btnSaveSemQ">💾 Pridėti</button><button class="btn btn-dark" onclick="app.closeModal()">Atšaukti</button>`;
      openRawModal('<span class="tag t-sprint">Seminaras 2027</span>', 'Pridėti seminaro klausimą', bodyHtml, footerHtml);
      document.getElementById('btnSaveSemQ').onclick = () => {
        const q = document.getElementById('semQ').value.trim();
        const a = document.getElementById('semA').value.trim();
        const note = document.getElementById('semN').value.trim();
        if (!q || !a) { toast('Įrašyk ir klausimą, ir atsakymą.'); return; }
        app.state.seminarQuestions.push({ q, a, note });
        saveState();
        app.closeModal();
        renderSeminarModule();
        toast('Seminaro klausimas pridėtas!');
      };
    };

    const runBtn = document.getElementById('btnRunSemQuiz');
    if (runBtn) {
      runBtn.onclick = () => {
        app.allDecks['_seminar_2027'] = { title: 'Vasario 2027 m. seminaras', group: 'lt', cards: allQ };
        showTab('capitals');
        app.trKey = '_seminar_2027';
        document.getElementById('tname').textContent = 'Vasario 2027 m. seminaras (30 tšk.)';
        setTrainerMode(allQ.length >= 4 ? 'quiz' : 'flash');
      };
    }
  }

  /* ══════════════════════════════════════════════
     TAB 5: ŽINYNAS, GLOBALI PAIEŠKA IR LENTELĖS
  ══════════════════════════════════════════════ */
  function renderReferenceTab() {
    if (!app.reference) return;

    // Categorized Glossary of Abbreviations & Models
    const glossary = app.reference.glossary || [];
    const catHost = document.getElementById('glossaryCatPills');
    const tblGloss = document.getElementById('tblGlossary');
    const glossInput = document.getElementById('glossaryFilterInput');
    let activeGlossCat = '';

    const renderGlossaryTable = () => {
      if (!tblGloss) return;
      const gq = norm((glossInput && glossInput.value) || '');
      const rows = glossary.filter(g => {
        if (activeGlossCat && g.category !== activeGlossCat) return false;
        if (!gq) return true;
        return norm(`${g.abbr} ${g.full_lt} ${g.full_en} ${g.explanation} ${g.category}`).includes(gq);
      });
      tblGloss.innerHTML =
        '<tr><th style="width:110px">Santrumpa</th><th style="width:28%">Pilnas pavadinimas (LT / EN)</th><th>Aiškus paaiškinimas su pavyzdžiu</th></tr>' +
        (rows.length
          ? rows
              .map(
                g => `<tr>
                  <td><span class="gloss-abbr">${esc(g.abbr)}</span><div class="gloss-cat-sub">${esc(g.category)}</div></td>
                  <td><strong>${esc(g.full_lt)}</strong><div class="gloss-en">${esc(g.full_en)}</div></td>
                  <td>${esc(g.explanation)}</td>
                </tr>`
              )
              .join('')
          : '<tr><td colspan="3" style="color:var(--muted)">Pagal šį filtrą terminų nerasta.</td></tr>');
    };

    if (catHost) {
      const cats = Array.from(new Set(glossary.map(g => g.category)));
      const renderPills = () => {
        catHost.innerHTML =
          `<button class="gloss-pill${activeGlossCat === '' ? ' active' : ''}" data-cat="">Visi (${glossary.length})</button>` +
          cats
            .map(c => {
              const cnt = glossary.filter(g => g.category === c).length;
              return `<button class="gloss-pill${activeGlossCat === c ? ' active' : ''}" data-cat="${esc(c)}">${esc(c)} (${cnt})</button>`;
            })
            .join('');
        catHost.querySelectorAll('.gloss-pill').forEach(btn => {
          btn.onclick = () => {
            activeGlossCat = btn.dataset.cat;
            renderPills();
            renderGlossaryTable();
          };
        });
      };
      renderPills();
    }
    if (glossInput) glossInput.oninput = renderGlossaryTable;
    renderGlossaryTable();

    document.getElementById('tblLtGeology').innerHTML =
      '<tr><th>Struktūra / Periodas</th><th>Padėtis Lietuvoje</th><th>Pagrindinės uolienos, iškasenos ir faktai</th></tr>' +
      app.reference.lithuania_geology.map(r => `<tr><td>${esc(r.structure)}</td><td>${esc(r.location)}</td><td>${r.details}</td></tr>`).join('');

    document.getElementById('tblLtHills').innerHTML =
      '<tr><th>Kalva</th><th>Aukštis</th><th>Aukštuma ir pastaba</th></tr>' +
      app.reference.lithuania_hills.map(r => `<tr><td>${esc(r.hill)}</td><td>${esc(r.height)}</td><td>${esc(r.note)}</td></tr>`).join('');

    document.getElementById('tblLtRecords').innerHTML =
      '<tr><th>Kategorija</th><th>Objektai</th><th>Tikslūs duomenys</th></tr>' +
      app.reference.lithuania_records.map(r => `<tr><td>${esc(r.category)}</td><td>${esc(r.objects)}</td><td>${r.details}</td></tr>`).join('');

    document.getElementById('tblBooksMatrix').innerHTML =
      '<tr><th>Šaltinis</th><th>Paskirtis ir tikslūs skyriai</th><th>Kuriam etapui</th></tr>' +
      app.reference.books_matrix.map(r => `<tr><td>${esc(r.source)}</td><td>${r.chapters}</td><td>${esc(r.stage)}</td></tr>`).join('');

    const runGlobalSearch = () => {
      const q = norm(document.getElementById('globalSearchInput').value.trim());
      const scope = document.getElementById('globalSearchScope').value;
      const outEl = document.getElementById('globalSearchResults');
      if (q.length < 2) {
        outEl.innerHTML = '<div style="color:var(--muted);font-size:13px">Įvesk bent 2 raides paieškai pradėti.</div>';
        return;
      }
      const hits = [];

      // 0. Glossary of abbreviations & models
      if (!scope || scope === 'glossary') {
        glossary.forEach(g => {
          const blob = norm(`${g.abbr} ${g.full_lt} ${g.full_en} ${g.explanation} ${g.category}`);
          if (blob.includes(q)) {
            hits.push(`<div class="sres"><div><div class="st">📖 Žodynėlis · ${esc(g.category)}</div><div class="sq">${esc(g.abbr)} — ${esc(g.full_lt)} <span style="font-weight:400;color:var(--muted)">(${esc(g.full_en)})</span></div><div class="sn">${esc(g.explanation)}</div></div></div>`);
          }
        });
      }

      // 1. 16 Pop-up modals
      if (!scope || scope === 'popup') {
        Object.keys(app.plan.tasks).forEach(tid => {
          const t = app.plan.tasks[tid];
          const blob = norm(`${t.title} ${t.short} ${t.books} ${t.core.join(' ')} ${t.cases.join(' ')} ${t.diag} ${t.traps}`);
          if (blob.includes(q)) {
            hits.push(`<div class="sres"><div><div class="st">📅 Pop-up konspektas</div><div class="sq">${esc(t.title)}</div><div class="sn">${esc(t.short)}</div></div><button class="btn btn-teal btn-sm" style="flex-shrink:0" onclick="app.openTaskModal('${tid}')">Atidaryti</button></div>`);
          }
        });
      }

      // 2. World Objects
      if (!scope || scope === 'objects') {
        getAllObjects().forEach(o => {
          const blob = norm(`${o.name} ${o.country} ${o.continent} ${o.category} ${o.clue} ${(o.facts || []).join(' ')} ${(o.tags || []).join(' ')}`);
          if (blob.includes(q)) {
            hits.push(`<div class="sres"><div><div class="st">🌍 Objektas · ${esc(o.pack)}</div><div class="sq">${esc(o.name)} (${esc(o.country)})</div><div class="sn">${esc(o.clue)}</div></div><button class="btn btn-teal btn-sm" style="flex-shrink:0" onclick="app.openObjectDetailModal('${o.id}')">Peržiūrėti</button></div>`);
          }
        });
      }

      // 3. Capitals & TOPO
      if (!scope || scope === 'cap' || scope === 'topo') {
        Object.keys(app.allDecks).forEach(k => {
          const d = app.allDecks[k];
          if (scope === 'cap' && d.group !== 'cap') return;
          if (scope === 'topo' && d.group === 'cap') return;
          d.cards.forEach(c => {
            if (norm(`${c.q} ${c.a} ${c.note || ''}`).includes(q)) {
              hits.push(`<div class="sres"><div><div class="st">🗺️ ${esc(d.title)}</div><div class="sq">${esc(c.q)}</div><div class="sa">${esc(c.a)}</div>${c.note ? `<div class="sn">${esc(c.note)}</div>` : ''}</div></div>`);
            }
          });
        });
      }

      outEl.innerHTML = hits.length
        ? `<div style="font-size:12px;color:var(--muted);margin-bottom:8px">Rasta rezultatų: ${hits.length}</div>` + hits.slice(0, 120).join('')
        : '<div style="color:var(--muted)">Nieko nerasta.</div>';
    };

    document.getElementById('globalSearchInput').oninput = runGlobalSearch;
    document.getElementById('globalSearchScope').onchange = runGlobalSearch;
  }

  /* ── KEYBOARD SHORTCUTS ── */
  function initShortcuts() {
    document.getElementById('btnModalClose').onclick = () => app.closeModal();
    document.getElementById('modalOverlay').addEventListener('click', e => {
      if (e.target.id === 'modalOverlay') app.closeModal();
    });
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape') { app.closeModal(); return; }
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName)) return;
      const objTabActive = document.getElementById('tab-objects').classList.contains('active');
      if (objTabActive && (app.objMode === 'multimedia' || app.objMode === 'clues')) {
        if (e.code === 'Space' && !app.srsRevealed) {
          e.preventDefault();
          const btn = document.getElementById('btnRevealSrs');
          if (btn) btn.click();
        } else if (app.srsRevealed) {
          if (e.key === '1') app.gradeSRS(1);
          else if (e.key === '2') app.gradeSRS(3);
          else if (e.key === '3') app.gradeSRS(4);
          else if (e.key === '4') app.gradeSRS(5);
        }
      }
    });
  }

  function renderAll() {
    renderPlan();
    populateObjectFilters();
    renderObjectsWorkspace();
    renderTrainerGrids();
    renderExamsTab();
    renderReferenceTab();
    updateProgress();
  }

  /* ── BOOTSTRAP ── */
  async function init() {
    loadState();
    initHeaderControls();
    initShortcuts();

    document.querySelectorAll('.nav-item[data-tab], .bottom-nav-item[data-tab]').forEach(el => {
      el.addEventListener('click', () => showTab(el.dataset.tab));
    });

    try {
      const [plan, capitals, topo, exams, reference, manifest, worldGeo] = await Promise.all([
        fetchJSON('./data/plan.json'),
        fetchJSON('./data/capitals.json'),
        fetchJSON('./data/topo.json'),
        fetchJSON('./data/exams.json'),
        fetchJSON('./data/reference.json'),
        fetchJSON('./data/objects/manifest.json'),
        fetchJSON('./data/world_countries.geojson').catch(() => null),
      ]);

      app.plan = plan;
      app.capitals = capitals;
      app.topo = topo;
      app.exams = exams;
      app.reference = reference;
      app.manifest = manifest;
      app.worldGeo = worldGeo;

      // Load all modular object packs listed in manifest.json
      const packResults = await Promise.all(
        (manifest.packs || []).map(p => fetchJSON(`./data/objects/${p.file}`).catch(() => []))
      );
      app.objects = packResults.flat();
      app.objectsById = {};
      app.objects.forEach(o => { app.objectsById[o.id] = o; });

      const hdrCnt = document.getElementById('hdrObjCount');
      if (hdrCnt) hdrCnt.textContent = app.objects.length;

      buildAllDecks();
      renderAll();
      if (app.refreshOfflineCacheStatus) app.refreshOfflineCacheStatus();
    } catch (err) {
      console.error('LitGeo Hub boot error:', err);
      document.getElementById('planContainer').innerHTML = `
        <div class="alert a-red">
          <strong>Nepavyko užkrauti JSON duomenų!</strong><br>
          Jei atidarei <code>index.html</code> tiesiogiai per <code>file://</code>, paleisk vietinį serverį (<code>python -m http.server 8080</code> aplanke <code>app</code>) ir atsidaryk <code>http://localhost:8080</code>.<br>
          <small>${esc(err.message)}</small>
        </div>`;
    }
  }

  init();
})();
