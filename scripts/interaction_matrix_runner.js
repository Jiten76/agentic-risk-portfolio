// Interaction-matrix runner - re-executes qa/interaction_matrix.json's checks on
// the REAL DOM (external finding: "88/88 is only as strong as the
// unshipped assertion harness" - this ships the harness).
//
// Run: open a workbench (index.html) or a read (read.html) in a SIZED browser
// window (geometric checks are meaningless at 0×0 - check window.innerWidth
// first), paste this whole file in the console, read the table it prints.
// Every row carries its EVIDENCE (states, geometry, text-hash values), not
// just a verdict.
(function () {
  var rows = [];
  function row(check, pass, evidence) { rows.push({ check: check, pass: !!pass, evidence: evidence }); }
  function djb2(s) { var h = 5381; for (var i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) >>> 0; return h; }
  if (window.innerWidth < 100) { console.warn('VIEWPORT ' + window.innerWidth + 'px - size the window first; geometric checks need a real viewport.'); return; }
  // JS errors thrown DURING the driven interactions are themselves a failure
  var jsErrors = [];
  window.addEventListener('error', function (e) { jsErrors.push(String(e.message).slice(0, 120)); });

  var projEl = document.getElementById('projection-source');
  var P = projEl ? JSON.parse(projEl.textContent) : null;

  if (P && P.ia && document.getElementById('spine')) {
    // ── workbench: role × node sweep ──
    var ia = P.ia;
    Object.keys(ia.paths).forEach(function (role) {
      var seen = {};
      ia.paths[role].forEach(function (node) {
        location.hash = 'role=' + role + '&node=' + node;
        window.dispatchEvent(new HashChangeEvent('hashchange'));
        var stateOk = document.body.dataset.role === role && document.body.dataset.iaNode === node;
        var vis = [];
        document.querySelectorAll('[data-node]').forEach(function (s) {
          if (s.getBoundingClientRect().height > 0) vis.push(s.getAttribute('data-node'));
        });
        var scenarioMode = !document.querySelector('[data-node]');
        var onlyNode = scenarioMode || (vis.length > 0 && vis.every(function (v) { return v === node; }));
        var sh = (document.querySelector('.step-header') || {}).textContent || '';
        var nodeDef = ia.nodes.filter(function (n) { return n.id === node; })[0] || {};
        var shOk = sh.length > 40 && sh.toLowerCase().indexOf(String(nodeDef.label || node).toLowerCase().slice(0, 8)) >= 0;
        var txt = '';
        if (scenarioMode) { txt = ((document.querySelector('.obs-title') || {}).textContent || '') + ((document.querySelector('.obs-stage-cap') || {}).textContent || ''); }
        else document.querySelectorAll('[data-node]').forEach(function (s) { if (s.getBoundingClientRect().height > 0) txt += s.textContent; });
        var th = djb2(txt);
        var distinct = !(th in seen); seen[th] = node;
        row(role + '·' + node, stateOk && onlyNode && shOk && distinct,
            { state: document.body.dataset.role + '/' + document.body.dataset.iaNode, visibleNodes: scenarioMode ? 'scenario-mode' : vis.join(','), textHash: th, headerLen: sh.length });
      });
    });
    // role-tiered affordances: leadership hides operator chrome, other roles keep it
    location.hash = 'role=leadership&node=' + ia.paths.leadership[0];
    window.dispatchEvent(new HashChangeEvent('hashchange'));
    function h(sel) { var e = document.querySelector(sel); return e ? e.getBoundingClientRect().height : null; }
    var lh = { kbd: h('.kbd-hint'), verb: h('.verb-btn'), rail: h('.rail') };
    location.hash = 'role=engineering&node=' + ia.paths.engineering[0];
    window.dispatchEvent(new HashChangeEvent('hashchange'));
    var eh = { kbd: h('.kbd-hint'), verb: h('.verb-btn'), rail: h('.rail') };
    var tiered = [lh.kbd, lh.verb, lh.rail].every(function (v) { return v === null || v === 0; });
    var kept = [eh.kbd, eh.verb, eh.rail].some(function (v) { return v > 0; });
    var noChrome = [eh.kbd, eh.verb, eh.rail].every(function (v) { return v === null || v === 0; });
    // apps with no operator chrome for ANY role (hv retired its rail wholesale)
    // pass vacuously - the assertion is "leadership never sees MORE than engineering".
    row('role tiering: leadership hides operator chrome, engineering keeps it',
        tiered && (kept || noChrome),
        { leadership: lh, engineering: eh, vacuous: noChrome && !kept });
    // round-22: the decision edge - leadership CTA (number → docket in one click)
    // + role-switch position preservation. Apps without a .lead-cta in the DOM
    // pass the CTA rows vacuously (the CTA is a rac leadership device).
    var ctaEl = document.querySelector('.lead-cta');
    if (ctaEl) {
      location.hash = 'role=leadership&node=' + ia.paths.leadership[0];
      window.dispatchEvent(new HashChangeEvent('hashchange'));
      var ctaLead = h('.lead-cta') > 0;
      var ctaDollar = /\$[\d.]+[MBK]/.test(ctaEl.textContent);
      ctaEl.click();
      window.dispatchEvent(new HashChangeEvent('hashchange'));
      var ctaRoutes = document.body.dataset.iaNode === 'docket';
      location.hash = 'role=engineering&node=' + ia.paths.engineering[0];
      window.dispatchEvent(new HashChangeEvent('hashchange'));
      var ctaEng = h('.lead-cta');
      row('leadership CTA: visible with $ under leadership, click routes to docket, hidden for engineering',
          ctaLead && ctaDollar && ctaRoutes && (ctaEng === null || ctaEng === 0),
          { leadershipH: ctaLead, dollar: ctaDollar, landedOn: ctaRoutes ? 'docket' : document.body.dataset.iaNode, engineeringH: ctaEng });
    } else {
      row('leadership CTA (no .lead-cta by design on this app)', true, { vacuousCta: true });
    }
    // round-24 (external finding, Claude: interaction-state-dependent rendering
    // defeats every static rendered-ness check): leaves that render only under
    // a filter or selection state get DRIVEN rows - the runner walks the state
    // and asserts the number appears. Apps without these controls pass vacuously.
    var regNode = (ia.paths.audit || ia.paths.basic || []).filter(function (n) { return n === 'regulation'; })[0];
    var tglEl = document.querySelector('[data-target="reg-filter-toggle"]');
    if (regNode && tglEl) {
      location.hash = 'role=audit&node=regulation';
      window.dispatchEvent(new HashChangeEvent('hashchange'));
      var regBox = document.querySelector('[data-target="regulation-residual"]');
      var allRegs = (P.regulation_residual || {}).by_regulation || [];
      var styleRow = allRegs.filter(function (r) { return /ILLUSTRATIVE|contractual/.test(r.applicability || ''); })[0];
      var styleUsd = styleRow ? '$' + (styleRow.residual_p95 / 1e6).toFixed(1) + 'M' : null;
      // detect the ROW structurally - a span whose text is EXACTLY the reg_id
      // exists only in the row list. Substring probes false-fired TWICE here
      // (reg_id also lives in the perimeter statuses; the citation also lives
      // in the always-rendered headline) - partial probes, confident wrongness.
      function rowPresent(rid) {
        return Array.prototype.some.call(regBox.querySelectorAll('span'),
          function (s) { return s.textContent.trim() === rid; });
      }
      var defShowsAll = !!styleRow && rowPresent(styleRow.reg_id)
        && regBox.textContent.indexOf(styleUsd) >= 0;
      document.querySelector('[data-target="reg-filter-toggle"]').click();
      var filteredHides = !!styleRow && !rowPresent(styleRow.reg_id);
      document.querySelector('[data-target="reg-filter-toggle"]').click();
      var restored = !!styleRow && rowPresent(styleRow.reg_id);
      row('applicability filter: style-mapped row + its $ render by DEFAULT, hide under binding-only, return on toggle',
          defShowsAll && filteredHides && restored,
          { styleRow: styleRow && styleRow.reg_id, dollar: styleUsd, defShowsAll: defShowsAll, filteredHides: filteredHides, restored: restored });
    } else {
      row('applicability filter (no reg filter on this app by design)', true, { vacuousRegFilter: true });
    }
    var pselEl = document.querySelector('[data-target="perimeter-sel"]');
    if (pselEl) {
      var ppM = (P.regulation_residual || {}).perimeter_profiles || {};
      var profs = ppM.profiles || [];
      var topReg = ((P.regulation_residual || {}).by_regulation || [])[0] || {};
      var perOk = profs.length > 0, perEv = {};
      profs.forEach(function (pr) {
        pselEl = document.querySelector('[data-target="perimeter-sel"]');  // re-render replaces the node
        pselEl.value = pr.profile_id;
        pselEl.dispatchEvent(new Event('change', { bubbles: true }));
        var sum = document.querySelector('[data-target="perimeter-summary"]');
        var box = document.querySelector('[data-target="regulation-residual"]');
        var usd = '$' + (pr.in_perimeter_residual_p95 / 1e6).toFixed(1) + 'M';
        var ok = sum && sum.textContent.indexOf(usd) >= 0;
        // round-26 (external, Claude - MODERATE: state-stale conclusion): the
        // section HEADLINE must re-derive with the selected charter - the
        // charter's own share for non-default states, the portfolio top-regime
        // line when the default state is restored.
        var headOk = pr.profile_id === ppM.default
          ? box.textContent.indexOf(topReg.share_of_portfolio_p95_pct + '%') >= 0
          : (box.textContent.indexOf(pr.share_of_portfolio_p95_pct + '%') >= 0
             && box.textContent.indexOf(pr.label) >= 0);
        perEv[pr.profile_id] = { expect: usd, rendered: !!ok, headlineStateAware: !!headOk };
        perOk = perOk && ok && headOk;
      });
      // restore the default state so later fingerprint-sensitive checks see it
      pselEl = document.querySelector('[data-target="perimeter-sel"]');
      pselEl.value = ppM.default;
      pselEl.dispatchEvent(new Event('change', { bubbles: true }));
      row('perimeter selector: every profile renders ITS in-perimeter $ AND the headline re-derives with the state',
          perOk, perEv);
    } else {
      row('perimeter selector (no perimeter selector on this app by design)', true, { vacuousPerimeter: true });
    }
    // domain rail (operator catch, 2026-12-08: the rail filtered the register
    // but NO visible signal reacted - the ledger had never driven a rail item,
    // and the ai_gov item was a no-op). These rows assert the VISIBLE reaction
    // near the click, from the data, not element existence: the register body
    // re-derives to the domain's own row count, the register eyebrow names the
    // filter and carries a way back, clear restores the portfolio view, and
    // ai_gov routes to its stated deep-dive node. The register-aware path runs
    // where the rail feeds a register (rac); apps whose rail items are
    // workflows/scenarios (atg, hv) get the generic visible-change row below;
    // apps with no rail pass vacuously.
    var railItems = document.querySelectorAll('.rail-item[data-domain]');
    var railRegTbody = document.querySelector('[data-target="register-tbody"]');
    if (railItems.length && railRegTbody) {
      // VISIBLE means on screen: every assert here pairs content with height>0
      // (the register section lives behind the sub-walker - counting rows in a
      // display:none table is exactly the blindness the operator caught, and
      // this runner's first draft repeated it).
      var railVisH = function (sel) { var e = document.querySelector(sel); return e ? e.getBoundingClientRect().height : 0; };
      var railTb = function () { return document.querySelectorAll('[data-target="register-tbody"] tr').length; };
      var railEye = function () { return (document.querySelector('[data-target="register-summary-eyebrow"]') || {}).textContent || ''; };
      var railSum = function () { return (document.querySelector('[data-target="register-summary-row"]') || {}).textContent || ''; };
      var railOnScreen = function () { return railVisH('[data-target="register-summary-eyebrow"]') > 0 && railVisH('[data-target="register-tbody"] tr') > 0; };
      var railClick = function (d) {
        document.querySelector('.rail-item[data-domain="' + d + '"]').click();
        window.dispatchEvent(new HashChangeEvent('hashchange'));
      };
      // start OFF the register chapter so the routing promise is exercised
      location.hash = 'role=' + Object.keys(ia.paths)[0] + '&node=' + ia.paths[Object.keys(ia.paths)[0]][0];
      window.dispatchEvent(new HashChangeEvent('hashchange'));
      railClick('all');
      var railAllRows = railTb(); var railAllEye = railEye();
      var railDoms = Object.keys(P.domains || {});
      var railPick = railDoms.filter(function (d) { return (P.domains[d].findings || []).length > 0; })[0];
      var railGreen = railDoms.filter(function (d) { return (P.domains[d].findings || []).length === 0; })[0];
      if (railPick) {
        var railWant = {}; (P.domains[railPick].findings || []).forEach(function (f) { railWant[f.pattern_id] = 1; });
        var railWantN = Object.keys(railWant).length;
        var railRed = (P.domains[railPick].findings || []).filter(function (f) { return f.overall_rag === 'red'; }).length;
        railClick(railPick);
        var railRollTxt = (document.querySelector('[data-target="risk-rollup"]') || {}).textContent || '';
        var railExpTxt = (document.querySelector('[data-target="register-exposure"]') || {}).textContent || '';
        row('domain rail: ' + railPick + ' → register re-derives to its own rows, the eyebrow names the filter, the table panel is ON SCREEN, and the panel holds ONE scope (rollup filtered, aggregate labeled portfolio-wide)',
            railTb() === railWantN && railEye().indexOf(railPick) >= 0 && railEye().indexOf('clear filter') >= 0
              && railSum().indexOf(String(railRed)) >= 0 && railOnScreen()
              && railRollTxt.indexOf('the rail filter') >= 0 && railExpTxt.indexOf('portfolio-wide') >= 0,
            { rows: railTb(), expected: railWantN, onScreen: railOnScreen(), eyebrow: railEye().slice(0, 90) });
      }
      if (railGreen) {
        railClick(railGreen);
        row('domain rail: green domain ' + railGreen + ' → ONE visible coverage row, eyebrow says 0 findings filtered',
            railTb() === 1 && railEye().indexOf(railGreen) >= 0 && railEye().indexOf('0 of ') >= 0 && railOnScreen(),
            { rows: railTb(), onScreen: railOnScreen(), eyebrow: railEye().slice(0, 90) });
      }
      var railClear = document.querySelector('.reg-clear-filter');
      var railClearVisible = railClear && railClear.getBoundingClientRect().height > 0;
      if (railClear) railClear.click();
      row('domain rail: a VISIBLE ✕ clear filter restores the portfolio register and its header',
          railClearVisible && railTb() === railAllRows && railEye() === railAllEye && railOnScreen(),
          { clearVisible: railClearVisible, rows: railTb(), allRows: railAllRows, eyebrow: railEye().slice(0, 60) });
      var railAg = document.querySelector('.rail-item[data-domain="ai_gov"]');
      if (railAg) {
        railClick('ai_gov');
        var railAgSec = document.querySelector('[data-node="ai-gov"]');
        row('domain rail: ai_gov keeps its promise - routes to the ai-gov deep-dive node and its panel is ON SCREEN',
            document.body.dataset.iaNode === 'ai-gov' && railAgSec && railAgSec.getBoundingClientRect().height > 0,
            { landed: document.body.dataset.iaNode, panelH: railAgSec && Math.round(railAgSec.getBoundingClientRect().height) });
        railClick('all');
      }
    } else if (railItems.length) {
      var railVis = function () {
        var t = '';
        document.querySelectorAll('[data-node]').forEach(function (s) { if (s.getBoundingClientRect().height > 0) t += s.textContent; });
        if (!t) t = ((document.querySelector('.obs-title') || {}).textContent || '') + ((document.querySelector('.obs-stage-cap') || {}).textContent || '');
        return t;
      };
      var railPrev = document.querySelector('.rail-item[aria-pressed="true"]') || railItems[0];
      var railNext = Array.prototype.filter.call(railItems, function (i) { return i !== railPrev; })[0];
      if (railNext) {
        var railBase = railVis();
        railNext.click();
        row('rail: selecting ' + railNext.dataset.domain + ' changes the visible surface',
            railVis() !== railBase, { from: railPrev.dataset.domain, to: railNext.dataset.domain });
        railPrev.click();
      }
    } else {
      row('rail (no rail on this app by design)', true, { vacuousRail: true });
    }
    // role-switch keeps your place when the node exists on the new path
    var shared = ia.paths.leadership.filter(function (n) { return ia.paths.engineering.indexOf(n) >= 0; })[0];
    if (shared) {
      location.hash = 'role=leadership&node=' + shared;
      window.dispatchEvent(new HashChangeEvent('hashchange'));
      var rsel = document.getElementById('spine-role-sel');
      rsel.value = 'engineering';
      rsel.dispatchEvent(new Event('change', { bubbles: true }));
      window.dispatchEvent(new HashChangeEvent('hashchange'));
      row('role switch preserves the current node when it exists on the new path',
          document.body.dataset.role === 'engineering' && document.body.dataset.iaNode === shared,
          { sharedNode: shared, landed: document.body.dataset.role + '/' + document.body.dataset.iaNode });
    }
    // map + Escape
    document.getElementById('spine-map-btn').click();
    var ov = document.getElementById('ia-map');
    var opened = ov && ov.style.display !== 'none' && ov.getBoundingClientRect().height > 100;
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    row('map open → Escape close', opened && ov.style.display === 'none', { openedHeight: opened });
    // read backlink - r43: the read is the workbench's closing chapter now,
    // so WHERE the ia carries a story node the spine link must jump to it.
    // atg/hv carry no story node by r43 design (their reads became redirect
    // stubs, not chapters), so there the check is vacuous-by-design - the
    // old unconditional form failed them for lacking a chapter they were
    // never given (caught re-running the ledger after the 2026-12-03 read).
    var hasStory = (ia.nodes || []).some(function (nd) { return nd.id === 'story'; });
    if (hasStory) {
      var rd = document.querySelector('.spine-read');
      row('spine carries ↞ the read link to the story chapter', rd && rd.getBoundingClientRect().height > 0 && /node=story$/.test(rd.getAttribute('href')), { href: rd && rd.getAttribute('href') });
    } else {
      row('spine read link (no story chapter on this app by r43 design)', true, { vacuousStory: true });
    }
    // a11y (round-19, class-16 standing gate): step semantics, modal semantics, focus round-trip
    var curPill = document.querySelector('.spine-node[aria-current="step"]');
    row('a11y: active spine pill carries aria-current=step', !!curPill, { pill: curPill && curPill.getAttribute('data-spine') });
    var shEl = document.querySelector('.step-header');
    row('a11y: step header is a polite live region', shEl && shEl.getAttribute('aria-live') === 'polite', { ariaLive: shEl && shEl.getAttribute('aria-live') });
    document.getElementById('spine-map-btn').click();
    var ov2 = document.getElementById('ia-map');
    var modalOk = ov2.getAttribute('role') === 'dialog' && ov2.getAttribute('aria-modal') === 'true';
    var focusIn = document.activeElement && document.activeElement.id === 'ia-map-close';
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    var focusBack = document.activeElement && document.activeElement.id === 'spine-map-btn';
    row('a11y: map is aria-modal dialog; focus enters on open and returns on Escape',
        modalOk && focusIn && focusBack, { modal: modalOk, focusIn: focusIn, focusBack: focusBack });
  } else if (document.getElementById('act-1')) {
    // ── read page: chapters / keys / live hash ──
    // r38: the chapter count is DISCOVERED, not assumed - the journey page is a
    // legitimate one-chapter surface (its stage lives outside the accordion) and
    // the runner must drive what exists, not what it remembers.
    var actIds = [];
    for (var ai = 1; ai <= 9; ai++) if (document.getElementById('act-' + ai)) actIds.push(ai);
    function openStates() {
      return actIds.map(function (i) {
        var a = document.getElementById('act-' + i);
        return a && a.classList.contains('open') && a.querySelector('.act-body').getBoundingClientRect().height > 0 ? 1 : 0;
      }).join('');
    }
    var wantState = function (n) { return actIds.map(function (i) { return i === n ? 1 : 0; }).join(''); };
    actIds.slice().reverse().forEach(function (n) {
      document.querySelector('#act-' + n + ' .act-head').click();
      row('chapter click → ' + n, openStates() === wantState(n), { open: openStates() });
    });
    var keyN = actIds[actIds.length > 1 ? 1 : 0];
    document.dispatchEvent(new KeyboardEvent('keydown', { key: String(keyN), bubbles: true }));
    row('key ' + keyN + ' opens chapter ' + keyN, openStates() === wantState(keyN), { open: openStates() });
    var hashN = actIds[actIds.length - 1];
    location.hash = 'act=' + hashN; window.dispatchEvent(new HashChangeEvent('hashchange'));
    row('#act=' + hashN + ' live hash → chapter ' + hashN, openStates() === wantState(hashN), { open: openStates() });
    var cvAct = actIds.length > 1 ? 2 : 1;
    var cv = document.querySelector('#act-' + cvAct + ' canvas') || document.querySelector('canvas');
    if (cv) row('a canvas device is initialized', cv.width > 10, { canvasWidth: cv.width });
    else row('chapter device present (no canvas by design - CSS device)', !!document.querySelector('#act-' + cvAct + '-body *'), { vacuousCanvas: true });
    var wb = document.querySelector('.masthead .wb-link') || document.querySelector('.masthead a');
    row('masthead carries a navigation link', wb && wb.getBoundingClientRect().height > 0, { href: wb && wb.getAttribute('href') });
    // a11y (round-19): accordion semantics track the open chapter
    var expOk = actIds.every(function (i) {
      var hd = document.querySelector('#act-' + i + ' .act-head');
      var open = document.getElementById('act-' + i).classList.contains('open');
      return hd && hd.getAttribute('aria-expanded') === String(open) && hd.getAttribute('aria-controls') === 'act-' + i + '-body';
    });
    row('a11y: chapter heads carry aria-expanded/aria-controls in sync', expOk, {});
    // round-18 (the atg glob-bug CLASS, gated class-wide): the read must RENDER
    // its own sealed projection - period in the title, and a headline count or
    // dollar from meta/exposure visible in the page text.
    if (P) {
      var period = (P.meta || {}).period || '';
      row('read renders its own projection: period in title', period && document.title.indexOf(period) >= 0, { period: period, title: document.title });
      var probe = null, counts = (P.meta || {}).counts || {};
      if ((P.exposure || {}).portfolio_total) probe = '$' + (P.exposure.portfolio_total.p95_usd / 1e6).toFixed(1) + 'M';
      else if (counts.findings_total) probe = counts.findings_total + ' findings';
      else if (counts.events_total) probe = String(counts.events_total);
      row('read renders its own projection: headline value in page', probe && document.body.textContent.indexOf(probe) >= 0, { probe: probe });
    }
  } else if (document.querySelector('[data-slot="door-rac"]')) {
    // ── landing: the ledger had ZERO landing rows until the 2026-12-03 cold
    // read called it out. Run this branch AFTER hydration settles (the
    // count-up takes ~1.1s; the driver waits before injecting). Every check
    // asserts CONTENT, not element existence.
    var dr = (document.querySelector('[data-slot="door-rac"]') || {}).textContent || '';
    var da = (document.querySelector('[data-slot="door-atg"]') || {}).textContent || '';
    var dh = (document.querySelector('[data-slot="door-hv"]') || {}).textContent || '';
    row('landing door-rac hydrates to a $-figure', /\$[\d.]+M/.test(dr), { text: dr });
    row('landing door-atg hydrates to a findings count', /\d+ findings?/.test(da), { text: da });
    row('landing door-hv hydrates to a detection contrast', /\d+\s*→\s*\d+ min/.test(dh), { text: dh });
    var inh = (document.querySelector('[data-slot="rac-inh"]') || {}).textContent || '';
    row('landing inherent companion hydrates', /\$[\d.]+M/.test(inh), { text: inh });
    var np = (document.querySelector('[data-slot="rac-npat"]') || {}).textContent || '';
    row('landing pattern count hydrates (computed, not typed)', /\d+/.test(np), { text: np });
    var tab = document.getElementById('pnav-tab'), pn = document.getElementById('pnav');
    if (tab && pn) {
      tab.click();
      var mapLinks = pn.querySelectorAll('a[data-pb]').length;
      row('map opens on click with the page list', pn.classList.contains('open') && mapLinks >= 7, { links: mapLinks });
      var pnx = pn.querySelector('.pn-x'); if (pnx) pnx.click();
      row('map closes again', !pn.classList.contains('open'), {});
    } else {
      row('map present on the landing', false, { tab: !!tab, nav: !!pn });
    }
    var pbs = document.querySelectorAll('a[data-pb]');
    var pbOk = pbs.length > 0 && Array.prototype.every.call(pbs, function (a) {
      return (a.getAttribute('href') || '').length > 0 && (a.getAttribute('data-pb') || '').length > 0;
    });
    row('every door/map anchor carries href + bundle target', pbOk, { anchors: pbs.length });
  } else {
    console.warn('Not a grammar surface (no ia spine, no read chapters, no landing doors) - nothing to run.');
    return;
  }

  // universal: the page must never scroll horizontally, and the driven
  // interactions must not have thrown (round-14 mobile class + silent-JS class)
  row('no horizontal document overflow at this viewport',
      document.documentElement.scrollWidth <= document.documentElement.clientWidth + 2,
      { scrollWidth: document.documentElement.scrollWidth, viewport: document.documentElement.clientWidth });
  row('zero JS errors during the driven run', jsErrors.length === 0, { errors: jsErrors.slice(0, 5) });
  var fails = rows.filter(function (r) { return !r.pass; });
  console.table(rows.map(function (r) { return { check: r.check, pass: r.pass, evidence: JSON.stringify(r.evidence) }; }));
  console.log((rows.length - fails.length) + '/' + rows.length + ' PASS' + (fails.length ? ' - FAILURES ABOVE' : ''));
  window.__matrixRows = rows;
})();
