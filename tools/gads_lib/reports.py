"""Relatórios prontos sobre a conta."""
import json

from gads_lib.client import run_query, rows_to_dicts
from gads_lib.common import humanize_micros, parse_customer_id, print_table
from gads_lib.queries import REPORTS, build_report_query


def cmd_report(args):
    cid = parse_customer_id(args.customer_id)
    query = build_report_query(args.report, days=args.days, campaign_id=args.campaign_id)
    dicts = humanize_micros(rows_to_dicts(run_query(cid, query)))
    if args.json:
        print(json.dumps(dicts, ensure_ascii=False, indent=2))
    else:
        print_table(dicts)


def register(sub):
    p = sub.add_parser("report", help="relatórios prontos")
    p.add_argument("report", choices=sorted(REPORTS), help="qual relatório")
    p.add_argument("--customer-id", required=True)
    p.add_argument("--days", type=int, default=30, choices=[7, 14, 30])
    p.add_argument("--campaign-id", help="filtrar por campanha")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_report)
