"""
Entity resolution - group similar products into master products.
Uses simple name similarity for MVP. Can be replaced with Dedupe.io later.
"""

import re
from collections import defaultdict


def _normalize_for_match(s: str) -> str:
    """Normalize product name for similarity comparison."""
    if not s:
        return ""
    s = s.lower().strip()
    s = re.sub(r"\s+", " ", s)
    # Remove common noise
    for noise in ["official", "by amazon", "by flipkart", "-", "|"]:
        s = s.replace(noise, " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _token_set_similarity(a: str, b: str) -> float:
    """Jaccard-like similarity on word tokens."""
    if not a or not b:
        return 0.0
    ta = set(a.split())
    tb = set(b.split())
    if not ta or not tb:
        return 0.0
    inter = len(ta & tb)
    union = len(ta | tb)
    return inter / union if union > 0 else 0.0


def _key_terms_overlap(a: str, b: str) -> bool:
    """Check if key terms (brand + model-like tokens) overlap significantly."""
    # Extract tokens that look like model numbers or brands (alphanumeric, 2+ chars)
    def tokens(s):
        return set(t for t in re.findall(r"[a-z0-9]{2,}", s.lower()) if len(t) >= 2)

    ta, tb = tokens(a), tokens(b)
    overlap = len(ta & tb) / max(len(ta), 1)
    return overlap >= 0.5


def cluster_products(rows: list[dict], similarity_threshold: float = 0.6) -> list[list[dict]]:
    """
    Group rows into clusters of the same product.
    Returns list of clusters; each cluster is a list of product dicts.
    """
    if not rows:
        return []

    clusters = []
    used = set()

    for i, r in enumerate(rows):
        if i in used:
            continue
        cluster = [r]
        used.add(i)
        name_i = r.get("name", "")
        norm_i = _normalize_for_match(name_i)

        for j, s in enumerate(rows):
            if j in used or i == j:
                continue
            name_j = s.get("name", "")
            norm_j = _normalize_for_match(name_j)

            sim = _token_set_similarity(norm_i, norm_j)
            key_match = _key_terms_overlap(norm_i, norm_j)

            if sim >= similarity_threshold or (sim >= 0.4 and key_match):
                cluster.append(s)
                used.add(j)

        clusters.append(cluster)

    return clusters


def pick_canonical_name(cluster: list[dict]) -> str:
    """Pick best name for the cluster (e.g. shortest clean name, or first)."""
    if not cluster:
        return ""
    # Prefer name with more structure (contains brand-like caps)
    def score(n):
        s = str(n).strip()
        # Prefer names that look like "Apple iPhone 15"
        if re.search(r"[A-Z][a-z]+\s+", s):
            return 2
        if len(s) < 80:
            return 1
        return 0

    best = max(cluster, key=lambda r: (score(r.get("name")), -len(str(r.get("name", "")))))
    from .cleaner import clean_product_name
    return clean_product_name(best.get("name", ""))
