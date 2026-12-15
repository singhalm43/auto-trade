from typing import Any, List
from llm_client import generate_structured
from models import MarketOutlook, SectorRiskList, SectorRiskReport
from .base_agent import BaseAgent


class SectorRiskAgent(BaseAgent):
    name = "SectorRiskAgent"
    role = "Evaluates sector-level headwinds, regulatory risk, beta, and allocation stance."

    def run(self, context: dict[str, Any]) -> List[SectorRiskReport]:
        region = context.get("region", "IN")
        outlook: MarketOutlook = context["market_outlook"]
        learning_summary: str = context.get("learning_summary", "")

        if self.demo_mode:
            return [
                SectorRiskReport(
                    sector="Information Technology",
                    risk_score=4.2,
                    key_risks=["US discretionary IT spend slowdown", "FX volatility"],
                    tailwinds=["AI modernization deals", "Strong free-cash-flow margins"],
                    allocation_stance="overweight",
                ),
                SectorRiskReport(
                    sector="Banking & Financials",
                    risk_score=4.8,
                    key_risks=["Net interest margin compression", "Deposit growth competition"],
                    tailwinds=["Healthy credit quality", "Reasonable valuations"],
                    allocation_stance="overweight",
                ),
                SectorRiskReport(
                    sector="Metals & Mining",
                    risk_score=7.6,
                    key_risks=["Global commodity cycle sensitivity", "China demand uncertainty"],
                    tailwinds=["Domestic infrastructure spending"],
                    allocation_stance="avoid",
                ),
            ]

        prompt = (
            f"You are {self.name}. {self.role}\n"
            f"Market Region: {region}\n"
            f"Current Market Outlook: {outlook.model_dump_json()}\n"
            f"Past Performance Feedback:\n{learning_summary}\n\n"
            "Evaluate 4 major equity sectors for this market (e.g., Information Technology, "
            "Banking & Financials, Healthcare/Pharma, Energy/Metals). Learn from past outcomes: "
            "increase risk_score for sectors with recent stop-outs. For each sector, assign a "
            "risk_score (1=lowest risk, 10=highest risk), list key_risks and tailwinds, and "
            "set allocation_stance ('overweight', 'neutral', or 'avoid')."
        )
        result = generate_structured(prompt, SectorRiskList)
        return result.sectors
