# auto-trade

A modular 5-agent trading research pipeline powered by the Gemini API (`google-genai`) and `yfinance` to study the market, score sector risk, pick the strongest stock, find the optimal entry price, and define a disciplined exit plan.

## Agents

1. **MarketStudyAgent** (`agents/market_study_agent.py`): Fetches live index & VIX data (`yfinance`) and uses Gemini structured output to classify market regime, trend, and macro drivers.
2. **SectorRiskAgent** (`agents/sector_risk_agent.py`): Uses Gemini to score sector-level headwinds, tailwinds, and allocation stance.
3. **StockPickerAgent** (`agents/stock_picker_agent.py`): Pulls live watchlist snapshots and uses Gemini to pick the highest-conviction stock in overweight sectors.
4. **EntryPriceAgent** (`agents/entry_price_agent.py`): Calculates the ideal entry price, limit zone, and order type from 20-day EMA support.
5. **ExitStrategyAgent** (`agents/exit_strategy_agent.py`): Sets stop-loss, trailing stop, take-profit targets, and exit rules.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Add your GEMINI_API_KEY in .env
```

Run in offline demo mode (no API key required):
```bash
python orchestrator.py --region IN --demo
```

Run live with Gemini API + `yfinance`:
```bash
python orchestrator.py --region IN
```

> **Disclaimer:** This project is for research and educational purposes only and does not constitute financial advice or automated order execution.
