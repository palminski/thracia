#!/usr/bin/env python3
"""Download FE12 portraits (PNG) into public/fe12/img/portraits/.

Source: Fire Emblem Wiki (https://fireemblemwiki.org), files named
"Portrait_<name>_fe12.png". Each is saved under the Japanese speaker name
build_fe12.py looks for. Run tools/build_fe12.py afterwards.

    python3 tools/fetch_fe12_portraits.py
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

DEST = Path(__file__).resolve().parent.parent / "public" / "fe12" / "img" / "portraits"
API = "https://fireemblemwiki.org/w/api.php"
UA = {"User-Agent": "thracia-fansite-build/0.1 (personal fan project)"}

# Japanese speaker name (as it appears in the transcript) -> wiki file-name slug.
# Grows chapter by chapter as more named characters show up.
NAMES = {
    "アンナ": "anna", "カタリナ": "katarina", "ルーク": "luke",
    "ロディ": "roderick", "ロティ": "roderick",   # ロティ: a one-off wiki typo for ロディ
    "ジェイガン": "jagen", "マルス": "marth", "ライアン": "ryan",
    "カイン": "cain", "シーダ": "caeda",
    "リフ": "wrys", "ジョルジュ": "jeorge", "アテナ": "athena", "ゴードン": "gordin", "エリス": "elice",
    "マリク": "merric", "フレイ": "frey", "ニーナ": "nyna", "オグマ": "ogma", "ドーガ": "draug",
    "セシル": "cecil", "ル－ク": "luke",   # ル－ク: a one-off wiki typo for ルーク (different dash char)
    "エスト": "est", "ハーディン": "hardin 01",
    "アラン": "arran", "ユベロ": "jubelo", "ユミナ": "yuliya", "ラング": "lang",
    "ロレンス": "lorenz", "マリーシア": "marisha", "ウォレン": "warren", "カチュア": "catria",
    "マジ": "macellan", "リンダ": "linde", "ルーメル": "lumel", "サジ": "sedgar",
    "ジュリアン": "julian", "マチス": "matthis", "レナ": "lena",
    # リュッケ: a one-off ch03 minor boss (2 lines, "a guard at the castle
    # gate"), NOT the recurring thief Rickard - that's リカード (different
    # katakana; confirmed by the ch05 "アニキ/aniki" callback matching
    # Rickard's own wiki bio). No wiki match found for リュッケ itself; left
    # unmapped, falls back to placeholder.svg like ローロー/クライネ.
    "リカード": "rickard",
    "カシム": "castor", "シリウス": "sirius", "バーツ": "barst",
    "ウェンデル": "wendell", "サムトー": "samuel", "ナバール": "navarre", "ノルン": "norne",
    "シーザ": "caesar", "ラディ": "radd",
    "フィーナ": "phina", "バヌトゥ": "bantu",
    "エッツェル": "etzel", "ヨーデル": "yodel", "ロジャー": "roger", "エルレーン": "arlen",
    "ガトー": "gotoh", "ダイス": "dice", "ホルス": "horace", "マリス": "malice",
    "エレミヤ": "eremiya", "ジェイク": "jake", "チキ": "tiki",
    "ダロス": "darros", "ベルフ": "belf", "ロベルト": "roberto",
    "チェイニー": "xane", "ベック": "beck",
    "アベル": "abel", "エイベル": "abel",   # エイベル: a one-off wiki alt-spelling of アベル
    "トムス": "dolph", "ウィロー": "willow", "シーマ": "sheena", "シーマ:": "sheena",   # シーマ:: a one-off wiki typo (missing closing bracket)
    "トーマス": "tomas", "フロスト": "frost", "ウルフ": "wolf",
    "サムソン": "samson", "オレルアン王": "aurelis king",
    "ボア": "boah", "ガーネフ": "gharnef", "ミディア": "midia", "ユミル": "ymir", "ナギ": "nagi",
    "マリア": "maria", "メディウス": "medeus", "カミュ": "camus", "ルーベン": "ruben",
    # ダール: a one-off ch07 bandit boss (2 lines, dies calling the player
    # "murderer") - NOT the pirate Darros, who is a different character
    # (ダロス, confirmed via his wiki bio). No wiki match for ダール itself;
    # falls back to placeholder.svg like the other unresolved one-offs.
    # ライデン (ch12), ミシェラン (ch16), ザガロ/ビラク/ロシェ (ch18),
    # ネーリング (ch19), グーベル (akaneia1), バーム (akaneia3), ブルザーク
    # (akaneia4): no wiki match found either; same fallback.
    # アストリア: a one-off flashback character (ch07, a loyal retainer
    # mentioned/seen only in a memory scene), no wiki match found - falls
    # back to placeholder.svg like リュッケ/ローロー/クライネ/ガイル/トラース.
    # ガイル/トラース: one-off minor enemy officers (ch04/ch05), no wiki match
    # found - same treatment as リュッケ/ローロー/クライネ, falls back to
    # placeholder.svg.
    # 主人公/クリス: the player-named, player-gendered avatar. Default (no
    # branch marker) is the male sprite; build_fe12.py switches to the "_f"
    # keys below for any dialogue inside a "if the protagonist is female"
    # branch (tracked via the cond notes tools/fe12_parser.py emits for
    # PukiWiki's #region plugin - see its render_scene()).
    "主人公": "kris_m", "クリス": "kris_m",
    "主人公_f": "kris_f", "クリス_f": "kris_f",
}


def api(**params):
    url = API + "?" + urllib.parse.urlencode({"format": "json", **params})
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA)))


def main():
    by_file = {}
    for jp, w in NAMES.items():
        by_file.setdefault(f"File:Portrait {w} fe12.png", []).append(jp)

    urls, titles = {}, list(by_file)
    for i in range(0, len(titles), 40):
        d = api(action="query", titles="|".join(titles[i:i + 40]), prop="imageinfo", iiprop="url")
        norm = {n["to"]: n["from"] for n in d["query"].get("normalized", [])}
        for page in d["query"]["pages"].values():
            if "imageinfo" in page:
                urls[norm.get(page["title"], page["title"])] = page["imageinfo"][0]["url"]
        time.sleep(0.3)

    DEST.mkdir(parents=True, exist_ok=True)
    got, missing = 0, []
    for title, jps in by_file.items():
        if title not in urls:
            missing += jps
            continue
        data = urllib.request.urlopen(urllib.request.Request(urls[title], headers=UA)).read()
        for jp in jps:
            (DEST / f"{jp}.png").write_bytes(data)
            got += 1
        time.sleep(0.2)
    print(f"saved {got} portraits")
    if missing:
        print("not on the wiki:", " ".join(sorted(missing)))


if __name__ == "__main__":
    main()
