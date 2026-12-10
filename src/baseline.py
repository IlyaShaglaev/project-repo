from .retrieval import rank, render, select
from .validation import check_eids, validate


CONTEXT_BYTES = 4500


def evaluate(row, paper, model, trace, *, agent=False, max_blocks=None):
    claim = row["claim"]["text"]
    ranking = rank(claim, paper["blocks"], agent=agent)
    blocks = select(ranking, CONTEXT_BYTES, max_blocks=max_blocks)
    if not blocks:
        raise ValueError("No paper block fits the context budget")
    bids = [block["bid"] for block in blocks]
    trace.update(corpus_blocks=len(paper["blocks"]), context_bids=bids,
                 ranked_candidates=[{"bid": block["bid"], "score": score}
                                    for block, score in ranking[:30]])
    context = "\n\n".join(map(render, blocks))
    instruction = ("Verify the claim using the available paper blocks. Match model, dataset, metric, "
                   "values, and experimental conditions. Choose only the smallest sufficient evidence set. "
                   "Copy each cited ID once. Cite at least one block for warranted, overclaimed or contradicted. "
                   "Use one sentence, up to 25 words, for the reason.")
    call = trace.setdefault("calls", {}).setdefault("verification" if agent else "baseline", {})
    result = predict(row, paper, model, bids, call,
                     f"{instruction}\n\nClaim: {claim}\n\nPaper blocks:\n{context}")
    return result, blocks


def predict(row, paper, model, bids, call, prompt):
    prediction = model.predict(prompt, bids, call)
    prediction["instance_id"] = row["instance_id"]
    call["model_output"] = prediction.copy()
    # The grammar limits the vocabulary, while Python verifies distinct existing IDs.
    normalized = list(dict.fromkeys(prediction["predicted_eids"]))
    if normalized != prediction["predicted_eids"]:
        call["deduplicated_ids"] = True
        prediction["predicted_eids"] = normalized
    normalized_tags = list(dict.fromkeys(prediction["issue_tags"]))
    if normalized_tags != prediction["issue_tags"]:
        call["deduplicated_tags"] = True
        prediction["issue_tags"] = normalized_tags
    validate("prediction", prediction)
    check_eids(prediction, paper, allowed=bids)
    return prediction
