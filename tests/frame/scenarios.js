/*
 * The scenarios of the browser test (tests/web_frame_test.py), one per page load (?scenario=...), on the stand-in TV
 * of standin.js. Writes its results into <pre id="results">, ending with a RESULT line.
 */
(function () {
  'use strict';
  var S = window.TVSIM, lines = [], fails = 0;
  function expect(ok, label) { lines.push((ok ? 'ok   ' : 'FAIL ') + label); if (!ok) fails++; }
  function backsFrom(t) { return S.backs.filter(function (b) { return b >= t; }); }
  function powerKeys() { return S.keys.filter(function (k) { return k.key === 'KEY_POWER'; }); }
  function bedtimeOn() { return (' ' + document.getElementById('bedtime').className + ' ').indexOf(' on ') >= 0; }
  function until(h, m, s) {
    var d = new Date(S.now), t = new Date(d.getFullYear(), d.getMonth(), d.getDate(), h, m, s || 0).getTime();
    if (t < S.now) t += 24 * 3600000;
    S.run(t - S.now);
  }

  var SCENARIOS = {
    'start-guard': function () {
      S.run(2000);
      var t = S.now;
      S.smartHub();   // Smart Hub comes up over Hushscreen right after power-on, no key pressed
      S.run(4000);
      var b = backsFrom(t);
      expect(b.length === 1 && !S.hidden, 'Smart Hub over Hushscreen at power-on: back once (' + b.length + ')');
      expect(b.length > 0 && b[0] - t <= 1500, 'within 1.5 s (' + (b[0] - t) + ' ms)');
    },
    'home-press': function () {
      S.run(40000);   // the start guard is over
      var t = S.now;
      S.smartHub();   // Home pressed on Hushscreen
      S.run(6000);
      var b = backsFrom(t);
      expect(b.length === 1 && !S.hidden, 'Home on Hushscreen: Smart Hub, then Hushscreen again (' + b.length + ')');
      expect(b.length > 0 && b[0] - t <= 1600, 'about a second later (' + (b[0] - t) + ' ms)');
    },
    'netflix-button': function () {
      S.run(40000);
      S.appButton('org.tizen.netflix-app');   // the remote's Netflix button, no key in Hushscreen
      S.run(30000);
      expect(S.backs.length === 0 && S.hidden, "the remote's Netflix button: Netflix stays (" + S.backs.length + ' comebacks)');
    },
    'app-at-start': function () {
      S.run(3000);
      S.appButton('rJeHak5zRg.Spotify');   // an app opened right after power-on (by a phone, say)
      S.run(30000);
      expect(S.backs.length === 0 && S.hidden, 'an app in front during the start guard stays (' + S.backs.length + ')');
    },
    'server-silent': function () {
      S.run(40000);
      S.serverUp = false;   // the TV's server doesn't answer
      S.smartHub();
      S.run(15000);
      expect(S.backs.length === 0, "Home while the TV's server is silent: nothing is forced (" + S.backs.length + ')');
    },
    'stubborn': function () {
      S.stubborn = true;   // Smart Hub covers Hushscreen again every time it comes back
      S.run(1000);
      S.smartHub();
      S.run(120000);
      expect(S.backs.length >= 1 && S.backs.length <= 4, 'the start guard tries at most 4 times, no endless loop (' + S.backs.length + ')');
    },
    'bedtime': function () {
      S.run(8000);
      var pairing = S.sockets.length, keysBefore = S.keys.length;
      expect(pairing === 1 && keysBefore === 0, 'at the start: one pairing connection, no key sent (' + pairing + ', ' + keysBefore + ')');
      S.key(13);
      S.appButton('rJeHak5zRg.Spotify');   // listening to Spotify, opened from the shelf
      until(21, 30, 3);
      expect(bedtimeOn(), 'at 21:30 the goodnight message shows');
      expect(!S.hidden && S.backs.length === 1, 'over the app: Hushscreen came to the front (' + S.backs.length + ')');
      until(21, 30, 13);
      var off = powerKeys();
      expect(off.length === 1 && S.power === 'standby', '10 s later the TV turns off (' + off.length + ' KEY_POWER)');
      expect(off.length === 1 && off[0].at >= new Date(S.now).setHours(21, 30, 10, 0) && off[0].at < new Date(S.now).setHours(21, 30, 13, 0),
        'at 21:30:10 to 21:30:12 (' + (off[0] ? S.time(off[0].at) : '-') + ')');
      var backs = S.backs.length;
      S.smartHub();
      S.run(10 * 60000);
      expect(powerKeys().length === 1, 'only once (' + powerKeys().length + ')');
      expect(S.backs.length === backs, 'nothing comes to the front while the TV goes off (' + (S.backs.length - backs) + ')');
    },
    'bedtime-tv-off': function () {
      S.run(15 * 60000);   // the TV is in standby all along, the page still running
      expect(!bedtimeOn(), 'no message on a TV that is off');
      expect(powerKeys().length === 0 && S.power === 'standby', 'and no KEY_POWER, which would turn it on (' + powerKeys().length + ')');
    },
    'midnight': function () {
      until(0, 2, 0);   // bedtime 23:58, off 180 s later: 00:01, the next day
      var off = powerKeys();
      expect(off.length === 1, 'bedtime 23:58 + 3 minutes: off after midnight (' + off.length + ')');
      expect(off.length === 1 && S.time(off[0].at) >= '00:01:00' && S.time(off[0].at) < '00:01:03', 'at 00:01 (' + (off[0] ? S.time(off[0].at) : '-') + ')');
    },
    'wake': function () {
      until(6, 45, 0);
      expect(S.volumes.length === 0, 'nothing while the TV sleeps');
      S.power = 'on';
      S.smartHub();   // the TV comes on; Smart Hub comes up over Hushscreen
      S.run(8000);
      expect(S.volumes.length === 1 && S.volumes[0].volume === 15, 'the TV comes on in the morning: volume 15 (' + JSON.stringify(S.volumes) + ')');
      expect(backsFrom(S.now - 8000).length >= 1 && !S.hidden, 'and Hushscreen in front');
      S.power = 'standby'; S.run(10000); S.power = 'on'; S.run(5000);
      expect(S.volumes.length === 1, 'the volume only once a morning (' + S.volumes.length + ')');
    },
    'flaky': function () {
      S.run(40000);
      S.serverUp = false; S.run(3000); S.serverUp = true;   // a few missed answers while the TV is on
      S.run(15000);
      expect(S.volumes.length === 0 && S.backs.length === 0, 'missed answers are not a TV coming on (' + S.volumes.length + ' volume, ' + S.backs.length + ' comebacks)');
    },

    // Live TV and HDMI (Samsung's viewer, which Smart Hub doesn't list) are not Smart Hub, and neither is a server
    // that can't tell.
    'hdmi-cec': function () {
      S.run(40000);   // the start guard is over; Home Settings > Home button is Hushscreen
      S.setFront('org.tizen.tv-viewer');   // a console turns on and HDMI-CEC switches the input, or the Source key
      S.run(30000);
      expect(S.backs.length === 0 && S.hidden, 'HDMI or Live TV over Hushscreen without a key: it stays (' + S.backs.length + ' comebacks)');
    },
    'hdmi-at-start': function () {
      S.run(1000);
      S.setFront('org.tizen.tv-viewer');   // the TV comes on straight into an HDMI source (CEC)
      S.run(30000);
      expect(S.backs.length === 0 && S.hidden, 'the TV on into HDMI during the start guard: it stays (' + S.backs.length + ' comebacks)');
    },
    'stall-hdmi': function () {
      S.run(40000);
      S.key(37); S.appButton('org.tizen.tv-viewer');   // Live TV or HDMI opened from Hushscreen's own drawer
      S.run(60000);
      var b = S.backs.length;
      S.freeze(25000);   // the hidden page's timers stall for 25 s (a busy TV); the TV stays on
      S.run(10000);
      expect(S.hidden && S.backs.length === b, 'HDMI opened from Hushscreen, then a timer stall: HDMI stays (' + (S.backs.length - b) + ' comebacks)');
    },
    'hub-slow-server': function () {
      S.run(1000);
      S.serverUp = false;   // the TV's server is still starting at power-on
      S.smartHub();   // and Smart Hub comes up over Hushscreen
      S.run(8000);
      expect(S.backs.length === 0, 'nothing forced while the server is silent (' + S.backs.length + ')');
      S.serverUp = true;
      S.run(8000);
      expect(S.backs.length === 1 && !S.hidden, 'once it answers, still in the start guard: back over Smart Hub (' + S.backs.length + ')');
    },
    'home-view': function () {
      S.run(40000);
      S.serverUp = false;   // the server can't tell, but this TV has Smart Hub's own view (Tizen 9)
      S.homeView = true;
      S.smartHub();
      S.run(10000);   // each silent question waits out its 1.5 s
      expect(S.backs.length === 1 && !S.hidden, "Smart Hub's view running is a sign of Smart Hub: back (" + S.backs.length + ')');
    },
    'netflix-at-boot': function () {
      S.run(1000);
      S.serverUp = false;   // the TV's server is still starting at power-on
      S.appButton('org.tizen.netflix-app');   // the TV was turned on with the remote's Netflix button
      S.run(10000);
      S.serverUp = true;
      S.run(30000);
      expect(S.hidden && S.backs.length === 0, 'Netflix at power-on while the server is silent: it stays (' + S.backs.length + ' comebacks)');
    },

    // Bedtime's KEY_POWER only follows a message this page showed in time, never a page or a TV that started late.
    'late-start': function () {
      S.run(15000);   // the page starts at 21:36 (the TV just turned on, or the page reloaded); bedtime 21:30, off 10 s later
      expect(bedtimeOn(), 'a page started at 21:36 still shows the goodnight message');
      expect(powerKeys().length === 0, 'but does not turn the TV off (' + powerKeys().length + ' KEY_POWER)');
      S.run(30 * 60000);
      expect(powerKeys().length === 0 && S.power === 'on', 'nor later that night (' + powerKeys().length + ' KEY_POWER)');
    },
    'standby-silent': function () {
      until(21, 45, 0);   // in standby through bedtime, the TV's server not answering at all
      expect(!bedtimeOn() && powerKeys().length === 0, 'standby, the server silent: no message, no KEY_POWER (' + powerKeys().length + ')');
      S.power = 'on'; S.serverUp = true;   // someone turns the TV on at 21:45, inside the half hour the off is tried
      S.run(60000);
      expect(powerKeys().length === 0 && S.power === 'on', 'turned on at 21:45: it stays on (' + powerKeys().length + ' KEY_POWER)');
    },

    // The TV coming on: a long gap with the TV in standby before it, never a short stall while it plays.
    'stall-netflix': function () {
      S.run(40000);
      S.key(13); S.appButton('org.tizen.netflix-app');   // watching Netflix from 07:00, opened from the shelf
      S.run(60000);
      S.freeze(25000);   // the hidden page's timers stall for 25 s; the TV stays on
      S.run(10000);
      expect(S.volumes.length === 0, 'the TV on all along: no morning volume in the middle of a film (' + JSON.stringify(S.volumes) + ')');
      expect(S.hidden && S.backs.length === 0, 'and Netflix stays (' + S.backs.length + ' comebacks)');
    },
    'gap-wake': function () {
      S.run(40000);
      S.power = 'standby';
      S.run(1000);   // one standby reading, then the TV freezes the page
      S.freeze(30 * 60000);
      S.power = 'on'; S.serverUp = false;   // the TV's server is still starting when the first tick comes
      S.run(1600);
      S.serverUp = true;
      S.smartHub();
      S.run(10000);
      expect(S.volumes.length === 1, 'woke after a frozen night: the morning volume (' + JSON.stringify(S.volumes) + ')');
      expect(!S.hidden, 'and Hushscreen in front over Smart Hub');
    },

    // today_weather=: the weather card's degrees, and only today's forecast.
    'today-weather': function () {
      S.run(5000);
      var line = document.querySelector('#clock .today').textContent;
      expect(line.indexOf('51°–71°') >= 0 && line.indexOf('20%') >= 0, 'today in °F, as the card shows it (' + line + ')');
      until(0, 1, 0);
      line = document.querySelector('#clock .today').textContent;
      expect(line === '', "past midnight, yesterday's forecast is not today's (" + line + ')');
    },

    // Opened again from outside (the computer's watcher over SDB, which can't tell Netflix from Smart Hub).
    'reopen-over-app': function () {
      S.run(40000);
      S.appButton('org.tizen.netflix-app');   // the remote's Netflix button, no key in Hushscreen
      S.run(5000);
      S.relaunch();
      S.run(10000);
      expect(S.hidden && S.backs.length === 0, 'opened again while Netflix plays: Netflix stays (' + S.backs.length + ' comebacks)');
    },
    'reopen-over-hub': function () {
      S.run(40000);
      S.smartHub();   // Home pressed on Hushscreen; Home button set to the TV's home screen here, so it stays
      S.run(5000);
      expect(S.hidden && S.backs.length === 0, 'Smart Hub stays while the Home button is the TV\'s (' + S.backs.length + ')');
      S.relaunch();
      S.run(5000);
      expect(!S.hidden && S.backs.length === 1, 'opened again over Smart Hub: Hushscreen to the front (' + S.backs.length + ')');
    }
  };

  function report() {
    var pre = document.createElement('pre');
    pre.id = 'results';
    S.log.forEach(function (l) { lines.push('FAIL ' + l); fails++; });
    pre.textContent = '[' + S.scenario + ']\n' + lines.join('\n') + '\nRESULT: ' + (fails ? 'FAIL' : 'PASS') + '\n';
    document.body.appendChild(pre);
  }

  window.addEventListener('load', function () {
    var run = SCENARIOS[S.scenario];
    if (!run) { lines.push('FAIL no scenario ' + S.scenario); fails++; }
    else { try { run(); } catch (e) { lines.push('FAIL threw: ' + e + ' ' + (e.stack || '')); fails++; } }
    report();
  });
  window.FRAME_SCENARIOS = Object.keys(SCENARIOS);
})();
