"""Grupos de anúncios."""
from google.api_core import protobuf_helpers

from gads_lib.client import get_client
from gads_lib.common import parse_customer_id, to_micros


def cmd_adgroup_create(args):
    client = get_client()
    cid = parse_customer_id(args.customer_id)
    svc = client.get_service("AdGroupService")
    op = client.get_type("AdGroupOperation")
    ad_group = op.create
    ad_group.name = args.name
    ad_group.campaign = client.get_service("CampaignService").campaign_path(
        cid, args.campaign_id
    )
    ad_group.type_ = client.enums.AdGroupTypeEnum.SEARCH_STANDARD
    ad_group.status = (
        client.enums.AdGroupStatusEnum.PAUSED
        if args.paused
        else client.enums.AdGroupStatusEnum.ENABLED
    )
    if args.cpc:
        ad_group.cpc_bid_micros = to_micros(args.cpc)
    request = client.get_type("MutateAdGroupsRequest")
    request.customer_id = cid
    request.operations.append(op)
    request.validate_only = args.dry_run
    response = svc.mutate_ad_groups(request=request)
    if args.dry_run:
        print(f"[dry-run] OK — grupo {args.name!r} validado sem aplicar.")
    else:
        print(f"criado: {response.results[0].resource_name}")


def cmd_adgroup_update(args):
    client = get_client()
    cid = parse_customer_id(args.customer_id)
    svc = client.get_service("AdGroupService")
    op = client.get_type("AdGroupOperation")
    ad_group = op.update
    ad_group.resource_name = svc.ad_group_path(cid, args.ad_group_id)
    if args.pause:
        ad_group.status = client.enums.AdGroupStatusEnum.PAUSED
    if args.enable:
        ad_group.status = client.enums.AdGroupStatusEnum.ENABLED
    if args.cpc:
        ad_group.cpc_bid_micros = to_micros(args.cpc)
    if not (args.pause or args.enable or args.cpc):
        raise SystemExit("nada para fazer: informe --pause/--enable e/ou --cpc")
    client.copy_from(op.update_mask, protobuf_helpers.field_mask(None, ad_group._pb))
    request = client.get_type("MutateAdGroupsRequest")
    request.customer_id = cid
    request.operations.append(op)
    request.validate_only = args.dry_run
    svc.mutate_ad_groups(request=request)
    print(("[dry-run] validado: " if args.dry_run else "aplicado: ") + "atualização do grupo")


def register(sub):
    a = sub.add_parser("adgroup", help="grupos de anúncios: create/update")
    asub = a.add_subparsers(dest="adgroup_cmd", required=True)

    ac = asub.add_parser("create")
    ac.add_argument("--customer-id", required=True)
    ac.add_argument("--campaign-id", required=True)
    ac.add_argument("--name", required=True)
    ac.add_argument("--cpc", help="lance CPC default do grupo")
    ac.add_argument("--paused", action="store_true")
    ac.add_argument("--dry-run", action="store_true")
    ac.set_defaults(func=cmd_adgroup_create)

    au = asub.add_parser("update")
    au.add_argument("--customer-id", required=True)
    au.add_argument("--ad-group-id", required=True)
    status = au.add_mutually_exclusive_group()
    status.add_argument("--pause", action="store_true")
    status.add_argument("--enable", action="store_true")
    au.add_argument("--cpc")
    au.add_argument("--dry-run", action="store_true")
    au.set_defaults(func=cmd_adgroup_update)
