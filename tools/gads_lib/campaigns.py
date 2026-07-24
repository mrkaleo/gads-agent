"""Campanhas: consulta de geo targets, criação e edição."""
from google.api_core import protobuf_helpers

from gads_lib.client import get_client, run_query, rows_to_dicts
from gads_lib.common import parse_customer_id, print_table, to_micros

BIDDING_CHOICES = ["maximize_clicks", "maximize_conversions", "manual_cpc"]

BIDDING_MASK_FIELD = {
    "maximize_conversions": "maximize_conversions.target_cpa_micros",
    "maximize_clicks": "target_spend.cpc_bid_ceiling_micros",
    "manual_cpc": "manual_cpc.enhanced_cpc_enabled",
}


def ensure_bidding_path(paths, bidding):
    """Garante que a field mask cubra o campo de estratégia de lance (oneof sem presença).

    A API exige caminhos folha na máscara (caminho pai é rejeitado com FIELD_HAS_SUBFIELDS).
    """
    leaf = BIDDING_MASK_FIELD[bidding]
    parent = leaf.split(".")[0]
    kept = [p for p in paths if p != parent and not p.startswith(parent + ".")]
    return kept + [leaf]


def cmd_geo(args):
    client = get_client()
    svc = client.get_service("GeoTargetConstantService")
    request = client.get_type("SuggestGeoTargetConstantsRequest")
    request.locale = "pt-BR"
    request.country_code = "BR"
    request.location_names.names.extend(args.names)
    resp = svc.suggest_geo_target_constants(request=request)
    for s in resp.geo_target_constant_suggestions:
        g = s.geo_target_constant
        print(f"{g.id}\t{g.name}\t{g.target_type}\t{g.canonical_name}")
    if not resp.geo_target_constant_suggestions:
        print("(nenhuma sugestão encontrada)")


def _apply_bidding(client, campaign, bidding, target_cpa=None, cpc_ceiling=None):
    if bidding == "maximize_conversions":
        if target_cpa:
            campaign.maximize_conversions.target_cpa_micros = to_micros(target_cpa)
        else:
            campaign.maximize_conversions._pb.SetInParent()
    elif bidding == "maximize_clicks":
        if cpc_ceiling:
            campaign.target_spend.cpc_bid_ceiling_micros = to_micros(cpc_ceiling)
        else:
            campaign.target_spend._pb.SetInParent()
    elif bidding == "manual_cpc":
        campaign.manual_cpc.enhanced_cpc_enabled = False
    else:
        raise ValueError(f"estratégia de lance desconhecida: {bidding}")


def cmd_campaign_create(args):
    if args.target_cpa and args.bidding != "maximize_conversions":
        raise SystemExit("--target-cpa só vale com --bidding maximize_conversions")
    if args.cpc_ceiling and args.bidding != "maximize_clicks":
        raise SystemExit("--cpc-ceiling só vale com --bidding maximize_clicks")
    client = get_client()
    cid = parse_customer_id(args.customer_id)
    budget_tmp = f"customers/{cid}/campaignBudgets/-1"
    campaign_tmp = f"customers/{cid}/campaigns/-2"
    ops = []

    budget_op = client.get_type("MutateOperation")
    budget = budget_op.campaign_budget_operation.create
    budget.resource_name = budget_tmp
    budget.name = f"Orçamento - {args.name}"
    budget.amount_micros = to_micros(args.daily_budget)
    budget.explicitly_shared = False
    ops.append(budget_op)

    campaign_op = client.get_type("MutateOperation")
    campaign = campaign_op.campaign_operation.create
    campaign.resource_name = campaign_tmp
    campaign.name = args.name
    campaign.status = client.enums.CampaignStatusEnum.PAUSED
    campaign.advertising_channel_type = client.enums.AdvertisingChannelTypeEnum.SEARCH
    campaign.campaign_budget = budget_tmp
    campaign.network_settings.target_google_search = True
    campaign.network_settings.target_search_network = args.search_partners
    campaign.network_settings.target_content_network = False
    campaign.contains_eu_political_advertising = (
        client.enums.EuPoliticalAdvertisingStatusEnum.DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING
    )
    _apply_bidding(client, campaign, args.bidding, args.target_cpa, args.cpc_ceiling)
    ops.append(campaign_op)

    for loc_id in [x.strip() for x in args.location_ids.split(",") if x.strip()]:
        loc_op = client.get_type("MutateOperation")
        crit = loc_op.campaign_criterion_operation.create
        crit.campaign = campaign_tmp
        crit.location.geo_target_constant = f"geoTargetConstants/{loc_id}"
        ops.append(loc_op)

    for lang_id in [x.strip() for x in args.language_ids.split(",") if x.strip()]:
        lang_op = client.get_type("MutateOperation")
        crit = lang_op.campaign_criterion_operation.create
        crit.campaign = campaign_tmp
        crit.language.language_constant = f"languageConstants/{lang_id}"
        ops.append(lang_op)

    request = client.get_type("MutateGoogleAdsRequest")
    request.customer_id = cid
    request.mutate_operations.extend(ops)
    request.validate_only = args.dry_run
    response = client.get_service("GoogleAdsService").mutate(request=request)

    if args.dry_run:
        print(
            f"[dry-run] OK — a API validou a campanha {args.name!r} "
            f"(orçamento + campanha + {len(ops) - 2} critérios) sem aplicar."
        )
    else:
        for result in response.mutate_operation_responses:
            which = result._pb.WhichOneof("response")
            print(f"criado: {getattr(result, which).resource_name}")
        print(f"Campanha {args.name!r} criada PAUSADA. Revise e ative com: gads campaign update --enable")


def cmd_campaign_update(args):
    if (args.target_cpa or args.cpc_ceiling) and not args.bidding:
        raise SystemExit("--target-cpa/--cpc-ceiling exigem --bidding")
    if args.target_cpa and args.bidding != "maximize_conversions":
        raise SystemExit("--target-cpa só vale com --bidding maximize_conversions")
    if args.cpc_ceiling and args.bidding != "maximize_clicks":
        raise SystemExit("--cpc-ceiling só vale com --bidding maximize_clicks")
    client = get_client()
    cid = parse_customer_id(args.customer_id)
    campaign_svc = client.get_service("CampaignService")
    campaign_rn = campaign_svc.campaign_path(cid, args.campaign_id)
    did_something = False

    if args.pause or args.enable or args.bidding or args.rename:
        op = client.get_type("CampaignOperation")
        campaign = op.update
        campaign.resource_name = campaign_rn
        if args.pause:
            campaign.status = client.enums.CampaignStatusEnum.PAUSED
        if args.enable:
            campaign.status = client.enums.CampaignStatusEnum.ENABLED
        if args.rename:
            campaign.name = args.rename
        if args.bidding:
            _apply_bidding(client, campaign, args.bidding, args.target_cpa, args.cpc_ceiling)
        client.copy_from(
            op.update_mask, protobuf_helpers.field_mask(None, campaign._pb)
        )
        if args.bidding:
            new_paths = ensure_bidding_path(list(op.update_mask.paths), args.bidding)
            del op.update_mask.paths[:]
            op.update_mask.paths.extend(new_paths)
        request = client.get_type("MutateCampaignsRequest")
        request.customer_id = cid
        request.operations.append(op)
        request.validate_only = args.dry_run
        campaign_svc.mutate_campaigns(request=request)
        print(("[dry-run] validado: " if args.dry_run else "aplicado: ") + "atualização da campanha")
        did_something = True

    if args.daily_budget:
        rows = list(run_query(
            cid,
            f"SELECT campaign.campaign_budget FROM campaign WHERE campaign.id = {int(args.campaign_id)}",
        ))
        if not rows:
            raise SystemExit(f"campanha {args.campaign_id} não encontrada na conta {cid}")
        budget_rn = rows[0].campaign.campaign_budget
        budget_svc = client.get_service("CampaignBudgetService")
        op = client.get_type("CampaignBudgetOperation")
        budget = op.update
        budget.resource_name = budget_rn
        budget.amount_micros = to_micros(args.daily_budget)
        client.copy_from(op.update_mask, protobuf_helpers.field_mask(None, budget._pb))
        request = client.get_type("MutateCampaignBudgetsRequest")
        request.customer_id = cid
        request.operations.append(op)
        request.validate_only = args.dry_run
        budget_svc.mutate_campaign_budgets(request=request)
        print(
            ("[dry-run] validado: " if args.dry_run else "aplicado: ")
            + f"orçamento diário -> {args.daily_budget}"
        )
        did_something = True

    if not did_something:
        raise SystemExit("nada para fazer: informe --pause/--enable, --rename, --bidding e/ou --daily-budget")


def cmd_campaign_locations(args):
    client = get_client()
    cid = parse_customer_id(args.customer_id)

    if args.list:
        dicts = rows_to_dicts(run_query(
            cid,
            f"""SELECT campaign_criterion.criterion_id,
                       campaign_criterion.location.geo_target_constant,
                       campaign_criterion.negative
                FROM campaign_criterion
                WHERE campaign.id = {int(args.campaign_id)}
                  AND campaign_criterion.type = 'LOCATION'""",
        ))
        print_table(dicts)
        return

    svc = client.get_service("CampaignCriterionService")
    request = client.get_type("MutateCampaignCriteriaRequest")
    campaign_rn = client.get_service("CampaignService").campaign_path(
        cid, args.campaign_id
    )
    if args.add_ids:
        for loc_id in [x.strip() for x in args.add_ids.split(",") if x.strip()]:
            op = client.get_type("CampaignCriterionOperation")
            crit = op.create
            crit.campaign = campaign_rn
            crit.location.geo_target_constant = f"geoTargetConstants/{loc_id}"
            request.operations.append(op)
    if args.remove_criterion_ids:
        for crit_id in [x.strip() for x in args.remove_criterion_ids.split(",") if x.strip()]:
            op = client.get_type("CampaignCriterionOperation")
            op.remove = svc.campaign_criterion_path(cid, args.campaign_id, crit_id)
            request.operations.append(op)

    request.customer_id = cid
    request.validate_only = args.dry_run
    svc.mutate_campaign_criteria(request=request)
    n = len(request.operations)
    print(("[dry-run] validado: " if args.dry_run else "aplicado: ") + f"{n} operação(ões) de localização")


def register(sub):
    g = sub.add_parser("geo", help="sugere IDs de localização (geo targets)")
    g.add_argument("names", nargs="+", help='nomes de lugares, ex: "Curitiba" "Paraná"')
    g.set_defaults(func=cmd_geo)

    c = sub.add_parser("campaign", help="campanhas: create/update/locations")
    csub = c.add_subparsers(dest="campaign_cmd", required=True)

    cc = csub.add_parser("create", help="cria campanha de Pesquisa (nasce PAUSADA)")
    cc.add_argument("--customer-id", required=True)
    cc.add_argument("--name", required=True)
    cc.add_argument("--daily-budget", required=True, help="verba diária em moeda da conta, ex: 50 ou 35.50")
    cc.add_argument("--bidding", required=True, choices=BIDDING_CHOICES)
    cc.add_argument("--target-cpa", help="CPA alvo (para maximize_conversions)")
    cc.add_argument("--cpc-ceiling", help="teto de CPC (para maximize_clicks)")
    cc.add_argument("--location-ids", required=True, help="IDs de geo separados por vírgula (use: gads geo)")
    cc.add_argument("--language-ids", default="1014", help="IDs de idioma (default 1014 = português)")
    cc.add_argument("--search-partners", action="store_true")
    cc.add_argument("--dry-run", action="store_true")
    cc.set_defaults(func=cmd_campaign_create)

    cu = csub.add_parser("update", help="edita status, nome, lances e orçamento")
    cu.add_argument("--customer-id", required=True)
    cu.add_argument("--campaign-id", required=True)
    status = cu.add_mutually_exclusive_group()
    status.add_argument("--pause", action="store_true")
    status.add_argument("--enable", action="store_true")
    cu.add_argument("--rename")
    cu.add_argument("--bidding", choices=BIDDING_CHOICES)
    cu.add_argument("--target-cpa")
    cu.add_argument("--cpc-ceiling")
    cu.add_argument("--daily-budget")
    cu.add_argument("--dry-run", action="store_true")
    cu.set_defaults(func=cmd_campaign_update)

    cl = csub.add_parser("locations", help="lista/adiciona/remove localizações")
    cl.add_argument("--customer-id", required=True)
    cl.add_argument("--campaign-id", required=True)
    action = cl.add_mutually_exclusive_group(required=True)
    action.add_argument("--list", action="store_true")
    action.add_argument("--add-ids", help="IDs de geo separados por vírgula")
    action.add_argument("--remove-criterion-ids", help="criterion_ids separados por vírgula")
    cl.add_argument("--dry-run", action="store_true")
    cl.set_defaults(func=cmd_campaign_locations)
