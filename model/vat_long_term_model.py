"""
Long-term VAT model for the "Halve the Validator Admission Ticket" discussion
(solana-foundation/solana-improvement-documents discussion #730).

Pulls live mainnet data, then projects 2026-2031 under:
  - the current 15% disinflation taper
  - the 30% taper from SIMD-0550 (passed governance as SGP-0002)

v2 (Nov 30): adds operator infra costs and block fee revenue.

Revenue counted per validator, per year:
  - inflation commission:  stake * yield * COMMISSION
  - block fees (leader):   stake * FEE_YIELD   (leader slots are stake-weighted,
                           so fees per SOL of stake are roughly constant)
  MEV / Jito tips: only the operator's commission on them, folded into FEE_YIELD
  when it's calibrated from a real P&L.

Costs counted per validator, per year:
  - VAT:   VAT * EPOCHS_PER_YEAR
  - infra: INFRA_USD_MONTH * 12 / SOL_USD   (servers, bandwidth; no salary)

Break-even stake = (VAT_year + infra_year) / (COMMISSION * yield + FEE_YIELD)

FEE_YIELD and SOL_USD are inputs: block fees and price both move a lot,
so the script prints a range. Override them with your own numbers.

Run: python3 vat_long_term_model.py   (needs `requests`)
"""
import requests

RPC = "https://api.mainnet-beta.solana.com"
EPOCHS_PER_YEAR = 365.24      # SIMD-0525 nominal, 200ms stage (24h epochs)
FLOOR = 0.015                 # terminal inflation
YEARS = (2026, 2027, 2028, 2029)
COMMISSION = 0.05
VATS = (0.8, 0.4)             # SOL per epoch at 200ms
SOL_USD = 71.0                # Coingecko, Nov 30 2026
INFRA_USD_MONTH = (0, 1200, 2000)  # 0 = v1 view; lean primary + backup (used in the proposal); Tom's actual
# Block fees to the leader, per SOL staked per year. 0.2% ~ 2,300 SOL/day network-wide
# (quiet), 0.4% ~ 4,650/day, 0.8% ~ 9,300/day (Aug 2026 record 7-day avg, The Block).
# 0.33% = calibrated on @svetlight74's P&L in discussion #730 (133k stake, 5%,
# $1,500/month, ~20 SOL/month profit).
FEE_YIELDS = (0.0, 0.002, 0.0033, 0.004, 0.008)


def rpc(method, params=None):
    r = requests.post(RPC, json={"jsonrpc": "2.0", "id": 1,
                                 "method": method, "params": params or []},
                      timeout=60)
    r.raise_for_status()
    return r.json()["result"]


def main():
    va = rpc("getVoteAccounts")
    stakes = sorted(v["activatedStake"] / 1e9
                    for v in va["current"] + va["delinquent"]
                    if v["activatedStake"] > 0)
    n = len(stakes)
    staked = sum(stakes)
    supply = rpc("getSupply")["value"]["total"] / 1e9
    infl0 = rpc("getInflationRate")["total"]
    frac = staked / supply

    print(f"Vote accounts with stake: {n}")
    print(f"Active stake: {staked/1e6:.1f}M SOL of {supply/1e6:.1f}M ({frac:.1%})")
    print(f"Inflation now: {infl0:.2%}   SOL ${SOL_USD}\n")

    for taper in (0.15, 0.30):
        print(f"== taper {int(taper*100)}% ==")
        infl = infl0
        for year in YEARS:
            i = max(infl, FLOOR)
            y = i / frac
            print(f"{year}  inflation {i:.2%}  yield {y:.2%}")
            for fy in FEE_YIELDS:
                for usd in INFRA_USD_MONTH:
                    infra = usd * 12 / SOL_USD
                    rev = COMMISSION * y + fy
                    cells = []
                    for v in VATS:
                        be = (v * EPOCHS_PER_YEAR + infra) / rev
                        cells.append(f"VAT {v}: {be/1e3:,.0f}k ({sum(s < be for s in stakes)} below)")
                    print(f"   fees {fy:.2%}  infra ${usd}/mo | " + " | ".join(cells))
            infl *= 1 - taper
        print()

    print(f"Max Resnick's curve 0.0183*1.002^n at n={n}: "
          f"{0.0183 * 1.002 ** n:.3f} SOL/day")


if __name__ == "__main__":
    main()
