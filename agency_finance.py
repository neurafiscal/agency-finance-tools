"""Small, dependency-free finance tools for agencies and consultancies.

Two questions come up again and again in owner-led agencies:

1. Did that job actually make money, and what fee would we need next time?
2. How much cash is really free over the next 13 weeks?

This module answers both from figures you already have. Every output
traces back to an input. Nothing is estimated behind your back.

Examples in the README use illustrative figures, never client data.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


# ---------------------------------------------------------------- margin

@dataclass
class MarginBridge:
    fee: float
    planned_cost: float
    extra_costs: dict
    actual_cost: float
    planned_margin: float
    actual_margin: float
    planned_margin_pct: float
    actual_margin_pct: float
    margin_lost: float
    largest_leak: str | None
    fee_needed_for_planned_margin_pct: float
    fee_needed_for_target_margin_pct: float | None


def margin_bridge(fee, planned_cost, extra_costs=None, target_margin_pct=None):
    """Bridge an agreed fee to the margin you actually kept.

    fee: what the client agreed to pay.
    planned_cost: what delivery was supposed to cost.
    extra_costs: dict of unplanned cost by cause, for example
        {"extra revision rounds": 4200, "contractor cover": 900}
    target_margin_pct: optional, 0-95. Returns the fee that would have
        held that margin on the real cost.

    >>> b = margin_bridge(20000, 12000, {"extra revision rounds": 4200})
    >>> b.planned_margin, b.actual_margin
    (8000.0, 3800.0)
    """
    extra_costs = dict(extra_costs or {})
    if fee <= 0:
        raise ValueError("fee must be greater than zero")
    if planned_cost < 0 or any(v < 0 for v in extra_costs.values()):
        raise ValueError("costs cannot be negative")
    if target_margin_pct is not None and not 0 <= target_margin_pct < 95:
        raise ValueError("target_margin_pct must be between 0 and 95")

    actual_cost = planned_cost + sum(extra_costs.values())
    planned_margin = fee - planned_cost
    actual_margin = fee - actual_cost
    planned_pct = planned_margin / fee * 100

    def fee_for(pct):
        return round(actual_cost / (1 - pct / 100), 2) if pct < 100 else None

    return MarginBridge(
        fee=float(fee),
        planned_cost=float(planned_cost),
        extra_costs={k: float(v) for k, v in extra_costs.items()},
        actual_cost=float(actual_cost),
        planned_margin=float(planned_margin),
        actual_margin=float(actual_margin),
        planned_margin_pct=round(planned_pct, 2),
        actual_margin_pct=round(actual_margin / fee * 100, 2),
        margin_lost=float(planned_margin - actual_margin),
        largest_leak=max(extra_costs, key=extra_costs.get) if extra_costs else None,
        fee_needed_for_planned_margin_pct=fee_for(planned_pct),
        fee_needed_for_target_margin_pct=(
            fee_for(target_margin_pct) if target_margin_pct is not None else None
        ),
    )


def revision_cost(rounds, hours_per_round, blended_hourly_cost):
    """Cost of revision rounds nobody priced into the fee."""
    if min(rounds, hours_per_round, blended_hourly_cost) < 0:
        raise ValueError("inputs cannot be negative")
    return rounds * hours_per_round * blended_hourly_cost


# ------------------------------------------------------------------ cash

@dataclass
class CashWeek:
    week: int
    receipts: float
    payments: float
    net: float
    closing_cash: float
    downside_closing_cash: float


@dataclass
class CashForecast:
    opening_cash: float
    weeks: list
    lowest_cash: float
    lowest_week: int
    downside_lowest_cash: float
    downside_lowest_week: int
    weeks_below_floor: list
    downside_weeks_below_floor: list


def cash_forecast(opening_cash, receipts, payments, floor=0.0,
                  downside_receipt_haircut_pct=20.0):
    """A 13-week cash forecast with a downside case.

    receipts and payments are weekly lists, same length, usually 13.
    The downside case collects less than planned, because clients pay
    late far more often than they pay early. Payments stay as planned,
    because payroll does not wait.

    >>> f = cash_forecast(10000, [5000] * 13, [6000] * 13)
    >>> f.lowest_cash, f.lowest_week
    (-3000.0, 13)
    """
    if len(receipts) != len(payments):
        raise ValueError("receipts and payments must cover the same weeks")
    if not receipts:
        raise ValueError("give me at least one week")
    if not 0 <= downside_receipt_haircut_pct <= 100:
        raise ValueError("haircut must be between 0 and 100")

    cash = downside = float(opening_cash)
    weeks = []
    for i, (r, p) in enumerate(zip(receipts, payments), start=1):
        cash += r - p
        downside += r * (1 - downside_receipt_haircut_pct / 100) - p
        weeks.append(CashWeek(i, float(r), float(p), float(r - p),
                              round(cash, 2), round(downside, 2)))

    lowest = min(weeks, key=lambda w: w.closing_cash)
    d_lowest = min(weeks, key=lambda w: w.downside_closing_cash)
    return CashForecast(
        opening_cash=float(opening_cash),
        weeks=weeks,
        lowest_cash=lowest.closing_cash,
        lowest_week=lowest.week,
        downside_lowest_cash=d_lowest.downside_closing_cash,
        downside_lowest_week=d_lowest.week,
        weeks_below_floor=[w.week for w in weeks if w.closing_cash < floor],
        downside_weeks_below_floor=[
            w.week for w in weeks if w.downside_closing_cash < floor
        ],
    )


def read_cash_csv(path):
    """Read week,receipts,payments rows from a CSV file."""
    receipts, payments = [], []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            receipts.append(float(row["receipts"] or 0))
            payments.append(float(row["payments"] or 0))
    return receipts, payments


# ------------------------------------------------------------------- cli

def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="agency-finance",
        description="Job margin bridges and 13-week cash forecasts for agencies.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    m = sub.add_parser("margin", help="bridge a fee to the margin you kept")
    m.add_argument("--fee", type=float, required=True)
    m.add_argument("--planned-cost", type=float, required=True)
    m.add_argument("--extra", action="append", default=[],
                   metavar="LABEL=AMOUNT",
                   help='unplanned cost, repeatable, e.g. --extra "revisions=4200"')
    m.add_argument("--target-margin-pct", type=float)

    c = sub.add_parser("cash", help="13-week cash forecast from a CSV")
    c.add_argument("csv", type=Path, help="CSV with week,receipts,payments")
    c.add_argument("--opening-cash", type=float, required=True)
    c.add_argument("--floor", type=float, default=0.0)
    c.add_argument("--downside-haircut-pct", type=float, default=20.0)

    args = parser.parse_args(argv)
    if args.command == "margin":
        extra = {}
        for item in args.extra:
            label, _, amount = item.partition("=")
            if not label or not amount:
                parser.error(f'--extra needs LABEL=AMOUNT, got {item!r}')
            extra[label.strip()] = float(amount)
        result = margin_bridge(args.fee, args.planned_cost, extra,
                               args.target_margin_pct)
    else:
        receipts, payments = read_cash_csv(args.csv)
        result = cash_forecast(args.opening_cash, receipts, payments,
                               args.floor, args.downside_haircut_pct)
    json.dump(asdict(result), sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
