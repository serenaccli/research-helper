from __future__ import annotations

from typing import Dict, List
import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


METHOD_LEXICON: Dict[str, List[str]] = {
    "machine_learning": [
        r"\bneural network(s)?\b",
        r"\bdeep learning\b",
        r"\btransformer(s)?\b",
        r"\brandom forest(s)?\b",
        r"\bsupport vector machine(s)?\b",
        r"\bclassification model(s)?\b",
    ],
    "statistical_inference": [
        r"\bregression\b",
        r"\bbayesian\b",
        r"\bmultivariate\b",
        r"\bmixed[- ]effects\b",
        r"\bmaximum likelihood\b",
        r"\bstatistical model(ing)?\b",
    ],
    "experimental_clinical": [
        r"\brandomized\b",
        r"\btrial\b",
        r"\bexperiment(al)?\b",
        r"\bintervention\b",
        r"\bassay\b",
        r"\bcontrolled study\b",
    ],
    "observational_survey": [
        r"\bsurvey\b",
        r"\bcohort\b",
        r"\bcase[- ]control\b",
        r"\bobservational\b",
        r"\binterview(s)?\b",
        r"\bquestionnaire\b",
    ],
    "simulation_computational": [
        r"\bsimulation\b",
        r"\bmonte carlo\b",
        r"\bagent[- ]based\b",
        r"\bfinite element\b",
        r"\bcomputational model(ing)?\b",
    ],
}


def build_text_representations(corpus: pd.DataFrame):
    texts = corpus["text"].fillna("")
    min_df = 2 if len(texts) >= 20 else 1
    vectorizer = TfidfVectorizer(
        stop_words="english",
        max_features=3000,
        ngram_range=(1, 2),
        min_df=min_df,
    )
    try:
        tfidf = vectorizer.fit_transform(texts)
    except ValueError:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            max_features=3000,
            ngram_range=(1, 2),
            min_df=1,
        )
        tfidf = vectorizer.fit_transform(texts)
    return tfidf, vectorizer


def extract_method_counts(text: str) -> Dict[str, int]:
    lower_text = (text or "").lower()
    counts: Dict[str, int] = {}
    for category, patterns in METHOD_LEXICON.items():
        counts[category] = sum(len(re.findall(pattern, lower_text)) for pattern in patterns)
    return counts


def attach_method_features(corpus: pd.DataFrame) -> pd.DataFrame:
    method_rows = corpus["text"].fillna("").map(extract_method_counts).apply(pd.Series)
    method_rows = method_rows.fillna(0).astype(int)
    enriched = pd.concat([corpus.reset_index(drop=True), method_rows.reset_index(drop=True)], axis=1)
    enriched["method_signal_total"] = method_rows.sum(axis=1)
    return enriched


def compute_semantic_novelty(corpus: pd.DataFrame, text_matrix, window_years: int = 3, k: int = 10) -> np.ndarray:
    years = corpus["publication_year"].to_numpy()
    novelty = np.full(len(corpus), np.nan)
    for idx in range(len(corpus)):
        year = years[idx]
        prior_mask = (years < year) & (years >= year - window_years)
        prior_indices = np.where(prior_mask)[0]
        if len(prior_indices) == 0:
            continue
        sims = cosine_similarity(text_matrix[idx], text_matrix[prior_indices])[0]
        top_k = np.sort(sims)[-min(k, len(sims)) :]
        novelty[idx] = 1.0 - float(np.mean(top_k))
    if np.isnan(novelty).all():
        return np.zeros(len(corpus))
    fill_value = float(np.nanmedian(novelty))
    novelty = np.where(np.isnan(novelty), fill_value, novelty)
    return novelty
