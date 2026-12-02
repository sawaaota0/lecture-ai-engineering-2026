# 第7回 宿題の準備物

AWS の操作（`aws sso login`・`terraform apply`・画面でのログイン）は、自分の Codespace で行います。
このフォルダには、宿題の各レベルで使う変更を、すぐ適用できる形で置いています。リポジトリの `simplechat/` は、基礎を終えたときと同じ（元の）状態のままです。

| ファイル | レベル | 内容 |
|---|---|---|
| `advanced1-gemini.patch` | 発展1 | `index.py` の LLM の呼び出しを Gemini API（`urllib.request`）に変え、`lambda.tf` に Secrets Manager の読み取り権限とシークレットの ARN の環境変数を加える |
| `local_test_gemini.py` | 発展1 | 発展1 の patch を当てた `index.py` を、AWS なしで手元から実行するテスト（boto3 を偽物に差し替え、Gemini は本物を呼ぶ） |
| `advanced2-alias.patch` | 発展2 | `publish = true`、`lambda_alias.tf`（エイリアス `live`）、`stable_version`・`canary_weight` の変数、`chat_lambda_latest_version` の出力、API Gateway のエイリアス経由化 |

## 実装（1 か所の変更）

Git の差分が出ない、いちばん小さい変更として `terraform.tfvars` の `model_id` を変えます。

```hcl
model_id = "us.amazon.nova-micro-v1:0"
```

`terraform plan -out=day7.tfplan` で `aws_lambda_function.chat` の環境変数 `MODEL_ID` だけが `update in-place`（`Plan: 0 to add, 1 to change, 0 to destroy.`）になることを確かめてから適用します。戻すときは `us.amazon.nova-lite-v1:0` に書き直して、もう一度 plan と apply をします。

## 発展1（Gemini API）

```bash
# 1. 手元でテスト（Codespaces secret の GEMINI_API_KEY を使う）
git apply lectures/07/homework/advanced1-gemini.patch
python3 lectures/07/homework/local_test_gemini.py

# 2. キーを Secrets Manager に置く（Terraform を通さない）
export AWS_PROFILE=lecture-practical-ai-engineering
aws secretsmanager create-secret --name simplechat/gemini-api-key --secret-string "$GEMINI_API_KEY"

# 3. terraform.tfvars の model_id を "gemini-3.5-flash-lite" にして plan → apply
cd simplechat/terraform
terraform plan -out=day7.tfplan     # 1 to add（IAM ポリシー）, 1 to change（Lambda）
terraform apply day7.tfplan

# 4. 戻す
cd ../.. && git restore simplechat/lambda/index.py simplechat/terraform/lambda.tf
# terraform.tfvars の model_id を us.amazon.nova-lite-v1:0 に戻して plan → apply（0 to add, 1 to change, 1 to destroy）
```

## 発展2（Blue/Green）

```bash
git apply lectures/07/homework/advanced2-alias.patch
cd simplechat/terraform
terraform plan -out=day7.tfplan     # Plan: 3 to add, 3 to change, 2 to destroy.
```

そのあとは problem.md の 2-1 の手順 2〜7 と、2-2 を行います。

## 片付けのときに忘れないこと

`aws secretsmanager delete-secret --secret-id simplechat/gemini-api-key --force-delete-without-recovery`
