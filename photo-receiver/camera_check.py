#!/usr/bin/env python3
"""
Nikon Z5II を Wi-Fi で操作できるかを確かめるだけのプログラム。

カメラの「コンピューターと接続」に接続し（PTP/IP、ポート15740）、次の順に試す:
  1. カメラを探してつなぐ
  2. ペア設定をする（初回だけ。カメラの番号と見比べる）
  3. ライブビューを5秒受け取り、1秒に何コマ届くかを測る
  4. 希望したときだけ、シャッターを1回切る

使い方（iPhoneの a-Shell）:
  python3 ~/Documents/camera_check.py
  python3 ~/Documents/camera_check.py --pair          ペア設定をやり直す
  python3 ~/Documents/camera_check.py --ip 172.20.10.3  カメラの住所を直接指定する

結果はこのファイルと同じ場所に残る:
  camera_check_log.txt  画面に出た内容
  camera_check.jpg      ライブビューの最後の1コマ
  camera_check.json     ペア設定の控え（消すとペア設定からやり直し）

photo_receiver.py（写真中継）とは別に動き、そちらには何も影響しない。
"""

import argparse
import json
import select
import socket
import struct
import threading
import time
import unicodedata
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE_FILE = HERE / "camera_check.json"
LOG_FILE = HERE / "camera_check_log.txt"
FRAME_FILE = HERE / "camera_check.jpg"

PORT = 15740
HOTSPOT_IP = "172.20.10.1"
CLIENT_NAME = "photo-relay"
FIND_SECONDS = 180          # カメラが見つかるまで待つ長さ
CONFIRM_SECONDS = 60        # カメラ側の確認を待つ長さ
LIVE_SECONDS = 5

# PTPの命令。0x9xxx はNikon独自
GET_DEVICE_INFO, OPEN_SESSION, CLOSE_SESSION = 0x1001, 0x1002, 0x1003
GET_PROP = 0x1015
CHANGE_CAMERA_MODE, DEVICE_READY = 0x90C2, 0x90C8
START_LIVE, END_LIVE, LIVE_IMAGE, LIVE_IMAGE_EX = 0x9201, 0x9202, 0x9203, 0x9428
CAPTURE = 0x9207
PAIR_CODE, PAIR_CONFIRM = 0x952B, 0x935A
PROP_BATTERY, PROP_LIVE_PROHIBIT = 0x5001, 0xD1A4
EVENT_INFO_CHANGED = 0x4008

OK, BUSY = 0x2001, 0x2019
CODE_NAMES = {
    0x2001: "OK", 0x2002: "一般エラー", 0x2003: "セッションなし",
    0x2005: "この命令に非対応", 0x200A: "この設定値に非対応",
    0x200F: "アクセス拒否", 0x2019: "処理中", 0x201D: "引数が不正",
    0x201E: "セッションは開始済み", 0xA002: "ピントが合わない",
    0xA003: "操作の切り替えに失敗", 0xA004: "今の状態ではできない",
    0xA00B: "ライブビューが動いていない",
}

log_lines = []


def say(text: str = ""):
    print(text, flush=True)
    log_lines.append(f"{time.strftime('%H:%M:%S')} {text}" if text else "")


def ask(text: str):
    """y か n が入力されるまで聞く。入力できない環境では None を返す。

    待っている間に押されたEnterが残っていると空の答えが届くので、読み飛ばす。
    """
    while True:
        try:
            answer = input(text)
        except EOFError:
            say()
            say("この環境では文字の入力を受け取れませんでした")
            return None
        log_lines.append(f"{time.strftime('%H:%M:%S')} {text}{answer!r}")
        answer = unicodedata.normalize("NFKC", answer).strip().lower()  # 全角のｙも可
        if answer in ("y", "n"):
            return answer


def code_text(code: int) -> str:
    return f"0x{code:04X} {CODE_NAMES.get(code, '')}".strip()


class InitRefused(Exception):
    """カメラが、つなぐ相手として受け入れなかった。"""


# ===== 通信 =====
def read_exact(sock, size: int) -> bytes:
    data = bytearray()
    while len(data) < size:
        part = sock.recv(min(65536, size - len(data)))
        if not part:
            raise ConnectionError("カメラが接続を切った")
        data += part
    return bytes(data)


def read_packet(sock):
    length, kind = struct.unpack("<II", read_exact(sock, 8))
    if not 8 <= length <= 64 * 1024 * 1024:
        raise ConnectionError(f"おかしな長さの返事（{length}）")
    return kind, read_exact(sock, length - 8)


def send_packet(sock, kind: int, body: bytes = b""):
    sock.sendall(struct.pack("<II", 8 + len(body), kind) + body)


def init_command(sock, guid: bytes):
    """最初の名乗り。(接続番号, カメラ名) を返す。"""
    name = (CLIENT_NAME + "\0").encode("utf-16-le")
    send_packet(sock, 1, guid + name + struct.pack("<I", 0x00010000))
    kind, body = read_packet(sock)
    if kind == 5:
        reason = struct.unpack_from("<I", body)[0] if len(body) >= 4 else 0
        raise InitRefused(f"理由 0x{reason:08X}")
    if kind != 2 or len(body) < 20:
        raise ConnectionError(f"名乗りへの返事が想定外（種類{kind}）")
    camera = body[20:-4].decode("utf-16-le", "replace").split("\0")[0]
    return struct.unpack_from("<I", body)[0], camera


class Camera:
    def __init__(self, sock, guid: bytes):
        self.cmd = sock
        self.evt = None
        self.transaction = 0
        self.events = []
        self.event_arrived = threading.Condition()
        self.closed = False
        try:
            number, self.name = init_command(sock, guid)
            self.evt = socket.create_connection(sock.getpeername()[:2], 10)
            send_packet(self.evt, 3, struct.pack("<I", number))
            kind, _ = read_packet(self.evt)
            if kind != 4:
                raise ConnectionError(f"お知らせ用の接続が断られた（種類{kind}）")
        except BaseException:
            self.close()
            raise
        self.evt.settimeout(None)
        threading.Thread(target=self._read_events, daemon=True).start()

    def _read_events(self):
        try:
            while True:
                kind, body = read_packet(self.evt)
                if kind == 13:      # 生存確認。返事をしないと切られる
                    send_packet(self.evt, 14)
                elif kind == 8 and len(body) >= 2:
                    with self.event_arrived:
                        self.events.append(struct.unpack_from("<H", body)[0])
                        self.event_arrived.notify_all()
        except (OSError, ValueError):
            pass
        with self.event_arrived:
            self.closed = True
            self.event_arrived.notify_all()

    def wait_event(self, code: int, seconds: float) -> str:
        """"event"（届いた）、"closed"（切れた）、"timeout" のどれかを返す。"""
        with self.event_arrived:
            self.event_arrived.wait_for(
                lambda: code in self.events or self.closed, seconds)
            if code in self.events:
                return "event"
            return "closed" if self.closed else "timeout"

    def call(self, op: int, *params):
        """命令を1つ送り、(結果の番号, データ) を返す。"""
        # OpenSession だけは通し番号0、その後は1から
        number = 0 if op == OPEN_SESSION else self.transaction
        self.transaction = number + 1
        send_packet(self.cmd, 6, struct.pack(
            f"<IHI{len(params)}I", 1, op, number, *params))
        data = bytearray()
        while True:
            kind, body = read_packet(self.cmd)
            if kind in (10, 12):
                data += body[4:]
            elif kind == 7:
                return struct.unpack_from("<H", body)[0], bytes(data)

    def close(self):
        for sock in (self.evt, self.cmd):
            if sock:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                sock.close()


# ===== カメラを探す =====
def owns_address(address: str) -> bool:
    """自分の住所でなければbindは失敗する。"""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.bind((address, 0))
            return True
        except OSError:
            return False


def candidates() -> list:
    if owns_address(HOTSPOT_IP):    # テザリングの子機は .2〜.14
        return [f"172.20.10.{n}" for n in range(2, 15)]
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.connect(("192.168.1.1", 80))   # 送らず、使う回線だけ決める
            own = sock.getsockname()[0]
        except OSError:
            return []
    if not own.startswith(("192.168.", "10.", "172.")):
        return []
    base = own.rsplit(".", 1)[0]
    return [f"{base}.{n}" for n in range(1, 255) if f"{base}.{n}" != own]


def try_connect(addresses, seconds: float = 1.5):
    """全部の住所へ同時に接続を試し、最初につながったものを返す。"""
    waiting, found = [], None
    for address in addresses:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setblocking(False)
        try:
            sock.connect_ex((address, PORT))
            waiting.append(sock)
        except OSError:
            sock.close()
    end = time.monotonic() + seconds
    while waiting and found is None and time.monotonic() < end:
        _, ready, bad = select.select([], waiting, waiting, 0.2)
        for sock in set(ready + bad):
            waiting.remove(sock)
            if found is None and not sock.getsockopt(
                    socket.SOL_SOCKET, socket.SO_ERROR):
                found = sock
            else:
                sock.close()
    for sock in waiting:
        sock.close()
    if found:
        found.settimeout(10)
    return found


def find_camera(ip, seconds: float = FIND_SECONDS):
    end = time.monotonic() + seconds
    told = None
    while time.monotonic() < end:
        addresses = [ip] if ip else candidates()
        if addresses != told:
            told = addresses
            say(f"カメラを探しています（{addresses[0]} 〜 {addresses[-1]}）" if addresses
                else "Wi-Fiの住所が見つかりません。テザリングの画面を確認してください")
        sock = try_connect(addresses)
        if sock:
            return sock
        time.sleep(1)
    say("カメラが見つかりませんでした。カメラの接続画面と、iPhoneの設定アプリで"
        "a-Shellの「ローカルネットワーク」がオンかを確認してください")
    return None


def connect(ip, guid: bytes, seconds: float = FIND_SECONDS):
    """見つかるまで探してつなぐ。見つからなければ None。"""
    end = time.monotonic() + seconds
    while True:
        sock = find_camera(ip, max(1, end - time.monotonic()))
        if sock is None:
            return None
        try:
            return Camera(sock, guid)
        except OSError as err:      # Wi-Fiの入れ直し中などは、少し待って繰り返す
            say(f"つながりかけて切れました（{err}）。もう一度試します")
            if time.monotonic() > end:
                return None
            time.sleep(2)


# ===== 調べる =====
def read_device_info(camera: Camera) -> set:
    """機種名を表示し、カメラが名乗った命令の一覧を返す。"""
    code, data = camera.call(GET_DEVICE_INFO)
    if code != OK:
        say(f"機種情報: {code_text(code)}")
        return set()
    at = 8

    def text():
        nonlocal at
        size = data[at] * 2
        value = data[at + 1:at + 1 + size].decode("utf-16-le", "replace")
        at += 1 + size
        return value.rstrip("\0")

    def codes():
        nonlocal at
        count = struct.unpack_from("<I", data, at)[0]
        values = struct.unpack_from(f"<{count}H", data, at + 4)
        at += 4 + 2 * count
        return values

    try:
        text()
        at += 2
        operations = codes()
        for _ in range(4):      # お知らせ・設定・撮影形式・画像形式の一覧
            codes()
        text()
        model, version = text(), text()
    except (struct.error, IndexError):
        say("機種情報: 読み取れない形でした")
        return set()
    say(f"機種: {model}  ファームウェア: {version}")
    say(f"名乗った命令 {len(operations)}個: "
        + " ".join(f"{op:04X}" for op in operations))
    return set(operations)


def pair(camera: Camera, yes: bool) -> str:
    """"paired"、"skipped"（番号が出ない＝不要かもしれない）、"stopped" を返す。"""
    code, data = camera.call(PAIR_CODE)
    if code != OK or len(data) < 5:
        say(f"ペア設定の番号: 受け取れず（{code_text(code)}、{len(data)}バイト）")
        return "skipped"
    count = struct.unpack_from("<I", data)[0]
    digits = data[4:4 + count]
    if not 1 <= count <= 16 or len(digits) != count or max(digits) > 9:
        say(f"ペア設定の番号: 知らない形でした（{data[:32].hex(' ')}）")
        return "stopped"
    say()
    say(f"  ペア設定の番号: {''.join(map(str, digits))}")
    say()
    answer = "y" if yes else ask("カメラの画面と同じ番号なら y、違えば n を入力: ")
    if answer is None:
        say("--yes を付けて実行すると、入力なしで進みます")
    if answer != "y":
        say("ペア設定をやめました")
        return "stopped"
    code, _ = camera.call(PAIR_CONFIRM, 0x2001)
    say(f"ペア設定の確定: {code_text(code)}")
    if code != OK:
        return "stopped"
    say(f"カメラに確認が出たら、OKボタンを押してください（最長{CONFIRM_SECONDS}秒待ちます）")
    result = camera.wait_event(EVENT_INFO_CHANGED, CONFIRM_SECONDS)
    say({"event": "カメラから完了のお知らせが届きました",
         "closed": "カメラが接続を切りました（完了の合図かもしれません）",
         "timeout": "お知らせは届きませんでした。このまま、つなぎ直して確かめます"}[result])
    return "paired"


def wait_ready(camera: Camera, seconds: float) -> int:
    end = time.monotonic() + seconds
    while True:
        code, _ = camera.call(DEVICE_READY)
        if code not in (BUSY, 0xA200, 0xA201, 0xA202) or time.monotonic() > end:
            return code
        time.sleep(0.05)


def check_live_view(camera: Camera) -> bool:
    for name, prop in (("電池残量", PROP_BATTERY),
                       ("ライブビューを止めている理由", PROP_LIVE_PROHIBIT)):
        code, data = camera.call(GET_PROP, prop)
        value = int.from_bytes(data[:4], "little")
        say(f"{name}: " + (f"{value}%" if prop == PROP_BATTERY else f"0x{value:X}（0ならなし）")
            if code == OK else f"{name}: {code_text(code)}")

    host_mode = False
    code, _ = camera.call(START_LIVE)
    say(f"ライブビュー開始: {code_text(code)}")
    if code not in (OK, BUSY):
        mode, _ = camera.call(CHANGE_CAMERA_MODE, 1)
        say(f"操作をこちら側に切り替え: {code_text(mode)}")
        host_mode = mode == OK
        if host_mode:
            code, _ = camera.call(START_LIVE)
            say(f"ライブビュー開始（2回目）: {code_text(code)}")
    try:
        if code not in (OK, BUSY):
            return False
        say(f"準備: {code_text(wait_ready(camera, 5))}")
        for op in (LIVE_IMAGE, LIVE_IMAGE_EX):
            if measure_frames(camera, op):
                return True
        return False
    finally:
        # 途中で失敗しても、カメラを元の状態に戻してから離れる
        try:
            if code in (OK, BUSY):
                camera.call(END_LIVE)
                wait_ready(camera, 3)
            if host_mode:
                camera.call(CHANGE_CAMERA_MODE, 0)
        except (OSError, struct.error):
            pass


def measure_frames(camera: Camera, op: int) -> bool:
    say(f"映像を{LIVE_SECONDS}秒受け取ります（命令 {op:04X}）")
    frames, size, longest, jpeg, errors = 0, 0, 0.0, b"", {}
    began = last = time.monotonic()
    while time.monotonic() - began < LIVE_SECONDS:
        code, data = camera.call(op)
        start = data.find(b"\xff\xd8\xff")
        if code == OK and start >= 0:
            now = time.monotonic()
            longest, last = max(longest, now - last), now
            frames, size, jpeg = frames + 1, size + len(data), data[start:]
        else:
            reason = code_text(code) if code != OK else "写真が入っていない"
            errors[reason] = errors.get(reason, 0) + 1
            if not frames and errors[reason] >= 20:
                break
            time.sleep(0.05)
    seconds = time.monotonic() - began
    for reason, count in errors.items():
        say(f"  受け取れなかった回数: {count}回（{reason}）")
    if not frames:
        return False
    say(f"  {frames}コマ、1秒に{frames / seconds:.1f}コマ、"
        f"1コマ平均{size / frames / 1024:.0f}KB、最長の間隔{longest:.1f}秒")
    FRAME_FILE.write_bytes(jpeg)
    say(f"  最後の1コマを {FRAME_FILE.name} に保存しました")
    return True


def check_shutter(camera: Camera):
    """切れたら True、だめなら False、試さなければ None。"""
    if ask("シャッターを1回切って試しますか？ 切るなら y、やめるなら n: ") != "y":
        return None
    code, _ = camera.call(CAPTURE, 0xFFFFFFFF, 0)   # ピント合わせなし、カードに保存
    say(f"シャッター: {code_text(code)}")
    if code != OK:
        return False
    code = wait_ready(camera, 15)
    say(f"撮影の完了: {code_text(code)}")
    return code == OK


# ===== 全体の流れ =====
def load_state() -> dict:
    try:
        state = json.loads(STATE_FILE.read_text("utf-8"))
        if len(bytes.fromhex(state["guid"])) == 16:
            return state
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {"guid": uuid.uuid4().hex, "paired": False}


def save_state(state: dict):
    STATE_FILE.write_text(json.dumps(state), "utf-8")


def run(args, result: dict):
    state = load_state()
    if args.pair:
        state["paired"] = False
    save_state(state)
    guid = bytes.fromhex(state["guid"])
    say("カメラ側で「コンピューターと接続」の接続を始めてください")

    if not state["paired"]:
        # Nikonの純正ソフトは、名乗るだけの接続を1回してから本番の接続をする
        sock = find_camera(args.ip)
        if sock is None:
            return
        say(f"カメラが見つかりました（{sock.getpeername()[0]}）")
        try:
            init_command(sock, guid)
        except OSError as err:
            say(f"1回目の名乗り: {err}")
        finally:
            sock.close()
        time.sleep(1)

    camera = connect(args.ip, guid)
    if camera is None:
        return
    result["接続"] = True
    session = False
    try:
        say(f"つながりました: {camera.name}")
        operations = read_device_info(camera)
        code, _ = camera.call(OPEN_SESSION, 1)
        say(f"通信の開始: {code_text(code)}")
        session = code in (OK, 0x201E)
        if not session:
            return
        if not state["paired"]:
            outcome = pair(camera, args.yes)
            if outcome == "stopped":
                result["ペア設定"] = False
                return
            if outcome == "paired":
                state["paired"] = True
                save_state(state)
                # ペア設定の直後は、カメラがWi-Fiを入れ直すことがある
                session = False
                camera.close()
                say("つなぎ直します。カメラが待機中なら、もう一度接続を始めてください")
                time.sleep(3)
                camera = connect(args.ip, guid)
                if camera is None:
                    result["ペア設定"] = None
                    return
                say(f"つなぎ直せました: {camera.name}")
                result["ペア設定"] = True
                operations = read_device_info(camera)
                code, _ = camera.call(OPEN_SESSION, 1)
                say(f"通信の開始: {code_text(code)}")
                session = code in (OK, 0x201E)
                if not session:
                    return
        else:
            result["ペア設定"] = "済み"
        result["ライブビュー"] = False     # 途中で切れたときも「×」と出すため
        result["ライブビュー"] = check_live_view(camera)
        if not result["ライブビュー"] and PAIR_CODE in operations:
            say("カメラにペア設定の案内が出ているなら、--pair を付けてやり直してください")
        result["シャッター"] = check_shutter(camera)
    finally:
        if camera:
            if session:
                try:
                    camera.call(CLOSE_SESSION)
                except (OSError, struct.error):
                    pass
            camera.close()


def main():
    parser = argparse.ArgumentParser(description="カメラをWi-Fiで操作できるか確かめる")
    parser.add_argument("--ip", help="カメラの住所（分かっているとき）")
    parser.add_argument("--pair", action="store_true", help="ペア設定をやり直す")
    parser.add_argument("--yes", action="store_true",
                        help="番号の確認を入力なしで進める（文字を入力できないとき）")
    args = parser.parse_args()
    result = {"接続": False, "ペア設定": None, "ライブビュー": None, "シャッター": None}
    try:
        run(args, result)
    except InitRefused as err:
        say(f"カメラに断られました（{err}）")
        say("この接続設定は、別の機器とペア設定済みかもしれません。"
            "カメラで接続設定を新しく作り、--pair を付けてやり直してください")
    except (OSError, struct.error) as err:
        say(f"途中で通信が切れました（{type(err).__name__}: {err}）")
    except KeyboardInterrupt:
        say("中止しました")
    say()
    say("===== 結果 =====")
    marks = {True: "○", False: "×", None: "－（試していない・不明）"}
    for name, value in result.items():
        say(f"{name}: {value if isinstance(value, str) else marks[value]}")
    LOG_FILE.write_text("\n".join(log_lines) + "\n", "utf-8")
    print(f"この内容は {LOG_FILE.name} に保存しました")


if __name__ == "__main__":
    main()
