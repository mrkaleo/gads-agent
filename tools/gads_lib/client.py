"""Cliente da API do Google Ads e utilitários de consulta."""
import os
import sys

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
from google.protobuf.json_format import MessageToDict

from gads_lib.common import flatten

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONFIG_PATH = os.path.join(ROOT, "google-ads.yaml")

_client = None


def get_client():
    global _client
    if _client is None:
        if not os.path.exists(CONFIG_PATH):
            print(f"ERRO: arquivo de credenciais não encontrado: {CONFIG_PATH}", file=sys.stderr)
            print("", file=sys.stderr)
            print("Para configurar:", file=sys.stderr)
            print("  cp google-ads.yaml.example google-ads.yaml", file=sys.stderr)
            print("  # preencha developer_token, client_id, client_secret,", file=sys.stderr)
            print("  # refresh_token e login_customer_id", file=sys.stderr)
            print("", file=sys.stderr)
            print("Passo a passo (inclusive como gerar o refresh_token):", file=sys.stderr)
            print("  seção 'Credenciais' do README.md", file=sys.stderr)
            sys.exit(2)
        _client = GoogleAdsClient.load_from_storage(CONFIG_PATH)
    return _client


def run_query(customer_id, query):
    service = get_client().get_service("GoogleAdsService")
    return service.search(customer_id=customer_id, query=query)


def rows_to_dicts(rows):
    return [
        flatten(MessageToDict(row._pb, preserving_proto_field_name=True))
        for row in rows
    ]


def die_on_api_error(exc):
    print(f"ERRO na API do Google Ads (request_id={exc.request_id}):", file=sys.stderr)
    for error in exc.failure.errors:
        print(f"  - {error.error_code}: {error.message}", file=sys.stderr)
        if error.location:
            for fpe in error.location.field_path_elements:
                print(f"      campo: {fpe.field_name}", file=sys.stderr)
    sys.exit(2)
