# lighter-sentinel

Browse Lighter perpetual markets, check positions, funding rates, and exchange stats. Claude Code skill + standalone CLI.

## Install as Claude Code Skill

```bash
curl -sL https://raw.githubusercontent.com/publu/lighter-sentinel/master/lighter-sentinel.md >> ~/.claude/skills/lighter-sentinel.md
```

Then ask: _"show me lighter markets"_

## Standalone CLI

```bash
# Top markets by 24h volume
python3 lighter_check.py markets

# Check positions
python3 lighter_check.py position 0xYourAddress

# Funding rates
python3 lighter_check.py funding

# Exchange stats
python3 lighter_check.py stats
```

No dependencies — Python standard library only.

## Output

```
LIGHTER — Top Markets by 24h Volume

  MARKET              PRICE        24h VOL    24h CHG    FUNDING
  ──────────────────────────────────────────────────────────────
  BTC          65,520.2000          $1.9B     +3.60%   +0.0096%
  ETH           1,909.3900        $653.4M     +4.65%   +0.0072%
  SOL              82.5060        $130.4M     +7.54%   +0.0088%
```

## Features

- Zero-fee perp DEX
- 157 markets: crypto, forex, commodities, equities
- Funding rates from multiple sources (Lighter, Binance, Bybit, Hyperliquid)
- Position tracking with PnL and liquidation prices

## Data Source

Uses the [Lighter REST API](https://apidocs.lighter.xyz) — no API key required for read-only queries.

## Links

- [Lighter App](https://lighter.xyz)
- [Lighter Docs](https://docs.lighter.xyz)
- [API Docs](https://apidocs.lighter.xyz)

## License

MIT
