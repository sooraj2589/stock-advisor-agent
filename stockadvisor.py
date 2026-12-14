"""Console price alerts and risk-budgeted position sizing for a stock symbol."""

from __future__ import annotations

import argparse
import math
import statistics
import sys
import time
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class MarketSnapshot:
    current_price: float
    previous_close: float
    daily_volatility: float


@dataclass(frozen=True)
class PositionSize:
    shares: int
    estimated_cost: float
    estimated_risk: float
    risk_per_share: float


class MarketDataError(RuntimeError):
    """Raised when the market-data provider returns unusable data."""


def calculate_position_size(
    current_price: float,
    daily_volatility: float,
    investment_budget: float,
    risk_budget: float,
    volatility_multiplier: float = 2.0,
) -> PositionSize:
    """Calculate a maximum share count from user budgets and historical volatility."""
    values = {
        "Current price": current_price,
        "Daily volatility": daily_volatility,
        "Investment budget": investment_budget,
        "Risk budget": risk_budget,
        "Volatility multiplier": volatility_multiplier,
    }
    for label, value in values.items():
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{label} must be a finite number greater than zero.")

    risk_per_share = current_price * daily_volatility * volatility_multiplier
    shares_by_budget = math.floor(investment_budget / current_price)
    shares_by_risk = math.floor(risk_budget / risk_per_share)
    shares = min(shares_by_budget, shares_by_risk)
    return PositionSize(
        shares=shares,
        estimated_cost=shares * current_price,
        estimated_risk=shares * risk_per_share,
        risk_per_share=risk_per_share,
    )


def percent_change(current_price: float, previous_close: float) -> float:
    """Return the percentage move from the previous close."""
    if not math.isfinite(current_price) or current_price <= 0:
        raise ValueError("Current price must be a finite number greater than zero.")
    if not math.isfinite(previous_close) or previous_close <= 0:
        raise ValueError("Previous close must be a finite number greater than zero.")
    return (current_price / previous_close - 1) * 100


def fetch_market_snapshot(symbol: str) -> MarketSnapshot:
    """Fetch the latest quote and completed daily volatility using yfinance."""
    try:
        import yfinance as yf
    except ImportError as error:
        raise MarketDataError(
            "yfinance is required. Install project dependencies with "
            "`python -m pip install -r requirements.txt`."
        ) from error

    ticker = yf.Ticker(symbol)
    quote = ticker.fast_info
    history = ticker.history(period="3mo", interval="1d", auto_adjust=True)
    if history.empty or "Close" not in history:
        raise MarketDataError(f"No daily price history was returned for {symbol}.")

    # Exclude the latest daily candle, which may still be forming during market hours.
    closes = [float(value) for value in history["Close"].dropna().tolist()][:-1]
    returns = [
        later / earlier - 1
        for earlier, later in zip(closes, closes[1:])
        if earlier > 0 and later > 0
    ]
    if len(returns) < 2:
        raise MarketDataError(f"Not enough completed daily prices to estimate {symbol} volatility.")

    try:
        current_price = float(quote["last_price"])
        previous_close = float(quote["previous_close"])
    except (KeyError, TypeError, ValueError) as error:
        raise MarketDataError(f"A usable quote was not returned for {symbol}.") from error

    volatility = statistics.stdev(returns)
    if not math.isfinite(current_price) or current_price <= 0:
        raise MarketDataError(f"An invalid current price was returned for {symbol}.")
    if not math.isfinite(previous_close) or previous_close <= 0:
        raise MarketDataError(f"An invalid previous close was returned for {symbol}.")
    if not math.isfinite(volatility) or volatility <= 0:
        raise MarketDataError(f"Could not estimate a positive volatility for {symbol}.")

    return MarketSnapshot(current_price, previous_close, volatility)


def positive_float(value: str) -> float:
    """Parse a positive finite number for command-line options."""
    try:
        number = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a number") from error
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Watch a stock for price drops and calculate a risk-budgeted share limit. "
            "This tool does not place trades or provide a buy signal."
        )
    )
    parser.add_argument("--symbol", default="NVDA", help="ticker symbol (default: NVDA)")
    parser.add_argument(
        "--drop-percent",
        type=positive_float,
        default=3.0,
        help="alert when price is down by this percent from the previous close (default: 3)",
    )
    parser.add_argument(
        "--investment-budget",
        type=positive_float,
        required=True,
        help="maximum amount of money you choose to allocate, in dollars",
    )
    parser.add_argument(
        "--risk-budget",
        type=positive_float,
        required=True,
        help="maximum estimated loss you choose to tolerate, in dollars",
    )
    parser.add_argument(
        "--volatility-multiplier",
        type=positive_float,
        default=2.0,
        help="daily-volatility multiple used as a risk-distance estimate (default: 2)",
    )
    parser.add_argument(
        "--interval-seconds",
        type=int,
        default=300,
        help="seconds between checks; minimum 60 (default: 300)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="check once instead of continuing to monitor",
    )
    return parser


def display_snapshot(
    symbol: str,
    snapshot: MarketSnapshot,
    change: float,
    drop_percent: float,
    investment_budget: float,
    risk_budget: float,
    volatility_multiplier: float,
    alert: bool,
) -> None:
    sizing = calculate_position_size(
        snapshot.current_price,
        snapshot.daily_volatility,
        investment_budget,
        risk_budget,
        volatility_multiplier,
    )
    label = "PRICE DROP ALERT" if alert else "Price update"
    print(
        f"{label} | {symbol} ${snapshot.current_price:,.2f} "
        f"({change:+.2f}% vs. previous close; alert threshold: -{drop_percent:.2f}%)"
    )
    print(
        f"  Risk-limited reference size: {sizing.shares} share(s); "
        f"estimated cost ${sizing.estimated_cost:,.2f}, "
        f"estimated risk ${sizing.estimated_risk:,.2f}."
    )
    print(
        f"  Sizing uses {snapshot.daily_volatility * 100:.2f}% historical daily volatility "
        f"and a {volatility_multiplier:g}x risk distance. This is not a buy recommendation."
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.interval_seconds < 60:
        parser.error("--interval-seconds must be at least 60 to avoid excessive quote requests.")

    symbol = args.symbol.strip().upper()
    if not symbol:
        parser.error("--symbol cannot be empty.")

    alert_active = False
    try:
        while True:
            snapshot = fetch_market_snapshot(symbol)
            change = percent_change(snapshot.current_price, snapshot.previous_close)
            alert = change <= -args.drop_percent
            display_snapshot(
                symbol,
                snapshot,
                change,
                args.drop_percent,
                args.investment_budget,
                args.risk_budget,
                args.volatility_multiplier,
                alert and not alert_active,
            )
            alert_active = alert
            if args.once:
                return 0
            time.sleep(args.interval_seconds)
    except KeyboardInterrupt:
        print("\nMonitoring stopped.", file=sys.stderr)
        return 0
    except MarketDataError as error:
        print(f"Market data error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())