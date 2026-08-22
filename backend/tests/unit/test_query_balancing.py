from collections import Counter

from app.graph.research_graph import balance_research_plan
from app.models import ResearchPlan, ResearchQuery, ResearchRequest


def test_balances_queries_across_all_sources():
    plan = ResearchPlan(
        original_request="abstract art",
        queries=[
            ResearchQuery(query="abstract art trends", source_type="search_trends", rationale="model"),
            ResearchQuery(query="abstract art videos", source_type="social", rationale="model"),
            ResearchQuery(query="abstract art prints", source_type="marketplace", rationale="model"),
        ],
    )

    balanced = balance_research_plan(plan, ResearchRequest(exploration="abstract art"), 5)
    counts = Counter(query.source_type for query in balanced.queries)

    assert counts == {"search_trends": 5, "social": 5, "marketplace": 5}
    assert len({(query.source_type, query.query.lower()) for query in balanced.queries}) == 15
