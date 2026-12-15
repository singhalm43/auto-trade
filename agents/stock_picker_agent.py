from typing import Any, Dict, List
from llm_client import generate_structured
from models import MarketOutlook, SectorRiskReport, StockCandidate
from .base_agent import BaseAgent

DEFAULT_WATCHLIST: Dict[str, List[str]] = {
    "IN": ["TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS", "SUNPHARMA.NS", "RELIANCE.NS"],
    "US": ["MSFT", "AAPL", "NVDA", "JPM", "UNH", "XOM"],
}


class StockPickerAgent(BaseAgent):
    name = "StockPickerAgent"
    role = "Screens favored sectors and selects the highest-conviction stock."

    def run(self, context: dict[str, Any]) -> StockCandidate:
        region = context.get("region", "IN")
        outlook: MarketOutlook = context["market_outlook"]
        sector_reports: List[SectorRiskReport] = context["sector_risks"]
        learning_summary: str = context.get("learning_summary", "")
        favored = [s.sector for s in sector_reports if s.allocation_stance == "overweight"]

        if self.demo_mode:
            if region == "IN":
                return StockCandidate(
                    ticker="TCS.NS",
                    company_name="Tata Consultancy Services",
                    sector=favored[0] if favored else "Information Technology",
                    thesis="Industry-leading ROE, strong deal TCV, and low balance-sheet risk.",
                    fundamental_score=8.8,
                    momentum_score=7.9,
                    selected=True,
                )
            return StockCandidate(
                ticker="MSFT",
                company_name="Microsoft Corporation",
                sector=favored[0] if favored else "Information Technology",
                thesis="Durable cloud & AI enterprise moat with consistent margin expansion.",
                fundamental_score=9.1,
                momentum_score=8.2,
                selected=True,
            )

        import yfinance as yf

        snapshots = []
        for sym in DEFAULT_WATCHLIST.get(region, DEFAULT_WATCHLIST["US"]):
            ticker = yf.Ticker(sym)
            hist = ticker.history(period="3mo")
            if hist.empty:
                continue
            close = hist["Close"]
            last_px = float(close.iloc[-1])
            ret_3m = float(((last_px / close.iloc[0]) - 1) * 100)
            info = ticker.fast_info
            snapshots.append(
                {
                    "ticker": sym,
                    "last_price": round(last_px, 2),
                    "return_3m_pct": round(ret_3m, 2),
                    "market_cap": getattr(info, "market_cap", None),
                }
            )

        prompt = (
            f"You are {self.name}. {self.role}\n"
            f"Market Outlook: {outlook.model_dump_json()}\n"
            f"Sector Risk Reports: {[s.model_dump() for s in sector_reports]}\n"
            f"Past Performance Feedback:\n{learning_summary}\n"
            f"Live Watchlist Snapshots: {snapshots}\n\n"
            "Select the single best stock from the watchlist (prioritizing overweight sectors, "
            "strong fundamentals, healthy momentum, and avoiding tickers that recently stopped out). "
            "Set selected=True."
        )
        candidate = generate_structured(prompt, StockCandidate)
        candidate.selected = True
        return candidate
