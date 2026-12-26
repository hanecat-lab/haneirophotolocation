#!/usr/bin/env python3
"""
Nikon Z5II をブラウザから操作する、シンプルなリモコン。

できることは3つだけ:
  1. カメラが見ている映像（ライブビュー）を全画面に出す
  2. 丸いボタンでシャッターを切る（ピントを合わせてから撮影）
  3. 撮った写真を全画面に出す（カメラ本体のシャッターで撮った写真も）

使い方（iPhoneの a-Shell。テザリングはオンにしておく）:
  python3 ~/Documents/camera_remote.py
そのあと、iPhoneのWi-Fiにつないだ別の機器のブラウザで
  http://172.20.10.1:8766/
を開く。撮影中は a-Shell を前面に出したままにする。

最初の1回だけ、camera_check.py でペア設定を済ませておくこと。
同じ場所に camera_check.py と photo_receiver.py が必要。
写真の原本はカメラのカードに残り、このプログラムは保存しない。

注意: 同じWi-Fiにつないだ人は誰でもこの画面を開き、シャッターを切れる。
"""

import argparse
import json
import queue
import struct
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit

from camera_check import (
    BUSY, CAPTURE, CLOSE_SESSION, END_LIVE, LIVE_IMAGE, OK, OPEN_SESSION,
    START_LIVE, Camera, InitRefused, code_text, find_camera, load_state,
    read_packet, send_packet, wait_ready)
from photo_receiver import ListenerBroken, ViewerServer

HTTP_PORT = 8766
OBJECT_INFO, GET_OBJECT, LARGE_THUMB, GET_EVENT = 0x1008, 0x1009, 0x90C4, 0x90C7
EVENT_OBJECT_ADDED = 0x4002
FORMAT_JPEG = 0x3801
AF_THEN_SHOOT = 0xFFFFFFFE
OUT_OF_FOCUS = 0xA002

FRAME_SECONDS = 1 / 30      # これより速く受け取っても見た目は変わらず、電池だけ減る
IDLE_SECONDS = 10           # 誰も見ていなければライブビューを止める

stop = threading.Event()


class Shared:
    """カメラ係とブラウザ係が共有する、今の状態。"""

    def __init__(self):
        self.changed = threading.Condition()
        self.connected = False
        self.message = "カメラを探しています"
        self.notice = ""        # 1回だけ見せるお知らせ
        self.notice_id = 0
        self.shooting = False
        self.frame, self.frame_id = b"", 0
        self.photo, self.photo_id = b"", 0
        self.watched_at = 0.0
        self.orders = queue.Queue()

    def set(self, **values):
        with self.changed:
            if values.get("notice"):
                self.notice_id += 1
                print(values["notice"], flush=True)
            if values.get("message") and values["message"] != self.message:
                print(values["message"], flush=True)
            for name, value in values.items():
                setattr(self, name, value)
            self.changed.notify_all()


shared = Shared()


# ===== カメラ係 =====
class RemoteCamera(Camera):
    """お知らせの中身（写真の番号）も受け取るカメラ。"""

    def __init__(self, sock, guid):
        self.added = queue.Queue()
        self.seen = set()       # 同じお知らせが2つの経路で届くことがある
        super().__init__(sock, guid)

    def object_added(self, handle: int):
        if handle not in self.seen:
            self.seen.add(handle)
            self.added.put(handle)

    def _read_events(self):
        try:
            while True:
                kind, body = read_packet(self.evt)
                if kind == 13:
                    send_packet(self.evt, 14)
                elif kind == 8 and len(body) >= 10:
                    code, _, handle = struct.unpack_from("<HII", body)
                    if code == EVENT_OBJECT_ADDED:
                        self.object_added(handle)
        except (OSError, ValueError):
            pass
        self.closed = True

    def poll_events(self):
        """お知らせ用の接続に届かない場合に備え、カメラにも直接聞く。"""
        code, data = self.call(GET_EVENT)
        if code != OK or len(data) < 2:
            return
        count = min(struct.unpack_from("<H", data)[0], (len(data) - 2) // 6)
        for i in range(count):
            event, handle = struct.unpack_from("<HI", data, 2 + 6 * i)
            if event == EVENT_OBJECT_ADDED:
                self.object_added(handle)


def shoot(camera: RemoteCamera):
    shared.set(shooting=True)
    try:
        code, _ = camera.call(CAPTURE, AF_THEN_SHOOT, 0)    # カードに保存
        if code == OK:
            code = wait_ready(camera, 60)       # 長時間露光の間も待つ
        if code == OUT_OF_FOCUS:
            shared.set(notice="ピントが合わず、撮れませんでした")
        elif code != OK:
            shared.set(notice=f"撮れませんでした（{code_text(code)}）")
    finally:
        shared.set(shooting=False)


def fetch_photo(camera: RemoteCamera, handle: int):
    code, info = camera.call(OBJECT_INFO, handle)
    kind = struct.unpack_from("<H", info, 4)[0] if code == OK and len(info) >= 6 else 0
    # JPEGは原本を、RAWなどはカメラが作った大きめの見本を受け取る
    tries = [GET_OBJECT, LARGE_THUMB] if kind == FORMAT_JPEG else [LARGE_THUMB]
    for op in tries:
        code, data = camera.call(op, handle)
        start = data.find(b"\xff\xd8\xff")
        if code == OK and start >= 0:
            shared.set(photo=data[start:], photo_id=int(time.time() * 1000))
            print(f"写真を受け取りました（{len(data) / 1024:.0f}KB、命令 {op:04X}）", flush=True)
            return
        print(f"写真の受け取り 命令 {op:04X}: {code_text(code)}", flush=True)
    shared.set(notice=f"撮れましたが、写真を取り出せません（{code_text(code)}）")


def work(camera: RemoteCamera):
    """つながっている間、注文・写真・映像を順番にさばく。"""
    live, retry_at, asked_at = False, 0.0, 0.0
    try:
        while not stop.is_set():
            began = time.monotonic()
            if camera.closed:
                raise ConnectionError("カメラが接続を切った")
            try:
                shared.orders.get_nowait()
                shoot(camera)
            except queue.Empty:
                pass
            if began - asked_at > 0.3:
                asked_at = began
                camera.poll_events()
            while not camera.added.empty():
                fetch_photo(camera, camera.added.get())

            wanted = began - shared.watched_at < IDLE_SECONDS
            if wanted and not live and began >= retry_at:
                code, _ = camera.call(START_LIVE)
                if code in (OK, BUSY):
                    code = wait_ready(camera, 5)
                live = code == OK
                retry_at = began + 2
                shared.set(message="" if live else
                           f"映像を始められません（{code_text(code)}）")
            elif live and not wanted:
                camera.call(END_LIVE)
                live = False
            if live:
                code, data = camera.call(LIVE_IMAGE)
                start = data.find(b"\xff\xd8\xff")
                if code == OK and start >= 0:
                    if data[start:] != shared.frame:
                        shared.set(frame=data[start:], frame_id=shared.frame_id + 1)
                elif code != BUSY:      # 再生画面を開いたときなど、映像が止まった
                    live = False
            stop.wait(max(0.001 if live else 0.05,
                          (FRAME_SECONDS if live else 0) - (time.monotonic() - began)))
    finally:
        try:
            if live:
                camera.call(END_LIVE)
            camera.call(CLOSE_SESSION)
        except (OSError, struct.error):
            pass


def camera_loop(ip, guid: bytes):
    """切れてもつなぎ直し続ける。"""
    while not stop.is_set():
        camera = None
        pause = 2
        shared.set(connected=False, message="カメラを探しています")
        try:
            sock = find_camera(ip, 30)
            if sock is None:
                continue
            camera = RemoteCamera(sock, guid)
            code, _ = camera.call(OPEN_SESSION, 1)
            if code not in (OK, 0x201E):
                raise ConnectionError(code_text(code))
            while not shared.orders.empty():    # 切れている間に押された分は捨てる
                shared.orders.get_nowait()
            shared.set(connected=True, message="カメラとつながりました")
            work(camera)
        except InitRefused as err:
            shared.set(message=f"カメラに断られました（{err}）。"
                               "camera_check.py --pair でペア設定をやり直してください")
            pause = 5
        except (OSError, struct.error) as err:
            shared.set(message=f"カメラとの接続が切れました（{err}）")
        finally:
            shared.set(connected=False)
            if camera:
                camera.close()
        stop.wait(pause)


# ===== ブラウザ係 =====
PAGE = """<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<title>カメラリモコン</title>
<style>
  * { box-sizing:border-box; -webkit-tap-highlight-color:transparent; }
  html,body { margin:0; height:100%; background:#000; color:#fff; overflow:hidden;
    font:16px/1.5 system-ui,-apple-system,"Hiragino Sans",sans-serif;
    -webkit-user-select:none; user-select:none; touch-action:manipulation; }
  #live,#photo { position:fixed; inset:0; width:100%; height:100%; object-fit:contain; background:#000; }
  #photo { z-index:2; }
  [hidden] { display:none !important; }
  #status { position:fixed; z-index:4; left:50%; top:calc(16px + env(safe-area-inset-top));
    transform:translateX(-50%); max-width:90%; padding:8px 18px; border-radius:20px;
    background:rgba(0,0,0,.7); border:1px solid rgba(255,255,255,.25); text-align:center; }
  button { padding:0; color:inherit; font:inherit; cursor:pointer; }
  button:focus-visible { outline:3px solid #6cf; outline-offset:3px; }
  #shoot { position:fixed; z-index:3; width:84px; height:84px; border-radius:50%;
    border:5px solid #fff; background:none; right:calc(24px + env(safe-area-inset-right));
    top:50%; margin-top:-42px; filter:drop-shadow(0 1px 4px rgba(0,0,0,.8)); }
  #shoot::before { content:""; position:absolute; inset:5px; border-radius:50%; background:#fff; }
  #shoot:active::before { background:#bbb; }
  #shoot:disabled { opacity:.35; }
  #last { position:fixed; z-index:3; width:72px; height:72px; border-radius:12px; overflow:hidden;
    border:2px solid #fff; background:#222; left:calc(24px + env(safe-area-inset-left));
    bottom:calc(24px + env(safe-area-inset-bottom)); }
  #last img { width:100%; height:100%; object-fit:cover; display:block; }
  @media (orientation:portrait) {
    #shoot { right:auto; left:50%; margin-left:-42px; top:auto; margin-top:0;
      bottom:calc(24px + env(safe-area-inset-bottom)); }
  }
</style></head><body>
<img id="live" alt="カメラの映像" hidden>
<img id="photo" alt="撮った写真" hidden>
<div id="status" role="status">つないでいます</div>
<button id="last" aria-label="最後に撮った写真を見る" hidden><img id="thumb" alt=""></button>
<button id="shoot" aria-label="シャッターを切る" disabled></button>
<script>
const $ = id => document.getElementById(id);
const live = $('live'), photo = $('photo'), statusBox = $('status'), shootBtn = $('shoot');
const wait = ms => new Promise(r => setTimeout(r, ms));
const PHOTO_SECONDS = 4;            // 撮った写真を自動で見せる長さ
let state = null, frameId = 0, liveUrl = '', photoId = null, noticeId = null;
let notice = '', noticeUntil = 0, hideTimer = 0, sending = false;

function draw() {
  const lost = !state;
  let text = lost ? 'iPhoneとの接続が切れています' : state.message;
  if (!lost && Date.now() < noticeUntil) text = notice;
  if (!lost && state.shooting) text = '撮影中';
  statusBox.textContent = text;
  statusBox.hidden = !text;
  shootBtn.disabled = lost || !state.connected || state.shooting || sending;
}
function say(text) { notice = text; noticeUntil = Date.now() + 4000; draw(); }

function showPhoto(auto) {
  clearTimeout(hideTimer);
  photo.hidden = false;
  if (auto) hideTimer = setTimeout(hidePhoto, PHOTO_SECONDS * 1000);
}
function hidePhoto() { clearTimeout(hideTimer); photo.hidden = true; }

function loadPhoto(id, first) {
  const image = new Image();
  image.onload = () => {
    if (id !== photoId) return;
    photo.src = $('thumb').src = image.src;
    $('last').hidden = false;
    if (!first) showPhoto(true);    // 開いた直後は、前の写真を勝手に広げない
  };
  image.onerror = () => { if (id === photoId) photoId = -1; };   // 次の確認でもう一度読む
  image.src = '/photo?id=' + id;
}

async function watchState() {
  for (;;) {
    try {
      const next = await (await fetch('/api/state',
        { cache: 'no-store', signal: AbortSignal.timeout(4000) })).json();
      const first = photoId === null;
      state = next;
      if (next.photo !== photoId) {
        photoId = next.photo;
        if (photoId) loadPhoto(photoId, first);
      }
      if (noticeId !== null && next.noticeId !== noticeId) say(next.notice);
      noticeId = next.noticeId;
    } catch { state = null; }
    draw();
    await wait(400);
  }
}

async function watchLive() {
  for (;;) {
    if (!photo.hidden || document.hidden) { await wait(100); continue; }
    try {
      const res = await fetch('/api/frame?after=' + frameId,
        { cache: 'no-store', signal: AbortSignal.timeout(4000) });
      if (res.status !== 200) continue;     // 新しい映像がまだない（サーバー側で待っている）
      frameId = +res.headers.get('X-Frame');
      const url = URL.createObjectURL(await res.blob());
      const old = liveUrl;
      live.src = liveUrl = url;
      try { await live.decode(); } catch {}
      live.hidden = false;
      if (old) URL.revokeObjectURL(old);
    } catch { await wait(500); }
  }
}

shootBtn.onclick = async () => {
  hidePhoto();
  sending = true; draw();
  try {
    const res = await fetch('/api/shoot', { method: 'POST', headers: { 'X-Remote': '1' },
      signal: AbortSignal.timeout(4000) });
    if (res.ok) { if (state) state.shooting = true; } else say('今は撮れません');
  } catch { say('iPhoneに届きませんでした'); }
  sending = false; draw();
};
photo.onclick = hidePhoto;
$('last').onclick = () => photo.hidden ? showPhoto(false) : hidePhoto();
watchState();
watchLive();
</script></body></html>
"""


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"       # 1コマごとにつなぎ直さないため
    disable_nagle_algorithm = True      # 小さな返事をためずにすぐ送る
    timeout = 30

    def log_message(self, *args):
        pass

    def _send(self, body: bytes, kind: str, status: int = 200, headers=()):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _from_local(self) -> bool:
        """携帯回線の側から開かれたら断る。"""
        if self.connection.getsockname()[0].startswith(("127.", "172.20.10.", "192.168.")):
            return True
        self.close_connection = True
        self._send(b"", "text/plain", 403)
        return False

    def do_GET(self):
        if not self._from_local():
            return
        url = urlsplit(self.path)
        if url.path == "/":
            self._send(PAGE.encode(), "text/html; charset=utf-8")
        elif url.path == "/api/state":
            with shared.changed:
                state = {"connected": shared.connected, "message": shared.message,
                         "shooting": shared.shooting, "photo": shared.photo_id,
                         "notice": shared.notice, "noticeId": shared.notice_id}
            self._send(json.dumps(state).encode(), "application/json")
        elif url.path == "/api/frame":
            shared.watched_at = time.monotonic()
            after = parse_qs(url.query).get("after", [""])[0]
            with shared.changed:
                fresh = shared.changed.wait_for(
                    lambda: shared.frame and str(shared.frame_id) != after, 1)
                frame, number = shared.frame, shared.frame_id
            if fresh:
                self._send(frame, "image/jpeg", headers=[("X-Frame", str(number))])
            else:
                self.send_response(204)
                self.end_headers()
        elif url.path == "/photo" and shared.photo:
            self._send(shared.photo, "image/jpeg")
        else:
            self._send(b"", "text/plain", 404)

    def do_POST(self):
        if not self._from_local():
            return
        # この見出しは、よそのページからは付けられない（勝手に撮られないため）
        if self.path != "/api/shoot" or self.headers.get("X-Remote") != "1":
            self.close_connection = True
            self._send(b"", "text/plain", 403)
            return
        with shared.changed:
            ready = shared.connected and not shared.shooting and shared.orders.empty()
            if ready:
                shared.orders.put("shoot")
        self._send(b"", "text/plain", 200 if ready else 409)


class RemoteServer(ViewerServer):
    daemon_threads = True
    block_on_close = False

    def handle_error(self, request, client_address):
        pass        # 画面が閉じられただけのエラーは出さない


def serve(port: int):
    """a-Shellが裏に回って待ち受けが壊れたら、作り直して続ける。"""
    current = {}

    def check():
        failures = 0
        while not stop.wait(3):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=3).close()
                failures = 0
            except OSError:
                failures += 1
                if failures >= 2 and "server" in current:
                    failures = 0
                    current["server"].shutdown()

    current["server"] = RemoteServer(("0.0.0.0", port), Handler)
    threading.Thread(target=check, daemon=True).start()
    try:
        while True:
            try:
                current["server"].serve_forever()
            except (ListenerBroken, OSError, ValueError):
                pass
            current["server"].server_close()
            while True:
                try:
                    current["server"] = RemoteServer(("0.0.0.0", port), Handler)
                    break
                except OSError:
                    time.sleep(1)
    finally:
        current["server"].server_close()


def main():
    parser = argparse.ArgumentParser(description="カメラをブラウザから操作する")
    parser.add_argument("--ip", help="カメラの住所（分かっているとき）")
    parser.add_argument("--port", type=int, default=HTTP_PORT)
    args = parser.parse_args()
    state = load_state()
    if not state["paired"]:
        print("先に camera_check.py でペア設定を済ませてください")
        return
    print("別の機器のブラウザで開く住所:")
    print(f"  http://172.20.10.1:{args.port}/")
    print("止めるときは Ctrl+C", flush=True)
    worker = threading.Thread(target=camera_loop, daemon=True,
                              args=(args.ip, bytes.fromhex(state["guid"])))
    worker.start()
    try:
        serve(args.port)
    except KeyboardInterrupt:
        print()
    finally:
        stop.set()
        worker.join(5)      # ライブビューを止めてから離れる
    print("止めました")


if __name__ == "__main__":
    main()
