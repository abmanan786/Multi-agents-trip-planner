# TripMind AI evaluation report

- Data: **measured results**
- Mode: **mock**
- Model: none (rule-based)
- Generated: 2026-12-25 16:31 UTC
- Trip requests: 12

> All numbers were measured in this run; nothing is estimated or typed by hand.
>
> Travel data is sample data, so the results describe the system, not real travel prices.
>
> MOCK MODE: no AI model was used. This run shows only the effect of the budget optimisation loop. It is NOT the single-AI-prompt comparison; run live mode for that.

| Metric | Multi-agent workflow | Single-pass rules (no AI) |
|---|---|---|
| Plans produced | 12 | 12 |
| Budget success rate (all trips) | 92% | 58% |
| Budget success rate (possible budgets only) | 100% | 64% |
| Itinerary completeness | 100% | 100% |
| Interest matching | 97% | 98% |
| Valid hotel, transport and place IDs | 100% | 100% |
| Travel time consistency | 100% | 100% |
| Average generation time (seconds) | 0.002 | 0.001 |
| Plans that used fallback rules | 0 | 0 |

## Results per trip

| Trip | Budget possible | Multi-agent cost (PKR) | Within budget | Single-pass rules (no AI) cost (PKR) | Within budget |
|---|---|---|---|---|---|
| Low-budget trip | Yes | 22,155 | Yes | 22,155 | Yes |
| Medium-budget trip | Yes | 74,970 | Yes | 95,970 | No |
| High-budget trip | Yes | 351,960 | Yes | 351,960 | Yes |
| Family trip | Yes | 49,035 | Yes | 67,935 | No |
| Adventure trip | Yes | 88,095 | Yes | 88,095 | Yes |
| Nature trip | Yes | 66,990 | Yes | 66,990 | Yes |
| Shortest supported trip | Yes | 12,915 | Yes | 12,915 | Yes |
| Longest supported trip | Yes | 153,825 | Yes | 153,825 | Yes |
| Largest supported group | Yes | 245,175 | Yes | 245,175 | Yes |
| Tight but possible budget | Yes | 65,100 | Yes | 246,330 | No |
| Long-distance trip | Yes | 206,535 | Yes | 423,885 | No |
| Impossible budget (honest failure expected) | No | 81,165 | No | 195,720 | No |
