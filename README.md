# Stock Advisor

Stock Advisor is a command-line Python tool that monitors a stock's latest
price, alerts when it drops below a configurable percentage from the previous
close, and estimates a risk-budgeted position size.

The tool does not place trades or provide buy or sell recommendations.

## Features

- Fetches live quote and recent daily price data with `yfinance`
- Displays the current price and percentage change from the previous close
- Alerts when the price drops by a configured percentage
- Calculates historical daily volatility from completed daily candles
- Limits position size using both investment and risk budgets
- Supports one-time checks or continuous monitoring

## Requirements

- Python 3.10 or newer
- Internet access for market data
- The package listed in `requirements.txt`

## Installation

From the project directory:

```bash
python3 -m venv stockadvisor-venv
source stockadvisor-venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows, activate the environment with:

```powershell
stockadvisor-venv\Scripts\Activate.ps1
```

## Quick Start

Check a stock once:

```bash
python stockadvisor.py \
  --symbol NVDA \
  --investment-budget 1000 \
  --risk-budget 25 \
  --drop-percent 3 \
  --once
```

Continuously monitor a stock:

```bash
python stockadvisor.py \
  --symbol NVDA \
  --investment-budget 1000 \
  --risk-budget 25 \
  --drop-percent 3 \
  --interval-seconds 300
```

Press `Ctrl+C` to stop continuous monitoring.

## Command-Line Options

| Option | Description | Default |
|---|---|---|
| `--symbol` | Ticker symbol | `NVDA` |
| `--drop-percent` | Alert threshold from the previous close | `3` |
| `--investment-budget` | Maximum amount to allocate in dollars | Required |
| `--risk-budget` | Maximum estimated risk in dollars | Required |
| `--volatility-multiplier` | Multiplier applied to daily volatility | `2` |
| `--interval-seconds` | Seconds between checks; minimum 60 | `300` |
| `--once` | Perform one check and exit | Disabled |

For example:

```bash
python stockadvisor.py --help
```

## Position Sizing

The tool calculates the estimated risk distance per share as:

```text
current price × daily volatility × volatility multiplier
```

The share count is the smaller of:

- The number affordable within the investment budget
- The number supported within the risk budget

The output includes the estimated share count, purchase cost, risk, and risk
per share. This estimate is not an automatically safe or recommended position.

## Example Output

```text
PRICE DROP ALERT | NVDA $118.50 (-3.50% vs. previous close; alert threshold: -3.00%)
  Risk-limited reference size: 10 share(s); estimated cost $1,185.00,
  estimated risk $40.00.
  Sizing uses 2.00% historical daily volatility and a 2x risk distance.
  This is not a buy recommendation.
```

## Testing

Run the unit tests from the project directory:

```bash
python -m unittest discover -s tests -v
```

## Disclaimer

Market data can be delayed or unavailable, and historical volatility is not a
prediction of future risk or returns. The calculations do not account for taxes,
commissions, slippage, gaps, or individual circumstances.

Use this tool at your own risk.