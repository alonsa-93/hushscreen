/*
 * A stand-in Samsung TV for the browser test (tests/web_frame_test.py): its own clock, the TV's server on port 8001,
 * its remote control socket, Smart Hub and the apps. Loaded after config.js and before tv.js; window.TVSIM drives it.
 * A hidden page's timers fire at most once a second, as on the TV.
 */
(function () {
  'use strict';
  var SELF = 'FramelyApp.Framely';
  var RealDate = Date, scenario = (location.search.match(/scenario=([\w-]+)/) || [])[1] || '';
  var S = window.TVSIM = {
    scenario: scenario, now: 0, hidden: false, power: 'on', serverUp: true, allow: true, front: SELF, stubborn: false,
    backs: [], keys: [], sockets: [], volumes: [], savers: [], log: [],
    // The apps Smart Hub lists, and the id the TV's server knows each by (the Smart Hub number where it has one).
    apps: [{id: 'org.tizen.netflix-app', name: 'Netflix'}, {id: '9Ur5IzDKqV.TizenYouTube', name: 'YouTube'},
      {id: 'rJeHak5zRg.Spotify', name: 'Spotify'}],
    serverIds: {'3201907018807': 'org.tizen.netflix-app', '111299001912': '9Ur5IzDKqV.TizenYouTube',
      '3201606009684': 'rJeHak5zRg.Spotify'}
  };
  try { localStorage.clear(); } catch (e) {}

  // MARK: - The clock
  var queue = [], seq = 0, nextId = 1, intervals = {};
  S.start = function (y, mo, d, h, mi, s) { S.now = new RealDate(y, mo, d, h, mi, s || 0).getTime(); };
  // Each scenario starts at its own hour (the app reads the clock as it loads).
  var STARTS = {'bedtime': [21, 29, 30], 'bedtime-tv-off': [21, 29, 30], 'midnight': [23, 57, 30], 'wake': [6, 40, 0],
    'flaky': [6, 40, 0]};
  var hms = STARTS[scenario] || [12, 0, 0];
  S.start(2026, 11, 8, hms[0], hms[1], hms[2]);
  window.addEventListener('error', function (e) { S.log.push('page error: ' + e.message + ' (' + e.filename + ':' + e.lineno + ')'); });
  function FakeDate(a, b, c, d, e, f, g) {
    if (!(this instanceof FakeDate)) return new RealDate(S.now).toString();
    if (arguments.length === 0) return new RealDate(S.now);
    if (arguments.length === 1) return new RealDate(a);
    return new RealDate(a, b, c === undefined ? 1 : c, d || 0, e || 0, f || 0, g || 0);
  }
  FakeDate.prototype = RealDate.prototype;
  FakeDate.now = function () { return S.now; };
  FakeDate.UTC = RealDate.UTC;
  FakeDate.parse = RealDate.parse;
  window.Date = FakeDate;
  function later(ms, fn, id) { queue.push({at: S.now + Math.max(0, ms || 0), seq: seq++, fn: fn, id: id}); }
  window.setTimeout = function (fn, ms) { var id = nextId++; if (typeof fn === 'function') later(ms, fn, id); return id; };
  window.clearTimeout = function (id) { queue = queue.filter(function (q) { return q.id !== id; }); };
  window.setInterval = function (fn, ms) {
    var id = nextId++;
    intervals[id] = true;
    (function tick() { later(S.hidden ? Math.max(ms, 1000) : ms, function () { if (intervals[id]) { tick(); fn(); } }); })();
    return id;
  };
  window.clearInterval = function (id) { delete intervals[id]; };
  /** Lets the clock run for ms. */
  S.run = function (ms) {
    var until = S.now + ms;
    for (var guard = 0; guard < 2000000; guard++) {
      var first = -1;
      for (var i = 0; i < queue.length; i++) {
        var q = queue[i];
        if (q.at <= until && (first < 0 || q.at < queue[first].at || (q.at === queue[first].at && q.seq < queue[first].seq))) first = i;
      }
      if (first < 0) break;
      var next = queue.splice(first, 1)[0];
      S.now = next.at;
      try { next.fn(); } catch (e) { S.log.push('error: ' + e); }
    }
    S.now = until;
  };
  /** The clock's time as HH:MM:SS. */
  S.time = function (t) { var d = new RealDate(t === undefined ? S.now : t); return d.toTimeString().slice(0, 8); };

  // MARK: - The screen
  Object.defineProperty(document, 'hidden', {configurable: true, get: function () { return S.hidden; }});
  S.setFront = function (who) {
    S.front = who;
    var hidden = who !== SELF;
    if (hidden === S.hidden) return;
    S.hidden = hidden;
    document.dispatchEvent(new Event('visibilitychange'));
  };
  /** Smart Hub over Framely: the Home button, or Smart Hub's own start at power-on. */
  S.smartHub = function () { S.setFront('smarthub'); };
  /** An app takes the screen without a key pressed in Framely (the remote's Netflix button, a phone casting). */
  S.appButton = function (id) { S.setFront(id); };
  /** A key pressed in Framely. */
  S.key = function (code) {
    var e = new Event('keydown', {bubbles: true, cancelable: true});
    e.keyCode = e.which = code;
    document.dispatchEvent(e);
  };
  function launched(id) {
    if (id === SELF) {
      S.backs.push(S.now);
      later(300, function () {
        S.setFront(SELF);
        window.dispatchEvent(new Event('appcontrol'));   // the TV tells the page it was opened again
        if (S.stubborn) later(200, function () { S.smartHub(); });
      });
    } else later(500, function () { S.setFront(id); });
  }

  // MARK: - The TV's server on port 8001, and nothing else on the network
  function answer(url) {
    var m = url.match(/^http:\/\/127\.0\.0\.1:8001\/api\/v2\/(?:applications\/([^?]+))?$/);
    if (!m) return 'offline';
    if (!S.serverUp || S.power === 'off') return null;
    if (!m[1]) return {status: 200, body: JSON.stringify({device: {PowerState: S.power}})};
    var id = decodeURIComponent(m[1]);
    if (!S.serverIds.hasOwnProperty(id)) return {status: 404, body: '{"code":404}'};
    return {status: 200, body: JSON.stringify({id: id, running: true, visible: S.power === 'on' && S.front === S.serverIds[id]})};
  }
  function FakeXHR() { this.readyState = 0; this.status = 0; this.responseText = ''; this.response = ''; }
  FakeXHR.prototype.open = function (method, url) { this.method = method; this.url = url; };
  FakeXHR.prototype.setRequestHeader = function () {};
  FakeXHR.prototype.overrideMimeType = function () {};
  FakeXHR.prototype.getResponseHeader = function () { return null; };
  FakeXHR.prototype.getAllResponseHeaders = function () { return ''; };
  FakeXHR.prototype.abort = function () {};
  FakeXHR.prototype.send = function () {
    var x = this, a = answer(x.url);
    function finish(status, body, after) {
      x.readyState = 4; x.status = status; x.responseText = x.response = body || '';
      if (x.onreadystatechange) x.onreadystatechange();
      if (after && x[after]) x[after]();
    }
    if (a === 'offline') { later(5, function () { finish(0, '', 'onerror'); }); return; }
    if (a === null) { later(x.timeout || 1500, function () { finish(0, '', 'ontimeout'); }); return; }
    later(28, function () { finish(a.status, a.body, 'onload'); });
  };
  window.XMLHttpRequest = FakeXHR;
  window.fetch = function () { return Promise.reject(new Error('offline')); };

  // MARK: - The remote control socket (ws://127.0.0.1:8001/api/v2/channels/samsung.remote.control)
  function FakeSocket(url) {
    var ws = this;
    ws.url = url;
    S.sockets.push({at: S.now, url: url});
    later(60, function () {
      if (ws.closed || !ws.onmessage) return;
      ws.onmessage({data: JSON.stringify(S.allow ? {event: 'ms.channel.connect', data: {token: '24680'}}
        : {event: 'ms.channel.unauthorized'})});
    });
  }
  FakeSocket.prototype.send = function (text) {
    var d = JSON.parse(text), k = d.params && d.params.DataOfCmd;
    S.keys.push({at: S.now, key: k});
    if (k === 'KEY_POWER') S.power = S.power === 'on' ? 'standby' : 'on';   // a toggle, as on the TV
  };
  FakeSocket.prototype.close = function () {
    var ws = this;
    if (ws.closed) return;
    ws.closed = true;
    later(1, function () { if (ws.onclose) ws.onclose(); });
  };
  window.WebSocket = FakeSocket;

  // MARK: - Tizen's APIs, as far as Framely uses them
  window.tizen = {
    application: {
      getCurrentApplication: function () { return {appInfo: {id: SELF, version: '1.0.0'}, hide: function () { S.smartHub(); }}; },
      getAppsInfo: function (ok) {
        later(5, function () { ok(S.apps.map(function (a) { return {id: a.id, name: a.name, iconPath: '', show: true}; })); });
      },
      getAppInfo: function () { throw new Error('not installed'); },
      launch: function (id, ok) { launched(id); if (ok) later(1, ok); },
      launchAppControl: function (control, id, ok) { launched(id); if (ok) later(1, ok); },
      getAppsContext: function (ok) { later(5, function () { ok([{appId: S.front}]); }); }
    },
    ApplicationControl: function (operation) { this.operation = operation; },
    ApplicationControlData: function (key, value) { this.key = key; this.value = value; },
    tvaudiocontrol: {setVolume: function (v) { S.volumes.push({at: S.now, volume: v}); }},
    tvinputdevice: {registerKey: function () {}, registerKeyBatch: function () {}, getSupportedKeys: function () { return []; }},
    systeminfo: {getPropertyValue: function (p, ok, failed) { if (failed) failed(new Error('none')); }},
    time: {getLocalTimezone: function () { return 'Asia/Jerusalem'; }}
  };
  window.webapis = {appcommon: {AppCommonScreenSaverState: {SCREEN_SAVER_OFF: 0, SCREEN_SAVER_ON: 1},
    setScreenSaver: function (state) { S.savers.push(state); }}};

  // Each scenario's settings, as config.properties would give them.
  window.CONFIG = window.CONFIG || {};
  window.CONFIG.homeButton = true;
  window.CONFIG.bedtime = '21:30';
  window.CONFIG.bedtimeOff = 10;
  window.CONFIG.morningVolume = 15;
  window.CONFIG.morningHours = '5-10';
  window.CONFIG.bedtimeText = 'Good night';
  window.CONFIG.bedtimeHint = 'Any key closes this';
  if (scenario === 'midnight') { window.CONFIG.bedtime = '23:58'; window.CONFIG.bedtimeOff = 180; }
  if (scenario === 'stubborn') window.CONFIG.homeButton = false;   // only the start guard, to see its cap
  if (scenario === 'bedtime-tv-off' || scenario === 'wake') S.power = 'standby';
})();
