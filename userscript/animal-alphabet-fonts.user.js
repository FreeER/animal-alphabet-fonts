// ==UserScript==
// @name         Animal Alphabet font switcher (Fox, Cat, Puppy, Devil, Skeleton)
// @namespace    https://github.com/FreeER/animal-alphabet-fonts
// @version      1.6.0
// @description  Switch any page's text to the Fox, Cat, Puppy, Devil or Skeleton Alphabet fonts: faces, whole-body poses or simple line letters, ink or colour, every coat, per site. Alt+Shift+F opens the panel.
// @author       FreeER
// @license      MIT
// @homepageURL  https://github.com/FreeER/animal-alphabet-fonts
// @supportURL   https://github.com/FreeER/animal-alphabet-fonts/issues
// @downloadURL  https://raw.githubusercontent.com/FreeER/animal-alphabet-fonts/main/userscript/animal-alphabet-fonts.user.js
// @updateURL    https://raw.githubusercontent.com/FreeER/animal-alphabet-fonts/main/userscript/animal-alphabet-fonts.user.js
// @match        *://*/*
// @run-at       document-start
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        GM_xmlhttpRequest
// @grant        GM_registerMenuCommand
// @grant        GM_addValueChangeListener
// @grant        GM_addStyle
// @connect      cdn.jsdelivr.net
// @connect      raw.githubusercontent.com
// ==/UserScript==

/*
 * How it works
 * - Fonts are downloaded only when switched on, from a pinned commit of the repo
 *   (immutable URLs, so the browser's HTTP cache keeps them), then registered with
 *   the FontFace API from the bytes. Fonts loaded that way are not subject to the
 *   page's Content-Security-Policy, so it works on sites like GitHub too.
 * - Styles go in a constructable stylesheet (also exempt from CSP), with a <style>
 *   fallback. Open shadow roots (web components) get the same rules.
 * - Settings: one global set, plus optional per-site overrides. Synced live
 *   across tabs.
 * - Code, editors, maths and icon fonts are left alone.
 * - Sites that show emoji as pictures (Facebook, Twemoji) get the font's emoji drawn
 *   on a canvas and shown in place of their pictures, by CSS only.
 */
(function () {
  'use strict';

  // ---------------------------------------------------------------- data --
  // Fonts come from this commit; bump it (and @version) after a font release.
  const FONT_COMMIT = 'a8977dab81726b891c162524d8a71c6025c62cbb';
  const FONT_BASES = [
    `https://cdn.jsdelivr.net/gh/FreeER/animal-alphabet-fonts@${FONT_COMMIT}/`,
    `https://raw.githubusercontent.com/FreeER/animal-alphabet-fonts/${FONT_COMMIT}/`,
  ];

  // Coats are CPAL palette indices in the colour fonts (index 1 is the default
  // coat with light ink; not needed, the outline follows the text colour instead).
  const ANIMALS = {
    fox: {
      label: 'Fox', file: 'FoxAlphabet', emoji: '🦊',
      coats: [['Red', 0], ['Arctic', 2], ['Silver', 3], ['Fennec', 4], ['Mixed', 5]],
    },
    cat: {
      label: 'Cat', file: 'CatAlphabet', emoji: '🐱',
      coats: [['Grey tabby', 0], ['Ginger', 2], ['Black', 3], ['Siamese', 4], ['Mixed', 5]],
    },
    puppy: {
      label: 'Puppy', file: 'PuppyAlphabet', emoji: '🐶',
      coats: [['Golden', 0], ['Beagle', 2], ['Chocolate', 3], ['Black', 4], ['Mixed', 5]],
    },
    devil: {
      label: 'Devil', file: 'DevilAlphabet', emoji: '😈',
      coats: [['Red', 0], ['Imp', 2], ['Shadow', 3], ['Frost', 4], ['Mixed', 5]],
    },
    skeleton: {
      label: 'Skeleton', file: 'SkeletonAlphabet', emoji: '💀',
      coats: [['Bone', 0], ['Glow', 2], ['Midnight', 3], ['Sugar', 4], ['Mixed', 5]],
    },
  };

  // Three sets of drawings. Poses and Line have no emoji and no small-size cut, so small
  // text and emoji use the Faces fonts of the same creature. Poses has one weight; Line is ink only.
  const SETS = { faces: 'Faces', poses: 'Poses', line: 'Line' };

  const DEFAULTS = {
    enabled: false,
    animal: 'fox',
    set: 'faces',        // 'faces' | 'poses' | 'line'
    style: 'color',      // 'ink' | 'color'
    coat: { fox: 0, cat: 0, puppy: 0, devil: 0, skeleton: 0 },
    cut: 'auto',         // 'auto' (Text for body, display for big headings) | 'text' | 'display'
    scope: 'all',        // 'all' | 'headings'
    emoji: true,         // use the animal emoji from the fonts (also replaces sites' emoji images)
    skip: '',            // extra CSS selectors to leave alone
    scale: 100,          // glyph size, % of each element's own font size (CSS size-adjust)
  };

  // Letters, digits, punctuation, currency: the range used when emoji are off.
  const TEXT_RANGE = 'U+0020-007E, U+00A0-00FF, U+2010-2027, U+2030-205E, U+20A0-20CF';

  // Never restyle these (code, editors, maths, icon fonts) or anything inside them.
  const SKIP_TREES = [
    'pre', 'code', 'kbd', 'samp', 'tt', 'var', 'textarea.code', 'math', 'svg',
    '.monaco-editor', '.cm-editor', '.CodeMirror', '.ace_editor', '.katex', 'mjx-container',
    '.MathJax', '.highlight', '.blob-code', '.react-code-text',
  ];
  // Icon-font elements: skip the element itself (icons use its own font-family).
  const SKIP_SELF = [
    '[class*="material-icons"]', '[class*="material-symbols"]', '.google-symbols',
    '.glyphicon', '.codicon', '[class*="icon" i]', '[class*="Icon"]', '[data-icon]',
  ];

  const SCALE_MIN = 50, SCALE_MAX = 200, SCALE_STEP = 5;
  function clampScale(n) {
    n = Math.round(Number(n) / SCALE_STEP) * SCALE_STEP;
    return Number.isFinite(n) ? Math.min(SCALE_MAX, Math.max(SCALE_MIN, n)) : 100;
  }

  const HOST_ID = 'animal-alphabet-fonts-panel';
  const IS_TOP = window.top === window.self;

  // ------------------------------------------------------------ settings --
  function siteKey() {
    // Frames follow the setting of the page they are in, where the browser tells us.
    try {
      if (!IS_TOP) {
        const ao = location.ancestorOrigins;
        if (ao && ao.length) return new URL(ao[ao.length - 1]).hostname;
        if (document.referrer) return new URL(document.referrer).hostname;
      }
    } catch (e) { /* fall through */ }
    return location.hostname || location.protocol;
  }
  const SITE = siteKey();

  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function merge(base, over) {
    const out = { ...clone(DEFAULTS), ...clone(base || {}), ...clone(over || {}) };
    out.coat = { ...DEFAULTS.coat, ...((base && base.coat) || {}), ...((over && over.coat) || {}) };
    if (!ANIMALS[out.animal]) out.animal = DEFAULTS.animal;
    if (!SETS[out.set]) out.set = DEFAULTS.set;
    out.scale = clampScale(out.scale);
    return out;
  }
  function loadGlobal() { return GM_getValue('global', {}) || {}; }
  function loadSites() { return GM_getValue('sites', {}) || {}; }
  function hasOverride() { return Object.prototype.hasOwnProperty.call(loadSites(), SITE); }
  function effective() {
    const sites = loadSites();
    return merge(loadGlobal(), sites[SITE]);
  }
  /** Save into the site override if this site has one, else into the global settings. */
  function save(patch) {
    if (hasOverride()) {
      const sites = loadSites();
      sites[SITE] = { ...merge(loadGlobal(), sites[SITE]), ...patch };
      GM_setValue('sites', sites);
    } else {
      GM_setValue('global', { ...merge(loadGlobal()), ...patch });
    }
    apply();
  }
  function setSiteOverride(on) {
    const sites = loadSites();
    if (on) sites[SITE] = effective();
    else delete sites[SITE];
    GM_setValue('sites', sites);
    apply();
  }

  // --------------------------------------------------------------- fonts --
  const fileCache = new Map();   // file name -> Promise<ArrayBuffer>
  const faceCache = new Map();   // family|weight -> Promise<void>
  const faces = new Map();       // family|weight -> FontFace in document.fonts
  let keepKeys = null;           // faces the current settings use (others are dropped)
  let status = '';
  let statusListener = null;
  function setStatus(s) { status = s; if (statusListener) statusListener(s); }

  function gmGet(url) {
    return new Promise((resolve, reject) => {
      GM_xmlhttpRequest({
        method: 'GET', url, responseType: 'arraybuffer', timeout: 30000,
        onload: (r) => (r.status >= 200 && r.status < 300 && r.response && r.response.byteLength > 1000)
          ? resolve(r.response) : reject(new Error(`HTTP ${r.status} for ${url}`)),
        onerror: () => reject(new Error(`network error for ${url}`)),
        ontimeout: () => reject(new Error(`timeout for ${url}`)),
      });
    });
  }
  function fetchFile(name) {
    if (!fileCache.has(name)) {
      const p = (async () => {
        let err;
        for (const base of FONT_BASES) {
          try { return await gmGet(base + name); } catch (e) { err = e; }
        }
        throw err;
      })();
      p.catch(() => fileCache.delete(name));   // allow a retry later
      fileCache.set(name, p);
    }
    return fileCache.get(name);
  }

  function fileName({ animal, set, style, text, bold }) {
    const name = ANIMALS[animal].label;
    if (set === 'poses') return `fonts-poses/${name}Poses-${style === 'color' ? 'Color' : 'Ink'}.ttf`;
    if (set === 'line') return `fonts-line/${name}Line-${bold ? 'Bold' : 'Regular'}.ttf`;
    return `${ANIMALS[animal].file}-${style === 'color' ? 'Color' : 'Ink'}${text ? 'Text' : ''}${bold ? '-Bold' : ''}.ttf`;
  }
  /** A face: {animal, set, style, text, bold, emoji, scale, coat}. Family names carry every
   *  setting baked into the font, so changing one registers a new family. */
  function familyName(f) {
    return `AAF ${ANIMALS[f.animal].label} ${f.set === 'faces' ? '' : `${SETS[f.set]} `}${f.style === 'color' ? `Color C${f.coat}` : 'Ink'}${f.text ? ' Text' : ''}`
      + `${f.emoji ? '' : ' NoEmoji'}${f.scale !== 100 ? ` S${f.scale}` : ''}`;
  }

  function toBase64(buf) {
    const bytes = new Uint8Array(buf);
    let s = '';
    for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    return btoa(s);
  }

  /**
   * Colour fonts paint their outlines with palette entry 0, a fixed dark colour.
   * Point those COLR layers at 0xFFFF (the text's own colour) instead, so outlines
   * follow every element's colour: light on dark sites, blue in links, and so on.
   */
  function findTable(v, tag) {
    const numTables = v.getUint16(4);
    for (let i = 0; i < numTables; i++) {
      const rec = 12 + 16 * i;
      if (v.getUint32(rec) === tag) return { rec, at: v.getUint32(rec + 8), len: v.getUint32(rec + 12) };
    }
    return null;
  }
  function fixChecksum(v, t) {
    let sum = 0;
    for (let o = 0; o < t.len; o += 4) {
      let word = 0;
      for (let b = 0; b < 4; b++) word = word * 256 + (o + b < t.len ? v.getUint8(t.at + o + b) : 0);
      sum = (sum + word) >>> 0;
    }
    v.setUint32(t.rec + 4, sum);
  }
  /**
   * Colour fonts: (1) paint outlines (COLR layers on palette entry 0, a fixed dark
   * colour) with 0xFFFF, the text's own colour, so they follow each element's colour:
   * light on dark sites, blue in links; (2) make the chosen coat palette 0, so the
   * coat shows without CSS palettes (canvas drawing can't pick palettes).
   * The Poses fonts keep their own outline colours (gradients); there `coat` is 1 on
   * dark pages, the palette with a light ring round every drawing.
   */
  function prepareColour(buf, coat, keepInk) {
    const out = buf.slice(0);
    const v = new DataView(out);
    const colr = findTable(v, 0x434f4c52);                       // 'COLR'
    if (colr && !keepInk) {
      const layers = colr.at + v.getUint32(colr.at + 8);
      const count = v.getUint16(colr.at + 12);
      for (let k = 0; k < count; k++) {
        const pi = layers + 4 * k + 2;
        if (v.getUint16(pi) === 0) v.setUint16(pi, 0xffff);
      }
      fixChecksum(v, colr);
    }
    const cpal = findTable(v, 0x4350414c);                       // 'CPAL'
    if (cpal && coat) {
      const numPalettes = v.getUint16(cpal.at + 4);
      if (coat < numPalettes) {
        v.setUint16(cpal.at + 12, v.getUint16(cpal.at + 12 + 2 * coat));
        fixChecksum(v, cpal);
      }
    }
    return out;
  }
  /** Every code point the font maps (cmap format 12). */
  function fontCodepoints(buf) {
    const v = new DataView(buf);
    const out = new Set();
    const cmap = findTable(v, 0x636d6170);                       // 'cmap'
    if (!cmap) return out;
    const n = v.getUint16(cmap.at + 2);
    for (let i = 0; i < n; i++) {
      const st = cmap.at + v.getUint32(cmap.at + 4 + 8 * i + 4);
      if (v.getUint16(st) !== 12) continue;
      const groups = v.getUint32(st + 12);
      for (let g = 0; g < groups; g++) {
        const a = v.getUint32(st + 16 + 12 * g), b = v.getUint32(st + 20 + 12 * g);
        for (let cp = a; cp <= b && cp - a < 0x10000; cp++) out.add(cp);
      }
    }
    return out;
  }

  function faceKey(f) { return `${familyName(f)}|${f.bold ? 700 : 400}`; }
  /** Register one face (family + weight) with the document. Resolves when usable. */
  function ensureFace(f) {
    const family = familyName(f);
    const key = faceKey(f);
    const { style, emoji, scale } = f;
    if (!faceCache.has(key)) {
      const desc = { weight: f.set === 'poses' ? '100 900' : f.bold ? '700' : '400', style: 'normal', display: 'swap' };
      if (!emoji) desc.unicodeRange = TEXT_RANGE;
      // size-adjust scales only these glyphs, relative to the element's font size,
      // so it works like em: small and large text grow by the same ratio, and
      // fallback fonts and the page's own sizes are untouched.
      if (scale !== 100) desc.sizeAdjust = `${scale}%`;
      const p = fetchFile(fileName(f)).then(async (raw) => {
        const buf = style === 'color' ? prepareColour(raw, f.coat, f.set === 'poses') : raw;
        const add = (face) => {
          // Settings changed while this was loading (e.g. size pressed several times).
          if (keepKeys && !keepKeys.has(key)) { faceCache.delete(key); return; }
          document.fonts.add(face);
          faces.set(key, face);
        };
        try {
          // Bytes, not a URL: the page's CSP font-src does not apply.
          const face = new FontFace(family, new Uint8Array(buf), desc);
          await face.load();
          add(face);
        } catch (e) {
          // Some sandboxes (Firefox content scripts) refuse foreign buffers:
          // fall back to a data: URL, which works unless the page's CSP forbids it.
          const face = new FontFace(family, `url(data:font/ttf;base64,${toBase64(buf)})`, desc);
          await face.load();
          add(face);
        }
      });
      p.catch(() => faceCache.delete(key));
      faceCache.set(key, p);
    }
    return faceCache.get(key);
  }
  /** Drop faces from earlier settings (e.g. each size tried) so they don't pile up. */
  function pruneFaces(keep) {
    keepKeys = keep;
    for (const [key, face] of faces) {
      if (keep.has(key)) continue;
      try { document.fonts.delete(face); } catch (e) { /* ignore */ }
      faces.delete(key);
      faceCache.delete(key);
    }
  }
  let darkPage = false;          // for the Poses fonts' dark-page palette; see checkPage()
  function faceOf(s, text, bold) {
    const set = text ? 'faces' : s.set;                          // small sizes: always the Text cut
    const style = s.set === 'line' ? 'ink' : s.style;
    let coat = 0;
    if (style === 'color') coat = set === 'poses' ? Number(darkPage) : s.set === 'faces' ? (s.coat[s.animal] ?? 0) : 0;
    return {
      animal: s.animal, set, style, text, bold: bold && set !== 'poses', emoji: s.emoji, scale: s.scale, coat,
    };
  }
  /** The face that has the emoji: Poses and Line have none, so they borrow the Text cut's. */
  function emojiFace(s) { return faceOf(s, s.cut !== 'display' || s.set !== 'faces', false); }
  function wantedFaces(s, bothWeights) {
    const cuts = s.cut === 'auto' || (s.cut === 'display' && s.set !== 'faces') ? [true, false] : [s.cut !== 'display'];
    const out = [];
    for (const text of cuts) for (const bold of bothWeights ? [false, true] : [false]) out.push(faceOf(s, text, bold));
    return out;
  }

  // -------------------------------------------------------- emoji images --
  // Sites like Facebook swap emoji characters for their own images (<img alt="😂"
  // src=".../1f602.png">, or a span with that background-image in the composer), so
  // no font ever draws them. We draw each emoji the font has once on a canvas, in
  // the chosen font and coat, and CSS shows that drawing over the site's image.
  // No DOM changes: the site's own editor and scripts keep working.
  const TONES = [0x1f3fb, 0x1f3fc, 0x1f3fd, 0x1f3fe, 0x1f3ff];
  const TONE_BASES = [0x1f44d, 0x1f64f, 0x1f44f, 0x1f44b];       // 👍 🙏 👏 👋 have tone glyphs
  const SEQUENCES = ['\u2764\ufe0f\u200d\ud83d\udd25', '\u2764\ufe0f\u200d\ud83e\ude79', '\ud83d\udc08\u200d\u2b1b'];
  const INK = { dark: '#1d1b19', light: '#f3ede4' };
  let emojiCss = '';
  let emojiFor = '';
  let emojiBlocked = false;      // the page's CSP refused our data: images

  function isEmoji(cp) {
    if (TONES.includes(cp) || cp === 0x200d || cp === 0xfe0e || cp === 0xfe0f) return false;
    return cp >= 0x1f000 || (cp >= 0x2300 && cp <= 0x2bff);
  }
  function emojiList(cps) {
    const list = [...cps].filter(isEmoji).sort((a, b) => a - b).map((cp) => String.fromCodePoint(cp));
    for (const b of TONE_BASES) if (cps.has(b)) for (const t of TONES) if (cps.has(t)) list.push(String.fromCodePoint(b, t));
    for (const seq of SEQUENCES) if ([...seq].every((ch) => cps.has(ch.codePointAt(0)))) list.push(seq);
    return list;
  }
  function luminance(c) {
    const m = c && c.match(/rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?/);
    if (!m || (m[4] !== undefined && Number(m[4]) < 0.5)) return null;
    return (0.2126 * m[1] + 0.7152 * m[2] + 0.0722 * m[3]) / 255;
  }
  /** Outline colour for the drawings: light on dark pages. (One colour for all of them,
   *  since a picture can't follow each element's text colour.) */
  function pageInk() {
    for (const el of [document.querySelector('[role="main"]'), document.body, document.documentElement]) {
      if (!el) continue;
      const l = luminance(getComputedStyle(el).backgroundColor);
      if (l !== null) return l < 0.45 ? INK.light : INK.dark;
    }
    return matchMedia('(prefers-color-scheme: dark)').matches ? INK.light : INK.dark;
  }
  function hexForms(str) {
    const all = [...str].map((ch) => ch.codePointAt(0).toString(16));
    const bare = all.filter((h) => h !== 'fe0f' && h !== 'fe0e');
    return [...new Set([bare.join('_'), bare.join('-'), all.join('-'), all.join('_')])];
  }
  function emojiRule(str, url) {
    const src = hexForms(str).flatMap((h) => ['png', 'svg', 'webp'].map((ext) => `[src*="/${h}.${ext}"]`));
    const bg = hexForms(str).map((h) => `[style*="/${h}.png"]`);
    const alts = [...new Set([str, str.replace(/\ufe0f/g, ''), [...str].length === 1 ? `${str}\ufe0f` : str])];
    const altSel = alts.map((a) => `[alt="${a}"]:is([src*="emoji" i], [class*="emoji" i])`);
    return `img:is(${[...src, ...altSel].join(', ')}) {
  object-position: -99999px -99999px !important;
  background: url("${url}") center / contain no-repeat !important;
}
:not(img):is(${bg.join(', ')}) {
  background-image: url("${url}") !important; background-size: contain !important;
  background-position: center !important; background-repeat: no-repeat !important;
}`;
  }
  async function renderEmojiCss(s) {
    const face = emojiFace(s);
    const family = familyName(face);
    const cps = fontCodepoints(await fetchFile(fileName(face)));
    const ink = pageInk();
    const px = 48;
    const font = `${px}px "${family}"`;
    await document.fonts.load(font, '\u263a');
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    const rules = [];
    for (const str of emojiList(cps)) {
      ctx.font = font;
      const m = ctx.measureText(str);
      const w = m.actualBoundingBoxLeft + m.actualBoundingBoxRight;
      const h = m.actualBoundingBoxAscent + m.actualBoundingBoxDescent;
      if (!(w > 0 && h > 0)) continue;
      const size = Math.ceil(Math.max(w, h)) + 2;
      canvas.width = canvas.height = size;               // also clears the canvas
      ctx.font = font;
      ctx.fillStyle = ink;
      ctx.fillText(str, (size - w) / 2 + m.actualBoundingBoxLeft, (size - h) / 2 + m.actualBoundingBoxAscent);
      rules.push(emojiRule(str, canvas.toDataURL('image/png')));
    }
    return { css: rules.join('\n'), count: rules.length, key: `${family}|${ink}` };
  }
  /** (Re)draw the emoji pictures when the font, coat or page darkness changed. */
  async function refreshEmoji(s, key) {
    const wanted = s.emoji && s.scope === 'all' && !emojiBlocked;
    const want = wanted ? `${familyName(emojiFace(s))}|${pageInk()}` : '';
    if (want === emojiFor) return;
    const r = wanted ? await renderEmojiCss(s) : { css: '', count: 0, key: '' };
    if (JSON.stringify(effective()) !== key) return;    // settings moved on meanwhile
    emojiCss = r.css;
    emojiFor = r.key;
    setDocCss(buildCss(s, false));
    setShadowCss(buildCss(s, true));
    if (r.count) setStatus(`Fonts loaded · ${r.count} emoji pictures ready`);
  }
  // If the page's CSP blocks data: images, drop the pictures (the site's images return).
  document.addEventListener('securitypolicyviolation', (e) => {
    if (emojiBlocked || !emojiCss || !String(e.blockedURI).startsWith('data')) return;
    emojiBlocked = true;
    emojiCss = '';
    emojiFor = '';
    const s = effective();
    if (s.enabled) { setDocCss(buildCss(s, false)); setShadowCss(buildCss(s, true)); }
    setStatus('This site blocks the emoji pictures; its own emoji stay');
  });

  // ----------------------------------------------------------------- css --
  function validSelector(sel) {
    if (!sel || !sel.trim()) return null;
    try { document.createDocumentFragment().querySelector(sel); return sel.trim(); } catch (e) { return null; }
  }
  function skipList(s) {
    const list = [...SKIP_TREES.flatMap((t) => [t, `${t} *`]), ...SKIP_SELF, `#${HOST_ID}`];
    const extra = validSelector(s.skip);
    if (extra) list.push(...extra.split(',').flatMap((t) => [t.trim(), `${t.trim()} *`]));
    return list.join(', ');
  }

  /** Families in use and the CSS for a document (`shadow` = rules for a shadow root). */
  function plan(s) {
    const body = familyName(faceOf(s, s.cut !== 'display', false));
    const big = familyName(faceOf(s, s.cut === 'text', false));
    // Characters Poses and Line don't draw (emoji, brackets) come from the Faces fonts.
    const rest = s.set === 'faces' ? '' : `"${familyName(emojiFace(s))}", `;
    return { body, big, rest };
  }
  function buildCss(s, shadow) {
    const p = plan(s);
    const skip = skipList(s);
    // :not(#a#b) adds ID-level specificity so ordinary site !important rules lose.
    const boost = ':not(#aaf-x#aaf-y)';
    const fallback = `${p.rest}system-ui, sans-serif`;
    const everything = shadow ? '*' : 'body, body *';
    const headings = 'h1, h2, h3, h4, h5, h6, [role="heading"]';
    const scope = s.scope === 'headings'
      ? `${headings}, :is(${headings}) *`
      : everything;
    const bigScope = 'h1, h2, :is(h1, h2) *, [role="heading"][aria-level="1"], [role="heading"][aria-level="2"]';
    let css = `:where(${scope}):not(${skip})${boost} {
  font-family: "${p.body}", ${fallback} !important;
}`;
    if (s.cut === 'auto') {
      css += `
:where(${bigScope}):not(${skip})${boost} {
  font-family: "${p.big}", ${fallback} !important;
}`;
    }
    if (s.emoji && s.scope === 'all' && emojiCss) css += `\n${emojiCss}`;
    return css;
  }

  // Stylesheet plumbing: constructable sheets first (CSP-exempt), <style> as fallback.
  const sheets = { doc: null, shadow: null };
  let docStyleEl = null;
  const shadowRoots = new Set();
  let canAdopt = true;

  function makeSheet(css) {
    try {
      const sh = new CSSStyleSheet();
      sh.replaceSync(css);
      return sh;
    } catch (e) { canAdopt = false; return null; }
  }
  function adopt(root, sheet, old) {
    try {
      const cur = [...root.adoptedStyleSheets].filter((x) => x !== old && x !== sheet);
      root.adoptedStyleSheets = [...cur, sheet];
      return true;
    } catch (e) { return false; }
  }
  function unadopt(root, sheet) {
    try { root.adoptedStyleSheets = [...root.adoptedStyleSheets].filter((x) => x !== sheet); } catch (e) { /* ignore */ }
  }
  function styleFallback(root, css) {
    let el = Array.from(root.children || []).find((x) => x.localName === 'style' && x.hasAttribute('data-aaf'));
    if (!css) { if (el) el.remove(); return; }
    if (!el) { el = document.createElement('style'); el.setAttribute('data-aaf', ''); root.appendChild(el); }
    el.textContent = css;
  }

  function setDocCss(css) {
    if (canAdopt) {
      if (!css) {
        if (sheets.doc) unadopt(document, sheets.doc);
        sheets.doc = null;
      } else {
        const sh = makeSheet(css);
        if (sh && adopt(document, sh, sheets.doc)) { sheets.doc = sh; } else { canAdopt = false; }
      }
    }
    if (!canAdopt) {
      if (docStyleEl) { docStyleEl.remove(); docStyleEl = null; }
      if (css) {
        try { docStyleEl = GM_addStyle(css); } catch (e) {
          docStyleEl = document.createElement('style');
          docStyleEl.textContent = css;
          (document.head || document.documentElement).appendChild(docStyleEl);
        }
      }
    }
  }
  function setShadowCss(css) {
    const old = sheets.shadow;
    sheets.shadow = css && canAdopt ? makeSheet(css) : null;
    sheets.shadowCss = css;
    for (const root of shadowRoots) styleShadow(root, old);
  }
  function styleShadow(root, old) {
    if (old) unadopt(root, old);
    if (sheets.shadow && adopt(root, sheets.shadow, null)) { styleFallback(root, ''); return; }
    styleFallback(root, sheets.shadowCss);
  }

  // Open shadow roots: found on insertion; custom elements that attach later are
  // caught by a delayed second look.
  let observer = null;
  let pending = [];
  let flushQueued = false;
  function watchRoot(root) {
    if (shadowRoots.has(root)) return;
    shadowRoots.add(root);
    styleShadow(root, null);
    observe(root);
    scan(root);
  }
  function scan(node) {
    if (!node) return;
    const walker = document.createTreeWalker(node, NodeFilter.SHOW_ELEMENT);
    for (let el = walker.currentNode; el; el = walker.nextNode()) {
      if (el.shadowRoot && el.id !== HOST_ID) watchRoot(el.shadowRoot);
    }
  }
  function flush() {
    flushQueued = false;
    const nodes = pending;
    pending = [];
    for (const n of nodes) if (n.isConnected) scan(n);
    setTimeout(() => { for (const n of nodes) if (n.isConnected) scan(n); }, 800);
  }
  function observe(root) {
    if (!observer) {
      observer = new MutationObserver((muts) => {
        for (const m of muts) for (const n of m.addedNodes) if (n.nodeType === 1) pending.push(n);
        if (pending.length && !flushQueued) { flushQueued = true; requestAnimationFrame(flush); }
      });
    }
    observer.observe(root, { childList: true, subtree: true });
  }
  function startShadowWatch() {
    if (observer) return;
    observe(document.documentElement);
    scan(document.documentElement);
  }
  function stopShadowWatch() {
    if (observer) observer.disconnect();
    observer = null;
    const old = sheets.shadow;
    sheets.shadow = null; sheets.shadowCss = '';
    for (const root of shadowRoots) { if (old) unadopt(root, old); styleFallback(root, ''); }
    shadowRoots.clear();
  }

  // --------------------------------------------------------------- apply --
  let applied = '';
  /** Poses in colour have a palette for dark pages: look again once the page has its colours. */
  function checkPage() {
    const s = effective();
    if (!s.enabled || s.set !== 'poses' || s.style !== 'color') return;
    if ((pageInk() === INK.light) !== darkPage) { applied = ''; apply(); }
  }
  function apply() {
    const s = effective();
    const key = JSON.stringify(s);
    darkPage = pageInk() === INK.light;
    if (!s.enabled) {
      if (applied) { setDocCss(''); stopShadowWatch(); applied = ''; }
      setStatus('Off');
      if (panel) panel.refresh();
      return;
    }
    const want = wantedFaces(s, true);
    pruneFaces(new Set(want.map(faceKey)));
    const loads = want.map(ensureFace);
    if (key !== applied) {
      setDocCss(buildCss(s, false));
      setShadowCss(buildCss(s, true));
      startShadowWatch();
      applied = key;
    }
    setStatus('Loading fonts…');
    Promise.all(loads).then(
      () => {
        if (JSON.stringify(effective()) !== key) return;
        setStatus('Fonts loaded');
        refreshEmoji(s, key).catch((e) => setStatus(`Fonts loaded (emoji pictures failed: ${e.message})`));
      },
      (e) => setStatus(`Could not load fonts: ${e.message}`),
    );
    if (panel) panel.refresh();
  }

  // ---------------------------------------------------------------- panel --
  let panel = null;

  function h(tag, props, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (k === 'class') el.className = v;
      else if (k === 'text') el.textContent = v;
      else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
      else if (v === true) el.setAttribute(k, '');
      else if (v !== false && v != null) el.setAttribute(k, v);
    }
    for (const kid of kids.flat()) if (kid != null) el.append(kid);
    return el;
  }

  const PANEL_CSS = `
:host { all: initial; }
.panel {
  --bg: #fffdf9; --fg: #1d1b19; --muted: #6b645c; --line: #e5ddd2; --accent: #d9622b; --chip: #f4ede4;
  position: fixed; z-index: 2147483647; top: 16px; right: 16px; width: min(330px, calc(100vw - 32px));
  max-height: calc(100vh - 32px); overflow: auto; box-sizing: border-box;
  background: var(--bg); color: var(--fg); border: 1px solid var(--line); border-radius: 14px;
  box-shadow: 0 12px 40px rgba(0,0,0,.22); padding: 14px 16px 12px;
  font: 13px/1.4 system-ui, -apple-system, "Segoe UI", sans-serif; font-palette: normal;
}
@media (prefers-color-scheme: dark) {
  .panel { --bg: #23201d; --fg: #f3ede4; --muted: #b3aa9f; --line: #3b3631; --accent: #f08a4b; --chip: #302b27; }
}
.top { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; }
.title { font-weight: 650; font-size: 14px; flex: 1; }
.x { border: 0; background: transparent; color: var(--muted); font-size: 18px; cursor: pointer; padding: 2px 6px; border-radius: 6px; }
.x:hover { background: var(--chip); color: var(--fg); }
.row { display: grid; grid-template-columns: 78px minmax(0, 1fr); align-items: center; gap: 8px; margin: 7px 0; }
.row > span { color: var(--muted); }
.seg { display: flex; background: var(--chip); border-radius: 8px; padding: 2px; gap: 2px; }
.seg button { flex: 1; white-space: nowrap; min-width: 0; border: 0; background: transparent; color: var(--fg); font: inherit; padding: 4px 4px; border-radius: 6px; cursor: pointer; }
.seg button[aria-pressed="true"] { background: var(--bg); box-shadow: 0 1px 3px rgba(0,0,0,.18); font-weight: 600; }
.seg.wrap { flex-wrap: wrap; }
.seg.wrap button { flex: 1 0 30%; }
select, input[type=text] { font: inherit; color: var(--fg); background: var(--chip); border: 1px solid var(--line); border-radius: 7px; padding: 4px 6px; width: 100%; box-sizing: border-box; }
label.check { display: flex; gap: 8px; align-items: center; cursor: pointer; }
.switch { display: flex; align-items: center; justify-content: space-between; padding: 8px 10px; background: var(--chip); border-radius: 10px; margin-bottom: 8px; }
.switch b { font-weight: 600; }
.toggle { position: relative; width: 40px; height: 22px; border: 0; border-radius: 11px; background: #a39a8f; cursor: pointer; padding: 0; }
.toggle::after { content: ""; position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: #fff; transition: left .15s; }
.toggle[aria-checked="true"] { background: var(--accent); }
.toggle[aria-checked="true"]::after { left: 21px; }
.size { display: flex; align-items: center; gap: 6px; }
.size input[type=range] { flex: 1; min-width: 0; width: 0; margin: 0; accent-color: var(--accent); }
.size button { flex: none; border: 0; background: var(--chip); color: var(--fg); font: inherit; border-radius: 6px; padding: 3px 8px; cursor: pointer; }
.size .pct { min-width: 46px; font-variant-numeric: tabular-nums; }
.preview { margin: 10px 0 6px; padding: 10px; border: 1px dashed var(--line); border-radius: 10px; font-size: 22px; line-height: 1.25; min-height: 2.5em; word-break: break-word; }
.preview small { display: block; font-size: 15px; margin-top: 4px; }
.scope { margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--line); }
.foot { display: flex; justify-content: space-between; gap: 8px; color: var(--muted); font-size: 11.5px; margin-top: 8px; }
details summary { cursor: pointer; color: var(--muted); margin: 8px 0 4px; }
.hint { color: var(--muted); font-size: 11.5px; margin-top: 3px; }
`;

  function seg(options, value, onPick, wrap) {
    return h('div', { class: wrap ? 'seg wrap' : 'seg', role: 'group' },
      options.map(([v, label]) => h('button', {
        type: 'button', 'aria-pressed': String(v === value), onclick: () => onPick(v),
      }, label)));
  }

  function buildPanel() {
    const host = h('div', { id: HOST_ID });
    const root = host.attachShadow({ mode: 'closed' });
    const ui = h('div', { class: 'panel', role: 'dialog', 'aria-label': 'Animal Alphabet fonts' });
    let previewSheet = null;
    try {
      const base = new CSSStyleSheet();
      base.replaceSync(PANEL_CSS);
      previewSheet = new CSSStyleSheet();
      root.adoptedStyleSheets = [base, previewSheet];
    } catch (e) {
      root.append(h('style', { text: PANEL_CSS }));
      previewSheet = null;
    }
    const previewStyle = previewSheet ? null : root.appendChild(h('style'));
    root.append(ui);

    function render() {
      const s = effective();
      const site = hasOverride();
      const a = ANIMALS[s.animal];
      const p = plan(s);
      const css = `.preview { font-family: "${p.big}", ${p.rest}system-ui; } .preview small { font-family: "${p.body}", ${p.rest}system-ui; }`;
      if (previewSheet) previewSheet.replaceSync(css); else previewStyle.textContent = css;
      // Preview fonts load even while the page itself is switched off.
      const previewFaces = wantedFaces(s, false);
      if (!s.enabled) pruneFaces(new Set(previewFaces.map(faceKey)));
      for (const f of previewFaces) ensureFace(f).catch(() => {});
      const focused = root.activeElement && root.activeElement.dataset.k;

      ui.replaceChildren(...[
        h('div', { class: 'top' },
          h('div', { class: 'title' }, `${a.emoji} Animal Alphabet fonts`),
          h('button', { class: 'x', type: 'button', title: 'Close (Esc)', onclick: hide }, '×')),
        h('div', { class: 'switch' },
          h('div', {}, h('b', {}, s.enabled ? 'On' : 'Off'), ` · ${site ? SITE : 'all sites'}`),
          h('button', {
            class: 'toggle', type: 'button', role: 'switch', 'aria-checked': String(s.enabled),
            'aria-label': 'Use the fonts', onclick: () => save({ enabled: !s.enabled }),
          })),
        h('div', { class: 'row' }, h('span', {}, 'Animal'),
          seg(Object.entries(ANIMALS).map(([k, v]) => [k, `${v.emoji} ${v.label}`]), s.animal, (v) => save({ animal: v }), true)),
        h('div', { class: 'row' }, h('span', {}, 'Letters'),
          seg(Object.entries(SETS), s.set, (v) => save({ set: v }))),
        s.set !== 'line' ? h('div', { class: 'row' }, h('span', {}, 'Style'),
          seg([['color', 'Colour'], ['ink', 'Ink']], s.style, (v) => save({ style: v }))) : null,
        s.style === 'color' && s.set === 'faces' ? h('div', { class: 'row' }, h('span', {}, 'Coat'),
          h('select', { onchange: (e) => save({ coat: { ...s.coat, [s.animal]: Number(e.target.value) } }) },
            a.coats.map(([name, idx]) => h('option', { value: idx, selected: idx === (s.coat[s.animal] ?? 0) }, name)))) : null,
        h('div', { class: 'row' }, h('span', {}, 'Size cut'),
          seg([['auto', 'Auto'], ['text', 'Text'], ['display', 'Display']], s.cut, (v) => save({ cut: v }))),
        s.set !== 'faces' ? h('div', { class: 'hint' }, s.cut === 'display'
          ? `${SETS[s.set]} letters everywhere. They need big text, about 24–32px or more, to be readable.`
          : s.cut === 'text' ? `The Text cut has no ${SETS[s.set]} letters. Pick Auto or Display to see them.`
            : `${SETS[s.set]} letters for big headings, small text stays easy to read. Pick Display for ${SETS[s.set]} everywhere.`) : null,
        h('div', { class: 'row' }, h('span', {}, 'Size'),
          h('div', { class: 'size' },
            h('button', {
              type: 'button', 'data-k': 'minus', title: 'Smaller (Alt+Shift+−)', 'aria-label': 'Smaller',
              onclick: () => save({ scale: clampScale(s.scale - SCALE_STEP) }),
            }, '−'),
            h('input', {
              type: 'range', 'data-k': 'scale', min: SCALE_MIN, max: SCALE_MAX, step: SCALE_STEP, value: s.scale,
              'aria-label': 'Letter size',
              oninput: (e) => { ui.querySelector('.pct').textContent = `${e.target.value}%`; },
              onchange: (e) => save({ scale: clampScale(e.target.value) }),
            }),
            h('button', {
              type: 'button', 'data-k': 'plus', title: 'Bigger (Alt+Shift++)', 'aria-label': 'Bigger',
              onclick: () => save({ scale: clampScale(s.scale + SCALE_STEP) }),
            }, '+'),
            h('button', {
              type: 'button', class: 'pct', 'data-k': 'reset', title: 'Reset to 100% (Alt+Shift+0)',
              onclick: () => save({ scale: 100 }),
            }, `${s.scale}%`))),
        h('div', { class: 'row' }, h('span', {}, 'Apply to'),
          seg([['all', 'All text'], ['headings', 'Headings']], s.scope, (v) => save({ scope: v }))),
        h('div', { class: 'preview', 'aria-hidden': 'true' },
          `Hi ${a.label}! ${a.emoji}😂👍❤️`, h('small', {}, 'THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG. 0123456789 ?!')),
        h('details', {},
          h('summary', {}, 'More options'),
          h('div', { class: 'row' }, h('span', {}, 'Emoji'),
            h('label', { class: 'check' },
              h('input', { type: 'checkbox', checked: s.emoji, onchange: (e) => save({ emoji: e.target.checked }) }),
              'Use the fonts\' animal emoji')),
          h('div', { class: 'row' }, h('span', {}, 'Also skip'),
            h('input', {
              type: 'text', value: s.skip, placeholder: 'CSS selectors, e.g. .sidebar, nav',
              onchange: (e) => save({ skip: e.target.value }),
            })),
          h('div', { class: 'hint' }, 'Code, editors, maths and icon fonts are always skipped. Auto size: the Text cut for body text, the display cut for big headings. Emoji: also replaces emoji pictures on sites like Facebook (with "All text").')),
        h('div', { class: 'scope' },
          h('label', { class: 'check' },
            h('input', { type: 'checkbox', checked: site, onchange: (e) => setSiteOverride(e.target.checked) }),
            `Separate settings for ${SITE}`),
          h('div', { class: 'hint' }, site
            ? 'Changes here apply to this site only. Untick to follow the all-sites settings again.'
            : 'Changes here apply to every site without its own settings.')),
        h('div', { class: 'foot' },
          h('span', { class: 'status' }, status),
          h('span', {}, 'Alt+Shift+F')),
      ].filter(Boolean));
      if (focused) { const el = ui.querySelector(`[data-k="${focused}"]`); if (el) el.focus(); }
    }

    ui.addEventListener('keydown', (e) => { if (e.key === 'Escape') hide(); });
    return {
      host,
      refresh() { if (host.isConnected) render(); },
      show() { (document.body || document.documentElement).appendChild(host); render(); const b = ui.querySelector('.toggle'); if (b) b.focus(); },
      setStatus(s) { const el = ui.querySelector('.status'); if (el) el.textContent = s; },
    };
  }

  function show() {
    if (!IS_TOP) return;
    if (!panel) panel = buildPanel();
    panel.show();
    statusListener = (s) => panel && panel.setStatus(s);
  }
  function hide() { if (panel) panel.host.remove(); }
  function togglePanel() { if (panel && panel.host.isConnected) hide(); else show(); }

  // ------------------------------------------------------------- wiring --
  apply();
  document.addEventListener('DOMContentLoaded', checkPage);
  window.addEventListener('load', checkPage);

  // Other tabs changing settings.
  if (typeof GM_addValueChangeListener === 'function') {
    GM_addValueChangeListener('global', (n, o, v, remote) => { if (remote) apply(); });
    GM_addValueChangeListener('sites', (n, o, v, remote) => { if (remote) apply(); });
  }

  if (IS_TOP) {
    window.addEventListener('keydown', (e) => {
      if (!e.altKey || !e.shiftKey || e.ctrlKey || e.metaKey) return;
      const sizeKeys = { Equal: 1, NumpadAdd: 1, Minus: -1, NumpadSubtract: -1, Digit0: 0, Numpad0: 0 };
      if (e.code === 'KeyF') togglePanel();
      else if (e.code in sizeKeys && effective().enabled) {
        const d = sizeKeys[e.code];
        save({ scale: d === 0 ? 100 : clampScale(effective().scale + d * SCALE_STEP) });
      } else return;
      e.preventDefault();
      e.stopPropagation();
    }, true);
    GM_registerMenuCommand('Font panel (Alt+Shift+F)', show, 'f');
    GM_registerMenuCommand('Letters bigger (Alt+Shift++)', () => save({ scale: clampScale(effective().scale + SCALE_STEP) }), 'b');
    GM_registerMenuCommand('Letters smaller (Alt+Shift+−)', () => save({ scale: clampScale(effective().scale - SCALE_STEP) }), 's');
    GM_registerMenuCommand(`Turn on/off for ${SITE} only`, () => {
      const s = effective();
      const sites = loadSites();
      sites[SITE] = { ...s, enabled: !s.enabled };
      GM_setValue('sites', sites);
      apply();
    }, 't');
    GM_registerMenuCommand('Turn on/off for all sites', () => {
      const g = merge(loadGlobal());
      GM_setValue('global', { ...g, enabled: !g.enabled });
      apply();
    }, 'a');
  }
})();
