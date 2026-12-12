"""第3回 演習・宿題で追加したツールのテスト（LLMもAPIキーも使わない）。

- make_quiz: 指定した回の用語から問題と答えを作る
- save_learning_log: requires_approval=True で登録しているので、承認されるまで書き込まない
"""

import json

import pytest
from pydantic_ai import DeferredToolRequests, ToolDenied
from pydantic_ai.messages import ToolCallPart, ToolReturnPart
from pydantic_ai.models.test import TestModel

from app import tools
from app.agent import agent, run_with_approval


@pytest.fixture
def log_dir(tmp_path, monkeypatch):
    """本物の learning_log/ を汚さないよう、保存先を一時ディレクトリに差し替える。"""
    d = tmp_path / "learning_log"
    monkeypatch.setattr(tools, "LOG_DIR", d)
    return d


def _returns(result, name):
    return [
        p for m in result.all_messages() for p in m.parts
        if isinstance(p, ToolReturnPart) and p.tool_name == name
    ]


# --- make_quiz ---------------------------------------------------------------

def test_make_quiz_uses_terms_of_the_lecture():
    terms = {e["term"]: e for e in tools.load_glossary()}
    for _ in range(10):
        quiz = json.loads(tools.make_quiz(2))
        entry = terms[quiz["term"]]
        assert entry["lecture"] == 2
        assert quiz["term"] in quiz["question"]
        assert quiz["answer"] == entry["definition"]


def test_make_quiz_unknown_lecture():
    assert "ありません" in tools.make_quiz(99)


def test_make_quiz_is_offered_and_called_by_agent():
    model = TestModel(call_tools=["make_quiz"])
    with agent.override(model=model):
        result = agent.run_sync("第2回の確認問題を出して")
    assert _returns(result, "make_quiz")


# --- save_learning_log（関数単体） ----------------------------------------------

def test_save_learning_log_appends_markdown(log_dir):
    assert "保存しました" in tools.save_learning_log("LoRA", "- 低ランク行列だけ学習する")
    tools.save_learning_log("QLoRA", "- 4ビット量子化 + LoRA")
    files = list(log_dir.glob("*.md"))
    assert len(files) == 1  # 同じ日の記録は1つのファイルに追記される
    text = files[0].read_text(encoding="utf-8")
    assert "LoRA" in text and "QLoRA" in text
    assert text.index("低ランク") < text.index("4ビット")


def test_save_learning_log_rejects_empty_input(log_dir):
    assert "指定してください" in tools.save_learning_log("  ", "メモ")
    assert not log_dir.exists()


def test_save_learning_log_topic_cannot_change_file_path(log_dir):
    tools.save_learning_log("../../etc/passwd", "メモ")
    assert [p.parent for p in log_dir.parent.rglob("*.md")] == [log_dir]


# --- save_learning_log（エージェント経由・承認フロー） ------------------------------

def test_save_requires_approval_and_does_not_write_before_it(log_dir):
    model = TestModel(call_tools=["save_learning_log"])
    with agent.override(model=model):
        result = agent.run_sync("今日の学習を記録して")

    # 実行されず、承認待ちとして run が止まる
    assert isinstance(result.output, DeferredToolRequests)
    assert [c.tool_name for c in result.output.approvals] == ["save_learning_log"]
    assert not _returns(result, "save_learning_log")
    assert not log_dir.exists()


def test_save_runs_after_approval(log_dir):
    asked = []

    def approve(requests):
        asked.extend(c.tool_name for c in requests.approvals)
        return requests.build_results(approve_all=True)

    model = TestModel(call_tools=["save_learning_log"])
    result, usage = run_with_approval(agent, "今日の学習を記録して", model, approve=approve)

    assert asked == ["save_learning_log"]
    assert isinstance(result.output, str)
    assert "保存しました" in _returns(result, "save_learning_log")[0].content
    assert len(list(log_dir.glob("*.md"))) == 1
    assert usage.requests >= 2  # 承認の前後で run が2回に分かれる


def test_save_is_skipped_when_denied(log_dir):
    def deny(requests):
        return requests.build_results(
            approvals={c.tool_call_id: ToolDenied("利用者が保存を拒否しました。") for c in requests.approvals}
        )

    model = TestModel(call_tools=["save_learning_log"])
    result, _ = run_with_approval(agent, "今日の学習を記録して", model, approve=deny)

    assert isinstance(result.output, str)
    assert "拒否" in _returns(result, "save_learning_log")[0].content  # 拒否理由がモデルに戻る
    assert not log_dir.exists()


def test_other_tools_do_not_require_approval():
    model = TestModel(call_tools=["search_glossary", "get_lecture_summary", "make_quiz"])
    with agent.override(model=model):
        result = agent.run_sync("LoRAとは？")
    assert isinstance(result.output, str)
    assert not any(
        isinstance(p, ToolCallPart) and p.tool_name == "save_learning_log"
        for m in result.all_messages() for p in m.parts
    )
