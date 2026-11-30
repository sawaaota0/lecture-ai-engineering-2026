# 第6回 解答

## 演習

- `--list-tools` で見えたツール名と、第3回（`--mcp` なし）との違い：
  - `--mcp` なし：`search_materials` の 1 個（第5回で関数ツールを差し替えたため）
  - `--mcp`（演習 3・4 の後）：`glossary_search_glossary` / `glossary_get_lecture_summary` / `glossary_make_quiz` / `fetch_fetch` の 4 個
  - MCP のツールは **「サーバー名_」が前に付く**（設定ファイルのキー `glossary` / `fetch`）。説明文は `app/tools.py` の docstring そのままで、引数スキーマには `"title": "Query"` のような MCP SDK 由来の項目が増えている以外は関数ツールと同じ形
  - `fetch_fetch` の説明文は英語で長く（「Although originally you did not have internet access, ... this tool now grants you internet access」）、モデルの振る舞いを変えようとする文が入っている。外部サーバーの説明文もそのままプロンプトになることが分かる

- `--mcp --trace` で見えたツール呼び出し（ツール名と引数）と、`requests` の回数：
  - 質問「AIE2026の講座の宿題にある「3レベル」とは何ですか？」
  - `--mcp`：`glossary_search_glossary({'query': '3レベル'})` → 用語集の「宿題の3レベル」がヒットし、正しく「基礎・実装・発展のどれか1つ」と回答。**モデル応答 2 回**、入力 799 tokens
  - `--mcp` なし：`search_materials` を `'3レベル'` → `'レベル'` → `'AIエンジニアリングの3層'` と 3 回呼び、最終的に「AIエンジニアリングの3層」と **取り違えた回答**。**モデル応答 4 回**、入力 11,661 tokens
  - 同じ質問でも、渡すツール（用語集 vs 講義資料検索）でツール呼び出し回数・トークン数・正しさが大きく変わった
  - 注意点：`--mcp` で `INSTRUCTIONS`（第5回で `search_materials` 前提に書き換え済み）をそのまま使うと、持っていない `search_materials` を前提にした指示になり、回答に根拠の無い「第1回・PDF p.15」が付いた。そこで `app/agent.py` に MCP 用の `MCP_INSTRUCTIONS` を分けた

- MCP サーバーに公開したツールと、その説明文：
  - `get_lecture_summary`：「指定した回（1始まりの整数）の講義の要点を返す。「第3回では何を学ぶ？」のように、回の内容や関係を聞かれたときに使う。」
    - 「第2回では何を学びますか？」→ `glossary_get_lecture_summary({'lecture': 2})` が呼ばれ、要点（事前学習とFT・SFT・PEFT/LoRA・Colab 演習）で回答。モデル応答 2 回
  - `make_quiz`（宿題で追加。下記）

- fetch サーバーを足したときのツール呼び出し（ツール名と引数）：
  - `fetch_fetch({'url': 'https://modelcontextprotocol.io/'})`（`INSTRUCTIONS` に「URL を渡されたら fetch で内容を読む」を足した `MCP_INSTRUCTIONS` で、1 回目で呼ばれた）
  - この作業環境（Codespaces ではないクラウドのサンドボックス）はネットワークの許可リストで `modelcontextprotocol.io` への接続が禁止されていて、結果は `Error executing tool fetch: Failed to fetch robots.txt ... due to a connection issue`。モデルはそのエラーを受け取り「接続エラーで取得できなかった」と正直に答えた（でっち上げの要約はしなかった）
  - fetch サーバーは robots.txt を先に取りに行くことも分かった。**モデルが決めた URL に、サーバーが勝手に複数のリクエストを送る**ので、どこに何を送るツールかを把握してから足す必要がある

## 宿題

- 取り組んだレベル：**実装**
- やったこと：
  1. `app/tools.py` に `make_quiz(lecture: int, num_questions: int = 1) -> str` を追加
     - 用語集から指定回の用語を `random.sample` で選び、`[{"question": "「PEFT」の意味は？", "answer": "...", "lecture": 2}, ...]` を返す
     - 範囲チェック：用語集に無い回なら `{"error": "第9回の用語は用語集にありません。", "available_lectures": [1, 2, 3, 4, 6], "hint": "..."}`、問題数が 1〜5 の外なら `{"error": "num_questions は 1〜5 で指定してください（指定値: 9）。"}` を返す（例外にせず、モデルが次の行動を決められる情報を返す）
     - docstring に「いつ使うか」「引数の範囲」「answer は利用者が答えるまで見せない」を書いた
  2. `app/mcp_server.py` で `server.tool()(tools.make_quiz)` を追加（`get_lecture_summary` も演習で公開）
  3. `tests/test_mcp_server.py` に TestModel を使ったテストを 4 つ追加（実際に stdio でサーバーを起動して MCP 越しに検証）
     - `glossary_make_quiz` / `glossary_get_lecture_summary` が公開され、引数スキーマが `lecture`・`num_questions`、説明文に docstring が入っている
     - 存在する回（第2回・2問）で 2 問返る
     - 存在しない回（第99回）で分かりやすいエラーと `available_lectures` が返る
     - 範囲外の問題数（0）でエラーが返る
     - TestModel はダミー引数を自動生成するので、`model.gen_tool_args` を差し替えて引数を固定した
  4. `uv run pytest -q` → **25 passed**
- 結果（`uv run python -m app.agent --mcp --trace ...`、モデルは `gemini-3.5-flash-lite`）：

  | 質問 | ツール呼び出し | MCP 越しに戻ったもの | モデルの回答 |
  |---|---|---|---|
  | 第2回の確認問題を2問出して | `glossary_make_quiz({'lecture': 2, 'num_questions': 2})` | 2問（PEFT・ファインチューニング）と答え | 問題だけ出し、答えは伏せた |
  | 第9回の確認問題を出して | `glossary_make_quiz({'lecture': 9, 'num_questions': 1})` | `{"error": "第9回の用語は用語集にありません。", "available_lectures": [1, 2, 3, 4, 6], ...}` | 「用意されているのは第1〜4回・第6回。選び直してほしい」と案内 |
  | 第1回の確認問題を10問出して | `glossary_make_quiz({'num_questions': 5, 'lecture': 1})` | 5問 | 「最大5問までの制限があるので5問出す」と説明 |

  MCP 越しのエラーには 2 種類あり、モデルへの見え方が違った（TestModel で引数を固定して確認）：
  - **ツール自身が返すエラー文字列**（第0回・`num_questions=9`）：普通の `ToolReturnPart`（成功した結果）として届く。中身の JSON をモデルが読んで判断する
  - **引数の型が合わないエラー**（`lecture="第二回"`）：MCP サーバー（SDK）が引数を検証して拒否し、`Error executing tool make_quiz: 1 validation error ... Input should be a valid integer` が `RetryPromptPart`（再試行の依頼）としてモデルに戻る。fetch の接続エラーも同じく `Tool 'fetch' failed: ...` として戻った。サーバー側のログには `Tool 'make_quiz' rejected arguments: ['lecture']` が出る

- 気づき・疑問：
  - docstring に「1〜5」と書いたので、モデルは「10問」と頼まれても **呼ぶ前に自分で5に丸めた**。範囲チェックのエラーが実際に返るのは主に docstring を無視したとき・存在しない回を聞かれたときで、説明文が「最初の防御」、引数チェックが「最後の防御」になっている
  - エラーに「使える回の一覧」を入れたので、モデルはそれをそのまま利用者に案内できた。エラーメッセージもモデルへのプロンプトの一部だと考えて、次の行動が分かる内容にするのが大事
  - 答えを含む JSON をモデルに渡しているので、「答えを見せない」はモデル任せ。確実に隠したいなら、答えはサーバー側に保持して別ツール（採点）で照合する設計にすべきかもしれない
  - 第5回で `INSTRUCTIONS` を書き換えた影響が `--mcp` 側に出たのは、指示とツールの組み合わせがずれると根拠の無い引用まで作られる例だった。ツールセットごとに指示をセットで管理したい
