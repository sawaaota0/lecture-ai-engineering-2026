"""第6回: MCP サーバーとクライアントの配線テスト（LLM も API キーも使わない）。

app/mcp_servers.json の glossary サーバーを実際に起動し（stdio）、TestModel で
「ツールが MCP 経由で公開され、呼ばれ、結果が戻るか」を確かめる。
"""

import json

from pydantic_ai.messages import ToolCallPart, ToolReturnPart
from pydantic_ai.models.test import TestModel

from app.agent import MCP_CONFIG, build_mcp_agent

GLOSSARY_TOOL = "glossary_search_glossary"  # 設定ファイルのサーバー名 "glossary" が前に付く


def _glossary_only_config(tmp_path):
    """設定のうち glossary サーバーだけを使う（演習で足した fetch などの外部サーバーは起動しない）。"""
    config = json.loads(MCP_CONFIG.read_text(encoding="utf-8"))
    assert "glossary" in config["mcpServers"], "app/mcp_servers.json に glossary サーバーが必要"
    path = tmp_path / "mcp_servers.json"
    path.write_text(
        json.dumps({"mcpServers": {"glossary": config["mcpServers"]["glossary"]}}), encoding="utf-8"
    )
    return path


def _parts(result, kind):
    return [p for m in result.all_messages() for p in m.parts if isinstance(p, kind)]


def test_glossary_server_exposes_search_tool(tmp_path):
    model = TestModel(call_tools=[])
    build_mcp_agent(_glossary_only_config(tmp_path)).run_sync("ツール一覧", model=model)

    offered = {t.name for t in model.last_model_request_parameters.function_tools}
    assert GLOSSARY_TOOL in offered  # 演習でツールを足しても壊れないよう「含む」で判定


def test_glossary_result_comes_back_through_mcp(tmp_path):
    model = TestModel(call_tools=[GLOSSARY_TOOL])
    result = build_mcp_agent(_glossary_only_config(tmp_path)).run_sync("LoRAとは？", model=model)

    assert [p.tool_name for p in _parts(result, ToolCallPart)] == [GLOSSARY_TOOL]
    returns = _parts(result, ToolReturnPart)
    assert returns and returns[0].tool_name == GLOSSARY_TOOL
    assert str(returns[0].content).strip()  # 検索結果（または「見つかりませんでした」）が戻っている
    assert result.output


# --- 第6回 宿題（実装）: make_quiz を MCP 経由で使う ---

QUIZ_TOOL = "glossary_make_quiz"
SUMMARY_TOOL = "glossary_get_lecture_summary"


def _quiz_return(tmp_path, args):
    """TestModel に make_quiz を指定の引数で呼ばせ、MCP 越しに戻ってきた結果（JSON）を返す。"""
    model = TestModel(call_tools=[QUIZ_TOOL])
    agent = build_mcp_agent(_glossary_only_config(tmp_path))
    # TestModel は通常ダミー引数を作るので、引数を固定したいときは生成関数を差し替える
    model.gen_tool_args = lambda tool_def: args
    result = agent.run_sync("確認問題を出して", model=model)
    returns = [p for p in _parts(result, ToolReturnPart) if p.tool_name == QUIZ_TOOL]
    assert returns, "make_quiz の結果が MCP 経由で戻っていない"
    content = returns[0].content
    return json.loads(content if isinstance(content, str) else json.dumps(content))


def test_quiz_and_summary_tools_are_exposed(tmp_path):
    model = TestModel(call_tools=[])
    build_mcp_agent(_glossary_only_config(tmp_path)).run_sync("ツール一覧", model=model)

    tools = {t.name: t for t in model.last_model_request_parameters.function_tools}
    assert {QUIZ_TOOL, SUMMARY_TOOL} <= tools.keys()
    params = tools[QUIZ_TOOL].parameters_json_schema["properties"]
    assert set(params) == {"lecture", "num_questions"}  # 型ヒントが MCP の引数スキーマになる
    assert "確認問題" in tools[QUIZ_TOOL].description  # docstring が説明文になる


def test_make_quiz_returns_questions_for_existing_lecture(tmp_path):
    quiz = _quiz_return(tmp_path, {"lecture": 2, "num_questions": 2})
    assert isinstance(quiz, list) and len(quiz) == 2
    for q in quiz:
        assert q["lecture"] == 2
        assert q["question"].endswith("の意味は？")
        assert q["answer"]


def test_make_quiz_unknown_lecture_returns_clear_error(tmp_path):
    quiz = _quiz_return(tmp_path, {"lecture": 99})
    assert "第99回" in quiz["error"]
    assert 1 in quiz["available_lectures"] and 99 not in quiz["available_lectures"]


def test_make_quiz_out_of_range_count_returns_clear_error(tmp_path):
    quiz = _quiz_return(tmp_path, {"lecture": 1, "num_questions": 0})
    assert "1〜5" in quiz["error"]
