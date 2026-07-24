import pytest

from gads_lib.common import (
    parse_customer_id, to_micros, from_micros, flatten, humanize_micros,
)


def test_parse_customer_id_com_hifens():
    assert parse_customer_id("123-456-7890") == "1234567890"


def test_parse_customer_id_limpo():
    assert parse_customer_id("9876543210") == "9876543210"


def test_parse_customer_id_invalido():
    with pytest.raises(ValueError):
        parse_customer_id("12345")


def test_to_micros():
    assert to_micros("35.50") == 35_500_000
    assert to_micros(2) == 2_000_000


def test_from_micros():
    assert from_micros(35_500_000) == 35.5


def test_flatten():
    assert flatten({"campaign": {"id": "1", "name": "x"}, "metrics": {"clicks": "9"}}) == {
        "campaign.id": "1", "campaign.name": "x", "metrics.clicks": "9",
    }


def test_humanize_micros():
    assert humanize_micros([{"metrics.cost_micros": "1500000", "campaign.name": "a"}]) == [
        {"metrics.cost": 1.5, "campaign.name": "a"}
    ]


def test_humanize_micros_campos_sem_sufixo():
    assert humanize_micros([{"metrics.average_cpc": "1500000", "metrics.cost_per_conversion": "15000000"}]) == [
        {"metrics.average_cpc": 1.5, "metrics.cost_per_conversion": 15.0}
    ]
