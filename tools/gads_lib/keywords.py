"""Palavras-chave positivas dos grupos de anúncios."""
from google.api_core import protobuf_helpers

from gads_lib.client import get_client
from gads_lib.common import parse_customer_id, to_micros


def cmd_keyword_add(args):
    client = get_client()
    cid = parse_customer_id(args.customer_id)
    svc = client.get_service("AdGroupCriterionService")
    ad_group_rn = client.get_service("AdGroupService").ad_group_path(
        cid, args.ad_group_id
    )
    request = client.get_type("MutateAdGroupCriteriaRequest")
    for kw in args.keywords:
        op = client.get_type("AdGroupCriterionOperation")
        crit = op.create
        crit.ad_group = ad_group_rn
        crit.status = (
            client.enums.AdGroupCriterionStatusEnum.PAUSED
            if args.paused
            else client.enums.AdGroupCriterionStatusEnum.ENABLED
        )
        crit.keyword.text = kw
        crit.keyword.match_type = client.enums.KeywordMatchTypeEnum[args.match_type]
        if args.cpc:
            crit.cpc_bid_micros = to_micros(args.cpc)
        request.operations.append(op)
    request.customer_id = cid
    request.validate_only = args.dry_run
    response = svc.mutate_ad_group_criteria(request=request)
    if args.dry_run:
        print(f"[dry-run] OK — {len(args.keywords)} palavra(s)-chave validada(s) sem aplicar.")
    else:
        for result in response.results:
            print(f"criado: {result.resource_name}")


def cmd_keyword_update(args):
    client = get_client()
    cid = parse_customer_id(args.customer_id)
    svc = client.get_service("AdGroupCriterionService")
    op = client.get_type("AdGroupCriterionOperation")
    crit = op.update
    crit.resource_name = svc.ad_group_criterion_path(
        cid, args.ad_group_id, args.criterion_id
    )
    if args.pause:
        crit.status = client.enums.AdGroupCriterionStatusEnum.PAUSED
    if args.enable:
        crit.status = client.enums.AdGroupCriterionStatusEnum.ENABLED
    if args.cpc:
        crit.cpc_bid_micros = to_micros(args.cpc)
    if not (args.pause or args.enable or args.cpc):
        raise SystemExit("nada para fazer: informe --pause/--enable e/ou --cpc")
    client.copy_from(op.update_mask, protobuf_helpers.field_mask(None, crit._pb))
    request = client.get_type("MutateAdGroupCriteriaRequest")
    request.customer_id = cid
    request.operations.append(op)
    request.validate_only = args.dry_run
    svc.mutate_ad_group_criteria(request=request)
    print(("[dry-run] validado: " if args.dry_run else "aplicado: ") + "atualização da palavra-chave")


def register(sub):
    k = sub.add_parser("keyword", help="palavras-chave: add/update")
    ksub = k.add_subparsers(dest="keyword_cmd", required=True)

    ka = ksub.add_parser("add")
    ka.add_argument("--customer-id", required=True)
    ka.add_argument("--ad-group-id", required=True)
    ka.add_argument("--match-type", required=True, choices=["EXACT", "PHRASE", "BROAD"])
    ka.add_argument("--cpc")
    ka.add_argument("--paused", action="store_true")
    ka.add_argument("--dry-run", action="store_true")
    ka.add_argument("keywords", nargs="+")
    ka.set_defaults(func=cmd_keyword_add)

    ku = ksub.add_parser("update")
    ku.add_argument("--customer-id", required=True)
    ku.add_argument("--ad-group-id", required=True)
    ku.add_argument("--criterion-id", required=True)
    status = ku.add_mutually_exclusive_group()
    status.add_argument("--pause", action="store_true")
    status.add_argument("--enable", action="store_true")
    ku.add_argument("--cpc")
    ku.add_argument("--dry-run", action="store_true")
    ku.set_defaults(func=cmd_keyword_update)
