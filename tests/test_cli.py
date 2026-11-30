import asyncio
import os
import sys
from types import SimpleNamespace

import pytest

from kids_planner import kids_planner
from kids_planner.kids_planner import WeekendPlanEmail


def make_plan(has_plans=True, body="Sábado: parque"):
    return WeekendPlanEmail(has_plans=has_plans, subject="Planes", body=body, html_body="<p>hola</p>")


def run_main(monkeypatch, argv=(), plan=None, send_error=None):
    """Ejecuta main() con el agente y el envío falsos; devuelve las llamadas a send_email."""
    sent = []

    async def fake_run():
        return plan or make_plan()

    def fake_send_email(subject, body, html_body=None):
        if send_error:
            raise send_error
        sent.append((subject, body, html_body))
        return "enviado"

    monkeypatch.setattr(sys, "argv", ["kids-planner", *argv])
    monkeypatch.setattr(kids_planner, "run", fake_run)
    monkeypatch.setattr(kids_planner, "load_dotenv", lambda: None)
    monkeypatch.setattr(kids_planner, "send_email", fake_send_email)
    monkeypatch.setenv("DRY_RUN", "")
    kids_planner.main()
    return sent


def test_dry_run_flag_sets_env(monkeypatch, capsys):
    run_main(monkeypatch, ["--dry-run"])
    assert os.environ["DRY_RUN"] == "1"
    assert "enviado" in capsys.readouterr().out


def test_without_flag_does_not_enable_dry_run(monkeypatch):
    run_main(monkeypatch)
    assert os.environ["DRY_RUN"] == ""


def test_agent_output_is_sent_once_by_code(monkeypatch):
    sent = run_main(monkeypatch)  # no lanza SystemExit
    assert sent == [("Planes", "Sábado: parque", "<p>hola</p>")]


def test_no_plans_does_not_send(monkeypatch, capsys):
    sent = run_main(monkeypatch, plan=make_plan(has_plans=False, body="No hay planes disponibles."))
    assert sent == []
    assert "no se envió correo" in capsys.readouterr().out


def test_send_failure_propagates(monkeypatch):
    with pytest.raises(OSError):
        run_main(monkeypatch, send_error=OSError("boom"))


def test_agent_writes_email_without_email_tool(monkeypatch):
    captured = {}

    async def fake_runner_run(agent, *args, **kwargs):
        captured["agent"] = agent
        return SimpleNamespace(final_output=make_plan())

    monkeypatch.setattr(kids_planner.Runner, "run", fake_runner_run)
    plan = asyncio.run(kids_planner.run())

    agent = captured["agent"]
    assert agent.output_type is WeekendPlanEmail
    assert "send_email" not in [tool.name for tool in agent.tools]
    assert plan == make_plan()
