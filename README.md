# Epistemic Bias Analyzer

A computational framework for analyzing structural biases in scientific knowledge production through integrated natural language and citation-network methods.

## What this does

The system downloads a real academic corpus from OpenAlex, reconstructs paper abstracts and metadata, builds an internal citation graph, computes text and structural representations, and estimates three formal bias metrics:

1. `citation_homophily`
2. `methodological_monoculture`
3. `novelty_suppression`

It also generates tables and figures for downstream analysis.

## Why OpenAlex

OpenAlex provides:

- paper titles and abstracts
- publication year
- author and venue metadata
- citation links via referenced works
- citation counts and yearly citation histories

That makes it a strong fit for the required text-plus-network design.

## Project structure

```text
.
├── README.md
├── report.md
├── run_analysis.py
└── src/epistemic_bias
    ├── __init__.py
    ├── graph.py
    ├── metrics.py
    ├── openalex.py
    ├── pipeline.py
    ├── text.py
    └── visualization.py
```

## Quick start

From this project directory:

```bash
python3 -m pip install -r requirements.txt
python3 run_analysis.py --query "machine learning fairness" --n-works 250
```

To launch the local frontend after you have outputs:

```bash
PORT=5001 python3 app.py
```

If port `5000` is already in use on macOS, use another port like `5001`:

```bash
export PORT=5001
python3 app.py
```

For production deployment, use the WSGI app entrypoint:

```bash
gunicorn app:app --bind 0.0.0.0:$PORT
```

Or build a Docker image locally:

```bash
docker build -t epistemic-bias-analyzer .
docker run -p 5000:5000 epistemic-bias-analyzer
```

Then open:

```text
http://127.0.0.1:5000
```

Outputs are written to:

```text
outputs/<slugified-query>/
```

## Main outputs

- `corpus.csv`: cleaned paper-level corpus
- `paper_metrics.csv`: per-paper text and citation features
- `community_metrics.csv`: per-community structural and method diversity metrics
- `summary.json`: top-level results and baselines
- `figures/*.png`: plots for interpretation

## Frontend Views

The local app now includes two audience-specific interfaces:

### 1. Researcher view

- field overview dashboard
- community citation map
- potential blind-spots table
- under-recognized novelty list
- paper drill-down pages

### 2. Student view

- reading-list builder with foundational, bridge, and novel papers
- map-the-field visualization
- literature review warnings
- plain-language metric explanations

## Paper Positioning

This project is best framed as a research framework or measurement paper, not as a claim that it has definitively "detected bias in science."

The strongest defensible contribution claim is:

- an interpretable computational framework for operationalizing structural epistemic bias from text and citation structure
- a reproducible integration of citation homophily, methodological concentration, and novelty-uptake dynamics
- a bounded-corpus evaluation setup that makes the assumptions and failure modes of epistemic-bias measurement explicit

The safest novelty language is:

- "We propose an integrated computational framework..."
- "We operationalize epistemic bias through three measurable structural indicators..."
- "We provide an interpretable and auditable pipeline for comparative analysis across research communities..."

Avoid unless you do a deeper literature review:

- "the first"
- "novel contribution" without qualification
- "we detect epistemic bias" stated as if the metric were ground truth

See [paper_positioning.md](/Users/serena/Desktop/Codex/2026-04-18-objective-design-and-implement-a-computational/paper_positioning.md) for title options, an abstract, related work, contribution framing, and a manuscript outline.

## Formal bias metrics

### 1. Citation Homophily

Measures whether papers disproportionately cite papers inside their own citation community.

- Observed within-community citation rate:
  - `O = within_edges / total_internal_edges`
- Expected rate under random mixing with fixed community in/out marginals:
  - `E = sum_c p_out(c) * p_in(c)`
- Homophily ratio:
  - `H = O / E`

Interpretation:

- `H > 1`: more inward citation than expected
- `H ~= 1`: near random mixing
- `H < 1`: less inward citation than expected

### 2. Methodological Monoculture

Measures whether communities over-concentrate around a narrow method vocabulary.

For each community, aggregate counts over a method lexicon spanning:

- machine learning
- statistical inference
- experimental/clinical
- observational/survey
- simulation/computational modeling

Let `p_k` be the normalized share of method category `k`.

- Entropy:
  - `H_m = -sum_k p_k log(p_k)`
- Normalized monoculture:
  - `M = 1 - (H_m / log(K))`

Interpretation:

- `M -> 1`: narrow method concentration
- `M -> 0`: method diversity

### 3. Novelty Suppression

Measures whether semantically novel papers receive weaker early uptake.

For paper `i`, novelty is estimated from distance to prior-window papers:

- `novelty_i = 1 - mean cosine_similarity(i, nearest prior papers)`

Early uptake is citation accumulation within two years:

- `early_cites_i = sum counts_by_year within [year_i, year_i + 2]`

We estimate:

```text
z(early_cites + 1) = beta_0 + beta_1 z(novelty) + beta_2 z(year) + beta_3 z(text_length) + error
```

The novelty suppression score is `-beta_1`.

Interpretation:

- positive score: novel work is associated with weaker early uptake
- near zero: little evidence of suppression
- negative score: novelty is rewarded rather than suppressed

## Systems-level considerations

### Representation

- Text encodes semantic and methodological proximity through TF-IDF representations and method lexicons.
- Citation structure encodes pathways of recognition, influence, and exclusion.
- Neither is treated as ground truth for bias; the system studies how the two interact.

### Inference

- The system operationalizes epistemic bias as persistent structural asymmetries in citation and method uptake.
- It does not infer intent.
- Results are correlational and comparative, not causal proof.

### Uncertainty

- Internal citation graphs are incomplete when cited works fall outside the collected corpus.
- Abstracts are proxies for full papers.
- Method lexicons approximate methodology and may miss domain-specific language.
- Novelty estimates depend on corpus scope and time slicing.

### Interpretability

- Outputs are transparent and decomposable.
- Each score can be traced to counts, communities, text features, and observable paper metadata.
- Visualizations are intended to support human inspection rather than replace it.

## Recommended study design

For a strong analysis, choose one bounded domain first, for example:

- `machine learning fairness`
- `cancer immunotherapy`
- `climate adaptation`
- `education policy`

That keeps the semantic space coherent and makes the bias metrics more interpretable.

## Literature Anchors

This project is informed by prior work on:

- citation-network homophily: Ciotti et al., "Homophily and missing links in citation networks" ([Springer](https://link.springer.com/article/10.1140/epjds/s13688-016-0068-2))
- novelty and delayed recognition: Wang, Veugelers, and Stephan, "Bias against novelty in science" ([ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0048733317301038))
- attention competition versus novelty bias: Veugelers and Wang, "Breakthrough recognition" ([ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0048733318302774))
- semantic novelty measurement: Yan et al., "SemNovel" ([ScienceDirect](https://www.sciencedirect.com/science/article/pii/S1532046425001819))
- epistemic injustice and metric critique: Ma, "Metrics and epistemic injustice" ([ScienceDirect](https://www.sciencedirect.com/org/science/article/pii/S0022041822000029))
- responsible metric use: Hicks et al., "The Leiden Manifesto for research metrics" ([Nature](https://www.nature.com/articles/520429a))
