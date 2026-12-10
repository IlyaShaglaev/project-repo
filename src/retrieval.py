"""Okapi BM25 across all of one paper's blocks."""
import math
import re
from collections import Counter


def tokens(text):
    return re.findall(r"[^\W_]+(?:[.-][^\W_]+)*", text.casefold(), flags=re.UNICODE)


def rank(blocks, query):
    docs = [Counter(tokens(b.get("label", "") + " " + b["text"])) for b in blocks]
    freq = Counter(term for doc in docs for term in doc)
    words = set(tokens(query))
    mean = sum(sum(d.values()) for d in docs) / len(docs) or 1
    scores = []
    for doc, block in zip(docs, blocks):
        norm = 1.2 * (0.25 + 0.75 * sum(doc.values()) / mean)
        score = sum(math.log1p((len(docs)-freq[w]+0.5)/(freq[w]+0.5))
                    * doc[w]*2.2/(doc[w]+norm) for w in words if doc[w])
        scores.append((score, block))
    return sorted(scores, key=lambda pair: -pair[0])


def select(ranked, budget=24000, k=16):
    selected, used = [], 0
    for _, block in ranked:
        size = len(block["text"]) + len(block.get("section", "")) + 100
        if size + used <= budget:
            selected.append({key:block[key] for key in ("bid","section","page","text","kind")})
            used += size
        if len(selected) == k:
            break
    if not selected:
        raise ValueError("No complete blocks fit the context budget")
    return selected
