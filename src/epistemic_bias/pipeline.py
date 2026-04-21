from __future__ import annotations

from pathlib import Path
import json
import re

import numpy as np
import pandas as pd

from .graph import build_internal_citation_graph, detect_communities, graph_statistics
from .metrics import (
    citation_homophily,
    community_method_monoculture,
    integrated_epistemic_structure,
    novelty_suppression,
    permutation_baseline_homophily,
    permutation_baseline_monoculture,
)
from .openalex import OpenAlexConfig, fetch_openalex_corpus
from .text import attach_method_features, build_text_representations, compute_semantic_novelty
from .visualization import plot_community_sizes, plot_monoculture, plot_novelty_vs_citations


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def run_pipeline(query: str, n_works: int, output_root: Path, random_seed: int = 42) -> Path:
    np.random.seed(random_seed)
    run_dir = output_root / slugify(query)
    figure_dir = run_dir / "figures"
    run_dir.mkdir(parents=True, exist_ok=True)
    figure_dir.mkdir(parents=True, exist_ok=True)

    corpus = fetch_openalex_corpus(OpenAlexConfig(query=query, max_works=n_works))
    corpus = attach_method_features(corpus)
    text_matrix, _ = build_text_representations(corpus)
    corpus["semantic_novelty"] = compute_semantic_novelty(corpus, text_matrix)
    corpus["text_length"] = corpus["text"].fillna("").str.split().str.len()

    adjacency, _ = build_internal_citation_graph(corpus)
    communities = detect_communities(adjacency)
    graph_frame = graph_statistics(adjacency, communities)
    corpus = pd.concat([corpus.reset_index(drop=True), graph_frame.reset_index(drop=True)], axis=1)

    homophily = citation_homophily(adjacency, communities)
    monoculture, community_metrics = community_method_monoculture(corpus, communities)
    suppression = novelty_suppression(corpus)
    monoculture_baseline = permutation_baseline_monoculture(corpus, communities)
    homophily_baseline = permutation_baseline_homophily(adjacency, communities)
    epistemic_profile = integrated_epistemic_structure(
        homophily_baseline, monoculture_baseline, suppression.value
    )

    corpus.to_csv(run_dir / "corpus.csv", index=False)
    corpus.to_csv(run_dir / "paper_metrics.csv", index=False)
    community_metrics.to_csv(run_dir / "community_metrics.csv", index=False)

    plot_community_sizes(community_metrics, figure_dir)
    plot_monoculture(community_metrics, figure_dir)
    plot_novelty_vs_citations(corpus, figure_dir)

    summary = {
        "query": query,
        "n_papers": int(len(corpus)),
        "n_internal_citations": int(adjacency.sum()),
        "n_communities": int(corpus["community"].nunique()),
        "metrics": {
            homophily.name: {"value": homophily.value, **homophily.details},
            monoculture.name: {"value": monoculture.value, **monoculture.details},
            suppression.name: {"value": suppression.value, **suppression.details},
        },
        "baselines": {
            "citation_homophily_permutation": homophily_baseline,
            "methodological_monoculture_permutation": monoculture_baseline,
        },
        "integrated_epistemic_structure": epistemic_profile,
        "interpretation": {
            "citation_homophily": "Values above 1 indicate stronger within-community citation than expected under random mixing.",
            "methodological_monoculture": "Values closer to 1 indicate a narrower distribution of method language within communities.",
            "novelty_suppression": "Positive values indicate novel papers receive weaker early citation uptake after simple controls.",
            "integrated_epistemic_structure": "Combines label-shuffle z-scores for homophily and monoculture with a bounded novelty term; interpret as a structural profile, not a causal effect.",
        },
    }

    with open(run_dir / "summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    return run_dir
