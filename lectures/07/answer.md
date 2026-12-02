# 第7回 解答

## 演習

<!-- アカウント ID・メールアドレス・トークン・パスワード・画面の URL は書かないでください。`aws sts get-caller-identity` の `Arn` にはメールアドレスが含まれるので貼りません。plan は、problem.md の STEP 3 の手順 5 のコマンド（`terraform show -no-color day7.tfplan | sed ...`）の結果から貼ります。終わらなかった STEP は、空欄のままでかまいません。 -->

- STEP 3 の plan の最後の行：
- STEP 3 の plan のうち、`aws_lambda_function.chat` のブロック（`# aws_lambda_function.chat will be created` の行から、対応する `}` まで）：

```text

```

- STEP 4 の apply の最後の行：
- STEP 4 の `cloudfront_distribution_id`：
- STEP 5 のログイン前の API の結果（`curl` の 1 行目）：
- STEP 5 の Lambda のログ（STEP 5 の手順 7 のコマンドで表示された行）：

```text

```

- 気づき・疑問：

## 宿題

<!-- 基礎・実装・発展1・発展2の順に進め、できたところまで書いて提出します。 -->

- どこまで進んだか：準備まで（AWS での実施はこれから。発展1 は Gemini 版の Lambda を手元で動作確認済み）
- やったこと：
  - `lec07-start` を取り込み、`lec07` ブランチを用意した
  - 発展1：`index.py` を Gemini API 呼び出しに書き換え、`lambda.tf` に Secrets Manager の権限を加えた（`lectures/07/homework/advanced1-gemini.patch`）。AWS なしの手元テスト（`local_test_gemini.py`）で、回答・会話の続き・400・404 の失敗を確かめた
  - 発展2：エイリアス `live` を経由する構成の変更を用意した（`lectures/07/homework/advanced2-alias.patch`）。`terraform fmt -check` は通過。`terraform validate` は provider を取得できない環境だったため未実施
- 基礎の記録（動作・公開範囲・構成・月額試算。実装・発展1・発展2 は下の欄に書きます）：
  - 動作：（未記入：AWS で実施してから書く）
  - 公開範囲（コードから読み取った内容。実物での確認は未実施）：画面の URL（CloudFront）は誰でも開けるが、Cognito でログインしないと質問できない。API（`/chat` の POST）は API Gateway が Cognito のトークンを確かめ、トークンがなければ 401 を返す（Lambda は呼ばれない）。画面からのサインアップはできず、ログインできるのは `allowed_emails` のアドレスだけ
  - 構成：CDN＝`aws_cloudfront_distribution`、画面ファイル＝`aws_s3_bucket`（＋アップロードする `aws_s3_object`）、認証＝`aws_cognito_user_pool`・`aws_cognito_user_pool_client`・`aws_cognito_user`、API の入口＝`aws_api_gateway_rest_api`・`aws_api_gateway_authorizer`、アプリの処理＝`aws_lambda_function.chat`（実行ロール `aws_iam_role.chat_lambda`）、回答の生成＝`aws_iam_role_policy.chat_lambda_bedrock` で許可した Bedrock、ログ＝`aws_cloudwatch_log_group.chat_lambda`（`terraform state list` での確認は未実施）
  - 月額試算（仮の値。トークン数はログの `usage` で、単価は料金ページで確かめて書き直す）：
    - 前提：利用者 100 人 × 1 日 10 回 × 20 日 = 20,000 回／月、1 回あたり入力 100・出力 300 トークン（仮定）
    - 単価：Nova Lite 入力 0.06 ドル／100 万トークン、出力 0.24 ドル／100 万トークン（記憶にある値。料金ページで未確認）
    - 推論の月額 = 20,000 ×（100 × 0.06 ＋ 300 × 0.24）／ 1,000,000 = 20,000 × 0.000078 ＝ 約 1.56 ドル
    - Lambda・API Gateway・CloudFront・S3・CloudWatch Logs の料金は別に計算する
- AI ツールを使った箇所と、自分で確かめた範囲：Claude Code で、発展1・発展2 の変更（patch）、手元テスト、この下書きを作った。Gemini 版の手元テストは実際に Gemini API を呼んで通した。AWS でのデプロイと動作確認は、まだ自分で行っていない
- 気づき・疑問：

### 実装 の記録

<!-- 実装まで進んだら書きます。 -->

- 変更したところと理由：
- plan の差分（最後の行と、変わるリソース）：
- 変更の前後の結果（同じ質問での違い）：
- 戻し方と、戻した結果：

### 発展1 の記録

<!-- 発展1 まで進んだら書きます。API キーは書きません。 -->

- 接続先と、使ったモデル：Gemini API（`gemini-3.5-flash-lite`）
- API の仕様（認証・リクエストとレスポンスの形）：`POST https://generativelanguage.googleapis.com/v1beta/models/<モデル>:generateContent`。認証はヘッダー `x-goog-api-key`。リクエストは `contents`（役割は `user`・`model`、本文は `parts[].text`）と `generationConfig`（`maxOutputTokens: 512`、`temperature: 0.7`、`topP: 0.9`）。回答は `candidates[0].content.parts[].text`、トークン数は `usageMetadata`、終わった理由は `finishReason`。画面とやりとりする履歴の役割は `assistant` のままにし、送るときだけ `model` に変えた
- API キーの渡し方：AWS CLI で Secrets Manager に `simplechat/gemini-api-key` として保存する（Terraform の state に値を残さないため）。Terraform では `data "aws_secretsmanager_secret"` で ARN だけを読み、その 1 件だけの `secretsmanager:GetSecretValue` 権限を付け、ARN を環境変数 `GEMINI_API_KEY_SECRET_ARN` で渡す。`index.py` は最初の呼び出しで 1 回だけ読み、グローバル変数に入れる
- 観測した失敗と、その原因・修正の根拠（手元テスト）：存在しないモデル名にすると 404（`models/... is not found for API version v1beta`）になり、画面には 500 を返した。原因は URL のモデル名で、接続の項目（URL・パス）の不一致にあたる。最初は HTTPError の本文が複数行でログに出ていたので、1 行にまとめて状態コードと一緒にログに書くようにした。また、会話の続きでは応答の `parts` に `thoughtSignature` が付くことを確かめた（本文は `text` だけをつなげて取り出すので、影響はない）。Lambda での失敗は（未記入：AWS で実施してから書く）
- 動作の結果（Lambda のログなど）：手元テストで「桃太郎の話を3行で教えて」に回答が返り（`usageMetadata`：入力 9・出力 78 トークン、`finishReason: STOP`）、続けて「その話の登場人物を、名前だけ箇条書きで」にも、履歴を踏まえた回答が返った（入力 102・出力 31）。Lambda のログは（未記入：AWS で実施してから書く）
- 元に戻した結果（発展2 に進む場合。plan の最後の行と、ログの `Using model:`）：

### 発展2 の記録

<!-- 発展2 まで進んだら書きます。plan やログは、必要な部分を貼り付けてかまいません（アカウント ID・メールアドレスは伏せます。plan は STEP 3 の手順 5 のコマンドの結果から貼ります）。 -->

- 2-1 判断の基準（Green を出す前に決めたもの）：
- 2-1 Green の変更：
- 2-1 各段階の plan の最後の行（エイリアス化・カナリア・切り替え・切り戻し）：
- 2-1 カナリアの結果（バージョンごとの回数、ログで見た違い）：
- 2-1 切り替えたか、切り戻したか、その理由：
- 2-1 切り戻しにかかった時間：
- 2-1 Terraform を通さずに切り戻したときの plan と、どちらにそろえたか：
- 2-2 使った AI と、指示（貼り付け）：
- 2-2 ① デプロイの報告と、自分の判断：
- 2-2 ② カナリアの状況の報告と、自分の判断：
- 2-2 ③ 切り替えの報告と、自分の判断：
- 2-2 AI の誤り・ルールに反した動き、自分で行った 2-1 との違い：

## 片付け

<!-- 宿題まで書き終え、もう AWS を使わないと決めたときに片付けて、この欄を書いて push します。
     期限を過ぎても発展を続ける場合は「後で行う」を選んで予定の時期を書き、片付けたらこの欄を書き直して push します。 -->

- 片付けの状況：済 / 後で行う（予定の時期：　　）
- `terraform destroy` の最後の行：
- state 用のバケットの削除（`delete-state-bucket.sh` の最後の行。バケット名に含まれるアカウント ID は伏せます）：
