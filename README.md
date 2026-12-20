# agency-finance-tools

Small, dependency-free Python tools for the two money questions owner-led
agencies and consultancies ask most:

1. **Did that job actually make money?** And what fee would we need next time?
2. **How much cash is really free** over the next 13 weeks, including a
   downside case where clients pay late?

Built and maintained by [Neura Fiscal](https://github.com/neurafiscal), a
financial intelligence and advisory practice founded by M Zeeshan Aqeel, CA.
These are the same calculations we use in margin reviews and cash
forecasting work, kept deliberately plain so every output traces back to an
input you gave it. No dependencies, no accounts, no data leaves your machine.

All figures in the examples are illustrative. Never client data.

## Why this exists

Most agencies know their revenue. Far fewer can say, for one finished job,
what the fee was, what delivery was supposed to cost, what the extra
revision rounds really added, and what they should charge next time to hold
the margin. The same goes for cash. The bank balance today tells you almost
nothing about week nine, when payroll lands before a big client pays.

Accounting software reports the past. These two tools answer the decision
in front of you.

## Install

Python 3.9 or newer. Nothing to install.

```bash
git clone https://github.com/neurafiscal/agency-finance-tools.git
cd agency-finance-tools
python3 -m unittest -q
```

## 1. Job margin bridge

A job agreed at 20,000. Delivery was supposed to cost 12,000, so an 8,000
margin. Two extra revision rounds nobody priced added 4,200.

```bash
python3 agency_finance.py margin \
  --fee 20000 --planned-cost 12000 \
  --extra "extra revision rounds=4200"
```

```json
{
  "planned_margin": 8000.0,
  "actual_margin": 3800.0,
  "planned_margin_pct": 40.0,
  "actual_margin_pct": 19.0,
  "margin_lost": 4200.0,
  "largest_leak": "extra revision rounds",
  "fee_needed_for_planned_margin_pct": 27000.0
}
```

Two rounds ate over half the margin. To hold the original 40 percent on the
real cost, the fee needed to be 27,000, or the rounds needed pricing before
the work started. Add as many `--extra` causes as you like, contractor
cover, rush fees, rework, and use `--target-margin-pct` to price against
your own margin target instead.

In Python:

```python
from agency_finance import margin_bridge, revision_cost

extra = revision_cost(rounds=2, hours_per_round=15, blended_hourly_cost=140)
bridge = margin_bridge(20000, 12000, {"extra revision rounds": extra})
print(bridge.actual_margin, bridge.fee_needed_for_planned_margin_pct)
```

## 2. Thirteen-week cash forecast

Put your real weekly receipts and payments in a CSV with
`week,receipts,payments`. An illustrative one is included.

```bash
python3 agency_finance.py cash example_cash.csv \
  --opening-cash 35000 --floor 10000
```

You get every week's closing cash, the lowest week, and the weeks that fall
below your floor. You also get a downside case that collects 20 percent less
than planned while payments stay put, because clients pay late far more
often than they pay early, and payroll does not wait.

Know your cash floor before you hire, sign a lease or take on a bigger
retainer. Not after.

## What this is not

It is not accounting software, tax advice, audit or assurance, and it does
not check your inputs against your books. Garbage in, precise-looking
garbage out. Use figures from reviewed records, and if a number cannot be
traced to a record, fix that first.

## Roadmap

- Payout and settlement reconciliation: trace one deposit back to sales,
  fees, refunds and reserves
- Retainer overservicing check: hours sold against hours delivered
- Close checklist generator with owner and due dates
- CSV imports shaped like common accounting exports

Issues and pull requests are welcome, especially real agency cases where
the numbers surprised you. Please anonymise anything you share.

## Licence

MIT. Use it in your agency, your practice or your own tools.

## About Neura Fiscal

Finance connected. We help owner-led agencies, consultancies and growing
SMEs see which work makes money, what cash is really free, and what the
monthly numbers mean before the decision, not after it.

- GitHub: https://github.com/neurafiscal
- LinkedIn: https://www.linkedin.com/in/m-zeeshan-aqeel
