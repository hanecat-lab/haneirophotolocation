#!/usr/bin/env python3
"""
Nikon Z5II のシャッタースピードを、Wi-Fi から変えられるか確かめるだけのプログラム。

次の順に試し、最後に○×を出す。写真は撮らず、変えた値は元に戻す:
  1. 今のシャッタースピードを読む
  2. 選べる値の一覧を読む
  3. 1段だけ変えて、カメラの画面でも変わったかを見てもらい、元に戻す
  4. つないだままでも、カメラのダイヤルで変えられるかを見る

使い方（iPhoneの a-Shell。カメラリモコンは止めておく）:
  python3 ~/Documents/shutter_check.py
カメラのモードは S か M にしておく。
同じ場所に camera_check.py が必要（ペア設定もそのまま使う）。
結果は同じ場所の shutter_check_log.txt に残る。
"""

import argparse
import struct
import time

import camera_check
from camera_check import (
    BUSY, CHANGE_CAMERA_MODE, CLOSE_SESSION, END_LIVE, GET_PROP, HERE, OK,
    OPEN_SESSION, START_LIVE, InitRefused, code_text, connect, load_state,
    read_packet, say, send_packet, wait_ready)

LOG_FILE = HERE / "shutter_check_log.txt"
GET_DESC, SET_PROP = 0x1014, 0x1016
MODE, APERTURE, ISO = 0x500E, 0x5007, 0x500F
NIKON_SHUTTER, STANDARD_SHUTTER = 0xD100, 0x500D    # Nikon独自の番号と、規格の番号
MODES = {1: "M", 2: "P", 3: "A", 4: "S"}
SIZES = {1: 1, 2: 1, 3: 2, 4: 2, 5: 4, 6: 4}         # 値の種類ごとのバイト数
LOOK_SECONDS = 6            # カメラの画面を見てもらう長さ
DIAL_SECONDS = 20           # ダイヤルを回してもらう長さ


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


def read_value(camera, prop: int):
    code, data = camera.call(GET_PROP, prop)
    return int.from_bytes(data, "little") if code == OK and data else None


def read_desc(camera, prop: int):
    """(書き込めるか, 値のバイト数, 今の値, 選べる値) を返す。読めなければ None。"""
    code, data = camera.call(GET_DESC, prop)
    if code != OK or len(data) < 5:
        say(f"  項目 {prop:04X}: 読めない（{code_text(code)}、{len(data)}バイト）")
        return None
    kind, writable = struct.unpack_from("<HB", data, 2)
    size = SIZES.get(kind)
    if not size:
        say(f"  項目 {prop:04X}: 知らない種類の値（{kind:04X}） {data[:40].hex(' ')}")
        return None

    def number(at):
        return int.from_bytes(data[at:at + size], "little")

    now, at, choices = number(5 + size), 5 + 2 * size, []
    if len(data) >= at + 3 and data[at] == 2:       # 2は、選べる値を並べた形
        count = min(struct.unpack_from("<H", data, at + 1)[0], (len(data) - at - 3) // size)
        choices = [number(at + 3 + size * i) for i in range(count)]
    return bool(writable), size, now, choices


def seconds_of(prop: int, value: int):
    """シャッタースピードを秒に直す。バルブなどの特別な値は None。"""
    if value is None or value >= 0xFFFFFFF0:
        return None
    if prop == STANDARD_SHUTTER:
        return value / 10000 or None
    above, below = value >> 16, value & 0xFFFF
    return above / below if above and below else None


def shutter_text(prop: int, value) -> str:
    seconds = seconds_of(prop, value)
    if seconds is None:
        return "読めない" if value is None else f"特別な値 {value:08X}"
    if prop == NIKON_SHUTTER and value >> 16 == 1 and value & 0xFFFF > 1:
        return f"1/{value & 0xFFFF}"
    return f"{seconds:g}秒" if seconds >= 0.3 else f"1/{1 / seconds:.0f}"


def wait_mode(camera):
    """S か M になるまで待つ。"""
    end, told = time.monotonic() + 60, None
    while True:
        mode = read_value(camera, MODE)
        if mode != told:
            told = mode
            say("カメラのモード: " + ("読めない" if mode is None else MODES.get(mode, f"0x{mode:X}")))
            if mode is not None and mode not in (1, 4):
                say("→ カメラのダイヤルを S か M に合わせてください（60秒待ちます）")
        if mode in (1, 4, None):
            return mode
        if time.monotonic() > end:
            return mode
        time.sleep(0.5)


def write_and_read(camera, prop: int, size: int, value: int) -> bool:
    """書き込んで、読み直した値が同じになったかを返す。"""
    code = set_prop(camera, prop, value.to_bytes(size, "little"))
    for _ in range(20):
        if code != BUSY:
            break
        time.sleep(0.1)
        code = set_prop(camera, prop, value.to_bytes(size, "little"))
    time.sleep(0.5)
    now = read_value(camera, prop)
    say(f"  {shutter_text(prop, value)} を書き込み: {code_text(code)}、読み直すと {shutter_text(prop, now)}")
    return code == OK and now == value


def check_change(camera, found: dict, result: dict):
    for prop, (writable, size, start, choices) in found.items():
        speeds = sorted((seconds_of(prop, v), v) for v in choices if seconds_of(prop, v))
        now = seconds_of(prop, start)
        if now is None:
            say("  今がバルブなどの特別な値です。普通の速さに合わせてから、やり直してください")
            continue
        faster = [v for s, v in speeds if s < now * 0.99]
        slower = [v for s, v in speeds if s > now * 1.01]
        if not (faster or slower):
            say(f"  項目 {prop:04X}: 選べる値がないので、書き込みは試せません")
            continue
        target = faster[-3:][0] if faster else slower[:3][-1]      # 3つ隣が、ふつうは1段
        say(f"項目 {prop:04X} で {shutter_text(prop, start)} → {shutter_text(prop, target)} を試します")
        if not writable:
            say("  カメラは「書き込めない」と答えていますが、念のため試します")
        for host in (False, True):
            if host:
                mode, _ = camera.call(CHANGE_CAMERA_MODE, 1)
                say(f"  操作をこちら側に切り替え: {code_text(mode)}")
                if mode != OK:
                    break
            done = False
            try:
                done = write_and_read(camera, prop, size, target)
                if done:
                    say(f"★ カメラの画面を見てください。{shutter_text(prop, target)} になっていますか？"
                        f"（{LOOK_SECONDS}秒後に戻します）")
                    time.sleep(LOOK_SECONDS)
            finally:
                if read_value(camera, prop) != start:
                    back = write_and_read(camera, prop, size, start)
                    if not back:
                        say(f"！ 元に戻せませんでした。カメラで {shutter_text(prop, start)} に合わせてください")
                    result["元に戻す"] = back
                elif done:
                    result["元に戻す"] = True
            if done:
                result["変える"] = True
                result["切り替えなしで変えられる"] = not host
                check_dial(camera, prop, result)
            if host:
                mode, _ = camera.call(CHANGE_CAMERA_MODE, 0)
                say(f"  操作をカメラ側に戻す: {code_text(mode)}")
            if done:
                return


def check_dial(camera, prop: int, result: dict):
    before = read_value(camera, prop)
    say(f"★ カメラのダイヤルで、シャッタースピードを変えてみてください（{DIAL_SECONDS}秒待ちます）")
    end = time.monotonic() + DIAL_SECONDS
    while time.monotonic() < end:
        now = read_value(camera, prop)
        if now is not None and now != before:
            say(f"  ダイヤルで {shutter_text(prop, before)} → {shutter_text(prop, now)} に変わりました")
            result["ダイヤルも使える"] = True
            return
        time.sleep(0.3)
    say("  変わりませんでした（回していなければ、気にしなくて大丈夫です）")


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
        code, _ = camera.call(START_LIVE)           # リモコンを使うときと同じ状態で試す
        if code in (OK, BUSY):
            code = wait_ready(camera, 5)
        say(f"ライブビュー開始: {code_text(code)}")
        mode = wait_mode(camera)
        if mode not in (1, 4, None):
            say("S か M にならなかったので、変えられるかは試しません")

        result["読む"] = result["選べる値"] = False
        found = {}
        for prop in (NIKON_SHUTTER, STANDARD_SHUTTER):
            desc = read_desc(camera, prop)
            if not desc:
                continue
            writable, _, now, choices = desc
            say(f"  項目 {prop:04X}: 今 {shutter_text(prop, now)}、書き込み{'可' if writable else '不可'}、"
                f"選べる値 {len(choices)}個")
            if choices:
                say("    " + " ".join(shutter_text(prop, v) for v in choices))
                result["選べる値"] = True
            result["読む"] = result["読む"] or seconds_of(prop, now) is not None
            found[prop] = desc
        for name, prop in (("絞り", APERTURE), ("ISO感度", ISO)):      # 次に広げられるかの参考
            desc = read_desc(camera, prop)
            if desc:
                say(f"  参考 {name}: 今 {desc[2]}、書き込み{'可' if desc[0] else '不可'}、選べる値 {len(desc[3])}個")
        if found and mode in (1, 4, None):
            result["変える"] = False
            check_change(camera, found, result)
    finally:
        try:
            camera.call(END_LIVE)
            camera.call(CLOSE_SESSION)
        except (OSError, struct.error):
            pass
        camera.close()


def main():
    parser = argparse.ArgumentParser(description="シャッタースピードを変えられるか確かめる")
    parser.add_argument("--ip", help="カメラの住所（分かっているとき）")
    args = parser.parse_args()
    result = {"接続": False, "読む": None, "選べる値": None, "変える": None,
              "切り替えなしで変えられる": None, "元に戻す": None, "ダイヤルも使える": None}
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
    marks = {True: "○", False: "×", None: "－（試していない・不明）"}
    for name, value in result.items():
        say(f"{name}: {marks[value]}")
    LOG_FILE.write_text("\n".join(camera_check.log_lines) + "\n", "utf-8")
    print(f"この内容は {LOG_FILE.name} に保存しました")


if __name__ == "__main__":
    main()
