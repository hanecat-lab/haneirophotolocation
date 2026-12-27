#!/usr/bin/env python3
"""
iPhoneの a-Shell から、携帯回線でネットへ写真ほどの大きさのデータを送れるかを確かめるだけのプログラム。

離れた場所へ写真を送る仕組みを作る前の試験。写真は使わず、でたらめな中身のデータを、
Cloudflareの速度測定用の住所へ送る（受け取った側に残さないための住所）。全部で約6MB、1分ほどで終わる。

使い方（iPhoneの a-Shell。カメラリモコンは止めておく。カメラは要らない）:
  1. iPhoneのWi-Fiを切る（携帯回線で測るため）
  2. python3 ~/Documents/upload_check.py
終わるまで a-Shell を前に出しておく。結果は同じ場所の upload_check_log.txt に残る。
"""

import argparse
import http.client
import os
import socket
import ssl
import time
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
LOG_FILE = HERE / "upload_check_log.txt"
UPLOAD_URL = "https://speed.cloudflare.com/__up"
PLAN = ((300, 3), (1000, 5))        # 送る大きさ（KB）と回数。1000KBは、カメラから受け取る写真とほぼ同じ
TIMEOUT = 30

lines = []


def say(text=""):
    print(text, flush=True)
    lines.append(text)


def explain(err: Exception) -> str:
    if isinstance(err, ssl.SSLCertVerificationError):
        return f"相手の証明書を確かめられません（{err.verify_message}）"
    if isinstance(err, socket.gaierror):
        return "ネットにつながっていないか、住所を調べられません"
    if isinstance(err, TimeoutError):
        return f"{TIMEOUT}秒待っても終わりません"
    return f"{type(err).__name__}: {err}"


def contexts():
    """証明書の確かめ方の候補。a-Shell の標準で通らなければ、certifi の一覧を使う。"""
    yield "標準", ssl.create_default_context()
    try:
        import certifi
    except ImportError:
        return
    yield "certifi", ssl.create_default_context(cafile=certifi.where())


class Sender:
    def __init__(self, url: str):
        self.url = urlsplit(url)
        self.context = self.link = None

    def open(self):
        if self.url.scheme == "http":       # 手元での試験用
            self.link = http.client.HTTPConnection(self.url.netloc, timeout=TIMEOUT)
        else:
            self.link = http.client.HTTPSConnection(self.url.netloc, timeout=TIMEOUT, context=self.context)
        self.link.connect()

    def first_open(self):
        """つながるまでの秒数を返す。使えた証明書の確かめ方は、このあとも使う。"""
        failed = None
        for name, self.context in contexts():
            began = time.monotonic()
            try:
                self.open()
                say(f"証明書の確認: {name}で通りました")
                return time.monotonic() - began
            except ssl.SSLCertVerificationError as err:
                say(f"証明書の確認: {name}では通りません")
                failed = err
        raise failed

    def close(self):
        if self.link:
            self.link.close()
        self.link = None

    def send(self, size: int) -> float:
        body = os.urandom(size)
        began = time.monotonic()
        if self.link is None:
            self.open()
        self.link.request("POST", self.url.path, body, {"Content-Type": "application/octet-stream"})
        answer = self.link.getresponse()
        answer.read()
        if answer.status != 200:
            raise ConnectionError(f"断られました（HTTP {answer.status}）")
        return time.monotonic() - began


def run(url: str) -> bool:
    sender = Sender(url)
    try:
        say(f"つなぐまで: {sender.first_open():.1f}秒")
    except (OSError, http.client.HTTPException) as err:
        say(f"つなげません: {explain(err)}")
        return False
    address = sender.link.sock.getsockname()[0]
    if address.startswith("192.168."):
        say("注意: Wi-Fiで送っているようです。iPhoneのWi-Fiを切って、もう一度動かしてください")
    good = total = 0
    for kilobytes, times in PLAN:
        took = []
        for number in range(1, times + 1):
            total += 1
            try:
                seconds = sender.send(kilobytes * 1000)
            except (OSError, http.client.HTTPException) as err:
                say(f"  {kilobytes}KB {number}回目: 失敗。{explain(err)}")
                sender.close()              # 次の回で、つなぎ直す
                continue
            good += 1
            took.append(seconds)
            say(f"  {kilobytes}KB {number}回目: {seconds:.1f}秒")
        if took:
            say(f"{kilobytes}KB: 真ん中の値 {sorted(took)[len(took) // 2]:.1f}秒、一番遅い時 {max(took):.1f}秒")
    sender.close()
    say(f"結果: {total}回のうち {good}回 送れました")
    return good == total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=UPLOAD_URL)
    args = parser.parse_args()
    say(f"送信の試験 {time.strftime('%Y-%m-%d %H:%M')}")
    try:
        passed = run(args.url)
        say("→ この方法で進められます" if passed else "→ うまくいかない所がありました。この画面を送ってください")
    except KeyboardInterrupt:
        say("途中で止めました")
    finally:
        LOG_FILE.write_text("\n".join(lines) + "\n", "utf-8")


if __name__ == "__main__":
    main()
