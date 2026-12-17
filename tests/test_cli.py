import pytest
from typer.testing import CliRunner

from finops_agent.cli import app

runner = CliRunner()


@pytest.fixture(autouse=True)
def mock_env(monkeypatch):
    monkeypatch.setenv("FINOPS_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def test_report_writes_markdown(tmp_path):
    out = tmp_path / "reports" / "finops.md"
    result = runner.invoke(app, ["report", "-o", str(out)])
    assert result.exit_code == 0, result.output
    assert out.read_text().startswith("# AWS FinOps report")


@pytest.mark.parametrize("command", ["anomalies", "waste", "forecast", "remediate"])
def test_commands_run_on_mock_data(command):
    result = runner.invoke(app, [command])
    assert result.exit_code == 0, result.output


def test_waste_prints_total():
    assert "Total potential savings" in runner.invoke(app, ["waste"]).output


def test_ask_requires_api_key():
    result = runner.invoke(app, ["ask", "What did we spend?"])
    assert result.exit_code == 1
    assert "ANTHROPIC_API_KEY" in result.output
