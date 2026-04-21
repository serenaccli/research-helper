from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List
import time

import pandas as pd
import requests


OPENALEX_URL = "https://api.openalex.org/works"


@dataclass
class OpenAlexConfig:
    query: str
    per_page: int = 100
    max_works: int = 250
    polite_mailto: str = "research@example.com"


def reconstruct_abstract(inverted_index: Dict[str, List[int]] | None) -> str:
    if not inverted_index:
        return ""
    positions: Dict[int, str] = {}
    for token, indexes in inverted_index.items():
        for idx in indexes:
            positions[idx] = token
    return " ".join(token for _, token in sorted(positions.items()))


def parse_authors(authorships: Iterable[Dict]) -> str:
    names = []
    for author_entry in authorships or []:
        author = author_entry.get("author") or {}
        name = author.get("display_name")
        if name:
            names.append(name)
    return "; ".join(names)


def counts_in_window(counts_by_year: Iterable[Dict], start_year: int, end_year: int) -> int:
    total = 0
    for row in counts_by_year or []:
        year = row.get("year")
        cited_by_count = row.get("cited_by_count", 0)
        if year is not None and start_year <= year <= end_year:
            total += cited_by_count
    return int(total)


def fetch_openalex_corpus(config: OpenAlexConfig) -> pd.DataFrame:
    session = requests.Session()
    cursor = "*"
    records: List[Dict] = []

    while len(records) < config.max_works:
        params = {
            "search": config.query,
            "filter": "has_abstract:true",
            "per-page": min(config.per_page, config.max_works - len(records)),
            "cursor": cursor,
            "mailto": config.polite_mailto,
            "select": ",".join(
                [
                    "id",
                    "title",
                    "abstract_inverted_index",
                    "publication_year",
                    "referenced_works",
                    "cited_by_count",
                    "counts_by_year",
                    "authorships",
                    "primary_location",
                    "concepts",
                    "publication_date",
                    "type",
                ]
            ),
        }
        response = session.get(OPENALEX_URL, params=params, timeout=60)
        response.raise_for_status()
        payload = response.json()
        results = payload.get("results", [])
        if not results:
            break

        for work in results:
            title = work.get("title") or ""
            abstract = reconstruct_abstract(work.get("abstract_inverted_index"))
            year = work.get("publication_year")
            primary_location = work.get("primary_location") or {}
            source = primary_location.get("source") or {}
            concepts = work.get("concepts") or []
            venue = source.get("display_name") or ""

            records.append(
                {
                    "paper_id": work.get("id"),
                    "title": title,
                    "abstract": abstract,
                    "text": f"{title}. {abstract}".strip(),
                    "publication_year": year,
                    "publication_date": work.get("publication_date") or "",
                    "authors": parse_authors(work.get("authorships")),
                    "venue": venue,
                    "work_type": work.get("type") or "",
                    "referenced_works": work.get("referenced_works") or [],
                    "cited_by_count": int(work.get("cited_by_count") or 0),
                    "early_citations_2y": counts_in_window(
                        work.get("counts_by_year"), start_year=year or 0, end_year=(year or 0) + 2
                    ),
                    "concepts": "; ".join(concept.get("display_name", "") for concept in concepts if concept.get("display_name")),
                }
            )
            if len(records) >= config.max_works:
                break

        next_cursor = payload.get("meta", {}).get("next_cursor")
        if not next_cursor or next_cursor == cursor:
            break
        cursor = next_cursor
        time.sleep(0.2)

    corpus = pd.DataFrame.from_records(records)
    corpus = corpus.drop_duplicates(subset=["paper_id"]).reset_index(drop=True)
    corpus = corpus[corpus["text"].str.len() > 20].copy()
    corpus["publication_year"] = corpus["publication_year"].fillna(corpus["publication_date"].str[:4]).replace("", pd.NA)
    corpus["publication_year"] = pd.to_numeric(corpus["publication_year"], errors="coerce")
    corpus = corpus.dropna(subset=["publication_year"]).copy()
    corpus["publication_year"] = corpus["publication_year"].astype(int)
    return corpus.reset_index(drop=True)
