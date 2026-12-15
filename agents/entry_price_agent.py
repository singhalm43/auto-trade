from typing import Any
from models import EntryPlan, StockCandidate
from .base_agent import BaseAgent


class EntryPriceAgent(BaseAgent):
    name = "EntryPriceAgent"
    role = "Identifies optimal entry price, support zones, and order type."

    def run(self, context: dict[str, Any]) -> EntryPlan:
        stock: StockCandidate = context["best_stock"]

        if self.demo_mode:
            current_price = 4150.0 if stock.ticker.endswith(".NS") else 425.0
            ideal = round(current_price * 0.985, 2)
            return EntryPlan(
                ticker=stock.ticker,
                current_price=current_price,
                ideal_entry_price=ideal,
                entry_zone_low=round(current_price * 0.975, 2),
                entry_zone_high=round(current_price * 0.992, 2),
                order_type="LIMIT",
                technical_rationale="Pullback to 20-day EMA and prior breakout support with RSI near 52.",
            )

        import yfinance as yf

        hist = yf.Ticker(stock.ticker).history(period="3mo")
        current_price = float(hist["Close"].iloc[-1])
        ema20 = float(hist["Close"].ewm(span=20).mean().iloc[-1])
        ideal = round(min(current_price, ema20), 2)

        return EntryPlan(
            ticker=stock.ticker,
            current_price=round(current_price, 2),
            ideal_entry_price=ideal,
            entry_zone_low=round(ideal * 0.99, 2),
            entry_zone_high=round(ideal * 1.005, 2),
            order_type="LIMIT",
            technical_rationale=f"Anchored near 20-day EMA ({ema20:.2f}) for favorable risk-reward.",
        )
