import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from models import TradeBlueprint

LOG_PATH = Path("history/trade_log.json")


def _load_log() -> List[Dict[str, Any]]:
    if not LOG_PATH.exists():
        return []
    try:
        return json.loads(LOG_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def _save_log(entries: List[Dict[str, Any]]) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text(json.dumps(entries, indent=2), encoding="utf-8")


def evaluate_and_summarize(demo_mode: bool = False) -> str:
    """Evaluate open trades against live prices and return a feedback summary for the agents."""
    entries = _load_log()
    if not entries:
        return "No prior trades logged yet. This is the baseline run."

    if not demo_mode:
        import yfinance as yf

        updated = False
        for item in entries:
            if item.get("status") != "OPEN":
                continue
            ticker = item["ticker"]
            start_date = item["created_at"][:10]
            hist = yf.Ticker(ticker).history(start=start_date)
            if hist.empty:
                continue

            entry_px = float(item["entry_price"])
            stop_px = float(item["stop_loss"])
            t1_px = float(item["target_1"])
            t2_px = float(item["target_2"])

            period_low = float(hist["Low"].min())
            period_high = float(hist["High"].max())

            if period_low <= stop_px:
                item["status"] = "STOPPED_OUT"
                item["outcome_pct"] = round(((stop_px - entry_px) / entry_px) * 100, 2)
                updated = True
            elif period_high >= t2_px:
                item["status"] = "TARGET_2_HIT"
                item["outcome_pct"] = round(((t2_px - entry_px) / entry_px) * 100, 2)
                updated = True
            elif period_high >= t1_px:
                item["status"] = "TARGET_1_HIT"
                item["outcome_pct"] = round(((t1_px - entry_px) / entry_px) * 100, 2)
                updated = True

        if updated:
            _save_log(entries)

    closed = [e for e in entries if e.get("status") != "OPEN"]
    wins = [e for e in closed if (e.get("outcome_pct") or 0) > 0]
    win_rate = round((len(wins) / len(closed)) * 100, 1) if closed else 0.0
    avg_ret = round(sum(e.get("outcome_pct", 0) for e in closed) / len(closed), 2) if closed else 0.0

    recent = entries[-5:]
    recent_lines = [
        f"- {e['created_at'][:10]} | {e['ticker']} ({e['sector']}, regime={e['regime']}) -> {e['status']} ({e.get('outcome_pct', 'open')}%)"
        for e in recent
    ]
    return (
        f"Historical Performance: {len(entries)} total trades, {len(closed)} closed, "
        f"Win Rate: {win_rate}%, Avg Closed Return: {avg_ret}%.\n"
        "Recent Trades:\n" + "\n".join(recent_lines)
    )


def record_trade(blueprint: TradeBlueprint) -> None:
    """Append a new trade blueprint to the persistent journal."""
    entries = _load_log()
    entries.append(
        {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "regime": blueprint.market_outlook.regime,
            "sector": blueprint.best_stock.sector,
            "ticker": blueprint.best_stock.ticker,
            "entry_price": blueprint.entry_plan.ideal_entry_price,
            "stop_loss": blueprint.exit_plan.stop_loss,
            "target_1": blueprint.exit_plan.target_1,
            "target_2": blueprint.exit_plan.target_2,
            "status": "OPEN",
            "outcome_pct": None,
        }
    )
    _save_log(entries)
