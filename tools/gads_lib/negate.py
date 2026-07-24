"""Palavras-chave negativas: por campanha, grupo de anúncios ou lista compartilhada."""
from gads_lib.client import get_client
from gads_lib.common import parse_customer_id


def _mutate(service_method, request, dry_run, label):
    response = service_method(request=request)
    if dry_run:
        print(f"[dry-run] OK — a API validou {label} sem aplicar.")
    else:
        for result in response.results:
            print(f"criado: {result.resource_name}")


def cmd_negate(args):
    client = get_client()
    cid = parse_customer_id(args.customer_id)
    match_type = client.enums.KeywordMatchTypeEnum[args.match_type]

    if args.campaign_id:
        svc = client.get_service("CampaignCriterionService")
        request = client.get_type("MutateCampaignCriteriaRequest")
        campaign_rn = client.get_service("CampaignService").campaign_path(
            cid, args.campaign_id
        )
        for kw in args.keywords:
            op = client.get_type("CampaignCriterionOperation")
            crit = op.create
            crit.campaign = campaign_rn
            crit.negative = True
            crit.keyword.text = kw
            crit.keyword.match_type = match_type
            request.operations.append(op)
        method = svc.mutate_campaign_criteria
    elif args.ad_group_id:
        svc = client.get_service("AdGroupCriterionService")
        request = client.get_type("MutateAdGroupCriteriaRequest")
        ad_group_rn = client.get_service("AdGroupService").ad_group_path(
            cid, args.ad_group_id
        )
        for kw in args.keywords:
            op = client.get_type("AdGroupCriterionOperation")
            crit = op.create
            crit.ad_group = ad_group_rn
            crit.negative = True
            crit.keyword.text = kw
            crit.keyword.match_type = match_type
            request.operations.append(op)
        method = svc.mutate_ad_group_criteria
    else:
        svc = client.get_service("SharedCriterionService")
        request = client.get_type("MutateSharedCriteriaRequest")
        shared_set_rn = client.get_service("SharedSetService").shared_set_path(
            cid, args.shared_set_id
        )
        for kw in args.keywords:
            op = client.get_type("SharedCriterionOperation")
            crit = op.create
            crit.shared_set = shared_set_rn
            crit.keyword.text = kw
            crit.keyword.match_type = match_type
            request.operations.append(op)
        method = svc.mutate_shared_criteria

    request.customer_id = cid
    request.validate_only = args.dry_run
    n = len(args.keywords)
    _mutate(method, request, args.dry_run, f"{n} negativação(ões)")


def cmd_neglist_create(args):
    client = get_client()
    cid = parse_customer_id(args.customer_id)
    svc = client.get_service("SharedSetService")
    request = client.get_type("MutateSharedSetsRequest")
    op = client.get_type("SharedSetOperation")
    shared_set = op.create
    shared_set.name = args.name
    shared_set.type_ = client.enums.SharedSetTypeEnum.NEGATIVE_KEYWORDS
    request.customer_id = cid
    request.operations.append(op)
    request.validate_only = args.dry_run
    _mutate(svc.mutate_shared_sets, request, args.dry_run, f"lista {args.name!r}")


def cmd_neglist_attach(args):
    client = get_client()
    cid = parse_customer_id(args.customer_id)
    svc = client.get_service("CampaignSharedSetService")
    request = client.get_type("MutateCampaignSharedSetsRequest")
    op = client.get_type("CampaignSharedSetOperation")
    css = op.create
    css.campaign = client.get_service("CampaignService").campaign_path(
        cid, args.campaign_id
    )
    css.shared_set = client.get_service("SharedSetService").shared_set_path(
        cid, args.shared_set_id
    )
    request.customer_id = cid
    request.operations.append(op)
    request.validate_only = args.dry_run
    _mutate(svc.mutate_campaign_shared_sets, request, args.dry_run, "vínculo lista↔campanha")


def register(sub):
    p = sub.add_parser("negate", help="adiciona palavras-chave negativas")
    p.add_argument("--customer-id", required=True)
    target = p.add_mutually_exclusive_group(required=True)
    target.add_argument("--campaign-id")
    target.add_argument("--ad-group-id")
    target.add_argument("--shared-set-id")
    p.add_argument("--match-type", default="PHRASE", choices=["EXACT", "PHRASE", "BROAD"])
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("keywords", nargs="+", help="termos a negativar")
    p.set_defaults(func=cmd_negate)

    nl = sub.add_parser("neglist", help="listas compartilhadas de negativas")
    nlsub = nl.add_subparsers(dest="neglist_cmd", required=True)

    c = nlsub.add_parser("create", help="cria lista de negativas")
    c.add_argument("--customer-id", required=True)
    c.add_argument("--name", required=True)
    c.add_argument("--dry-run", action="store_true")
    c.set_defaults(func=cmd_neglist_create)

    a = nlsub.add_parser("attach", help="vincula lista a uma campanha")
    a.add_argument("--customer-id", required=True)
    a.add_argument("--shared-set-id", required=True)
    a.add_argument("--campaign-id", required=True)
    a.add_argument("--dry-run", action="store_true")
    a.set_defaults(func=cmd_neglist_attach)
