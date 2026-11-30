# Halve the Validator Admission Ticket

Working repo for the proposal to cut Solana's Alpenglow VAT from 0.8 to 0.4 SOL per epoch (VAT × 0.5 at every SIMD-0525 slot-time stage).

- Discussion: [solana-improvement-documents #730](https://github.com/solana-foundation/solana-improvement-documents/discussions/730)
- Draft SIMD: [anselsol/solana-improvement-documents](https://github.com/anselsol/solana-improvement-documents/blob/dc259716910425404c4cf1cc10a74c7860f0e991/proposals/XXXX-halve-alpenglow-vat.md)

## Contents

| Path | What it is |
|---|---|
| `proposal/` | Every version of the discussion text, so changes stay traceable |
| `model/vat_long_term_model.py` | Long-term model: pulls live mainnet data and projects VAT break-even, validator counts and burn under the 15% and 30% (SIMD-0550) disinflation schedules |

## Run the model

```
pip install requests
python3 model/vat_long_term_model.py
```

Revenue counts inflation commission only (no block fees, MEV or hardware), and the stake distribution is held constant. Corrections and operator data welcome: open an issue or reply in the discussion.
