#!/usr/bin/env python3
"""
Nikon Z5II から、写真のファイル名と、カードの残り枚数を読めるか確かめるだけのプログラム。設定は変えない。

カメラのシャッターを1回押してもらい、その写真のファイル名を何通りかの方法で読んでみる。
残り枚数は、撮る前と後の2回読む。

使い方（iPhoneの a-Shell。カメラリモコンは止めておく）:
  python3 ~/Documents/name_check.py
同じ場所に camera_check.py・camera_remote.py・photo_receiver.py が必要（ペア設定もそのまま使う）。
結果は同じ場所の name_check_log.txt に残る。
"""

import argparse
import struct
import time

import camera_check
from camera_check import (
    CLOSE_SESSION, GET_PROP, HERE, OK, OPEN_SESSION, InitRefused, code_text, find_camera, load_state,
    read_device_info, say)
from camera_remote import (
    GET_STORAGES, LIST_OBJECTS, OBJECT_SIZE, Refused, RemoteCamera, read_part)

LOG_FILE = HERE / "name_check_log.txt"
STORAGE_INFO, OBJECT_INFO, OBJECT_PROP = 0x1005, 0x1008, 0x9803
PROP_NAME = 0xDC07          # OBJECT_PROP で聞く項目のうち、ファイル名
VENDOR_PROPS = 0x90CA       # カメラが持つ独自の項目の一覧
WAIT_SECONDS = 90           # シャッターが押されるのを待つ長さ
MORE_SECONDS = 4            # 1枚目のあと、RAWとJPEGの2つ目が届くのを待つ長さ


def note(text: str):
    """画面には出さず、記録にだけ残す。"""
    camera_check.log_lines.append(f"[記録] {text}")


# ===== 残り枚数 =====
def read_left(camera) -> list:
    """カードごとの (番号, 残り枚数)。枚数が読めなければ None。"""
    code, data = camera.call(GET_STORAGES)
    note(f"カードの一覧 {code_text(code)} {data.hex(' ')}")
    if code != OK or len(data) < 4:
        say(f"  カードの一覧: 読めない（{code_text(code)}）")
        return []
    count = min(struct.unpack_from("<I", data)[0], (len(data) - 4) // 4, 4)
    cards = []
    for storage in struct.unpack_from(f"<{count}I", data, 4):
        code, info = camera.call(STORAGE_INFO, storage)
        note(f"カード {storage:08X} {code_text(code)} {info[:80].hex(' ')}")
        if code != OK or len(info) < 26:
            say(f"  カード {storage:08X}: 読めない（{code_text(code)}、{len(info)}バイト）")
            cards.append((storage, None))
            continue
        total, free, left = struct.unpack_from("<QQI", info, 6)
        text = "枚数なし" if left == 0xFFFFFFFF else f"残り {left}枚"
        say(f"  カード {storage:08X}: {text}（空き {free / 1e9:.2f}GB / {total / 1e9:.1f}GB）")
        cards.append((storage, None if left == 0xFFFFFFFF else left))
    return cards


def note_props(camera):
    """残り枚数が別の項目にある場合の手がかりとして、数字の項目を全部、記録に残す。"""
    code, data = camera.call(VENDOR_PROPS)
    if code != OK or len(data) < 4:
        note(f"独自の項目の一覧 {code_text(code)}")
        return
    count = min(struct.unpack_from("<I", data)[0], (len(data) - 4) // 2)
    found = []
    for prop in struct.unpack_from(f"<{count}H", data, 4):
        code, value = camera.call(GET_PROP, prop)
        if code == OK and len(value) in (1, 2, 4):
            found.append(f"{prop:04X}={int.from_bytes(value, 'little')}")
    note("項目 " + " ".join(found))


# ===== ファイル名 =====
def ptp_text(data: bytes, at: int = 0) -> str:
    """長さが先に付いた文字列。"""
    size = data[at] * 2 if len(data) > at else 0
    return data[at + 1:at + 1 + size].decode("utf-16-le", "replace").rstrip("\0")


def file_info(read):
    """写真（JPEGかNEF）の中にNikonが書いた (フォルダーの番号, ファイルの番号)。なければ None。

    read(位置, 長さ) で、写真の一部を読む。
    """
    head = read(0, 65536)
    base = 0 if head[:4] in (b"II*\0", b"MM\0*") else head.find(b"Exif\0\0") + 6
    if head[:3] == b"\xff\xd8\xff" and base < 6:
        return None

    def table(start: int, first: int, order: str) -> dict:
        """目次の {項目: (数, 値の場所)}。"""
        count = min(struct.unpack(order + "H", read(start + first, 2))[0], 500)
        rows = read(start + first + 2, 12 * count)
        items = {}
        for i in range(len(rows) // 12):
            tag, kind, number, value = struct.unpack_from(order + "HHII", rows, 12 * i)
            size = number * {3: 2, 4: 4, 5: 8, 8: 2, 9: 4, 10: 8}.get(kind, 1)
            items[tag] = (size, start + value if size > 4 else start + first + 2 + 12 * i + 8, value)
        return items

    def order_at(place: int) -> tuple:
        mark = read(place, 8)
        order = {b"II": "<", b"MM": ">"}[mark[:2]]
        return order, struct.unpack_from(order + "I", mark, 4)[0]

    try:
        order, first = order_at(base)
        exif = table(base, first, order)[0x8769][2]
        place = table(base, exif, order)[0x927C][1]
        if read(place, 6) != b"Nikon\0":
            return None
        order, first = order_at(place + 10)
        size, at, _ = table(place + 10, first, order)[0x00B8]
        data = read(at, min(size, 64))
        note(f"写真の中の番号 {order} {data.hex(' ')}")
        for way in ("<", ">"):          # 機種によって、並びが目次と違う
            folder, number = struct.unpack_from(way + "HH", data, 6)
            if 99 <= folder <= 999 and number <= 9999:
                return folder, number
    except (KeyError, struct.error, Refused) as err:
        note(f"写真の中の番号: 読めない（{type(err).__name__} {err}）")
    return None


def check_names(camera, handle: int, storages: list) -> tuple:
    """(カメラに聞いた名前, 写真の中の番号)。読めなければ None。"""
    say(f"■ 写真 {handle:08X}")
    name = None
    for label, op, params in (("標準の聞き方", OBJECT_INFO, (handle,)),
                              ("項目ごとの聞き方", OBJECT_PROP, (handle, PROP_NAME))):
        began = time.monotonic()
        code, data = camera.call(op, *params)
        spent = time.monotonic() - began
        note(f"{op:04X} {code_text(code)} {data[:200].hex(' ')}")
        text = ptp_text(data, 52 if op == OBJECT_INFO else 0) if code == OK else ""
        say(f"  {label}: " + (f"{text}（{spent:.2f}秒）" if text else f"読めない（{code_text(code)}）"))
        name = name or text or None
    for storage in storages:            # 写真の一覧の中に、名前の手がかりがあるかもしれない
        code, data = camera.call(LIST_OBJECTS, storage)
        at = data.find(struct.pack("<I", handle))
        note(f"一覧 {storage:08X} {code_text(code)} {len(data)}バイト 先頭 {data[:16].hex(' ')}"
             + (f" この写真 {at}バイト目 {data[max(0, at - 16):at + 48].hex(' ')}" if at >= 0 else " この写真はない"))

    code, data = camera.call(OBJECT_SIZE, handle)
    size = int.from_bytes(data[:8], "little") if code == OK else 0
    parts = {}

    def read(offset: int, length: int) -> bytes:
        """同じ所を何度も取りに行かないように、64KBずつ覚えておく。"""
        found = b""
        for block in range(offset // 65536, (offset + length - 1) // 65536 + 1):
            if block * 65536 >= size:
                break
            if block not in parts:
                parts[block] = read_part(camera, handle, block * 65536, min(65536, size - block * 65536))
            found += parts[block]
        return found[offset % 65536:][:length]

    began = time.monotonic()
    try:
        inside = file_info(read) if size else None
    except Refused as err:
        inside = None
        say(f"  写真の読み出しを断られました（{err}）")
    say("  写真の中の番号: " + (f"フォルダー {inside[0]}、ファイル {inside[1]:04d}（{time.monotonic() - began:.2f}秒）"
                           if inside else f"見つからない（大きさ {size}バイト）"))
    return name, inside


# ===== 全体の流れ =====
def wait_photos(camera) -> list:
    """撮られた写真の番号。押されなければ空。"""
    handles, end = [], time.monotonic() + WAIT_SECONDS
    while time.monotonic() < end:
        if camera.closed:
            raise ConnectionError("カメラが接続を切った")
        camera.poll_events()
        while not camera.added.empty():
            if not handles:
                end = time.monotonic() + MORE_SECONDS
            handles.append(camera.added.get()[0])
        time.sleep(0.2)
    return handles


def run(args, result: dict):
    state = load_state()
    if not state["paired"]:
        say("先に camera_check.py でペア設定を済ませてください")
        return
    say("カメラ側で「PCと接続」を始めてください")
    sock = find_camera(args.ip)
    if sock is None:
        return
    camera = RemoteCamera(sock, bytes.fromhex(state["guid"]))
    result["接続"] = "○"
    try:
        say(f"つながりました: {camera.name}")
        code, _ = camera.call(OPEN_SESSION, 1)
        if code not in (OK, 0x201E):
            say(f"通信の開始: {code_text(code)}")
            return
        screen, camera_check.say = camera_check.say, note       # 長い一覧は、記録にだけ残す
        try:
            read_device_info(camera)
        finally:
            camera_check.say = screen
        say()
        say("■ 残り枚数（撮る前）")
        before = read_left(camera)
        note_props(camera)
        say()
        say(f"★ カメラのシャッターを1回だけ押してください（{WAIT_SECONDS}秒まで待ちます）")
        handles = wait_photos(camera)
        if not handles:
            say("写真のお知らせが届きませんでした")
            return
        say("撮った写真が届きました")
        say()
        names, insides = [], []
        for handle in handles[:2]:
            name, inside = check_names(camera, handle, [storage for storage, _ in before])
            names.append(name)
            insides.append(inside)
        result["カメラに聞いたファイル名"] = "、".join(filter(None, names)) or "×"
        result["写真の中のファイル番号"] = "、".join(f"{inside[1]:04d}" for inside in insides if inside) or "×"
        say()
        say("■ 残り枚数（撮った後）")
        after = read_left(camera)
        note_props(camera)
        result["残り枚数"] = "、".join(
            f"{old}→{dict(after).get(storage)}枚" for storage, old in before if old is not None) or "×"
    finally:
        try:
            camera.call(CLOSE_SESSION)
        except (OSError, struct.error):
            pass
        camera.close()


def main():
    parser = argparse.ArgumentParser(description="ファイル名と残り枚数を読めるか確かめる")
    parser.add_argument("--ip", help="カメラの住所（分かっているとき）")
    args = parser.parse_args()
    unknown = "－（試していない・不明）"
    result = {"接続": "×", "カメラに聞いたファイル名": unknown, "写真の中のファイル番号": unknown, "残り枚数": unknown}
    try:
        run(args, result)
    except InitRefused as err:
        say(f"カメラに断られました（{err}）")
    except (OSError, struct.error) as err:
        say(f"途中で通信が切れました（{type(err).__name__}: {err}）")
    except KeyboardInterrupt:
        say("中止しました")
    say()
    say("===== 結果 =====")
    for name, value in result.items():
        say(f"{name}: {value}")
    say("カメラの再生画面のファイル名と、撮影画面の残り枚数が、上と同じか見比べてください")
    LOG_FILE.write_text("\n".join(camera_check.log_lines) + "\n", "utf-8")
    print(f"この内容は {LOG_FILE.name} に保存しました")


if __name__ == "__main__":
    main()
