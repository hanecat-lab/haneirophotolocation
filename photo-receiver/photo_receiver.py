#!/usr/bin/env python3
"""
スマホで撮って、パソコンに即時反映する一番簡単な試作。

仕組みは3つだけ:
  1. パソコン側のこのプログラムが、小さなWebサーバーになる（受け取る係）
  2. スマホのブラウザで撮影ページを開き、写真をPOSTで送る（送る係）
  3. パソコンの表示ページが「新しい写真が来た？」と短い間隔で聞き、
     来ていたら画面いっぱいに表示する

使い方:
  Windows:  py photo_receiver.py
  Mac:      python3 photo_receiver.py
起動するとパソコン側の表示ページが開き、スマホで読み取るQRコードが出る。
スマホとパソコンは同じWi-Fiにつないでおくこと。
受け取った写真は、このファイルと同じ場所の received_photos/ に保存される。

カメラの写真も同じ画面に出せる。起動するとFTPの受け口（ポート2121）も
一緒に開くので、カメラ側でFTPサーバーへの自動アップロードを設定しておくと、
撮るたびに写真が届いて表示画面へ出る（Nikon Z5IIで確認した使い方。
カメラへ入れる設定値は表示画面と起動時の文字に出る）。
  py photo_receiver.py --watch "写真が入ってくるフォルダ"
なら、そのフォルダに新しいJPEGが入るたびに表示画面へ出す。
テザー撮影ソフトが写真を置くフォルダを指定する使い方。
スマホからの送信も同時に使える。

  py photo_receiver.py --clean
なら、たまった写真の枚数を見て、確認してから消せる。

表示画面では、左右になぞると前の写真に戻れ、2回たたくとその場所を拡大し、
★を付けた写真は --clean で残せる。

注意: 同じWi-Fi内の人なら誰でもこの住所を開いて写真を送れる。
      家のWi-Fiなど、知っている人だけの場所で使うこと。
"""

import argparse
import errno
import json
import socket
import threading
import time
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

SAVE_DIR = Path(__file__).resolve().parent / "received_photos"
MAX_BYTES = 25 * 1024 * 1024  # 25MBまで

# 最新の写真の状態（サーバーが覚えているのはこれだけ）
state = {"version": 0, "path": None, "time": None}
state_lock = threading.Lock()

# 表示画面で見返せるフォルダ（--watch のフォルダは起動時に足す）
photo_dirs = [SAVE_DIR]
VIEWABLE = {".jpg", ".jpeg", ".png", ".webp"}

# 「写真整理」のショートカットなどから止めるように頼まれた印
stop_requested = threading.Event()

# 起動した時刻。「前から動いていた受け口」だけを止めるときの見分けに使う
started_at = time.time()
JUST_STARTED_SECONDS = 15


def next_version() -> int:
    """写真の通し番号を進める（state_lockを取って呼ぶ）。

    時刻を下限にして、受け口を起動し直しても番号が戻らないようにする。
    戻ると、開いたままの表示画面が新しい写真に気づけない。
    """
    state["version"] = max(state["version"] + 1, int(time.time()))
    return state["version"]


# ---------------------------------------------------------------------------
# 写真の一覧と★
# ---------------------------------------------------------------------------
stars_lock = threading.Lock()

# 遅れの場所を調べる記録（/view?diag=1 で見る）。カメラからの受信にかかった秒数と、届き終えた時刻
received = {}
receiving = set()  # いま受信中の写真


def stars_file() -> Path:
    return SAVE_DIR / ".stars.json"


def star_key(path: Path) -> str:
    # 保存フォルダの写真は名前だけで覚える（a-Shellの更新でフォルダの場所が変わるため）
    return path.name if path.parent == SAVE_DIR else str(path)


def load_stars() -> dict:
    """★の記録 {写真: 更新時刻}。記録がなければ空。壊れていればValueError。"""
    try:
        stars = json.loads(stars_file().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(stars, dict):
        raise ValueError("★の記録の形が違う")
    return stars


def save_stars(stars: dict):
    # 書いている途中で止まっても、前の記録が壊れないようにする
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    temp = SAVE_DIR / ".stars.json.new"
    temp.write_text(json.dumps(stars, ensure_ascii=False), encoding="utf-8")
    temp.replace(stars_file())


def is_starred(path: Path, mtime: float, stars: dict) -> bool:
    # 同じ名前で別の写真が届いたら、前の写真の★は引き継がない
    return stars.get(star_key(path)) == int(mtime)


def photo_info(path: Path, stars: dict) -> dict:
    mtime = path.stat().st_mtime
    return {"id": f"{photo_dirs.index(path.parent)}/{path.name}",
            "v": int(mtime * 1000),
            "time": datetime.fromtimestamp(mtime).strftime("%H:%M:%S"),
            "star": is_starred(path, mtime, stars)}


def list_photos() -> list:
    """見返せる写真を新しい順に並べる。"""
    try:
        stars = load_stars()
    except (OSError, ValueError):
        stars = {}
    items = []
    for folder in photo_dirs:
        if not folder.is_dir():
            continue
        for p in folder.iterdir():
            try:
                if (p.suffix.lower() in VIEWABLE
                        and not p.name.startswith(".") and p.is_file()):
                    items.append(photo_info(p, stars))
            except OSError:
                pass  # 一覧を作る間に消えた写真は飛ばす
    items.sort(key=lambda item: (item["v"], item["id"]), reverse=True)
    return items


def find_photo(photo_id: str):
    """一覧のidから写真を探す。見返せるフォルダの外は開かせない。"""
    index, _, name = photo_id.partition("/")
    if (not index.isdecimal() or int(index) >= len(photo_dirs)
            or not name or name.startswith(".") or "\\" in name
            or Path(name).name != name
            or Path(name).suffix.lower() not in VIEWABLE):
        return None
    path = photo_dirs[int(index)] / name
    return path if path.is_file() else None


def set_star(path: Path, star: bool):
    with stars_lock:
        stars = load_stars()
        if star:
            stars[star_key(path)] = int(path.stat().st_mtime)
        else:
            stars.pop(star_key(path), None)
        save_stars(stars)


# スマホで開く住所（起動時に決まる。QRコードの中身になる）
SENDER_URL = ""

# カメラFTPの受け口（表示画面に設定値を出すために覚えておく）
FTP_PORT = 2121
CAMERA_ENABLED = True


# ---------------------------------------------------------------------------
# QRコードを作る（外部ライブラリなし。住所のような短い文字列用に、
# 誤り訂正レベルM・バージョン1〜6だけに対応した最小限の実装）
# ---------------------------------------------------------------------------
_QR_TOTAL_CW = {1: 26, 2: 44, 3: 70, 4: 100, 5: 134, 6: 172}
_QR_EC_PER_BLOCK = {1: 10, 2: 16, 3: 26, 4: 18, 5: 24, 6: 16}
_QR_BLOCKS = {1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 4}
_QR_ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34]}
_QR_REMAINDER = {1: 0, 2: 7, 3: 7, 4: 7, 5: 7, 6: 7}

# ガロア体 GF(256) の表（誤り訂正の計算に使う）
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_divisor(degree: int):
    result = [0] * (degree - 1) + [1]
    root = 1
    for _ in range(degree):
        for j in range(len(result)):
            result[j] = _gf_mul(result[j], root)
            if j + 1 < len(result):
                result[j] ^= result[j + 1]
        root = _gf_mul(root, 0x02)
    return result


def _rs_remainder(data, divisor):
    result = [0] * len(divisor)
    for byte in data:
        factor = byte ^ result.pop(0)
        result.append(0)
        for i, coef in enumerate(divisor):
            result[i] ^= _gf_mul(coef, factor)
    return result


def qr_matrix(text: str):
    """文字列をQRコードのマス目（True=黒）の二次元リストにする。"""
    data = text.encode("utf-8")
    version = None
    for v in range(1, 7):
        data_cw = _QR_TOTAL_CW[v] - _QR_EC_PER_BLOCK[v] * _QR_BLOCKS[v]
        if 4 + 8 + len(data) * 8 <= data_cw * 8:
            version = v
            break
    if version is None:
        raise ValueError("文字列が長すぎてQRコードにできない")

    # ビット列を作る: モード(バイト) + 長さ + 中身 + 終端 + 埋め草
    bits = []

    def put(value, length):
        for i in range(length - 1, -1, -1):
            bits.append((value >> i) & 1)

    put(0b0100, 4)
    put(len(data), 8)
    for byte in data:
        put(byte, 8)
    data_cw_total = _QR_TOTAL_CW[version] - _QR_EC_PER_BLOCK[version] * _QR_BLOCKS[version]
    put(0, min(4, data_cw_total * 8 - len(bits)))
    while len(bits) % 8:
        bits.append(0)
    codewords = []
    for i in range(0, len(bits), 8):
        byte = 0
        for bit in bits[i:i + 8]:
            byte = (byte << 1) | bit
        codewords.append(byte)
    pad = 0xEC
    while len(codewords) < data_cw_total:
        codewords.append(pad)
        pad ^= 0xEC ^ 0x11

    # ブロックに分けて誤り訂正を付け、交互に並べ直す
    blocks_count = _QR_BLOCKS[version]
    block_len = data_cw_total // blocks_count
    divisor = _rs_divisor(_QR_EC_PER_BLOCK[version])
    blocks, ec_blocks = [], []
    for i in range(blocks_count):
        block = codewords[i * block_len:(i + 1) * block_len]
        blocks.append(block)
        ec_blocks.append(_rs_remainder(block, divisor))
    interleaved = []
    for i in range(block_len):
        for block in blocks:
            interleaved.append(block[i])
    for i in range(_QR_EC_PER_BLOCK[version]):
        for ec in ec_blocks:
            interleaved.append(ec[i])

    # マス目に模様（位置検出・タイミング・位置合わせ）を置く
    size = 17 + 4 * version
    modules = [[False] * size for _ in range(size)]
    is_function = [[False] * size for _ in range(size)]

    def set_func(x, y, value):
        if 0 <= x < size and 0 <= y < size:
            modules[y][x] = value
            is_function[y][x] = True

    for i in range(size):  # タイミング
        set_func(i, 6, i % 2 == 0)
        set_func(6, i, i % 2 == 0)
    centers = _QR_ALIGN[version]  # 位置合わせ
    for cy in centers:
        for cx in centers:
            if (cx == centers[0] and cy == centers[0]) or \
               (cx == centers[0] and cy == centers[-1]) or \
               (cx == centers[-1] and cy == centers[0]):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    set_func(cx + dx, cy + dy, max(abs(dx), abs(dy)) != 1)
    for cx, cy in [(3, 3), (size - 4, 3), (3, size - 4)]:  # 位置検出（3隅）
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                dist = max(abs(dx), abs(dy))
                set_func(cx + dx, cy + dy, dist != 2 and dist != 4)
    for i in range(9):  # 形式情報の場所を空けておく（6はタイミングなので除く）
        if i != 6:
            set_func(8, i, False)
            set_func(i, 8, False)
    for i in range(8):
        set_func(size - 1 - i, 8, False)
        set_func(8, size - 1 - i, False)

    # データを右下からジグザグに置く（マスク0: 縦横の和が偶数のマスを反転）
    data_bits = []
    for byte in interleaved:
        for i in range(7, -1, -1):
            data_bits.append((byte >> i) & 1)
    data_bits.extend([0] * _QR_REMAINDER[version])
    index = 0
    right = size - 1
    while right >= 1:
        if right == 6:
            right = 5
        upward = ((right + 1) & 2) == 0
        for vert in range(size):
            y = size - 1 - vert if upward else vert
            for x in (right, right - 1):
                if not is_function[y][x]:
                    bit = data_bits[index] if index < len(data_bits) else 0
                    index += 1
                    if (x + y) % 2 == 0:
                        bit ^= 1
                    modules[y][x] = bool(bit)
        right -= 2

    # 形式情報（誤り訂正レベルM・マスク0）を書き込む
    format_data = 0  # レベルM=00, マスク=000
    rem = format_data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    format_bits = ((format_data << 10) | rem) ^ 0x5412
    for i in range(15):
        bit = ((format_bits >> i) & 1) == 1
        if i <= 5:
            modules[i][8] = bit
        elif i == 6:
            modules[7][8] = bit
        elif i == 7:
            modules[8][8] = bit
        elif i == 8:
            modules[8][7] = bit
        else:
            modules[8][14 - i] = bit
        if i <= 7:
            modules[8][size - 1 - i] = bit
        else:
            modules[size - 15 + i][8] = bit
    modules[size - 8][8] = True  # 常に黒のマス
    return modules


def qr_svg(text: str) -> bytes:
    """QRコードをSVG画像にする（周りの白い余白つき）。"""
    modules = qr_matrix(text)
    size = len(modules)
    quiet = 4
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" '
             f'viewBox="0 0 {size + quiet * 2} {size + quiet * 2}" '
             f'shape-rendering="crispEdges">'
             f'<rect width="100%" height="100%" fill="#fff"/><path fill="#000" d="']
    for y, row in enumerate(modules):
        x = 0
        while x < size:
            if row[x]:
                start = x
                while x < size and row[x]:
                    x += 1
                parts.append(f"M{start + quiet} {y + quiet}h{x - start}v1h{start - x}z")
            else:
                x += 1
    parts.append('"/></svg>')
    return "".join(parts).encode()


# ---------------------------------------------------------------------------
# スマホ側のページ（撮って送る）
# ---------------------------------------------------------------------------
SENDER_PAGE = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>撮って送る</title>
<style>
  body { margin:0; font-family:-apple-system,sans-serif; background:#101418; color:#f2f4f6;
         display:flex; flex-direction:column; align-items:center; gap:18px; padding:28px 20px; }
  h1 { font-size:20px; font-weight:600; margin:8px 0 0; }
  button { width:min(420px,100%); padding:22px; font-size:20px; border:0; border-radius:16px;
           background:#2f7cf6; color:#fff; }
  button.sub { background:#232a31; font-size:16px; padding:16px; }
  label { font-size:15px; color:#c8d0d8; }
  #status { min-height:1.4em; color:#9fd0a8; }
  #preview { max-width:100%; max-height:46vh; border-radius:12px; display:none; }
</style>
</head>
<body>
  <h1>撮ってパソコンへ送る</h1>
  <button id="shoot">📷 撮って送る</button>
  <button id="pick" class="sub">写真ライブラリから選ぶ</button>
  <label><input type="checkbox" id="original"> 原寸のまま送る（少し遅い）</label>
  <div id="status"></div>
  <img id="preview" alt="">
  <input type="file" id="cameraInput" accept="image/*" capture="environment" hidden>
  <input type="file" id="libraryInput" accept="image/*" hidden>
<script>
const statusEl = document.getElementById('status');
const preview = document.getElementById('preview');

document.getElementById('shoot').onclick = () =>
  document.getElementById('cameraInput').click();
document.getElementById('pick').onclick = () =>
  document.getElementById('libraryInput').click();

for (const id of ['cameraInput', 'libraryInput']) {
  document.getElementById(id).addEventListener('change', async (e) => {
    const file = e.target.files[0];
    e.target.value = '';
    if (file) await send(file);
  });
}

// 表示用に長辺2048pxのJPEGへ縮めてから送ると、速くて確実。
// （HEICで撮れていても、ここでJPEGになる）
async function shrink(file) {
  let source, width, height;
  try {
    source = await createImageBitmap(file, { imageOrientation: 'from-image' });
    width = source.width; height = source.height;
  } catch (_) {
    // createImageBitmapで開けない形式（HEICなど）はimg経由で開く
    const url = URL.createObjectURL(file);
    source = new Image();
    source.src = url;
    await source.decode();
    width = source.naturalWidth; height = source.naturalHeight;
  }
  const scale = Math.min(1, 2048 / Math.max(width, height));
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  canvas.getContext('2d').drawImage(source, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.88));
}

async function send(file) {
  statusEl.textContent = '送っています…';
  try {
    const wantOriginal = document.getElementById('original').checked;
    const canOriginal = ['image/jpeg', 'image/png', 'image/webp'].includes(file.type);
    const blob = (wantOriginal && canOriginal) ? file : await shrink(file);
    preview.src = URL.createObjectURL(blob);
    preview.style.display = 'block';
    const res = await fetch('/upload', {
      method: 'POST',
      headers: { 'Content-Type': blob.type || 'image/jpeg' },
      body: blob,
    });
    if (!res.ok) throw new Error('server ' + res.status);
    statusEl.textContent = '送れたよ。パソコンを見てみて';
  } catch (err) {
    statusEl.textContent = '送れなかった…同じWi-Fiか確かめてね';
  }
}
</script>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# パソコン側のページ（受け取って表示する）
# ---------------------------------------------------------------------------
VIEWER_PAGE = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>受け取り画面</title>
<style>
  body { margin:0; background:#000; color:#aeb8c2; font-family:-apple-system,sans-serif;
         height:100vh; display:flex; align-items:center; justify-content:center; overflow:hidden; }
  #photo { max-width:100vw; max-height:100vh; object-fit:contain; display:none;
           opacity:0; transition:opacity .35s ease; }
  /* 待っている間の画面。カメラの絵は photo-relay.html と同じもの */
  #waiting { position:fixed; inset:0; display:flex; flex-wrap:wrap; align-items:center; align-content:center;
           justify-content:center; gap:8px 6vw; text-align:center; line-height:1.8; padding:56px 20px 20px;
           box-sizing:border-box; overflow:hidden; color:#fff;
           background:linear-gradient(#0868cc,#1b8ede 60%,#2ba6ee); }
  #waiting .url { color:#fff; }
  .scene { position:relative; width:min(420px,44vw,58vh); min-width:220px; }
  .scene svg { position:relative; z-index:1; width:100%; height:auto; display:block; animation:float 8s ease-in-out infinite; }
  .guide { position:relative; z-index:2; }
  #waiting img { width:min(220px,34vh); height:auto; border-radius:12px;
           background:#fff; padding:10px; box-sizing:border-box; }
  .wave{position:absolute;width:300px;height:300px;margin:-150px 0 0 -150px;border-radius:50%;
    border:2px solid #fff;opacity:0;transform:scale(.1);animation:wave 5.4s linear infinite;pointer-events:none}
  @keyframes wave{0%{transform:scale(.1);opacity:0}10%{opacity:.85}100%{transform:scale(1.7);opacity:0}}
  @keyframes float{
    0%,100%{transform:perspective(900px) rotateY(-11deg) rotateZ(-1.5deg)}
    50%{transform:perspective(900px) translateY(-10px) rotateY(11deg) rotateZ(1.5deg)}
  }
  /* カメラの動き：4秒ごとに1枚撮る（ピント→シャッター→光る→写真が飛ぶ） */
  .scene svg *{transform-box:view-box}
  .btn{animation:btn 4s ease-in-out infinite}
  .ring{transform-origin:206px 180px;animation:ring 4s ease-in-out infinite}
  .flash{transform-origin:185px 66px;animation:flash 4s ease-out infinite}
  .lamp{animation:lamp 4s linear infinite}
  .shine{animation:shine 4s ease-in-out infinite}
  .dial{animation:dial 4s ease-in-out infinite}
  @keyframes btn{0%,24%,36%,100%{transform:none}28%,31%{transform:translateY(6px)}}
  @keyframes ring{0%,100%{transform:rotate(0)}12%{transform:rotate(38deg)}20%,60%{transform:rotate(24deg)}}
  @keyframes flash{0%,29%{transform:scale(.2);opacity:0}32%{transform:scale(1);opacity:1}48%,100%{transform:scale(1.5);opacity:0}}
  @keyframes lamp{0%,10%,14%,18%,40%,100%{opacity:1}12%,16%{opacity:.15}}
  @keyframes shine{0%,48%{transform:translateX(-190px)}88%,100%{transform:translateX(330px)}}
  @keyframes dial{0%,60%,100%{transform:none}75%,85%{transform:translateX(5px)}}

  /* 写真が届いた瞬間に開く絞り */
  #shutter { position:fixed; inset:0; width:100%; height:100%; z-index:3; pointer-events:none; display:none; }
  #qrOverlay img { width:min(300px,70vw); height:auto; border-radius:12px;
           background:#fff; padding:10px; box-sizing:border-box; }
  .url { font-size:15px; color:#d7dee6; word-break:break-all; }
  #qrOverlay { position:fixed; inset:0; display:none; align-items:center; justify-content:center;
           background:#000000b8; z-index:5; }
  #qrOverlay .card { text-align:center; line-height:1.9; padding:20px; }
  #clock { position:fixed; right:14px; bottom:10px; font-size:13px; color:#ffffff99;
           text-shadow:0 1px 4px #000; }
  .corner { position:fixed; top:12px; padding:8px 14px; border:0; border-radius:999px;
          background:#ffffff22; color:#fff; font-size:14px; cursor:pointer; z-index:6; }
  #full { right:14px; }
  #qrBtn { left:14px; }
  body { touch-action:none; -webkit-user-select:none; user-select:none; }
  #photo { -webkit-touch-callout:none; -webkit-user-drag:none; }
  #qrOverlay, .ctl { touch-action:manipulation; }
  /* 見返す・★のボタン。しばらく触らなければ消え、触ると出る */
  .ctl { position:fixed; border:0; background:#00000073; color:#fff; cursor:pointer; z-index:4;
         border-radius:999px; min-width:52px; min-height:52px; font-size:26px; line-height:1;
         transition:opacity .3s ease; -webkit-tap-highlight-color:transparent; }
  .ctl[hidden] { display:none; }
  body.idle .ctl:not(.on) { opacity:0; pointer-events:none; }
  #older { left:12px; top:calc(50% - 26px); }
  #newer { right:12px; top:calc(50% - 26px); }
  #star { left:14px; bottom:14px; }
  #star.on { color:#ffe11a; }
  #toLatest { left:50%; bottom:14px; transform:translateX(-50%); padding:0 22px; font-size:16px; }
  #lost { position:fixed; left:50%; top:12px; transform:translateX(-50%); z-index:6; max-width:60vw;
          padding:8px 18px; border-radius:14px; background:#ffe11a; color:#201c00; font-size:15px;
          line-height:1.5; font-weight:600; text-align:center; }
  #lost[hidden] { display:none; }
  #diag { position:fixed; left:0; right:0; bottom:0; margin:0; padding:10px 14px; z-index:7; pointer-events:none;
          max-height:60vh; overflow:hidden; background:#000000d9; color:#fff; font:13px/1.55 ui-monospace,monospace; white-space:pre-wrap; }
  #diag[hidden] { display:none; }
</style>
</head>
<body>
  <div id="waiting">
    <div class="scene" id="scene" aria-hidden="true">
    <svg viewBox="0 0 400 300" overflow="visible">
      <defs>
        <linearGradient id="g1" x1="0" y1="0" x2=".7" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".78"/><stop offset=".5" stop-color="#d8f4ff" stop-opacity=".34"/><stop offset="1" stop-color="#fff" stop-opacity=".5"/></linearGradient>
        <linearGradient id="g2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".9"/><stop offset="1" stop-color="#bfeaff" stop-opacity=".4"/></linearGradient>
        <linearGradient id="g3" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".5" stop-color="#7fd0ff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity=".8"/></linearGradient>
        <radialGradient id="g4" cx=".38" cy=".32" r=".8"><stop offset="0" stop-color="#7be4ff"/><stop offset=".45" stop-color="#0f6fd0"/><stop offset="1" stop-color="#042a5c"/></radialGradient>
        <clipPath id="c"><rect x="30" y="86" width="340" height="180" rx="30"/></clipPath>
        <clipPath id="c2"><circle cx="206" cy="180" r="54"/></clipPath>
        <radialGradient id="g6"><stop offset="0" stop-color="#fff"/><stop offset=".3" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
      </defs>
      <ellipse cx="200" cy="282" rx="150" ry="9" fill="#05407f" opacity=".22"/>
      <!-- ダイヤルとシャッター -->
      <g stroke="#fff" stroke-width="2" fill="url(#g2)">
        <rect x="62" y="68" width="42" height="24" rx="7"/><rect x="290" y="66" width="50" height="26" rx="7"/>
        <path d="M142 92 158 48q4-10 15-10h54q11 0 15 10l16 44z"/>
      </g>
      <rect class="btn" x="70" y="58" width="26" height="11" rx="5" fill="#ffe11a" stroke="#fff" stroke-width="1.5"/>
      <path class="dial" d="M300 70v18M308 70v18M316 70v18M324 70v18M332 70v18" stroke="#2b8fd8" stroke-width="1.5" opacity=".5"/>
      <!-- 本体 -->
      <rect x="30" y="86" width="340" height="180" rx="30" fill="url(#g1)" stroke="#fff" stroke-width="2.5"/>
      <g clip-path="url(#c)">
        <path d="M30 86h62q14 40 4 90t6 90H30z" fill="#fff" opacity=".3"/>
        <path d="M92 86q14 40 4 90t6 90" fill="none" stroke="#fff" stroke-width="2" opacity=".8"/>
        <path d="M250 80h46L206 270h-46z" fill="#fff" opacity=".16"/>
        <path d="M312 80h16L238 270h-16z" fill="#fff" opacity=".2"/>
        <path class="shine" d="M88 80h44L42 270H-2z" fill="#fff" opacity=".45"/>
        <path d="M30 236h340v40H30z" fill="#0a7be0" opacity=".14"/>
      </g>
      <path d="M46 116q0-18 18-18h250" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".9"/>
      <circle class="lamp" cx="342" cy="120" r="6" fill="#ffe11a" stroke="#fff" stroke-width="1.5"/>
      <!-- レンズ -->
      <circle cx="206" cy="180" r="86" fill="url(#g3)" stroke="#fff" stroke-width="2.5"/>
      <circle cx="206" cy="180" r="70" fill="#0a5fb4" fill-opacity=".28" stroke="#fff" stroke-width="1.5"/>
      <circle class="ring" cx="206" cy="180" r="78" fill="none" stroke="#fff" stroke-width="9" stroke-dasharray="3 7.21" opacity=".6"/>
      <circle cx="206" cy="180" r="56" fill="url(#g4)" stroke="#d6f3ff" stroke-width="3"/>
      <circle cx="206" cy="180" r="32" fill="#03234d" opacity=".55"/>
      <!-- 絞り：photo-location.html と同じ、8枚の羽が重なる形。動きは下の drawIris -->
      <g clip-path="url(#c2)"><g id="iris" transform="translate(206 180)" display="none"></g></g>
      <path d="M166 168a42 42 0 0 1 36-31" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" opacity=".85"/>
      <ellipse cx="228" cy="206" rx="13" ry="8" fill="#8cf0ff" opacity=".55" transform="rotate(-38 228 206)"/>
      <circle cx="190" cy="172" r="5" fill="#fff" opacity=".8"/>
      <g class="flash"><circle cx="185" cy="66" r="70" fill="url(#g6)"/><path d="M185-8 191 60 262 66 191 72 185 140 179 72 108 66 179 60z" fill="#fff"/></g>
    </svg>
    </div>
    <div class="guide">
    <img id="qrImg" src="/qr.svg" alt="スマホで開くQRコード">
    <div>スマホのカメラで読み取ってね</div>
    <div class="url" id="senderUrl">__SENDER_URL__</div>
    <div class="url" id="ftpInfo">__FTP_INFO__</div>
    <div>撮った写真は、ここに出るよ</div>
    </div>
  </div>
  <img id="photo" alt="">
  <svg id="shutter" aria-hidden="true"></svg>
  <div id="qrOverlay">
    <div class="card">
      <img id="qrImg2" src="/qr.svg" alt="スマホで開くQRコード">
      <div>スマホのカメラで読み取ってね</div>
      <div class="url" id="senderUrl2">__SENDER_URL__</div>
      <div class="url" id="ftpInfo2">__FTP_INFO__</div>
    </div>
  </div>
  <div id="clock"></div>
  <button id="qrBtn" class="corner">QR</button>
  <button id="full" class="corner">全画面</button>
  <button id="older" class="ctl" aria-label="前の写真" hidden>‹</button>
  <button id="newer" class="ctl" aria-label="次の写真" hidden>›</button>
  <button id="star" class="ctl" aria-label="★を付ける" aria-pressed="false" hidden>☆</button>
  <button id="toLatest" class="ctl" hidden>最新の写真へ</button>
  <div id="lost" role="status" hidden></div>
  <pre id="diag" hidden></pre>
<script>
let shownVersion = 0;
let shownSenderUrl = '';
const photo = document.getElementById('photo');
const waiting = document.getElementById('waiting');
const clock = document.getElementById('clock');

document.getElementById('full').onclick = () => {
  if (document.fullscreenElement) document.exitFullscreen();
  else document.documentElement.requestFullscreen();
};

const qrOverlay = document.getElementById('qrOverlay');
document.getElementById('qrBtn').onclick = () => {
  qrOverlay.style.display = qrOverlay.style.display === 'flex' ? 'none' : 'flex';
};
qrOverlay.onclick = () => qrOverlay.style.display = 'none';

// ===== 絞り（形は photo-relay.html と同じ） =====
// 8枚の羽の真ん中に八角形の穴が開く。d は真ん中から穴の辺までの長さ、R は羽の外側の半径
const ease = k => k < .5 ? 2 * k * k : 1 - 2 * (1 - k) * (1 - k);
function makeIris(el, line) {
  el.innerHTML = '<path fill="#071a30" fill-rule="evenodd"/>'
    + [...Array(8)].map((_, i) => `<path transform="rotate(${i * 45})" stroke="#fff" stroke-width="${line}"/>`).join('');
}
function drawIris(el, R, d) {
  const [blades, ...seams] = el.children;
  const half = d * Math.tan(Math.PI / 8), v = d / Math.cos(Math.PI / 8);
  const hole = [...Array(8)].map((_, i) => {
    const a = (i + .5) * Math.PI / 4;
    return (v * Math.cos(a)).toFixed(2) + ' ' + (v * Math.sin(a)).toFixed(2);
  }).join('L');
  blades.setAttribute('d', `M${R} 0A${R} ${R} 0 1 1 ${-R} 0A${R} ${R} 0 1 1 ${R} 0ZM${hole}Z`);
  const end = Math.sqrt(Math.max(0, R * R - d * d));
  seams.forEach(x => x.setAttribute('d', end > half ? `M${half.toFixed(2)} ${(-d).toFixed(2)}H${end.toFixed(2)}` : ''));
}

// 写真が届いた瞬間：閉じた絞りの裏で写真を入れ替え、0.5秒で開く
const shutter = document.getElementById('shutter');
let shutterCount = 0;
function closeShutter() {
  const w = innerWidth, h = innerHeight;
  shutter.innerHTML = `<g transform="translate(${w / 2} ${h / 2})"></g>`;
  makeIris(shutter.firstChild, 2);
  drawIris(shutter.firstChild, Math.hypot(w, h) * .56, 0);
  shutter.style.display = 'block';
  return ++shutterCount;
}
function openShutter(count) {
  const g = shutter.firstChild, R = Math.hypot(innerWidth, innerHeight) * .56;
  const hide = () => { if (count === shutterCount) shutter.style.display = 'none'; };
  setTimeout(hide, 1200);   // 動きが進まない端末でも、写真を隠したままにしない
  const t0 = performance.now();
  (function tick() {
    if (count !== shutterCount) return;
    const k = Math.min(1, (performance.now() - t0) / 500);
    if (k >= 1) { hide(); return; }
    drawIris(g, R, R * ease(k));
    requestAnimationFrame(tick);
  })();
}

// 待っている間のカメラ：4秒ごとに撮る動き。写真が出たら止める
makeIris(document.getElementById('iris'), 1.1);
[0, 1, 2].forEach(i => {
  const w = document.createElement('i');
  w.className = 'wave';
  w.style.cssText = `left:50%;top:55%;animation-delay:${-i * 1.8}s`;
  document.getElementById('scene').prepend(w);
});
(function tick() {
  if (waiting.style.display === 'none') return;
  const el = document.getElementById('iris');
  const button = document.querySelector('.btn').getAnimations()[0];
  const t = button ? button.currentTime % 4000 : 0;   // シャッターボタンの動きに合わせる
  const part = (a, b) => ease(Math.max(0, Math.min(1, (t - a) / (b - a))));
  const k = part(960, 1280) - part(1390, 1710);
  el.setAttribute('display', k > 0 ? 'inline' : 'none');
  if (k > 0) drawIris(el, 54, 54 - 45.4 * k);
  requestAnimationFrame(tick);
})();

// ===== 見返す =====
let photos = [];      // 新しい順の一覧
let current = null;   // 表示中（読み込み中を含む）の写真
let latestId = '';
let showCount = 0;
const older = document.getElementById('older');
const newer = document.getElementById('newer');
const star = document.getElementById('star');
const toLatest = document.getElementById('toLatest');
const indexOfCurrent = () => photos.findIndex(p => current && p.id === current.id);

function updateControls() {
  const i = indexOfCurrent();
  older.hidden = i < 0 || i >= photos.length - 1;
  newer.hidden = i <= 0;
  star.hidden = i < 0;
  toLatest.hidden = !current || current.id === latestId;
  const on = i >= 0 && photos[i].star;
  star.textContent = on ? '★' : '☆';
  star.classList.toggle('on', on);
  star.setAttribute('aria-pressed', on);
}

let cancelLoad = null;   // 読み込み中の写真をやめる
let retries = 0;         // やり直しの回数。住所を変えて、止まった読み込みを使い回させない
let shownKey = '';       // 画面に出ている写真

function show(item, arrived) {   // arrived: 今届いた写真
  if (cancelLoad) cancelLoad(true);   // 前の読み込みが残っていると、回線をふさぐ
  const count = ++showCount, before = current;
  current = item;
  updateControls();
  return new Promise(done => {
    const img = new Image();
    const cancel = cancelLoad = replaced => {
      cancelLoad = img.onload = img.onerror = null;
      img.src = '';
      if (!replaced) { retries++; current = before; updateControls(); }
      done(replaced);
    };
    img.onload = () => {
      if (cancelLoad === cancel) cancelLoad = null;
      if (count !== showCount) { done(true); return; }   // 読み込む間に別の写真へ移った
      resetZoom();
      const key = item.id + '&v=' + item.v, fresh = arrived && shownKey !== key;   // つなぎ直しで同じ写真が来たときは動かさない
      const closed = fresh ? closeShutter() : 0;
      if (!fresh) { shutterCount++; shutter.style.display = 'none'; }
      shownKey = key;
      photo.src = img.src;
      photo.style.display = 'block';
      waiting.style.display = 'none';
      requestAnimationFrame(() => photo.style.opacity = '1');
      clock.textContent = item.time || '';
      if (fresh) {   // 大きい写真は描く準備に時間がかかるので、整ってから開く（長くても0.8秒で開く）
        Promise.race([photo.decode().catch(() => {}), new Promise(r => setTimeout(r, 800))])
          .then(() => { if (closed === shutterCount) openShutter(closed); });
      }
      done(true);
    };
    img.onerror = () => {
      if (cancelLoad === cancel) cancelLoad = null;
      if (count === showCount) { current = before; updateControls(); }
      done(false);
    };
    img.src = '/photo?id=' + encodeURIComponent(item.id) + '&v=' + item.v
      + (retries ? '&r=' + retries : '');
  });
}

async function loadList() {
  photos = await (await fetch('/api/photos',
    { cache: 'no-store', signal: AbortSignal.timeout(4000) })).json();
  updateControls();
}

function move(step) {   // 1で前（古い方）、-1で次（新しい方）
  const i = indexOfCurrent(), next = photos[i + step];
  if (i >= 0 && next) show(next);
}
older.onclick = () => move(1);
newer.onclick = () => move(-1);
toLatest.onclick = () => {
  const p = photos.find(p => p.id === latestId) || photos[0];
  if (p) show(p);
};

// ===== ★ =====
star.onclick = async () => {
  const p = photos[indexOfCurrent()];
  if (!p || p.saving) return;
  p.saving = true;
  p.star = !p.star;
  updateControls();
  try {
    const res = await fetch('/star', { method: 'POST',
      body: JSON.stringify({ id: p.id, star: p.star }), signal: AbortSignal.timeout(4000) });
    if (!res.ok) throw new Error(res.status);
  } catch (_) { p.star = !p.star; }   // 保存できなければ元に戻す
  p.saving = false;
  loadList().catch(() => updateControls());
};

// ===== 拡大（2回たたく・2本指） =====
const MIN_ZOOM = 1.05;
let zoom = 1, tx = 0, ty = 0;
function applyZoom() {
  const w = photo.offsetWidth * zoom, h = photo.offsetHeight * zoom;
  const mx = Math.max(0, (w - innerWidth) / 2), my = Math.max(0, (h - innerHeight) / 2);
  tx = Math.max(-mx, Math.min(mx, tx));
  ty = Math.max(-my, Math.min(my, ty));
  photo.style.transform = zoom === 1 ? '' : `translate(${tx}px,${ty}px) scale(${zoom})`;
}
function resetZoom() { zoom = 1; tx = ty = 0; applyZoom(); }
// 写真の1画素が画面の1画素になる倍率（小さい写真でも3倍にはする）
const fullZoom = () => Math.max(3, Math.min(10,
  photo.naturalWidth / (photo.offsetWidth * devicePixelRatio || 1)));
function zoomAt(x, y, to) {   // 指した場所が動かないように拡大する
  const px = x - innerWidth / 2, py = y - innerHeight / 2;
  tx = px - (px - tx) * to / zoom;
  ty = py - (py - ty) * to / zoom;
  zoom = to;
  applyZoom();
}

const fingers = new Map();
let start = null, pinch = null, lastTap = null;
const isPhoto = e => !e.target.closest('button, #qrOverlay') && photo.style.display === 'block';
const pinchState = () => {
  const [a, b] = [...fingers.values()];
  return { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
};
addEventListener('pointerdown', e => {
  wake();
  if (!isPhoto(e) || e.button > 0) return;
  fingers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (fingers.size === 1) start = { x: e.clientX, y: e.clientY, t: e.timeStamp };
  else { start = lastTap = null; if (fingers.size === 2) pinch = pinchState(); }
});
addEventListener('pointermove', e => {
  const f = fingers.get(e.pointerId);
  if (!f) { if (e.pointerType === 'mouse') wake(); return; }
  const dx = e.clientX - f.x, dy = e.clientY - f.y;
  f.x = e.clientX; f.y = e.clientY;
  if (fingers.size === 2 && pinch) {
    const now = pinchState();
    tx += now.x - pinch.x; ty += now.y - pinch.y;
    zoomAt(now.x, now.y, Math.max(1, Math.min(12, zoom * now.d / pinch.d)));
    pinch = now;
  } else if (fingers.size === 1 && zoom > 1) { tx += dx; ty += dy; applyZoom(); }
});
addEventListener('pointerup', e => {
  if (!fingers.delete(e.pointerId)) return;
  pinch = fingers.size === 2 ? pinchState() : null;
  if (fingers.size) return;
  if (zoom < MIN_ZOOM) resetZoom();
  if (!start) return;
  const dx = e.clientX - start.x, dy = e.clientY - start.y;
  if (Math.hypot(dx, dy) < 12) {
    if (e.timeStamp - start.t > 400) { lastTap = null; return; }
    if (lastTap && e.timeStamp - lastTap.t < 350
        && Math.hypot(e.clientX - lastTap.x, e.clientY - lastTap.y) < 40) {
      lastTap = null;
      if (zoom > 1) resetZoom(); else zoomAt(e.clientX, e.clientY, fullZoom());
    } else lastTap = { x: e.clientX, y: e.clientY, t: e.timeStamp };
  } else {
    lastTap = null;
    // 右へなぞると前の写真、左へなぞると次の写真（写真アプリと同じ向き）
    if (zoom === 1 && Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.5) move(dx > 0 ? 1 : -1);
  }
});
addEventListener('pointercancel', e => { fingers.delete(e.pointerId); pinch = start = null; });
addEventListener('resize', applyZoom);
addEventListener('dragstart', e => e.preventDefault());
addEventListener('keydown', e => {
  wake();
  if (e.key === 'ArrowLeft') move(1);
  if (e.key === 'ArrowRight') move(-1);
});

let idleTimer = 0;
function wake() {
  document.body.classList.remove('idle');
  clearTimeout(idleTimer);
  idleTimer = setTimeout(() => document.body.classList.add('idle'), 4000);
}
wake();

// ===== 接続が切れたら知らせる =====
const lost = document.getElementById('lost');
lost.textContent = '接続が途切れています。つながり直すのを待っています。続くときは、この機器のWi-Fiと'
  + (location.hostname === '172.20.10.1' ? 'iPhoneのa-Shell' : '受け取る側') + 'を確かめてください';
let lastOk = Date.now(), misses = 0;

// ===== 遅れの場所を調べる表示（/view?diag=1 のときだけ） =====
const DIAG = location.search === '?diag=1';
const diagBox = document.getElementById('diag');
const diagLog = [], sec = v => v == null ? '不明' : v.toFixed(1) + '秒';
let diagHead = '', diagWorst = 0, diagFails = 0, loadingPhotos = 0;
function diagAdd(text) {
  if (!DIAG) return;
  diagLog.push(new Date().toTimeString().slice(0, 8) + ' ' + text);
  if (diagLog.length > 12) diagLog.shift();
}
function diagDraw() {
  if (!DIAG) return;
  diagBox.hidden = false;
  diagBox.textContent = diagHead + '\\n' + diagLog.join('\\n');
}

// 0.7秒ごとに「新しい写真が来た？」と聞くだけ。これが即時反映の正体。
async function poll() {
  const asked = performance.now();
  try {
    const info = await (await fetch('/api/latest' + (DIAG ? '?diag=1' : ''),   // 調べるときは長めに待ち、何秒かかったかを見る
      { cache: 'no-store', signal: AbortSignal.timeout(DIAG ? 15000 : 4000) })).json();
    // Wi-Fiを切り替えたら（家→カメラの直接接続など）住所表示も追いつかせる
    if (info.sender_url && info.sender_url !== shownSenderUrl) {
      shownSenderUrl = info.sender_url;
      document.getElementById('senderUrl').textContent = info.sender_url;
      document.getElementById('senderUrl2').textContent = info.sender_url;
      const qrSrc = '/qr.svg?v=' + encodeURIComponent(info.sender_url);
      document.getElementById('qrImg').src = qrSrc;
      document.getElementById('qrImg2').src = qrSrc;
    }
    if (typeof info.ftp_info === 'string') {
      document.getElementById('ftpInfo').textContent = info.ftp_info;
      document.getElementById('ftpInfo2').textContent = info.ftp_info;
    }
    const waited = (performance.now() - asked) / 1000;
    if (DIAG) {
      diagWorst = Math.max(diagWorst, waited);
      diagHead = `問い合わせ 今${sec(waited)}（iPhoneの中で${sec(info.diag.server)}） 最長${sec(diagWorst)} 失敗${diagFails}回`
        + ` / カメラから受信中${info.diag.receiving}枚 写真の読み込み中${loadingPhotos}枚`;
      if (waited > 1.5) diagAdd(`返事が遅い ${sec(waited)}（iPhoneの中で${sec(info.diag.server)}）`);
      if (!lost.hidden) diagAdd('つながり直した');
    }
    // 途切れる前から止まっている読み込みは、なかなか再開しない。つながり直したら始めからやり直す
    if (Date.now() - lastOk > 8000 && cancelLoad) { diagAdd('写真の読み込みをやり直す'); cancelLoad(false); await null; }
    lastOk = Date.now(); misses = 0; lost.hidden = true;
    if (info.version > shownVersion && info.photo) {
      const before = shownVersion;
      shownVersion = info.version;
      latestId = info.photo.id;
      loadList().catch(() => {});
      // 読み込めなかったら、次の回にもう一度試す
      const d = info.diag, name = info.photo.id.split('/').pop(), began = performance.now();
      if (DIAG) diagAdd(`${name} ${d.size ? (d.size / 1048576).toFixed(1) + 'MB' : ''} カメラ→iPhone ${sec(d.took)}、気づくまで ${sec(d.age)}`);
      loadingPhotos++;
      show(info.photo, true).then(ok => {
        loadingPhotos--;
        if (DIAG) diagAdd(`${name} iPhone→この画面 ${sec((performance.now() - began) / 1000)}${ok ? '' : '（失敗）'}`);
        if (!ok && shownVersion === info.version) shownVersion = before; });
    }
  } catch (err) {   // 受け口が止まっていたら次の回にまた聞く
    diagFails++;
    diagAdd(`返事なし ${sec((performance.now() - asked) / 1000)} ${err.name}（写真の読み込み中${loadingPhotos}枚）`);
    if (++misses >= 2 && Date.now() - lastOk > 5000) lost.hidden = false;
  }
  diagDraw();
  setTimeout(poll, 700);
}
poll();
</script>
</body>
</html>
"""


# iPhone・iPadがテザリング（インターネット共有）の親機になったときの自分の住所
HOTSPOT_IP = "172.20.10.1"


def is_hotspot_host() -> bool:
    """この機器がテザリングの親機かどうか。自分の住所でなければbindは失敗する。"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.bind((HOTSPOT_IP, 0))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def local_ip() -> str:
    """このパソコンのWi-Fi側の住所（192.168.x.x など）を調べる。"""
    # ネットのないWi-Fi（カメラの直接接続など）では、携帯回線側の住所が
    # 先に拾われてしまうことがあるので、192.168.で始まる住所を優先する
    candidates = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None,
                                       socket.AF_INET):
            address = info[4][0]
            if not address.startswith("127.") and address not in candidates:
                candidates.append(address)
    except OSError:
        pass
    for address in candidates:
        if address.startswith("192.168."):
            return address
    # テザリング中は、下の調べ方だと携帯回線側の住所が出てしまう
    if is_hotspot_host():
        return HOTSPOT_IP
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))  # 実際には送らず、使う回線だけ決める
        return sock.getsockname()[0]
    except OSError:
        pass
    finally:
        sock.close()
    if candidates:
        return candidates[0]
    return "127.0.0.1"


def current_sender_url(port: int) -> str:
    # 起動後にWi-Fiを切り替えても住所が追いつくよう、毎回調べ直す
    return f"http://{local_ip()}:{port}/"


def ftp_info_text() -> str:
    if not CAMERA_ENABLED:
        return ""
    return f"カメラFTP アドレス {local_ip()} ポート {FTP_PORT} 匿名ログイン"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # アクセスログは出さない
        pass

    def _send(self, body: bytes, content_type: str, status: int = 200,
              cache: str = "no-store"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/send"):
            self._send(SENDER_PAGE.encode(), "text/html; charset=utf-8")
        elif self.path in ("/view", "/view?diag=1", "/watch"):    # /watch は、カメラリモコンの見る人用と同じ住所
            url = current_sender_url(self.server.server_address[1])
            ftp_info = ftp_info_text()
            page = (VIEWER_PAGE.replace("__SENDER_URL__", url)
                    .replace("__FTP_INFO__", ftp_info))
            self._send(page.encode(), "text/html; charset=utf-8")
        elif self.path.startswith("/qr.svg"):
            url = current_sender_url(self.server.server_address[1])
            self._send(qr_svg(url), "image/svg+xml")
        elif self.path in ("/api/latest", "/api/latest?diag=1"):
            began = time.time()
            with state_lock:
                info = {"version": state["version"], "time": state["time"]}
                latest = state["path"]
            info["photo"] = None
            if latest:
                try:
                    info["photo"] = photo_info(Path(latest), {})
                except (OSError, ValueError):
                    pass  # 消された写真は出さない
            info["sender_url"] = current_sender_url(
                self.server.server_address[1])
            info["ftp_info"] = ftp_info_text()
            if self.path.endswith("diag=1"):
                now = time.time()
                took, ended, size = received.get(
                    Path(latest).name if latest else "", (None, None, None))
                info["diag"] = {
                    "server": now - began,        # この返事を作るのにかかった秒数
                    "receiving": len(receiving),  # カメラから受信中の枚数
                    "took": took,                 # カメラ→iPhone の秒数
                    "age": now - ended if ended else None,  # 届き終えてからの秒数
                    "size": size}
            self._send(json.dumps(info).encode(), "application/json")
        elif self.path == "/api/photos":
            self._send(json.dumps(list_photos()).encode(), "application/json")
        elif self.path.startswith("/photo?"):
            query = parse_qs(urlsplit(self.path).query)
            path = find_photo(query.get("id", [""])[0])
            try:
                body = path.read_bytes() if path else None
            except OSError:
                body = None
            if body is None:
                self._send(b"no such photo", "text/plain", status=404)
            else:
                # 住所に更新時刻が入っているので、見返すときは読み込み直さなくてよい
                self._send(body, "image/jpeg", cache="private, max-age=86400")
        elif self.path in ("/stop", "/stop-old"):
            # 止められるのは、受け口が動いている機器自身だけ
            if self.client_address[0] != "127.0.0.1":
                self._send(b"not allowed", "text/plain", status=403)
                return
            # /stop-old は、起動したばかりの受け口なら止めない。
            # 「写真受信」のショートカットが、消し忘れた古いほうだけを止めるため
            if (self.path == "/stop-old"
                    and time.time() - started_at < JUST_STARTED_SECONDS):
                self._send(b"just started", "text/plain")
                return
            self._send(b"stopped", "text/plain")
            stop_requested.set()
            threading.Thread(target=self.server.shutdown, daemon=True).start()
        elif self.path.startswith("/latest.jpg"):
            with state_lock:
                path = state["path"]
            if path and Path(path).exists():
                self._send(Path(path).read_bytes(), "image/jpeg")
            else:
                self._send(b"no photo yet", "text/plain", status=404)
        else:
            self._send(b"not found", "text/plain", status=404)

    def _post_star(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= 4096:
                raise ValueError
            data = json.loads(self.rfile.read(length))
            path = find_photo(str(data["id"]))
            star = data["star"] is True
        except (ValueError, KeyError, TypeError):
            self._send(b"bad request", "text/plain", status=400)
            return
        if path is None:
            self._send(b"no such photo", "text/plain", status=404)
            return
        try:
            set_star(path, star)
        except (OSError, ValueError):
            self._send(b"could not save", "text/plain", status=500)
            return
        self._send(json.dumps({"star": star}).encode(), "application/json")

    def do_POST(self):
        if self.path == "/star":
            self._post_star()
            return
        if self.path != "/upload":
            self._send(b"not found", "text/plain", status=404)
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BYTES:
            self._send(b"bad size", "text/plain", status=413)
            return
        data = self.rfile.read(length)
        # JPEG / PNG / WebP の先頭の印だけ確かめる
        if not (data[:2] == b"\xff\xd8" or data[:4] == b"\x89PNG"
                or data[:4] == b"RIFF"):
            self._send(b"not an image", "text/plain", status=415)
            return

        SAVE_DIR.mkdir(exist_ok=True)
        now = datetime.now()
        with state_lock:
            version = next_version()
            name = f"photo_{now:%Y%m%d_%H%M%S}_{version}.jpg"
            path = SAVE_DIR / name
            path.write_bytes(data)
            state["path"] = str(path)
            state["time"] = now.strftime("%H:%M:%S")
        print(f"受け取ったよ: {name}（{len(data) // 1024} KB）")
        self._send(json.dumps({"ok": True, "version": version}).encode(),
                   "application/json")


def watch_folder(folder: Path):
    """フォルダに新しい写真が入ったら表示画面へ出す（カメラ連携用）。

    FTP転送やテザー撮影ソフトが写真を置くフォルダを見張る。
    書き込み途中のファイルを表示しないよう、大きさが落ち着いてから出す。
    """
    extensions = {".jpg", ".jpeg", ".png", ".webp"}
    shown = None       # 表示済みの (パス, 大きさ, 更新時刻)
    candidate = None   # 前回見た最新の (パス, 大きさ, 更新時刻)
    while not stop_requested.wait(0.4):
        try:
            files = [p for p in folder.iterdir()
                     if p.is_file() and p.suffix.lower() in extensions]
            if files:
                newest = max(files, key=lambda p: p.stat().st_mtime)
                stat = newest.stat()
                current = (str(newest), stat.st_size, stat.st_mtime)
                if current == candidate and current != shown:
                    shown = current
                    with state_lock:
                        next_version()
                        state["path"] = str(newest)
                        state["time"] = datetime.fromtimestamp(
                            stat.st_mtime).strftime("%H:%M:%S")
                    print(f"フォルダから受け取ったよ: {newest.name}")
                candidate = current
        except OSError:
            pass  # フォルダが一時的に読めなくても見張り続ける


class FtpReceiver(threading.Thread):
    """カメラのFTP自動アップロードを受け取る最小限のFTPサーバー。

    受け取った写真は保存フォルダへ置き、フォルダ見張りが表示画面へ出す。
    ログインは匿名でよい（家のWi-Fi内だけの使い方を想定）。
    """

    ALLOWED = {".jpg", ".jpeg", ".png", ".webp", ".nef", ".heif", ".hif"}
    MAX_FILE = 200 * 1024 * 1024

    def __init__(self, folder: Path, port: int):
        super().__init__(daemon=True)
        self.folder = folder
        self.port = port
        self.clients = set()  # つながっているカメラ（止めるときに切る）

    def close_all(self):
        """待ち受けとカメラの接続を閉じる。

        a-Shellでは受け口を止めてもアプリは動き続けるので、
        閉じないまま終わると、次の受け口がポート2121を使えない。
        """
        stop_requested.set()
        for conn in list(self.clients):
            try:
                conn.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        self.join(5)

    def run(self):
        # Wi-Fiを切り替えると待ち受けが壊れることがある（iOS）。
        # そのときは待ち受けを作り直して受け続けられるようにする。
        warned = False
        while not stop_requested.is_set():
            listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                listener.bind(("0.0.0.0", self.port))
                listener.listen(5)
                listener.settimeout(1)  # 止める合図を1秒ごとに見る
                while not stop_requested.is_set():
                    try:
                        conn, addr = listener.accept()
                    except TimeoutError:
                        continue
                    self.clients.add(conn)
                    threading.Thread(target=self._serve_client,
                                     args=(conn, addr), daemon=True).start()
            except OSError as err:
                if err.errno == errno.EADDRINUSE and not warned:
                    warned = True
                    print(f"ポート{self.port}を前の受け口が使っていて、カメラの"
                          "受け口を開けないよ。a-Shellを完全に終了してから"
                          "起動し直してね", flush=True)
                stop_requested.wait(1)
            finally:
                listener.close()

    def _serve_client(self, conn: socket.socket, addr=None):
        # 接続の記録を残す。カメラ側でエラーになったとき、
        # どこまで進んだかをこの画面の文字で切り分けられる。
        print(f"FTP接続が来たよ: {addr[0] if addr else '?'}", flush=True)
        pasv_listener = None
        active_addr = None
        rest_offset = 0
        rename_from = None

        def reply(text: str):
            conn.sendall((text + "\r\n").encode())

        def open_data():
            nonlocal pasv_listener
            if pasv_listener is not None:
                pasv_listener.settimeout(30)
                data, _ = pasv_listener.accept()
                pasv_listener.close()
                pasv_listener = None
                return data
            if active_addr is not None:
                return socket.create_connection(active_addr, timeout=30)
            return None

        try:
            conn.settimeout(600)
            reader = conn.makefile("rb")
            reply("220 photo receiver ready")
            while True:
                line = reader.readline(4096)
                if not line:
                    break
                text = line.decode("utf-8", "ignore").strip()
                if not text:
                    continue
                parts = text.split(" ", 1)
                command = parts[0].upper()
                arg = parts[1].strip() if len(parts) > 1 else ""
                # パスワード以外のコマンドは記録する（切り分け用）
                shown = command if command == "PASS" else text
                print(f"  FTP ← {shown}", flush=True)

                if command == "USER":
                    reply("331 password required")
                elif command == "PASS":
                    reply("230 login successful")
                elif command == "SYST":
                    reply("215 UNIX Type: L8")
                elif command == "FEAT":
                    conn.sendall(b"211-Features:\r\n"
                                 b" MLST Type*;Size*;Modify*;\r\n"
                                 b"211 End\r\n")
                elif command in ("OPTS", "TYPE", "MODE", "STRU", "NOOP"):
                    reply("200 ok")
                elif command in ("PWD", "XPWD"):
                    reply('257 "/" is the current directory')
                elif command in ("CWD", "XCWD", "CDUP", "XCUP"):
                    reply("250 directory changed")
                elif command in ("MKD", "XMKD"):
                    reply('257 directory created')
                elif command in ("RMD", "XRMD"):
                    reply("250 directory removed")
                elif command in ("PASV", "EPSV"):
                    if pasv_listener is not None:
                        pasv_listener.close()
                    pasv_listener = socket.socket(socket.AF_INET,
                                                  socket.SOCK_STREAM)
                    pasv_listener.setsockopt(socket.SOL_SOCKET,
                                             socket.SO_REUSEADDR, 1)
                    pasv_listener.bind(("0.0.0.0", 0))
                    pasv_listener.listen(1)
                    active_addr = None
                    port = pasv_listener.getsockname()[1]
                    if command == "PASV":
                        # カメラが実際に接続してきた側の住所を返す。
                        # ネットのないWi-Fiで携帯回線側の住所を返すと、
                        # データ接続だけが届かず止まってしまう
                        ip = conn.getsockname()[0].replace(".", ",")
                        reply(f"227 Entering Passive Mode "
                              f"({ip},{port // 256},{port % 256})")
                    else:
                        reply(f"229 Entering Extended Passive Mode (|||{port}|)")
                elif command == "PORT":
                    nums = [int(n) for n in arg.split(",")]
                    active_addr = (".".join(str(n) for n in nums[:4]),
                                   nums[4] * 256 + nums[5])
                    reply("200 port ok")
                elif command == "EPRT":
                    fields = arg.split(arg[0]) if arg else []
                    if len(fields) >= 4:
                        active_addr = (fields[2], int(fields[3]))
                        reply("200 port ok")
                    else:
                        reply("501 bad EPRT")
                elif command == "REST":
                    rest_offset = int(arg or 0)
                    reply("350 restart position accepted")
                elif command in ("STOR", "APPE"):
                    name = Path(arg).name
                    if Path(name).suffix.lower() not in self.ALLOWED:
                        reply("553 only photo files are accepted")
                        continue
                    reply("150 opening data connection")
                    data = open_data()
                    if data is None:
                        reply("425 no data connection")
                        continue
                    self.folder.mkdir(parents=True, exist_ok=True)
                    temp = self.folder / f".{name}.{threading.get_ident()}.part"
                    total = 0
                    too_big = False
                    began = time.time()
                    receiving.add(temp.name)
                    try:
                        with open(temp, "wb") as out:
                            while True:
                                chunk = data.recv(65536)
                                if not chunk:
                                    break
                                total += len(chunk)
                                if total > self.MAX_FILE:
                                    too_big = True
                                    break
                                out.write(chunk)
                    finally:
                        receiving.discard(temp.name)
                    data.close()
                    received[name] = (time.time() - began, time.time(), total)
                    if too_big:
                        temp.unlink(missing_ok=True)
                        reply("552 file too large")
                    else:
                        temp.replace(self.folder / name)
                        print(f"カメラから受け取ったよ: {name}"
                              f"（{total // 1024} KB）", flush=True)
                        reply("226 transfer complete")
                    rest_offset = 0
                elif command == "RETR":
                    path = self.folder / Path(arg).name
                    if not path.exists():
                        reply("550 no such file")
                        continue
                    reply("150 opening data connection")
                    data = open_data()
                    if data is None:
                        reply("425 no data connection")
                        continue
                    data.sendall(path.read_bytes())
                    data.close()
                    reply("226 transfer complete")
                elif command == "MLST":
                    name = Path(arg).name if arg else ""
                    path = self.folder / name if name else None
                    if path is not None and path.is_file():
                        stamp = datetime.fromtimestamp(
                            path.stat().st_mtime).strftime("%Y%m%d%H%M%S")
                        conn.sendall(
                            ("250- Listing\r\n"
                             f" Type=file;Size={path.stat().st_size};"
                             f"Modify={stamp}; {name}\r\n"
                             "250 End\r\n").encode())
                    else:
                        conn.sendall(b"250- Listing\r\n"
                                     b" Type=dir;Modify=20260101000000; /\r\n"
                                     b"250 End\r\n")
                elif command in ("LIST", "NLST", "MLSD"):
                    reply("150 opening data connection")
                    data = open_data()
                    if data is None:
                        reply("425 no data connection")
                        continue
                    lines = []
                    if command == "MLSD":
                        lines.append("Type=cdir;Modify=20260101000000; .")
                        lines.append("Type=pdir;Modify=20260101000000; ..")
                    if self.folder.exists():
                        for p in sorted(self.folder.iterdir()):
                            if not p.is_file() or p.name.startswith("."):
                                continue
                            if command == "NLST":
                                lines.append(p.name)
                            elif command == "MLSD":
                                stamp = datetime.fromtimestamp(
                                    p.stat().st_mtime).strftime(
                                        "%Y%m%d%H%M%S")
                                lines.append(
                                    f"Type=file;Size={p.stat().st_size};"
                                    f"Modify={stamp}; {p.name}")
                            else:
                                stamp = datetime.fromtimestamp(
                                    p.stat().st_mtime).strftime("%b %d %H:%M")
                                lines.append(
                                    f"-rw-r--r-- 1 owner group "
                                    f"{p.stat().st_size} {stamp} {p.name}")
                    data.sendall(("\r\n".join(lines) +
                                  ("\r\n" if lines else "")).encode())
                    data.close()
                    reply("226 transfer complete")
                elif command == "SIZE":
                    path = self.folder / Path(arg).name
                    if path.exists():
                        reply(f"213 {path.stat().st_size}")
                    else:
                        reply("550 no such file")
                elif command == "MDTM":
                    path = self.folder / Path(arg).name
                    if path.exists():
                        stamp = datetime.fromtimestamp(
                            path.stat().st_mtime).strftime("%Y%m%d%H%M%S")
                        reply(f"213 {stamp}")
                    else:
                        reply("550 no such file")
                elif command == "DELE":
                    path = self.folder / Path(arg).name
                    if path.exists():
                        path.unlink()
                        reply("250 deleted")
                    else:
                        reply("550 no such file")
                elif command == "RNFR":
                    rename_from = self.folder / Path(arg).name
                    reply("350 ready for RNTO" if rename_from.exists()
                          else "550 no such file")
                elif command == "RNTO":
                    if rename_from is not None and rename_from.exists():
                        rename_from.replace(self.folder / Path(arg).name)
                        reply("250 renamed")
                    else:
                        reply("550 no such file")
                    rename_from = None
                elif command == "QUIT":
                    reply("221 bye")
                    break
                else:
                    reply("502 command not implemented")
        except (OSError, ValueError):
            pass
        finally:
            if pasv_listener is not None:
                pasv_listener.close()
            self.clients.discard(conn)
            conn.close()


def clean_photos(folder: Path):
    """たまった写真の枚数と大きさを見せ、選ばれたものだけ消す。

    消すのは一覧に出した写真だけ。数字以外やEnterだけなら何もしない。
    表示画面で★を付けた写真は、「★も含めて」を選ばない限り残す。
    """
    photos = []  # (パス, 大きさ, 受け取った日)
    if folder.is_dir():
        for p in folder.iterdir():
            # 受信が途中で切れた写真（.part）も、残っていれば一緒に扱う
            if p.is_file() and (p.suffix.lower() in FtpReceiver.ALLOWED
                                or (p.name.startswith(".")
                                    and p.suffix == ".part")):
                stat = p.stat()
                photos.append((p, stat.st_size,
                               datetime.fromtimestamp(stat.st_mtime).date()))
    if not photos:
        print("写真はたまっていないよ")
        return

    def megabytes(items) -> str:
        return f"{sum(size for _, size, _ in items) / 1024 / 1024:.0f} MB"

    try:
        stars = load_stars()
    except (OSError, ValueError):
        stars = {}
        print("注意: ★の記録が読めないので、★を付けた写真も消える対象になるよ")
    # RAWとJPEGを一緒に受け取っていたら、★の写真と同じ名前のRAWも残す
    starred = {p.stem for p, _, _ in photos
               if stars and is_starred(p, p.stat().st_mtime, stars)}
    keep = {item for item in photos if item[0].stem in starred}

    today = datetime.now().date()
    others = [item for item in photos if item not in keep]
    older = [item for item in others if item[2] < today]
    print(f"写真 {len(photos)}枚（{megabytes(photos)}）")
    for day in sorted({item[2] for item in photos}):
        count = sum(1 for item in photos if item[2] == day)
        print(f"  {day:%Y/%m/%d} : {count}枚")
    if keep:
        print(f"  ★ : {len(keep)}枚")
        print(f"1 = 今日より前の写真を消す・★は残す（{len(older)}枚）")
        print(f"2 = ★以外を全部消す（{len(others)}枚）")
        print(f"3 = ★も含めて全部消す（{len(photos)}枚）")
    else:
        print(f"1 = 今日より前の写真を消す（{len(older)}枚）")
        print(f"2 = 全部消す（{len(photos)}枚）")
    print("そのままEnter = 何もしない")
    try:
        answer = input("番号: ").strip()
    except (EOFError, KeyboardInterrupt):
        answer = ""
    if answer in ("1", "１"):
        targets = older
    elif answer in ("2", "２"):
        targets = others
    elif keep and answer in ("3", "３"):
        targets = photos
    else:
        print("何も消していないよ")
        return
    deleted = []
    for item in targets:
        try:
            item[0].unlink()
            deleted.append(item)
        except OSError as err:
            print(f"消せなかったよ: {item[0].name}（{err}）")
    print(f"{len(deleted)}枚（{megabytes(deleted)}）消したよ。"
          f"残りは{len(photos) - len(deleted)}枚")


class ListenerBroken(Exception):
    """表示画面の待ち受けが壊れた合図。"""


class ViewerServer(ThreadingHTTPServer):
    def get_request(self):
        # 標準の動きだとOSErrorは黙って無視され、壊れたまま回り続ける。
        # 別の例外に変えて、作り直しへ進ませる。
        try:
            return super().get_request()
        except OSError as err:
            raise ListenerBroken from err


def check_viewer(current: dict, port: int):
    """表示画面に自分でつないでみて、続けて2回だめなら作り直させる。"""
    failures = 0
    while not stop_requested.wait(3):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=3).close()
            failures = 0
        except OSError:
            failures += 1
            if failures >= 2:
                failures = 0
                current["server"].shutdown()


def serve_viewer(server: ThreadingHTTPServer, port: int):
    """表示画面を出し続ける。a-Shellが裏に回るなどして
    待ち受けが壊れたら、作り直して再開する。"""
    current = {"server": server}
    threading.Thread(target=check_viewer, args=(current, port),
                     daemon=True).start()
    while True:
        try:
            current["server"].serve_forever()
        except (ListenerBroken, OSError, ValueError):
            pass
        current["server"].server_close()
        if stop_requested.is_set():
            return
        while True:
            try:
                current["server"] = ViewerServer(("0.0.0.0", port), Handler)
                break
            except OSError:
                time.sleep(1)
        print("表示画面の受け口を作り直したよ", flush=True)


def announce_address(ip: str, port: int):
    """起動後にテザリングやWi-Fiを切り替えたら、新しい住所を知らせる。"""
    while not stop_requested.wait(3):
        now = local_ip()
        if now != ip and now != "127.0.0.1":
            ip = now
            print("住所が変わったよ。これからはこっちを使ってね。")
            print(f"  別の機器で表示 : http://{ip}:{port}/view")
            if CAMERA_ENABLED:
                print(f"  カメラのFTP    : {ip} ポート {FTP_PORT}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="スマホの写真をパソコンに即時表示")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-open", action="store_true",
                        help="表示ページを自動で開かない")
    parser.add_argument("--watch", metavar="フォルダ",
                        help="このフォルダに新しい写真が入ったら表示する（カメラ連携用）")
    parser.add_argument("--camera", action=argparse.BooleanOptionalAction,
                        default=True,
                        help="カメラのFTP自動アップロードを受け取る（既定で有効。"
                             "止めるなら --no-camera）")
    parser.add_argument("--ftp-port", type=int, default=2121,
                        help="FTPの受け口のポート（既定2121）")
    parser.add_argument("--clean", action="store_true",
                        help="受け取った写真を確認してから消す（受け口は起動しない）")
    args = parser.parse_args()
    if args.clean:
        clean_photos(SAVE_DIR)
        return

    global SENDER_URL, FTP_PORT, CAMERA_ENABLED
    FTP_PORT = args.ftp_port
    CAMERA_ENABLED = args.camera
    server = ViewerServer(("0.0.0.0", args.port), Handler)
    ip = local_ip()
    SENDER_URL = f"http://{ip}:{args.port}/"
    print("起動したよ。スマホとパソコンを同じWi-Fiにつないでね。")
    print(f"  スマホで開く住所 : {SENDER_URL}（表示画面のQRコードでも開ける）")
    print(f"  パソコンの表示   : http://localhost:{args.port}/view")
    print(f"  別の機器で表示   : http://{ip}:{args.port}/view")
    if args.watch:
        folder = Path(args.watch).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        folder = folder.resolve()
        if folder not in photo_dirs:
            photo_dirs.append(folder)
        threading.Thread(target=watch_folder, args=(folder,),
                         daemon=True).start()
        print(f"  見張るフォルダ   : {folder}")
    ftp = None
    if args.camera:
        SAVE_DIR.mkdir(parents=True, exist_ok=True)
        ftp = FtpReceiver(SAVE_DIR, args.ftp_port)
        ftp.start()
        threading.Thread(target=watch_folder, args=(SAVE_DIR,),
                         daemon=True).start()
        print("カメラ側の設定（FTPサーバーに接続）:")
        print(f"  サーバーの種類 : FTP")
        print(f"  アドレス       : {ip}")
        print(f"  ポート番号     : {args.ftp_port}")
        print(f"  ログイン       : 匿名ログイン、保存先はホームフォルダー")
        print(f"  オプション     : 自動アップロード ON")
    print("止めるときは Ctrl+C")
    if not args.no_open:
        def open_viewer():
            try:
                webbrowser.open(f"http://localhost:{args.port}/view")
            except Exception:
                pass  # iPadのa-Shellなど、開けない環境では手で開いてもらう
        threading.Timer(0.5, open_viewer).start()
    threading.Thread(target=announce_address, args=(ip, args.port),
                     daemon=True).start()
    try:
        serve_viewer(server, args.port)
    except KeyboardInterrupt:
        print()
    finally:
        stop_requested.set()
        if ftp is not None:
            ftp.close_all()
    print("止めたよ")


if __name__ == "__main__":
    main()
