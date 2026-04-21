import os
from pathlib import Path
import shutil
import sys

from flask import Flask, abort, jsonify, redirect, render_template, request, send_file, url_for

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from epistemic_bias.dashboard import CorpusRepository, citation_focus_payload, citation_network_payload, render_citation_network, render_community_map
from epistemic_bias.pipeline import run_pipeline, slugify


app = Flask(__name__, template_folder=str(PROJECT_ROOT / "templates"), static_folder=str(PROJECT_ROOT / "static"))
repository = CorpusRepository(PROJECT_ROOT / "outputs")


@app.route("/")
def home():
    corpora = repository.list_corpora()
    summary = {
        "saved": len(corpora),
        "papers": sum(item["n_papers"] for item in corpora),
        "communities": sum(item["n_communities"] for item in corpora),
    }
    return render_template("index.html", corpora=corpora, corpus=None, error=request.args.get("error"), stats=summary)


@app.post("/generate-corpus")
def generate_corpus():
    query = (request.form.get("query") or "").strip()
    n_works_raw = (request.form.get("n_works") or "150").strip()
    if not query:
        return redirect(url_for("home", error="Please enter a topic or research query first."))

    try:
        n_works = max(25, min(500, int(n_works_raw)))
    except ValueError:
        return redirect(url_for("home", error="Corpus size must be a number between 25 and 500."))

    run_pipeline(query=query, n_works=n_works, output_root=PROJECT_ROOT / "outputs")
    repository._cache.pop(slugify(query), None)
    return redirect(url_for("workspace_view", slug=slugify(query)))


@app.post("/corpus/<slug>/delete")
def delete_corpus(slug: str):
    if not repository.delete(slug):
        abort(404)
    return redirect(url_for("home"))


@app.route("/corpus/<slug>")
def workspace_view(slug: str):
    corpus = repository.load(slug)
    if corpus is None:
        abort(404)
    return render_template(
        "workspace.html",
        corpus=corpus,
        network_endpoint="researcher_network_view",
    )


@app.route("/corpus/<slug>/researcher")
def researcher_view(slug: str):
    return redirect(url_for("workspace_view", slug=slug))


@app.route("/corpus/<slug>/students")
def student_view(slug: str):
    return redirect(url_for("workspace_view", slug=slug))


@app.route("/corpus/<slug>/students/network")
def student_network_view(slug: str):
    corpus = repository.load(slug)
    if corpus is None:
        abort(404)
    return render_template(
        "students_network.html",
        corpus=corpus,
        network_endpoint="student_network_view",
        back_endpoint="workspace_view",
        view_label="Workspace",
    )


@app.route("/corpus/<slug>/researcher/network")
def researcher_network_view(slug: str):
    corpus = repository.load(slug)
    if corpus is None:
        abort(404)
    return render_template(
        "students_network.html",
        corpus=corpus,
        network_endpoint="researcher_network_view",
        back_endpoint="workspace_view",
        view_label="Workspace",
    )


@app.route("/corpus/<slug>/papers/<int:paper_index>")
def paper_view(slug: str, paper_index: int):
    corpus = repository.load(slug)
    if corpus is None:
        abort(404)
    paper = corpus.paper_by_index(paper_index)
    if paper is None:
        abort(404)
    return render_template(
        "paper.html",
        corpus=corpus,
        paper=paper,
        network_endpoint="researcher_network_view",
    )


@app.route("/corpus/<slug>/community-map.png")
def community_map(slug: str):
    corpus = repository.load(slug)
    if corpus is None:
        abort(404)
    output = render_community_map(corpus)
    return send_file(output, mimetype="image/png", download_name=f"{slug}-community-map.png")


@app.route("/corpus/<slug>/citation-network.png")
def citation_network(slug: str):
    corpus = repository.load(slug)
    if corpus is None:
        abort(404)
    output = render_citation_network(corpus)
    return send_file(output, mimetype="image/png", download_name=f"{slug}-citation-network.png")


@app.route("/corpus/<slug>/citation-network.json")
def citation_network_data(slug: str):
    corpus = repository.load(slug)
    if corpus is None:
        abort(404)
    payload = citation_network_payload(corpus)
    for node in payload.get("nodes", []):
        if node.get("in_corpus") and node.get("paper_index") is not None:
            node["paper_url"] = url_for("paper_view", slug=slug, paper_index=int(node["paper_index"]))
        else:
            node["paper_url"] = None
    return jsonify(payload)


@app.route("/corpus/<slug>/citation-network/focus.json")
def citation_network_focus(slug: str):
    corpus = repository.load(slug)
    if corpus is None:
        abort(404)
    paper_index_raw = (request.args.get("paper_index") or "").strip()
    hops_raw = (request.args.get("hops") or "2").strip()
    try:
        paper_index = int(paper_index_raw)
    except ValueError:
        abort(400)
    try:
        hops = max(1, min(3, int(hops_raw)))
    except ValueError:
        hops = 2
    payload = citation_focus_payload(corpus, paper_index=paper_index, hops=hops)
    for node in payload.get("nodes", []):
        if node.get("in_corpus") and node.get("paper_index") is not None:
            node["paper_url"] = url_for("paper_view", slug=slug, paper_index=int(node["paper_index"]))
        else:
            node["paper_url"] = None
    return jsonify(payload)


if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", 5001)),
        debug=os.environ.get("FLASK_DEBUG", "1") == "1",
    )
