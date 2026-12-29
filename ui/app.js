/* Knight of Lodis Mod Studio — front end
 * Vanilla JS, no build step, works offline. The in-memory model is the single
 * source of truth: every input edits it; "Build" / "Install" POST it to studio.py.
 */
(function () {
  'use strict';

  // =====================================================================================
  // 1. Constants
  // =====================================================================================

  var CLASS_MAX = 84;                 // the class table (0..84); the list shows the player classes + 4 free slots, Advanced all 85
  var ITEM_MAX = 199;                 // the stock ROM item table (0..199); 200..203 are the made-item ids (in RAM)
  var NEW_CLASS_SLOTS = [60, 61, 62, 63];
  var NEW_ITEM_SLOTS = [192, 193, 194, 195, 196, 197, 198, 199];
  var TIERS = ['0', '13', '16', '25', '31', '39'];
  var TIER_TAG = { '0': 'Every shop', '13': 'Shop level 13+', '16': 'Shop level 16+', '25': 'Shop level 25+', '31': 'Shop level 31+', '39': 'Shop level 39+' };
  var TIER_NOTE = {
    '0': 'Sold in every shop from the start — including the first shop (Solea).',
    '13': 'Appears once the shop level reaches 13 (group 0x0d).',
    '16': 'Appears once the shop level reaches 16 (group 0x10).',
    '25': 'Appears once the shop level reaches 25 (group 0x19).',
    '31': 'Appears once the shop level reaches 31 (group 0x1f).',
    '39': 'Appears once the shop level reaches 39 (group 0x27).'
  };
  var ELEMENTS = ['Earth', 'Fire', 'Wind', 'Water', 'Holy', 'Dark'];
  var ITEM_KINDS = {
    1: 'Sword', 2: 'Katana', 3: 'Thrust', 4: 'Axe', 5: 'Hammer', 6: 'Fan', 7: 'Wand', 8: 'Spear',
    9: 'Whip', 10: 'Bow', 11: 'Shield', 12: 'Armour', 13: 'Robe', 14: 'Helm', 15: 'Boots',
    16: 'Accessory', 17: 'Consumable'
  };
  var ITEM_CATEGORIES = {
    0: 'Consumable (not equipped)',
    1: 'One-handed (weapon or shield)',
    2: 'Two-handed (weapon or bow)',
    3: 'Body armour / robe',
    4: 'Helm',
    5: 'Accessory',
    6: 'Boots'
  };
var RACE_NAMES = { 0: 'None / unknown', 1: 'Human', 2: 'Kind 2', 3: 'Kind 3', 4: 'Kind 4', 5: 'Kind 5', 6: 'Kind 6' };
var TREE_NAMES = { 0: 'Neither tree', 1: 'Male tree', 2: 'Female tree', 3: 'Both trees' };

  // engine.template_classes() for the USA ROM: non-sparse vanilla classes 1..59
  // (server does not expose the list yet; state.templates overrides it if it does).
  var DEFAULT_CLASS_TEMPLATES = [1, 3, 5, 7, 9, 11, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 24, 25, 26, 27, 29, 30, 31, 32, 33, 34, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59];
  var HELP_MAX_CHARS = 32;
  var HELP_PAGE_LINES = 2;
  var NAME_MAX_CHARS = 16;
// Mirror engine._HELP_DEC exactly (see tools/kol_studio/engine.py).
var HELP_OK_CHARS = new Set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:\'()+-~!?&="…');
// Mirror engine._NAME_DEC exactly: A-Z a-z 0-9 space ' -
var NAME_OK_CHARS = new Set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 '-");

  var NEW_CLASS_HELP = 'A brand new class. Edit its\nstats and description below.';
  var NEW_ITEM_HELP = 'A brand new item. Edit its stats\nand price to make it your own.';

  var TAB_ORDER = ['rom', 'classes', 'items', 'stock', 'build'];
  var TAB_HINTS = {
    rom: 'USA ROM · 8 MiB · sha1 85a46320…',
    classes: 'Player classes + 4 free slots (60–63) · Advanced shows all 85',
    items: '200 item slots · 192–199 hold new items',
    stock: '6 shop stock tiers · tier 0 is every shop',
    build: 'Build a patch or install it into the game'
  };

  // Class-change grid chibi: the 16x32 sprite the class grid draws for a class.
  // It decodes for classes 1,3,5,7,9,11,13,14,17,19,22 (the male-tab list's
  // first eleven entries); grid slots past the 11th reuse slot 10's sprite
  // (class 22), so 26,27,29 and every new-class slot (60-63) show class
  // 22's chibi.
  // Everything else has no decoded chibi (see engine.class_chibi_source).
  var CHIBI_SOURCES = {
    1: [1, false], 3: [3, false], 5: [5, false], 7: [7, false], 9: [9, false],
    11: [11, false], 13: [13, false], 14: [14, false], 17: [17, false], 19: [19, false], 22: [22, false],
    26: [22, true], 27: [22, true], 29: [22, true],
    60: [22, true], 61: [22, true], 62: [22, true], 63: [22, true],
    64: [22, true], 65: [22, true],
    77: [22, true], 78: [22, true], 79: [22, true], 80: [22, true],
    81: [22, true], 82: [22, true], 83: [22, true], 84: [22, true]
  };

  function classChibiSource(id) {
    var s = CHIBI_SOURCES[Number(id)];
    return s ? { source: s[0], reused: s[1] } : null;
  }

  // Caption shown under the class sprite box in the class editor. The sprite
  // is the grid's sprite for the class itself (not art_class); the caption
  // names the appearance art class live so the select's effect is visible.
  function classChibiCaption(id, rec) {
    var src = classChibiSource(id);
    var art = Number(rec && rec.art_class) || 0;
    var artName = art > 0 ? classDisplayName(art, classRec(art)) : 'none';
    var artBit = ' · appearance art class: ' + artName + (art > 0 ? ' (#' + art + ')' : '');
    if (!src) return 'No class-change sprite decoded for this class (only 1, 3, 5, 7, 9, 11, 13, 14, 17, 19, 22 have one).' + artBit;
    if (src.reused) {
      return 'Grid cell reuses class 22 (Beast Tamer)’s sprite — the game’s class-change grid only caches 11 mini-sprites per tab, so cells past the 11th reuse the last one (battle sprite & portrait still come from Appearance).' + artBit;
    }
    return 'Class sprite · 16×32 — the little figure the class-change grid draws for this class.' + artBit;
  }

  function classChibiHtml(id, rec) {
    var src = classChibiSource(id);
    var cap = classChibiCaption(id, rec);
    if (!src) {
      return '<div class="chibi-block no-chibi" data-fk="class-chibi-none">' +
        '<div class="chibi-box"><span class="icon-fallback">no<br>sprite</span></div>' +
        '<div class="chibi-caption" data-fk="class-chibi-caption" id="class-chibi-caption">' + esc(cap) + '</div>' +
        '</div>';
    }
    var alt = 'Class sprite of class ' + src.source + ' — ' + classDisplayName(src.source, classRec(src.source));
    return '<div class="chibi-block" data-fk="class-chibi" data-chibi-source="' + src.source + '">' +
      '<div class="chibi-box"><img id="class-chibi-img" data-fk="class-chibi-img" src="/api/class-sprite/' + src.source + '.png?v=' + Date.now() + '" width="48" height="96" alt="' + esc(alt) + '" title="' + esc(alt) + '"></div>' +
      '<div class="chibi-caption" data-fk="class-chibi-caption" id="class-chibi-caption">' + esc(cap) + '</div>' +
      '</div>';
  }

  // Refresh the sprite caption (and reload the image) after art_class changes.
  function syncClassChibi(id) {
    var rec = classRec(id);
    var cap = document.getElementById('class-chibi-caption');
    if (cap && rec) cap.textContent = classChibiCaption(id, rec);
    var block = document.querySelector('[data-fk="class-chibi"]');
    var img = document.getElementById('class-chibi-img');
    if (block && img) {
      var source = Number(block.getAttribute('data-chibi-source')) || 0;
      if (source) img.src = '/api/class-sprite/' + source + '.png?v=' + Date.now();
    }
  }

  // =====================================================================================
  // 2. Pure helpers (exported for the node harness)
  // =====================================================================================

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function numOr(value, fallback) {
    if (value == null || value === '') return fallback;
    var n = Number(value);
    return Number.isFinite(n) ? n : fallback;
  }

  function clone(obj) {
    return JSON.parse(JSON.stringify(obj));
  }

  function hasName(name) {
    if (typeof name !== 'string') return false;
    var s = name.trim();
    return s !== '' && !/^\(?empty\)?$/i.test(s);
  }

  function isNewClassSlot(id) { return NEW_CLASS_SLOTS.indexOf(Number(id)) !== -1; }
  function isNewItemSlot(id) { return NEW_ITEM_SLOTS.indexOf(Number(id)) !== -1; }
  // Item slots the studio shows: the stock item table 0..199. 200..203 are
  // the made-item ids (kept in RAM), never ROM rows.
  function isItemSlotId(id) { id = Number(id); return id >= 0 && id <= ITEM_MAX; }
  function itemSlotTotal() { return ITEM_MAX + 1; }

  // Classes a player can reach on the class-change screen: the human class
  // families (1–22 — the 15 male-tree classes plus their female variants
  // 2,4,6,8,10,12,20) and the four new-class slots (60–63). The rest of the
  // table (0 = None, 23–59 = monsters/enemies, 64–84 = blank/NPC rows) is
  // hidden unless the Advanced switch is on (or the class is edited).
  function isPlayerClassId(id) {
    id = Number(id);
    return (id >= 1 && id <= 22) || NEW_CLASS_SLOTS.indexOf(id) !== -1;
  }

  function formatHex(value) {
    var n = numOr(value, 0);
    n = Math.trunc(n) & 0xffff;
    return '0x' + n.toString(16).toUpperCase().padStart(4, '0');
  }

  function parseIntStrict(raw, min, max) {
    var s = String(raw == null ? '' : raw).trim();
    if (!/^[+-]?\d+$/.test(s)) return { ok: false, value: null };
    var n = Number(s);
    if (!Number.isSafeInteger(n) || n < min || n > max) return { ok: false, value: null };
    return { ok: true, value: n };
  }

  function parseHexU16(raw) {
    var s = String(raw == null ? '' : raw).trim();
    var m = /^(?:0[xX])?([0-9a-fA-F]{1,4})$/.exec(s);
    if (!m) return { ok: false, value: null };
    return { ok: true, value: parseInt(m[1], 16) };
  }

  function fmtNum(n) {
    var v = Number(n);
    if (!Number.isFinite(v)) return '0';
    return String(Math.round(v)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  }

  function fmtBytes(n) {
    var v = Number(n) || 0;
    if (v < 1024) return v + ' B';
    if (v < 1024 * 1024) return (v / 1024).toFixed(1) + ' KiB';
    return (v / (1024 * 1024)).toFixed(2) + ' MiB';
  }

  function shortSha(sha) {
    var s = String(sha == null ? '' : sha);
    return s.length > 12 ? s.slice(0, 10) + '…' : (s || '—');
  }

  // Short display names for machine paths: screenshots and shared screens should not carry the
  // user's folder names.  The full path stays in the element's title (hover).
  function fileName(path) {
    var p = String(path || '');
    var i = Math.max(p.lastIndexOf('\\'), p.lastIndexOf('/'));
    return i >= 0 ? p.slice(i + 1) : p;
  }

  // "C:\Users\me\AppData\Roaming\KnightOfLodisRecomp\mod\X.ips" -> "%APPDATA%\KnightOfLodisRecomp\mod\X.ips"
  function displayPath(path) {
    var p = String(path || '');
    var m = p.match(/^(.*?)[\\\/]KnightOfLodisRecomp[\\\/]mod[\\\/](.+)$/i);
    if (!m) return p;
    return '%APPDATA%\\KnightOfLodisRecomp\\mod\\' + m[2];
  }

  function fmtTime(date) {
    function p(n) { return String(n).padStart(2, '0'); }
    return p(date.getHours()) + ':' + p(date.getMinutes()) + ':' + p(date.getSeconds());
  }

  // Mirrors studio.py clean_project_name: [^A-Za-z0-9 _.\-]+ -> _, strip " .", empty -> Mod, max 64.
  function cleanProjectName(name) {
    var s = String(name == null ? '' : name).replace(/[^A-Za-z0-9 _.\-]+/g, '_').replace(/^[ .]+|[ .]+$/g, '');
    if (!s) s = 'Mod';
    return s.slice(0, 64);
  }

  function visibleChar(ch) {
    if (ch === '\t') return 'tab';
    var code = ch.charCodeAt(0);
    if (code < 32 || code === 127) return 'U+' + code.toString(16).toUpperCase().padStart(4, '0');
    return ch;
  }

  /** Analyse a class/item help text: lines, pages, per-line length and bad characters. */
  function analyzeHelp(text) {
    var raw = text == null ? '' : String(text);
    // Mirror engine._encode_help: CRLF/CR become LF and trailing newlines are dropped
    // before the lines are counted. Interior blank lines are rejected by the build.
    var trimmed = raw.replace(/\r\n/g, '\n').replace(/\r/g, '\n').replace(/\n+$/, '');
    var parts = trimmed === '' ? [] : trimmed.split('\n');
    var lines = parts.map(function (t, i) {
      var bad = [];
      for (var k = 0; k < t.length; k++) {
        var ch = t.charAt(k);
        if (!HELP_OK_CHARS.has(ch) && bad.indexOf(ch) === -1) bad.push(ch);
      }
      var empty = t === '';
      return { no: i + 1, text: t, len: t.length, empty: empty, overlong: t.length > HELP_MAX_CHARS, bad: bad, ok: !empty && t.length <= HELP_MAX_CHARS && bad.length === 0 };
    });
    var overlong = lines.filter(function (l) { return l.overlong; });
    var badLines = lines.filter(function (l) { return l.bad.length > 0; });
    var emptyLines = lines.filter(function (l) { return l.empty; });
    var emptyText = lines.length === 0;
    var maxLen = 0;
    for (var i = 0; i < lines.length; i++) maxLen = Math.max(maxLen, lines[i].len);
    return {
      lineCount: lines.length,
      pages: Math.ceil(lines.length / HELP_PAGE_LINES),
      lines: lines,
      overlong: overlong,
      badLines: badLines,
      emptyLines: emptyLines,
      emptyText: emptyText,
      badCount: (emptyText ? 1 : 0) + emptyLines.length + overlong.length + badLines.length,
      maxLen: maxLen
    };
  }

  /** Returns null when the name is fine, otherwise a human-readable problem. */
  function nameProblem(value) {
    var s = value == null ? '' : String(value);
    if (s.length === 0) return 'Enter a name — the game shows it in lists and description boxes.';
    if (s.length > NAME_MAX_CHARS) return 'Name is ' + s.length + ' characters — the game allows ' + NAME_MAX_CHARS + '.';
    var bad = [];
    for (var i = 0; i < s.length; i++) {
      var ch = s.charAt(i);
      if (!NAME_OK_CHARS.has(ch) && bad.indexOf(ch) === -1) bad.push(ch);
    }
    if (bad.length) {
      return 'Unsupported character' + (bad.length > 1 ? 's' : '') + ': ' + bad.map(function (c) { return '"' + visibleChar(c) + '"'; }).join(', ') + ". Use A–Z, a–z, 0–9, space, ' and -.";
    }
    return null;
  }

  /**
   * The engine only rewrites a name/help when it differs from the vanilla text
   * (`is_new or name != stock name`), so an untouched vanilla value is never
   * invalid — even when it uses strip names or codes the studio can't encode.
   */
  function isVanillaName(kind, id, value) {
    if (!state.vanilla) return false;
    var rec = kind === 'class' ? classRec(id) : itemRec(id);
    if (rec && rec.new === true) return false;
    var v = kind === 'class' ? vanillaClass(id) : vanillaItem(id);
    return !!(v && v.name != null && value === v.name);
  }

  function nameProblemFor(kind, id, value) {
    if (isVanillaName(kind, id, value)) return null;
    return nameProblem(value);
  }

  function isVanillaHelp(kind, id, value) {
    if (!state.vanilla) return false;
    var rec = kind === 'class' ? classRec(id) : itemRec(id);
    if (rec && rec.new === true) return false;
    var v = kind === 'class' ? vanillaClass(id) : vanillaItem(id);
    return !!(v && v.help != null && value === v.help);
  }

  /** analyzeHelp for UI display: an untouched vanilla help is never flagged. */
  function helpAnalysisFor(kind, id, value) {
    var a = analyzeHelp(value);
    if (!isVanillaHelp(kind, id, value)) return a;
    a.lines = a.lines.map(function (l) {
      return { no: l.no, text: l.text, len: l.len, empty: false, overlong: false, bad: [], ok: true };
    });
    a.overlong = [];
    a.badLines = [];
    a.emptyLines = [];
    a.emptyText = false;
    a.badCount = 0;
    return a;
  }

  function six(values, fallback) {
    var src = Array.isArray(values) ? values : [];
    var out = [];
    for (var i = 0; i < 6; i++) out.push(numOr(src[i], fallback));
    return out;
  }

  function pair(values, dBase, dGrow) {
    var src = Array.isArray(values) ? values : [];
    return [numOr(src[0], dBase), numOr(src[1], dGrow)];
  }

  function numberedOptions(map, value, fallbackPrefix) {
    var out = Object.keys(map).map(Number).sort(function (a, b) { return a - b; }).map(function (k) {
      return { value: k, label: k + ' — ' + map[k] };
    });
    if (value != null && !out.some(function (o) { return String(o.value) === String(value); })) {
      out.unshift({ value: value, label: value + ' — unknown (' + fallbackPrefix + ' ' + value + ')' });
    }
    return out;
  }

  // ---- model records ----------------------------------------------------------------

  function makeClassPlaceholder(id) {
    return {
      id: Number(id), new: false,
      name: null, name_is_strip: false,
      help: '', help_id: null, template: null,
      tree: 1, flags: 7, race: 1, art_class: 1,
      req: { hp: 0, mp: 0, str: 0, int: 0, agi: 0, extra_a: 0, extra_b: 0, pre_a: 0, pre_b: 0 },
      growth: { hp: [0, 0], mp: [0, 0], str: [0, 0], int: [0, 0], agi: [0, 0] },
      combat: { dmg_taken: 100, resist: [100, 100, 100, 100, 100, 100], innate: 0, weapon_power: 0, x55: 0, x56: 0 }
    };
  }

  function makeItemPlaceholder(id) {
    return {
      id: Number(id), new: false,
      name: null, name_is_strip: false,
      help: '', help_id: null, template: null,
      price: 0, kind: 1, category: 1, weight: 0, phys: 0, spell: 0,
      str: 0, int: 0, agi: 0, def_pct: 0, elem_res: [0, 0, 0, 0, 0, 0]
    };
  }

  /** Build the model record for a new class from a template record. */
  function createClassRecord(tpl, slot, templateId) {
    var t = tpl || {};
    var req = t.req || {};
    var g = t.growth || {};
    var c = t.combat || {};
    var art = (Number.isInteger(templateId) && templateId >= 1 && templateId <= 84) ? templateId : 1;
    return {
      id: Number(slot), new: true,
      name: 'New Class',
      name_is_strip: false,
      help: NEW_CLASS_HELP,
      help_id: null,
      template: templateId,
      tree: 1,
      flags: 7,
      race: 1,
      art_class: art,
      req: {
        hp: numOr(req.hp, 0), mp: numOr(req.mp, 0), str: numOr(req.str, 0), int: numOr(req.int, 0), agi: numOr(req.agi, 0),
        extra_a: numOr(req.extra_a, 0), extra_b: numOr(req.extra_b, 0), pre_a: numOr(req.pre_a, 0), pre_b: numOr(req.pre_b, 0)
      },
      growth: {
        hp: pair(g.hp, 100, 5), mp: pair(g.mp, 8, 2), str: pair(g.str, 20, 4), int: pair(g.int, 12, 3), agi: pair(g.agi, 20, 5)
      },
      combat: {
        dmg_taken: numOr(c.dmg_taken, 100), resist: six(c.resist, 100), innate: numOr(c.innate, 5),
        weapon_power: numOr(c.weapon_power, 55), x55: numOr(c.x55, 55), x56: numOr(c.x56, 0)
      }
    };
  }

  /** Build the model record for a new item from a template record. */
  function createItemRecord(tpl, slot, templateId) {
    var t = tpl || {};
    return {
      id: Number(slot), new: true,
      name: 'New Item',
      name_is_strip: false,
      help: NEW_ITEM_HELP,
      help_id: null,
      template: templateId,
      price: numOr(t.price, 100),
      kind: numOr(t.kind, 1),
      category: numOr(t.category, 1),
      weight: numOr(t.weight, 0),
      phys: numOr(t.phys, 0),
      spell: numOr(t.spell, 0),
      str: numOr(t.str, 0),
      int: numOr(t.int, 0),
      agi: numOr(t.agi, 0),
      def_pct: numOr(t.def_pct, 0),
      elem_res: six(t.elem_res, 0)
    };
  }

  function classComparable(rec) {
    var r = rec || {};
    var req = r.req || {};
    var g = r.growth || {};
    var c = r.combat || {};
    return JSON.stringify([
      r.name == null ? null : String(r.name),
      r.help == null ? null : String(r.help),
      numOr(r.tree, null), numOr(r.flags, null), numOr(r.race, null), numOr(r.art_class, null),
      numOr(req.hp, null), numOr(req.mp, null), numOr(req.str, null), numOr(req.int, null), numOr(req.agi, null),
      numOr(req.extra_a, null), numOr(req.extra_b, null), numOr(req.pre_a, null), numOr(req.pre_b, null),
      pair(g.hp, null, null), pair(g.mp, null, null), pair(g.str, null, null), pair(g.int, null, null), pair(g.agi, null, null),
      numOr(c.dmg_taken, null), numOr(c.innate, null), numOr(c.weapon_power, null), numOr(c.x55, null), numOr(c.x56, null),
      six(c.resist, null)
    ]);
  }

  function itemComparable(rec) {
    var r = rec || {};
    return JSON.stringify([
      r.name == null ? null : String(r.name),
      r.help == null ? null : String(r.help),
      numOr(r.price, null), numOr(r.kind, null), numOr(r.category, null), numOr(r.weight, null),
      numOr(r.phys, null), numOr(r.spell, null), numOr(r.str, null), numOr(r.int, null), numOr(r.agi, null),
      numOr(r.def_pct, null), six(r.elem_res, null)
    ]);
  }

  function normalizeModel(raw) {
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) throw new Error('The project has no model.');
    if (!raw.classes || typeof raw.classes !== 'object' || Array.isArray(raw.classes)) throw new Error('The project model is missing its classes table.');
    if (!raw.items || typeof raw.items !== 'object' || Array.isArray(raw.items)) throw new Error('The project model is missing its items table.');
    if (!raw.stock || typeof raw.stock !== 'object' || Array.isArray(raw.stock)) raw.stock = {};
    for (var i = 0; i < TIERS.length; i++) {
      if (!Array.isArray(raw.stock[TIERS[i]])) raw.stock[TIERS[i]] = [];
    }
    if (raw.schema == null) raw.schema = 1;
    return raw;
  }

  // =====================================================================================
  // 3. State store
  // =====================================================================================

  var state = {
    view: 'loading',
    health: null,
    rom: null,                 // { path, sha1 }
    romCandidates: [],
    romError: '',
    romBusy: false,
    vanilla: null,             // pristine model snapshot (null when the ROM was never loaded)
    model: null,
    savedJson: null,           // JSON.stringify(model) at the last save/open/load
    modelFromRom: false,
    projectName: null,
    projects: [],
    openMenu: false,
    autosaveAt: null,
    sel: { class: null, item: null },
    search: { classes: '', items: '' },
    advanced: false,           // "Advanced" switch: all 85 class slots + low-level fields
    ui: {
      templateClass: 1,
      templateItem: 1,
      romPath: '',
      stockSearch: {},         // tier -> search text
      stockPick: {},           // tier -> selected item id (or null)
      installName: '',
      installNameTouched: false
    },
    build: { busy: false, result: null },
    install: { busy: false, result: null }
  };

  // ---- model accessors / mutators ----------------------------------------------------

  function classRec(id) {
    var c = state.model && state.model.classes;
    return (c && c[String(id)]) || null;
  }
  function itemRec(id) {
    var it = state.model && state.model.items;
    return (it && it[String(id)]) || null;
  }
  function vanillaClass(id) {
    var c = state.vanilla && state.vanilla.classes;
    return (c && c[String(id)]) || null;
  }
  function vanillaItem(id) {
    var it = state.vanilla && state.vanilla.items;
    return (it && it[String(id)]) || null;
  }

  function modelStock() {
    if (!state.model) return null;
    if (!state.model.stock || typeof state.model.stock !== 'object' || Array.isArray(state.model.stock)) state.model.stock = {};
    for (var i = 0; i < TIERS.length; i++) {
      if (!Array.isArray(state.model.stock[TIERS[i]])) state.model.stock[TIERS[i]] = [];
    }
    return state.model.stock;
  }
  function stockOf(tier) {
    if (!state.model) return [];
    var st = modelStock();
    return st[String(tier)] || [];
  }

  function setPath(obj, path, value) {
    var keys = String(path).split('.');
    var o = obj;
    for (var i = 0; i < keys.length - 1; i++) {
      var k = keys[i];
      if (o[k] == null || typeof o[k] !== 'object') o[k] = /^\d+$/.test(keys[i + 1]) ? [] : {};
      o = o[k];
    }
    o[keys[keys.length - 1]] = value;
  }

  function isNewClass(id, rec) { return isNewClassSlot(id) && !!rec && rec.new === true; }
  function isNewItem(id, rec) { return isNewItemSlot(id) && !!rec && rec.new === true; }

  function isClassEdited(id, rec) {
    if (!rec || isNewClassSlot(id)) return false;
    var v = vanillaClass(id);
    if (!v) return false;
    return classComparable(rec) !== classComparable(v);
  }
  function isItemEdited(id, rec) {
    if (!rec || isNewItemSlot(id)) return false;
    var v = vanillaItem(id);
    if (!v) return false;
    return itemComparable(rec) !== itemComparable(v);
  }

  function classDisplayName(id, rec) {
    if (isNewClassSlot(id) && !(rec && rec.new === true)) return 'Empty slot';
    return rec && hasName(rec.name) ? String(rec.name) : '(unnamed)';
  }
  function itemDisplayName(id, rec) {
    if (isNewItemSlot(id) && !(rec && rec.new === true)) return 'Empty slot';
    return rec && hasName(rec.name) ? String(rec.name) : '(unnamed)';
  }

  function isDirty() {
    if (!state.model) return false;
    return JSON.stringify(state.model) !== state.savedJson;
  }

  // ---- class variants (the game's +0x09 "variant of" byte) ----------------------------
  // A few rows are aliases of another class: class 2 (Soldier, female tree) is
  // the female version of class 1 (Soldier); 4 of 3, 6 of 5, 8 of 7, 10 of 9,
  // 12 of 11, 20 of 19 (and 28 of 27, 38/39 of 36/37 off the player list).
  // Their row has tree 2 and stores the parent class id in +0x09; the distinct
  // female-tree classes (Valkyrie 15, Siren 16, Witch 18, ...) have +0x09 = 0
  // and full stats of their own. The build never writes +0x09.
  function classBaseByte(id) {
    var idn = Number(id);
    var v = vanillaClass(idn);
    var r = classRec(idn);
    var src = (v && v.base != null) ? v : ((r && r.base != null) ? r : null);
    if (!src) return null;
    var b = Number(src.base);
    if (!Number.isInteger(b) || b <= 0 || b > CLASS_MAX || b === idn) return null;
    return b;
  }
  function classCounterpart(id) {
    var idn = Number(id);
    var v = vanillaClass(idn);
    var r = classRec(idn);
    var src = (v && v.counterpart != null) ? v : ((r && r.counterpart != null) ? r : null);
    if (!src) return null;
    var c = Number(src.counterpart);
    if (!Number.isInteger(c) || c <= 0 || c > CLASS_MAX || c === idn) return null;
    return c;
  }
  function classTreeNumOf(id) {
    var src = vanillaClass(id) || classRec(id) || {};
    return numOr(src.tree, 1);
  }
  // The class THIS class is the female variant of (null if it isn't one):
  //  - alias rows: tree 2 and +0x09 names the parent (2 -> 1, 4 -> 3, ...);
  //  - distinct female classes: tree 2 and the grid column pairs it with a
  //    male-tree class (Valkyrie 15 -> Swordmaster 13, Siren 16 -> Dragoon 14,
  //    Witch 18 -> Warlock 17, the female Dragon Tamer 21 -> 22).
  function femaleVariantOf(id) {
    var idn = Number(id);
    if (classTreeNumOf(idn) !== 2) return null;
    var b = classBaseByte(idn);
    if (b != null) return b;
    var c = classCounterpart(idn);
    if (c != null && classTreeNumOf(c) === 1) return c;
    return null;
  }
  // Classes whose female variant is class id (the male-tree side of a pair).
  function femaleVariantIdsOf(id) {
    var idn = Number(id);
    var out = [];
    if (classTreeNumOf(idn) !== 1) return out;
    var c = classCounterpart(idn);
    if (c != null && classTreeNumOf(c) === 2) out.push(c);
    for (var i = 0; i <= CLASS_MAX; i++) {
      if (out.indexOf(i) !== -1) continue;
      if (classBaseByte(i) === idn && classTreeNumOf(i) === 2) out.push(i);
    }
    return out;
  }
  function classTreeNote(id, rec, fv, children) {
    var tree = classTreeNumOf(id);
    if (fv != null) return 'Female variant of class ' + fv + ' — ' + esc(classDisplayName(fv, classRec(fv)));
    if (children && children.length) {
      return 'Female variant' + (children.length > 1 ? 's' : '') + ': ' + children.map(function (c) {
        return 'class ' + c + ' — ' + esc(classDisplayName(c, classRec(c)));
      }).join(', ');
    }
    if (tree === 2) return 'female tree (no male pair)';
    if (tree === 3) return 'both trees (either gender)';
    if (tree === 0) return 'no class tree';
    return '';
  }
  function variantOptionSuffix(id) {
    var fv = femaleVariantOf(id);
    return fv != null ? ' (female variant of ' + fv + ')' : '';
  }

  function selectedId(kind) { return kind === 'class' ? state.sel.class : state.sel.item; }

  function firstNamedClass() {
    // Start at 1: slot 0 is the game's dummy "None" class and a poor default selection.
    for (var id = 1; id < NEW_CLASS_SLOTS[0]; id++) {
      var r = classRec(id);
      if (r && hasName(r.name)) return id;
    }
    return 1;
  }
  function firstNamedItem() {
    for (var id = 1; id < NEW_ITEM_SLOTS[0]; id++) {
      var r = itemRec(id);
      if (r && hasName(r.name)) return id;
    }
    return 1;
  }
  function ensureSelection() {
    if (!state.model) return;
    var ids = filteredClassIds();
    if (!(Number.isInteger(state.sel.class) && ids.indexOf(state.sel.class) !== -1)) state.sel.class = ids.length ? ids[0] : firstNamedClass();
    if (!(Number.isInteger(state.sel.item) && isItemSlotId(state.sel.item))) state.sel.item = firstNamedItem();
  }

  function setAdvanced(on) {
    state.advanced = !!on;
    try { window.localStorage.setItem('kolstudio.advanced', on ? '1' : '0'); } catch (err) { /* private mode / file:// */ }
  }

  // ---- template pickers --------------------------------------------------------------

  function templateClassIds() {
    var m = state.model || {};
    var t = state.templates || {};
    var list = null;
    if (Array.isArray(t.classes) && t.classes.length) list = t.classes;
    else if (Array.isArray(m.template_classes)) list = m.template_classes;
    else if (Array.isArray(m.templates)) list = m.templates;
    else if (m.templates && Array.isArray(m.templates.classes)) list = m.templates.classes;
    if (Array.isArray(list)) {
      var out = [];
      for (var i = 0; i < list.length; i++) {
        var n = Number(list[i]);
        if (Number.isInteger(n) && n >= 1 && n <= 59) out.push(n);
      }
      if (out.length) return out;
    }
    return DEFAULT_CLASS_TEMPLATES.slice();
  }

  function templateItemIds() {
    var m = state.model || {};
    var t = state.templates || {};
    var list = null;
    if (Array.isArray(t.items) && t.items.length) list = t.items;
    else if (Array.isArray(m.template_items)) list = m.template_items;
    else if (m.templates && Array.isArray(m.templates.items)) list = m.templates.items;
    if (Array.isArray(list)) {
      var given = [];
      for (var i = 0; i < list.length; i++) {
        var n = Number(list[i]);
        if (Number.isInteger(n) && n >= 1 && n <= 191) given.push(n);
      }
      if (given.length) return given;
    }
    var out = [];
    for (var id = 1; id <= 191; id++) {
      var rec = itemRec(id);
      if (rec && hasName(rec.name)) out.push(id);
    }
    if (!out.length) for (var k = 1; k <= 191; k++) out.push(k);
    return out;
  }

  // ---- naming ------------------------------------------------------------------------

  function modName() {
    return cleanProjectName(state.ui.installName || state.projectName || 'MyMod');
  }
  function installNameValue() {
    return state.ui.installName || '';
  }

  // =====================================================================================
  // 4. DOM / network helpers
  // =====================================================================================

  function friendlyError(e) {
    if (e && (e.name === 'TypeError' || /Failed to fetch|NetworkError|Load failed/i.test(String(e.message || '')))) {
      return 'Could not reach the studio server. Is studio.py still running?';
    }
    return (e && e.message) ? String(e.message) : 'Something went wrong.';
  }

  async function fetchJson(url) {
    var res = await fetch(url, { headers: { 'Accept': 'application/json' } });
    var data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    if (!data || typeof data !== 'object') throw new Error('Unexpected response from the studio server (HTTP ' + res.status + ').');
    return data;
  }

  async function postJson(url, body) {
    var res = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    var data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    if (!data || typeof data !== 'object') throw new Error('Unexpected response from the studio server (HTTP ' + res.status + ').');
    return data;
  }

  /** Run fn (a re-render) and put keyboard focus + caret back where it was. */
  function withFocus(fn) {
    var ae = document.activeElement;
    var key = null;
    var sel = null;
    if (ae && ae !== document.body && ae !== document.documentElement) {
      key = ae.getAttribute('data-fk') || ae.id || null;
      try {
        if (typeof ae.selectionStart === 'number' && typeof ae.selectionEnd === 'number') sel = [ae.selectionStart, ae.selectionEnd];
      } catch (e) { sel = null; }
    }
    fn();
    if (!key) return;
    var el = null;
    var all = document.querySelectorAll('[data-fk], [id]');
    for (var i = 0; i < all.length; i++) {
      if (all[i].getAttribute('data-fk') === key || all[i].id === key) { el = all[i]; break; }
    }
    if (el && !el.disabled) {
      try { el.focus(); } catch (e) { /* ignore */ }
      if (sel) {
        try { if (typeof el.setSelectionRange === 'function') el.setSelectionRange(sel[0], sel[1]); } catch (e) { /* ignore */ }
      }
    }
  }

  function focusEl(el, caretAtEnd) {
    if (!el || el.disabled) return;
    try { el.focus(); } catch (e) { /* ignore */ }
    if (caretAtEnd) {
      try { var n = el.value.length; el.setSelectionRange(n, n); } catch (e) { /* ignore */ }
    }
  }

  function toast(msg, kind, ms) {
    var root = document.getElementById('toast-root');
    if (!root) return;
    var el = document.createElement('div');
    el.className = 'toast ' + (kind || 'info');
    el.setAttribute('role', 'status');
    var span = document.createElement('span');
    span.className = 'toast-msg';
    span.textContent = String(msg);
    var x = document.createElement('button');
    x.type = 'button';
    x.className = 'toast-x';
    x.setAttribute('aria-label', 'Dismiss');
    x.textContent = '×';
    x.addEventListener('click', function () { el.remove(); });
    el.appendChild(span);
    el.appendChild(x);
    root.appendChild(el);
    var life = ms || (kind === 'error' ? 6000 : 3600);
    setTimeout(function () {
      el.classList.add('leaving');
      setTimeout(function () { el.remove(); }, 260);
    }, life);
    while (root.children.length > 4) root.removeChild(root.firstChild);
  }

  // =====================================================================================
  // 5. Header, project menu, tabs, view orchestrator
  // =====================================================================================

  function renderHeader() {
    var romChip = document.getElementById('rom-chip');
    if (romChip) {
      if (state.rom) {
        romChip.innerHTML = '<span class="led ok"></span><span class="chip-label">ROM</span><strong>Loaded</strong>' +
          '<span class="chip-sub mono" title="Full sha1: ' + esc(state.rom.sha1 || '') + '">sha1 ' + esc(shortSha(state.rom.sha1 || '')) + '</span>' +
          '<span class="chip-sub" title="' + esc(state.rom.path || '') + '">' + esc(fileName(state.rom.path) || state.rom.path || '') + '</span>';
      } else {
        romChip.innerHTML = '<span class="led warn"></span><span class="chip-label">ROM</span><strong>Not loaded</strong><span class="chip-sub">Open the ROM tab to load your Knight of Lodis (USA) ROM</span>';
      }
    }
    var projChip = document.getElementById('project-chip');
    if (projChip) {
      var dirty = isDirty();
      var saveHtml = '';
      if (state.model) {
        if (dirty) {
          saveHtml = '<span class="save-state dirty" title="You have changes since the last save"><span class="led warn"></span>Unsaved changes</span>';
        } else {
          saveHtml = '<span class="save-state clean" title="The model matches the saved project"><span class="led ok"></span>' + (state.projectName ? 'Saved' : 'No changes') + '</span>';
        }
      }
      projChip.innerHTML = '<span class="chip-label">Project</span><strong title="' + esc(state.projectName ? 'Project ' + state.projectName : 'Untitled project — use Save as… to name it') + '">' + esc(state.projectName || 'Untitled') + '</strong>' + saveHtml;
    }
    var auto = document.getElementById('autosave-note');
    if (auto) auto.textContent = state.autosaveAt ? 'Autosaved to project “autosave” at ' + fmtTime(state.autosaveAt) : '';
    var bNew = document.getElementById('btn-new');
    if (bNew) {
      bNew.disabled = !state.vanilla;
      bNew.title = state.vanilla ? 'Start a new project from the vanilla data' : 'Load the ROM first — New starts from the vanilla data';
    }
    var bSave = document.getElementById('btn-save-as');
    if (bSave) bSave.disabled = !state.model;
    var bOpen = document.getElementById('btn-open');
    if (bOpen) {
      bOpen.disabled = false;
      bOpen.title = 'Open a saved project';
    }
  }

  function renderOpenMenu() {
    var menu = document.getElementById('open-menu');
    var btn = document.getElementById('btn-open');
    if (!menu || !btn) return;
    btn.setAttribute('aria-expanded', state.openMenu ? 'true' : 'false');
    menu.hidden = !state.openMenu;
    if (!state.openMenu) return;
    var h = '<div class="menu-head">Saved projects</div>';
    if (!state.projects.length) {
      h += '<div class="menu-note">No saved projects yet. Use <strong>Save as…</strong> to keep a model; building a patch also autosaves to a project named <code>autosave</code>.</div>';
    } else {
      h += state.projects.map(function (n) {
        return '<button type="button" class="menu-item" role="menuitem" data-action="project-open" data-name="' + esc(n) + '"><span class="menu-item-name">' + esc(n) + '</span>' +
          (n === 'autosave' ? '<span class="menu-item-tag" title="The automatic copy written by every build — not one of your saved projects">auto</span>' : '') + '</button>';
      }).join('');
    }
    menu.innerHTML = h;
  }

  function ensureRomTab() {
    var tabs = document.getElementById('tabs');
    if (!tabs || document.getElementById('tab-btn-rom')) return;
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'tab';
    b.dataset.action = 'tab';
    b.dataset.tab = 'rom';
    b.id = 'tab-btn-rom';
    b.title = 'Load or change the Knight of Lodis (USA) ROM';
    b.innerHTML = '<span class="tab-ico" aria-hidden="true">◈</span> ROM';
    tabs.insertBefore(b, tabs.firstChild);
  }

  function renderTabs() {
    for (var i = 0; i < TAB_ORDER.length; i++) {
      var t = TAB_ORDER[i];
      var btn = document.getElementById('tab-btn-' + t);
      if (!btn) continue;
      var active = state.view === t;
      btn.classList.toggle('active', active);
      btn.disabled = (t !== 'rom') && !state.model;
      if (active) btn.setAttribute('aria-current', 'page'); else btn.removeAttribute('aria-current');
    }
    var hint = document.getElementById('tab-hint');
    if (hint) hint.textContent = TAB_HINTS[state.view] || '';
  }

  function render() {
    if (!state.model && state.view !== 'rom' && state.view !== 'loading') state.view = 'rom';
    renderHeader();
    renderOpenMenu();
    renderTabs();
    var views = ['loading', 'rom', 'classes', 'items', 'stock', 'build'];
    for (var i = 0; i < views.length; i++) {
      var sec = document.getElementById('view-' + views[i]);
      if (sec) sec.hidden = state.view !== views[i];
    }
    if (state.view === 'rom') renderRomView();
    else if (state.view === 'classes') renderClassesView();
    else if (state.view === 'items') renderItemsView();
    else if (state.view === 'stock') renderStockView();
    else if (state.view === 'build') renderBuildView();
  }

  // =====================================================================================
  // 6. ROM view
  // =====================================================================================

  function renderRomView() {
    var el = document.getElementById('view-rom');
    if (!el) return;
    var busy = state.romBusy;
    var cands = Array.isArray(state.romCandidates) ? state.romCandidates : [];
    var h = '<div class="rom-panel">';
    h += '<div class="card block">' +
      '<div class="panel-head"><div>' +
      '<h2>' + (state.rom ? 'ROM loaded' : 'Load your Knight of Lodis ROM') + '</h2>' +
      '<p>' + (state.rom
        ? 'The studio reads the USA ROM into memory and edits a copy of its data. Your ROM file is never modified — building only produces patch files and a patched copy under <code>out/</code>.'
        : 'The studio edits class and item data from the USA ROM of <em>Tactics Ogre: The Knight of Lodis</em> — exactly 8 MiB, sha1 <code>85a46320…</code>. Everything stays on this computer.') +
      '</p>' +
      '</div>' + (state.rom ? '<span class="chip"><span class="led ok"></span><span class="chip-label">Loaded</span></span>' : '') +
      '</div>' +
      (state.rom ? '<div class="result-block" style="margin-top:10px"><div class="path-box" title="' + esc(state.rom.path || '') + '">' + esc(fileName(state.rom.path) || state.rom.path || '(uploaded ROM)') + '</div><div class="sha-row"><span class="sha-label">ROM sha1</span><span class="sha-value">' + esc(state.rom.sha1 || '—') + '</span></div></div>' : '') +
      '</div>';
    if (state.romError) {
      h += '<div class="alert error" role="alert"><strong>Couldn’t load that ROM.</strong> ' + esc(state.romError) + '</div>';
    }
    if (busy) {
      h += '<div class="notice"><span class="spinner small" aria-hidden="true"></span> Reading the ROM and building the data model…</div>';
    }
    h += '<div class="rom-grid">';
    // candidates
    h += '<div class="card block"><h3>Found on this computer</h3>';
    if (cands.length) {
      h += '<div class="cand-list">' + cands.map(function (c) {
        var ok = !!c.ok;
        var sha = c.sha1 ? String(c.sha1) : '';
        return '<button type="button" class="cand ' + (ok ? 'ok' : 'bad') + '" data-action="rom-candidate" data-path="' + esc(c.path || '') + '"' + (busy ? ' disabled' : '') + '>' +
          '<span class="cand-ico" aria-hidden="true">' + (ok ? '✓' : '?') + '</span>' +
          '<span class="cand-main"><span class="cand-path">' + esc(c.path || '') + '</span>' +
          '<span class="cand-sub">' + (ok ? 'USA ROM — sha1 ' + esc(shortSha(sha)) : 'sha1 ' + esc(shortSha(sha)) + ' — not the USA ROM') + '</span></span>' +
          '<span class="cand-go">' + (ok ? 'Load →' : 'Try') + '</span></button>';
      }).join('') + '</div>';
    } else {
      h += '<div class="empty-state">No ROM files found in the usual places.<br>Type its path on the right, or upload the file below.</div>';
    }
    h += '<div class="field-help" style="margin-top:10px">The studio lists the ROM files it found by itself (in its <code>data/</code> folder and the usual places). Click one to load it. A file that is not the USA ROM is listed with its sha1 and shows a clear error if you try it.</div>';
    h += '</div>';
    // path + upload
    h += '<div class="card block"><h3>Use a path or upload the file</h3>' +
      '<div class="field"><label for="rom-path">ROM file path</label>' +
      '<div class="row"><input class="input mono grow" type="text" id="rom-path" data-bind="rom-path" data-fk="rom-path" value="' + esc(state.ui.romPath || '') + '" placeholder="C:/Games/Knight of Lodis (USA).gba" autocomplete="off" spellcheck="false" aria-label="ROM file path">' +
      '<button type="button" class="btn primary" data-action="rom-path-load"' + (busy ? ' disabled' : '') + '>Load path</button></div>' +
      '<div class="field-help">Full path to an 8 MiB Knight of Lodis (USA) ROM. Press Enter to load. A bare file name that matches one of the candidates also works.</div></div>' +
      '<div class="divider"></div>' +
      '<div class="field"><label for="rom-file">…or upload the ROM file</label>' +
      '<input class="file-input" type="file" id="rom-file" accept=".gba,.bin,application/octet-stream"' + (busy ? ' disabled' : '') + '>' +
      '<div class="field-help">The file is sent only to this local studio (<code>127.0.0.1</code>), saved under <code>data/</code> and loaded. It must be exactly 8 MiB with the USA sha1; any other file shows a clear error.</div></div>' +
      '<div class="divider"></div>' +
      '<div class="field-help">USA ROM sha1: <code>85a46320a31f16f5c6dda27fc094edd078dbe43d</code>. Other regions (for example the Japanese ROM) are not supported by this studio.</div>' +
      '</div>';
    h += '</div></div>';
    el.innerHTML = h;
  }

  function applyRomLoaded(path, data, opts) {
    var model = data && data.model;
    if (!model || typeof model !== 'object' || !model.classes || !model.items) {
      throw new Error('The studio returned the ROM without a data model.');
    }
    state.rom = {
      path: (data.rom && data.rom.path) || path || '(loaded ROM)',
      sha1: (data.rom && data.rom.sha1) || ''
    };
    // The server does not expose engine.template_classes()/template_items() yet;
    // accept them if a future /api/rom adds them (top-level `templates`).
    if (data.templates && typeof data.templates === 'object' && !Array.isArray(data.templates)) {
      state.templates = {
        classes: Array.isArray(data.templates.classes) ? data.templates.classes.slice() : [],
        items: Array.isArray(data.templates.items) ? data.templates.items.slice() : []
      };
    }
    state.vanilla = clone(model);
    normalizeModel(state.vanilla);
    if (!state.model) {
      state.model = clone(model);
      normalizeModel(state.model);
      state.savedJson = JSON.stringify(state.model);
      state.modelFromRom = true;
      state.projectName = null;
      state.sel = { class: null, item: null };
      state.search = { classes: '', items: '' };
      state.ui.installName = '';
      state.ui.installNameTouched = false;
      state.build.result = null;
      state.install.result = null;
    }
    ensureSelection();
    state.romError = '';
    state.view = 'classes';
    if (!(opts && opts.quiet)) toast('ROM loaded. Edits stay in the studio until you build — your ROM file is never modified.', 'ok');
  }

  async function loadRom(path) {
    if (state.romBusy) return;
    var p = String(path == null ? '' : path).trim();
    if (!p) {
      state.romError = 'Enter the path to your ROM file first.';
      withFocus(function () { render(); });
      return;
    }
    state.romBusy = true;
    state.romError = '';
    withFocus(function () { render(); });
    try {
      var data = await postJson('/api/rom', { path: p });
      if (!data.ok) state.romError = data.error || 'The studio could not load that ROM.';
      else applyRomLoaded(p, data);
    } catch (e) {
      state.romError = friendlyError(e);
    } finally {
      state.romBusy = false;
      withFocus(function () { render(); });
    }
  }

  async function uploadRom(file) {
    if (!file || state.romBusy) return;
    if (file.size !== 8 * 1024 * 1024) {
      state.romError = 'That file is ' + fmtBytes(file.size) + ' — the Knight of Lodis (USA) ROM is exactly 8 MiB (8,388,608 bytes).';
      withFocus(function () { render(); });
      return;
    }
    state.romBusy = true;
    state.romError = '';
    withFocus(function () { render(); });
    try {
      var res = await fetch('/api/rom/upload', { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: file });
      var data = null;
      try { data = await res.json(); } catch (e) { data = null; }
      if (!data || typeof data !== 'object') throw new Error('Unexpected response from the studio server (HTTP ' + res.status + ').');
      if (!data.ok) state.romError = data.error || 'The studio could not load that ROM.';
      else applyRomLoaded('', data);
    } catch (e) {
      state.romError = friendlyError(e);
    } finally {
      state.romBusy = false;
      withFocus(function () { render(); });
    }
  }

  async function loadCandidates() {
    try {
      var a = await fetchJson('/api/rom/auto');
      if (a && Array.isArray(a.candidates)) state.romCandidates = a.candidates;
    } catch (e) { /* keep what we have */ }
    if (state.view === 'rom') withFocus(function () { render(); });
  }

  function romLoadFromInput() {
    var v = String(state.ui.romPath || '').trim();
    if (!v) {
      state.romError = 'Enter the path to your ROM file first.';
      withFocus(function () { render(); });
      var inp = document.getElementById('rom-path');
      if (inp) inp.focus();
      return;
    }
    loadRom(v);
  }

  // =====================================================================================
  // 7. Shared editor fragments
  // =====================================================================================

  function missingEditorHtml(kind, id) {
    return '<div class="card block"><div class="alert error"><strong>This record is missing from the model.</strong> ' +
      (kind === 'class' ? 'Class' : 'Item') + ' ' + esc(String(id)) + ' has no record in the loaded model, so it can’t be edited here. Open a project or the ROM again.</div></div>';
  }

  function nameFieldHtml(kind, value, placeholder) {
    var name = value == null ? '' : String(value);
    var p = nameProblemFor(kind, selectedId(kind), name);
    var pre = kind === 'class' ? 'c' : 'i';
    var id = 'f_' + kind + '_name';
    return '<div class="field">' +
      '<div class="field-top"><label for="' + id + '">Name</label>' +
      '<span class="counter' + (p ? ' bad' : (name ? ' ok' : '')) + '" id="' + pre + '-name-count">' + name.length + '/' + NAME_MAX_CHARS + '</span></div>' +
      '<input class="input' + (p ? ' invalid' : '') + '" type="text" id="' + id + '" data-edit="' + kind + '" data-path="name" maxlength="' + NAME_MAX_CHARS + '" value="' + esc(name) + '" placeholder="' + esc(placeholder) + '" autocomplete="off" spellcheck="false">' +
      '<div class="field-msg" id="' + pre + '-name-msg"' + (p ? '' : ' hidden') + '>' + esc(p || '') + '</div>' +
      '<div class="field-help">Max ' + NAME_MAX_CHARS + ' characters. Allowed: A–Z, a–z, 0–9, space, <code>\'</code> and <code>-</code>. Shown in lists and description boxes.</div>' +
      '</div>';
  }

  function helpMetaHtml(kind, text) {
    var a = helpAnalysisFor(kind, selectedId(kind), text);
    var h = '<div class="line-summary">';
    if (!a.lineCount) {
      h += '<strong>No description</strong><span class="sep">·</span>0 lines<span class="sep">·</span>0 pages';
    } else {
      h += '<strong>' + a.lineCount + ' line' + (a.lineCount === 1 ? '' : 's') + '</strong><span class="sep">·</span><strong>' + a.pages + ' page' + (a.pages === 1 ? '' : 's') + '</strong><span class="sep">·</span>' + HELP_PAGE_LINES + ' lines per page';
    }
    h += '</div>';
    if (a.lineCount) {
      h += '<div class="line-chips">' + a.lines.map(function (l) {
        var tip = l.empty
          ? ('Line ' + l.no + ' — empty; remove the blank line or add text')
          : ('Line ' + l.no + ' — ' + l.len + ' of ' + HELP_MAX_CHARS + ' characters' + (l.bad.length ? ' — unsupported: ' + l.bad.map(visibleChar).join(' ') : ''));
        return '<span class="line-chip ' + (l.ok ? 'good' : 'bad') + '" title="' + esc(tip) + '">' +
          '<span class="lc-no">' + l.no + '</span>' + (l.text ? esc(l.text) : '<span class="lc-empty">(empty)</span>') + '<span class="lc-n">' + l.len + '/' + HELP_MAX_CHARS + '</span></span>';
      }).join('') + '</div>';
    }
    var probs = [];
    if (a.emptyText) probs.push('Description is empty — the game shows a blank description box. Write at least one line.');
    a.overlong.forEach(function (l) {
      probs.push('Line ' + l.no + ' is ' + l.len + ' characters — the game fits ' + HELP_MAX_CHARS + ' per line. Shorten it or split it onto the next line.');
    });
    a.emptyLines.forEach(function (l) {
      probs.push('Line ' + l.no + ' is empty — remove the blank line or add text.');
    });
    a.badLines.forEach(function (l) {
      probs.push('Line ' + l.no + ' has characters the help font can’t store: ' + l.bad.map(function (ch) { return '<span class="mono">' + esc(visibleChar(ch)) + '</span>'; }).join(' ') + ". Allowed: A–Z, a–z, 0–9, space and <span class=\"mono\">. , : ' ( ) + - ~ ! ? &amp; = &quot; …</span>");
    });
    if (probs.length) h += probs.map(function (p) { return '<div class="line-problem">' + p + '</div>'; }).join('');
    return h;
  }

  function helpCounterText(kind, text) {
    var a = helpAnalysisFor(kind, selectedId(kind), text);
    return a.lineCount + ' line' + (a.lineCount === 1 ? '' : 's') + ' · ' + a.pages + ' page' + (a.pages === 1 ? '' : 's');
  }

  function helpFieldHtml(kind, text, locked, cls) {
    var pre = kind === 'class' ? 'c' : 'i';
    var id = 'f_' + kind + '_help';
    var a = helpAnalysisFor(kind, selectedId(kind), text);
    var counter = helpCounterText(kind, text);
    var body;
    if (locked) {
      body = '<div class="alert warn" style="margin-bottom:2px">This description uses codes the studio can’t decode, so it is shown read-only. Building keeps the original text.</div>' +
        '<textarea class="input help-input mono" id="' + id + '" rows="5" readonly spellcheck="false">' + esc(text) + '</textarea>' +
        '<div class="line-meta" id="' + pre + '-help-meta"><div class="line-summary">Read-only — the original text is kept when building.</div></div>';
    } else {
      body = '<textarea class="input help-input mono" id="' + id + '" data-edit="' + kind + '" data-path="help" rows="5" spellcheck="false" placeholder="In-game description shown in menus and shops. One line per row…">' + esc(text) + '</textarea>' +
        '<div class="line-meta" id="' + pre + '-help-meta">' + helpMetaHtml(kind, text) + '</div>';
    }
    return '<div class="field' + (cls ? ' ' + cls : '') + '">' +
      '<div class="field-top"><label for="' + id + '">In-game description</label><span class="counter' + (a.badCount ? ' bad' : '') + '" id="' + pre + '-help-counter">' + counter + '</span></div>' +
      body +
      '<div class="field-help">An in-game description page holds <strong>' + HELP_PAGE_LINES + ' lines</strong>; each line holds up to <strong>' + HELP_MAX_CHARS + '</strong> characters. Blank lines between text are not allowed. Allowed: A–Z, a–z, 0–9, space and <code>. , : \' ( ) + - ~ ! ? &amp; = &quot; …</code> The game\'s in-shop description box shows only the first two lines; Recomp\'s second-screen card shows the full description.</div>' +
      '</div>';
  }

  /** Numeric / hex input. opts: name (for messages), min, max, hex, help, tip, bare, labelHtml. */
  function numFieldHtml(kind, path, labelHtml, value, opts) {
    opts = opts || {};
    var id = 'f_' + kind + '_' + String(path).replace(/\./g, '-');
    var min = opts.min == null ? 0 : opts.min;
    var max = opts.max == null ? 255 : opts.max;
    var hex = !!opts.hex;
    var name = opts.name || 'This value';
    var v = hex ? formatHex(value) : String(numOr(value, 0));
    var input = '<input class="input' + (hex ? ' mono' : '') + '" type="' + (hex ? 'text' : 'number') + '"' +
      (hex ? ' inputmode="text"' : ' inputmode="numeric" step="1" min="' + min + '" max="' + max + '"') +
      ' id="' + id + '" data-edit="' + kind + '" data-path="' + esc(path) + '" data-min="' + min + '" data-max="' + max + '"' +
      (hex ? ' data-hex="1"' : '') + ' data-label="' + esc(name) + '" value="' + esc(v) + '"' +
      (opts.bare ? ' aria-label="' + esc(name) + '"' : '') + ' autocomplete="off" spellcheck="false">';
    var msg = '<div class="field-msg" data-msg hidden></div>';
    if (opts.bare) {
      return '<div class="mini-field">' + input + msg + '</div>';
    }
    var label = opts.tip ? '<label for="' + id + '" title="' + esc(opts.tip) + '">' + labelHtml + '</label>' : '<label for="' + id + '">' + labelHtml + '</label>';
    return '<div class="field">' +
      '<div class="field-top">' + label + (opts.counter || '') + '</div>' +
      input + msg +
      (opts.help ? '<div class="field-help">' + opts.help + '</div>' : '') +
      '</div>';
  }

  /** Select bound to a model path (kind+path) or to a UI bind (bind). */
  function selectFieldHtml(o) {
    var id = o.id || ('f_' + o.kind + '_' + String(o.path).replace(/\./g, '-'));
    var attrs = o.kind ? ' data-edit="' + esc(o.kind) + '" data-path="' + esc(o.path) + '"' : ' data-bind="' + esc(o.bind || '') + '"';
    var options = o.options.map(function (op) {
      return '<option value="' + esc(String(op.value)) + '"' + (String(op.value) === String(o.value) ? ' selected' : '') + '>' + esc(op.label) + '</option>';
    }).join('');
    var label = o.tip ? '<label for="' + id + '" title="' + esc(o.tip) + '">' + o.labelHtml + '</label>' : '<label for="' + id + '">' + o.labelHtml + '</label>';
    return '<div class="field"' + (o.fieldStyle ? ' style="' + o.fieldStyle + '"' : '') + '>' +
      label +
      '<select class="select" id="' + id + '"' + attrs + (o.attrs || '') + '>' + options + '</select>' +
      (o.help ? '<div class="field-help">' + o.help + '</div>' : '') +
      '</div>';
  }

  // =====================================================================================
  // 8. Classes view
  // =====================================================================================

  function filteredClassIds() {
    var q = String(state.search.classes || '').trim().toLowerCase();
    var out = [];
    for (var id = 0; id <= CLASS_MAX; id++) {
      var rec = classRec(id);
      var empty = isNewClassSlot(id) && !(rec && rec.new === true);
      // Basic view: player classes + the 4 free slots; a hidden class stays in
      // the list while it holds a new class or has been edited, so work is
      // never lost by turning Advanced off.
      var visible = state.advanced || isPlayerClassId(id) || (rec && (rec.new === true || isClassEdited(id, rec)));
      if (!visible) continue;
      var base = empty ? 'empty slot' : classDisplayName(id, rec);
      if (!q) { out.push(id); continue; }
      var hay = (base + ' ' + id + ' ' + (rec && rec.name ? String(rec.name) : '') + (isNewClassSlot(id) ? ' new' : '')).toLowerCase();
      if (hay.indexOf(q) !== -1) out.push(id);
    }
    return out;
  }

  function classListMeta(ids) {
    var q = String(state.search.classes || '').trim();
    var total = CLASS_MAX + 1;
    if (q) return ids.length + ' of ' + total + ' slots';
    if (state.advanced) return 'All ' + total + ' slots';
    return 'Player classes · ' + ids.length + '/' + total + ' slots';
  }

  function classEmptyStateHtml(ids) {
    var q = String(state.search.classes || '').trim();
    var msg = 'No class matches <strong>' + esc(q) + '</strong>.';
    if (!state.advanced) msg += ' <button type="button" class="btn tiny" data-action="toggle-adv">Show all 85 slots</button>';
    return '<div class="empty-state">' + msg + '</div>';
  }

  function slotBadgesHtml(kind, id, rec) {
    var slots = kind === 'class' ? NEW_CLASS_SLOTS : NEW_ITEM_SLOTS;
    var isEmpty = slots.indexOf(Number(id)) !== -1 && !(rec && rec.new === true);
    var out = [];
    if (rec && rec.new === true && slots.indexOf(Number(id)) !== -1) {
      out.push('<span class="badge new" title="New ' + (kind === 'class' ? 'class' : 'item') + ' created in this slot">NEW</span>');
    }
    if (isEmpty) out.push('<span class="badge empty" title="Unused vanilla slot — create new content here">empty</span>');
    if (!isEmpty && !(rec && rec.new === true)) {
      var edited = kind === 'class' ? isClassEdited(id, rec) : isItemEdited(id, rec);
      if (edited) out.push('<span class="badge edited" title="Differs from the vanilla data">edited</span>');
    }
    if (rec && rec.help_editable === false) out.push('<span class="badge strip" title="Description can’t be decoded, so it is read-only">description locked</span>');
    return out.join('');
  }

  function classRowHtml(id) {
    var rec = classRec(id);
    var empty = isNewClassSlot(id) && !(rec && rec.new === true);
    var name = classDisplayName(id, rec);
    var sel = state.sel.class === id;
    var fv = empty ? null : femaleVariantOf(id);
    var fvBadge = fv != null
      ? '<span class="badge variant" title="Female variant of class ' + fv + ' — ' + esc(classDisplayName(fv, classRec(fv))) + '">♀ variant of ' + fv + '</span>'
      : '';
    return '<button type="button" class="slot-item' + (empty ? ' empty' : '') + (sel ? ' selected' : '') + '" data-action="select-class" data-slot="' + id + '" data-fk="slot-c-' + id + '" title="' + esc('Class ' + id + ' — ' + name + (fv != null ? ' (female variant of ' + fv + ')' : '')) + '">' +
      '<span class="slot-id">' + id + '</span>' +
      chibiThumbHtml(id, name) +
      '<span class="slot-name">' + esc(name) + '</span>' +
      '<span class="slot-badges">' + fvBadge + slotBadgesHtml('class', id, rec) + '</span>' +
      '</button>';
  }

  function chibiThumbHtml(id, name) {
    var src = classChibiSource(id);
    if (!src) return '';
    return '<span class="slot-thumb chibi-thumb"><img src="/api/class-sprite/' + src.source + '.png" width="12" height="24" alt="" loading="lazy" title="' + esc('Class-change grid sprite — class ' + src.source + ' ' + classDisplayName(src.source, classRec(src.source)) + (src.reused ? ' (this class’s cell reuses it)' : '')) + '"></span>';
  }

  function classSidebarHtml() {
    var ids = filteredClassIds();
    var total = CLASS_MAX + 1;
    var q = String(state.search.classes || '').trim();
    var cnt = classListMeta(ids);
    var list = ids.length
      ? ids.map(classRowHtml).join('')
      : classEmptyStateHtml(ids);
    return '<aside class="card sidebar">' +
      '<div class="sidebar-head">' +
      '<input type="search" class="search" id="class-search" data-search="classes" data-fk="class-search" placeholder="Search classes by name or id…" value="' + esc(state.search.classes) + '" autocomplete="off" spellcheck="false" aria-label="Search classes">' +
      '<div class="sidebar-meta"><span id="class-count">' + esc(cnt) + '</span><span class="hint">Enter picks first</span></div>' +
      '<label class="adv-row" title="Show all 85 class slots (monsters, enemies, special classes) and the low-level options: class tree, race, flags, hidden requirement bytes, bytes x55/x56">' +
      '<input type="checkbox" id="adv-toggle" data-adv="1"' + (state.advanced ? ' checked' : '') + '>' +
      '<span class="adv-text">Advanced <span class="hint">all 85 slots · low-level options</span></span>' +
      '</label>' +
      '</div>' +
      '<div class="slot-list" id="class-list" aria-label="Class slots">' + list + '</div>' +
      '</aside>';
  }

  function renderClassList() {
    var list = document.getElementById('class-list');
    if (!list) return;
    var ids = filteredClassIds();
    var q = String(state.search.classes || '').trim();
    list.innerHTML = ids.length
      ? ids.map(classRowHtml).join('')
      : classEmptyStateHtml(ids);
    var count = document.getElementById('class-count');
    if (count) count.textContent = classListMeta(ids);
  }

  function artOptions(current) {
    // 0 = no sprite; 1..63 have sprite sheets in the vanilla ROM; 64..84 have
    // no artwork (the build rejects them as art_class — marked in the label).
    var out = [{ value: 0, label: '0 — None (no sprite)' }];
    for (var i = 1; i <= CLASS_MAX; i++) {
      var r = classRec(i);
      out.push({ value: i, label: i + ' — ' + (r && hasName(r.name) ? String(r.name) : 'class ' + i) + (i >= 64 ? ' (no artwork)' : '') + variantOptionSuffix(i) });
    }
    if (!out.some(function (o) { return o.value === current; })) out.unshift({ value: current, label: current + ' — (not set)' });
    return out;
  }

  function templateClassOptions(cur) {
    var ids = templateClassIds();
    var list = ids.indexOf(cur) !== -1 ? ids.slice() : [cur].concat(ids);
    return list.map(function (t) {
      var r = classRec(t);
      return { value: t, label: '#' + t + ' — ' + (r && hasName(r.name) ? String(r.name) : 'class ' + t) + variantOptionSuffix(t) };
    });
  }

  function classResetTitle(rec, id) {
    if (!rec) return 'No record to reset.';
    if (isNewClassSlot(id)) return 'Delete this new class and return the slot to its unused state.';
    if (!state.vanilla || !vanillaClass(id)) return 'Vanilla snapshot unavailable — open your ROM to enable Reset.';
    if (!isClassEdited(id, rec)) return 'No changes to reset.';
    return 'Restore this class to the vanilla data.';
  }

  function emptyClassEditorHtml(id) {
    var ids = templateClassIds();
    var cur = Number(state.ui.templateClass);
    if (!ids || ids.indexOf(cur) === -1) cur = (ids && ids[0]) || 1;
    state.ui.templateClass = cur;
    return '<div class="card block editor-head"><div class="editor-head-main">' +
      '<div class="eyebrow"><span class="mono">CLASS ' + id + '</span><span class="badge empty">empty slot</span></div>' +
      '<h2>Empty slot</h2>' +
      '<div class="editor-sub">Slot ' + id + ' is unused in the vanilla game — this is where a new class can live.</div>' +
      '</div></div>' +
      '<div class="card block"><div class="block-title">Create a new class in slot ' + id + '</div>' +
      '<div class="grid-2">' +
      selectFieldHtml({
        bind: 'template-class', id: 'c-template', labelHtml: 'Template class', value: cur,
        options: templateClassOptions(cur),
        help: 'The new class clones this class’s requirements, growth, combat stats and keeps its sprite as the default appearance (art class).'
      }) +
      '<div class="field"><span class="field-label">Create</span>' +
      '<button type="button" class="btn primary" data-action="create-class" data-slot="' + id + '">+ Create class</button>' +
      '<div class="field-help">Clones the template into slot ' + id + ' and fills in defaults you can edit straight away.</div></div>' +
      '</div>' +
      '<div class="divider"></div>' +
      '<div class="notice">A new class gets a free <strong>name slot</strong> and an <strong>in-game description slot</strong> when the patch is built (assigned in slot order: new classes first, then new items). Identical descriptions <strong>share one slot</strong>. The 26 stock spare description slots fill first; if every one is used the build stops and says which entry needs one. Until then they show as <em>assigned at build</em>. On build the class is also added to the class-change grid (14 → 14 + N cells; up to 18 — the game shows 4 columns × 2 rows at a time and scrolls sideways).</div>' +
      '</div>';
  }

  function classHeadHtml(id, rec) {
    var isNew = isNewClass(id, rec);
    var name = classDisplayName(id, rec);
    var v = vanillaClass(id);
    var edited = !isNew && isClassEdited(id, rec);
    var fv = isNew ? null : femaleVariantOf(id);
    var fvChildren = isNew ? [] : femaleVariantIdsOf(id);
    var variantNote = classTreeNote(id, rec, fv, fvChildren);
    var actions = '';
    if (isNew) {
      actions = '<button type="button" class="btn small danger" data-action="delete-class" data-slot="' + id + '" title="Delete this new class and return the slot to its unused state">Delete new class</button>';
    } else {
      var canReset = !!(v && edited);
      var title = !v ? 'Vanilla snapshot unavailable — open your ROM to enable Reset.' : (!edited ? 'No changes to reset.' : 'Restore this class to the vanilla data.');
      actions = '<button type="button" class="btn small" data-action="reset-class" data-slot="' + id + '"' + (canReset ? '' : ' disabled') + ' title="' + esc(title) + '">Reset to vanilla</button>';
    }
    var sub = isNew
      ? 'Name &amp; description slot assigned at build · template <span class="mono">#' + esc(String(rec.template == null ? '?' : rec.template)) + '</span>'
      : 'Description slot <span class="mono">' + esc(String(rec.help_id == null ? '—' : rec.help_id)) + '</span>' + (variantNote ? ' · <span class="vnote" id="c-variant-note">' + variantNote + '</span>' : '');
    var variantBadge = fv != null
      ? '<span class="badge variant" id="c-variant-badge" title="' + esc('Female variant of class ' + fv + ' — ' + classDisplayName(fv, classRec(fv)) + '; the class-change grid pairs them in the same column.') + '">female variant</span>'
      : '';
    var childrenBadge = fvChildren.length
      ? '<span class="badge variant" id="c-variant-badge" title="' + esc('Female variant: ' + fvChildren.map(function (c) { return 'class ' + c + ' — ' + classDisplayName(c, classRec(c)); }).join(', ') + '; the class-change grid pairs them in the same column.') + '">has female variant</span>'
      : '';
    return '<div class="card block editor-head">' +
      '<div class="editor-head-main">' +
      '<div class="eyebrow"><span class="mono">CLASS ' + id + '</span>' +
      (isNew ? '<span class="badge new">NEW</span>' : '<span class="badge info">vanilla</span>') +
      '<span id="c-edited-badge" class="badge edited"' + (edited ? '' : ' hidden') + '>edited</span>' +
      variantBadge + childrenBadge +
      (rec.name_is_strip ? '<span class="badge strip" title="The vanilla name comes from a bitmap strip; a changed name is written as text instead.">strip name</span>' : '') +
      '</div>' +
      '<h2 id="c-head-title">' + esc(name) + '</h2>' +
      '<div class="editor-sub" id="c-head-sub">' + sub + '</div>' +
      '</div>' +
      '<div class="editor-actions">' + actions + '</div>' +
      '</div>';
  }

  function classEditorHtml(id) {
    id = Number(id);
    var rec = classRec(id);
    if (!rec) {
      var emptySlot = isNewClassSlot(id) && !rec;
      if (emptySlot) return emptyClassEditorHtml(id);
      return missingEditorHtml('class', id);
    }
    if (isNewClassSlot(id) && !(rec.new === true)) return emptyClassEditorHtml(id);
    var req = rec.req || {};
    var growth = rec.growth || {};
    var combat = rec.combat || {};
    var art = numOr(rec.art_class, 1);
    var tree = numOr(rec.tree, 1);
    var race = numOr(rec.race, 1);
    var flags = numOr(rec.flags, 7);
    var helpText = typeof rec.help === 'string' ? rec.help : '';
    var helpLocked = rec.help_editable === false;
    var fv = femaleVariantOf(id);
    var fvChildren = femaleVariantIdsOf(id);
    var variantNote = classTreeNote(id, rec, fv, fvChildren);
    var variantHelp = '';
    if (fv != null) {
      if (classBaseByte(id) != null) {
        variantHelp = ' <strong>Female variant:</strong> this row is the female version of class ' + fv + ' — ' + esc(classDisplayName(fv, classRec(fv))) + '. Its vanilla record stores ' + fv + ' in +0x09 and has no stats of its own (the game reads the parent’s record); the build keeps +0x09 as it is.';
      } else {
        variantHelp = ' <strong>Female variant:</strong> this is the female-tree class paired with class ' + fv + ' — ' + esc(classDisplayName(fv, classRec(fv))) + ' in the class-change grid (own stats, +0x09 = 0). Keep the tree at 2 (female) to stay the female version.';
      }
    } else if (fvChildren.length) {
      variantHelp = ' <strong>Female variant:</strong> class ' + fvChildren.map(function (c) { return c + ' — ' + esc(classDisplayName(c, classRec(c))); }).join(', ') + ' is the female version (the class-change grid pairs them in the same column).';
    }

    // ---- identity ----
    var identity = '<div class="card block">' +
      '<div class="block-title">Identity</div>' +
      '<div class="item-identity">' +
      classChibiHtml(id, rec) +
      '<div class="class-identity-fields">' +
      '<div class="grid-2">' +
      nameFieldHtml('class', rec.name, 'Class name') +
      selectFieldHtml({
        kind: 'class', path: 'art_class', labelHtml: 'Appearance <span class="unit">art class</span>', value: art,
        options: artOptions(art),
        tip: 'The class whose sprite and palette this class shows (art class).',
        help: 'Which class’s sprite and palette this class uses. 1–63 have sprite sheets in the vanilla ROM; 64–84 have no artwork (the build rejects them); 0 = no sprite. A new class defaults to its template’s.'
      }) +
      '</div>' +
      '</div>' +
      '</div>' +
      helpFieldHtml('class', helpText, helpLocked, 'mt') +
      (state.advanced ? '<div class="grid-3 mt">' +
      selectFieldHtml({
        kind: 'class', path: 'tree', labelHtml: 'Class tree', value: tree,
        options: numberedOptions(TREE_NAMES, tree, 'tree'),
        tip: 'Which class tree can change into this class: 1 male, 2 female, 3 both.',
        help: 'Which class tree can change into this class. The game checks the unit’s current tree against this: units of the other tree may see the class in the grid but the change is refused. 1 = male, 2 = female, 3 = both (either gender — no selectable vanilla class uses 3: only Lich 26 and Ghost 29 do, and neither is selectable; vanilla offers a class to both genders by pairing a male-tree row and a female-tree row, as 13 Swordmaster / 15 Valkyrie).' + variantHelp
      }) +
      selectFieldHtml({
        kind: 'class', path: 'race', labelHtml: 'Race / class kind <span class="unit">+0x0A</span>', value: race,
        options: numberedOptions(RACE_NAMES, race, 'kind'),
        tip: 'Race / class-kind byte at +0x0A. 1 = human.',
        help: '1 = human. The game’s class-kind value; kinds 5 and 6 are targeted by some talents. Keep the template’s value unless you know the rule you want.'
      }) +
      '<div class="field">' +
      '<div class="field-top"><label for="f_class_flags" title="16-bit flags at +0x18">Flags <span class="unit">u16 +0x18</span></label>' +
      '<span class="counter' + ((flags & 4) ? ' ok' : '') + '" id="c-flags-note" title="' + ((flags & 4) ? 'Bit 0x0004 is set: the class can be picked in class change' : 'Bit 0x0004 is clear: the class is not selectable in class change') + '">' + ((flags & 4) ? 'selectable ✓' : 'not selectable') + '</span></div>' +
      '<input class="input mono" type="text" id="f_class_flags" data-edit="class" data-path="flags" data-hex="1" data-min="0" data-max="65535" data-label="Flags" value="' + formatHex(flags) + '" autocomplete="off" spellcheck="false" placeholder="0x0007">' +
      '<div class="field-msg" data-msg hidden></div>' +
      '<div class="field-help">16-bit flags. Bit <code>0x0004</code> = selectable in class change; the usual value is <code>0x0007</code>.</div>' +
      '</div>' +
      '</div>' :
      '<div class="adv-note">Class tree, race and flags are advanced options. ' +
      '<button type="button" class="btn tiny" data-action="toggle-adv">Show advanced options</button>' +
      '<div class="field-help">' + (variantNote ? '<strong>' + variantNote + '</strong>. ' : '') + 'The class tree is <strong>' + esc(TREE_NAMES[tree] || String(tree)) + '</strong> and the flags are <code>' + esc(formatHex(flags)) + '</code>' + ((flags & 4) ? ' (selectable in class change ✓)' : ' (not selectable in class change)') + '.</div></div>') +
      '</div>';

    // ---- growth ----
    var growRows = [['hp', 'HP', 0x42, 0x43], ['mp', 'MP', 0x44, 0x45], ['str', 'STR', 0x46, 0x47], ['int', 'INT', 0x48, 0x49], ['agi', 'AGI', 0x4A, 0x4B]];
    var growthTable = '<table class="data-table growth-table"><thead><tr><th scope="col">Stat</th><th scope="col">Base</th><th scope="col">Growth / level</th></tr></thead><tbody>' +
      growRows.map(function (row) {
        var key = row[0], label = row[1], offBase = row[2], offGrow = row[3];
        var p = Array.isArray(growth[key]) ? growth[key] : [];
        return '<tr><th scope="row">' + label + ' <span class="mono">+0x' + offBase.toString(16).toUpperCase() + '/+0x' + offGrow.toString(16).toUpperCase() + '</span></th>' +
          '<td>' + numFieldHtml('class', 'growth.' + key + '.0', 'Base', p[0], { min: 0, max: 255, name: label + ' base', bare: true, tip: label + ' at level 1 (+0x' + offBase.toString(16).toUpperCase() + ')' }) + '</td>' +
          '<td>' + numFieldHtml('class', 'growth.' + key + '.1', 'Growth', p[1], { min: 0, max: 255, name: label + ' growth', bare: true, tip: label + ' gained per level (+0x' + offGrow.toString(16).toUpperCase() + ')' }) + '</td></tr>';
      }).join('') + '</tbody></table>';
    var growthCard = '<div class="card block">' +
      '<div class="block-title">Growth</div>' +
      growthTable +
      '<div class="field-help" style="margin-top:10px">Base = the stat at level 1; growth = the amount gained per level up. The game caps stats at 999. HP base is the big one (level-1 HP), the others are 0–255.</div>' +
      '</div>';

    // ---- requirements ----
    var reqFields = [
      ['hp', 'HP', 0x1E, 0, 65535, 'Health points a unit needs before this class can be chosen (16-bit, +0x1E).'],
      ['mp', 'MP', 0x20, 0, 255, 'Magic points required for the class change (+0x20).'],
      ['str', 'STR', 0x21, 0, 255, 'Strength required for the class change (+0x21).'],
      ['int', 'INT', 0x22, 0, 255, 'Intelligence required for the class change (+0x22).'],
      ['agi', 'AGI', 0x23, 0, 255, 'Agility required for the class change (+0x23).'],
      ['extra_a', 'Extra A', 0x24, 0, 255, 'Additional requirement byte at +0x24 (extra_a). Keep the template’s value unless you know the rule you want.'],
      ['extra_b', 'Extra B', 0x25, 0, 255, 'Additional requirement byte at +0x25 (extra_b). Keep the template’s value unless you know the rule you want.'],
      ['pre_a', 'Pre A', 0x1C, 0, 255, 'Requirement byte at +0x1C (pre_a). Keep the template’s value unless you know the rule you want.'],
      ['pre_b', 'Pre B', 0x1D, 0, 255, 'Requirement byte at +0x1D (pre_b). Keep the template’s value unless you know the rule you want.']
    ];
    var basicReqKeys = ['hp', 'mp', 'str', 'int', 'agi'];
    var advReqFields = reqFields.filter(function (f) { return basicReqKeys.indexOf(f[0]) === -1; });
    var basicReqFields = reqFields.filter(function (f) { return basicReqKeys.indexOf(f[0]) !== -1; });
    var reqFieldHtml = function (f) {
      var key = f[0], label = f[1], off = f[2], min = f[3], max = f[4], tip = f[5];
      return numFieldHtml('class', 'req.' + key, label + ' <span class="unit">+0x' + off.toString(16).toUpperCase() + (max === 65535 ? ' u16' : '') + '</span>', req[key], {
        min: min, max: max, name: label + ' requirement', tip: tip, help: tip
      });
    };
    var reqCard = '<div class="card block">' +
      '<div class="block-title">Requirements</div>' +
      '<div class="req-grid">' + basicReqFields.map(reqFieldHtml).join('') + '</div>' +
      (state.advanced
        ? '<div class="subhead">Hidden rule bytes</div><div class="req-grid">' + advReqFields.map(reqFieldHtml).join('') + '</div>'
        : '') +
      '<div class="field-help" style="margin-top:10px">These are the stat thresholds a unit must meet before the game lets it change into this class (the game’s own class-change rule).' +
      (state.advanced
        ? ' Keep <code>extra_a</code>, <code>extra_b</code>, <code>pre_a</code> and <code>pre_b</code> as the template has them unless you know what the extra rule requires.'
        : ' The extra rule bytes (emblems, alignment, kill counts) are kept from the template; turn on <strong>Advanced</strong> to see and edit them.') +
      '</div>' +
      '</div>';

    // ---- combat ----
    var combatFields = [
      ['dmg_taken', 'Damage taken', 0x4C, 'Physical damage taken in percent (+0x4C). 100 = normal; lower means the class takes less damage.'],
      ['innate', 'Innate', 0x53, 'Innate combat byte at +0x53. Keep the template’s value unless you know what it changes.'],
      ['weapon_power', 'Weapon power', 0x54, 'Weapon power byte at +0x54. New classes usually keep the template’s value.']
    ];
    var resistFields = ELEMENTS.map(function (el, i) {
      return numFieldHtml('class', 'combat.resist.' + i, el + ' <span class="unit">+0x' + (0x4D + i).toString(16).toUpperCase() + '</span>', combat.resist ? combat.resist[i] : 100, {
        min: 0, max: 255, name: el + ' resist', tip: el + ' resist % at +0x' + (0x4D + i).toString(16).toUpperCase() + ': 100 = normal; higher resists more elemental magic, lower is weak.'
      });
    }).join('');
    var combatCard = '<div class="card block">' +
      '<div class="block-title">Combat</div>' +
      '<div class="grid-3">' + combatFields.map(function (f) {
        var key = f[0], label = f[1], off = f[2], tip = f[3];
        return numFieldHtml('class', 'combat.' + key, label + ' <span class="unit">+0x' + off.toString(16).toUpperCase() + '</span>', combat[key], {
          min: 0, max: 255, name: label, tip: tip, help: tip
        });
      }).join('') + '</div>' +
      '<div class="subhead">Elemental resistances (%)</div>' +
      '<div class="grid-6">' + resistFields + '</div>' +
      (state.advanced ? '<div class="grid-3 mt">' +
      numFieldHtml('class', 'combat.x55', 'Byte x55 <span class="unit">+0x55</span>', combat.x55, {
        min: 0, max: 255, name: 'Byte x55', tip: 'Combat byte at +0x55 (x55). Usually equals weapon power; keep the template’s value.',
        help: 'Combat byte at +0x55 (x55). Usually equals weapon power; keep the template’s value.'
      }) +
      numFieldHtml('class', 'combat.x56', 'Byte x56 <span class="unit">+0x56</span>', combat.x56, {
        min: 0, max: 255, name: 'Byte x56', tip: 'Combat byte at +0x56 (x56). Vanilla uses 0 here; keep the template’s value.',
        help: 'Combat byte at +0x56 (x56). Vanilla uses 0 here; keep the template’s value.'
      }) +
      '</div>' : '') +
      '<div class="field-help" style="margin-top:10px">Resistances are percent damage modifiers: 100 = normal, higher resists more elemental magic (the game averages the six for magic defence).</div>' +
      '</div>';

    return classHeadHtml(id, rec) + identity + growthCard + reqCard + combatCard;
  }

  function renderClassesView() {
    var el = document.getElementById('view-classes');
    if (!el) return;
    if (!state.model) { el.innerHTML = ''; return; }
    ensureSelection();
    var warn = state.rom ? '' : '<div class="notice warn" style="margin-bottom:14px">No ROM loaded yet — builds and item icons need the Knight of Lodis (USA) ROM. Open the <strong>ROM</strong> tab to load it. You can keep editing; your changes stay in the model.</div>';
    el.innerHTML = warn + '<div class="workspace">' + classSidebarHtml() + '<div class="editor" id="class-editor">' + classEditorHtml(state.sel.class) + '</div></div>';
  }

  // ---- class in-place UI updates -----------------------------------------------------

  function updateSlotRow(kind, id) {
    var btn = document.querySelector('[data-fk="slot-' + (kind === 'class' ? 'c' : 'i') + '-' + Number(id) + '"]');
    if (!btn) return;
    var rec = kind === 'class' ? classRec(id) : itemRec(id);
    var nm = btn.querySelector('.slot-name');
    if (nm) nm.textContent = kind === 'class' ? classDisplayName(id, rec) : itemDisplayName(id, rec);
    var bd = btn.querySelector('.slot-badges');
    if (bd) bd.innerHTML = slotBadgesHtml(kind, id, rec);
    var slots = kind === 'class' ? NEW_CLASS_SLOTS : NEW_ITEM_SLOTS;
    var empty = slots.indexOf(Number(id)) !== -1 && !(rec && rec.new === true);
    btn.classList.toggle('empty', empty);
  }

  function refreshClassMeta(id) {
    id = Number(id);
    var rec = classRec(id);
    if (!rec) return;
    updateSlotRow('class', id);
    var title = document.getElementById('c-head-title');
    if (title) title.textContent = classDisplayName(id, rec);
    var eb = document.getElementById('c-edited-badge');
    if (eb) eb.hidden = !(vanillaClass(id) && isClassEdited(id, rec) && rec.new !== true);
    var scope = document.getElementById('view-classes');
    var rb = scope ? scope.querySelector('[data-action="reset-class"]') : null;
    if (rb) {
      var can = !!(state.vanilla && vanillaClass(id) && isClassEdited(id, rec));
      rb.disabled = !can;
      rb.title = can ? 'Restore this class to the vanilla data.' : (!state.vanilla ? 'Vanilla snapshot unavailable — open your ROM to enable Reset.' : 'No changes to reset.');
    }
    renderHeader();
  }

  function updateNameUi(kind, value) {
    var pre = kind === 'class' ? 'c' : 'i';
    var p = nameProblemFor(kind, selectedId(kind), value);
    var input = document.getElementById('f_' + kind + '_name');
    if (input) {
      input.classList.toggle('invalid', !!p);
      if (p) input.setAttribute('aria-invalid', 'true'); else input.removeAttribute('aria-invalid');
    }
    var msg = document.getElementById(pre + '-name-msg');
    if (msg) { msg.textContent = p || ''; msg.hidden = !p; }
    var cnt = document.getElementById(pre + '-name-count');
    if (cnt) {
      cnt.textContent = value.length + '/' + NAME_MAX_CHARS;
      cnt.classList.toggle('bad', !!p);
      cnt.classList.toggle('ok', !p && value.length > 0);
    }
  }

  function updateHelpUi(kind, value) {
    var pre = kind === 'class' ? 'c' : 'i';
    var a = helpAnalysisFor(kind, selectedId(kind), value);
    var meta = document.getElementById(pre + '-help-meta');
    if (meta) meta.innerHTML = helpMetaHtml(kind, value);
    var cnt = document.getElementById(pre + '-help-counter');
    if (cnt) {
      cnt.textContent = helpCounterText(kind, value);
      cnt.classList.toggle('bad', a.badCount > 0);
    }
  }

  function updateFlagsNote() {
    var note = document.getElementById('c-flags-note');
    if (!note) return;
    var rec = classRec(state.sel.class);
    var f = rec ? numOr(rec.flags, 0) : 0;
    var sel = (f & 4) !== 0;
    note.textContent = sel ? 'selectable ✓' : 'not selectable';
    note.classList.toggle('ok', sel);
    note.classList.toggle('bad', false);
    note.title = sel ? 'Bit 0x0004 is set: the class can be picked in class change' : 'Bit 0x0004 is clear: the class is not selectable in class change';
  }

  // =====================================================================================
  // 9. Items view
  // =====================================================================================

  function defaultItemIconId(id, rec) {
    // The game draws a ROM item's picture at the icon archive index equal to the
    // item id (and recomp caps that at 0xC7 = 199): item 197 IS icon 197.
    return Number(id);
  }

  function filteredItemIds() {
    var q = String(state.search.items || '').trim().toLowerCase();
    var out = [];
    for (var id = 0; id <= ITEM_MAX; id++) {
      if (!isItemSlotId(id)) continue;
      var rec = itemRec(id);
      var empty = isNewItemSlot(id) && !(rec && rec.new === true);
      var base = empty ? 'empty slot' : itemDisplayName(id, rec);
      if (!q) { out.push(id); continue; }
      var hay = (base + ' ' + id + ' ' + (rec && rec.name ? String(rec.name) : '') + (isNewItemSlot(id) ? ' new' : '')).toLowerCase();
      if (hay.indexOf(q) !== -1) out.push(id);
    }
    return out;
  }

  function itemRowHtml(id) {
    var rec = itemRec(id);
    var empty = isNewItemSlot(id) && !(rec && rec.new === true);
    var name = itemDisplayName(id, rec);
    var sel = state.sel.item === id;
    var thumb;
    if (empty) {
      thumb = '<span class="slot-thumb" aria-hidden="true"></span>';
    } else {
      var iconId = defaultItemIconId(id, rec);
      thumb = '<span class="slot-thumb" aria-hidden="true"><img src="/api/icon/' + encodeURIComponent(iconId) + '.png" alt="" loading="lazy" onerror="this.onerror=null;this.classList.add(\'missing\')"></span>';
    }
    return '<button type="button" class="slot-item' + (empty ? ' empty' : '') + (sel ? ' selected' : '') + '" data-action="select-item" data-slot="' + id + '" data-fk="slot-i-' + id + '" title="' + esc('Item ' + id + ' — ' + name) + '">' +
      '<span class="slot-id item-slot-id">' + id + '</span>' +
      thumb +
      '<span class="slot-name">' + esc(name) + '</span>' +
      '<span class="slot-badges">' + slotBadgesHtml('item', id, rec) + '</span>' +
      '</button>';
  }

  function itemSidebarHtml() {
    var ids = filteredItemIds();
    var total = itemSlotTotal();
    var q = String(state.search.items || '').trim();
    var cnt = q ? ids.length + ' of ' + total + ' slots' : 'All ' + total + ' slots';
    var list = ids.length
      ? ids.map(itemRowHtml).join('')
      : '<div class="empty-state">No item matches <strong>' + esc(q) + '</strong>.</div>';
    return '<aside class="card sidebar">' +
      '<div class="sidebar-head">' +
      '<input type="search" class="search" id="item-search" data-search="items" data-fk="item-search" placeholder="Search items by name or id…" value="' + esc(state.search.items) + '" autocomplete="off" spellcheck="false" aria-label="Search items">' +
      '<div class="sidebar-meta"><span id="item-count">' + esc(cnt) + '</span><span class="hint">Enter picks the first match</span></div>' +
      '</div>' +
      '<div class="slot-list" id="item-list" aria-label="Item slots">' + list + '</div>' +
      '</aside>';
  }

  function renderItemList() {
    var list = document.getElementById('item-list');
    if (!list) return;
    var ids = filteredItemIds();
    var q = String(state.search.items || '').trim();
    list.innerHTML = ids.length
      ? ids.map(itemRowHtml).join('')
      : '<div class="empty-state">No item matches <strong>' + esc(q) + '</strong>.</div>';
    var count = document.getElementById('item-count');
    if (count) count.textContent = q ? ids.length + ' of ' + itemSlotTotal() + ' slots' : 'All ' + itemSlotTotal() + ' slots';
  }

  function itemSubHtml(id, rec) {
    var price = numOr(rec.price, 0);
    var idsPart = (rec && rec.new === true)
      ? 'Name &amp; description slot assigned at build'
      : 'Description slot <span class="mono">' + esc(String(rec && rec.help_id != null ? rec.help_id : '—')) + '</span>';
    return idsPart + ' · price <span class="mono">' + esc(fmtNum(price)) + ' G</span>' + (rec && rec.name_is_strip ? ' · strip name' : '');
  }

  function templateItemOptions(cur) {
    var ids = templateItemIds();
    var list = ids.indexOf(cur) !== -1 ? ids.slice() : [cur].concat(ids);
    return list.map(function (t) {
      var r = itemRec(t);
      return { value: t, label: '#' + t + ' — ' + (r && hasName(r.name) ? String(r.name) : 'item ' + t) };
    });
  }

  function stockTierOf(id) {
    for (var i = 0; i < TIERS.length; i++) {
      if (stockOf(TIERS[i]).indexOf(Number(id)) !== -1) return TIERS[i];
    }
    return 'none';
  }

  function itemStockNoteHtml(id) {
    var tiers = TIERS.filter(function (t) { return stockOf(t).indexOf(Number(id)) !== -1; });
    if (!tiers.length) return '<span class="faint">Not sold in any shop stock.</span>';
    return 'Sold in ' + tiers.map(function (t) {
      return '<strong>tier ' + t + '</strong>' + (t === '0' ? ' (every shop)' : ' (shop level ' + t + '+)');
    }).join(' and ') + '.';
  }

  function itemResetTitle(rec, id) {
    if (!rec) return 'No record to reset.';
    if (isNewItemSlot(id)) return 'Delete this new item and return the slot to its unused state.';
    if (!state.vanilla || !vanillaItem(id)) return 'Vanilla snapshot unavailable — open your ROM to enable Reset.';
    if (!isItemEdited(id, rec)) return 'No changes to reset.';
    return 'Restore this item to the vanilla data.';
  }

  function emptyItemEditorHtml(id) {
    var ids = templateItemIds();
    var cur = Number(state.ui.templateItem);
    if (!ids || ids.indexOf(cur) === -1) cur = (ids && ids[0]) || 1;
    state.ui.templateItem = cur;
    return '<div class="card block editor-head"><div class="editor-head-main">' +
      '<div class="eyebrow"><span class="mono">ITEM ' + id + '</span><span class="badge empty">empty slot</span></div>' +
      '<h2>Empty slot</h2>' +
      '<div class="editor-sub">Slot ' + id + ' is unused in the vanilla game — this is where a new item can live.</div>' +
      '</div></div>' +
      '<div class="card block"><div class="block-title">Create a new item in slot ' + id + '</div>' +
      '<div class="grid-2">' +
      selectFieldHtml({
        bind: 'template-item', id: 'i-template', labelHtml: 'Template item', value: cur,
        options: templateItemOptions(cur),
        help: 'The new item clones this item’s kind, category and stats; you can edit everything afterwards.'
      }) +
      '<div class="field"><span class="field-label">Create</span>' +
      '<button type="button" class="btn primary" data-action="create-item" data-slot="' + id + '">+ Create item</button>' +
      '<div class="field-help">Clones the template into slot ' + id + ' with price, stats and description filled in.</div></div>' +
      '</div>' +
      '<div class="divider"></div>' +
      '<div class="notice">A new item gets a free <strong>name slot</strong> and an <strong>in-game description slot</strong> when the patch is built (assigned in slot order: new classes first, then new items). Its icon is the slot’s own picture — item 197 shows icon 197. Descriptions that are identical <strong>share one slot</strong> — give several items the exact same description to need only one. There are 26 stock spare description slots; if every one is used the build stops and says which entry needs one. The first nine new names use unused vanilla name IDs; any further names use extended IDs (489+) — the game’s own shop, menus, and description boxes show them normally, though Recomp’s optional second-screen item box leaves names blank for IDs 489+. To sell an item in shops, pick a stock tier on the item or add it in the <strong>Shop stock</strong> tab — tier 0 puts it in the first shop (Solea).</div>' +
      '</div>';
  }

  function itemHeadHtml(id, rec) {
    var isNew = isNewItem(id, rec);
    var name = itemDisplayName(id, rec);
    var v = vanillaItem(id);
    var edited = !isNew && isItemEdited(id, rec);
    var actions = '';
    if (isNew) {
      actions = '<button type="button" class="btn small danger" data-action="delete-item" data-slot="' + id + '" title="Delete this new item and return the slot to its unused state">Delete new item</button>';
    } else {
      var canReset = !!(v && edited);
      var title = !v ? 'Vanilla snapshot unavailable — open your ROM to enable Reset.' : (!edited ? 'No changes to reset.' : 'Restore this item to the vanilla data.');
      actions = '<button type="button" class="btn small" data-action="reset-item" data-slot="' + id + '"' + (canReset ? '' : ' disabled') + ' title="' + esc(title) + '">Reset to vanilla</button>';
    }
    return '<div class="card block editor-head">' +
      '<div class="editor-head-main">' +
      '<div class="eyebrow"><span class="mono">ITEM ' + id + '</span>' +
      (isNew ? '<span class="badge new">NEW</span>' : '<span class="badge info">vanilla</span>') +
      '<span id="i-edited-badge" class="badge edited"' + (edited ? '' : ' hidden') + '>edited</span>' +
      (rec.name_is_strip ? '<span class="badge strip" title="The vanilla name comes from a bitmap strip; a changed name is written as text instead.">strip name</span>' : '') +
      '</div>' +
      '<h2 id="i-head-title">' + esc(name) + '</h2>' +
      '<div class="editor-sub" id="i-head-sub">' + itemSubHtml(id, rec) + '</div>' +
      '</div>' +
      '<div class="editor-actions">' + actions + '</div>' +
      '</div>';
  }

  function itemEditorHtml(id) {
    id = Number(id);
    var rec = itemRec(id);
    if (!rec) {
      if (isNewItemSlot(id)) return emptyItemEditorHtml(id);
      return missingEditorHtml('item', id);
    }
    if (isNewItemSlot(id) && rec.new !== true) return emptyItemEditorHtml(id);
    var isNew = rec.new === true && isNewItemSlot(id);
    var helpText = typeof rec.help === 'string' ? rec.help : '';
    var helpLocked = rec.help_editable === false;
    var kind = numOr(rec.kind, 1);
    var category = numOr(rec.category, 1);
    var elem = six(rec.elem_res, 0);
    var iconId = defaultItemIconId(id, rec);
    var stockVal = stockTierOf(id);

    // ---- identity (icon + name/kind/category/help) ----
    var iconCaption = 'Icon <span class="mono">#' + iconId + '</span>';
    var identity = '<div class="card block">' +
      '<div class="block-title">Identity</div>' +
      '<div class="item-identity">' +
      '<div>' +
      '<div class="icon-preview"><img src="/api/icon/' + encodeURIComponent(iconId) + '.png" alt="Icon of ' + esc(itemDisplayName(id, rec)) + '" width="96" height="96" loading="lazy" onerror="this.onerror=null;this.classList.add(\'missing\');this.parentElement.classList.add(\'no-icon\')"><span class="icon-fallback">No icon<br>available</span></div>' +
      '<div class="icon-caption">' + iconCaption + '</div>' +
      '</div>' +
      '<div class="editor">' +
      nameFieldHtml('item', rec.name, 'Item name') +
      '<div class="grid-2">' +
      selectFieldHtml({
        kind: 'item', path: 'kind', labelHtml: 'Kind <span class="unit">+0x06</span>', value: kind,
        options: numberedOptions(ITEM_KINDS, kind, 'kind'),
        tip: 'Item kind (weapon / armour type) at +0x06.',
        help: 'The item kind: sword, katana, thrust, axe, hammer, fan, wand, spear, whip, bow, shield, armour, robe, helm, boots, accessory or consumable.'
      }) +
      selectFieldHtml({
        kind: 'item', path: 'category', labelHtml: 'Category <span class="unit">+0x08</span>', value: category,
        options: numberedOptions(ITEM_CATEGORIES, category, 'category'),
        tip: 'How the item is equipped (item_category at +0x08): 0 consumable, 1 one-handed weapon or shield, 2 two-handed weapon or bow, 3 body armour or robe, 4 helm, 5 accessory, 6 boots.',
        help: 'How a unit equips the item. 0 = consumable (not equipped); 1 = one-handed weapon or shield; 2 = two-handed weapon or bow; 3 = body armour or robe; 4 = helm; 5 = accessory; 6 = boots. (Vanilla shields are category 1; armours and robes 3.)'
      }) +
      '</div>' +
      helpFieldHtml('item', helpText, helpLocked, '') +
      '</div>' +
      '</div>' +
      '</div>';

    // ---- shop & stats ----
    var statsCard = '<div class="card block">' +
      '<div class="block-title">Shop &amp; stats</div>' +
      '<div class="grid-4">' +
      numFieldHtml('item', 'price', 'Price <span class="unit">+0x02 G</span>', rec.price, { min: 0, max: 65535, name: 'Price', tip: 'Shop price in Goth (16-bit, +0x02).', help: 'Price in Goth — what the shop charges and what selling gives back.' }) +
      numFieldHtml('item', 'weight', 'Weight <span class="unit">+0x0B</span>', rec.weight, { min: 0, max: 255, name: 'Weight', tip: 'Item weight at +0x0B.', help: 'Item weight (+0x0B).' }) +
      numFieldHtml('item', 'phys', 'Phys <span class="unit">+0x0C</span>', rec.phys, { min: 0, max: 255, name: 'Phys', tip: 'Weapon power, or physical defence for armour (+0x0C).', help: 'Weapon power, or physical defence for armour pieces (+0x0C).' }) +
      numFieldHtml('item', 'spell', 'Spell <span class="unit">+0x0D</span>', rec.spell, { min: 0, max: 255, name: 'Spell', tip: 'Spell power, or magic defence bonus (+0x0D).', help: 'Spell power, or the magic-defence bonus for armour (+0x0D).' }) +
      '</div>' +
      '<div class="grid-3 mt">' +
      numFieldHtml('item', 'str', 'STR bonus <span class="unit">+0x13</span>', rec.str, { min: 0, max: 255, name: 'STR bonus', tip: 'Strength bonus the item grants when equipped (+0x13).' }) +
      numFieldHtml('item', 'int', 'INT bonus <span class="unit">+0x14</span>', rec.int, { min: 0, max: 255, name: 'INT bonus', tip: 'Intelligence bonus the item grants when equipped (+0x14).' }) +
      numFieldHtml('item', 'agi', 'AGI bonus <span class="unit">+0x15</span>', rec.agi, { min: 0, max: 255, name: 'AGI bonus', tip: 'Agility bonus the item grants when equipped (+0x15).' }) +
      '</div>' +
      '<div class="grid-2 mt">' +
      numFieldHtml('item', 'def_pct', 'Defence % <span class="unit">+0x16 s8</span>', rec.def_pct, { min: -128, max: 127, name: 'Defence %', tip: 'Defence percentage modifier at +0x16 (signed): positive reduces damage taken, negative is a penalty.' }) +
      '<div class="field">' +
      '<label for="f_item_stock">Shop stock tier</label>' +
      '<select class="select" id="f_item_stock" data-edit="item" data-path="stock">' +
      '<option value="none"' + (stockVal === 'none' ? ' selected' : '') + '>Not sold in any shop</option>' +
      TIERS.map(function (t) {
        return '<option value="' + t + '"' + (stockVal === t ? ' selected' : '') + '>Tier ' + t + ' — ' + esc(TIER_TAG[t]) + '</option>';
      }).join('') +
      '</select>' +
      '<div class="field-help stock-note" id="i-stock-note">' + itemStockNoteHtml(id) + '</div>' +
      '<div class="field-help">Tier 0 = every shop (Solea); higher tiers appear as the shop level rises. Changing this moves the item to that tier — the game sells an item in one tier. The full lists are in the <strong>Shop stock</strong> tab.</div>' +
      '</div>' +
      '</div>' +
      '<div class="subhead">Elemental resistances</div>' +
      '<div class="grid-6">' + ELEMENTS.map(function (el, i) {
        return numFieldHtml('item', 'elem_res.' + i, el + ' <span class="unit">+0x' + (0x17 + i).toString(16).toUpperCase() + '</span>', elem[i], {
          min: -128, max: 127, name: el + ' resistance',
          tip: el + ' resistance modifier at +0x' + (0x17 + i).toString(16).toUpperCase() + ' (signed): positive resists, negative is a weakness.'
        });
      }).join('') + '</div>' +
      '<div class="field-help" style="margin-top:10px">Item resistances are signed modifiers: <code>+5</code> adds resistance to that element, a negative value is a weakness. The item’s six values are averaged with the class’s for magic defence.</div>' +
      '</div>';

    return itemHeadHtml(id, rec) + identity + statsCard;
  }

  function updateItemStockNote(id) {
    var el = document.getElementById('i-stock-note');
    if (el) el.innerHTML = itemStockNoteHtml(id);
  }

  function refreshItemMeta(id) {
    id = Number(id);
    var rec = itemRec(id);
    if (!rec) return;
    updateSlotRow('item', id);
    var title = document.getElementById('i-head-title');
    if (title) title.textContent = itemDisplayName(id, rec);
    var sub = document.getElementById('i-head-sub');
    if (sub) sub.innerHTML = itemSubHtml(id, rec);
    var eb = document.getElementById('i-edited-badge');
    if (eb) eb.hidden = !(vanillaItem(id) && isItemEdited(id, rec) && rec.new !== true);
    var scope = document.getElementById('view-items');
    var rb = scope ? scope.querySelector('[data-action="reset-item"]') : null;
    if (rb) {
      var can = !!(state.vanilla && vanillaItem(id) && isItemEdited(id, rec));
      rb.disabled = !can;
      rb.title = can ? 'Restore this item to the vanilla data.' : (!state.vanilla ? 'Vanilla snapshot unavailable — open your ROM to enable Reset.' : 'No changes to reset.');
    }
    updateItemStockNote(id);
    renderHeader();
  }

  function renderItemsView() {
    var el = document.getElementById('view-items');
    if (!el) return;
    if (!state.model) { el.innerHTML = ''; return; }
    ensureSelection();
    var warn = state.rom ? '' : '<div class="notice warn" style="margin-bottom:14px">No ROM loaded yet — item icons and builds need the Knight of Lodis (USA) ROM. Open the <strong>ROM</strong> tab to load it. You can keep editing; your changes stay in the model.</div>';
    el.innerHTML = warn + '<div class="workspace">' + itemSidebarHtml() + '<div class="editor" id="item-editor">' + itemEditorHtml(state.sel.item) + '</div></div>';
  }

  // =====================================================================================
  // 10. Shop stock view
  // =====================================================================================

  function itemOptionLabel(id) {
    return '#' + id + ' — ' + itemDisplayName(id, itemRec(id));
  }

  function stockCandidates(tier, query) {
    // The engine rejects an item listed in more than one tier, so only items
    // that are in NO tier can be added; moving between tiers is done per row.
    var taken = {};
    TIERS.forEach(function (t) {
      stockOf(t).forEach(function (x) { taken[Number(x)] = true; });
    });
    var q = String(query == null ? '' : query).trim().toLowerCase();
    var out = [];
    for (var id = 1; id <= ITEM_MAX; id++) {
      if (taken[id]) continue;
      var rec = itemRec(id);
      if (isNewItemSlot(id) && !(rec && rec.new === true)) continue;
      var name = itemDisplayName(id, rec);
      if (q && (name + ' ' + id).toLowerCase().indexOf(q) === -1) continue;
      out.push(id);
    }
    return out;
  }

  function pickForTier(tier) {
    var q = state.ui.stockSearch[tier] || '';
    var cands = stockCandidates(tier, q);
    var pick = state.ui.stockPick[tier];
    if (pick == null || cands.indexOf(Number(pick)) === -1) pick = cands.length ? cands[0] : null;
    state.ui.stockPick[tier] = pick;
    return { cands: cands, pick: pick };
  }

  function stockHint(tier, count) {
    var q = String(state.ui.stockSearch[tier] || '').trim();
    if (!count) return q ? 'No free item matches “' + q + '”.' : 'Every item is already in a shop tier — move one between tiers instead.';
    return count + ' item' + (count === 1 ? '' : 's') + ' can be added — press Enter or click Add.';
  }

  function tierPanelHtml(tier) {
    var ids = stockOf(tier).map(Number);
    var pk = pickForTier(tier);
    var cands = pk.cands;
    var pick = pk.pick;
    var search = state.ui.stockSearch[tier] || '';
    var rows = ids.map(function (id) {
      var rec = itemRec(id);
      var name = itemDisplayName(id, rec);
      var isNew = rec && rec.new === true && isNewItemSlot(id);
      var moveOpts = '<option value="">Move to…</option>' + TIERS.filter(function (t) { return t !== tier; }).map(function (t) {
        return '<option value="' + t + '">Tier ' + t + (t === '0' ? ' (every shop)' : '') + '</option>';
      }).join('');
      return '<div class="tier-row">' +
        '<div class="tier-item"><span class="tier-id">#' + id + '</span><span class="tier-name" title="' + esc(name) + '">' + esc(name) + '</span>' + (isNew ? '<span class="badge new">NEW</span>' : '') + '</div>' +
        '<div class="tier-actions">' +
        '<select class="select small" data-move="1" data-from="' + tier + '" data-id="' + id + '" aria-label="' + esc('Move item ' + id + ' to another tier') + '">' + moveOpts + '</select>' +
        '<button type="button" class="btn tiny danger" data-action="tier-remove" data-tier="' + tier + '" data-id="' + id + '" title="' + esc('Remove item ' + id + ' from tier ' + tier) + '">Remove</button>' +
        '</div></div>';
    }).join('');
    var addOpts = cands.length
      ? cands.map(function (id) {
        return '<option value="' + id + '"' + (id === pick ? ' selected' : '') + '>' + esc(itemOptionLabel(id)) + '</option>';
      }).join('')
      : '<option value="">No matching items</option>';
    return '<section class="card tier-panel" id="tier-panel-' + tier + '" aria-label="Stock tier ' + tier + '">' +
      '<div class="tier-head"><div>' +
      '<div class="tier-title">Tier <span class="mono">' + tier + '</span><span class="tier-tag">' + esc(TIER_TAG[tier]) + '</span></div>' +
      '<div class="tier-sub">' + esc(TIER_NOTE[tier]) + '</div>' +
      '</div><span class="pill">' + ids.length + ' item' + (ids.length === 1 ? '' : 's') + '</span></div>' +
      (ids.length ? '<div class="tier-list">' + rows + '</div>' : '<div class="tier-empty">No items in this tier yet — add one below.</div>') +
      '<div class="tier-add">' +
      '<input type="search" class="search" id="stock-search-' + tier + '" data-search="stock" data-tier="' + tier + '" data-fk="stock-search-' + tier + '" placeholder="Find an item to add…" value="' + esc(search) + '" autocomplete="off" spellcheck="false" aria-label="' + esc('Search items to add to tier ' + tier) + '">' +
      '<select class="select" id="stock-pick-' + tier + '" data-bind="stock-pick" data-tier="' + tier + '"' + (cands.length ? '' : ' disabled') + ' aria-label="' + esc('Item to add to tier ' + tier) + '">' + addOpts + '</select>' +
      '<button type="button" class="btn primary" id="stock-add-' + tier + '" data-action="stock-add" data-tier="' + tier + '"' + (cands.length ? '' : ' disabled') + '>Add</button>' +
      '</div>' +
      '<div class="tier-note" id="stock-hint-' + tier + '">' + esc(stockHint(tier, cands.length)) + '</div>' +
      '</section>';
  }

  function renderStockView() {
    var el = document.getElementById('view-stock');
    if (!el) return;
    if (!state.model) { el.innerHTML = ''; return; }
    modelStock();
    el.innerHTML = '<div class="stock-intro"><div>' +
      '<h2>Shop stock</h2>' +
      '<p>The item shop keeps one stock list per tier. Tier <strong>0</strong> is sold in every shop from the start; the other tiers appear as the shop level rises. Add items, remove them, or move them between tiers — the lists are written into the patch when you build.</p>' +
      '</div></div>' +
      '<div class="stock-grid">' + TIERS.map(tierPanelHtml).join('') + '</div>' +
      '<div class="notice mt">Stock is stored as tier groups keyed by shop-level thresholds (0, 13, 16, 25, 31, 39). A new item (192–199) is only sold once it is listed in a tier — tier 0 puts it in the shop list from the start, like the other tier-0 items. The buy screen’s own tabs (helm / weapons / armour / accessories / general) are separate from these tiers.</div>';
  }

  function refreshStockPicker(tier) {
    var tierKey = String(tier);
    var sel = document.getElementById('stock-pick-' + tierKey);
    if (!sel) return;
    var pk = pickForTier(tierKey);
    sel.innerHTML = pk.cands.length
      ? pk.cands.map(function (id) {
        return '<option value="' + id + '"' + (id === pk.pick ? ' selected' : '') + '>' + esc(itemOptionLabel(id)) + '</option>';
      }).join('')
      : '<option value="">No matching items</option>';
    sel.disabled = !pk.cands.length;
    var btn = document.getElementById('stock-add-' + tierKey);
    if (btn) btn.disabled = !pk.cands.length;
    var hint = document.getElementById('stock-hint-' + tierKey);
    if (hint) hint.textContent = stockHint(tierKey, pk.cands.length);
  }

  function addStockFromPicker(tier) {
    if (!state.model) return;
    var t = String(tier);
    if (TIERS.indexOf(t) === -1) return;
    var pk = pickForTier(t);
    if (!pk.cands.length) {
      toast('No matching item left to add to tier ' + t + '.', 'info', 2400);
      return;
    }
    var pick = Number(pk.pick);
    var arr = stockOf(t);
    if (arr.indexOf(pick) === -1) arr.push(pick);
    state.ui.stockPick[t] = null;
    withFocus(function () { render(); });
    toast('Added ' + itemDisplayName(pick, itemRec(pick)) + ' (#' + pick + ') to tier ' + t + '.', 'ok', 2200);
  }

  function removeStockItem(tier, id) {
    if (!state.model) return;
    var t = String(tier);
    var arr = stockOf(t);
    id = Number(id);
    var idx = arr.indexOf(id);
    if (idx === -1) return;
    arr.splice(idx, 1);
    withFocus(function () { render(); });
    toast('Removed item #' + id + ' from tier ' + t + '.', 'ok', 2200);
  }

  function moveStockItem(from, id, to) {
    if (!state.model) return;
    from = String(from);
    to = String(to);
    id = Number(id);
    if (TIERS.indexOf(from) === -1 || TIERS.indexOf(to) === -1 || from === to) return;
    var src = stockOf(from);
    var i = src.indexOf(id);
    if (i === -1) return;
    src.splice(i, 1);
    var dst = stockOf(to);
    if (dst.indexOf(id) === -1) dst.push(id);
    withFocus(function () { render(); });
    toast('Moved item #' + id + ' from tier ' + from + ' to tier ' + to + '.', 'ok', 2200);
  }

  function removeItemFromAllTiers(id) {
    id = Number(id);
    for (var i = 0; i < TIERS.length; i++) {
      var arr = stockOf(TIERS[i]);
      var idx = arr.indexOf(id);
      while (idx !== -1) {
        arr.splice(idx, 1);
        idx = arr.indexOf(id);
      }
    }
  }

  /** Item editor stock-tier select: move the item to exactly one tier (or none). */
  function setItemTier(id, tier) {
    if (!state.model) return;
    id = Number(id);
    tier = String(tier);
    removeItemFromAllTiers(id);
    if (tier !== 'none' && TIERS.indexOf(tier) !== -1) {
      var arr = stockOf(tier);
      if (arr.indexOf(id) === -1) arr.push(id);
    }
    refreshItemMeta(id);
  }

  // =====================================================================================
  // 11. Build & Install view
  // =====================================================================================

  function normalizeBuildResult(res) {
    return {
      ok: !!res.ok,
      errors: Array.isArray(res.errors) ? res.errors.map(String) : [],
      error: typeof res.error === 'string' ? res.error : '',
      report: res.report && typeof res.report === 'object' && !Array.isArray(res.report) ? res.report : {},
      name: String(res.name || modName())
    };
  }

  function normalizeInstallResult(res) {
    return {
      ok: !!res.ok,
      errors: Array.isArray(res.errors) ? res.errors.map(String) : [],
      error: typeof res.error === 'string' ? res.error : '',
      install_path: typeof res.install_path === 'string' ? res.install_path : '',
      moved: Array.isArray(res.moved) ? res.moved.map(String) : [],
      mod_dir: typeof res.mod_dir === 'string' ? res.mod_dir : '',
      report: res.report && typeof res.report === 'object' && !Array.isArray(res.report) ? res.report : {},
      name: String(res.name || modName())
    };
  }

  function dlLink(kind, label, enabled, disabledTip, title) {
    if (enabled) {
      return '<a class="btn" href="/api/download/' + kind + '" download' + (title ? ' title="' + esc(title) + '"' : '') + '>' + esc(label) + '</a>';
    }
    return '<button type="button" class="btn" disabled title="' + esc(disabledTip || 'Not available for this build.') + '">' + esc(label) + '</button>';
  }

  function shaRow(label, value, noneText) {
    var v = value == null || value === '' ? '' : String(value);
    return '<div class="sha-row"><span class="sha-label">' + esc(label) + '</span>' +
      (v ? '<span class="sha-value">' + esc(v) + '</span>' : '<span class="sha-value none">' + esc(noneText || '—') + '</span>') + '</div>';
  }

  function errorBannerHtml(summary, items) {
    var list = Array.isArray(items) ? items.filter(Boolean) : [];
    return '<div class="result-banner error" role="alert"><span class="rb-ico">!</span><div class="rb-body"><strong>' + esc(summary) + '</strong>' +
      (list.length ? '<ul>' + list.map(function (e) { return '<li>' + esc(String(e)) + '</li>'; }).join('') + '</ul>' : '') +
      '</div></div>';
  }

  function buildResultHtml(result) {
    if (!result) return '';
    var errors = Array.isArray(result.errors) ? result.errors.filter(Boolean) : [];
    if (!result.ok) {
      var all = (result.error ? [result.error] : []).concat(errors);
      return '<div class="result-block">' + errorBannerHtml('Build failed — no patch was produced. Fix the problem' + (all.length === 1 ? '' : 's') + ' below and build again.', all) + '</div>';
    }
    var rep = result.report || {};
    var changed = numOr(rep.changed_bytes, 0);
    var ranges = Array.isArray(rep.ranges) ? rep.ranges : [];
    var newClasses = Array.isArray(rep.new_classes) ? rep.new_classes : [];
    var newItems = Array.isArray(rep.new_items) ? rep.new_items : [];
    var nameIds = rep.name_ids && typeof rep.name_ids === 'object' && !Array.isArray(rep.name_ids) ? rep.name_ids : {};
    var helpIds = rep.help_ids && typeof rep.help_ids === 'object' && !Array.isArray(rep.help_ids) ? rep.help_ids : {};
    var notes = Array.isArray(rep.notes) ? rep.notes : [];
    var ips = !!rep.ips_sha1;
    var bps = !!rep.bps_sha1;
    var hasPatch = ips || bps;
    var name = result.name || modName();
    var h = '<div class="result-block">';
    h += '<div class="result-banner ok" role="status"><span class="rb-ico">✓</span><div class="rb-body"><strong>Build succeeded' + (name ? ' — ' + esc(name) : '') + '.</strong> ' +
      (hasPatch ? 'The patch is ready to download, install, or copy into the game’s mod folder.' : 'Your model matches the vanilla data, so no patch file was produced — there is nothing to install.') +
      '</div></div>';
    if (errors.length) {
      h += '<div class="alert warn"><strong>Warnings</strong><ul>' + errors.map(function (e) { return '<li>' + esc(String(e)) + '</li>'; }).join('') + '</ul></div>';
    }
    h += '<div class="stat-grid">' +
      '<div class="stat"><span class="stat-label">Changed bytes</span><span class="stat-value">' + fmtNum(changed) + '</span></div>' +
      '<div class="stat"><span class="stat-label">Changed ranges</span><span class="stat-value">' + fmtNum(ranges.length) + '</span></div>' +
      '<div class="stat"><span class="stat-label">New classes</span><span class="stat-value">' + newClasses.length + '</span></div>' +
      '<div class="stat"><span class="stat-label">New items</span><span class="stat-value">' + newItems.length + '</span></div>' +
      '</div>';
    // checksums
    h += '<div class="report-section"><h4>Checksums</h4>' +
      shaRow('Base ROM sha1', rep.sha1_base) +
      shaRow('Patched ROM sha1', rep.sha1_patched) +
      shaRow('IPS sha1', rep.ips_sha1, 'no IPS file — nothing changed') +
      shaRow('BPS sha1', rep.bps_sha1, 'no BPS file — nothing changed') +
      '</div>';
    // new content
    h += '<div class="report-section"><h4>New content</h4>';
    if (!newClasses.length && !newItems.length) {
      h += '<div class="faint small">No new classes or items in this build.</div>';
    } else {
      h += '<div class="tag-list">';
      newClasses.forEach(function (cid) {
        var r = classRec(Number(cid));
        h += '<span class="tag"><span class="mono">class ' + esc(String(cid)) + '</span>' + esc(classDisplayName(Number(cid), r)) + '</span>';
      });
      newItems.forEach(function (iid) {
        var r = itemRec(Number(iid));
        h += '<span class="tag"><span class="mono">item ' + esc(String(iid)) + '</span>' + esc(itemDisplayName(Number(iid), r)) + '</span>';
      });
      h += '</div>';
    }
    h += '</div>';
    // assigned text ids
    var nKeys = Object.keys(nameIds);
    var hKeys = Object.keys(helpIds);
    if (nKeys.length || hKeys.length) {
      h += '<div class="report-section"><h4>Assigned text ids</h4>';
      if (nKeys.length) {
        h += '<div class="kv-list">' + nKeys.map(function (k) {
          return '<div class="kv-row"><span class="kv-k">name ' + esc(String(k)) + '</span><span class="kv-v">' + esc(String(nameIds[k])) + '</span></div>';
        }).join('') + '</div>';
      }
      if (hKeys.length) {
        h += '<div class="kv-list">' + hKeys.map(function (k) {
          return '<div class="kv-row"><span class="kv-k">help ' + esc(String(k)) + '</span><span class="kv-v">' + esc(String(helpIds[k])) + '</span></div>';
        }).join('') + '</div>';
      }
      h += '</div>';
    }
    if (notes.length) {
      h += '<div class="report-section"><h4>Notes</h4><ul class="note-list">' + notes.map(function (n) { return '<li>' + esc(String(n)) + '</li>'; }).join('') + '</ul></div>';
    }
    // downloads
    h += '<div class="report-section"><h4>Download</h4><div class="dl-row">' +
      dlLink('ips', 'Download .ips', ips, 'No IPS patch was produced because nothing changed.') +
      dlLink('bps', 'Download .bps', bps, 'No BPS patch was produced because nothing changed.') +
      dlLink('rom', 'Download patched .gba', true, '', 'The patched ROM (8 MiB). On an empty diff this is the stock ROM.') +
      dlLink('report', 'Download report.txt', true, '', 'A text version of this report.') +
      '</div>' +
      '<div class="dl-meta">Saved under <code>out/</code>' + (hasPatch ? ' as <code>' + esc(name) + (ips ? '.ips</code>, <code>' + esc(name) + '.bps' : '.bps') + '</code>, <code>' + esc(name) + '.gba</code> and <code>' + esc(name) + '.report.txt</code>.' : ' as <code>' + esc(name) + '.gba</code> and <code>' + esc(name) + '.report.txt</code> (no patch file: nothing changed).') +
      (state.autosaveAt ? ' The model was also kept in the automatic slot <code>autosave</code> (marked “auto” in <strong>Open</strong>) — use <strong>Save as…</strong> for a named project.' : '') +
      '</div></div>';
    h += '</div>';
    return h;
  }

  function installResultHtml(result) {
    if (!result) return '';
    var errors = (result.error ? [result.error] : []).concat(Array.isArray(result.errors) ? result.errors : []);
    if (!result.ok) {
      return '<div class="result-block">' + errorBannerHtml('Install failed — nothing was installed. Fix the problem' + (errors.length === 1 ? '' : 's') + ' below and try again.', errors) + '</div>';
    }
    var name = result.name || modName();
    var h = '<div class="result-block">';
    h += '<div class="result-banner ok" role="status"><span class="rb-ico">✓</span><div class="rb-body"><strong>Installed <code>' + esc(name + '.ips') + '</code> into the game’s mod folder.</strong> Restart Knight of Lodis Recomp to play with it.</div></div>';
    if (result.install_path) {
      h += '<div class="path-box" title="Installed patch file: ' + esc(result.install_path) + '">' + esc(displayPath(result.install_path)) + '</div>';
    }
    if (errors.length) {
      h += '<div class="alert warn"><strong>Warnings</strong><ul>' + errors.map(function (e) { return '<li>' + esc(String(e)) + '</li>'; }).join('') + '</ul></div>';
    }
    if (result.moved && result.moved.length) {
      h += '<div class="alert warn"><strong>Moved aside:</strong> ' + result.moved.map(function (m) { return '<code>' + esc(String(m)) + '</code>'; }).join(', ') +
        ' — the game only loads one patch, so the previous patch' + (result.moved.length === 1 ? ' was' : 'es were') + ' moved to <code>' + esc((result.mod_dir || 'mod') + '\\disabled\\') + '</code>.</div>';
    }
    h += '<div class="install-steps">' +
      '<div class="step"><span class="step-no">1</span><span><strong>Restart the game.</strong> Close Knight of Lodis Recomp completely and start it again — the patch is picked up at startup and applied to the ROM in memory. The log reports the changed byte count and that no code was touched.</span></div>' +
      '<div class="step"><span class="step-no">2</span><span><strong>One patch is active.</strong> The game loads the single patch in its mod folder. If you add another one, the installer moves the previous patch into <code>disabled\\</code> for you.</span></div>' +
      '<div class="step"><span class="step-no">3</span><span><strong>Your saves are safe.</strong> The modded game gets its own save files (<code>totkol-&lt;code&gt;.sav</code>); the stock game’s saves and the ROM file stay untouched. Save states are bound to the ROM hash, so they don’t carry over between stock and modded.</span></div>' +
      '<div class="step"><span class="step-no">4</span><span><strong>To revert:</strong> remove the patch from the mod folder (or move it into <code>disabled\\</code>) and restart the game — the original game is back, unchanged.</span></div>' +
      '</div>';
    h += '</div>';
    return h;
  }

  function howToHtml() {
    return '<ol class="howto">' +
      '<li><strong>One patch, picked up at startup.</strong> The game loads the single patch file it finds in its mod folder — on Windows <code>%APPDATA%\\KnightOfLodisRecomp\\mod\\</code> (macOS: <code>~/Library/Application Support/KnightOfLodisRecomp/mod/</code>, Linux: <code>~/.local/share/KnightOfLodisRecomp/mod/</code>). The ROM itself is never modified.</li>' +
      '<li><strong>Install it, or copy the file yourself.</strong> <em>Install into game</em> builds the patch and copies <code>&lt;name&gt;.ips</code> there for you, moving any other patch aside so only one is active. You can also copy a downloaded <code>.ips</code> or <code>.bps</code> file into that folder by hand.</li>' +
      '<li><strong>Restart Knight of Lodis Recomp.</strong> Close the game completely and start it again — the patch is applied when the game starts.</li>' +
      '<li><strong>Your old saves stay.</strong> The modded game saves separately (<code>totkol-&lt;code&gt;.sav</code>, states in <code>states-&lt;code&gt;/</code>); the stock game’s saves are untouched.</li>' +
      '<li><strong>Save states are not portable.</strong> Stock-ROM states don’t load on the modded ROM and modded-ROM states don’t load on the stock ROM. Ordinary in-game saves work on both.</li>' +
      '<li><strong>To revert:</strong> remove the patch from <code>mod\\</code> (or move it into <code>mod\\disabled\\</code>) and restart the game — the original game is back, unchanged.</li>' +
      '<li><strong>What you can make:</strong> edit any vanilla class or item, create new classes in the 4 free slots (60–63), add new items in slots 192–199, and rearrange the shop stock. New in-game descriptions use the 26 spare description slots; identical descriptions share one. Each new class and item gets a free name ID, and names beyond the first nine use extended IDs (489+). Only data bytes change — no game code is modified.</li>' +
      '</ol>';
  }

  function renderBuildView() {
    var el = document.getElementById('view-build');
    if (!el) return;
    if (!state.model) { el.innerHTML = ''; return; }
    var busy = state.build.busy || state.install.busy;
    var noRom = !state.rom;
    var b = state.build;
    var inst = state.install;
    var buildBtn = '<button type="button" class="btn primary big" id="btn-build" data-action="build"' + (busy || noRom ? ' disabled' : '') + '>' +
      (b.busy ? '<span class="spinner small" aria-hidden="true"></span> Building…' : 'Build patch') + '</button>';
    var installBtn = '<button type="button" class="btn primary" id="btn-install" data-action="install"' + (busy || noRom ? ' disabled' : '') + '>' +
      (inst.busy ? '<span class="spinner small" aria-hidden="true"></span> Installing…' : 'Install into game') + '</button>';
    var html = '<div class="build-grid"><div class="build-main">' +
      '<div class="card block">' +
      '<div class="build-head"><div>' +
      '<div class="block-title">Build a patch</div>' +
      '<p>Turn the model into a data-only patch for the game’s mod loader: an IPS and a BPS file, a patched ROM copy and a text report. Nothing is written to the game until you install a patch or copy one there yourself.</p>' +
      '</div>' + buildBtn + '</div>' +
      (noRom ? '<div class="notice warn">No ROM is loaded yet. Open the <strong>ROM</strong> tab and choose your Knight of Lodis (USA) ROM, then come back to build.</div>' : '') +
      (b.result ? buildResultHtml(b.result) : '<div class="empty" style="margin-top:6px">No build yet. Your edits live in the model as you type; press <strong>Build patch</strong> when you want a patch file.</div>') +
      '</div>' +
      '<div class="card block help-card"><div class="block-title">How to use the mod in the game</div>' + howToHtml() + '</div>' +
      '</div>' +
      '<div class="build-side">' +
      '<div class="card block"><div class="block-title">Install into game</div>' +
      '<div class="install-form">' +
      '<div class="field"><label for="install-name">Mod name</label>' +
      '<input class="input" type="text" id="install-name" data-bind="install-name" data-fk="install-name" value="' + esc(installNameValue()) + '" maxlength="64" placeholder="MyMod" autocomplete="off" spellcheck="false"></div>' +
      installBtn +
      '</div>' +
      '<div class="field-help">Builds the patch and copies <code>&lt;name&gt;.ips</code> into the game’s mod folder (on Windows <code>%APPDATA%\\KnightOfLodisRecomp\\mod\\</code>), moving any other patch into <code>mod\\disabled\\</code> so only one is active. The same name is used for the files saved by <strong>Build patch</strong>.</div>' +
      (inst.result ? installResultHtml(inst.result) : '') +
      '</div>' +
      '</div></div>';
    el.innerHTML = html;
  }

  async function refreshProjects() {
    try {
      var r = await fetchJson('/api/projects');
      if (r && Array.isArray(r.projects)) state.projects = r.projects.map(String);
      if (state.openMenu) renderOpenMenu();
    } catch (e) { /* non-fatal */ }
  }

  async function loadHealth() {
    try {
      var h = await fetchJson('/api/health');
      state.health = h;
      var fv = document.getElementById('footer-version');
      if (fv) {
        var txt = h.version ? 'Studio ' + h.version : '';
        if (h.engine && h.engine !== 'ok') txt += (txt ? ' · ' : '') + 'engine: ' + h.engine;
        fv.textContent = txt;
      }
    } catch (e) { /* non-fatal */ }
  }

  async function doBuild() {
    if (!state.model || state.build.busy || state.install.busy) return;
    if (!state.rom) { toast('Load your Knight of Lodis (USA) ROM first — open the ROM tab.', 'error'); return; }
    state.build.busy = true;
    withFocus(function () { render(); });
    var res = null;
    var errMsg = '';
    try {
      res = await postJson('/api/build', { model: state.model, name: modName() });
    } catch (e) {
      errMsg = friendlyError(e);
    }
    state.build.busy = false;
    if (res) {
      var r = normalizeBuildResult(res);
      state.build.result = r;
      if (r.name) state.ui.installName = cleanProjectName(r.name);
      if (r.ok) {
        state.autosaveAt = new Date();
        refreshProjects();
        var changed = numOr((r.report || {}).changed_bytes, 0);
        toast(changed === 0 ? 'Build finished — nothing changed, so no patch file was produced.' : 'Patch built — download it below or install it into the game.', 'ok');
      } else {
        toast('Build failed — the errors are listed on the Build & Install tab.', 'error');
      }
    } else {
      state.build.result = { ok: false, errors: [], error: errMsg, report: {}, name: modName() };
      toast('Build failed — ' + errMsg, 'error');
    }
    if (state.view === 'build') withFocus(function () { render(); }); else renderHeader();
  }

  async function doInstall() {
    if (!state.model || state.build.busy || state.install.busy) return;
    if (!state.rom) { toast('Load your Knight of Lodis (USA) ROM first — open the ROM tab.', 'error'); return; }
    state.install.busy = true;
    withFocus(function () { render(); });
    var res = null;
    var errMsg = '';
    try {
      res = await postJson('/api/install', { model: state.model, name: modName() });
    } catch (e) {
      errMsg = friendlyError(e);
    }
    state.install.busy = false;
    if (res) {
      var r = normalizeInstallResult(res);
      state.install.result = r;
      if (res.name) {
        state.ui.installName = cleanProjectName(res.name);
        state.ui.installNameTouched = false;
      }
      if (r.ok) {
        state.build.result = { ok: true, errors: r.errors, error: '', report: r.report, name: r.name };
        state.autosaveAt = new Date();
        refreshProjects();
        toast('Installed ' + r.name + '.ips into the game mod folder — restart the game to play with it.', 'ok');
      } else {
        state.build.result = { ok: false, errors: r.errors, error: r.error, report: r.report || {}, name: r.name };
        toast('Install failed — the errors are listed in the Install panel.', 'error');
      }
    } else {
      state.install.result = { ok: false, errors: [], error: errMsg, install_path: '', moved: [], mod_dir: '', name: modName(), report: {} };
      toast('Install failed — ' + errMsg, 'error');
    }
    if (state.view === 'build') withFocus(function () { render(); }); else renderHeader();
  }

  // =====================================================================================
  // 12. Project actions
  // =====================================================================================

  function confirmDiscard(what) {
    if (!isDirty()) return true;
    return window.confirm('You have unsaved changes in this project.\n\nDiscard them and continue ' + what + '?');
  }

  function resetSessionResults() {
    state.build.result = null;
    state.install.result = null;
  }

  function projectNew() {
    if (!state.vanilla) {
      toast('Load your ROM first — New starts from the vanilla data.', 'info');
      return;
    }
    if (!confirmDiscard('by starting a new project')) return;
    state.model = clone(state.vanilla);
    normalizeModel(state.model);
    state.savedJson = JSON.stringify(state.model);
    state.projectName = null;
    state.autosaveAt = null;
    state.modelFromRom = true;
    state.sel = { class: null, item: null };
    state.search = { classes: '', items: '' };
    state.ui.installName = '';
    state.ui.installNameTouched = false;
    resetSessionResults();
    ensureSelection();
    state.view = 'classes';
    withFocus(function () { render(); });
    toast('Started a new project from the vanilla data.', 'ok');
  }

  async function projectOpen(name) {
    state.openMenu = false;
    renderOpenMenu();
    name = String(name || '');
    if (!name) return;
    if (!confirmDiscard('by opening "' + name + '"')) return;
    try {
      var res = await fetchJson('/api/projects/' + encodeURIComponent(name));
      if (!res.ok) { toast(res.error || 'Could not open that project.', 'error'); return; }
      var model;
      try { model = normalizeModel(res.model); } catch (e) { toast('Project "' + name + '": ' + e.message, 'error'); return; }
      state.model = model;
      state.savedJson = JSON.stringify(state.model);
      state.projectName = String(res.name || name);
      state.autosaveAt = null;
      state.modelFromRom = false;
      state.sel = { class: null, item: null };
      state.search = { classes: '', items: '' };
      state.ui.installName = cleanProjectName(state.projectName);
      state.ui.installNameTouched = false;
      resetSessionResults();
      ensureSelection();
      state.view = 'classes';
      withFocus(function () { render(); });
      toast('Opened project "' + state.projectName + '".', 'ok');
    } catch (e) {
      toast(friendlyError(e), 'error');
    }
  }

  async function projectSaveAs() {
    if (!state.model) return;
    var prevDefault = cleanProjectName(state.projectName || 'MyMod');
    var suggested = cleanProjectName(state.projectName || modName() || 'MyMod');
    var input = window.prompt('Save project as (letters, digits, spaces, _ . -):', suggested);
    if (input === null) return;
    var rawName = String(input).trim();
    if (!rawName) { toast('Enter a name for the project.', 'info'); return; }
    var name = cleanProjectName(rawName);
    if ((state.projects || []).indexOf(name) !== -1 && name !== state.projectName) {
      if (!window.confirm('A project named "' + name + '" already exists. Overwrite it?')) return;
    }
    var sent = JSON.stringify(state.model);
    try {
      var res = await postJson('/api/projects/' + encodeURIComponent(name), { model: state.model });
      if (!res.ok) { toast(res.error || 'Could not save the project.', 'error'); return; }
      state.projectName = String(res.name || name);
      state.savedJson = sent;
      state.modelFromRom = false;
      if (!state.ui.installName || state.ui.installName === prevDefault || !state.ui.installNameTouched) {
        state.ui.installName = state.projectName;
        state.ui.installNameTouched = false;
      }
      refreshProjects();
      renderHeader();
      toast('Saved project "' + state.projectName + '".', 'ok');
    } catch (e) {
      toast(friendlyError(e), 'error');
    }
  }

  // =====================================================================================
  // 13. Create / delete / reset
  // =====================================================================================

  function createClass(slot) {
    slot = Number(slot);
    if (!state.model || !isNewClassSlot(slot)) return;
    if (!state.model.classes || typeof state.model.classes !== 'object') return;
    var rec = classRec(slot);
    if (rec && rec.new === true) { toast('Slot ' + slot + ' already holds a new class.', 'info'); return; }
    var ids = templateClassIds();
    var tplId = Number(state.ui.templateClass);
    if (ids.indexOf(tplId) === -1) tplId = ids[0] || 1;
    state.ui.templateClass = tplId;
    var tpl = classRec(tplId) || vanillaClass(tplId) || null;
    state.model.classes[String(slot)] = createClassRecord(tpl, slot, tplId);
    withFocus(function () { render(); });
    toast('Created a new class in slot ' + slot + ' from template #' + tplId + ' (' + (tpl && hasName(tpl.name) ? String(tpl.name) : 'class ' + tplId) + ').', 'ok');
  }

  function deleteClass(slot) {
    slot = Number(slot);
    if (!state.model || !isNewClassSlot(slot)) return;
    var rec = classRec(slot);
    if (!rec || rec.new !== true) return;
    var name = classDisplayName(slot, rec);
    if (!window.confirm('Delete the new class in slot ' + slot + ' ("' + name + '")?\n\nThe slot goes back to its unused state and the class will not be in the next build.')) return;
    var v = vanillaClass(slot);
    state.model.classes[String(slot)] = v ? clone(v) : makeClassPlaceholder(slot);
    withFocus(function () { render(); });
    toast('Deleted the new class from slot ' + slot + '.', 'ok');
  }

  function resetClass(slot) {
    slot = Number(slot);
    if (!state.model) return;
    var rec = classRec(slot);
    if (!rec) return;
    var v = vanillaClass(slot);
    if (isNewClassSlot(slot)) {
      if (rec.new === true) { deleteClass(slot); return; }
      return;
    }
    if (!v) { toast('Vanilla snapshot unavailable — open your ROM to enable Reset.', 'info'); return; }
    if (!isClassEdited(slot, rec)) return;
    if (!window.confirm('Reset class ' + slot + ' ("' + classDisplayName(slot, rec) + '") to the vanilla data?\n\nYour edits to this class will be lost.')) return;
    state.model.classes[String(slot)] = clone(v);
    withFocus(function () { render(); });
    toast('Reset class ' + slot + ' to vanilla.', 'ok');
  }

  function createItem(slot) {
    slot = Number(slot);
    if (!state.model || !isNewItemSlot(slot)) return;
    if (!state.model.items || typeof state.model.items !== 'object') return;
    var rec = itemRec(slot);
    if (rec && rec.new === true) { toast('Slot ' + slot + ' already holds a new item.', 'info'); return; }
    var ids = templateItemIds();
    var tplId = Number(state.ui.templateItem);
    if (ids.indexOf(tplId) === -1) tplId = ids[0] || 1;
    state.ui.templateItem = tplId;
    var tpl = itemRec(tplId) || vanillaItem(tplId) || null;
    state.model.items[String(slot)] = createItemRecord(tpl, slot, tplId);
    withFocus(function () { render(); });
    toast('Created a new item in slot ' + slot + ' from template #' + tplId + ' (' + (tpl && hasName(tpl.name) ? String(tpl.name) : 'item ' + tplId) + ').', 'ok');
  }

  function deleteItem(slot) {
    slot = Number(slot);
    if (!state.model || !isNewItemSlot(slot)) return;
    var rec = itemRec(slot);
    if (!rec || rec.new !== true) return;
    var name = itemDisplayName(slot, rec);
    if (!window.confirm('Delete the new item in slot ' + slot + ' ("' + name + '")?\n\nThe slot goes back to its unused state; remove it from shop stock yourself if it is listed there.')) return;
    var v = vanillaItem(slot);
    state.model.items[String(slot)] = v ? clone(v) : makeItemPlaceholder(slot);
    withFocus(function () { render(); });
    toast('Deleted the new item from slot ' + slot + '.', 'ok');
  }

  function resetItem(slot) {
    slot = Number(slot);
    if (!state.model) return;
    var rec = itemRec(slot);
    if (!rec) return;
    var v = vanillaItem(slot);
    if (isNewItemSlot(slot)) {
      if (rec.new === true) { deleteItem(slot); return; }
      return;
    }
    if (!v) { toast('Vanilla snapshot unavailable — open your ROM to enable Reset.', 'info'); return; }
    if (!isItemEdited(slot, rec)) return;
    if (!window.confirm('Reset item ' + slot + ' ("' + itemDisplayName(slot, rec) + '") to the vanilla data?\n\nYour edits to this item will be lost.')) return;
    state.model.items[String(slot)] = clone(v);
    withFocus(function () { render(); });
    toast('Reset item ' + slot + ' to vanilla.', 'ok');
  }

  // =====================================================================================
  // 14. Editing handlers
  // =====================================================================================

  function updateNumField(el, rec) {
    var path = el.dataset.path;
    var hex = el.dataset.hex === '1';
    var min = numOr(el.dataset.min, 0);
    var max = numOr(el.dataset.max, 255);
    var label = el.dataset.label || 'This value';
    var raw = String(el.value == null ? '' : el.value);
    var value = null;
    var problem = '';
    if (hex) {
      var p = parseHexU16(raw);
      if (p.ok) value = p.value;
      else problem = label + ' must be a hex value from 0x0000 to 0xFFFF (for example 0x0007).';
    } else {
      var q = parseIntStrict(raw, min, max);
      if (q.ok) value = q.value;
      else if (raw.trim() === '') problem = label + ' is required — enter a whole number from ' + min + ' to ' + max + '.';
      else if (!/^[+-]?\d+$/.test(raw.trim())) problem = label + ' must be a whole number from ' + min + ' to ' + max + '.';
      else problem = label + ' must be between ' + min + ' and ' + max + ' (you entered ' + raw.trim() + ').';
    }
    var msg = el.parentElement ? el.parentElement.querySelector('[data-msg]') : null;
    if (problem) {
      el.classList.add('invalid');
      el.setAttribute('aria-invalid', 'true');
      if (msg) { msg.textContent = problem; msg.hidden = false; }
      return false;
    }
    el.classList.remove('invalid');
    el.removeAttribute('aria-invalid');
    if (msg) { msg.textContent = ''; msg.hidden = true; }
    setPath(rec, path, value);
    return true;
  }

  function applySelectEdit(el) {
    var kind = el.dataset.edit;
    var id = selectedId(kind);
    var rec = kind === 'class' ? classRec(id) : itemRec(id);
    if (!rec) return;
    var path = el.dataset.path;
    if (kind === 'item' && path === 'stock') { setItemTier(id, el.value); return; }
    var value = el.value;
    if (['tree', 'race', 'art_class', 'kind', 'category'].indexOf(path) !== -1) value = Number(value);
    setPath(rec, path, value);
    if (kind === 'class') {
      refreshClassMeta(id);
      if (path === 'art_class') syncClassChibi(id);
    } else refreshItemMeta(id);
  }

  function onEditInput(el) {
    var kind = el.dataset.edit;
    var id = selectedId(kind);
    var rec = kind === 'class' ? classRec(id) : itemRec(id);
    if (!rec) return;
    var path = el.dataset.path;
    if (path === 'name') {
      setPath(rec, 'name', el.value);
      updateNameUi(kind, el.value);
      if (kind === 'class') refreshClassMeta(id); else refreshItemMeta(id);
      return;
    }
    if (path === 'help') {
      if (rec.help_editable === false) return;
      setPath(rec, 'help', el.value);
      updateHelpUi(kind, el.value);
      if (kind === 'class') refreshClassMeta(id); else refreshItemMeta(id);
      return;
    }
    if (updateNumField(el, rec)) {
      if (kind === 'class' && path === 'flags') updateFlagsNote();
      if (kind === 'class') refreshClassMeta(id); else refreshItemMeta(id);
    }
  }

  function onInput(e) {
    var el = e.target;
    if (!el || !el.matches || el.disabled || el.readOnly) return;
    var ds = el.dataset;
    if (ds.search === 'classes') { state.search.classes = el.value; renderClassList(); return; }
    if (ds.search === 'items') { state.search.items = el.value; renderItemList(); return; }
    if (ds.search === 'stock') {
      var tier = String(ds.tier || '');
      state.ui.stockSearch[tier] = el.value;
      state.ui.stockPick[tier] = null;
      refreshStockPicker(tier);
      return;
    }
    if (ds.bind === 'rom-path') { state.ui.romPath = el.value; return; }
    if (ds.bind === 'install-name') { state.ui.installName = el.value; state.ui.installNameTouched = true; return; }
    if (ds.edit) {
      if (el.tagName === 'SELECT' || el.type === 'checkbox' || el.type === 'radio') return;
      onEditInput(el);
      return;
    }
  }

  function onChange(e) {
    var el = e.target;
    if (!el || !el.matches) return;
    if (el.id === 'rom-file') {
      var f = el.files && el.files[0];
      try { el.value = ''; } catch (err) { /* ignore */ }
      if (f) uploadRom(f);
      return;
    }
    if (el.matches && el.matches('[data-adv]')) {
      setAdvanced(el.checked);
      ensureSelection();
      withFocus(function () { render(); });
      return;
    }
    if (el.matches('[data-move]')) {
      if (el.value) moveStockItem(el.dataset.from, el.dataset.id, el.value);
      return;
    }
    if (el.matches('[data-bind]')) {
      var bind = el.dataset.bind;
      if (bind === 'template-class') { state.ui.templateClass = Number(el.value) || 1; return; }
      if (bind === 'template-item') { state.ui.templateItem = Number(el.value) || 1; return; }
      if (bind === 'stock-pick') {
        var tier = String(el.dataset.tier || '');
        if (el.value !== '') state.ui.stockPick[tier] = Number(el.value);
        return;
      }
      if (bind === 'rom-path') { state.ui.romPath = el.value; return; }
      if (bind === 'install-name') { state.ui.installName = el.value; state.ui.installNameTouched = true; return; }
      return;
    }
    if (el.matches('select[data-edit]')) { applySelectEdit(el); return; }
    if (el.matches('[data-edit][data-hex="1"]')) {
      var kind = el.dataset.edit;
      var id = selectedId(kind);
      var rec = kind === 'class' ? classRec(id) : itemRec(id);
      if (!rec) return;
      var p = parseHexU16(el.value);
      if (p.ok && String(p.value) === String(numOr(rec.flags, 0))) el.value = formatHex(p.value);
      return;
    }
  }

  // =====================================================================================
  // 15. Click / keyboard actions
  // =====================================================================================

  function onClick(e) {
    var t = e.target;
    if (!t || typeof t.closest !== 'function') return;
    // close the Open menu on any click outside it
    if (state.openMenu && !t.closest('#open-dropdown')) {
      state.openMenu = false;
      renderOpenMenu();
    }
    var actionEl = t.closest('[data-action]');
    if (!actionEl) return;
    var action = actionEl.dataset.action;
    switch (action) {
      case 'open-toggle':
        e.preventDefault();
        state.openMenu = !state.openMenu;
        renderOpenMenu();
        if (state.openMenu) refreshProjects();
        break;
      case 'project-new': projectNew(); break;
      case 'project-save-as': projectSaveAs(); break;
      case 'project-open': projectOpen(actionEl.dataset.name || ''); break;
      case 'tab': {
        var tab = actionEl.dataset.tab || '';
        if (TAB_ORDER.indexOf(tab) === -1) break;
        if (tab !== 'rom' && !state.model) { toast('Load a ROM or open a project first.', 'info'); break; }
        if (state.view === tab) { if (tab === 'rom') loadCandidates(); break; }
        state.view = tab;
        if (tab === 'rom') loadCandidates();
        withFocus(function () { render(); });
        break;
      }
      case 'select-class': {
        var cid = Number(actionEl.dataset.slot);
        if (!Number.isInteger(cid) || cid < 0 || cid > CLASS_MAX) break;
        state.sel.class = cid;
        withFocus(function () { render(); });
        break;
      }
      case 'select-item': {
        var iid = Number(actionEl.dataset.slot);
        if (!Number.isInteger(iid) || iid < 0 || iid > ITEM_MAX) break;
        state.sel.item = iid;
        withFocus(function () { render(); });
        break;
      }
      case 'create-class': createClass(actionEl.dataset.slot); break;
      case 'delete-class': deleteClass(actionEl.dataset.slot); break;
      case 'reset-class': resetClass(actionEl.dataset.slot); break;
      case 'toggle-adv': setAdvanced(!state.advanced); ensureSelection(); withFocus(function () { render(); }); break;
      case 'create-item': createItem(actionEl.dataset.slot); break;
      case 'delete-item': deleteItem(actionEl.dataset.slot); break;
      case 'reset-item': resetItem(actionEl.dataset.slot); break;
      case 'rom-candidate': e.preventDefault(); loadRom(actionEl.dataset.path || ''); break;
      case 'rom-path-load': e.preventDefault(); romLoadFromInput(); break;
      case 'stock-add': addStockFromPicker(actionEl.dataset.tier); break;
      case 'tier-remove': removeStockItem(actionEl.dataset.tier, actionEl.dataset.id); break;
      case 'build': doBuild(); break;
      case 'install': doInstall(); break;
      default: break;
    }
  }

  function onKeyDown(e) {
    if (e.key === 'Escape') {
      if (state.openMenu) { state.openMenu = false; renderOpenMenu(); }
      return;
    }
    if (e.key !== 'Enter') return;
    var t = e.target;
    if (!t || !t.matches) return;
    if (t.matches('[data-search="classes"]')) {
      e.preventDefault();
      var ids = filteredClassIds();
      if (ids.length) { state.sel.class = ids[0]; withFocus(function () { render(); }); }
      return;
    }
    if (t.matches('[data-search="items"]')) {
      e.preventDefault();
      var iids = filteredItemIds();
      if (iids.length) { state.sel.item = iids[0]; withFocus(function () { render(); }); }
      return;
    }
    if (t.matches('[data-search="stock"]')) {
      e.preventDefault();
      var tier = String(t.dataset.tier || '');
      addStockFromPicker(tier);
      var inp = document.getElementById('stock-search-' + tier);
      focusEl(inp, true);
      return;
    }
    if (t.matches('[data-bind="rom-path"]')) {
      e.preventDefault();
      romLoadFromInput();
      return;
    }
  }

  // =====================================================================================
  // 16. Boot
  // =====================================================================================

  async function init() {
    ensureRomTab();
    try { state.advanced = window.localStorage.getItem('kolstudio.advanced') === '1'; } catch (err) { state.advanced = false; }
    document.addEventListener('click', onClick);
    document.addEventListener('keydown', onKeyDown);
    document.addEventListener('input', onInput);
    document.addEventListener('change', onChange);
    renderTabs();
    loadHealth();
    refreshProjects();
    try {
      var auto = await fetchJson('/api/rom/auto');
      if (auto && Array.isArray(auto.candidates)) state.romCandidates = auto.candidates;
    } catch (e) {
      state.romCandidates = [];
    }
    var cand = null;
    for (var i = 0; i < state.romCandidates.length; i++) {
      if (state.romCandidates[i] && state.romCandidates[i].ok && state.romCandidates[i].path) { cand = state.romCandidates[i]; break; }
    }
    if (cand) {
      state.romBusy = true;
      withFocus(function () { render(); });
      try {
        var data = await postJson('/api/rom', { path: cand.path });
        if (data.ok) {
          applyRomLoaded(cand.path, data, { quiet: true });
          state.romBusy = false;
          withFocus(function () { render(); });
          return;
        }
        state.romError = data.error || 'The studio could not load the ROM at ' + cand.path + '.';
      } catch (e) {
        state.romError = friendlyError(e);
      }
      state.romBusy = false;
    }
    state.view = 'rom';
    withFocus(function () { render(); });
  }

  // Expose the pure helpers to a node test harness (the browser path boots the app).
  var exported = {
    esc: esc, numOr: numOr, clone: clone, hasName: hasName, formatHex: formatHex,
    parseIntStrict: parseIntStrict, parseHexU16: parseHexU16, fmtNum: fmtNum, fmtBytes: fmtBytes,
    shortSha: shortSha, cleanProjectName: cleanProjectName, visibleChar: visibleChar,
    analyzeHelp: analyzeHelp, nameProblem: nameProblem, six: six, pair: pair,
    nameProblemFor: nameProblemFor, isVanillaName: isVanillaName, isVanillaHelp: isVanillaHelp,
    helpAnalysisFor: helpAnalysisFor, templateClassIds: templateClassIds, templateItemIds: templateItemIds,
    numberedOptions: numberedOptions, makeClassPlaceholder: makeClassPlaceholder,
    makeItemPlaceholder: makeItemPlaceholder, createClassRecord: createClassRecord,
    createItemRecord: createItemRecord, classComparable: classComparable, itemComparable: itemComparable,
    normalizeModel: normalizeModel, isNewClassSlot: isNewClassSlot, isNewItemSlot: isNewItemSlot,
    classDisplayName: classDisplayName, itemDisplayName: itemDisplayName,
    state: state, stockCandidates: stockCandidates, stockOf: stockOf, itemOptionLabel: itemOptionLabel
  };
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = exported;
    return;
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
