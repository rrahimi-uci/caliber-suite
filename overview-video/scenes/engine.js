/*
 * Deterministic timeline engine for the overview-video scenes.
 *
 * The renderer (../generate_video.py) loads scenes.html?scene=<id>, injects the
 * scene's narration word timings with window.__setCues(words, duration), then
 * calls window.__seek(t) once per output frame and takes a screenshot. Nothing
 * here uses wall-clock time, so a render is frame-exact and repeatable.
 *
 * Markup contract (on any element inside the active .scene):
 *   data-at="2.5"         appear 2.5 s into the scene
 *   data-cue="validate"   appear when the narration speaks this word
 *                         (case-insensitive, punctuation ignored); add
 *                         data-cue-n="2" for its second occurrence
 *   data-out / data-out-cue   same, for disappearing
 *   data-fx="up|fade|left|zoom|type|pop|draw"   entrance style (default up)
 *   <img data-clip="name" data-offset="0" data-rate="1">  footage, one extracted frame per output frame
 *   data-sync='[[t_or_cue, mark], ...]'   on a footage <img>: anchor points that keep the clip in step with
 *                         the narration. At each anchor's spoken word (or second) the clip reaches that mark
 *                         ("lookup", "valid-2", "done+1.5"); "word#2" is the word's second occurrence. Between
 *                         anchors the clip plays at real speed (faster only if it must, never slower) and then
 *                         holds its frame, so the picture waits for the voice instead of slowing down.
 *   data-zoom='[[t_or_cue, x, y, scale], ...]'  on a .camera element: pan/zoom keyframes, (x, y) centred;
 *                                               "@mark" keys a keyframe to a mark of the camera's clip;
 *                                               "word#2" is the word's second occurrence
 *   data-count-to="42"    a number that counts up over 1 s after it appears
 */
(function () {
  "use strict";
  var words = [];
  var duration = 10;

  function norm(s) {
    return String(s || "").toLowerCase().replace(/[^a-z0-9%\-]/g, "");
  }

  function cueTime(cue, n) {
    if (cue === undefined || cue === null || cue === "") return null;
    if (/^-?[0-9.]+$/.test(String(cue))) return parseFloat(cue);
    var want = norm(cue);
    var seen = 0;
    var target = parseInt(n || "1", 10);
    for (var i = 0; i < words.length; i++) {
      if (norm(words[i].text) === want || norm(words[i].text).indexOf(want) === 0) {
        seen += 1;
        if (seen === target) return words[i].start;
      }
    }
    console.warn("cue not found: " + cue);
    return null;
  }

  function timeOf(el, attrAt, attrCue, attrN) {
    var at = el.getAttribute(attrAt);
    if (at !== null) return parseFloat(at);
    var cue = el.getAttribute(attrCue);
    if (cue !== null) {
      var off = parseFloat(el.getAttribute("data-cue-offset") || "0");
      var t = cueTime(cue, el.getAttribute(attrN));
      return t === null ? null : t + off;
    }
    return null;
  }

  function ease(x) {
    x = Math.max(0, Math.min(1, x));
    return 1 - Math.pow(1 - x, 3);
  }

  function applyFx(el, p, fx) {
    var e = ease(p);
    switch (fx) {
      case "fade":
        el.style.opacity = e;
        el.style.transform = "";
        break;
      case "left":
        el.style.opacity = e;
        el.style.transform = "translateX(" + (1 - e) * -60 + "px)";
        break;
      case "zoom":
        el.style.opacity = e;
        el.style.transform = "scale(" + (0.85 + 0.15 * e) + ")";
        break;
      case "pop":
        var s = p < 1 ? 0.6 + 0.5 * e - 0.1 * Math.sin(Math.PI * e) : 1;
        el.style.opacity = Math.min(1, p * 3);
        el.style.transform = "scale(" + s + ")";
        break;
      case "draw":
        el.style.opacity = 1;
        el.style.clipPath = "inset(0 " + (1 - e) * 100 + "% 0 0)";
        break;
      case "type":
        var full = el.getAttribute("data-full");
        if (full === null) {
          full = el.textContent;
          el.setAttribute("data-full", full);
        }
        var cps = parseFloat(el.getAttribute("data-cps") || "38");
        el.style.opacity = p > 0 ? 1 : 0;
        el.textContent = full.slice(0, Math.floor(el.__elapsed * cps));
        break;
      default:
        el.style.opacity = e;
        el.style.transform = "translateY(" + (1 - e) * 36 + "px)";
    }
  }

  // Footage is played from frames the renderer extracted beforehand
  // (output/build/frames/<clip>/NNNNN.jpg plus meta.json), so every output
  // frame shows exactly the source frame its time calls for. Headless
  // Chromium cannot decode H.264 and seeks compressed video imprecisely.
  var FRAMES_ROOT = "../output/build/frames/";

  // A clip name is only ever a plain file-name segment ("ask-first"); anything else is
  // refused, so a data-clip value can never become a path or URL of its own.
  function clipName(img) {
    var name = img.getAttribute("data-clip") || "";
    return /^[a-z0-9][a-z0-9-]*$/.test(name) ? name : null;
  }

  // data-offset / data-until accept a number of seconds or the name of a mark
  // the capture script recorded (e.g. "sent", "done"), optionally shifted ("done+1.5", "valid-2").
  function clipTime(meta, value, fallback) {
    if (value === null || value === undefined || value === "") return fallback;
    value = String(value);
    if (/^-?[0-9.]+$/.test(value)) return parseFloat(value);
    var parts = /^(.*?)([+-][0-9.]+)?$/.exec(value);
    var base = meta.marks && meta.marks[parts[1]];
    if (base === undefined) {
      console.warn("unknown clip mark: " + value);
      return fallback;
    }
    return Math.max(0, base + (parts[2] ? parseFloat(parts[2]) : 0));
  }

  // data-sync anchors as [{s: scene seconds, c: clip seconds}], in scene order.
  function syncAnchors(img) {
    var raw = img.getAttribute("data-sync");
    if (!raw || !img.__meta) return null;
    var list;
    try {
      list = JSON.parse(raw);
    } catch (e) {
      return null;
    }
    var pts = [];
    list.forEach(function (a) {
      var key = String(a[0]).split("#");
      var s = cueTime(key[0], key[1]);
      var c = clipTime(img.__meta, a[1], null);
      if (s !== null && c !== null) pts.push({ s: s, c: c });
    });
    pts.sort(function (a, b) {
      return a.s - b.s;
    });
    return pts.length ? pts : null;
  }

  function syncRate(a, b) {
    return Math.max(1, (b.c - a.c) / Math.max(0.05, b.s - a.s));
  }

  function syncLocal(pts, t, until) {
    if (t <= pts[0].s) return pts[0].c;
    for (var i = 0; i < pts.length - 1; i++) {
      var a = pts[i],
        b = pts[i + 1];
      if (t < b.s) return a.c + Math.min(b.c - a.c, (t - a.s) * syncRate(a, b));
    }
    var last = pts[pts.length - 1];
    var v = last.c + (t - last.s);
    return until !== null ? Math.min(v, until) : v;
  }

  function syncSceneTime(pts, c) {
    if (c <= pts[0].c) return pts[0].s;
    for (var i = 0; i < pts.length - 1; i++) {
      var a = pts[i],
        b = pts[i + 1];
      if (c <= b.c) return a.s + (c - a.c) / syncRate(a, b);
    }
    var last = pts[pts.length - 1];
    return last.s + (c - last.c);
  }

  // How scene time maps onto a clip's own time: local = (t - start) * rate + offset.
  function clipMapping(img) {
    var meta = img.__meta;
    var start = timeOf(img, "data-at", "data-cue", "data-cue-n") || 0;
    var end = timeOf(img, "data-out", "data-out-cue", "data-out-cue-n");
    if (end === null) end = duration;
    var offset = clipTime(meta, img.getAttribute("data-offset"), 0);
    var until = clipTime(meta, img.getAttribute("data-until"), null);
    var rate = parseFloat(img.getAttribute("data-rate") || "1");
    var sync = syncAnchors(img);
    if (sync) return { start: start, end: end, offset: offset, until: until, rate: 1, sync: sync };
    if (until !== null) {
      // Fit the clip segment [offset, until] to the time the image is on screen,
      // ending a little early so its last frame holds briefly.
      rate = Math.max(0.5, Math.min(4, (until - offset) / Math.max(1, end - start - 0.6)));
    }
    return { start: start, end: end, offset: offset, until: until, rate: rate };
  }

  // Scene time at which the clip in `cameraEl` reaches its mark (e.g. "@draft", "@steps+0.5").
  function markTime(cameraEl, key) {
    var img = cameraEl.querySelector("img[data-clip]");
    if (!img || !img.__meta) return null;
    var m = clipMapping(img);
    var at = clipTime(img.__meta, key.slice(1), null);
    if (at === null) return null;
    if (m.sync) return syncSceneTime(m.sync, at);
    return m.start + (at - m.offset) / m.rate;
  }

  function clipFrame(img, t) {
    var meta = img.__meta;
    if (!meta) return Promise.resolve();
    var m = clipMapping(img);
    var start = m.start,
      end = m.end,
      offset = m.offset,
      until = m.until,
      rate = m.rate;
    var local = m.sync ? syncLocal(m.sync, t, until) : Math.max(0, (t - start) * rate + offset);
    if (until !== null) local = Math.min(local, until);
    var n = Math.min(meta.count, Math.max(1, Math.floor(local * meta.fps) + 1));
    var host = img.closest(".footage");
    var ff = host && host.querySelector(".ff");
    if (ff) {
      var fast = (meta.fast_forward || []).some(function (r) {
        return local >= r[0] && local <= r[1];
      });
      ff.style.opacity = fast && t >= start && t < end ? 1 : 0;
    }
    var name = clipName(img);
    if (name === null) return Promise.resolve();
    var src = FRAMES_ROOT + encodeURIComponent(name) + "/" + String(n).padStart(5, "0") + ".jpg";
    if (img.__src === src) return Promise.resolve();
    img.__src = src;
    img.src = src;
    return img.decode().catch(function () {});
  }

  function camera(el, t) {
    var frames;
    try {
      frames = JSON.parse(el.getAttribute("data-zoom"));
    } catch (e) {
      return;
    }
    var pts = frames
      .map(function (f) {
        var key = String(f[0]).split("#");
        var at = key[0].charAt(0) === "@" ? markTime(el, String(f[0])) : cueTime(key[0], key[1]);
        return { t: at === null ? 0 : at, x: f[1], y: f[2], s: f[3] };
      })
      .sort(function (a, b) {
        return a.t - b.t;
      });
    var cur = pts[0];
    var nxt = null;
    for (var i = 0; i < pts.length; i++) {
      if (pts[i].t <= t) cur = pts[i];
      else {
        nxt = pts[i];
        break;
      }
    }
    var x = cur.x,
      y = cur.y,
      s = cur.s;
    // Each keyframe is reached by a 0.9 s eased move that starts at its time.
    var prev = null;
    for (var j = 0; j < pts.length; j++) if (pts[j].t <= t) prev = j;
    if (prev !== null && prev > 0) {
      var a = pts[prev - 1],
        b = pts[prev];
      var p = ease((t - b.t) / 0.9);
      x = a.x + (b.x - a.x) * p;
      y = a.y + (b.y - a.y) * p;
      s = a.s + (b.s - a.s) * p;
    }
    // (x, y) is the point of the footage, in 0..1, that sits at the centre of the frame; s is the zoom.
    // Centring (rather than zooming about the point) lets a panel at the edge of the app fill the frame.
    var w = el.offsetWidth || 1920,
      h = el.offsetHeight || 1080;
    el.style.transformOrigin = "0 0";
    el.style.transform =
      "translate(" + (w * 0.5 - x * w * s) + "px," + (h * 0.5 - y * h * s) + "px) scale(" + s + ")";
    void nxt;
  }

  window.__setCues = function (w, d) {
    words = w || [];
    duration = d || duration;
  };

  window.__seek = async function (t) {
    var scene = document.querySelector(".scene.active");
    if (!scene) return;
    scene.querySelectorAll("[data-at],[data-cue]").forEach(function (el) {
      var tin = timeOf(el, "data-at", "data-cue", "data-cue-n");
      var tout = timeOf(el, "data-out", "data-out-cue", "data-out-cue-n");
      var fx = el.getAttribute("data-fx") || "up";
      var dur = parseFloat(el.getAttribute("data-dur") || (fx === "draw" ? "1.2" : "0.7"));
      if (tin === null) tin = 0;
      el.__elapsed = Math.max(0, t - tin);
      var p = (t - tin) / dur;
      if (t < tin) {
        el.style.opacity = 0;
        if (fx === "type") el.textContent = "";
        return;
      }
      applyFx(el, Math.min(1, p), fx);
      if (tout !== null && t >= tout) {
        el.style.opacity = Math.max(0, 1 - (t - tout) / 0.4);
      }
      var countTo = el.getAttribute("data-count-to");
      if (countTo !== null) {
        var dec = parseInt(el.getAttribute("data-decimals") || "0", 10);
        var v = parseFloat(countTo) * ease((t - tin) / 1.0);
        el.textContent = (el.getAttribute("data-prefix") || "") + v.toFixed(dec) + (el.getAttribute("data-suffix") || "");
      }
    });
    scene.querySelectorAll(".camera[data-zoom]").forEach(function (el) {
      camera(el, t);
    });
    var clips = scene.querySelectorAll("img[data-clip]");
    for (var i = 0; i < clips.length; i++) await clipFrame(clips[i], t);
    var bar = document.querySelector(".progress-fill");
    if (bar && window.__progress) bar.style.width = window.__progress(t) * 100 + "%";
    // Fade through the background colour at both ends of every scene, so the
    // concatenated scenes read as deliberate cuts rather than jumps.
    var fader = document.getElementById("fader");
    if (fader) {
      var fin = window.__fadeIn === undefined ? 0.3 : window.__fadeIn;
      var fout = window.__fadeOut === undefined ? 0.3 : window.__fadeOut;
      var a = 0;
      if (fin > 0 && t < fin) a = 1 - t / fin;
      if (fout > 0 && t > duration - fout) a = Math.max(a, (t - (duration - fout)) / fout);
      fader.style.opacity = Math.max(0, Math.min(1, a));
    }
  };

  window.__ready = async function () {
    var clips = document.querySelectorAll(".scene.active img[data-clip]");
    await Promise.all(
      Array.prototype.map.call(clips, function (img) {
        var name = clipName(img);
        if (name === null) {
          console.warn("ignored a clip with an invalid name");
          return Promise.resolve();
        }
        return fetch(FRAMES_ROOT + encodeURIComponent(name) + "/meta.json")
          .then(function (r) {
            if (!r.ok) throw new Error("missing");
            return r.json();
          })
          .then(function (meta) {
            img.__meta = meta;
          })
          .catch(function () {
            // A clip that has not been recorded yet renders as a labelled
            // placeholder, so the rest of the video can still be reviewed.
            var host = img.closest(".footage");
            if (host) {
              host.classList.add("missing");
              host.setAttribute("data-missing", name);
            }
          });
      })
    );
    if (document.fonts && document.fonts.ready) await document.fonts.ready;
    return true;
  };

  // ?scene=<id> activates one scene; ?preview=1 plays it in real time.
  document.addEventListener("DOMContentLoaded", function () {
    var params = new URLSearchParams(location.search);
    var id = params.get("scene");
    var scenes = document.querySelectorAll(".scene");
    scenes.forEach(function (s) {
      s.classList.toggle("active", s.id === id || (!id && s === scenes[0]));
    });
    if (params.get("preview")) {
      window.__ready().then(function () {
        var t0 = performance.now();
        (function loop() {
          window.__seek((performance.now() - t0) / 1000).then(function () {
            requestAnimationFrame(loop);
          });
        })();
      });
    }
  });
})();
