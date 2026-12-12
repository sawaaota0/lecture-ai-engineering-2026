# 第3回 解答

## 演習

- 第1回（素のLLM）とエージェントの回答の違い：
  - 質問「AIE2026の講座で使う「lecNN-start タグ」とは何ですか？」（モデル：`gemini-3.5-flash-lite`）
  - 素のLLM（`app.ask`）：「AIE2026（おそらくAI関連の講座やプログラミングスクール等）」と前置きしたうえで、一般論で長く答えた。「Gitタグやブランチ」「コード内のコメント `<!-- lec01-start -->`」「手動でダウンロードしたフォルダ」など、候補を並べて推測している。大筋は近いが、講座での実際の使い方（前の回が終わっていなくてもタグからブランチを作れる）は言えておらず、存在しない使い方（コメントとしての目印）も含まれていた。
  - エージェント（`app.agent`）：`search_glossary` で用語集を引き、「各回の演習開始時点のコードに付けているGitタグ（例：`lec03-start`）。前の回が終わっていなくても、このタグからブランチを作れば始められる」と短く正確に答え、最後に「関係する回：第1回」を示した。根拠のある内容だけを答えるようになった。
- `--trace` で見えたツール呼び出し（ツール名と引数）：
  - 「LoRAとQLoRAの違いは？」→ `search_glossary({'query': 'LoRA'})` と `search_glossary({'query': 'QLoRA'})` の2回。docstring の「query には調べたい用語を1つだけ入れる」に従って、用語を分けて呼んでいた。2つは同じターンで並列に呼ばれた。
  - 「lecNN-start タグとは？」→ `search_glossary({'query': 'lecNN-start タグ'})` の1回。
- 1つの質問での LLM 呼び出し回数（`requests`）：
  - どちらの質問も `requests=2`（ツール呼び出しを決める1回＋ツールの結果を見て回答を作る1回）。LoRA/QLoRA は `tool_calls=2` だが、並列に呼んだので `requests` は2のまま。
  - 入力トークンは素のLLMよりかなり多い（LoRA/QLoRA で input 1196 / output 170）。INSTRUCTIONS・ツールの説明文・ツールの結果を毎回送るため。
- 追加したツールと、docstring に書いた説明：
  - `make_quiz(lecture: int) -> str`（`app/tools.py`）：用語集から指定した回の用語を1つランダムに選び、`{"question": "「◯◯」の意味は？", "answer": 定義, "term", "lecture"}` を JSON で返す。
  - docstring：「指定した回の用語から確認問題を1問作り、問題と答えをJSONで返す。利用者が『確認問題を出して』『クイズを出して』『理解度をチェックしたい』のように問題を求めたときに使う。返した answer は、利用者が答えるまで見せないこと。用語の説明を聞かれただけのときは使わず、search_glossary を使う。」
  - 「第2回の内容から確認問題を1問出して」→ `make_quiz({'lecture': 2})` が呼ばれ、「PEFT の意味を説明してください。答えを教えてくださいね。その後で正解をお伝えします！」と、答えを伏せて出題した（`requests=2`）。

## 宿題

- 取り組んだレベル：**実装**
- やったこと：
  - `app/tools.py` に `save_learning_log(topic: str, notes: str)` を追加。`learning_log/YYYY-MM-DD.md` に `## HH:MM topic` の見出しと notes を Markdown で追記する。
    - ファイル名は日付だけで決め、モデルが作る引数（topic）からは作らない（`../../` のようなパスの細工で別の場所に書かれないようにするため）。
    - `learning_log/` は `.gitignore` 済みなので、個人の記録はコミットされない。
  - `app/agent.py` で `agent.tool_plain(tools.save_learning_log, requires_approval=True)` として登録し、`output_type=[str, DeferredToolRequests]` にした。承認が必要なツールが呼ばれると、run は実行せずに止まり、承認待ちの呼び出し（`DeferredToolRequests`）を出力として返す。
  - CLI に `run_with_approval()` を追加。承認待ちで止まったらツール名と引数を表示して `[y/N]` で確認し、`DeferredToolResults`（承認なら `True`、拒否なら `ToolDenied("利用者が保存を拒否しました。")`）を `message_history` とともに渡して続きを実行する。`--trace` の usage は複数の run を合計して表示する。
  - INSTRUCTIONS に「確認問題には make_quiz を使い、答えは回答後に示す」「学習の記録を頼まれたときだけ save_learning_log を使う。拒否されたら保存しなかったと伝える」を追加。
  - テスト `tests/test_learning_log.py`（TestModel を使い、APIキー不要）：
    - `make_quiz` が指定した回の用語から出題し、答えが用語集の定義と一致する／存在しない回は案内を返す／エージェントから呼ばれる
    - `save_learning_log` 単体：同じ日の記録は1ファイルに追記される／空の入力は書き込まない／topic でパスを変えられない
    - 承認フロー：呼ばれても**承認前は実行されず**ファイルもできない／承認すると保存される（run は承認の前後で2回）／拒否すると保存されず、拒否理由がモデルに戻る／他のツールは承認なしで動く
    - 既存の `test_base_tools_are_registered_and_called` は、承認待ちのツール呼び出しには戻り値がまだないので、「戻り値の数 ＝ 呼び出しの数 − 承認待ちの数」と判定するように直した。
- 結果：
  - `uv run pytest -q` → 21 passed（もとの11件＋追加10件）
  - 実際のモデルで承認した場合（`y`）：
    ```
    [承認が必要] save_learning_log
      topic: LoRAとQLoRAの違い
      notes: - LoRAとQLoRAの違いについて学習
        - QLoRAはベースモデルを4ビット量子化する点が特徴であることを理解
    実行してよいですか？ [y/N]: y
    → 「学習ログにメモを保存しました」と回答。learning_log/2026-12-12.md が作られた
    [tool call] search_glossary(LoRA), search_glossary(QLoRA), save_learning_log(...)
    [usage] requests=3, tool_calls=3
    ```
  - 拒否した場合（`n`）：ツールの戻り値は「利用者が保存を拒否しました。」になり、モデルは「保存が拒否されたため、保存は行われませんでした」と伝えた。ファイルには何も追記されなかった（`requests=3, tool_calls=1`）。
  - 保存を頼んでいない質問（「LoRAとQLoRAの違いは？」など）では `save_learning_log` は呼ばれなかった。
- 気づき・疑問：
  - `requires_approval=True` だけではツールは止まらず、`output_type` に `DeferredToolRequests` を入れて「止まったあと、承認を集めて再開する」ループを自分で書く必要があった。承認は1回の run の中ではなく、**run を2つに分けて履歴をつなぐ**しくみになっている。そのぶん LLM 呼び出しが1回増える（`requests` 2→3）。
  - 拒否したときも `ToolDenied` のメッセージがツールの結果としてモデルに戻るので、モデルが「保存しなかった」と正しく説明できる。拒否理由を具体的に書くと、モデルの説明もそれに沿う。
  - notes の中身はモデルが要約して作るので、利用者が言っていないことが混ざる可能性がある。承認画面で引数をそのまま見せるのは、書き込む内容を人が確かめるためにも大事だと感じた。承認時に引数を直せる `ToolApproved(override_args=...)` を使えば、内容を修正してから保存することもできそう。
  - TestModel は登録された全ツールを呼ぶので、承認が必要なツールを足すと既存テストの前提（全部の呼び出しに戻り値がある）が崩れた。Human-in-the-loop を入れると、テストも「止まる」ことを前提に書く必要がある。
