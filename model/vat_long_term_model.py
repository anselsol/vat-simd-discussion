"""
Long-term VAT model for the "Halve the Validator Admission Ticket" discussion
(solana-foundation/solana-improvement-documents discussion #730).

Pulls live mainnet data, then projects 2026-2031 under:
  - the current 15% disinflation taper
  - the 30% taper from SIMD-0550 (passed governance as SGP-0002)

Revenue counted: inflation commission only (block fees, priority fees and MEV
excluded), so break-even figures are a conservative upper bound on the stake
a validator needs from commission alone. Hardware costs are excluded too.

Run: python3 vat_long_term_model.py   (needs `requests`)
"""
import requests

RPC = "https://api.mainnet-beta.solana.com"
EPOCHS_PER_YEAR = 365.24   # SIMD-0525 nominal, 200ms stage (24h epochs)
FLOOR = 0.015              # terminal inflation
YEARS = range(2026, 2032)
COMMISSIONS = (0.05, 0.10)
VATS = (0.8, 0.4)          # SOL per epoch at 200ms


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
    median = stakes[n // 2]

    print(f"Vote accounts with stake: {n}")
    print(f"Active stake: {staked/1e6:.1f}M SOL of {supply/1e6:.1f}M ({frac:.1%})")
    print(f"Inflation now: {infl0:.2%}   median stake: {median:,.0f} SOL\n")

    for taper in (0.15, 0.30):
        print(f"== taper {int(taper*100)}% ==")
        print("year | infl | yield | issuance | "
              + " | ".join(f"BE@5% VAT{v} (n below)" for v in VATS)
              + " | VAT burn/issuance 0.8 -> 0.4 | median: VAT/gross 0.8 -> 0.4")
        infl, sup = infl0, supply
        for year in YEARS:
            i = max(infl, FLOOR)
            y = i / frac
            issuance = sup * i
            cells = []
            for v in VATS:
                be = v * EPOCHS_PER_YEAR / (0.05 * y)
                cells.append(f"{be/1e3:,.0f}k ({sum(s < be for s in stakes)})")
            burn = [v * EPOCHS_PER_YEAR * n / issuance for v in VATS]
            med = [v * EPOCHS_PER_YEAR / (median * y) for v in VATS]
            print(f"{year} | {i:.2%} | {y:.2%} | {issuance/1e6:.1f}M | "
                  + " | ".join(cells)
                  + f" | {burn[0]:.2%} -> {burn[1]:.2%}"
                  + f" | {med[0]:.1%} -> {med[1]:.1%}")
            sup += issuance
            infl *= 1 - taper
        print()

    print(f"Max Resnick's curve 0.0183*1.002^n at n={n}: "
          f"{0.0183 * 1.002 ** n:.3f} SOL/day")


if __name__ == "__main__":
    main()
