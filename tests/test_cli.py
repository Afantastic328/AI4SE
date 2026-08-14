# tests/test_cli.py
from unittest.mock import patch

from click.testing import CliRunner

from wise.__main__ import cli


def test_cli_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "run" in result.output


def test_cli_config_status():
    runner = CliRunner()
    with patch("wise.credentials.manager.CredentialManager.get_key_status", return_value="未配置"):
        result = runner.invoke(cli, ["config", "status"])
    assert result.exit_code == 0
    assert "未配置" in result.output


def test_cli_set_key():
    runner = CliRunner()
    with patch("wise.credentials.manager.CredentialManager.set_key") as mock_set:
        result = runner.invoke(cli, ["config", "set-key"], input="test-key-123\n")
    assert result.exit_code == 0
    mock_set.assert_called_once_with("test-key-123")


def test_cli_clear_key():
    runner = CliRunner()
    with patch("wise.credentials.manager.CredentialManager.clear_key") as mock_clear:
        result = runner.invoke(cli, ["config", "clear-key"])
    assert result.exit_code == 0
    mock_clear.assert_called_once()
