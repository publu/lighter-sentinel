#!/usr/bin/env python3
"""
lighter-sentinel: Browse Lighter markets, check positions, funding rates.

Usage:
    python3 lighter_check.py markets
    python3 lighter_check.py position <address>
    python3 lighter_check.py funding
    python3 lighter_check.py stats

No dependencies — uses only Python standard library.
"""
import json
import sys
import urllib.request

BASE = 'https://mainnet.zklighter.elliot.ai/api/v1'


def get(path: str, params: dict | None = None) -> dict:
    url = f'{BASE}/{path}'
    if params:
        qs = '&'.join(f'{k}={v}' for k, v in params.items())
        url += f'?{qs}'
    req = urllib.request.Request(url, headers={'Accept': 'application/json'})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=15).read())
    except urllib.error.HTTPError as e:
        body = json.loads(e.read().decode())
        return body


def fmt_usd(n: float) -> str:
    if abs(n) >= 1e9:
        return f'${n/1e9:.1f}B'
    if abs(n) >= 1e6:
        return f'${n/1e6:.1f}M'
    if abs(n) >= 1e3:
        return f'${n/1e3:.1f}k'
    return f'${n:,.2f}'


def fmt_pnl(n: float) -> str:
    sign = '+' if n >= 0 else ''
    return f'{sign}{fmt_usd(n)}'


def list_markets():
    # exchangeStats has real price/volume data per market
    data = get('exchangeStats')
    stats = data.get('order_book_stats', [])

    if not stats:
        print('No markets found.')
        return

    # Sort by 24h quote volume descending
    stats.sort(key=lambda x: float(x.get('daily_quote_token_volume', 0)), reverse=True)
    top = [s for s in stats if float(s.get('daily_quote_token_volume', 0)) > 0][:25]

    if not top:
        print('No active markets.')
        return

    # Get funding rates and index by symbol
    fr_data = get('funding-rates')
    fr_by_sym = {}
    for r in fr_data.get('funding_rates', []):
        fr_by_sym[r.get('symbol', '')] = float(r.get('rate', 0))

    print('LIGHTER — Top Markets by 24h Volume\n')
    print(f'  {"MARKET":<14} {"PRICE":>12} {"24h VOL":>14} {"24h CHG":>10} {"FUNDING":>10}')
    print(f'  {"─" * 62}')

    for s in top:
        symbol = s.get('symbol', '?')
        price = float(s.get('last_trade_price', 0))
        vol = float(s.get('daily_quote_token_volume', 0))
        change = float(s.get('daily_price_change', 0))
        funding = fr_by_sym.get(symbol, 0)

        print(f'  {symbol:<14} {price:>12,.4f} {fmt_usd(vol):>14} {change:>+9.2f}% {funding*100:>+9.4f}%')
    print()


def check_position(address: str):
    # Lighter requires checksummed (mixed-case) addresses
    # Try as-provided first, then lowercase fallback
    data = get('account', {'by': 'l1_address', 'value': address})

    if data.get('code') == 21100 or 'not found' in data.get('message', ''):
        print(f'No Lighter account found for {address}')
        return

    accounts = data.get('accounts', [])
    if not accounts:
        print(f'No Lighter account found for {address}')
        return

    # Filter out empty sub-accounts
    accounts = [a for a in accounts if float(a.get('collateral', 0)) > 0.001
                or any(float(p.get('position', 0)) != 0 for p in a.get('positions', []))]

    if not accounts:
        print(f'No active Lighter positions for {address}')
        return

    for acct in accounts:
        acct_idx = acct.get('account_index', '?')
        collateral = float(acct.get('collateral', 0))
        available = float(acct.get('available_balance', 0))
        total_value = float(acct.get('total_asset_value', 0))

        positions = acct.get('positions', [])
        active = [p for p in positions if float(p.get('position', 0)) != 0]

        # Sum unrealized PnL
        total_upnl = sum(float(p.get('unrealized_pnl', 0)) for p in positions)
        total_rpnl = sum(float(p.get('realized_pnl', 0)) for p in positions)

        print(f'=== Lighter — Account #{acct_idx} ===\n')
        print(f'  Collateral:      {fmt_usd(collateral)}')
        print(f'  Available:       {fmt_usd(available)}')
        if total_value > 0:
            print(f'  Total Value:     {fmt_usd(total_value)}')
        if total_upnl != 0:
            print(f'  Unrealized PnL:  {fmt_pnl(total_upnl)}')
        if total_rpnl != 0:
            print(f'  Realized PnL:    {fmt_pnl(total_rpnl)}')

        if active:
            print(f'\n  {"MARKET":<12} {"SIDE":<6} {"SIZE":>12} {"ENTRY":>12} {"uPnL":>12} {"LIQ":>12}')
            print(f'  {"─" * 68}')

            for p in active:
                symbol = p.get('symbol', '?')
                size = float(p.get('position', 0))
                sign = p.get('sign', 1)
                if sign == -1:
                    size = -abs(size)
                side = 'LONG' if size > 0 else 'SHORT'
                entry = float(p.get('avg_entry_price', 0))
                upnl = float(p.get('unrealized_pnl', 0))
                liq = p.get('liquidation_price', '—')
                if liq == '0':
                    liq = '—'

                print(f'  {symbol:<12} {side:<6} {abs(size):>12.4f} {entry:>12.4f} {fmt_pnl(upnl):>12} {liq:>12}')
        elif collateral > 0.01:
            print('\n  No open positions.')

        # Show spot assets if any
        assets = acct.get('assets', [])
        non_zero = [a for a in assets if float(a.get('balance', 0)) > 0.001]
        if non_zero:
            print(f'\n  Spot Assets:')
            for a in non_zero:
                sym = a.get('symbol', '?')
                bal = float(a.get('balance', 0))
                print(f'    {sym}: {bal:.4f}')

        print()


def show_funding():
    data = get('funding-rates')
    rates = data.get('funding_rates', [])

    if not rates:
        print('No funding rate data.')
        return

    # Sort by absolute rate
    rates.sort(key=lambda r: abs(float(r.get('rate', 0))), reverse=True)

    print('LIGHTER — Funding Rates (1h)\n')
    print(f'  {"MARKET":<14} {"SOURCE":<10} {"1h RATE":>10} {"ANNUAL":>10}')
    print(f'  {"─" * 46}')

    for r in rates[:30]:
        symbol = r.get('symbol', '?')
        source = r.get('exchange', '—')
        rate = float(r.get('rate', 0))
        annual = rate * 8760
        print(f'  {symbol:<14} {source:<10} {rate*100:>+9.4f}% {annual*100:>+9.1f}%')
    print()


def show_stats():
    data = get('exchangeStats')
    stats = data.get('order_book_stats', [])
    total_markets = data.get('total', 0)

    total_vol = sum(float(s.get('daily_quote_token_volume', 0)) for s in stats)
    total_trades = sum(int(s.get('daily_trades_count', 0)) for s in stats)
    active_markets = len([s for s in stats if float(s.get('daily_quote_token_volume', 0)) > 0])

    print('LIGHTER — Exchange Stats\n')
    print(f'  Total Markets:   {total_markets}')
    print(f'  Active Markets:  {active_markets}')
    print(f'  24h Volume:      {fmt_usd(total_vol)}')
    print(f'  24h Trades:      {total_trades:,}')

    # Top 5 by volume
    stats.sort(key=lambda x: float(x.get('daily_quote_token_volume', 0)), reverse=True)
    top5 = stats[:5]
    if top5:
        print(f'\n  Top by Volume:')
        for s in top5:
            sym = s.get('symbol', '?')
            vol = float(s.get('daily_quote_token_volume', 0))
            if vol > 0:
                print(f'    {sym:<12} {fmt_usd(vol)}')
    print()


def main():
    if len(sys.argv) < 2:
        print('Usage:')
        print('  python3 lighter_check.py markets')
        print('  python3 lighter_check.py position <address>')
        print('  python3 lighter_check.py funding')
        print('  python3 lighter_check.py stats')
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == 'position':
        if len(sys.argv) < 3:
            print('Error: address required')
            sys.exit(1)
        address = sys.argv[2]
        if not address.startswith('0x') or len(address) != 42:
            print('Error: Invalid address')
            sys.exit(1)
        check_position(address)
    elif cmd == 'markets':
        list_markets()
    elif cmd == 'funding':
        show_funding()
    elif cmd == 'stats':
        show_stats()
    else:
        print(f'Unknown command: {cmd}')
        sys.exit(1)


if __name__ == '__main__':
    main()
