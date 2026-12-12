# 第7回 解答

## 演習

<!-- アカウント ID・メールアドレス・トークン・パスワード・画面の URL は書かないでください。`aws sts get-caller-identity` の `Arn` にはメールアドレスが含まれるので貼りません。plan は、problem.md の STEP 3 の手順 5 のコマンド（`terraform show -no-color day7.tfplan | sed ...`）の結果から貼ります。終わらなかった STEP は、空欄のままでかまいません。 -->

- STEP 3 の plan の最後の行：`Plan: 36 to add, 0 to change, 0 to destroy.`
- STEP 3 の plan のうち、`aws_lambda_function.chat` のブロック（`# aws_lambda_function.chat will be created` の行から、対応する `}` まで）：

```text
  # aws_lambda_function.chat will be created
  + resource "aws_lambda_function" "chat" {
      + architectures                  = (known after apply)
      + arn                            = (known after apply)
      + code_sha256                    = (known after apply)
      + filename                       = "./.build/chat_lambda.zip"
      + function_name                  = "simplechat-chat"
      + handler                        = "index.lambda_handler"
      + id                             = (known after apply)
      + invoke_arn                     = (known after apply)
      + last_modified                  = (known after apply)
      + memory_size                    = 128
      + package_type                   = "Zip"
      + publish                        = false
      + qualified_arn                  = (known after apply)
      + qualified_invoke_arn           = (known after apply)
      + region                         = "us-east-1"
      + reserved_concurrent_executions = -1
      + response_streaming_invoke_arn  = (known after apply)
      + role                           = (known after apply)
      + runtime                        = "python3.14"
      + signing_job_arn                = (known after apply)
      + signing_profile_version_arn    = (known after apply)
      + skip_destroy                   = false
      + source_code_hash               = "brxEawySDbKyPxuBaYHMWxOTTst568fAsfmeVyulcu0="
      + source_code_size               = (known after apply)
      + tags_all                       = {
          + "Environment" = "Dev"
          + "ManagedBy"   = "Terraform"
          + "Project"     = "simplechat"
        }
      + timeout                        = 30
      + version                        = (known after apply)

      + environment {
          + variables = {
              + "MODEL_ID"                = "us.amazon.nova-lite-v1:0"
              + "SHARED_BEDROCK_ROLE_ARN" = "arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock"
            }
        }

      + ephemeral_storage (known after apply)

      + logging_config (known after apply)

      + tracing_config (known after apply)
    }
```

- STEP 4 の apply の最後の行：`Apply complete! Resources: 36 added, 0 changed, 0 destroyed.`
- STEP 4 の `cloudfront_distribution_id`：`E2CS4F1O0XTTVR`
- STEP 5 のログイン前の API の結果（`curl` の 1 行目）：`HTTP/2 401`
- STEP 5 の Lambda のログ（STEP 5 の手順 7 のコマンドで表示された行）：

```text
2026-12-12T08:51:33.701000+00:00 2026/12/12/[$LATEST]046eb2f6b14f4d878a98a16235e61964 Using model: us.amazon.nova-lite-v1:0
2026-12-12T08:51:36.860000+00:00 2026/12/12/[$LATEST]046eb2f6b14f4d878a98a16235e61964 Bedrock response: {"output": {"message": {"content": [{"text": "AWS Lambda（アマゾン ウェブ サービス ラムダ）は、サーバーレスコンピューティングサービスです。AWS Lam…（以下略。全 971 文字）"}], "role": "assistant"}}, "stopReason": "max_tokens", "usage": {"inputTokens": 8, "outputTokens": 512, "totalTokens": 520, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-12T08:51:36.863000+00:00 2026/12/12/[$LATEST]046eb2f6b14f4d878a98a16235e61964 REPORT RequestId: 67c9cb23-eab0-44e8-b1e9-56f9d3903a0c	Duration: 4959.85 ms	Billed Duration: 5356 ms	Memory Size: 128 MB	Max Memory Used: 90 MB	Init Duration: 395.30 ms
```

- 気づき・疑問：
  - 自分のアカウントの Bedrock がそのまま使えた（ログに `Switching to the shared Bedrock role` の行は出ていない）
  - 「AWS Lambda とは何ですか？」への回答は `stopReason: max_tokens`（出力 512 トークン）で、途中で切れていた。`maxTokens: 512` は短い説明の質問でも上限に届く。実装レベルで `maxTokens` を変えて比べる候補になる
  - 最初の呼び出しなので `Init Duration: 395.30 ms`（コールドスタート）が加わり、全体で約 5 秒かかった

## 宿題

<!-- 基礎・実装・発展1・発展2の順に進め、できたところまで書いて提出します。 -->

- どこまで進んだか：基礎（AWS へのデプロイと動作確認まで完了。発展1・発展2 は変更を用意し、手元テストと `terraform validate` まで。AWS への適用はしていない）
- やったこと：
  - `lec07-start` を取り込み、`lec07` ブランチを用意した
  - 基礎：state 用バケットの作成、画面のビルド、plan（36 件の作成だけ）を読んでから apply、公開 URL でログインして質問、ログイン前の 401、Lambda のログを確かめた
  - 発展1：`index.py` を Gemini API 呼び出しに書き換え、`lambda.tf` に Secrets Manager の権限を加えた（`lectures/07/homework/advanced1-gemini.patch`）。AWS なしの手元テスト（`local_test_gemini.py`）で、回答・会話の続き・400・404 の失敗を確かめた
  - 発展2：エイリアス `live` を経由する構成の変更を用意した（`lectures/07/homework/advanced2-alias.patch`）。`terraform fmt -check` と `terraform validate` は通過（patch を当てた状態で確認）
- 基礎の記録（動作・公開範囲・構成・月額試算。実装・発展1・発展2 は下の欄に書きます）：
  - 動作：2026-12-12 08:51（UTC）に画面から「AWS Lambda とは何ですか？」を送り、回答が返った。ログでは、モデル `us.amazon.nova-lite-v1:0`、トークン数は入力 8・出力 512（`stopReason: max_tokens`）、実行時間 `Duration: 4959.85 ms`（`Init Duration: 395.30 ms` のコールドスタートを含む）、メモリ使用 90 MB／128 MB
  - 公開範囲：画面の URL（CloudFront）は誰でも開けるが、Cognito でログインしないと質問できない。API（`/chat` の POST）は API Gateway が Cognito のトークンを確かめ、トークンがなければ 401 を返す（Lambda は呼ばれない）。画面からのサインアップはできず、ログインできるのは `allowed_emails` のアドレスだけ。実物では、ログインせずに API を呼ぶと `HTTP/2 401` になること、画面にサインアップのタブがないことを確かめた
  - 構成：CDN＝`aws_cloudfront_distribution`、画面ファイル＝`aws_s3_bucket`（＋アップロードする `aws_s3_object`）、認証＝`aws_cognito_user_pool`・`aws_cognito_user_pool_client`・`aws_cognito_user`、API の入口＝`aws_api_gateway_rest_api`・`aws_api_gateway_authorizer`、アプリの処理＝`aws_lambda_function.chat`（実行ロール `aws_iam_role.chat_lambda`）、回答の生成＝`aws_iam_role_policy.chat_lambda_bedrock` で許可した Bedrock、ログ＝`aws_cloudwatch_log_group.chat_lambda`（`terraform state list` で、これらを含む 30 種・36 個のリソースがあることを確かめた。API Gateway の部品はほかに method・integration・stage・deployment など）
  - 月額試算（トークン数はログの `usage` の実測値。単価は料金ページで再確認が必要）：
    - 前提：利用者 100 人 × 1 日 10 回 × 20 日 = 20,000 回／月、1 回あたり入力 8・出力 512 トークン（STEP 5 の 1 回の実測。会話を続けると入力は履歴の分だけ増える）
    - 単価：Nova Lite 入力 0.06 ドル／100 万トークン、出力 0.24 ドル／100 万トークン（料金ページはこの作業環境から開けなかったので、知っている値で計算した。提出前に料金ページで確かめる）
    - 推論の月額 = 20,000 ×（8 × 0.06 ＋ 512 × 0.24）／ 1,000,000 = 20,000 × 0.000123 ＝ 約 2.47 ドル。出力が 512 トークンで打ち切られているので、出力の上限がそのまま費用の上限になる
    - Lambda・API Gateway・CloudFront・S3・CloudWatch Logs の料金は別に計算する
- AI ツールを使った箇所と、自分で確かめた範囲：Claude Code で、AWS CLI・Terraform のコマンドの実行（state 用バケット、plan、apply、401 の確認、ログの取得）、発展1・発展2 の変更（patch）と手元テスト、この記録の下書きを行った。AWS へのログイン（デバイスコードの許可）、plan の結果（36 件の作成だけ）を見てからの apply の承認、画面でのログイン・パスワード変更・質問と回答の確認は自分で行った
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
- 観測した失敗と、その原因・修正の根拠（手元テスト）：存在しないモデル名にすると 404（`models/... is not found for API version v1beta`）になり、画面には 500 を返した。原因は URL のモデル名で、接続の項目（URL・パス）の不一致にあたる。最初は HTTPError の本文が複数行でログに出ていたので、1 行にまとめて状態コードと一緒にログに書くようにした。また、会話の続きでは応答の `parts` に `thoughtSignature` が付くことを確かめた（本文は `text` だけをつなげて取り出すので、影響はない）。AWS（Lambda）にはまだ適用していない
- 動作の結果（Lambda のログなど）：手元テストで「桃太郎の話を3行で教えて」に回答が返り（`usageMetadata`：入力 9・出力 78 トークン、`finishReason: STOP`）、続けて「その話の登場人物を、名前だけ箇条書きで」にも、履歴を踏まえた回答が返った（入力 102・出力 31）。AWS（Lambda）にはまだ適用していない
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
