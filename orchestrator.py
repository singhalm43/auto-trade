import argparse
import json
from config import settings
from learning_engine import evaluate_and_summarize, record_trade
from models import TradeBlueprint
from paper_broker import execute_paper_order, sync_paper_positions, execute_fno_paper_order
from agents import (
    MarketStudyAgent,
    SectorRiskAgent,
    StockPickerAgent,
    EntryPriceAgent,
    ExitStrategyAgent,
    FnOStrategyAgent,
)


def run_pipeline(region: str, demo_mode: bool = False) -> dict:
    learning_summary = evaluate_and_summarize(demo_mode=demo_mode)
    sync_paper_positions(demo_mode=demo_mode)
    context = {"region": region, "learning_summary": learning_summary}

    market_agent = MarketStudyAgent(demo_mode=demo_mode)
    context["market_outlook"] = market_agent.run(context)

    sector_agent = SectorRiskAgent(demo_mode=demo_mode)
    context["sector_risks"] = sector_agent.run(context)

    stock_agent = StockPickerAgent(demo_mode=demo_mode)
    context["best_stock"] = stock_agent.run(context)

    entry_agent = EntryPriceAgent(demo_mode=demo_mode)
    context["entry_plan"] = entry_agent.run(context)

    exit_agent = ExitStrategyAgent(demo_mode=demo_mode)
    context["exit_plan"] = exit_agent.run(context)

    context["fno_plan"] = FnOStrategyAgent(demo_mode=demo_mode).run(context)

    blueprint = TradeBlueprint(
        market_outlook=context["market_outlook"],
        sector_risks=context["sector_risks"],
        best_stock=context["best_stock"],
        entry_plan=context["entry_plan"],
        exit_plan=context["exit_plan"],
        fno_plan=context["fno_plan"],
    )
    result = blueprint.model_dump()
    if not demo_mode:
        record_trade(blueprint)
        result["paper_execution"] = execute_paper_order(blueprint)
        result["fno_paper_execution"] = execute_fno_paper_order(blueprint)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Auto-Trade 5-Agent Pipeline")
    parser.add_argument("--region", default=settings.MARKET_REGION, choices=["IN", "US"])
    parser.add_argument("--demo", action="store_true", help="Run with offline sample data")
    args = parser.parse_args()

    output = run_pipeline(region=args.region, demo_mode=args.demo)
    print(json.dumps(output, indent=2))
