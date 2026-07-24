from gads_lib.campaigns import ensure_bidding_path


def test_ensure_bidding_path_adiciona_campo():
    assert ensure_bidding_path(["resource_name"], "manual_cpc") == [
        "resource_name", "manual_cpc.enhanced_cpc_enabled"
    ]


def test_ensure_bidding_path_maximize_clicks():
    assert ensure_bidding_path(["resource_name"], "maximize_clicks") == [
        "resource_name", "target_spend.cpc_bid_ceiling_micros"
    ]


def test_ensure_bidding_path_nao_duplica_filho():
    paths = ["resource_name", "maximize_conversions.target_cpa_micros"]
    assert ensure_bidding_path(paths, "maximize_conversions") == [
        "resource_name", "maximize_conversions.target_cpa_micros"
    ]
