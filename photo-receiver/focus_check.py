#!/usr/bin/env python3
"""
Nikon Z5II のピント枠の位置と、映像の拡大を、Wi-Fi から扱えるか確かめるだけのプログラム。

最後に○×を出す。写真は撮らず、変えた値は元に戻す。
2026-12-27に、枠の位置を読む・動かす、ピントを合わせる、映像を大きくする、は全部できると分かった。
残りの、拡大（ピントを見るための、細部まで見える拡大）だけを次の順に試す:
  1. こちらから拡大する
  2. 拡大したままピント枠を動かすと、見える場所もついてくるか
  3. カメラの拡大ボタンを押したときに、届く映像も拡大されるか
済んだ項目からやり直すときは --all を付ける。

使い方（iPhoneの a-Shell。カメラリモコンは止めておく）:
  python3 ~/Documents/focus_check.py
カメラは、AFエリアモードを「シングルポイントAF」にし、字や模様など細かい物に向けて置いておく。
同じ場所に camera_check.py が必要（ペア設定もそのまま使う）。
結果は同じ場所の focus_check_log.txt に、拡大したときの映像は focus_check_倍率の番号.jpg に残る。
"""

import argparse
import struct
import time

import camera_check
from camera_check import (
    BUSY, CLOSE_SESSION, END_LIVE, GET_PROP, HERE, LIVE_IMAGE, OK, OPEN_SESSION,
    START_LIVE, InitRefused, code_text, connect, load_state, read_packet, say,
    send_packet, wait_ready)

LOG_FILE = HERE / "focus_check_log.txt"
GET_DESC, SET_PROP = 0x1014, 0x1016
AF_DRIVE, MOVE_FRAME = 0x90C1, 0x9205
ZOOM, LIVE_SIZE = 0xD1BD, 0xD1AC        # 拡大は、古い機種の番号 D1A3 では使えなかった
GET_PROP_LIST = 0x90CA      # Nikon独自の項目の一覧
AREA, FRAME = (16, 18, 20, 22), (28, 30)    # 映像に付く情報での、見えている範囲（幅・高さ・中心）と、枠の位置
SIZES = {1: 1, 2: 1, 3: 2, 4: 2, 5: 4, 6: 4}         # 値の種類ごとのバイト数
POSES = ("真ん中", "左上のほう", "右下のほう")
ANGLE = range(52, 56)       # 傾きの角度。手で持つと揺れて変わるので、比べない
SHOWN = 14                  # 画面に出す場所の数（記録には全部残す）


def set_prop(camera, prop: int, data: bytes) -> int:
    """設定を1つ書き込む。camera_check の call は受け取り専用なので、ここで送る。"""
    number = camera.transaction
    camera.transaction = number + 1
    send_packet(camera.cmd, 6, struct.pack("<IHII", 2, SET_PROP, number, prop))
    send_packet(camera.cmd, 9, struct.pack("<IQ", number, len(data)))
    send_packet(camera.cmd, 12, struct.pack("<I", number) + data)
    while True:
        kind, body = read_packet(camera.cmd)
        if kind == 7:
            return struct.unpack_from("<H", body)[0]


def write(camera, prop: int, size: int, value: int) -> int:
    for _ in range(20):
        code = set_prop(camera, prop, value.to_bytes(size, "little"))
        if code != BUSY:
            break
        time.sleep(0.1)
    return code


def read_desc(camera, prop: int):
    """(書き込めるか, 値のバイト数, 今の値, 選べる値) を返す。読めなければ None。"""
    code, data = camera.call(GET_DESC, prop)
    size = SIZES.get(struct.unpack_from("<H", data, 2)[0]) if code == OK and len(data) >= 5 else None
    if not size:
        say(f"  項目 {prop:04X}: 読めない（{code_text(code)}、{data[:40].hex(' ')}）")
        return None

    def number(at):
        return int.from_bytes(data[at:at + size], "little")

    now, at, choices = number(5 + size), 5 + 2 * size, []
    if len(data) >= at + 3 and data[at] == 2:       # 選べる値を並べた形
        count = min(struct.unpack_from("<H", data, at + 1)[0], (len(data) - at - 3) // size)
        choices = [number(at + 3 + size * i) for i in range(count)]
    elif len(data) >= at + 1 + 3 * size and data[at] == 1:      # 最小・最大・刻みの形
        low, high, step = (number(at + 1 + size * i) for i in range(3))
        choices = range(low, high + 1, step or 1)
    say(f"  項目 {prop:04X}: 今 {now}、選べる値 {choices}、書き込み{'できる' if data[4] else 'できない'}")
    return bool(data[4]), size, now, choices


def read_frame(camera):
    """映像1コマの (付いている情報, JPEG)。"""
    for _ in range(50):
        code, data = camera.call(LIVE_IMAGE)
        start = data.find(b"\xff\xd8\xff")
        if code == OK and start >= 0:
            return data[:start], data[start:]
        time.sleep(0.05)
    return b"", b""


def read_heads(camera, count: int = 6) -> list:
    heads = []
    for _ in range(count):
        heads.append(read_frame(camera)[0])
        time.sleep(0.1)
    return heads


def picture_size(jpeg: bytes) -> str:
    at = 2
    while at + 9 < len(jpeg) and jpeg[at] == 0xFF:
        mark, length = jpeg[at + 1], int.from_bytes(jpeg[at + 2:at + 4], "big")
        if mark in (0xC0, 0xC1, 0xC2):
            return (f"{int.from_bytes(jpeg[at + 7:at + 9], 'big')}x"
                    f"{int.from_bytes(jpeg[at + 5:at + 7], 'big')}")
        at += 2 + length
    return "不明"


def word(head: bytes, at: int) -> int:
    return int.from_bytes(head[at:at + 2], "big")


def words(head: bytes, places) -> tuple:
    return tuple(word(head, at) for at in places)


def steady_words(groups: list) -> list:
    """それぞれの状態の間は変わらず、状態によって違う場所。[(場所, 状態ごとの値)]"""
    size = min((len(h) for heads in groups for h in heads), default=0)
    found = []
    for at in range(0, size - 1, 2):
        if at in ANGLE:
            continue
        values = [{word(h, at) for h in heads} for heads in groups]
        if all(len(v) == 1 for v in values) and len(set.union(*values)) > 1:
            found.append((at, [min(v) for v in values]))
    return found


def show_words(found: list):
    for at, values in found[:SHOWN]:
        say(f"  {at}番目: " + " / ".join(map(str, values)))
    if not found:
        say("  変わる場所は見つかりませんでした")
    for at, values in found[SHOWN:]:        # 画面には出さず、記録にだけ残す
        camera_check.log_lines.append(f"  {at}番目: " + " / ".join(map(str, values)))


def keep(name: str, head: bytes):
    camera_check.log_lines.append(f"[{name}] {head.hex()}")


def check_frame(camera, result: dict):
    say("■ ピント枠の位置")
    groups = []
    for number, name in enumerate(POSES, 1):
        input(f"\n★ {number}/3 カメラの十字のレバーで、ピント枠を【{name}】へ動かして Enter: ")
        time.sleep(0.5)
        groups.append(read_heads(camera))
        keep(name, groups[-1][-1])
        print("  読みました", flush=True)
    say("値は「真ん中 / 左上 / 右下」の順")
    found = steady_words(groups)
    show_words(found)
    say("  枠を真ん中に置いたときの、先頭の値: "
        + " ".join(str(word(groups[0][-1], at)) for at in range(0, min(48, len(groups[0][-1]) - 1), 2)))
    # 左上で減り、右下で増える場所が2つ並んでいれば、横と縦の位置
    along = {at: v for at, v in found if v[1] < v[0] < v[2]}
    spots = [at for at in along if at + 2 in along]
    result["枠の位置を読める"] = bool(spots)
    if not spots:
        return
    say(f"  位置は {'、'.join(map(str, spots))}番目から")

    say("■ こちらから枠を動かす")
    at = spots[0]
    want = along[at][0], along[at + 2][0]
    code, _ = camera.call(MOVE_FRAME, *want)
    if code in (OK, BUSY):
        code = wait_ready(camera, 5)
    time.sleep(0.5)
    head = read_heads(camera, 3)[-1]
    now = (word(head, at), word(head, at + 2)) if len(head) > at + 3 else None
    say(f"  真ん中 {want} へ: {code_text(code)}、読み直すと {now}")
    result["枠を動かせる"] = code == OK and now == want


def check_values(camera, prop: int, name: str) -> bool:
    """選べる値を順に試し、映像がどう変わるかを残して、元に戻す。"""
    desc = read_desc(camera, prop)
    if desc is None:
        return False
    _, size, start, choices = desc
    groups, done, sizes = [], [], []
    try:
        for value in choices[::max(1, -(-len(choices) // 10))]:      # 多ければ、とびとびに10個まで
            code = write(camera, prop, size, value)
            time.sleep(0.6)
            heads = read_heads(camera, 4)
            began, jpeg = time.monotonic(), b""
            for _ in range(10):
                jpeg = read_frame(camera)[1]
            each = (time.monotonic() - began) / 10
            say(f"  {value}: {code_text(code)}、{picture_size(jpeg)}、{len(jpeg) // 1024}KB、1コマ {each * 1000:.0f}ミリ秒、見えている範囲 {words(heads[-1], AREA)}")
            keep(f"{name} {value}", heads[-1])
            if code == OK:
                done.append(value)
                sizes.append(picture_size(jpeg))
                groups.append(heads)
                if prop == ZOOM and jpeg:
                    (HERE / f"focus_check_{value}.jpg").write_bytes(jpeg)
    finally:
        code = write(camera, prop, size, start)
        time.sleep(0.5)
        got, data = camera.call(GET_PROP, prop)
        back = got == OK and int.from_bytes(data[:size], "little") == start
        say(f"  元の {start} に戻す: {code_text(code)}{'' if back else '（！戻ったか確かめられません）'}")
    if len(done) < 2:
        return False
    say("  映像に付く情報のうち変わった場所（" + " / ".join(map(str, done)) + " の順）")
    found = steady_words(groups)
    show_words(found)
    return bool(found) or len(set(sizes)) > 1


def check_follow(camera, result: dict):
    say("■ 2. 拡大したまま枠を動かす")
    desc = read_desc(camera, ZOOM)
    if desc is None or len(desc[3]) < 2:
        return
    _, size, start, choices = desc
    home = words(read_frame(camera)[0], FRAME)
    try:
        for value in [v for v in choices if v != start][:1] + [choices[len(choices) // 2]]:
            if write(camera, ZOOM, size, value) != OK:
                continue
            for spot in ((1500, 1200), (4500, 2800)):
                code, _ = camera.call(MOVE_FRAME, *spot)
                if code in (OK, BUSY):
                    code = wait_ready(camera, 5)
                time.sleep(0.6)
                head = read_heads(camera, 3)[-1]
                now, area = words(head, FRAME), words(head, AREA)
                say(f"  拡大 {value}、枠を {spot} へ: {code_text(code)}、枠 {now}、見えている範囲 {area}")
                if area[0] < 6000:
                    result["拡大が枠についてくる"] = abs(area[2] - now[0]) < area[0] and abs(area[3] - now[1]) < area[1]
    finally:
        write(camera, ZOOM, size, start)
        camera.call(MOVE_FRAME, *home)
        wait_ready(camera, 5)


def check_button(camera, result: dict):
    say("■ 3. カメラの拡大ボタン")
    before = read_heads(camera)
    input("\n★ カメラの【拡大ボタン（＋の虫めがね）】を2回押して、カメラの画面が拡大されたら Enter: ")
    time.sleep(0.5)
    after = read_heads(camera)
    _, jpeg = read_frame(camera)
    if jpeg:
        (HERE / "focus_check_button.jpg").write_bytes(jpeg)
    keep("ボタン前", before[-1])
    keep("ボタン後", after[-1])
    say(f"  見えている範囲: {words(before[-1], AREA)} → {words(after[-1], AREA)}")
    say("  変わった場所（前 / 後）")
    show_words(steady_words([before, after]))
    result["カメラのボタンで拡大される"] = words(before[-1], AREA) != words(after[-1], AREA)


def check_zoom(camera, result: dict):
    code, data = camera.call(GET_PROP_LIST)
    count = min(int.from_bytes(data[:4], "little"), (len(data) - 4) // 2) if code == OK and len(data) > 4 else 0
    props = struct.unpack_from(f"<{count}H", data, 4) if count else ()
    camera_check.log_lines.append("使える項目: " + " ".join(f"{p:04X}" for p in props))
    say(f"使える項目の一覧: {code_text(code)}、{count}個、映像まわり "
        + (" ".join(f"{p:04X}" for p in props if 0xD1A0 <= p <= 0xD1BF) or "なし"))
    say("■ 1. こちらから拡大する（そのまま動かさずに待ってください）")
    old = write(camera, LIVE_SIZE, 1, 3)
    say(f"  映像を大きくする: {code_text(old)}")
    try:
        result["拡大できる"] = check_values(camera, ZOOM, "拡大")
        if result["拡大できる"]:
            check_follow(camera, result)
        check_button(camera, result)
    finally:
        write(camera, LIVE_SIZE, 1, 2)


def check_focus(camera, result: dict):
    say("■ ピントが合ったかどうか")
    before = read_heads(camera)
    code, _ = camera.call(AF_DRIVE)
    if code in (OK, BUSY):
        code = wait_ready(camera, 5)
    after = read_heads(camera)
    keep("ピント前", before[-1])
    keep("ピント後", after[-1])
    say(f"  ピントを合わせる: {code_text(code)}")
    say("  変わった場所（前 / 後）")
    show_words(steady_words([before, after]))
    result["ピント合わせの命令が通る"] = code == OK


def run(args, result: dict):
    state = load_state()
    if not state["paired"]:
        say("先に camera_check.py でペア設定を済ませてください")
        return
    say("カメラ側で「コンピューターと接続」の接続を始めてください")
    camera = connect(args.ip, bytes.fromhex(state["guid"]))
    if camera is None:
        return
    result["接続"] = True
    try:
        say(f"つながりました: {camera.name}")
        code, _ = camera.call(OPEN_SESSION, 1)
        if code not in (OK, 0x201E):
            say(f"通信の開始: {code_text(code)}")
            return
        code, _ = camera.call(START_LIVE)
        if code in (OK, BUSY):
            code = wait_ready(camera, 5)
        say(f"ライブビュー開始: {code_text(code)}")
        if code != OK:
            return
        check_zoom(camera, result)
        if not args.all:
            return
        check_frame(camera, result)
        say("■ 映像の大きさ")
        result["映像の大きさを変えられる"] = check_values(camera, LIVE_SIZE, "大きさ")
        check_focus(camera, result)
    finally:
        try:
            camera.call(END_LIVE)
            camera.call(CLOSE_SESSION)
        except (OSError, struct.error):
            pass
        camera.close()


def main():
    parser = argparse.ArgumentParser(description="ピント枠の位置と拡大を扱えるか確かめる")
    parser.add_argument("--ip", help="カメラの住所（分かっているとき）")
    parser.add_argument("--all", action="store_true", help="できると分かった項目も試す")
    args = parser.parse_args()
    result = {"接続": False, "拡大できる": None, "拡大が枠についてくる": None, "カメラのボタンで拡大される": None}
    if args.all:
        result.update({"枠の位置を読める": None, "枠を動かせる": None,
                       "映像の大きさを変えられる": None, "ピント合わせの命令が通る": None})
    try:
        run(args, result)
    except InitRefused as err:
        say(f"カメラに断られました（{err}）")
    except (OSError, struct.error) as err:
        say(f"途中で通信が切れました（{type(err).__name__}: {err}）")
    except (KeyboardInterrupt, EOFError):
        say("中止しました")
    say()
    say("===== 結果 =====")
    marks = {True: "○", False: "×", None: "－（試していない・不明）"}
    for name, value in result.items():
        say(f"{name}: {marks[value]}")
    LOG_FILE.write_text("\n".join(camera_check.log_lines) + "\n", "utf-8")
    print(f"この内容は {LOG_FILE.name} に保存しました")


if __name__ == "__main__":
    main()
