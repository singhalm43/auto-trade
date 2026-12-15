from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class MarketOutlook(BaseModel):
    regime: Literal["bullish", "neutral", "bearish", "volatile"]
    index_trend: str
    volatility_level: str
    macro_drivers: List[str]
    favored_styles: List[str]
    confidence: float = Field(ge=0.0, le=1.0)


class SectorRiskReport(BaseModel):
    sector: str
    risk_score: float = Field(ge=1.0, le=10.0, description="1=lowest risk, 10=highest risk")
    key_risks: List[str]
    tailwinds: List[str]
    allocation_stance: Literal["overweight", "neutral", "avoid"]


class SectorRiskList(BaseModel):
    sectors: List[SectorRiskReport]


class StockCandidate(BaseModel):
    ticker: str
    company_name: str
    sector: str
    thesis: str
    fundamental_score: float = Field(ge=1.0, le=10.0)
    momentum_score: float = Field(ge=1.0, le=10.0)
    selected: bool = False


class EntryPlan(BaseModel):
    ticker: str
    current_price: float
    ideal_entry_price: float
    entry_zone_low: float
    entry_zone_high: float
    order_type: Literal["LIMIT", "MARKET", "BUY_STOP"]
    technical_rationale: str


class ExitPlan(BaseModel):
    ticker: str
    stop_loss: float
    trailing_stop_pct: float
    target_1: float
    target_2: float
    risk_reward_ratio: float
    max_holding_days: Optional[int] = None
    exit_triggers: List[str]


class FnOPlan(BaseModel):
    underlying: str
    option_side: Literal["CALL", "PUT", "BOTH", "NONE"]
    strategy_type: Literal["BULL_CALL_SPREAD", "BULL_PUT_SPREAD", "BEAR_CALL_SPREAD", "BEAR_PUT_SPREAD", "IRON_CONDOR", "NO_TRADE"]
    buy_strike: Optional[float] = None
    sell_strike: Optional[float] = None
    expiry_type: Literal["WEEKLY", "MONTHLY"]
    lot_size: int
    net_debit_or_margin: float
    max_loss_amount: float
    max_profit_amount: float
    rationale: str
    expiry_exit_rule: str


class TradeBlueprint(BaseModel):
    market_outlook: MarketOutlook
    sector_risks: List[SectorRiskReport]
    best_stock: StockCandidate
    entry_plan: EntryPlan
    exit_plan: ExitPlan
    fno_plan: Optional[FnOPlan] = None
