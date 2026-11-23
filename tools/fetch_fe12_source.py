#!/usr/bin/env python3
"""Fetch FE12 (New Mystery of the Emblem) dialogue source pages into
source/fe12/.

Unlike Thracia/FE4/FE6, pegasusknight.com has no "Master Bible" (clean
static-HTML script transcription) for this game - it was never covered in
that format (it's a 2010 DS title, after that project's active period).
The only comprehensive Japanese dialogue source is the community-edited
PukiWiki walkthrough's 章別会話 ("chapter conversations") section:
https://www.pegasusknight.com/wiki/fe12/

That's messier than the other games' sources (prose wiki markup, not
per-speaker HTML classes, coverage/accuracy can vary by chapter) but it is
real transcribed dialogue, not just strategy notes, and it covers the whole
game. tools/fe12_parser.py reads it; this script only fetches and saves the
raw HTML.

    python3 tools/fetch_fe12_source.py
"""
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "source" / "fe12"
BASE = "https://www.pegasusknight.com"
UA = {"User-Agent": "Mozilla/5.0 (thracia-fansite-build/0.1; personal fan project)"}

# (slug, wiki page path, Japanese link text) - in page order, from the
# 章別会話 index (https://www.pegasusknight.com/wiki/fe12/章別会話).
PAGES = [
    ("common", "全章共通", "全章共通"),
    ("prologue1", "前日編1 出会い", "前日編1 出会い"),
    ("prologue2", "前日編2 若き従騎士たち", "前日編2 若き従騎士たち"),
    ("prologue3", "前日編3 訓練開始", "前日編3 訓練開始"),
    ("prologue4", "前日編4 新たな仲間", "前日編4 新たな仲間"),
    ("prologue5", "前日編5 行軍任務", "前日編5 行軍任務"),
    ("prologue6", "前日編6 絆", "前日編6 絆"),
    ("prologue7", "前日編7 最後の試練", "前日編7 最後の試練"),
    ("prologue8", "前日編8 英雄王暗殺", "前日編8 英雄王暗殺"),
    ("ch01", "1章 グルニア遠征", "1章 グルニア遠征"),
    ("ch02", "2章 マケドニアの反乱", "2章 マケドニアの反乱"),
    ("ch03", "3章 連れ去られた王女", "3章 連れ去られた王女"),
    ("ch03x", "3章外伝 暗躍する影たち", "3章外伝 暗躍する影たち"),
    ("ch04", "4章 喜びと悲しみと", "4章 喜びと悲しみと"),
    ("ch05", "5章 グルニア解放", "5章 グルニア解放"),
    ("ch06", "6章 悪の巣", "6章 悪の巣"),
    ("ch06x", "6章外伝 傭兵部隊", "6章外伝 傭兵部隊"),
    ("ch07", "7章 紅の剣士", "7章 紅の剣士"),
    ("ch08", "8章 ソウルフル・ブリッジ", "8章 ソウルフル・ブリッジ"),
    ("ch09", "9章 魔道の聖域", "9章 魔道の聖域"),
    ("ch10", "10章 魔道士二人", "10章 魔道士二人"),
    ("ch10x", "10章外伝 仮面は笑う", "10章外伝 仮面は笑う"),
    ("ch11", "11章 アンリの道", "11章 アンリの道"),
    ("ch12", "12章 火竜の墓場", "12章 火竜の墓場"),
    ("ch13", "13章 氷の大地", "13章 氷の大地"),
    ("ch13x", "13章外伝 白い闇の中", "13章外伝 白い闇の中"),
    ("ch14", "14章 明かされた謎", "14章 明かされた謎"),
    ("ch15", "15章 王子の帰還", "15章 王子の帰還"),
    ("ch16", "16章 王都奪回", "16章 王都奪回"),
    ("ch16x", "16章外伝 再会", "16章外伝 再会"),
    ("ch17", "17章 グラの落日", "17章 グラの落日"),
    ("ch18", "18章 峠の戦い", "18章 峠の戦い"),
    ("ch19", "19章 最後の決戦", "19章 最後の決戦"),
    ("ch20", "20章 暗黒皇帝", "20章 暗黒皇帝"),
    ("ch20x", "20章外伝 深き淵の底", "20章外伝 深き淵の底"),
    ("ch21", "21章 飛竜の谷", "21章 飛竜の谷"),
    ("ch22", "22章 竜の祭壇", "22章 竜の祭壇"),
    ("ch23", "23章 魔王再び", "23章 魔王再び"),
    ("final", "終章 光と影", "終章 光と影"),
    ("epilogue", "エピローグ", "エピローグ"),
    ("events_male", "会話イベント(男主人公関連)", "会話イベント（男主人公関連）"),
    ("events_female", "会話イベント(女主人公関連)", "会話イベント（女主人公関連）"),
    ("events_other", "会話イベント(その他）", "会話イベント(その他）"),
    ("afterward", "後日談", "後日談"),
    ("akaneia1", "パレス陥落", "パレス陥落"),
    ("akaneia2", "赤い竜騎士", "赤い竜騎士"),
    ("akaneia3", "正義の盗賊団", "正義の盗賊団"),
    ("akaneia4", "始まりのとき", "始まりのとき"),
    ("extra1", "風と雷", "風と雷"),
    ("extra2", "暗殺者", "暗殺者"),
    ("extra3", "剣に定められた者は剣に", "剣に定められた者は剣に"),
]


def url_for(page_path):
    return f"{BASE}/wiki/fe12/%E7%AB%A0%E5%88%A5%E4%BC%9A%E8%A9%B1/{urllib.parse.quote_plus(page_path)}"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    got, missing = 0, []
    for slug, page_path, label in PAGES:
        url = url_for(page_path)
        try:
            req = urllib.request.Request(url, headers=UA)
            data = urllib.request.urlopen(req, timeout=20).read()
        except Exception as e:
            print(f"FAILED {slug} ({label}): {e}")
            missing.append(slug)
            continue
        (OUT / f"{slug}.html").write_bytes(data)
        got += 1
        time.sleep(0.4)
    print(f"fetched {got}/{len(PAGES)} pages to {OUT}")
    if missing:
        print("missing:", " ".join(missing))


if __name__ == "__main__":
    main()
