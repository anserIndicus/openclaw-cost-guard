#!/usr/bin/env python3
import argparse
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

TOKEN_KEYS = ["input", "output", "cache_read", "cache_write"]
CURRENCY_SYMBOL = {
    "USD": "$",
    "CNY": "CNY ",
    "JPY": "JPY ",
    "KRW": "KRW ",
    "EUR": "EUR ",
    "GBP": "GBP ",
}


def d(x):
    return Decimal(str(x))


def load_json(s):
    p = Path(s)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return json.loads(s)


def normalize_tokens(obj):
    out = {k: Decimal("0") for k in TOKEN_KEYS}
    for k in TOKEN_KEYS:
        if k in obj and obj[k] is not None:
            out[k] = d(obj[k])
    return out


def normalize_rates(obj):
    out = {k: Decimal("0") for k in TOKEN_KEYS}
    aliases = {
        "cacheRead": "cache_read",
        "cacheWrite": "cache_write",
    }
    remapped = {}
    for k, v in obj.items():
        remapped[aliases.get(k, k)] = v
    for k in TOKEN_KEYS:
        if k in remapped and remapped[k] is not None:
            out[k] = d(remapped[k])
    return out


def money(tokens, rates_per_million):
    total = Decimal("0")
    breakdown = {}
    for k in TOKEN_KEYS:
        amt = (tokens[k] / Decimal("1000000")) * rates_per_million[k]
        breakdown[k] = amt
        total += amt
    return total, breakdown


def format_money(amount, currency):
    q = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{CURRENCY_SYMBOL.get(currency, currency + ' ')}{q}"


def quant_int(x):
    return int(x.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def apply_fx(amount, fx_rate):
    if fx_rate is None:
        return None
    return amount * d(fx_rate)


def scale_attribution(items, measured_total):
    declared_total = sum(item["tokens_total"] for item in items)
    if declared_total <= 0 or declared_total <= measured_total:
        return items, False
    factor = measured_total / declared_total
    scaled = []
    for item in items:
        item = dict(item)
        for key in TOKEN_KEYS:
            item["tokens"][key] = item["tokens"][key] * factor
        item["tokens_total"] = sum(item["tokens"][k] for k in TOKEN_KEYS)
        scaled.append(item)
    return scaled, True


def parse_attribution(obj, rates, measured_saved_total):
    entries = obj.get("items", []) if isinstance(obj, dict) else []
    parsed = []
    for raw in entries:
        label = raw.get("label") or raw.get("category") or "unlabeled"
        kind = raw.get("kind", "estimated")
        notes = raw.get("notes", "")
        tokens = normalize_tokens(raw.get("tokens", {}))
        if all(tokens[k] == 0 for k in TOKEN_KEYS):
            total_tokens = raw.get("tokens_total")
            if total_tokens is not None:
                tokens["input"] = d(total_tokens)
        tokens_total = sum(tokens[k] for k in TOKEN_KEYS)
        cost_total, _ = money(tokens, rates)
        parsed.append({
            "label": label,
            "kind": kind,
            "notes": notes,
            "tokens": tokens,
            "tokens_total": tokens_total,
            "cost": cost_total,
        })

    parsed, scaled = scale_attribution(parsed, measured_saved_total)
    if scaled:
        for item in parsed:
            if item["kind"] == "exact":
                item["kind"] = "estimated"
            item["notes"] = (item["notes"] + "; scaled to measured total").strip("; ")
            item["cost"], _ = money(item["tokens"], rates)

    parsed.sort(key=lambda x: (x["tokens_total"], x["cost"]), reverse=True)
    total_attr_tokens = sum(item["tokens_total"] for item in parsed)
    unattributed_tokens = measured_saved_total - total_attr_tokens
    if unattributed_tokens < 0:
        unattributed_tokens = Decimal("0")

    result_items = []
    for item in parsed:
        result_items.append({
            "label": item["label"],
            "kind": item["kind"],
            "tokens": {k: quant_int(v) for k, v in item["tokens"].items()},
            "tokens_total": quant_int(item["tokens_total"]),
            "cost": str(item["cost"].quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)),
            "cost_display": format_money(item["cost"], "USD"),
            "notes": item["notes"],
        })

    return {
        "items": result_items,
        "unattributed_tokens": quant_int(unattributed_tokens),
        "scaled_to_measured_total": scaled,
    }


def main():
    ap = argparse.ArgumentParser(description="Compute before/after token, cost, and attribution savings.")
    ap.add_argument("--before", required=True, help="JSON string or file with input/output/cache_read/cache_write")
    ap.add_argument("--after", required=True, help="JSON string or file with input/output/cache_read/cache_write")
    ap.add_argument("--rates", required=True, help="JSON string or file with rates per 1M tokens")
    ap.add_argument("--currency", default="USD")
    ap.add_argument("--fx-rate", default=None, help="Optional multiply-from-usd rate for localized estimate")
    ap.add_argument("--localized-currency", default=None)
    ap.add_argument("--attribution", default=None, help="Optional JSON string or file with attribution items")
    args = ap.parse_args()

    before = normalize_tokens(load_json(args.before))
    after = normalize_tokens(load_json(args.after))
    rates = normalize_rates(load_json(args.rates))

    delta = {k: before[k] - after[k] for k in TOKEN_KEYS}
    for k in TOKEN_KEYS:
        if delta[k] < 0:
            delta[k] = Decimal("0")

    before_money, _ = money(before, rates)
    after_money, _ = money(after, rates)
    saved_money, breakdown = money(delta, rates)
    saved_tokens_total = sum(delta.values())

    result = {
        "currency": args.currency.upper(),
        "before_tokens": {k: quant_int(v) for k, v in before.items()},
        "after_tokens": {k: quant_int(v) for k, v in after.items()},
        "saved_tokens": {k: quant_int(v) for k, v in delta.items()},
        "saved_tokens_total": quant_int(saved_tokens_total),
        "before_cost": str(before_money.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)),
        "after_cost": str(after_money.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)),
        "saved_cost": str(saved_money.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)),
        "saved_cost_display": format_money(saved_money, args.currency.upper()),
        "saved_cost_breakdown": {k: str(v.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)) for k, v in breakdown.items()},
    }

    if args.localized_currency and args.fx_rate:
        localized = apply_fx(saved_money, args.fx_rate)
        result["localized_currency"] = args.localized_currency.upper()
        result["localized_saved_cost"] = str(localized.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
        result["localized_saved_cost_display"] = format_money(localized, args.localized_currency.upper())

    if args.attribution:
        attribution = parse_attribution(load_json(args.attribution), rates, saved_tokens_total)
        result["attribution"] = attribution

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
