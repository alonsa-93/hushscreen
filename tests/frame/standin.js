/*
 * A stand-in Samsung TV for the browser test (tests/web_frame_test.py): its own clock, the TV's server on port 8001,
 * its remote control socket, Smart Hub and the apps. Loaded after config.js and before tv.js; window.TVSIM drives it.
 * A hidden page's timers fire at most once a second, as on the TV.
 */
(function () {
  'use strict';
  var SELF = 'HushScreen.Hushscreen';
  var RealDate = Date, scenario = (location.search.match(/scenario=([\w-]+)/) || [])[1] || '';
  var S = window.TVSIM = {
    scenario: scenario, now: 0, hidden: false, power: 'on', serverUp: true, allow: true, front: SELF, stubborn: false,
    homeView: false,
    backs: [], keys: [], sockets: [], volumes: [], savers: [], log: [],
    // The apps Smart Hub lists, and the id the TV's server knows each by (the Smart Hub number where it has one).
    apps: [{id: 'org.tizen.netflix-app', name: 'Netflix'}, {id: '9Ur5IzDKqV.TizenYouTube', name: 'YouTube'},
      {id: 'rJeHak5zRg.Spotify', name: 'Spotify'}],
    serverIds: {'3201907018807': 'org.tizen.netflix-app', '111299001912': '9Ur5IzDKqV.TizenYouTube',
      '3201606009684': 'rJeHak5zRg.Spotify',
      // Live TV and HDMI: Samsung's viewer, which Smart Hub doesn't list. Assumed: the server knows it by its Tizen id,
      // as it does other apps; not yet checked on a TV (where it doesn't, it can't be told from Smart Hub).
      'org.tizen.tv-viewer': 'org.tizen.tv-viewer'}
  };
  try { localStorage.clear(); } catch (e) {}

  // MARK: - The clock
  var queue = [], seq = 0, nextId = 1, intervals = {};
  S.start = function (y, mo, d, h, mi, s) { S.now = new RealDate(y, mo, d, h, mi, s || 0).getTime(); };
  // Each scenario starts at its own hour (the app reads the clock as it loads).
  var STARTS = {'bedtime': [21, 29, 30], 'bedtime-tv-off': [21, 29, 30], 'midnight': [23, 57, 30], 'wake': [6, 40, 0],
    'flaky': [6, 40, 0], 'late-start': [21, 36, 0], 'standby-silent': [21, 29, 30], 'gap-wake': [6, 40, 0],
    'stall-netflix': [7, 0, 0], 'stall-hdmi': [12, 0, 0], 'today-weather': [23, 58, 0]};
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
  /** The page frozen for ms (the TV in deep standby): nothing runs, then everything queued comes due. */
  S.freeze = function (ms) { queue.forEach(function (q) { q.at += ms; }); S.now += ms; };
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
  /** Smart Hub over Hushscreen: the Home button, or Smart Hub's own start at power-on. */
  S.smartHub = function () { S.setFront('smarthub'); };
  /** An app takes the screen without a key pressed in Hushscreen (the remote's Netflix button, a phone casting). */
  S.appButton = function (id) { S.setFront(id); };
  /** Hushscreen opened again from outside (the computer's watcher over SDB) while it runs behind another app: the TV
   *  tells the page (appcontrol), and leaves the front to the page. */
  S.relaunch = function () { window.dispatchEvent(new Event('appcontrol')); };
  /** A key pressed in Hushscreen. */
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

  // MARK: - Tizen's APIs, as far as Hushscreen uses them
  window.tizen = {
    application: {
      getCurrentApplication: function () { return {appInfo: {id: SELF, version: '1.0.0'}, hide: function () { S.smartHub(); }}; },
      getAppsInfo: function (ok) {
        later(5, function () { ok(S.apps.map(function (a) { return {id: a.id, name: a.name, iconPath: '', show: true}; })); });
      },
      getAppInfo: function () { throw new Error('not installed'); },
      launch: function (id, ok) { launched(id); if (ok) later(1, ok); },
      launchAppControl: function (control, id, ok) { launched(id); if (ok) later(1, ok); },
      // With homeView, Smart Hub runs its own view while it shows (Tizen 9's com.samsung.tv.homeupdateview, TV.homeUp).
      getAppsContext: function (ok) {
        later(5, function () {
          ok(S.homeView && S.front === 'smarthub' ? [{appId: S.front}, {appId: 'com.samsung.tv.homeupdateview'}] : [{appId: S.front}]);
        });
      }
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
  if (scenario === 'stubborn' || scenario === 'reopen-over-hub') window.CONFIG.homeButton = false;   // only the start guard
  if (scenario === 'bedtime-tv-off' || scenario === 'wake' || scenario === 'standby-silent') S.power = 'standby';
  if (scenario === 'standby-silent') S.serverUp = false;   // some TVs' server doesn't answer at all in standby
  if (scenario === 'today-weather') {
    // today_weather= with °F, and the forecast Hushscreen kept from earlier today (offline here: it stays the one).
    window.CONFIG.todayWeather = 'Today';
    window.CONFIG.temperature = 'F';
    window.CONFIG.latitude = '32.0853';
    window.CONFIG.longitude = '34.7818';
    var off = -new RealDate(S.now).getTimezoneOffset() * 60;   // the city in the browser's own time zone
    localStorage.setItem('hushscreen.weather', JSON.stringify({place: '32.0853,34.7818', at: S.now - 3600000, query: '', body: {
      utc_offset_seconds: off, current: {temperature_2m: 15, weather_code: 3, is_day: 0},
      daily: {time: ['2026-12-08', '2026-12-09'], temperature_2m_max: [21.4, 19], temperature_2m_min: [10.6, 9],
        sunrise: ['2026-12-08T06:30', '2026-12-09T06:31'], sunset: ['2026-12-08T16:35', '2026-12-09T16:35'],
        weather_code: [3, 61], uv_index_max: [3, 2], precipitation_probability_max: [20, 80]},
      hourly: {time: [], temperature_2m: [], weather_code: [], is_day: []}}}));
  }
})();
