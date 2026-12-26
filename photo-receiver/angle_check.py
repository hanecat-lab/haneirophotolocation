#!/usr/bin/env python3
"""
Nikon Z5II の縦横を、Wi-Fi から読めるか確かめるだけのプログラム。写真は撮らず、設定も変えない。

カメラを3通りに持ってもらい、向きで変わる値を探す（傾きの項目と、映像1コマごとに付く情報）。

使い方（iPhoneの a-Shell。カメラリモコンは止めておく）:
  python3 ~/Documents/angle_check.py
同じ場所に camera_check.py が必要（ペア設定もそのまま使う）。
結果は同じ場所の angle_check_log.txt に残る。
"""

import argparse
import struct
import time

import camera_check
from camera_check import (
    BUSY, CLOSE_SESSION, END_LIVE, GET_PROP, HERE, LIVE_IMAGE, OK, OPEN_SESSION,
    START_LIVE, InitRefused, code_text, connect, load_state, say, wait_ready)

LOG_FILE = HERE / "angle_check_log.txt"
PROPS = (0xD067, 0xD07D, 0xD07E)        # 傾きらしい項目（左右・前後・水平）。Z5IIで使えるかは未確認
POSES = ("横（ふつうの持ち方）", "縦（シャッターボタンが上）", "縦（シャッターボタンが下）")
SAMPLES = 5


def read_header(camera) -> bytes:
    """映像1コマの、JPEGより前に付いている情報。"""
    for _ in range(50):
        code, data = camera.call(LIVE_IMAGE)
        start = data.find(b"\xff\xd8\xff")
        if code == OK and start >= 0:
            return data[:start]
        time.sleep(0.05)
    return b""


def as_angle(data: bytes, order: str):
    """65536で1度とする数え方の角度。-180〜360度に入らなければ None。"""
    value = int.from_bytes(data, order, signed=True) / 65536
    return value if len(data) == 4 and -180 <= value <= 360 else None


def compare_props(taken: list) -> bool:
    say("■ 傾きの項目")
    useful = False
    for prop in PROPS:
        codes = {code for pose in taken for code, _ in pose["props"][prop]}
        if codes != {OK}:
            say(f"  {prop:04X}: 読めない（{'、'.join(code_text(c) for c in sorted(codes))}）")
            continue
        texts, kept = [], []
        for pose in taken:
            data = pose["props"][prop][-1][1]
            angle = as_angle(data, "little")
            texts.append(data.hex() + ("" if angle is None else f"={angle:.0f}度"))
            kept.append(angle)
        say(f"  {prop:04X}: " + " / ".join(texts))
        useful = useful or (None not in kept and all(
            abs(a - b) > 45 for i, a in enumerate(kept) for b in kept[i + 1:]))
    return useful


def compare_headers(taken: list) -> bool:
    say("■ 映像に付く情報")
    heads = [pose["heads"] for pose in taken]
    size = min(len(h) for pose in heads for h in pose)
    say(f"  長さ {size}バイト")
    fixed = []      # 同じ持ち方の間は変わらず、3通りの持ち方で違う場所
    for at in range(size):
        values = [{h[at] for h in pose} for pose in heads]
        if all(len(v) == 1 for v in values) and len(set.union(*values)) > 1:
            fixed.append((at, [min(v) for v in values]))
    clear = [item for item in fixed if len(set(item[1])) == 3]
    for at, values in (clear + [item for item in fixed if item not in clear])[:12]:
        say(f"  {at}番目: " + " / ".join(map(str, values)))
    angles = 0
    for order in ("big", "little"):
        for at in range(0, size - 3, 2):
            row = [as_angle(pose[-1][at:at + 4], order) for pose in heads]
            if (None not in row and all(abs(a - b) > 45 for i, a in enumerate(row) for b in row[i + 1:])
                    and any(abs(row[0] - level) < 20 for level in (0, 360))):
                angles += 1
                if angles <= 6:
                    say(f"  {at}番目から角度？（{order}）: " + " / ".join(f"{a:.0f}度" for a in row))
    if not fixed and not angles:
        say("  向きで変わる場所は見つかりませんでした")
    return bool(clear or angles)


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
        taken = []
        for number, name in enumerate(POSES, 1):
            input(f"\n★ {number}/3 カメラを【{name}】に持ち、そのまま Enter: ")
            time.sleep(1)
            pose = {"props": {prop: [] for prop in PROPS}, "heads": []}
            for _ in range(SAMPLES):
                for prop in PROPS:
                    pose["props"][prop].append(camera.call(GET_PROP, prop))
                pose["heads"].append(read_header(camera))
                time.sleep(0.3)
            taken.append(pose)
            print("  読みました", flush=True)
        say()
        say("値は「横 / 縦・ボタン上 / 縦・ボタン下」の順")
        result["傾きの項目で分かる"] = compare_props(taken)
        result["映像の情報で分かる"] = compare_headers(taken)
        for name, pose in zip(POSES, taken):        # 画面には出さず、記録にだけ残す
            camera_check.log_lines.append(f"[{name}] {pose['heads'][-1].hex()}")
    finally:
        try:
            camera.call(END_LIVE)
            camera.call(CLOSE_SESSION)
        except (OSError, struct.error):
            pass
        camera.close()


def main():
    parser = argparse.ArgumentParser(description="カメラの縦横を読めるか確かめる")
    parser.add_argument("--ip", help="カメラの住所（分かっているとき）")
    args = parser.parse_args()
    result = {"接続": False, "傾きの項目で分かる": None, "映像の情報で分かる": None}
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
