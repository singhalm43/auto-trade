import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict
from config import settings
from models import TradeBlueprint

PORTFOLIO_PATH = Path("history/paper_portfolio.json")


def _load_portfolio() -> Dict[str, Any]:
    if not PORTFOLIO_PATH.exists():
        return {
            "cash": settings.DEFAULT_CAPITAL,
            "realized_pnl": 0.0,
            "open_positions": [],
            "closed_trades": [],
        }
    try:
        return json.loads(PORTFOLIO_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {
            "cash": settings.DEFAULT_CAPITAL,
            "realized_pnl": 0.0,
            "open_positions": [],
            "closed_trades": [],
        }


def _save_portfolio(portfolio: Dict[str, Any]) -> None:
    PORTFOLIO_PATH.parent.mkdir(parents=True, exist_ok=True)
    PORTFOLIO_PATH.write_text(json.dumps(portfolio, indent=2), encoding="utf-8")


def sync_paper_positions(demo_mode: bool = False) -> Dict[str, Any]:
    """Check open paper positions against live prices and process stop-loss / target exits."""
    portfolio = _load_portfolio()
    if demo_mode or not portfolio["open_positions"]:
        return portfolio

    import yfinance as yf

    remaining = []
    changed = False

    for pos in portfolio["open_positions"]:
        hist = yf.Ticker(pos["ticker"]).history(start=pos["opened_at"][:10])
        if hist.empty:
            remaining.append(pos)
            continue

        low = float(hist["Low"].min())
        high = float(hist["High"].max())
        entry = float(pos["entry_price"])
        stop = float(pos["stop_loss"])
        t1 = float(pos["target_1"])
        t2 = float(pos["target_2"])
        qty = int(pos["qty"])

        if low <= stop:
            proceeds = round(qty * stop, 2)
            pnl = round((stop - entry) * qty, 2)
            portfolio["cash"] = round(portfolio["cash"] + proceeds, 2)
            portfolio["realized_pnl"] = round(portfolio["realized_pnl"] + pnl, 2)
            pos.update({"closed_at": datetime.now(timezone.utc).isoformat(), "exit_price": stop, "exit_reason": "STOP_LOSS", "pnl": pnl})
            portfolio["closed_trades"].append(pos)
            changed = True
        elif high >= t2:
            proceeds = round(qty * t2, 2)
            pnl = round((t2 - entry) * qty, 2)
            portfolio["cash"] = round(portfolio["cash"] + proceeds, 2)
            portfolio["realized_pnl"] = round(portfolio["realized_pnl"] + pnl, 2)
            pos.update({"closed_at": datetime.now(timezone.utc).isoformat(), "exit_price": t2, "exit_reason": "TARGET_2", "pnl": pnl})
            portfolio["closed_trades"].append(pos)
            changed = True
        else:
            if high >= t1 and not pos.get("t1_booked", False) and qty >= 2:
                half = qty // 2
                proceeds = round(half * t1, 2)
                pnl = round((t1 - entry) * half, 2)
                portfolio["cash"] = round(portfolio["cash"] + proceeds, 2)
                portfolio["realized_pnl"] = round(portfolio["realized_pnl"] + pnl, 2)
                pos["qty"] = qty - half
                pos["stop_loss"] = entry
                pos["t1_booked"] = True
                changed = True
            remaining.append(pos)

    if changed:
        portfolio["open_positions"] = remaining
        _save_portfolio(portfolio)

    return portfolio


def execute_paper_order(blueprint: TradeBlueprint) -> Dict[str, Any]:
    """Size and place a simulated paper order from the TradeBlueprint."""
    portfolio = _load_portfolio()
    ticker = blueprint.best_stock.ticker
    entry_px = blueprint.entry_plan.ideal_entry_price
    stop_px = blueprint.exit_plan.stop_loss

    if any(p["ticker"] == ticker for p in portfolio["open_positions"]):
        return {"status": "SKIPPED", "reason": f"Already holding open paper position in {ticker}", "portfolio": portfolio}

    risk_per_share = max(entry_px - stop_px, entry_px * 0.01)
    max_risk_amt = portfolio["cash"] * (settings.MAX_RISK_PER_TRADE_PCT / 100.0)
    qty_by_risk = int(max_risk_amt // risk_per_share)
    qty_by_cash = int(portfolio["cash"] // entry_px)
    qty = max(min(qty_by_risk, qty_by_cash), 0)

    if qty <= 0:
        return {"status": "SKIPPED", "reason": "Insufficient virtual cash for 1 share", "portfolio": portfolio}

    cost = round(qty * entry_px, 2)
    portfolio["cash"] = round(portfolio["cash"] - cost, 2)
    order = {
        "opened_at": datetime.now(timezone.utc).isoformat(),
        "ticker": ticker,
        "qty": qty,
        "entry_price": entry_px,
        "stop_loss": stop_px,
        "target_1": blueprint.exit_plan.target_1,
        "target_2": blueprint.exit_plan.target_2,
        "t1_booked": False,
        "status": "FILLED_PAPER",
    }
    portfolio["open_positions"].append(order)
    _save_portfolio(portfolio)
    return {"status": "FILLED_PAPER", "order": order, "portfolio": portfolio}

def execute_fno_paper_order(blueprint: TradeBlueprint) -> Dict[str, Any]:
    """Place a simulated defined-risk F&O paper spread capped at 10% of virtual capital."""
    fno = blueprint.fno_plan
    if not fno or fno.strategy_type == "NO_TRADE":
        return {"status": "NO_TRADE", "reason": fno.rationale if fno else "No F&O plan"}
    portfolio = _load_portfolio()
    max_risk = portfolio["cash"] * 0.10
    if fno.max_loss_amount > max_risk or fno.net_debit_or_margin > portfolio["cash"]:
        return {"status": "SKIPPED", "reason": f"Exceeds 10% risk cap ({max_risk:.2f}) or available cash"}

    symbol = f"{fno.underlying}_{fno.strategy_type}_{fno.expiry_type}"
    if any(p["ticker"] == symbol for p in portfolio["open_positions"]):
        return {"status": "SKIPPED", "reason": f"Already holding open F&O spread in {symbol}"}

    portfolio["cash"] = round(portfolio["cash"] - fno.net_debit_or_margin, 2)
    order = {
        "opened_at": datetime.now(timezone.utc).isoformat(),
        "ticker": symbol,
        "qty": fno.lot_size,
        "entry_price": fno.net_debit_or_margin,
        "stop_loss": round(max(fno.net_debit_or_margin - fno.max_loss_amount, 0.0), 2),
        "target_1": round(fno.net_debit_or_margin + fno.max_profit_amount * 0.5, 2),
        "target_2": round(fno.net_debit_or_margin + fno.max_profit_amount, 2),
        "t1_booked": False,
        "strategy": fno.strategy_type,
        "status": "FILLED_PAPER_FNO",
    }
    portfolio["open_positions"].append(order)
    _save_portfolio(portfolio)
    return {"status": "FILLED_PAPER_FNO", "order": order, "portfolio": portfolio}
