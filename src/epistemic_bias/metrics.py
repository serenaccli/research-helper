from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from .text import METHOD_LEXICON


@dataclass
class MetricResult:
    name: str
    value: float
    details: Dict[str, float]


def zscore(values: np.ndarray) -> np.ndarray:
    std = np.std(values)
    if std == 0 or np.isnan(std):
        return np.zeros_like(values, dtype=float)
    return (values - np.mean(values)) / std


def citation_homophily(adjacency: np.ndarray, communities: np.ndarray) -> MetricResult:
    total_edges = float(adjacency.sum())
    if total_edges == 0:
        return MetricResult("citation_homophily", 1.0, {"observed_within_rate": 0.0, "expected_within_rate": 0.0})

    same_comm = communities[:, None] == communities[None, :]
    within = float((adjacency * same_comm).sum())

    out_by_comm = pd.Series(adjacency.sum(axis=1)).groupby(communities).sum()
    in_by_comm = pd.Series(adjacency.sum(axis=0)).groupby(communities).sum()
    observed_rate = within / total_edges
    expected_rate = float(sum((out_by_comm[c] / total_edges) * (in_by_comm[c] / total_edges) for c in out_by_comm.index))
    ratio = observed_rate / expected_rate if expected_rate > 0 else 1.0
    return MetricResult(
        "citation_homophily",
        float(ratio),
        {
            "observed_within_rate": float(observed_rate),
            "expected_within_rate": float(expected_rate),
        },
    )


def community_method_monoculture(corpus: pd.DataFrame, communities: np.ndarray) -> tuple[MetricResult, pd.DataFrame]:
    method_cols = list(METHOD_LEXICON.keys())
    rows: List[Dict] = []
    scores: List[float] = []

    for community in sorted(set(communities.tolist())):
        subset = corpus.loc[communities == community, method_cols]
        counts = subset.sum(axis=0).to_numpy(dtype=float)
        total = counts.sum()
        if total <= 0:
            score = 0.0
            entropy = np.nan
        else:
            p = counts / total
            p = p[p > 0]
            entropy = float(-(p * np.log(p)).sum())
            score = float(1.0 - (entropy / np.log(len(method_cols))))
        scores.append(score)
        row = {
            "community": int(community),
            "size": int((communities == community).sum()),
            "methodological_monoculture": score,
            "method_entropy": entropy,
        }
        for col in method_cols:
            row[f"{col}_count"] = int(subset[col].sum())
        rows.append(row)

    community_frame = pd.DataFrame(rows).sort_values("community").reset_index(drop=True)
    global_score = float(np.mean(scores)) if scores else 0.0
    return MetricResult("methodological_monoculture", global_score, {"community_mean": global_score}), community_frame


def novelty_suppression(corpus: pd.DataFrame) -> MetricResult:
    frame = corpus[["semantic_novelty", "early_citations_2y", "publication_year", "text_length"]].copy()
    frame = frame.replace([np.inf, -np.inf], np.nan).dropna()
    if len(frame) < 10:
        return MetricResult("novelty_suppression", 0.0, {"beta_novelty": 0.0, "n_obs": float(len(frame))})

    y = zscore(np.log1p(frame["early_citations_2y"].to_numpy(dtype=float)))
    x = np.column_stack(
        [
            zscore(frame["semantic_novelty"].to_numpy(dtype=float)),
            zscore(frame["publication_year"].to_numpy(dtype=float)),
            zscore(frame["text_length"].to_numpy(dtype=float)),
        ]
    )
    model = LinearRegression()
    model.fit(x, y)
    beta_novelty = float(model.coef_[0])
    score = -beta_novelty
    return MetricResult(
        "novelty_suppression",
        score,
        {
            "beta_novelty": beta_novelty,
            "beta_year": float(model.coef_[1]),
            "beta_text_length": float(model.coef_[2]),
            "n_obs": float(len(frame)),
            "r_squared": float(model.score(x, y)),
        },
    )


def permutation_baseline_monoculture(corpus: pd.DataFrame, communities: np.ndarray, n_iter: int = 100) -> Dict[str, float]:
    observed, _ = community_method_monoculture(corpus, communities)
    permuted_scores = []
    for _ in range(n_iter):
        shuffled = np.random.permutation(communities)
        score, _ = community_method_monoculture(corpus, shuffled)
        permuted_scores.append(score.value)
    baseline = np.array(permuted_scores)
    return {
        "observed": observed.value,
        "permuted_mean": float(baseline.mean()),
        "permuted_std": float(baseline.std()),
        "z_score": float((observed.value - baseline.mean()) / baseline.std()) if baseline.std() > 0 else 0.0,
    }


def permutation_baseline_homophily(adjacency: np.ndarray, communities: np.ndarray, n_iter: int = 100) -> Dict[str, float]:
    """Null: community labels are exchangeable; shuffling breaks label–structure alignment."""
    observed = citation_homophily(adjacency, communities)
    permuted_scores = []
    for _ in range(n_iter):
        shuffled = np.random.permutation(communities)
        permuted_scores.append(citation_homophily(adjacency, shuffled).value)
    baseline = np.array(permuted_scores)
    return {
        "observed": observed.value,
        "permuted_mean": float(baseline.mean()),
        "permuted_std": float(baseline.std()),
        "z_score": float((observed.value - baseline.mean()) / baseline.std()) if baseline.std() > 0 else 0.0,
    }


def integrated_epistemic_structure(
    homophily_baseline: Dict[str, float],
    monoculture_baseline: Dict[str, float],
    novelty_suppression_value: float,
) -> Dict[str, object]:
    """Cross-metric summary: permutation z-scores plus a bounded novelty term for a single profile."""
    zh = float(homophily_baseline.get("z_score", 0.0))
    zm = float(monoculture_baseline.get("z_score", 0.0))
    # Novelty suppression has no null in this codebase; use a soft magnitude for comparability.
    zn = float(np.tanh(novelty_suppression_value))
    components = {"homophily_z": zh, "monoculture_z": zm, "novelty_suppression_tanh": zn}
    composite = float((zh + zm) / 2.0 + zn)
    return {
        "components": components,
        "composite_index": composite,
        "note": "homophily and monoculture z-scores are vs label-shuffle nulls; novelty term is tanh(score) without a null.",
    }
