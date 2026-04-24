"""
Entity resolution using SBERT (Sentence-BERT).
Groups product titles with similarity > 0.9 — e.g.:
  "Apple iPhone 15 (128 GB) - Blue"  (Amazon)
  "iPhone 15 128GB Blue Mobile"      (Croma)
  → Same product, compare side-by-side

Usage:
  pip install sentence-transformers
  python -c "
  from entity_resolution import cluster_products
  products = [
    {'name': 'Apple iPhone 15 (128 GB) - Blue', 'platform': 'Amazon', 'price': 79999, 'url': '...'},
    {'name': 'iPhone 15 128GB Blue Mobile', 'platform': 'Croma', 'price': 78999, 'url': '...'},
  ]
  groups = cluster_products(products, threshold=0.9)
  "
"""


def cluster_products(products: list[dict], threshold: float = 0.9) -> list[list[dict]]:
    """Group products by SBERT similarity. Returns list of clusters."""
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        raise ImportError("Run: pip install sentence-transformers")

    if not products:
        return []
    if len(products) == 1:
        return [products]

    model = SentenceTransformer("all-MiniLM-L6-v2")
    names = [p.get("name", "") for p in products]
    embeddings = model.encode(names, convert_to_tensor=False)

    import numpy as np

    def cosine_sim(a, b):
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))

    parent = list(range(len(products)))

    def find(i):
        if parent[i] != i:
            parent[i] = find(parent[i])
        return parent[i]

    def union(i, j):
        parent[find(i)] = find(j)

    for i in range(len(products)):
        for j in range(i + 1, len(products)):
            if cosine_sim(embeddings[i], embeddings[j]) >= threshold:
                union(i, j)

    clusters: dict[int, list] = {}
    for i in range(len(products)):
        r = find(i)
        if r not in clusters:
            clusters[r] = []
        clusters[r].append(products[i])

    return list(clusters.values())
