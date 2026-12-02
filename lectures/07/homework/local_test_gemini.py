"""発展1：Gemini 版の simplechat/lambda/index.py を、AWS なしで手元から動かすテスト。

boto3（Secrets Manager / Bedrock）を差し替え、API キーは環境変数 GEMINI_API_KEY から渡す。
実際の Gemini API を呼ぶので、無料枠を 2〜3 回分使う。

    GEMINI_API_KEY=... MODEL_ID=gemini-3.5-flash-lite python3 lectures/07/homework/local_test_gemini.py
"""
import importlib.util
import json
import os
import sys
import types
from pathlib import Path

LAMBDA_DIR = Path(__file__).resolve().parents[3] / "simplechat" / "lambda"


class FakeSecrets:
    def get_secret_value(self, SecretId):
        print(f"[fake] secretsmanager.get_secret_value(SecretId={SecretId!r})")
        return {"SecretString": os.environ["GEMINI_API_KEY"]}


# boto3 / botocore を最小限の偽物にする（Lambda の実行環境には本物がある）
boto3 = types.ModuleType("boto3")
boto3.client = lambda name, **kw: FakeSecrets() if name == "secretsmanager" else object()
botocore = types.ModuleType("botocore")
botocore_config = types.ModuleType("botocore.config")
botocore_config.Config = lambda **kw: None
botocore_exc = types.ModuleType("botocore.exceptions")
botocore_exc.ClientError = type("ClientError", (Exception,), {})
sys.modules.update({"boto3": boto3, "botocore": botocore,
                    "botocore.config": botocore_config, "botocore.exceptions": botocore_exc})

os.environ.setdefault("MODEL_ID", "gemini-3.5-flash-lite")
os.environ.setdefault("GEMINI_API_KEY_SECRET_ARN", "arn:aws:secretsmanager:us-east-1:000000000000:secret:simplechat/gemini-api-key-XXXXXX")

spec = importlib.util.spec_from_file_location("index", LAMBDA_DIR / "index.py")
index = importlib.util.module_from_spec(spec)
spec.loader.exec_module(index)

context = types.SimpleNamespace(invoked_function_arn="arn:aws:lambda:us-east-1:000000000000:function:simplechat-chat")


def call(message, history):
    event = {"body": json.dumps({"message": message, "conversationHistory": history})}
    res = index.lambda_handler(event, context)
    body = json.loads(res["body"])
    print(f"--> status {res['statusCode']}")
    return res["statusCode"], body


# 1 回目：新しい会話
status, body = call("桃太郎の話を3行で教えて", [])
assert status == 200, body
print("回答:", body["response"])
# 画面に返す履歴の役割は assistant のまま（Gemini の model にはしない）
assert [m["role"] for m in body["conversationHistory"]] == ["user", "assistant"]

# 2 回目：会話の続き（履歴の assistant が model に変換されて送られること）
status, body2 = call("その話の登場人物を、名前だけ箇条書きで", body["conversationHistory"])
assert status == 200, body2
print("回答:", body2["response"])

# 3 回目：不正な入力は Gemini を呼ばずに 400
status, _ = call("", [])
assert status == 400
print("OK: all checks passed")
