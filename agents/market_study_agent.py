from typing import Any
from llm_client import generate_structured
from models import MarketOutlook
from .base_agent import BaseAgent


class MarketStudyAgent(BaseAgent):
    name = "MarketStudyAgent"
    role = "Studies broad market regime, index trend, volatility, and macro catalysts."

    def run(self, context: dict[str, Any]) -> MarketOutlook:
        region = context.get("region", "IN")
        index_name = "NIFTY 50" if region == "IN" else "S&P 500"

        if self.demo_mode:
            return MarketOutlook(
                regime="bullish",
                index_trend=f"{index_name} trading above 20-day and 50-day EMA with higher lows.",
                volatility_level="Low-to-Moderate (VIX ~13.8)",
                macro_drivers=[
                    "Steady domestic institutional inflows",
                    "Stable central bank rate outlook",
                    "Improving quarterly earnings breadth",
                ],
                favored_styles=["Quality Growth", "Large-Cap Momentum"],
                confidence=0.78,
            )

        import yfinance as yf

        symbol = "^NSEI" if region == "IN" else "^GSPC"
        vix_symbol = "^INDIAVIX" if region == "IN" else "^VIX"

        hist = yf.Ticker(symbol).history(period="3mo")
        close = hist["Close"]
        last_close = float(close.iloc[-1])
        ema20 = float(close.ewm(span=20).mean().iloc[-1])
        ema50 = float(close.ewm(span=50).mean().iloc[-1])
        pct_1m = float(((last_close / close.iloc[-21]) - 1) * 100) if len(close) >= 21 else 0.0

        vix_hist = yf.Ticker(vix_symbol).history(period="5d")
        vix_val = float(vix_hist["Close"].iloc[-1]) if not vix_hist.empty else 0.0

        prompt = (
            f"You are {self.name}. {self.role}\n"
            f"Analyze the {region} equity market ({index_name} / {symbol}) using these live metrics:\n"
            f"- Last Close: {last_close:.2f}\n"
            f"- 20-day EMA: {ema20:.2f}\n"
            f"- 50-day EMA: {ema50:.2f}\n"
            f"- 1-Month Return: {pct_1m:.2f}%\n"
            f"- Volatility Index ({vix_symbol}): {vix_val:.2f}\n\n"
            "Classify the market regime, summarize the index trend and volatility, "
            "list key macro drivers, and recommend favored equity styles."
        )
        return generate_structured(prompt, MarketOutlook)
