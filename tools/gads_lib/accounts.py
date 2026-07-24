"""Lista as contas-cliente acessíveis sob a MCC."""
from gads_lib.client import get_client, run_query, rows_to_dicts
from gads_lib.common import print_table

QUERY = """
    SELECT
      customer_client.id,
      customer_client.descriptive_name,
      customer_client.level,
      customer_client.manager,
      customer_client.status,
      customer_client.currency_code,
      customer_client.time_zone
    FROM customer_client
    WHERE customer_client.status = 'ENABLED'
    ORDER BY customer_client.level
"""


def cmd_accounts(args):
    client = get_client()
    mcc_id = client.login_customer_id
    print(f"Contas acessíveis sob a MCC {mcc_id}:\n")
    print_table(rows_to_dicts(run_query(mcc_id, QUERY)))


def register(sub):
    p = sub.add_parser("accounts", help="lista contas-cliente sob a MCC")
    p.set_defaults(func=cmd_accounts)
