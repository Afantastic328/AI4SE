# src/wise/__main__.py
import click
from dotenv import load_dotenv

load_dotenv()

from wise.config import load_config


@click.group()
def cli():
    """Wise - Coding Agent Harness"""


@cli.command()
@click.argument("task")
@click.option("--rules", default="wise-rules.yaml", help="Path to rules file")
def run(task: str, rules: str):
    """Run the agent with a task description."""
    from wise.agent.loop import AgentLoop
    from wise.credentials.manager import CredentialManager

    config = load_config(rules)
    cred = CredentialManager()
    api_key = cred.get_key()
    if not api_key:
        click.echo("Error: No API key configured. Run 'wise config set-key' first.")
        return

    from wise.llm.qwen import QwenProvider
    provider = QwenProvider(api_key=api_key)
    loop = AgentLoop(provider, config)
    result = loop.run(task)
    click.echo(f"\nResult: {result}")


@cli.group()
def config():
    """Manage configuration and credentials."""


@config.command()
def status():
    """Show current configuration status."""
    from wise.credentials.manager import CredentialManager
    cred = CredentialManager()
    key_status = cred.get_key_status()
    click.echo(f"API Key: {key_status}")


@config.command("set-key")
def set_key():
    """Set API key securely."""
    import getpass

    from wise.credentials.manager import CredentialManager
    key = getpass.getpass("请输入 API Key（输入不可见）: ")
    cred = CredentialManager()
    cred.set_key(key)
    click.echo("✓ Key 已安全存储")


@config.command("clear-key")
def clear_key():
    """Clear stored API key."""
    from wise.credentials.manager import CredentialManager
    cred = CredentialManager()
    cred.clear_key()
    click.echo("✓ Key 已清除")


@cli.command()
@click.option("--port", default=7860, help="Port for web UI")
def web(port: int):
    """Launch Gradio web UI."""
    from wise.web.app import create_app
    app = create_app()
    app.launch(server_name="0.0.0.0", server_port=port)


if __name__ == "__main__":
    cli()
