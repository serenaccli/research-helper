# Technical Report

## Problem Formulation

This project studies whether structural patterns in scientific communication can be used to operationalize epistemic bias. The core idea is that bias in knowledge production is often not directly observable as explicit language, but may leave measurable traces in:

- citation behavior
- concentration of methodological repertoires
- differential uptake of semantically novel work

The system therefore integrates text representations with citation-network analysis over a real-world academic corpus.

## Corpus and Data

The implementation uses OpenAlex as the primary source of scholarly metadata. Each paper record includes:

- title
- reconstructed abstract when available
- publication year
- venue metadata
- author list
- referenced works
- citation counts and yearly citation history

The current prototype focuses on a bounded query-defined corpus to improve interpretability and computational tractability.

## Architecture

1. Corpus acquisition
2. Cleaning and abstract reconstruction
3. Text feature construction with TF-IDF and method lexicons
4. Citation graph construction over in-corpus references
5. Community detection and graph statistics
6. Bias metric estimation
7. Baseline comparison and visualization

## Related Work and Positioning

This project sits at the intersection of scientometrics, computational social science, and philosophy of science. Prior literature already provides important pieces of the puzzle, but typically studies them in isolation.

First, citation-network studies have shown that homophily matters for how knowledge travels across subfields. Ciotti et al. analyze citation-network homophily directly and show that similarity shapes citation linkage patterns. Second, novelty studies show that unconventional or semantically distant research can face delayed uptake. Wang, Veugelers, and Stephan report that highly novel work is more weakly rewarded in short citation windows even when it can achieve major long-run influence, while Veugelers and Wang argue that novelty bias and competition for attention may coexist. Third, recent work on semantic novelty, including embedding-based biomedical approaches such as SemNovel, demonstrates that text-based novelty estimation is itself an active research area. Finally, Ma's analysis of metrics and epistemic injustice, together with the Leiden Manifesto, provides the normative caution that bibliometric signals must not be treated as neutral or self-justifying indicators.

The contribution of this project is therefore not that it invents citation homophily or novelty measurement from scratch. Rather, it integrates these strands into an interpretable computational framework for operationalizing structural epistemic bias within bounded scholarly corpora.

Key literature:

- Ciotti et al., "Homophily and missing links in citation networks" ([Springer](https://link.springer.com/article/10.1140/epjds/s13688-016-0068-2))
- Wang, Veugelers, and Stephan, "Bias against novelty in science" ([ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0048733317301038))
- Veugelers and Wang, "Breakthrough recognition: Bias against novelty and competition for attention" ([ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0048733318302774))
- Yan et al., "SemNovel" ([ScienceDirect](https://www.sciencedirect.com/science/article/pii/S1532046425001819))
- Ma, "Metrics and epistemic injustice" ([ScienceDirect](https://www.sciencedirect.com/org/science/article/pii/S0022041822000029))
- Hicks et al., "The Leiden Manifesto for research metrics" ([Nature](https://www.nature.com/articles/520429a))

## Contribution Framing

The most defensible paper contribution is:

- a computational operationalization of structural epistemic bias
- an integrated metric suite joining text, citations, and time
- an interpretable evaluation framework that makes its assumptions explicit

This should be framed as a measurement and analysis framework rather than as a system that directly detects bias as ground truth.

## Metric Definitions and Justification

### Citation Homophily

Scientific communities may preferentially recognize work that is already structurally close to them. A high within-community citation rate, above random-mixing expectation, is interpreted as a measurable form of epistemic closure.

### Methodological Monoculture

If communities rely on a narrow method vocabulary, they may exclude alternative epistemic approaches even when those approaches are relevant. Entropy-based method concentration provides a transparent and auditable proxy for this dynamic.

### Novelty Suppression

If semantically novel work systematically receives slower early uptake, that suggests conservative selection pressures in citation behavior and recognition dynamics. The model estimates whether novelty predicts lower early citation accumulation after basic controls.

## Evaluation Framework

The pipeline includes baseline comparisons:

- expected homophily under random mixing
- permutation baseline for community-level method concentration
- regression uncertainty intervals for novelty effects

Detected patterns can also be compared across:

- communities
- publication years
- venues

## Limitations

- The corpus is query-bounded rather than exhaustive.
- Citation graphs are partial because references outside the collected slice are omitted from the internal network.
- Abstracts may not fully reflect method details.
- Lexicon-based method extraction is interpretable but coarse.
- Observed bias patterns may also reflect specialization, field maturation, or publication incentives.

## Critical Reflection

The system should be understood as a framework for approximating structural epistemic bias rather than conclusively identifying it. Its value lies in making assumptions explicit, producing falsifiable metrics, and enabling comparative analyses over clearly defined corpora.

## Suggested Paper Abstract

This paper presents a computational framework for analyzing structural epistemic bias in scientific knowledge production through integrated natural language and citation-network methods. Rather than treating bias as directly observable, we operationalize it through measurable asymmetries in how scientific work is represented, connected, and recognized within a bounded corpus of academic literature. Using OpenAlex-derived metadata, titles, abstracts, and reference links, the system constructs a query-defined scholarly corpus, generates text representations, builds an internal citation graph, and estimates three interpretable indicators: citation homophily, methodological monoculture, and novelty suppression. Citation homophily measures whether papers preferentially cite others within the same citation community beyond random-mixing expectations. Methodological monoculture estimates the concentration of method language within communities using entropy over a method lexicon. Novelty suppression tests whether semantically novel papers receive weaker early citation uptake after simple temporal and textual controls. We evaluate these metrics comparatively across communities and provide baseline checks to distinguish meaningful structure from noise. The contribution of the paper is not a claim to directly detect epistemic bias, but to offer a transparent, falsifiable, and reproducible framework for investigating whether patterns in scientific communication are consistent with structural forms of epistemic exclusion or conservatism.

## Candidate Titles

1. Operationalizing Structural Epistemic Bias in Scientific Knowledge Production Through Text and Citation Networks
2. Measuring Structural Epistemic Bias in Science with Integrated Semantic and Citation-Network Analysis
3. An Interpretable Computational Framework for Epistemic Bias in Scholarly Communication
4. Citation Homophily, Methodological Monoculture, and Novelty Suppression: A Framework for Measuring Epistemic Bias in Science
