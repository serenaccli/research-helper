from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


sns.set_theme(style="whitegrid")


def plot_community_sizes(community_metrics: pd.DataFrame, output_dir: Path) -> None:
    plt.figure(figsize=(8, 4.5))
    sns.barplot(data=community_metrics, x="community", y="size", color="#3B82F6")
    plt.title("Citation Community Sizes")
    plt.xlabel("Community")
    plt.ylabel("Papers")
    plt.tight_layout()
    plt.savefig(output_dir / "community_sizes.png", dpi=180)
    plt.close()


def plot_monoculture(community_metrics: pd.DataFrame, output_dir: Path) -> None:
    plt.figure(figsize=(8, 4.5))
    sns.barplot(data=community_metrics, x="community", y="methodological_monoculture", color="#EF4444")
    plt.title("Methodological Monoculture by Community")
    plt.xlabel("Community")
    plt.ylabel("Monoculture")
    plt.ylim(0, 1)
    plt.tight_layout()
    plt.savefig(output_dir / "methodological_monoculture.png", dpi=180)
    plt.close()


def plot_novelty_vs_citations(corpus: pd.DataFrame, output_dir: Path) -> None:
    plt.figure(figsize=(7, 5))
    sns.scatterplot(
        data=corpus,
        x="semantic_novelty",
        y="early_citations_2y",
        hue="community",
        palette="tab10",
        alpha=0.7,
        linewidth=0,
    )
    plt.title("Semantic Novelty vs Early Citation Uptake")
    plt.xlabel("Semantic novelty")
    plt.ylabel("Early citations (2 years)")
    plt.tight_layout()
    plt.savefig(output_dir / "novelty_vs_early_citations.png", dpi=180)
    plt.close()
