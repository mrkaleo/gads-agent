"""Helpers puros compartilhados pelo CLI gads."""


def parse_customer_id(raw):
    digits = str(raw).replace("-", "").replace(" ", "").strip()
    if not digits.isdigit() or len(digits) != 10:
        raise ValueError(
            f"customer-id inválido: {raw!r} (esperado 10 dígitos, ex: 1234567890 ou 123-456-7890)"
        )
    return digits


def to_micros(value):
    return int(round(float(value) * 1_000_000))


def from_micros(value):
    return int(value) / 1_000_000


def flatten(d, prefix=""):
    out = {}
    for k, v in d.items():
        key = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            out.update(flatten(v, key))
        else:
            out[key] = v
    return out


_MICROS_FIELDS_NO_SUFFIX = {"average_cpc", "cost_per_conversion", "average_cpm"}


def humanize_micros(dicts):
    out = []
    for d in dicts:
        nd = {}
        for k, v in d.items():
            if k.endswith("_micros"):
                try:
                    nd[k[: -len("_micros")]] = round(int(v) / 1_000_000, 2)
                except (TypeError, ValueError):
                    nd[k] = v
            elif k.rsplit(".", 1)[-1] in _MICROS_FIELDS_NO_SUFFIX:
                try:
                    nd[k] = round(int(v) / 1_000_000, 2)
                except (TypeError, ValueError):
                    nd[k] = v
            else:
                nd[k] = v
        out.append(nd)
    return out


def print_table(dicts):
    if not dicts:
        print("(0 linhas)")
        return
    cols = []
    for d in dicts:
        for k in d:
            if k not in cols:
                cols.append(k)
    widths = {
        c: max(len(c), *(len(str(d.get(c, ""))) for d in dicts)) for c in cols
    }
    print(" | ".join(c.ljust(widths[c]) for c in cols))
    print("-+-".join("-" * widths[c] for c in cols))
    for d in dicts:
        print(" | ".join(str(d.get(c, "")).ljust(widths[c]) for c in cols))
    print(f"({len(dicts)} linhas)")
