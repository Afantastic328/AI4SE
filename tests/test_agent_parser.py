# tests/test_agent_parser.py
import pytest

from wise.agent.parser import ActionParser


def test_parse_valid_json():
    raw = '{"type": "read_file", "parameters": {"path": "foo.py"}}'
    action = ActionParser.parse(raw)
    assert action.type == "read_file"
    assert action.parameters["path"] == "foo.py"


def test_parse_with_markdown_fence():
    raw = '```json\n{"type": "execute_shell", "parameters": {"command": "ls"}}\n```'
    action = ActionParser.parse(raw)
    assert action.type == "execute_shell"


def test_parse_invalid_json_raises():
    with pytest.raises(ValueError):
        ActionParser.parse("not json at all")


def test_parse_missing_type_raises():
    with pytest.raises(ValueError):
        ActionParser.parse('{"parameters": {"path": "foo"}}')


def test_parse_preserves_raw_response():
    raw = '```json\n{"type": "read_file", "parameters": {"path": "foo.py"}}\n```'
    action = ActionParser.parse(raw)
    assert action.raw_response == raw
