from typing import Any
from models import EntryPlan, ExitPlan
from .base_agent import BaseAgent


class ExitStrategyAgent(BaseAgent):
    name = "ExitStrategyAgent"
    role = "Defines stop-loss, trailing stop, take-profit targets, and exit triggers."

    def run(self, context: dict[str, Any]) -> ExitPlan:
        entry: EntryPlan = context["entry_plan"]
        entry_px = entry.ideal_entry_price

        stop_loss = round(entry_px * 0.95, 2)
        target_1 = round(entry_px * 1.075, 2)
        target_2 = round(entry_px * 1.125, 2)
        risk = entry_px - stop_loss
        reward = target_2 - entry_px
        rr_ratio = round(reward / risk, 2) if risk > 0 else 0.0

        return ExitPlan(
            ticker=entry.ticker,
            stop_loss=stop_loss,
            trailing_stop_pct=4.0,
            target_1=target_1,
            target_2=target_2,
            risk_reward_ratio=rr_ratio,
            max_holding_days=30,
            exit_triggers=[
                f"Hard stop-loss if daily close < {stop_loss}",
                f"Book 50% profit at Target 1 ({target_1}) and move stop to breakeven ({entry_px})",
                f"Trail remaining 50% with 4.0% trailing stop toward Target 2 ({target_2})",
                "Immediate exit if sector risk score rises above 7.5",
            ],
        )
