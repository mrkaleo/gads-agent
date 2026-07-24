import pytest

from gads_lib.queries import REPORTS, build_report_query


def test_reports_disponiveis():
    assert set(REPORTS) == {"campaigns", "search_terms", "keywords", "geo", "hours"}


def test_build_search_terms_7_dias():
    q = build_report_query("search_terms", days=7)
    assert "FROM search_term_view" in q
    assert "DURING LAST_7_DAYS" in q


def test_build_com_filtro_de_campanha():
    q = build_report_query("keywords", days=30, campaign_id="123")
    assert "campaign.id = 123" in q
    # o filtro deve vir antes do ORDER BY
    assert q.index("campaign.id = 123") < q.index("ORDER BY")


def test_report_invalido():
    with pytest.raises(ValueError):
        build_report_query("nao_existe")


def test_days_invalido():
    with pytest.raises(ValueError):
        build_report_query("campaigns", days=9)
