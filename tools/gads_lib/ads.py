"""Anúncios: RSA (responsive search ad) e controle de status."""
from google.api_core import protobuf_helpers

from gads_lib.client import get_client
from gads_lib.common import parse_customer_id

MAX_HEADLINE = 30
MAX_DESCRIPTION = 90


def validate_rsa(headlines, descriptions):
    errors = []
    if not 3 <= len(headlines) <= 15:
        errors.append(f"títulos: {len(headlines)} (mínimo 3, máximo 15)")
    if not 2 <= len(descriptions) <= 4:
        errors.append(f"descrições: {len(descriptions)} (mínimo 2, máximo 4)")
    for h in headlines:
        if len(h) > MAX_HEADLINE:
            errors.append(f"título com {len(h)} caracteres (máx {MAX_HEADLINE}): {h!r}")
    for d in descriptions:
        if len(d) > MAX_DESCRIPTION:
            errors.append(f"descrição com {len(d)} caracteres (máx {MAX_DESCRIPTION}): {d!r}")
    return errors


def cmd_ad_create_rsa(args):
    headlines = [h.strip() for h in args.headlines.split("|") if h.strip()]
    descriptions = [d.strip() for d in args.descriptions.split("|") if d.strip()]
    errors = validate_rsa(headlines, descriptions)
    if errors:
        raise SystemExit("anúncio inválido:\n  - " + "\n  - ".join(errors))

    client = get_client()
    cid = parse_customer_id(args.customer_id)
    svc = client.get_service("AdGroupAdService")
    op = client.get_type("AdGroupAdOperation")
    aga = op.create
    aga.ad_group = client.get_service("AdGroupService").ad_group_path(
        cid, args.ad_group_id
    )
    aga.status = (
        client.enums.AdGroupAdStatusEnum.PAUSED
        if args.paused
        else client.enums.AdGroupAdStatusEnum.ENABLED
    )
    ad = aga.ad
    ad.final_urls.append(args.final_url)
    for text in headlines:
        asset = client.get_type("AdTextAsset")
        asset.text = text
        ad.responsive_search_ad.headlines.append(asset)
    for text in descriptions:
        asset = client.get_type("AdTextAsset")
        asset.text = text
        ad.responsive_search_ad.descriptions.append(asset)
    if args.path1:
        ad.responsive_search_ad.path1 = args.path1
    if args.path2:
        ad.responsive_search_ad.path2 = args.path2

    request = client.get_type("MutateAdGroupAdsRequest")
    request.customer_id = cid
    request.operations.append(op)
    request.validate_only = args.dry_run
    response = svc.mutate_ad_group_ads(request=request)
    if args.dry_run:
        print(f"[dry-run] OK — RSA com {len(headlines)} títulos e {len(descriptions)} descrições validado.")
    else:
        print(f"criado: {response.results[0].resource_name}")


def cmd_ad_update(args):
    client = get_client()
    cid = parse_customer_id(args.customer_id)
    svc = client.get_service("AdGroupAdService")
    op = client.get_type("AdGroupAdOperation")
    aga = op.update
    aga.resource_name = svc.ad_group_ad_path(cid, args.ad_group_id, args.ad_id)
    aga.status = (
        client.enums.AdGroupAdStatusEnum.PAUSED
        if args.pause
        else client.enums.AdGroupAdStatusEnum.ENABLED
    )
    client.copy_from(op.update_mask, protobuf_helpers.field_mask(None, aga._pb))
    request = client.get_type("MutateAdGroupAdsRequest")
    request.customer_id = cid
    request.operations.append(op)
    request.validate_only = args.dry_run
    svc.mutate_ad_group_ads(request=request)
    print(("[dry-run] validado: " if args.dry_run else "aplicado: ") + "status do anúncio")


def register(sub):
    a = sub.add_parser("ad", help="anúncios: create-rsa/update")
    asub = a.add_subparsers(dest="ad_cmd", required=True)

    ar = asub.add_parser("create-rsa", help="cria anúncio responsivo de Pesquisa")
    ar.add_argument("--customer-id", required=True)
    ar.add_argument("--ad-group-id", required=True)
    ar.add_argument("--final-url", required=True)
    ar.add_argument("--headlines", required=True, help='3 a 15 títulos separados por "|"')
    ar.add_argument("--descriptions", required=True, help='2 a 4 descrições separadas por "|"')
    ar.add_argument("--path1")
    ar.add_argument("--path2")
    ar.add_argument("--paused", action="store_true")
    ar.add_argument("--dry-run", action="store_true")
    ar.set_defaults(func=cmd_ad_create_rsa)

    au = asub.add_parser("update", help="pausa/ativa anúncio")
    au.add_argument("--customer-id", required=True)
    au.add_argument("--ad-group-id", required=True)
    au.add_argument("--ad-id", required=True)
    status = au.add_mutually_exclusive_group(required=True)
    status.add_argument("--pause", action="store_true")
    status.add_argument("--enable", action="store_true")
    au.add_argument("--dry-run", action="store_true")
    au.set_defaults(func=cmd_ad_update)
