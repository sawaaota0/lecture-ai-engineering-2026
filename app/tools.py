"""第3回: エージェントに持たせるツール。

ここに書いた関数の docstring と型ヒントが、そのままモデルへの「ツールの説明文」になる。
説明文を書き換えると、モデルがツールを使うかどうか・どんな引数で呼ぶかが変わる。
"""

import json
import random
from datetime import datetime
from functools import cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MAX_RESULTS = 3


@cache
def load_glossary() -> list[dict]:
    with open(DATA_DIR / "glossary.json", encoding="utf-8") as f:
        return json.load(f)["terms"]


def _normalize(text: str) -> str:
    return text.casefold().replace(" ", "").replace("　", "")


def _names(entry: dict) -> list[str]:
    return [_normalize(entry["term"]), _normalize(entry["id"])] + [
        _normalize(a) for a in entry["aliases"]
    ]


def search_glossary(query: str) -> str:
    """講座の用語集から用語を検索し、定義と、どの回で扱うかを返す。

    AIエンジニアリングの用語や、この講座（AIE2026）に固有の言葉について
    答える前に使うこと。query には調べたい用語を1つだけ入れる（例: "LoRA"）。
    """
    q = _normalize(query)
    if not q:
        return "検索語が空です。調べたい用語を1つ指定してください。"
    glossary = load_glossary()

    exact = [e for e in glossary if q in _names(e)]
    # 「r」のような短い別名が何にでも当たらないよう、名前側が短いものは除く
    partial = [
        e for e in glossary
        if e not in exact and any(q in n or (len(n) >= 3 and n in q) for n in _names(e))
    ]
    in_definition = [
        e for e in glossary
        if e not in exact and e not in partial and q in _normalize(e["definition"])
    ]
    hits = (exact + partial + in_definition)[:MAX_RESULTS]

    if not hits:
        return f"用語集に「{query}」は見つかりませんでした。"
    return json.dumps(
        [
            {
                "term": e["term"],
                "lecture": e["lecture"],
                "definition": e["definition"],
                "related": e["related"],
            }
            for e in hits
        ],
        ensure_ascii=False,
    )


def get_lecture_summary(lecture: int) -> str:
    """指定した回（1始まりの整数）の講義の要点を返す。

    「第3回では何を学ぶ？」のように、回の内容や関係を聞かれたときに使う。
    """
    path = DATA_DIR / "lectures" / f"{lecture:02d}.md"
    if not path.exists():
        available = sorted(p.stem for p in (DATA_DIR / "lectures").glob("*.md"))
        return f"第{lecture}回の要点はまだありません。用意されている回: {', '.join(available)}"
    return path.read_text(encoding="utf-8")


def make_quiz(lecture: int) -> str:
    """指定した回（1始まりの整数）の用語から確認問題を1問作り、問題と答えをJSONで返す。

    利用者が「確認問題を出して」「クイズを出して」「理解度をチェックしたい」のように
    問題を求めたときに使う。返した answer は、利用者が答えるまで見せないこと。
    用語の説明を聞かれただけのときは使わず、search_glossary を使う。
    """
    candidates = [e for e in load_glossary() if e["lecture"] == lecture]
    if not candidates:
        available = sorted({e["lecture"] for e in load_glossary()})
        return f"第{lecture}回の用語は用語集にありません。用語がある回: {available}"
    entry = random.choice(candidates)
    return json.dumps(
        {
            "lecture": lecture,
            "question": f"「{entry['term']}」の意味は？",
            "answer": entry["definition"],
            "term": entry["term"],
        },
        ensure_ascii=False,
    )


# 第3回 宿題（実装）: 学習の記録を保存する先。テストでは一時ディレクトリに差し替える
LOG_DIR = DATA_DIR.parent / "learning_log"


def save_learning_log(topic: str, notes: str) -> str:
    """今日の学習の記録を learning_log/ にMarkdownで追記保存する。

    利用者が「今日の学習を記録して」「メモを保存して」のように、記録・保存を
    はっきり頼んだときだけ使う。topic には学んだテーマを短く（例: "LoRAとQLoRA"）、
    notes には利用者が学んだこと・疑問点を箇条書きでまとめて入れる。
    ファイルに書き込むツールなので、実行の前に利用者の確認が入る。
    """
    topic = " ".join(topic.split())
    if not topic or not notes.strip():
        return "topic と notes の両方を指定してください。"
    now = datetime.now()
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    # ファイル名はモデルの入力からは作らない（パスの細工を防ぐため、日付だけで決める）
    path = LOG_DIR / f"{now:%Y-%m-%d}.md"
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"## {now:%H:%M} {topic}\n\n{notes.strip()}\n\n")
    return f"{path.name} に「{topic}」の記録を保存しました。"
