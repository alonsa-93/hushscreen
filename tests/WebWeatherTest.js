/*
 * Open-Meteo (getMeteo in web/data.js): plain http only on Tizen 2 and 3 (TV.plainWeather in web/tv.js), where an old
 * TLS stack is the known reason https fails; everywhere else the weather stays on https. And the forecast's first day
 * (dayFrom, dayUntil), by which home.js shows today_weather= only while that day is today.
 * Run with the other node suites: for t in tests/Web*.js; do node "$t" || exit 1; done
 */
'use strict';
var fs = require('fs'), path = require('path'), vm = require('vm');

var failures = 0;
function expect(actual, want, label) {
  if (actual === want) return;
  failures++;
  console.error('FAIL ' + label + ': got ' + JSON.stringify(actual) + ', want ' + JSON.stringify(want));
}

/** "2026-12-08" for a time, in UTC (the forecasts below are for a city at UTC+0). */
function isoDay(t) { return new Date(t).toISOString().slice(0, 10); }

function forecast(firstDay) {
  var next = isoDay(Date.parse(firstDay + 'T12:00:00Z') + 24 * 3600000);
  return {utc_offset_seconds: 0, current: {temperature_2m: 15, weather_code: 3, is_day: 1},
    daily: {time: [firstDay, next], temperature_2m_max: [21, 19], temperature_2m_min: [10, 9],
      sunrise: [firstDay + 'T06:30', next + 'T06:31'], sunset: [firstDay + 'T16:35', next + 'T16:35'],
      weather_code: [3, 61], uv_index_max: [3, 2], precipitation_probability_max: [20, 80]},
    hourly: {time: [], temperature_2m: [], weather_code: [], is_day: []}};
}

/**
 * web/data.js on a TV whose https requests fail as an untrusted certificate does (onerror), and whose plain http
 * requests get `body`. plainWeather: what web/tv.js said about this TV.
 */
function web(plainWeather, body) {
  var asked = [];
  var sandbox = {
    window: {CONFIG: {latitude: '32.0853', longitude: '34.7818'}},
    navigator: {language: 'en-US'},
    localStorage: {getItem: function () { return null; }, setItem: function () {}},
    I18N: {},
    TV: {zone: function () { return ''; }, plainWeather: plainWeather},
    XMLHttpRequest: function () {
      var x = {open: function (m, u) { this.url = u; }, setRequestHeader: function () {}};
      x.send = function () {
        if (x.url.indexOf('open-meteo.com/v1/forecast') >= 0) asked.push(x.url.split('//')[0]);
        if (x.url.indexOf('https://') === 0) { if (x.onerror) x.onerror(); return; }
        x.readyState = 4;
        x.status = x.url.indexOf('open-meteo.com/v1/forecast') >= 0 ? 200 : 404;
        x.responseText = JSON.stringify(x.status === 200 ? body : {});
        if (x.onreadystatechange) x.onreadystatechange();
      };
      return x;
    }
  };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '..', 'web', 'data.js'), 'utf8'), sandbox, {filename: 'web/data.js'});
  sandbox.Data.refresh();
  return {Data: sandbox.Data, asked: asked};
}

var today = isoDay(Date.now()), yesterday = isoDay(Date.now() - 24 * 3600000);

var newer = web(false, forecast(today));
expect(newer.asked.join(' '), 'https:', 'a newer TV: https only, never the forecast in the clear');
expect(newer.Data.weather, null, 'and no forecast while https fails');

var old = web(true, forecast(today));
expect(old.asked.join(' '), 'https: http:', 'Tizen 2 or 3: plain http after https fails');
var w = old.Data.weather;
expect(!!w, true, 'the forecast over http');
if (w) {
  expect(w.dayFrom <= Date.now() && Date.now() < w.dayUntil, true, "a forecast from today: its first day is today");
  expect(w.dayUntil - w.dayFrom, 24 * 3600000, 'a day long');
}
var kept = web(true, forecast(yesterday)).Data.weather;
expect(!!kept && Date.now() >= kept.dayUntil, true, "a forecast kept from yesterday: its first day is over");

// Which TVs web/tv.js lets fall back: Tizen 2 and 3 only.
function plainOn(userAgent, tizen) {
  var window = {CONFIG: {}};
  if (tizen) window.tizen = {application: {getCurrentApplication: function () { return {appInfo: {id: 'HushScreen.Hushscreen'}}; }}};
  var sandbox = {
    window: window, navigator: {userAgent: userAgent, language: 'en-US'},
    document: {documentElement: {className: ''}, hidden: false},
    localStorage: {getItem: function () { return null; }, setItem: function () {}},
    setTimeout: function () {}, clearTimeout: function () {}, setInterval: function () { return 0; }, clearInterval: function () {},
    XMLHttpRequest: function () {}
  };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '..', 'web', 'tv.js'), 'utf8') + '\nthis.TV = TV;', sandbox, {filename: 'web/tv.js'});
  return sandbox.TV.plainWeather;
}
var UA = 'Mozilla/5.0 (SMART-TV; Linux; Tizen %s) AppleWebKit/537.36';
expect(plainOn(UA.replace('%s', '2.4'), true), true, 'Tizen 2.4 (2016)');
expect(plainOn(UA.replace('%s', '3.0'), true), true, 'Tizen 3.0 (2017)');
expect(plainOn(UA.replace('%s', '4.0'), true), false, 'Tizen 4.0 (2018)');
expect(plainOn(UA.replace('%s', '9.0'), true), false, 'Tizen 9.0');
expect(plainOn('Mozilla/5.0 (Windows NT 10.0) Chrome/120.0', false), false, 'a desktop browser');

if (failures) process.exit(1);
console.log('WebWeatherTest: all checks passed.');
