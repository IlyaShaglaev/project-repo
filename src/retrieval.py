import math
import re
import unicodedata
from collections import Counter


STOPWORDS = set("a an the and or on at by in of for to as is are was were than that with it its this".split())


def tokens(text):
    text = unicodedata.normalize("NFKC", text).lower().replace("−", "-")
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
    return [word for word in re.findall(r"\d+(?:\.\d+)?|[^\W\d_]+[a-z0-9]*", text)
            if word not in STOPWORDS]


def rank(claim, blocks, *, agent):
    query = set(tokens(claim))
    documents = [Counter(tokens(f"{b.get('label', '')} {b['text']}")) for b in blocks]
    lengths = [sum(document.values()) for document in documents]
    average = max(sum(lengths) / len(blocks), 1)
    frequency = Counter(word for document in documents for word in query & document.keys())
    scores = []
    numeric = {word for word in query if word[0].isdigit()}
    for block, counts, length in zip(blocks, documents, lengths):
        bm25 = 0.0
        for word in sorted(query & counts.keys()):
            df = frequency[word]
            idf = math.log1p((len(blocks) - df + .5) / (df + .5))
            normalization = 1.2 * (.25 + .75 * length / average)
            bm25 += idf * counts[word] * 2.2 / (counts[word] + normalization)
        if agent:
            bm25 += 1.35 * len(numeric & counts.keys())
            if block["kind"] == "table" and numeric & counts.keys():
                bm25 += 1.5
        scores.append((block, round(bm25, 8)))
    return sorted(scores, key=lambda entry: -entry[1])


def render(block):
    location = " / ".join(str(block.get(key, "")) for key in ("page", "label") if block.get(key))
    return f"[{block['bid']}] {location}\n{block['text']}"


def select(ranking, budget, max_blocks=None):
    chosen = []
    for block, _ in ranking:
        cost = len(render(block).encode("utf-8")) + 2
        if cost > budget:
            continue
        chosen.append(block)
        budget -= cost
        if max_blocks is not None and len(chosen) == max_blocks:
            break
    return chosen
