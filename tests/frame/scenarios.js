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
      S.smartHub();   // Smart Hub comes up over Framely right after power-on, no key pressed
      S.run(4000);
      var b = backsFrom(t);
      expect(b.length === 1 && !S.hidden, 'Smart Hub over Framely at power-on: back once (' + b.length + ')');
      expect(b.length > 0 && b[0] - t <= 1500, 'within 1.5 s (' + (b[0] - t) + ' ms)');
    },
    'home-press': function () {
      S.run(40000);   // the start guard is over
      var t = S.now;
      S.smartHub();   // Home pressed on Framely
      S.run(6000);
      var b = backsFrom(t);
      expect(b.length === 1 && !S.hidden, 'Home on Framely: Smart Hub, then Framely again (' + b.length + ')');
      expect(b.length > 0 && b[0] - t <= 1600, 'about a second later (' + (b[0] - t) + ' ms)');
    },
    'netflix-button': function () {
      S.run(40000);
      S.appButton('org.tizen.netflix-app');   // the remote's Netflix button, no key in Framely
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
      S.stubborn = true;   // Smart Hub covers Framely again every time it comes back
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
      expect(!S.hidden && S.backs.length === 1, 'over the app: Framely came to the front (' + S.backs.length + ')');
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
      S.smartHub();   // the TV comes on; Smart Hub comes up over Framely
      S.run(8000);
      expect(S.volumes.length === 1 && S.volumes[0].volume === 15, 'the TV comes on in the morning: volume 15 (' + JSON.stringify(S.volumes) + ')');
      expect(backsFrom(S.now - 8000).length >= 1 && !S.hidden, 'and Framely in front');
      S.power = 'standby'; S.run(10000); S.power = 'on'; S.run(5000);
      expect(S.volumes.length === 1, 'the volume only once a morning (' + S.volumes.length + ')');
    },
    'flaky': function () {
      S.run(40000);
      S.serverUp = false; S.run(3000); S.serverUp = true;   // a few missed answers while the TV is on
      S.run(15000);
      expect(S.volumes.length === 0 && S.backs.length === 0, 'missed answers are not a TV coming on (' + S.volumes.length + ' volume, ' + S.backs.length + ' comebacks)');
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
