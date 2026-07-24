#!/usr/bin/env python3
"""gads — CLI de operação do Google Ads para o agente gestor de tráfego."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _register_all(sub):
    from gads_lib import accounts, adgroups, ads, campaigns, gaql, keywords, negate, reports

    accounts.register(sub)
    gaql.register(sub)
    reports.register(sub)
    negate.register(sub)
    campaigns.register(sub)
    adgroups.register(sub)
    ads.register(sub)
    keywords.register(sub)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="gads", description="CLI de operação do Google Ads"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    _register_all(sub)
    args = parser.parse_args(argv)

    from google.ads.googleads.errors import GoogleAdsException

    from gads_lib.client import die_on_api_error

    try:
        return args.func(args)
    except GoogleAdsException as exc:
        die_on_api_error(exc)
    except ValueError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
