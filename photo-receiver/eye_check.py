#!/usr/bin/env python3
"""
撮った写真の中からモデルの目を見つけられるか、何秒かかるかを、iPhoneで測るだけのプログラム。写真もカメラも変えない。

顔を探す部品（約13MB）を、初めて使う時だけネットから取り込み、同じ場所の eye_parts/ に残す。次からは電波がなくても動く。
写真は外へ送らない。全部、このiPhoneの中で調べる。

使い方（iPhoneの a-Shell。カメラリモコンは止めておく）:
  python3 ~/Documents/eye_check.py
3秒ほどで画面が開く。同じ場所の remote_photos/（リモコンで★を付けた写真）と received_photos/ の新しい写真か、
iPhoneの「写真」から選んだ写真を調べる。結果は画面からコピーでき、同じ場所の eye_check_log.txt にも残る。
"""

import argparse
import hashlib
import io
import json
import os
import ssl
import tarfile
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
PARTS = HERE / "eye_parts"
LOG_FILE = HERE / "eye_check_log.txt"
PORT = 8766                 # リモコン（8765）とは別にする
MAX_PHOTOS = 12
MODELS = "https://storage.googleapis.com/mediapipe-models/"
# 取り込むもの: (アドレス, 中身の控え（sha256）, 残すファイルの名前か、まとめたファイルの中から取り出す名前)
SOURCES = (
    ("https://registry.npmjs.org/@mediapipe/tasks-vision/-/tasks-vision-0.10.14.tgz", "3122ba7a70d414ffbb3a1bd194c370594a1bf1c90e467c375a5b8bd25be2c004",
     ("vision_bundle.mjs", "wasm/vision_wasm_internal.js", "wasm/vision_wasm_internal.wasm")),
    (MODELS + "face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite", "b4578f35940bf5a1a655214a1cce5cab13eba73c1297cd78e1a04c2380b0152f", "face.tflite"),
    (MODELS + "face_landmarker/face_landmarker/float16/1/face_landmarker.task", "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff", "eyes.task"),
)
KINDS = {".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm"}
ready = {"done": False, "text": "部品を確かめています", "failed": False}


def fetch_parts():
    """まだない部品を取り込む。中身が控えと違えば使わない。"""
    ready.update(done=False, failed=False)
    try:
        for number, (address, check, names) in enumerate(SOURCES, 1):
            wanted = names if isinstance(names, tuple) else (names,)
            files = [PARTS / Path(name).name for name in wanted]
            if all(file.exists() for file in files):
                continue
            data = io.BytesIO()
            with urllib.request.urlopen(address, timeout=30, context=ssl.create_default_context()) as answer:
                total = int(answer.headers.get("Content-Length") or 0)
                while piece := answer.read(256 * 1024):
                    data.write(piece)
                    ready["text"] = (f"部品を取り込んでいます（{number}/{len(SOURCES)}、{data.tell() / 1e6:.1f}"
                                     + (f"/{total / 1e6:.1f}" if total else "") + "MB）")
            data = data.getvalue()
            if hashlib.sha256(data).hexdigest() != check:
                raise ValueError("取り込んだ部品の中身が違います")
            if isinstance(names, tuple):
                with tarfile.open(fileobj=io.BytesIO(data)) as box:
                    found = [box.extractfile("package/" + name).read() for name in names]
            else:
                found = [data]
            PARTS.mkdir(exist_ok=True)
            for file, body in zip(files, found):        # 書いている途中で落ちても、半端なファイルを使わない
                draft = file.with_name(file.name + ".new")
                draft.write_bytes(body)
                os.replace(draft, file)
        ready.update(done=True, text="部品はそろっています")
    except (OSError, ValueError, KeyError, tarfile.TarError) as err:
        ready.update(failed=True, text=f"部品を取り込めませんでした（{type(err).__name__}: {err}）")
    print(ready["text"], flush=True)


def find_photos() -> list:
    """調べる写真。新しい順。★の写真には、撮った時のピント枠の場所も付ける。"""
    spots = {}
    try:
        kept = json.loads((HERE / "remote_photos" / "index.json").read_text("utf-8"))
        spots = {number + ".jpg": info.get("spot") for number, info in kept.items()}
    except (OSError, ValueError, AttributeError):
        pass
    files = [file for folder in ("remote_photos", "received_photos") for file in (HERE / folder).rglob("*")
             if file.suffix.lower() in (".jpg", ".jpeg") and file.is_file()]
    files.sort(key=lambda file: file.stat().st_mtime, reverse=True)
    return [(file, spots.get(file.name) if file.parent.name == "remote_photos" else None) for file in files[:MAX_PHOTOS]]


PAGE = r"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>瞳テスト</title><style>
  * { box-sizing:border-box; }
  body { margin:0 auto; max-width:560px; padding:max(16px,env(safe-area-inset-top)) 16px calc(32px + env(safe-area-inset-bottom)); background:#111; color:#fff;
    font:16px/1.6 -apple-system,"Hiragino Sans",sans-serif; }
  h1 { margin:0 0 4px; font-size:20px; } p { margin:0 0 12px; } .sub { color:#c8c8cc; font-size:14px; }
  button, .file { display:block; width:100%; min-height:48px; margin:0 0 10px; padding:10px 14px; border:0; border-radius:14px; background:#3a3a3c; color:#fff;
    font:inherit; font-weight:600; text-align:center; }
  .file input { position:absolute; opacity:0; width:1px; height:1px; }
  .file:focus-within, button:focus-visible { outline:3px solid #fff; }
  .main { background:#ffe11a; color:#201c00; } button:disabled { opacity:.4; }
  #state { padding:10px 14px; border-radius:12px; background:#2a2a2c; }
  section { margin:0 0 16px; padding:12px; border-radius:16px; background:#1c1c1e; }
  section h2 { margin:0 0 8px; font-size:15px; }
  canvas { display:block; width:100%; border-radius:8px; background:#000; }
  .eyes { display:grid; grid-template-columns:repeat(auto-fit,minmax(90px,1fr)); gap:8px; margin:8px 0; }
  figure { margin:0; } figcaption { font-size:12px; color:#c8c8cc; text-align:center; }
  .ask { display:grid; grid-template-columns:6.5em 1fr 1fr; gap:8px; align-items:center; margin-top:8px; font-size:14px; }
  .ask button { min-height:44px; margin:0; padding:4px; font-size:14px; } .ask .on { background:#ffe11a; color:#201c00; }
  textarea { display:block; width:100%; height:220px; margin:0 0 10px; padding:10px; border:0; border-radius:12px; background:#000; color:#fff; font:13px/1.5 ui-monospace,monospace; }
</style></head><body>
<h1>瞳テスト</h1><p class="sub">写真からモデルの目を探し、見つかるか、何秒かかるかを測ります。写真は外へ送りません。</p>
<p id="state" role="status">準備しています</p>
<button id="retry" hidden>もう一度取り込む</button>
<button id="go" class="main" hidden></button>
<label class="file" id="pickBox" hidden><span>iPhoneの「写真」から選んで調べる</span><input id="pick" type="file" accept="image/*" multiple></label>
<div id="list"></div>
<div id="end" hidden><p>写真ごとの質問に答えると、下の結果に入ります。分からないものは、そのままで構いません。</p>
<textarea id="text" readonly aria-label="テスト結果"></textarea><button id="copy" class="main">結果をコピー</button></div>
<script type="module">
const $ = id => document.getElementById(id), say = text => { $('state').textContent = text; };
const wait = ms => new Promise(done => setTimeout(done, ms));
const MAX = 12, now = () => performance.now();
let kit = null, files = null, photos = [], rows = [], loadMs = {}, cpu = null, busy = false;

// ===== 準備 =====
async function prepare() {
  $('retry').hidden = true;
  for (;;) {
    const state = await (await fetch('/api/ready', { cache: 'no-store' })).json();
    say(state.text);
    if (state.failed) { $('retry').hidden = false; return; }
    if (state.done) break;
    await wait(500);
  }
  photos = await (await fetch('/api/photos', { cache: 'no-store' })).json();
  say(photos.length ? '準備ができました' : 'このiPhoneの中に、調べられる写真がありません。「写真」から選んでください。');
  $('go').hidden = !photos.length;
  $('go').textContent = 'リモコンの新しい写真 ' + photos.length + '枚を調べる';
  $('pickBox').hidden = false;
}
$('retry').onclick = async () => { await fetch('/api/again', { method: 'POST' }); prepare(); };
async function load(delegate) {
  const began = now();
  const { FaceDetector, FaceLandmarker } = kit ||= await import('/parts/vision_bundle.mjs');
  files ||= { wasmLoaderPath: '/parts/vision_wasm_internal.js', wasmBinaryPath: '/parts/vision_wasm_internal.wasm' };
  const face = await FaceDetector.createFromOptions(files, { baseOptions: { modelAssetPath: '/parts/face.tflite', delegate }, runningMode: 'IMAGE', minDetectionConfidence: .4 });
  const eyes = await FaceLandmarker.createFromOptions(files, { baseOptions: { modelAssetPath: '/parts/eyes.task', delegate }, runningMode: 'IMAGE', numFaces: 1, outputFaceBlendshapes: true,
    minFaceDetectionConfidence: .3, minFacePresenceConfidence: .5 });
  // 初めの1回は準備で遅いので、空の画像で済ませておく
  const box = Object.assign(document.createElement('canvas'), { width: 256, height: 256 });
  box.getContext('2d').fillRect(0, 0, 256, 256);
  face.detect(box); eyes.detect(box);
  loadMs[delegate] = Math.round(now() - began);
  return { face, eyes, delegate };
}
async function tools() {
  try { return await load('GPU'); } catch (error) { loadMs.note = 'GPUは使えず（' + String(error.message || error).slice(0, 80) + '）'; return load('CPU'); }
}

// ===== 目を探す =====
const work = document.createElement('canvas');
function cut(image, x, y, w, h, size) {        // 写真の一部を、長い辺が size の画布に写す。写真全体の画布は作らない（iPhoneでは大きすぎることがある）
  const k = Math.min(1, size / Math.max(w, h));
  work.width = Math.max(1, Math.round(w * k));
  work.height = Math.max(1, Math.round(h * k));
  work.getContext('2d').drawImage(image, x, y, w, h, 0, 0, work.width, work.height);
  return w / work.width;
}
function tiles(W, H, part) {        // part: 長い辺に対する、1ますの大きさ。1なら全体
  if (part === 1) return [[0, 0, W, H]];
  const size = Math.min(Math.round(Math.max(W, H) * part), W, H), at = long => {
    const count = Math.ceil((long - size) / (size * .75)) + 1;
    return Array.from({ length: count }, (_, i) => count === 1 ? 0 : Math.round((long - size) * i / (count - 1)));
  };
  return at(H).flatMap(y => at(W).map(x => [x, y, size, size]));
}
const far = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
// 顔を、全体 → 6分割ほど → 20分割ほどの順に探し、目の位置まで分かった所で止める
function find(image, kit) {
  const W = image.naturalWidth, H = image.naturalHeight, times = { face: 0, eyes: 0, longest: 0, looks: 0 };
  const clock = (key, act) => { const began = now(), out = act(), ms = now() - began; times[key] += ms; times.longest = Math.max(times.longest, ms); times.looks++; return out; };
  for (const [step, part] of [[1, 1], [2, .45], [3, .25]]) {
    const faces = [];
    for (const [x, y, w, h] of tiles(W, H, part)) {
      const k = cut(image, x, y, w, h, 512);
      for (const { boundingBox: b, categories } of clock('face', () => kit.face.detect(work)).detections)
        faces.push({ x: x + (b.originX + b.width / 2) * k, y: y + (b.originY + b.height / 2) * k, size: Math.max(b.width, b.height) * k, score: categories[0].score });
    }
    const apart = faces.sort((a, b) => b.size * b.score - a.size * a.score).filter((one, i, all) => !all.slice(0, i).some(other => far(one, other) < other.size * .6));
    for (const one of apart.slice(0, 3)) {
      const side = Math.min(one.size * 2, W, H), x = Math.max(0, Math.min(W - side, one.x - side / 2)), y = Math.max(0, Math.min(H - side, one.y - side / 2));
      const k = cut(image, x, y, side, side, 640), got = clock('eyes', () => kit.eyes.detect(work)), points = got.faceLandmarks[0];
      if (!points) continue;
      const at = i => ({ x: x + points[i].x * work.width * k, y: y + points[i].y * work.height * k });
      const blink = Object.fromEntries((got.faceBlendshapes[0]?.categories || []).map(c => [c.categoryName, c.score]));
      const eye = (name, a, b, up, down, middle) => ({ name, ...at(middle), wide: far(at(a), at(b)), open: far(at(up), at(down)) / far(at(a), at(b)), blink: blink['eyeBlink' + name] ?? null });
      return { step, faces: apart.length, face: one, eyes: [eye('Right', 33, 133, 159, 145, 468), eye('Left', 362, 263, 386, 374, 473)], times };
    }
  }
  return { step: 0, faces: 0, eyes: [], times };
}
// ぼけの幅。輪郭の明暗が、何画素かけて変わるか（小さいほどはっきり）。一番急な所の傾きと、明るい所と暗い所の差から出すので、写真の濃さには左右されにくい
function blur(image, x, y, side, size) {
  const box = document.createElement('canvas'), n = box.width = box.height = Math.max(16, Math.min(size || 480, Math.round(side)));
  const pen = box.getContext('2d', { willReadFrequently: true });
  pen.imageSmoothingQuality = 'high';
  pen.drawImage(image, x - side / 2, y - side / 2, side, side, 0, 0, n, n);
  const data = pen.getImageData(0, 0, n, n).data, gray = new Float32Array(n * n), steep = [], tone = [];
  for (let i = 0; i < gray.length; i++) gray[i] = .3 * data[i * 4] + .59 * data[i * 4 + 1] + .11 * data[i * 4 + 2];
  for (let v = 1; v < n - 1; v++) for (let u = 1; u < n - 1; u++) {        // 3画素ずつならして、ざらつきの影響を減らす
    const i = v * n + u, g = (a, b) => (gray[i + a - b] + 2 * gray[i + a] + gray[i + a + b] - gray[i - a - b] - 2 * gray[i - a] - gray[i - a + b]) / 8;
    steep.push(Math.hypot(g(1, n), g(n, 1)));
    tone.push(gray[i]);
  }
  steep.sort((a, b) => a - b); tone.sort((a, b) => a - b);
  const at = (list, k) => list[Math.floor((list.length - 1) * k)];
  return (at(tone, .98) - at(tone, .02)) / Math.max(.5, at(steep, .99)) * side / n;
}
function spotOf(spot, w, h) {           // ピント枠の場所を、写真の中の場所に直す（camera_remote.py の spotBtn と同じ計算）
  const [x, y, W, H, turn] = spot, k = 1 / Math.min(W / (turn > 4 ? h : w), H / (turn > 4 ? w : h)), dx = (x - W / 2) * k, dy = (y - H / 2) * k;
  const [px, py] = turn === 6 ? [-dy, dx] : turn === 8 ? [dy, -dx] : turn === 3 ? [-dx, -dy] : [dx, dy];
  return { x: w / 2 + px, y: h / 2 + py };
}

// ===== 1枚ずつ調べて見せる =====
async function open(url) {
  const image = new Image();
  image.src = url;
  await image.decode();
  return image;
}
function show(image, row, number) {
  const box = document.createElement('section'), title = document.createElement('h2'), view = document.createElement('canvas'), pen = view.getContext('2d');
  const W = image.naturalWidth, H = image.naturalHeight, k = 720 / Math.max(W, H);
  title.textContent = number + '枚目：' + (row.eyes.length ? '目を見つけました（' + (row.ms / 1000).toFixed(2) + '秒）' : '目が見つかりません（' + (row.ms / 1000).toFixed(2) + '秒）');
  view.width = W * k; view.height = H * k;
  pen.drawImage(image, 0, 0, view.width, view.height);
  pen.lineWidth = 3; pen.strokeStyle = '#ffe11a';
  for (const eye of row.eyes) { const r = Math.max(6, eye.wide * k); pen.strokeRect(eye.x * k - r, eye.y * k - r, 2 * r, 2 * r); }
  const close = document.createElement('div');
  close.className = 'eyes';
  const add = (name, x, y, side) => {
    const part = document.createElement('canvas'), one = document.createElement('figure'), label = document.createElement('figcaption');
    part.width = part.height = Math.min(480, Math.max(120, Math.round(side)));
    part.getContext('2d').drawImage(image, x - side / 2, y - side / 2, side, side, 0, 0, part.width, part.height);
    label.textContent = name;
    one.append(part, label);
    close.append(one);
  };
  // 左右は、写真の中での並びで呼ぶ
  [...row.eyes].sort((a, b) => a.x - b.x).forEach((eye, i) => add(i ? '右側の目' : '左側の目', eye.x, eye.y, eye.wide * 2));
  if (row.spot) add('ピント枠の所', row.spot.x, row.spot.y, Math.max(W, H) / 10);
  box.append(title, view, close);
  const ask = (key, name, options) => {
    const line = document.createElement('div');
    line.className = 'ask';
    line.append(name, ...options.map(option => {
      const button = document.createElement('button');
      button.textContent = option;
      button.setAttribute('aria-pressed', false);
      button.onclick = () => {
        row.said[key] = row.said[key] === option ? '' : option;
        for (const other of line.querySelectorAll('button')) { const on = other.textContent === row.said[key]; other.classList.toggle('on', on); other.setAttribute('aria-pressed', on); }
        report();
      };
      return button;
    }));
    box.append(line);
  };
  if (row.eyes.length) {
    ask('place', '目の場所', ['合っている', 'ちがう']);
    ask('focus', '目のピント', ['合っている', '甘い']);
    ask('lid', '目', ['開いている', '閉じている']);
  } else ask('place', '顔は', ['写っている', '写っていない']);
  $('list').append(box);
}
async function run(list) {
  if (busy || !list.length) return;
  busy = true;
  $('go').disabled = $('pick').disabled = true;
  $('list').replaceChildren();
  $('end').hidden = true;
  rows = []; cpu = null; loadMs = {};
  try {
    say('顔を探す部品を読み込んでいます');
    await wait(50);
    let kit = await tools();
    for (const [i, one] of list.entries()) {
      say((i + 1) + ' / ' + list.length + '枚目を調べています');
      await wait(50);
      try {
        const began = now(), image = await open(one.url), opened = now(), row = find(image, kit);
        row.decode = opened - began; row.ms = now() - opened; row.said = {};
        row.size = image.naturalWidth + 'x' + image.naturalHeight;
        row.spot = one.spot && spotOf(one.spot, image.naturalWidth, image.naturalHeight);
        for (const eye of row.eyes) eye.blur = blur(image, eye.x, eye.y, eye.wide * 1.4);
        rows.push(row);
        show(image, row, rows.length);
        image.src = '';
      } catch (error) { rows.push({ error: String(error.message || error).slice(0, 80) }); }
    }
    if (kit.delegate === 'GPU') {         // 別の動かし方（CPU）なら何秒かも、3枚だけ測る
      say('別の動かし方でも測っています');
      await wait(50);
      kit.face.close(); kit.eyes.close();
      try {
        kit = await load('CPU');
        cpu = [];
        for (const one of list.slice(0, 3)) { const image = await open(one.url), began = now(); find(image, kit); cpu.push(Math.round(now() - began)); image.src = ''; await wait(30); }
      } catch (error) { cpu = 'できず（' + String(error.message || error).slice(0, 60) + '）'; }
    }
    kit.face.close(); kit.eyes.close();
    say('終わりました。目を見つけた写真：' + rows.filter(row => row.eyes?.length).length + ' / ' + rows.length + '枚');
  } catch (error) {
    say('動かせませんでした（' + String(error.message || error).slice(0, 200) + '）');
    loadMs.error = String(error.message || error).slice(0, 200);
  }
  $('end').hidden = false;
  report();
  busy = false;
  $('go').disabled = $('pick').disabled = false;
}
const middle = list => [...list].sort((a, b) => a - b)[Math.floor(list.length / 2)];
function report() {
  const good = rows.filter(row => !row.error), two = value => value === null || value === undefined ? '-' : value.toFixed(2);
  const lines = ['瞳テスト 1', navigator.userAgent, '読み込みms ' + JSON.stringify(loadMs), 'CPUでのms ' + JSON.stringify(cpu)];
  if (good.length) lines.push('探すms 中央 ' + Math.round(middle(good.map(row => row.ms))) + ' 最大 ' + Math.round(Math.max(...good.map(row => row.ms))) + ' / 写真を開くms 中央 ' + Math.round(middle(good.map(row => row.decode)))
    + ' / 画面が止まる最大ms ' + Math.round(Math.max(...good.map(row => row.times.longest))));
  rows.forEach((row, i) => lines.push((i + 1) + ') ' + (row.error ? 'エラー ' + row.error : row.size + ' 段階' + row.step + ' 顔' + row.faces + ' ' + Math.round(row.ms) + 'ms(顔' + Math.round(row.times.face) + '+目' + Math.round(row.times.eyes) + ',' + row.times.looks + '回)'
    + row.eyes.map(eye => ' [' + eye.name[0] + ' 幅' + Math.round(eye.wide) + ' ぼけ' + two(eye.blur) + '画素(目の' + Math.round(eye.blur / eye.wide * 100) + '%)' + ' 閉' + two(eye.blink) + ' 開き' + two(eye.open) + ']').join('')
    + (row.spot && row.eyes.length ? ' 枠と目' + two(Math.min(...row.eyes.map(eye => far(eye, row.spot))) / row.face.size) + '顔' : '')
    + ' 答え:' + (['place', 'focus', 'lid'].map(key => row.said[key]).filter(Boolean).join('・') || 'なし'))));
  $('text').value = lines.join('\n');
  clearTimeout(report.later);
  report.later = setTimeout(() => fetch('/api/log', { method: 'POST', body: $('text').value }).catch(() => {}), 800);
}
$('go').onclick = () => run(photos.map((photo, i) => ({ url: '/photo/' + i, spot: photo.spot })));
$('pick').onchange = async () => {
  const list = [...$('pick').files].slice(0, MAX).map(file => ({ url: URL.createObjectURL(file) }));
  await run(list);
  for (const one of list) URL.revokeObjectURL(one.url);
  $('pick').value = '';
};
$('copy').onclick = async () => {
  let ok = false;
  try { await navigator.clipboard.writeText($('text').value); ok = true; } catch { $('text').focus(); $('text').setSelectionRange(0, 1e6); ok = document.execCommand('copy'); }
  $('copy').textContent = ok ? 'コピーしました' : 'コピーできません。画面を撮ってください';
  setTimeout(() => { $('copy').textContent = '結果をコピー'; }, 2500);
};
prepare().catch(() => say('iPhoneの中のプログラムに届きませんでした。a-Shellで動いているか確かめてください。'));
</script></body></html>
"""


class Handler(BaseHTTPRequestHandler):
    timeout = 30

    def log_message(self, *args):
        pass

    def _send(self, body: bytes, kind: str, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, value):
        self._send(json.dumps(value).encode(), "application/json")

    def do_GET(self):
        path = urlsplit(self.path).path
        name = path.rpartition("/")[2]
        if path == "/":
            self._send(PAGE.encode(), "text/html; charset=utf-8")
        elif path == "/api/ready":
            self._json(ready)
        elif path == "/api/photos":
            self.server.photos = find_photos()
            self._json([{"spot": spot} for _, spot in self.server.photos])
        elif path.startswith("/photo/") and name.isdigit() and int(name) < len(self.server.photos):
            self._send(self.server.photos[int(name)][0].read_bytes(), "image/jpeg")
        elif path.startswith("/parts/") and name in [Path(part).name for _, _, names in SOURCES
                                                     for part in (names if isinstance(names, tuple) else (names,))] and (PARTS / name).exists():
            self._send((PARTS / name).read_bytes(), KINDS.get(Path(name).suffix, "application/octet-stream"))
        else:
            self._send(b"", "text/plain", 404)

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(min(size, 100_000))
        if self.path == "/api/again":
            ready.update(failed=False, text="部品を確かめています")
            threading.Thread(target=fetch_parts, daemon=True).start()
        elif self.path == "/api/log":
            LOG_FILE.write_bytes(body)
        self._send(b"", "text/plain")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    photos = []


def main():
    parser = argparse.ArgumentParser(description="写真から目を見つけられるか、iPhoneで測る")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--no-open", action="store_true", help="画面を開かない")
    args = parser.parse_args()
    threading.Thread(target=fetch_parts, daemon=True).start()
    with Server(("127.0.0.1", args.port), Handler) as server:       # このiPhoneの中からだけ開ける
        print(f"画面: http://127.0.0.1:{args.port}/\n止めるときは Ctrl+C", flush=True)
        if not args.no_open:
            opener = threading.Timer(2, os.system, [f"internalbrowser http://127.0.0.1:{args.port}/"])
            opener.daemon = True
            opener.start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n止めました")


if __name__ == "__main__":
    main()
