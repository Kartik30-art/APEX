from decimal import Decimal

import pytest

from apex.autonomous import AutonomousDemoAgent


def test_agent_settings_select_supported_market_and_duration(tmp_path):
    agent = AutonomousDemoAgent(tmp_path / "agent.sqlite3")
    assert agent.settings()["selected_symbol"] == "EUR/USD"
    assert agent.settings()["duration_seconds"] == 600

    settings = agent.set_settings("USD/JPY", 5)
    assert settings["selected_symbol"] == "USD/JPY"
    assert settings["duration_seconds"] == 5
    assert settings["duration_label"] == "5 seconds"

    with pytest.raises(ValueError):
        agent.set_settings("XAU/USD", 600)
    with pytest.raises(ValueError):
        agent.set_settings("EUR/USD", 30)


def test_agent_publishes_mt5_live_quote(tmp_path):
    agent = AutonomousDemoAgent(tmp_path / "agent.sqlite3")
    tick = agent.add_tick("USD/JPY", "149.901", "149.903", "2026-12-01T12:00:00+00:00")
    assert tick["source"] == "MT5 broker quote"
    assert Decimal(tick["mid"]) == Decimal("149.902")
    chart = agent.chart("USD/JPY")
    assert chart["live_tick"] == tick
    assert len(chart["bars"]) == 1
    assert chart["bars"][0]["source"] == "MT5 live forming candle"
    assert Decimal(str(chart["bars"][0]["high"])) >= Decimal("149.902")
    assert Decimal(str(chart["bars"][0]["low"])) <= Decimal("149.902")


def test_open_trade_stores_duration_and_can_be_closed(tmp_path):
    agent = AutonomousDemoAgent(tmp_path / "agent.sqlite3")
    agent.set_settings("USD/JPY", 5)
    agent._maybe_open([{
        "symbol": "USD/JPY", "signal": "buy", "score": 80,
        "price": 150.0, "atr": 0.1, "reason": "test signal"
    }])
    account = agent.snapshot()["account"]
    assert len(account["open_trades"]) == 1
    trade = account["open_trades"][0]
    assert trade["duration_seconds"] == 5

    agent.close_trade(trade["id"], "150.02", "test duration close")
    after = agent.snapshot()["account"]
    assert len(after["open_trades"]) == 0
    assert len(after["closed_trades"]) == 1
