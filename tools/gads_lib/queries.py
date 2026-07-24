"""Templates GAQL dos relatórios prontos (lógica pura, testável)."""

ALLOWED_DAYS = {7: "LAST_7_DAYS", 14: "LAST_14_DAYS", 30: "LAST_30_DAYS"}

REPORTS = {
    "campaigns": """
        SELECT campaign.id, campaign.name, campaign.status,
               campaign.bidding_strategy_type, campaign_budget.amount_micros,
               metrics.cost_micros, metrics.impressions, metrics.clicks,
               metrics.ctr, metrics.average_cpc, metrics.conversions,
               metrics.cost_per_conversion, metrics.search_impression_share
        FROM campaign
        WHERE segments.date DURING {during}
          AND campaign.status != 'REMOVED'{campaign_filter}
        ORDER BY metrics.cost_micros DESC""",
    "search_terms": """
        SELECT campaign.name, ad_group.name,
               search_term_view.search_term, search_term_view.status,
               metrics.impressions, metrics.clicks, metrics.cost_micros,
               metrics.conversions
        FROM search_term_view
        WHERE segments.date DURING {during}{campaign_filter}
        ORDER BY metrics.cost_micros DESC""",
    "keywords": """
        SELECT campaign.name, ad_group.name,
               ad_group_criterion.criterion_id, ad_group_criterion.keyword.text,
               ad_group_criterion.keyword.match_type, ad_group_criterion.status,
               ad_group_criterion.quality_info.quality_score,
               metrics.impressions, metrics.clicks, metrics.cost_micros,
               metrics.conversions, metrics.cost_per_conversion
        FROM keyword_view
        WHERE segments.date DURING {during}{campaign_filter}
        ORDER BY metrics.cost_micros DESC""",
    "geo": """
        SELECT campaign.name, geographic_view.country_criterion_id,
               geographic_view.location_type,
               metrics.impressions, metrics.clicks, metrics.cost_micros,
               metrics.conversions
        FROM geographic_view
        WHERE segments.date DURING {during}{campaign_filter}
        ORDER BY metrics.cost_micros DESC""",
    "hours": """
        SELECT campaign.name, segments.hour,
               metrics.impressions, metrics.clicks, metrics.cost_micros,
               metrics.conversions
        FROM campaign
        WHERE segments.date DURING {during}{campaign_filter}
        ORDER BY segments.hour""",
}


def build_report_query(report, days=30, campaign_id=None):
    if report not in REPORTS:
        raise ValueError(
            f"relatório desconhecido: {report!r} (disponíveis: {', '.join(sorted(REPORTS))})"
        )
    if days not in ALLOWED_DAYS:
        raise ValueError(f"days deve ser um de {sorted(ALLOWED_DAYS)}, recebido: {days}")
    campaign_filter = f" AND campaign.id = {int(campaign_id)}" if campaign_id else ""
    return REPORTS[report].format(
        during=ALLOWED_DAYS[days], campaign_filter=campaign_filter
    )
