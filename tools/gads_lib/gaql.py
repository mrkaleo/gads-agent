"""Consulta GAQL livre — a ferramenta de análise universal."""
import json

from gads_lib.client import run_query, rows_to_dicts
from gads_lib.common import humanize_micros, parse_customer_id, print_table


def cmd_query(args):
    cid = parse_customer_id(args.customer_id)
    dicts = rows_to_dicts(run_query(cid, args.gaql))
    if not args.raw_micros:
        dicts = humanize_micros(dicts)
    if args.json:
        print(json.dumps(dicts, ensure_ascii=False, indent=2))
    else:
        print_table(dicts)


def register(sub):
    p = sub.add_parser("query", help="executa uma consulta GAQL livre")
    p.add_argument("--customer-id", required=True)
    p.add_argument("gaql", help="consulta GAQL entre aspas")
    p.add_argument("--json", action="store_true", help="saída em JSON")
    p.add_argument("--raw-micros", action="store_true", help="não converter colunas *_micros")
    p.set_defaults(func=cmd_query)
