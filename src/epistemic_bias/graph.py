from __future__ import annotations

import math
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering


def build_internal_citation_graph(corpus: pd.DataFrame) -> Tuple[np.ndarray, List[Tuple[int, int]]]:
    id_to_idx = {paper_id: idx for idx, paper_id in enumerate(corpus["paper_id"])}
    n = len(corpus)
    adjacency = np.zeros((n, n), dtype=float)
    edges: List[Tuple[int, int]] = []
    for source_idx, refs in enumerate(corpus["referenced_works"]):
        for target_id in refs:
            target_idx = id_to_idx.get(target_id)
            if target_idx is None or target_idx == source_idx:
                continue
            adjacency[source_idx, target_idx] = 1.0
            edges.append((source_idx, target_idx))
    return adjacency, edges


def pagerank(adjacency: np.ndarray, damping: float = 0.85, max_iter: int = 200, tol: float = 1e-8) -> np.ndarray:
    n = adjacency.shape[0]
    if n == 0:
        return np.array([])
    out_degree = adjacency.sum(axis=1)
    transition = np.zeros_like(adjacency, dtype=float)
    for i in range(n):
        if out_degree[i] > 0:
            transition[i] = adjacency[i] / out_degree[i]
        else:
            transition[i] = 1.0 / n
    rank = np.full(n, 1.0 / n)
    teleport = np.full(n, 1.0 / n)
    for _ in range(max_iter):
        updated = (1.0 - damping) * teleport + damping * transition.T.dot(rank)
        if np.linalg.norm(updated - rank, ord=1) < tol:
            rank = updated
            break
        rank = updated
    return rank


def undirected_clustering_coefficients(adjacency: np.ndarray) -> np.ndarray:
    undirected = ((adjacency + adjacency.T) > 0).astype(int)
    n = undirected.shape[0]
    coefficients = np.zeros(n)
    for i in range(n):
        neighbors = np.where(undirected[i] > 0)[0]
        k = len(neighbors)
        if k < 2:
            continue
        subgraph = undirected[np.ix_(neighbors, neighbors)]
        links = subgraph.sum() / 2
        coefficients[i] = float((2 * links) / (k * (k - 1)))
    return coefficients


def detect_communities(adjacency: np.ndarray) -> np.ndarray:
    n = adjacency.shape[0]
    if n == 0:
        return np.array([], dtype=int)
    if n < 6 or adjacency.sum() == 0:
        return np.zeros(n, dtype=int)
    n_clusters = int(max(2, min(8, round(math.sqrt(n / 25)) + 1)))
    n_clusters = min(n_clusters, n - 1)
    citation_profiles = np.concatenate([adjacency, adjacency.T], axis=1)
    model = AgglomerativeClustering(n_clusters=n_clusters, metric="euclidean", linkage="ward")
    labels = model.fit_predict(citation_profiles)
    return labels.astype(int)


def graph_statistics(adjacency: np.ndarray, communities: np.ndarray) -> pd.DataFrame:
    indegree = adjacency.sum(axis=0)
    outdegree = adjacency.sum(axis=1)
    pr = pagerank(adjacency)
    clustering = undirected_clustering_coefficients(adjacency)
    return pd.DataFrame(
        {
            "internal_indegree": indegree,
            "internal_outdegree": outdegree,
            "pagerank": pr,
            "clustering_coefficient": clustering,
            "community": communities,
        }
    )
