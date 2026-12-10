import json

from jsonschema import ValidationError

from .baseline import evaluate, predict
from .retrieval import render, tokens


def run_agent(row, paper, model, trace):
    initial, blocks = evaluate(row, paper, model, trace, agent=True, max_blocks=12)
    claim = row["claim"]["text"]
    cited = set(initial["predicted_eids"])
    numeric = {word for word in tokens(claim) if word[0].isdigit()}
    trace["preliminary"] = initial
    trace["claim_numbers"] = sorted(numeric)
    trace["numbers_missing_from_preliminary_citations"] = sorted(numeric - {
        word for block in blocks if block["bid"] in cited for word in tokens(block["text"])
    })
    ordered = sorted(blocks, key=lambda block: block["bid"] not in cited)
    context = "\n\n".join(map(render, ordered))
    prompt = (
        "Audit the preliminary answer using the original claim and the paper blocks. "
        "Keep the answer if the cited blocks really support it. Correct the verdict or citations if needed. "
        "Compare the exact table row and column, numbers, units, directions, model and dataset. "
        "Do not infer a contradiction from missing evidence. If possible prefer the direct result. "
        "Return the complete final JSON. Give one sentence, up to 25 words, using the observed values.\n\n"
        f"Claim: {claim}\nPreliminary answer: {json.dumps(initial, ensure_ascii=False)}\n"
        f"Claim numbers absent from preliminary citations: {trace['numbers_missing_from_preliminary_citations']}\n"
        f"Paper blocks:\n{context}"
    )
    call = trace["calls"].setdefault("self_check", {})
    try:
        result = predict(row, paper, model, trace["context_bids"], call, prompt)
    except (ValueError, KeyError, ValidationError) as error:
        trace["self_check_error"] = str(error)
        raise
    trace["changed_fields"] = [key for key in ("verdict", "predicted_eids", "issue_tags")
                               if initial[key] != result[key]]
    return result
