#!/usr/bin/env python3
"""
Nikon Z5II の電池の減り方が、映像の受け取り方でどれだけ変わるかを測るだけのプログラム。

映像を 毎秒30コマ → 15コマ → 停止 → 停止 → 15コマ → 30コマ の順に3分ずつ切り替え、残量を記録する。
往復するのは、残量の数字の減り方のむらで、後の条件ほど有利や不利になるのを打ち消すため。
始めの準備（残量の数字が1つ減るまで。最長3分）を入れて、全部で約20分かかる。写真は撮らない。

使い方（iPhoneの a-Shell。カメラリモコンは止めておく）:
  python3 ~/Documents/battery_check.py
満充電から始め、給電のケーブルは外す。終わるまで a-Shell を前に出したまま、カメラに触らない。
電池の減りが遅くて差が出ないときは、1回の時間を延ばす: --minutes 6
同じ場所に camera_check.py が必要（ペア設定もそのまま使う）。
結果は同じ場所の battery_check_log.txt に残る。
"""

import argparse
import struct
import time

import camera_check
from camera_check import (
    BUSY, CLOSE_SESSION, DEVICE_READY, END_LIVE, GET_PROP, HERE, LIVE_IMAGE, OK, OPEN_SESSION,
    PROP_BATTERY, START_LIVE, InitRefused, code_text, connect, load_state, say, wait_ready)

LOG_FILE = HERE / "battery_check_log.txt"
NAMES = {30: "毎秒30コマ", 15: "毎秒15コマ", 0: "映像を停止"}
ORDER = (30, 15, 0, 0, 15, 30)
READ_SECONDS = 10           # 残量を聞く間隔
ASK_SECONDS = 0.3           # 映像を止めている間も、リモコンと同じ間隔でカメラに問い合わせる
LOWEST = 10                 # 残量がここまで減ったら終わる（％）
RETRIES = 5                 # 切れたときに、つなぎ直す回数


def save():
    LOG_FILE.write_text("\n".join(camera_check.log_lines) + "\n", "utf-8")


class Meter:
    """つないだカメラ1台。映像を決まった速さで受け取りながら、残量を読む。"""

    def __init__(self, args, guid: bytes):
        self.args, self.guid = args, guid
        self.camera, self.live = None, False
        self.steps = set()      # 残量の数字が一度に減った幅
        self.last = None

    def open(self) -> bool:
        self.camera = connect(self.args.ip, self.guid)
        self.last = None        # 切れていた間に減った分は、数字の細かさに数えない
        if self.camera is None:
            return False
        code, _ = self.camera.call(OPEN_SESSION, 1)
        if code not in (OK, 0x201E):
            raise ConnectionError(f"通信の開始: {code_text(code)}")
        self.live = False
        return True

    def close(self):
        if self.camera is None:
            return
        try:
            self.camera.call(END_LIVE)
            self.camera.call(CLOSE_SESSION)
        except (OSError, struct.error):
            pass
        self.camera.close()
        self.camera = None

    def battery(self) -> int:
        for _ in range(20):
            code, data = self.camera.call(GET_PROP, PROP_BATTERY)
            if code == OK and data:
                now = data[0]
                if self.last is not None and now < self.last:
                    self.steps.add(self.last - now)
                self.last = now
                return now
            time.sleep(0.2)
        raise ConnectionError(f"残量を読めません（{code_text(code)}）")

    def set_live(self, on: bool):
        if on == self.live:
            return
        code, _ = self.camera.call(START_LIVE if on else END_LIVE)
        if on and code in (OK, BUSY):
            code = wait_ready(self.camera, 5)
        if on and code != OK:
            raise ConnectionError(f"映像を始められません（{code_text(code)}）")
        self.live = on

    def run(self, fps: int, seconds: float, until_drop: bool = False) -> dict:
        """fps で映像を受け取りながら seconds 秒待つ。until_drop なら、残量が減ったところで終わる。"""
        self.set_live(fps > 0)
        first = now = self.battery()
        began = time.monotonic()
        read_at, frame_at, frames = began + READ_SECONDS, 0.0, 0
        while True:
            at = time.monotonic()
            if at >= read_at or at - began >= seconds:
                read_at = at + READ_SECONDS
                now = self.battery()
                camera_check.log_lines.append(f"{time.strftime('%H:%M:%S')}   {fps} {at - began:.0f}秒 {now}%")
                save()
                if at - began >= seconds or now <= LOWEST or (until_drop and now < first):
                    break
            if fps:
                code, data = self.camera.call(LIVE_IMAGE)
                if code == OK and b"\xff\xd8\xff" in data:
                    frames += 1
                    frame_at = at
                elif code == BUSY:
                    pass
                elif at - max(frame_at, began) > 5:
                    self.live = False
                    raise ConnectionError(f"映像が止まりました（{code_text(code)}）")
            else:
                self.camera.call(DEVICE_READY)
            time.sleep(max(0.001, (1 / fps if fps else ASK_SECONDS) - (time.monotonic() - at)))
        spent = time.monotonic() - began
        return {"fps": fps, "first": first, "last": now, "seconds": spent, "frames": frames / spent}


def measure(args, rows: list, steps: set) -> bool:
    """rows に1回ごとの結果をためる。つながれば True。"""
    state = load_state()
    if not state["paired"]:
        say("先に camera_check.py でペア設定を済ませてください")
        return False
    say("カメラ側で「コンピューターと接続」の接続を始めてください")
    meter = Meter(args, bytes.fromhex(state["guid"]))
    meter.steps = steps
    seconds, ready, failed, met = args.minutes * 60, False, 0, False
    try:
        while len(rows) < len(ORDER):
            try:
                if meter.camera is None:
                    if not meter.open():
                        return met
                    met = True
                    say(f"つながりました: {meter.camera.name}、残量 {meter.battery()}%")
                if not ready:
                    say("準備: 残量の数字が1つ減るまで待ちます（最長3分）")
                    meter.run(30, min(180, seconds), until_drop=True)
                    ready = True
                fps = ORDER[len(rows)]
                left = (len(ORDER) - len(rows)) * args.minutes
                say(f"{len(rows) + 1}/{len(ORDER)} {NAMES[fps]}（残り約{left:.0f}分）")
                if not fps:
                    print("  ★ カメラの背面の画面が、ついているか消えているか見ておいてください", flush=True)
                row = meter.run(fps, seconds)
                rows.append(row)
                say(f"  {row['first']}% → {row['last']}%"
                    + (f"（実際は毎秒{row['frames']:.0f}コマ）" if fps else ""))
                if row["last"] <= LOWEST:
                    say(f"残量が{LOWEST}%まで減ったので、ここで終わります")
                    break
            except (OSError, struct.error) as err:
                failed += 1
                meter.close()
                say(f"切れました（{type(err).__name__}: {err}）")
                if failed > RETRIES:
                    break
                say("つなぎ直して、今の回を最初から測り直します")
                time.sleep(2)
    finally:
        meter.close()
    return met


def report(rows: list, steps: set):
    say()
    say("===== 結果 =====")
    if not rows:
        say("測れた回がありません")
        return
    total = {}
    for fps in NAMES:
        mine = [r for r in rows if r["fps"] == fps]
        if not mine:
            continue
        drop, minutes = sum(r["first"] - r["last"] for r in mine), sum(r["seconds"] for r in mine) / 60
        total[fps] = drop / minutes, minutes, len(mine)
        life = f"満充電なら約{100 / (drop / minutes):.0f}分" if drop > 0 else "減りが小さくて計算できない"
        say(f"{NAMES[fps]}: {minutes:.0f}分で {drop}%（1分あたり {drop / minutes:.2f}%、{life}）")
    step = max(steps, default=1)
    say(f"残量の数字の細かさ: {'1%ずつ' if step == 1 else f'最大{step}%ずつ減った'}")
    for fps in (0, 15):
        if fps not in total or 30 not in total:
            continue
        base, minutes, _ = total[30]
        saved = base - total[fps][0]
        # 1回ごとに数字1つ分の読み違いがあり得る。それより大きい差だけを、差とみなす
        if abs(saved) * min(minutes, total[fps][1]) <= 2 * step:
            say(f"{NAMES[fps]}: 30コマとの差は、読み取りの誤差の範囲")
        else:
            say(f"{NAMES[fps]}: 30コマより {abs(saved) / base * 100:.0f}% 減りが{'遅い' if saved > 0 else '速い'}"
                if base > 0 else f"{NAMES[fps]}: 30コマより減りが速い")
    if len(rows) < len(ORDER):
        say(f"（！{len(ORDER)}回のうち{len(rows)}回だけなので、比べ方が偏っています）")


def main():
    parser = argparse.ArgumentParser(description="映像の受け取り方による電池の減りの違いを測る")
    parser.add_argument("--ip", help="カメラの住所（分かっているとき）")
    parser.add_argument("--minutes", type=float, default=3, help="1回の長さ（分）。6回測る")
    args = parser.parse_args()
    if args.minutes <= 0:
        parser.error("--minutes は0より大きくしてください")
    rows, steps, met = [], set(), False
    try:
        met = measure(args, rows, steps)
    except InitRefused as err:
        say(f"カメラに断られました（{err}）")
    except KeyboardInterrupt:
        say("中止しました")
        met = bool(rows)
    if met:
        report(rows, steps)
        if any(r["fps"] == 0 for r in rows):
            try:
                answer = input("\n映像を停止していた間、カメラの背面の画面は？ 1=消えていた 2=ついていた Enter=見ていない: ")
            except (EOFError, KeyboardInterrupt):
                answer = ""
            say("停止中のカメラの画面: " + {"1": "消えていた", "2": "ついていた"}.get(answer.strip(), "見ていない"))
    save()
    print(f"この内容は {LOG_FILE.name} に保存しました")


if __name__ == "__main__":
    main()
