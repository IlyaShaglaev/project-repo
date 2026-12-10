from src.retrieval import rank, select
from src.verification import RULES, call, validate_prediction


def _merge_contexts(primary, audit, budget=24000, k=16):
    """Merge two independently ranked retrieval sets without duplicate block IDs."""
    by_id = {}
    for block in primary + audit:
        by_id.setdefault(block["bid"], block)
    merged = []
    used = 0
    for block in by_id.values():
        size = len(block["text"]) + len(block.get("section", "")) + 100
        if len(merged) < k and used + size <= budget:
            merged.append(block)
            used += size
    return merged


def predict(method, claim, paper, trace, ask=call):
    blocks = paper["blocks"]
    if not blocks or len({b["bid"] for b in blocks}) != len(blocks):
        raise ValueError("Missing or repeated article blocks")

    query = claim["claim"]["text"]
    if method in ("agent", "agent_no_selfcheck"):
        plan = ask(
            "Extract a compact search query from the claim. Include methods, numbers, metrics, "
            "datasets and comparison conditions. Return JSON with one string field query.",
            {"claim": query},
            trace["calls"],
        )
        if not isinstance(plan.get("query"), str) or not plan["query"].strip():
            raise ValueError("Empty search plan")
        query += " " + plan["query"]

    # Stage 1: retrieval over every block in the complete article.
    ranked = rank(blocks, query)
    if method == "baseline":
        context = select(ranked, budget=24000, k=16)
        trace.update(
            search_query=query,
            corpus_blocks=len(blocks),
            candidates=[[b["bid"], round(score, 5)] for score, b in ranked[:32]],
            context_ids=[b["bid"] for b in context],
            context_text_chars=sum(len(b["text"]) for b in context),
        )
        data = {"claim": claim["claim"]["text"], "blocks": context}
        return validate_prediction(ask(RULES, data, trace["calls"]), context)

    # Stage 2: initial verification uses a fixed, logged part of the context budget.
    verification_context = select(ranked, budget=18000, k=12)
    data = {"claim": claim["claim"]["text"], "blocks": verification_context}
    draft = validate_prediction(ask(RULES, data, trace["calls"]), verification_context)
    trace["draft"] = draft

    if method == "agent_no_selfcheck":
        trace.update(
            search_query=query,
            corpus_blocks=len(blocks),
            candidates=[[b["bid"], round(score, 5)] for score, b in ranked[:32]],
            verification_context_ids=[b["bid"] for b in verification_context],
            context_ids=[b["bid"] for b in verification_context],
            context_text_chars=sum(len(b["text"]) for b in verification_context),
            ablation="self_check_disabled",
        )
        return draft

    if method != "agent":
        raise ValueError(f"Unknown method: {method}")

    # Stage 3: a separate Python retrieval pass searches the whole article again.
    # It is deliberately conditioned on the claim and draft rationale to surface
    # alternative, limiting, or contradictory passages for the self-check.
    counter_query = (
        query
        + " "
        + draft["rationale_short"]
        + " contrary contradictory limitation exception alternative result"
    )
    counter_ranked = rank(blocks, counter_query)
    audit_context = select(counter_ranked, budget=6000, k=4)
    final_context = _merge_contexts(
        verification_context, audit_context, budget=24000, k=16
    )

    trace.update(
        search_query=query,
        corpus_blocks=len(blocks),
        candidates=[[b["bid"], round(score, 5)] for score, b in ranked[:32]],
        verification_context_ids=[b["bid"] for b in verification_context],
        counter_search_query=counter_query,
        counter_candidates=[
            [b["bid"], round(score, 5)] for score, b in counter_ranked[:32]
        ],
        self_check_added_ids=[
            b["bid"] for b in audit_context
            if b["bid"] not in {x["bid"] for x in verification_context}
        ],
        context_ids=[b["bid"] for b in final_context],
        context_text_chars=sum(len(b["text"]) for b in final_context),
    )

    checked = ask(
        RULES
        + " Audit the previous verdict in a separate step. Examine every cited block, "
        "compare the claim's scope and numbers against the data, and inspect the additional "
        "retrieved blocks for contrary, limiting, or qualifying evidence. Correct the verdict "
        "or evidence IDs if needed.",
        {
            "claim": claim["claim"]["text"],
            "blocks": final_context,
            "previous_verdict": draft,
        },
        trace["calls"],
    )
    return validate_prediction(checked, final_context)
