from typing import Any
from config import settings
from llm_client import generate_structured
from models import FnOPlan, MarketOutlook, StockCandidate
from .base_agent import BaseAgent


class FnOStrategyAgent(BaseAgent):
    name = "FnOStrategyAgent"
    role = "Designs strictly defined-risk Call and Put F&O spreads with a 10% max capital cap and >=0.80 confidence filter."

    def run(self, context: dict[str, Any]) -> FnOPlan:
        region = context.get("region", "IN")
        outlook: MarketOutlook = context["market_outlook"]
        stock: StockCandidate = context["best_stock"]
        max_fno_risk = round(settings.DEFAULT_CAPITAL * 0.10, 2)

        if outlook.confidence < 0.80 or outlook.regime == "volatile":
            return FnOPlan(
                underlying="NIFTY" if region == "IN" else "SPY",
                option_side="NONE",
                strategy_type="NO_TRADE",
                expiry_type="WEEKLY",
                lot_size=0,
                net_debit_or_margin=0.0,
                max_loss_amount=0.0,
                max_profit_amount=0.0,
                rationale=f"Skipped F&O trade: confidence ({outlook.confidence}) < 0.80 or regime is {outlook.regime}.",
                expiry_exit_rule="No position opened.",
            )

        if self.demo_mode:
            return FnOPlan(
                underlying="NIFTY" if region == "IN" else "SPY",
                option_side="PUT" if outlook.regime == "bullish" else "CALL",
                strategy_type="BULL_PUT_SPREAD" if outlook.regime == "bullish" else "BEAR_CALL_SPREAD",
                buy_strike=24300.0 if region == "IN" else 585.0,
                sell_strike=24450.0 if region == "IN" else 590.0,
                expiry_type="WEEKLY",
                lot_size=75 if region == "IN" else 100,
                net_debit_or_margin=min(9500.0, max_fno_risk),
                max_loss_amount=min(7500.0, max_fno_risk),
                max_profit_amount=3750.0,
                rationale="Defined-risk spread aligned with high-confidence market regime.",
                expiry_exit_rule="Square off at least 1 trading day before expiry or at 50% max profit.",
            )

        prompt = (
            f"You are {self.name}. {self.role}\n"
            f"Region: {region}\n"
            f"Max Allowed F&O Risk (10% capital cap): {max_fno_risk}\n"
            f"Market Outlook: {outlook.model_dump_json()}\n"
            f"Selected Stock: {stock.model_dump_json()}\n\n"
            "Design ONE strictly defined-risk Call or Put F&O spread (BULL_CALL_SPREAD, BULL_PUT_SPREAD, "
            "BEAR_CALL_SPREAD, BEAR_PUT_SPREAD, or IRON_CONDOR; NEVER naked options or unhedged futures). "
            "Ensure max_loss_amount <= Max Allowed F&O Risk. Use realistic NSE lot sizes for IN (e.g., NIFTY=75)."
        )
        return generate_structured(prompt, FnOPlan)
