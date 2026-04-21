from __future__ import annotations

import ast
import shutil
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


sns.set_theme(style="whitegrid")


def _safe_literal_list(value) -> List[str]:
    if isinstance(value, list):
        return value
    if not isinstance(value, str) or not value.strip():
        return []
    try:
        parsed = ast.literal_eval(value)
        return parsed if isinstance(parsed, list) else []
    except (ValueError, SyntaxError):
        return []


def _clean_text(value, fallback: str = "") -> str:
    if value is None:
        return fallback
    if isinstance(value, float) and pd.isna(value):
        return fallback
    text = str(value).strip()
    if text.lower() == "nan":
        return fallback
    return text


def _zscore(series: pd.Series) -> pd.Series:
    std = series.std()
    if std == 0 or pd.isna(std):
        return pd.Series(np.zeros(len(series)), index=series.index)
    return (series - series.mean()) / std


def _top_items(series: pd.Series, limit: int = 3) -> str:
    values = (
        series.fillna("")
        .astype(str)
        .str.split(";")
        .explode()
        .str.strip()
    )
    values = values[values != ""]
    if values.empty:
        return "No strong signal"
    return ", ".join(values.value_counts().head(limit).index.tolist())


@dataclass
class CorpusBundle:
    slug: str
    path: Path
    summary: Dict
    papers: pd.DataFrame
    communities: pd.DataFrame
    community_flow: pd.DataFrame
    blind_spots: pd.DataFrame
    under_recognized: pd.DataFrame
    foundational_list: pd.DataFrame
    bridge_list: pd.DataFrame
    novel_list: pd.DataFrame
    warnings: List[str]
    metrics_cards: List[Dict[str, str]]
    community_profiles: List[Dict[str, str]]
    connected_papers: List[Dict[str, str]]
    corpus_headlines: List[str]
    student_missions: List[Dict[str, str]]
    starter_kit: List[Dict[str, str]]
    opportunity_radar: List[Dict[str, str]]

    def paper_by_index(self, paper_index: int) -> Optional[Dict]:
        match = self.papers.loc[self.papers["paper_index"] == paper_index]
        if match.empty:
            return None
        row = match.iloc[0].to_dict()
        row["reference_count"] = len(_safe_literal_list(row.get("referenced_works")))
        row["abstract"] = _clean_text(row.get("abstract"))
        if not row["abstract"]:
            row["abstract"] = "No abstract was available from the source record. Use the title, venue, concepts, and neighboring papers as context."
        row["community_profile"] = next(
            (profile for profile in self.community_profiles if profile["community"] == row.get("community")),
            None,
        )
        return row


class CorpusRepository:
    def __init__(self, outputs_root: Path):
        self.outputs_root = outputs_root
        self._cache: Dict[str, CorpusBundle] = {}

    def list_corpora(self) -> List[Dict]:
        if not self.outputs_root.exists():
            return []
        corpora = []
        for directory in sorted([p for p in self.outputs_root.iterdir() if p.is_dir()]):
            summary_path = directory / "summary.json"
            if not summary_path.exists():
                continue
            summary = pd.read_json(summary_path, typ="series").to_dict()
            corpora.append(
                {
                    "slug": directory.name,
                    "label": summary.get("query", directory.name),
                    "n_papers": summary.get("n_papers", 0),
                    "n_communities": summary.get("n_communities", 0),
                    "citation_homophily": round(summary.get("metrics", {}).get("citation_homophily", {}).get("value", 0), 2),
                }
            )
        return corpora

    def load(self, slug: str) -> Optional[CorpusBundle]:
        if slug in self._cache:
            return self._cache[slug]

        directory = self.outputs_root / slug
        summary_path = directory / "summary.json"
        papers_path = directory / "paper_metrics.csv"
        communities_path = directory / "community_metrics.csv"
        if not summary_path.exists() or not papers_path.exists() or not communities_path.exists():
            return None

        summary = pd.read_json(summary_path, typ="series").to_dict()
        papers = pd.read_csv(papers_path)
        communities = pd.read_csv(communities_path)
        bundle = self._build_bundle(slug, directory, summary, papers, communities)
        self._cache[slug] = bundle
        return bundle

    def delete(self, slug: str) -> bool:
        directory = self.outputs_root / slug
        if not directory.exists() or not directory.is_dir():
            return False
        try:
            shutil.rmtree(directory)
            self._cache.pop(slug, None)
            return True
        except OSError:
            return False

    def _build_bundle(self, slug: str, path: Path, summary: Dict, papers: pd.DataFrame, communities: pd.DataFrame) -> CorpusBundle:
        papers = papers.copy()
        papers["paper_index"] = np.arange(len(papers))
        papers["referenced_works"] = papers["referenced_works"].map(_safe_literal_list)
        papers["venue"] = papers["venue"].map(lambda value: _clean_text(value, "Unknown venue"))
        papers["authors"] = papers["authors"].map(lambda value: _clean_text(value, "Unknown authors"))
        papers["abstract"] = papers["abstract"].map(lambda value: _clean_text(value, ""))
        papers["concepts"] = papers["concepts"].map(lambda value: _clean_text(value, ""))
        papers["community"] = papers["community"].fillna(-1).astype(int)

        flow = self._community_flow(papers)
        community_profiles = self._community_profiles(papers, communities, flow)
        blind_spots = self._blind_spots(papers, communities, flow)
        under_recognized = self._under_recognized(papers)
        foundational_list = self._foundational_reading_list(papers)
        bridge_list = self._bridge_reading_list(papers, flow)
        novel_list = self._novel_reading_list(papers)
        warnings = self._literature_review_warnings(papers, communities, flow)
        metrics_cards = self._metrics_cards(summary)
        connected_papers = self._connected_papers(papers)
        corpus_headlines = self._corpus_headlines(summary, community_profiles, warnings)
        student_missions = self._student_missions(summary, community_profiles, warnings)
        starter_kit = self._starter_kit(foundational_list, bridge_list, novel_list)
        opportunity_radar = self._opportunity_radar(community_profiles, under_recognized, papers)

        return CorpusBundle(
            slug=slug,
            path=path,
            summary=summary,
            papers=papers,
            communities=communities,
            community_flow=flow,
            blind_spots=blind_spots,
            under_recognized=under_recognized,
            foundational_list=foundational_list,
            bridge_list=bridge_list,
            novel_list=novel_list,
            warnings=warnings,
            metrics_cards=metrics_cards,
            community_profiles=community_profiles,
            connected_papers=connected_papers,
            corpus_headlines=corpus_headlines,
            student_missions=student_missions,
            starter_kit=starter_kit,
            opportunity_radar=opportunity_radar,
        )

    def _community_flow(self, papers: pd.DataFrame) -> pd.DataFrame:
        id_to_community = papers.set_index("paper_id")["community"].to_dict()
        communities = sorted(papers["community"].unique().tolist())
        flow = pd.DataFrame(0, index=communities, columns=communities, dtype=int)
        outward_counts = np.zeros(len(papers), dtype=int)
        within_rates = np.zeros(len(papers), dtype=float)
        bridge_scores = np.zeros(len(papers), dtype=float)

        for idx, row in papers.iterrows():
            source_comm = row["community"]
            targets = [id_to_community.get(ref) for ref in row["referenced_works"] if ref in id_to_community]
            if not targets:
                continue
            target_series = pd.Series(targets)
            for target_comm, count in target_series.value_counts().items():
                flow.loc[source_comm, int(target_comm)] += int(count)
            outward_counts[idx] = len(targets)
            within = int((target_series == source_comm).sum())
            within_rates[idx] = within / len(targets)
            bridge_scores[idx] = target_series.nunique() / len(flow.index)

        papers["internal_reference_count"] = outward_counts
        papers["within_community_reference_rate"] = within_rates
        papers["bridge_score"] = bridge_scores
        return flow

    def _blind_spots(self, papers: pd.DataFrame, communities: pd.DataFrame, flow: pd.DataFrame) -> pd.DataFrame:
        rows = []
        flow_totals = flow.sum(axis=1).replace(0, np.nan)
        within_rates = (pd.Series(np.diag(flow), index=flow.index) / flow_totals).fillna(0.0)
        for _, row in communities.iterrows():
            community = int(row["community"])
            subset = papers[papers["community"] == community]
            rows.append(
                {
                    "community": community,
                    "size": int(row["size"]),
                    "inward_citation_rate": round(float(within_rates.get(community, 0.0)), 3),
                    "methodological_monoculture": round(float(row["methodological_monoculture"]), 3),
                    "avg_novelty": round(float(subset["semantic_novelty"].mean()), 3) if not subset.empty else 0.0,
                    "top_venues": _top_items(subset["venue"]),
                    "signal": self._community_signal(within_rates.get(community, 0.0), row["methodological_monoculture"]),
                }
            )
        return pd.DataFrame(rows).sort_values(["inward_citation_rate", "methodological_monoculture"], ascending=False)

    def _community_profiles(self, papers: pd.DataFrame, communities: pd.DataFrame, flow: pd.DataFrame) -> List[Dict[str, str]]:
        profiles: List[Dict[str, str]] = []
        flow_totals = flow.sum(axis=1).replace(0, np.nan)
        within_rates = (pd.Series(np.diag(flow), index=flow.index) / flow_totals).fillna(0.0)
        method_cols = [
            "machine_learning",
            "statistical_inference",
            "experimental_clinical",
            "observational_survey",
            "simulation_computational",
        ]
        method_names = {
            "machine_learning": "machine learning",
            "statistical_inference": "statistical inference",
            "experimental_clinical": "experimental or clinical work",
            "observational_survey": "observational or survey work",
            "simulation_computational": "simulation and computational modeling",
        }

        for _, community_row in communities.sort_values("community").iterrows():
            community = int(community_row["community"])
            subset = papers[papers["community"] == community].copy()
            if subset.empty:
                continue
            top_concepts = _top_items(subset["concepts"], limit=4)
            top_venues = _top_items(subset["venue"], limit=3)
            top_methods = subset[method_cols].sum().sort_values(ascending=False)
            dominant_method_key = top_methods.index[0] if top_methods.iloc[0] > 0 else None
            dominant_method = method_names.get(dominant_method_key, "mixed methods")
            representative = subset.sort_values(["pagerank", "cited_by_count"], ascending=False).iloc[0]
            label = self._community_label(subset, top_concepts)
            profiles.append(
                {
                    "community": community,
                    "label": label,
                    "size": int(len(subset)),
                    "dominant_method": dominant_method,
                    "top_concepts": top_concepts,
                    "top_venues": top_venues,
                    "inward_citation_rate": float(within_rates.get(community, 0.0)),
                    "methodological_monoculture": float(community_row["methodological_monoculture"]),
                    "representative_title": representative["title"],
                    "representative_paper_index": int(representative["paper_index"]),
                    "summary": self._community_summary(label, top_concepts, dominant_method, within_rates.get(community, 0.0)),
                }
            )
        return profiles

    def _community_label(self, subset: pd.DataFrame, top_concepts: str) -> str:
        concept_text = top_concepts.lower()
        title_blob = " ".join(subset["title"].head(20).astype(str).str.lower().tolist())
        if "urban heat island" in concept_text or "urban heat island" in title_blob:
            return "Urban heat island core"
        if "remote sensing" in concept_text or "satellite" in title_blob:
            return "Remote sensing and mapping"
        if "policy" in concept_text or "adaptation" in title_blob or "planning" in title_blob:
            return "Planning and policy responses"
        if "machine learning" in concept_text:
            return "Machine learning methods"
        if "health" in concept_text:
            return "Health and applied impacts"
        return "Mixed subfield cluster"

    def _community_summary(self, label: str, top_concepts: str, dominant_method: str, inward_rate: float) -> str:
        openness = "mostly cites within itself" if inward_rate >= 0.6 else "still exchanges citations with nearby communities"
        return f"{label} centers on {top_concepts.lower()} and leans on {dominant_method}; it {openness}."

    def _community_signal(self, inward_rate: float, monoculture: float) -> str:
        if inward_rate >= 0.65 and monoculture >= 0.25:
            return "Strong closure risk"
        if inward_rate >= 0.55 or monoculture >= 0.22:
            return "Watch closely"
        return "More plural"

    def _under_recognized(self, papers: pd.DataFrame) -> pd.DataFrame:
        frame = papers.copy()
        frame["recognition_gap"] = _zscore(frame["semantic_novelty"]) - _zscore(np.log1p(frame["early_citations_2y"]))
        frame["explanation"] = np.where(
            frame["recognition_gap"] > frame["recognition_gap"].median(),
            "High novelty relative to early uptake",
            "Closer to expected uptake",
        )
        cols = ["paper_index", "title", "publication_year", "community", "semantic_novelty", "early_citations_2y", "recognition_gap", "venue", "explanation"]
        return frame.sort_values("recognition_gap", ascending=False)[cols].head(15)

    def _foundational_reading_list(self, papers: pd.DataFrame) -> pd.DataFrame:
        frame = papers.copy()
        frame["foundational_score"] = 0.6 * _zscore(np.log1p(frame["cited_by_count"])) + 0.4 * _zscore(frame["pagerank"])
        cols = ["paper_index", "title", "publication_year", "community", "venue", "cited_by_count", "pagerank", "foundational_score"]
        return frame.sort_values("foundational_score", ascending=False)[cols].head(10)

    def _bridge_reading_list(self, papers: pd.DataFrame, flow: pd.DataFrame) -> pd.DataFrame:
        frame = papers.copy()
        frame["bridge_rank"] = 0.7 * frame["bridge_score"] + 0.3 * (1 - frame["within_community_reference_rate"])
        cols = ["paper_index", "title", "publication_year", "community", "venue", "bridge_score", "within_community_reference_rate", "bridge_rank"]
        return frame.sort_values("bridge_rank", ascending=False)[cols].head(10)

    def _novel_reading_list(self, papers: pd.DataFrame) -> pd.DataFrame:
        frame = papers.copy()
        frame["novel_reader_score"] = 0.75 * _zscore(frame["semantic_novelty"]) + 0.25 * _zscore(np.log1p(frame["cited_by_count"]))
        cols = ["paper_index", "title", "publication_year", "community", "venue", "semantic_novelty", "early_citations_2y", "novel_reader_score"]
        return frame.sort_values("novel_reader_score", ascending=False)[cols].head(10)

    def _literature_review_warnings(self, papers: pd.DataFrame, communities: pd.DataFrame, flow: pd.DataFrame) -> List[str]:
        warnings: List[str] = []
        community_shares = papers["community"].value_counts(normalize=True)
        if not community_shares.empty and community_shares.iloc[0] > 0.6:
            warnings.append(
                f"Community {int(community_shares.index[0])} contains {community_shares.iloc[0]:.0%} of the corpus, so a literature review built from top hits alone may overrepresent one cluster."
            )
        high_mono = communities.sort_values("methodological_monoculture", ascending=False).iloc[0]
        if float(high_mono["methodological_monoculture"]) > 0.25:
            warnings.append(
                f"Community {int(high_mono['community'])} shows relatively high methodological concentration, so students should sample papers from other communities before concluding the field is methodologically settled."
            )
        cross_share = 1.0 - (np.trace(flow.to_numpy()) / max(flow.to_numpy().sum(), 1))
        if cross_share < 0.45:
            warnings.append(
                "Cross-community citation is limited in this corpus, which suggests that reading only the most cited papers may miss neighboring perspectives."
            )
        if not warnings:
            warnings.append("This corpus looks relatively mixed, but students should still read across communities, venues, and years.")
        return warnings

    def _metrics_cards(self, summary: Dict) -> List[Dict[str, str]]:
        metrics = summary.get("metrics", {})
        return [
            {
                "label": "Citation homophily",
                "value": f"{metrics.get('citation_homophily', {}).get('value', 0):.2f}",
                "hint": "Above 1 means communities cite inward more than random mixing would suggest.",
            },
            {
                "label": "Method monoculture",
                "value": f"{metrics.get('methodological_monoculture', {}).get('value', 0):.2f}",
                "hint": "Closer to 1 means narrower method language concentration.",
            },
            {
                "label": "Novelty suppression",
                "value": f"{metrics.get('novelty_suppression', {}).get('value', 0):.2f}",
                "hint": "Positive would mean novel papers underperform early; negative means novelty is not being punished here.",
            },
            {
                "label": "Corpus size",
                "value": str(summary.get("n_papers", 0)),
                "hint": "Number of papers in the current bounded corpus.",
            },
        ]

    def _corpus_headlines(self, summary: Dict, community_profiles: List[Dict[str, str]], warnings: List[str]) -> List[str]:
        headlines: List[str] = []
        if community_profiles:
            largest = max(community_profiles, key=lambda item: item["size"])
            headlines.append(
                f"The largest cluster is {largest['label']}, with {largest['size']} papers shaping much of this corpus."
            )
            inward = max(community_profiles, key=lambda item: item["inward_citation_rate"])
            headlines.append(
                f"The most inward-looking cluster is {inward['label']}, which cites within itself at a rate of {inward['inward_citation_rate']:.0%}."
            )
        novelty_score = summary.get("metrics", {}).get("novelty_suppression", {}).get("value", 0)
        if novelty_score > 0:
            headlines.append("This corpus shows some evidence that novel papers struggle to get early traction.")
        else:
            headlines.append("Novelty does not appear to be strongly punished in early uptake for this corpus.")
        if warnings:
            headlines.append(warnings[0])
        return headlines[:4]

    def _student_missions(self, summary: Dict, community_profiles: List[Dict[str, str]], warnings: List[str]) -> List[Dict[str, str]]:
        missions: List[Dict[str, str]] = []
        if community_profiles:
            largest = max(community_profiles, key=lambda item: item["size"])
            missions.append(
                {
                    "title": "Orient yourself",
                    "detail": f"Start in {largest['label']} because it is the largest cluster and gives you the field's default language.",
                }
            )
            bridge = min(community_profiles, key=lambda item: item["inward_citation_rate"])
            missions.append(
                {
                    "title": "Read across boundaries",
                    "detail": f"Use {bridge['label']} to see how this field connects to neighboring approaches.",
                }
            )
        missions.append(
            {
                "title": "Test the mainstream view",
                "detail": "After the foundational papers, read a bridge paper and a novel outlier so your literature review does not inherit one cluster's assumptions.",
            }
        )
        if warnings:
            missions.append(
                {
                    "title": "Watch for blind spots",
                    "detail": warnings[0],
                }
            )
        return missions[:4]

    def _starter_kit(self, foundational_list: pd.DataFrame, bridge_list: pd.DataFrame, novel_list: pd.DataFrame) -> List[Dict[str, str]]:
        picks: List[Dict[str, str]] = []
        sources = [
            ("Foundation", "Build baseline knowledge from the most central work.", foundational_list.head(3)),
            ("Bridge", "See how ideas move between communities.", bridge_list.head(2)),
            ("Outlier", "Challenge the dominant storyline with novel work.", novel_list.head(2)),
        ]
        for stage, rationale, frame in sources:
            for _, row in frame.iterrows():
                picks.append(
                    {
                        "stage": stage,
                        "rationale": rationale,
                        "paper_index": int(row["paper_index"]),
                        "title": str(row["title"]),
                        "publication_year": int(row["publication_year"]),
                        "community": int(row["community"]),
                        "venue": _clean_text(row.get("venue"), "Unknown venue"),
                    }
                )
        return picks

    def _opportunity_radar(self, community_profiles: List[Dict[str, str]], under_recognized: pd.DataFrame, papers: pd.DataFrame) -> List[Dict[str, str]]:
        radar: List[Dict[str, str]] = []
        if community_profiles:
            insular = max(community_profiles, key=lambda item: item["inward_citation_rate"])
            radar.append(
                {
                    "title": f"Probe {insular['label']}",
                    "detail": f"This cluster is unusually inward-looking. Ask whether its key assumptions are being recycled without enough cross-community challenge.",
                    "tag": "Community signal",
                }
            )
        if not under_recognized.empty:
            row = under_recognized.iloc[0]
            radar.append(
                {
                    "title": f"Revisit: {row['title']}",
                    "detail": "This paper looks more novel than its early uptake would suggest. It may be worth checking whether it represents an overlooked direction.",
                    "tag": "Novelty lead",
                }
            )
        bridge_candidates = papers.sort_values(["bridge_score", "semantic_novelty"], ascending=False).head(1)
        if not bridge_candidates.empty:
            row = bridge_candidates.iloc[0]
            radar.append(
                {
                    "title": f"Bridge-builder: {row['title']}",
                    "detail": "This paper appears to connect communities. It is a good anchor for understanding how subfields talk to each other.",
                    "tag": "Connection",
                }
            )
        if community_profiles:
            method_heavy = max(community_profiles, key=lambda item: item["methodological_monoculture"])
            radar.append(
                {
                    "title": f"Test method diversity in {method_heavy['label']}",
                    "detail": f"This cluster leans hardest toward one method style. A useful project would compare whether alternative methods are under-cited or simply absent.",
                    "tag": "Method question",
                }
            )
        return radar[:4]

    def _connected_papers(self, papers: pd.DataFrame) -> List[Dict[str, str]]:
        frame = papers.copy()
        frame["network_visibility"] = (
            0.45 * _zscore(np.log1p(frame["internal_indegree"]))
            + 0.25 * _zscore(np.log1p(frame["internal_outdegree"]))
            + 0.2 * _zscore(frame["bridge_score"])
            + 0.1 * _zscore(frame["pagerank"])
        )
        top = frame.sort_values("network_visibility", ascending=False).head(16)
        records = []
        method_cols = [
            "machine_learning",
            "statistical_inference",
            "experimental_clinical",
            "observational_survey",
            "simulation_computational",
        ]
        method_names = {
            "machine_learning": "Machine learning",
            "statistical_inference": "Statistical inference",
            "experimental_clinical": "Experimental/clinical",
            "observational_survey": "Observational/survey",
            "simulation_computational": "Simulation/computational",
        }
        for _, row in top.iterrows():
            dominant_method_key = row[method_cols].astype(float).idxmax()
            dominant_method_value = int(row[dominant_method_key])
            records.append(
                {
                    "paper_index": int(row["paper_index"]),
                    "title": str(row["title"]),
                    "community": int(row["community"]),
                    "publication_year": int(row["publication_year"]),
                    "venue": _clean_text(row.get("venue"), "Unknown venue"),
                    "network_visibility": float(row["network_visibility"]),
                    "internal_indegree": int(row["internal_indegree"]),
                    "internal_outdegree": int(row["internal_outdegree"]),
                    "bridge_score": float(row["bridge_score"]),
                    "method_signal_total": int(row.get("method_signal_total", 0)),
                    "dominant_method": (
                        f"{method_names[dominant_method_key]} ({dominant_method_value})"
                        if dominant_method_value > 0
                        else "No strong method signal"
                    ),
                }
            )
        return records


def render_community_map(corpus: CorpusBundle) -> BytesIO:
    flow = corpus.community_flow.astype(float)
    display_flow = np.log1p(flow)
    labels = [f"C{int(label)}" for label in flow.columns]
    mask = flow == 0

    figure, axis = plt.subplots(figsize=(9.8, 4.6))
    sns.heatmap(
        display_flow,
        mask=mask,
        annot=False,
        fmt="g",
        cmap="Greys",
        linewidths=0.6,
        linecolor="#d8cfc0",
        cbar_kws={"label": "log(1 + citations)", "shrink": 0.78, "pad": 0.02},
        xticklabels=labels,
        yticklabels=labels,
        ax=axis,
    )
    axis.set_title(
        f"Community Citation Map: {corpus.summary.get('query', corpus.slug)}",
        fontsize=12,
        pad=10,
    )
    axis.set_xlabel("Cited community")
    axis.set_ylabel("Citing community")
    axis.tick_params(axis="both", labelsize=9)
    figure.tight_layout()
    buffer = BytesIO()
    figure.savefig(buffer, format="png", dpi=180)
    plt.close(figure)
    buffer.seek(0)
    return buffer


def render_citation_network(corpus: CorpusBundle) -> BytesIO:
    papers = corpus.papers.copy()
    flow = corpus.community_flow
    n = len(papers)
    if n == 0:
        figure, axis = plt.subplots(figsize=(9.8, 5.2))
        axis.text(0.5, 0.5, "No papers available for this corpus.", ha="center", va="center")
        axis.axis("off")
        buffer = BytesIO()
        figure.savefig(buffer, format="png", dpi=180)
        plt.close(figure)
        buffer.seek(0)
        return buffer

    community_ids = sorted(papers["community"].unique().tolist())
    community_angles = np.linspace(0, 2 * np.pi, num=max(len(community_ids), 1), endpoint=False)
    community_centers = {
        community: (2.6 * np.cos(angle), 2.6 * np.sin(angle))
        for community, angle in zip(community_ids, community_angles)
    }

    rng = np.random.default_rng(42)
    x = np.zeros(n)
    y = np.zeros(n)
    for community in community_ids:
        idx = papers.index[papers["community"] == community].to_numpy()
        if len(idx) == 0:
            continue
        cx, cy = community_centers[community]
        jitter = rng.normal(loc=0.0, scale=0.35, size=(len(idx), 2))
        x[idx] = cx + jitter[:, 0]
        y[idx] = cy + jitter[:, 1]

    id_to_index = papers.reset_index().set_index("paper_id")["index"].to_dict()
    top_node_idx = papers.sort_values(["internal_indegree", "bridge_score"], ascending=False).head(80).index.tolist()
    top_node_set = set(top_node_idx)

    figure, axis = plt.subplots(figsize=(9.8, 5.8))
    axis.set_facecolor("#fffdf9")
    community_palette = sns.color_palette("Set2", n_colors=max(len(community_ids), 1))
    community_to_color = {community: community_palette[i] for i, community in enumerate(community_ids)}

    edge_rows = []
    for source_idx, row in papers.iterrows():
        if source_idx not in top_node_set:
            continue
        for target_id in row["referenced_works"]:
            target_idx = id_to_index.get(target_id)
            if target_idx is None or target_idx == source_idx or target_idx not in top_node_set:
                continue
            edge_rows.append((source_idx, target_idx))

    for source_idx, target_idx in edge_rows[:900]:
        source_comm = int(papers.iloc[source_idx]["community"])
        target_comm = int(papers.iloc[target_idx]["community"])
        edge_color = "#c6c0b3" if source_comm == target_comm else "#b9cadf"
        axis.plot(
            [x[source_idx], x[target_idx]],
            [y[source_idx], y[target_idx]],
            color=edge_color,
            linewidth=0.8,
            alpha=0.24,
            zorder=1,
        )

    node_sizes = 22 + 62 * (papers["internal_indegree"] / max(papers["internal_indegree"].max(), 1))
    for community in community_ids:
        subset = papers[papers["community"] == community]
        subset_idx = subset.index.to_numpy()
        axis.scatter(
            x[subset_idx],
            y[subset_idx],
            s=node_sizes.iloc[subset_idx],
            color=community_to_color[community],
            edgecolors="#2b2b2b",
            linewidths=0.25,
            alpha=0.92,
            label=f"C{community}",
            zorder=2,
        )

    label_paper_indices = [int(row["paper_index"]) for row in corpus.connected_papers[:16]]
    labeled = papers[papers["paper_index"].isin(label_paper_indices)].copy()
    labeled = labeled.sort_values(["bridge_score", "internal_indegree"], ascending=False).reset_index()

    for order, paper in labeled.iterrows():
        idx = int(paper["index"])
        offset_x = 0.035 if order % 2 == 0 else -0.045
        offset_y = 0.035 + (0.008 * (order % 3))
        axis.text(
            x[idx] + offset_x,
            y[idx] + offset_y,
            str(paper["paper_index"]),
            fontsize=8,
            color="#2d2a26",
            zorder=3,
            bbox={"facecolor": "#fffdf9", "edgecolor": "none", "alpha": 0.72, "pad": 0.25},
        )

    x_margin = 0.45
    y_margin = 0.45
    axis.set_xlim(float(np.min(x) - x_margin), float(np.max(x) + x_margin))
    axis.set_ylim(float(np.min(y) - y_margin), float(np.max(y) + y_margin))

    axis.set_title(f"Citation Network: {corpus.summary.get('query', corpus.slug)}", fontsize=12, pad=10)
    axis.text(
        0.01,
        0.01,
        "Labels are shown for connected papers in the list below.",
        transform=axis.transAxes,
        fontsize=8,
        color="#5f5a52",
    )
    axis.axis("off")
    axis.legend(loc="upper right", frameon=True, fontsize=8, title="Community", title_fontsize=8)
    figure.tight_layout()
    buffer = BytesIO()
    figure.savefig(buffer, format="png", dpi=180)
    plt.close(figure)
    buffer.seek(0)
    return buffer


def citation_network_payload(corpus: CorpusBundle, max_edges: int = 4500) -> Dict:
    papers = corpus.papers.copy().reset_index(drop=True)
    n = len(papers)
    if n == 0:
        return {"nodes": [], "edges": [], "query": corpus.summary.get("query", corpus.slug)}

    community_ids = sorted(papers["community"].unique().tolist())
    community_angles = np.linspace(0, 2 * np.pi, num=max(len(community_ids), 1), endpoint=False)
    community_centers = {
        community: (2.6 * np.cos(angle), 2.6 * np.sin(angle))
        for community, angle in zip(community_ids, community_angles)
    }

    rng = np.random.default_rng(42)
    x = np.zeros(n)
    y = np.zeros(n)
    for community in community_ids:
        idx = papers.index[papers["community"] == community].to_numpy()
        if len(idx) == 0:
            continue
        cx, cy = community_centers[community]
        jitter = rng.normal(loc=0.0, scale=0.35, size=(len(idx), 2))
        x[idx] = cx + jitter[:, 0]
        y[idx] = cy + jitter[:, 1]

    id_to_index = papers.reset_index().set_index("paper_id")["index"].to_dict()
    papers["link_priority"] = (
        0.45 * _zscore(np.log1p(papers["internal_indegree"]))
        + 0.25 * _zscore(np.log1p(papers["internal_outdegree"]))
        + 0.20 * _zscore(papers["bridge_score"])
        + 0.10 * _zscore(papers["pagerank"])
    )
    node_sizes = 12 + 22 * (
        (papers["internal_indegree"] + papers["internal_outdegree"])
        / max((papers["internal_indegree"] + papers["internal_outdegree"]).max(), 1)
    )

    edge_rows = []
    for source_idx, row in papers.iterrows():
        for target_id in row["referenced_works"]:
            target_idx = id_to_index.get(target_id)
            if target_idx is None or target_idx == source_idx:
                continue
            source_comm = int(row["community"])
            target_comm = int(papers.loc[target_idx, "community"])
            cross = int(source_comm != target_comm)
            edge_rows.append(
                {
                    "source_idx": int(source_idx),
                    "target_idx": int(target_idx),
                    "cross": cross,
                    "weight": float(2.5 * cross + papers.loc[source_idx, "link_priority"] + papers.loc[target_idx, "link_priority"]),
                }
            )

    if len(edge_rows) > max_edges:
        edge_rows = sorted(edge_rows, key=lambda item: item["weight"], reverse=True)[:max_edges]

    nodes = []
    for idx, row in papers.iterrows():
        method_cols = [
            "machine_learning",
            "statistical_inference",
            "experimental_clinical",
            "observational_survey",
            "simulation_computational",
        ]
        method_names = {
            "machine_learning": "Machine learning",
            "statistical_inference": "Statistical inference",
            "experimental_clinical": "Experimental/clinical",
            "observational_survey": "Observational/survey",
            "simulation_computational": "Simulation/computational",
        }
        dominant_method_key = row[method_cols].astype(float).idxmax()
        dominant_method_value = int(row[dominant_method_key])
        dominant_method = (
            f"{method_names[dominant_method_key]} ({dominant_method_value})"
            if dominant_method_value > 0
            else "No strong method signal"
        )
        nodes.append(
            {
                "id": int(idx),
                "paper_index": int(row["paper_index"]),
                "title": _clean_text(row["title"], "Untitled paper"),
                "community": int(row["community"]),
                "x": float(x[idx]),
                "y": float(y[idx]),
                "size": float(node_sizes.iloc[idx]),
                "year": int(row["publication_year"]) if not pd.isna(row["publication_year"]) else None,
                "venue": _clean_text(row.get("venue"), "Unknown venue"),
                "bridge_score": float(row["bridge_score"]),
                "internal_indegree": int(row["internal_indegree"]),
                "internal_outdegree": int(row["internal_outdegree"]),
                "method_signal_total": int(row.get("method_signal_total", 0)),
                "dominant_method": dominant_method,
                "in_corpus": True,
            }
        )

    edges = [
        {"source": edge["source_idx"], "target": edge["target_idx"], "cross": edge["cross"]}
        for edge in edge_rows
    ]

    return {
        "query": corpus.summary.get("query", corpus.slug),
        "nodes": nodes,
        "edges": edges,
    }


def citation_focus_payload(
    corpus: CorpusBundle,
    paper_index: int,
    hops: int = 2,
    max_nodes: int = 120,
    max_external_refs: int = 40,
) -> Dict:
    papers = corpus.papers.copy().reset_index(drop=True)
    if papers.empty:
        return {"query": corpus.summary.get("query", corpus.slug), "nodes": [], "edges": [], "focus_paper_index": paper_index}

    target_rows = papers[papers["paper_index"] == paper_index]
    if target_rows.empty:
        return {"query": corpus.summary.get("query", corpus.slug), "nodes": [], "edges": [], "focus_paper_index": paper_index}
    focus_idx = int(target_rows.index[0])

    id_to_idx = papers.reset_index().set_index("paper_id")["index"].to_dict()
    outgoing = {idx: [] for idx in papers.index}
    incoming = {idx: [] for idx in papers.index}
    edge_rows = []
    for source_idx, row in papers.iterrows():
        for target_id in row["referenced_works"]:
            target_idx = id_to_idx.get(target_id)
            if target_idx is None or target_idx == source_idx:
                continue
            outgoing[source_idx].append(target_idx)
            incoming[target_idx].append(source_idx)
            edge_rows.append((source_idx, target_idx))

    distance = {focus_idx: 0}
    frontier = [focus_idx]
    while frontier:
        current = frontier.pop(0)
        current_distance = distance[current]
        if current_distance >= hops:
            continue
        neighbors = outgoing[current] + incoming[current]
        for neighbor in neighbors:
            if neighbor in distance:
                continue
            distance[neighbor] = current_distance + 1
            frontier.append(neighbor)

    selected_indices = sorted(distance.keys(), key=lambda idx: (distance[idx], -int(papers.loc[idx, "internal_indegree"])))
    selected_indices = selected_indices[:max_nodes]
    selected_set = set(selected_indices)

    filtered_edges = [
        (source_idx, target_idx)
        for source_idx, target_idx in edge_rows
        if source_idx in selected_set and target_idx in selected_set
    ]

    focus_row = papers.loc[focus_idx]
    focus_external_refs = []
    for ref_id in focus_row["referenced_works"]:
        if ref_id not in id_to_idx:
            focus_external_refs.append(str(ref_id))
    focus_external_refs = focus_external_refs[:max_external_refs]

    max_hop = max(distance[idx] for idx in selected_indices) if selected_indices else 1
    ring_radius = 1.5
    x_map: Dict[int, float] = {}
    y_map: Dict[int, float] = {}
    x_map[focus_idx] = 0.0
    y_map[focus_idx] = 0.0

    for hop in range(1, max_hop + 1):
        hop_nodes = [idx for idx in selected_indices if distance[idx] == hop]
        if not hop_nodes:
            continue
        hop_nodes = sorted(hop_nodes, key=lambda idx: (papers.loc[idx, "community"], -papers.loc[idx, "internal_indegree"]))
        angles = np.linspace(0, 2 * np.pi, num=len(hop_nodes), endpoint=False)
        for angle, idx in zip(angles, hop_nodes):
            radius = hop * ring_radius
            x_map[idx] = float(radius * np.cos(angle))
            y_map[idx] = float(radius * np.sin(angle))

    method_cols = [
        "machine_learning",
        "statistical_inference",
        "experimental_clinical",
        "observational_survey",
        "simulation_computational",
    ]
    method_names = {
        "machine_learning": "Machine learning",
        "statistical_inference": "Statistical inference",
        "experimental_clinical": "Experimental/clinical",
        "observational_survey": "Observational/survey",
        "simulation_computational": "Simulation/computational",
    }
    max_degree = max(
        (int(papers.loc[idx, "internal_indegree"]) + int(papers.loc[idx, "internal_outdegree"]) for idx in selected_indices),
        default=1,
    )

    index_remap = {old_idx: new_idx for new_idx, old_idx in enumerate(selected_indices)}
    nodes = []
    for old_idx in selected_indices:
        row = papers.loc[old_idx]
        dominant_method_key = row[method_cols].astype(float).idxmax()
        dominant_method_value = int(row[dominant_method_key])
        dominant_method = (
            f"{method_names[dominant_method_key]} ({dominant_method_value})"
            if dominant_method_value > 0
            else "No strong method signal"
        )
        degree = int(row["internal_indegree"]) + int(row["internal_outdegree"])
        nodes.append(
            {
                "id": int(index_remap[old_idx]),
                "paper_index": int(row["paper_index"]),
                "title": _clean_text(row["title"], "Untitled paper"),
                "community": int(row["community"]),
                "x": float(x_map.get(old_idx, 0.0)),
                "y": float(y_map.get(old_idx, 0.0)),
                "size": float(14 + 24 * (degree / max(max_degree, 1))),
                "year": int(row["publication_year"]) if not pd.isna(row["publication_year"]) else None,
                "venue": _clean_text(row.get("venue"), "Unknown venue"),
                "bridge_score": float(row["bridge_score"]),
                "internal_indegree": int(row["internal_indegree"]),
                "internal_outdegree": int(row["internal_outdegree"]),
                "method_signal_total": int(row.get("method_signal_total", 0)),
                "dominant_method": dominant_method,
                "hop_distance": int(distance.get(old_idx, hops + 1)),
                "is_focus": bool(old_idx == focus_idx),
            }
        )

    edges = [
        {
            "source": int(index_remap[source_idx]),
            "target": int(index_remap[target_idx]),
            "cross": int(papers.loc[source_idx, "community"] != papers.loc[target_idx, "community"]),
        }
        for source_idx, target_idx in filtered_edges
    ]

    external_nodes = []
    base_external_id = len(nodes)
    for external_offset, ref_id in enumerate(focus_external_refs):
        angle = 2 * np.pi * (external_offset / max(len(focus_external_refs), 1))
        radius = 1.2
        external_id = base_external_id + external_offset
        external_nodes.append(
            {
                "id": int(external_id),
                "paper_index": None,
                "paper_id": ref_id,
                "title": "External cited work",
                "community": -1,
                "x": float(x_map.get(focus_idx, 0.0) + radius * np.cos(angle)),
                "y": float(y_map.get(focus_idx, 0.0) + radius * np.sin(angle)),
                "size": 10.0,
                "year": None,
                "venue": "Outside current corpus",
                "bridge_score": 0.0,
                "internal_indegree": 0,
                "internal_outdegree": 0,
                "method_signal_total": 0,
                "dominant_method": "Not available outside current corpus",
                "hop_distance": 1,
                "is_focus": False,
                "in_corpus": False,
            }
        )
        edges.append(
            {
                "source": int(index_remap[focus_idx]),
                "target": int(external_id),
                "cross": 1,
            }
        )

    for node in nodes:
        node["in_corpus"] = True

    nodes.extend(external_nodes)

    return {
        "query": corpus.summary.get("query", corpus.slug),
        "nodes": nodes,
        "edges": edges,
        "focus_paper_index": int(paper_index),
        "hops": int(hops),
    }
