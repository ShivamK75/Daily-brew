"""BM25 keyword retrieval over KB entries, written by hand (no library) so
every step is explainable.

BM25 score of entry d for query q:
    sum over query terms t of  IDF(t) * tf(t,d) * (k1 + 1) / (tf(t,d) + k1 * (1 - b + b * len(d) / avg_len))

- tf:  how often the term appears in the entry
- IDF: rare terms (e.g. "pregnancy") count more than common ones (e.g. "coffee")
- the length part stops long entries winning just because they are long
"""
import math
import re
from collections import Counter

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "be", "to", "of", "in", "on", "for", "and",
    "or", "it", "i", "my", "me", "you", "your", "do", "does", "can", "how", "what",
    "with", "at", "this", "that", "have", "has", "any", "from", "by", "as", "we", "our",
    "there", "should", "will", "much", "many", "after", "one", "get",
}


# Small synonym map, applied to both KB text and questions. Added after testing showed
# "cold brew kitne din chalega fridge mein?" missed kb-001 (the 7-day rule): Hinglish
# words matched nothing, and "fridge" didn't match "refrigerated".
SYNONYMS = {
    "refrigerated": "fridge", "refrigerate": "fridge", "refrigerator": "fridge",
    "din": "day", "chalega": "last", "kitne": "long", "khula": "opened", "kholne": "opened",
    "banate": "make", "banaye": "make", "banau": "make", "kaise": "how",
    "rakhe": "store", "rakhna": "store", "garbhavastha": "pregnancy",
    "opening": "opened", "open": "opened",
}


def tokenize(text):
    tokens = []
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        word = SYNONYMS.get(word, word)
        if word in STOPWORDS:
            continue
        # very light stemming so "conditions" matches "condition"
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        tokens.append(word)
    return tokens


class BM25:
    def __init__(self, entries, k1=1.5, b=0.75):
        self.entries = entries
        self.k1, self.b = k1, b
        self.docs = [tokenize(e["topic"] + " " + e["text"]) for e in entries]
        self.tfs = [Counter(d) for d in self.docs]
        self.avg_len = sum(len(d) for d in self.docs) / len(self.docs)
        n = len(self.docs)
        df = Counter(t for d in self.docs for t in set(d))
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def score(self, query_tokens, i):
        tf, length = self.tfs[i], len(self.docs[i])
        s = 0.0
        for t in query_tokens:
            if t not in tf:
                continue
            f = tf[t]
            s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * length / self.avg_len))
        return s

    def search(self, query, top_k=3):
        """Returns up to top_k (entry, score) pairs with score > 0, best first."""
        q = tokenize(query)
        scored = [(self.entries[i], self.score(q, i)) for i in range(len(self.entries))]
        scored = [x for x in scored if x[1] > 0]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]
