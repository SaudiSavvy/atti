"""Amazon Ergo 1.0 on the 100 current_law_v2 pairs (``raw_content_tokens``).

Kept apart from every published artifact, as the Gemini and regional runs are: Qwen, Mistral, the frontier
and the regional results are only read, and this module writes only its own four files (``OUTPUTS``).
Same corpus, texts, whitespace normalization, metric definitions and special-token policy as the other
content-only counts.

* Only tokenizer files are downloaded (allow-listed names at a pinned revision, SHA-256 checked before use).
  No model weights, no inference, no repository code is executed.
* The released tokenizer.json is counted with the `tokenizers` runtime and must pass the same guards as the
  regional tokenizers on all 200 texts (no truncation, full character coverage, no special or unknown ids,
  exact decode round-trip, identical ids on repeat), or the adapter is EXCLUDED without counts.
* Every run re-encodes all 200 texts with the official SentencePiece runtime and the repository's own
  tokenizer.model and requires identical ids.
* Its token ids are compared with every content-only tokenizer already in ATTI; identical ids would make it
  EQUIVALENT, never an independent result.
* Any verification or retrieval failure aborts the run before benchmark outputs are written; published
  evidence can only be reproduced, never changed.
"""

from __future__ import annotations

import csv
import io
import json
import statistics
from dataclasses import replace
from pathlib import Path

from atti import adapters
from atti import frontier as F
from atti import measure
from atti import regional as R

ADAPTER_VERSION = "1.0"
ASSET_ALLOWLIST = R.ASSET_ALLOWLIST  # tokenizer.json, tokenizer.model, tokenizer_config.json
HF_CACHE = Path("data") / "hf_ergo"
CHECKED_ON = "2026-12-03"  # Hub metadata, license, model card and Transformers documentation
OUTPUTS = {
    "csv": Path("results") / f"{F.CORPUS}_ergo.csv",
    "summary": Path("results") / f"{F.CORPUS}_ergo_summary.json",
    "report": Path("reports") / f"{F.CORPUS}_ergo.md",
    "manifest": Path("manifest") / "ergo_tokenizer.json",
}

ERGO = R.RegionalSpec(
    "amazon-ergo-1.0", "Amazon Ergo 1.0", "Amazon-FMR/Ergo",
    "746d7568105afa62f08e88f7632cef007897e1be", "tokenizers",
    {"tokenizer.json": "c93b11a3d64e1cd925d2264178fce1741f31bf44d20ee1f2259ea2bdd01f8282",
     "tokenizer_config.json": "de4a4da1aa15630d853359abaae977b0dc5c1566b97b0925eacdc03942e2b627"},
    "Released tokenizer.json (SentencePiece-style BPE, 262,144 base strings, 249 also in added_tokens, "
    "byte fallback; "
    "normalizer replaces ' ' with '▁'; no pre-tokenizer and no post-processor, so no BOS/EOS is added even by "
    "the default call). tokenizer_config.json: ErgoTokenizer, add_bos_token=false, add_eos_token=false. The "
    "chat format (chat_template.jinja: role labels, <ctrl0>/<ctrl100> turn markers and a default system "
    "prompt) is excluded from the benchmark. The model card lists only English as a language and describes "
    "Ergo as a model for software engineering and agentic workflows.",
    model_country="United States",
    model_developers="Amazon; Hub organization Amazon-FMR",
    model_license="Amazon Ergo Open-Weights License (Hub tag 'other', license_name "
                  "amazon-ergo-open-weight-license; LICENSE.md in the pinned repository, SHA-256 "
                  "8d5d4e7df1df6709a71c014875ea1b773ca4f896ac485f1c82ea2a26f7354fb9)",
    tokenizer_name="Ergo tokenizer", tokenizer_developer="Amazon", tokenizer_type="SentencePiece-style BPE (byte fallback)",
    tokenizer_origin="Released by Amazon with Ergo 1.0; tokenizer ancestry is undocumented in the model card",
    tokenizer_terms="Amazon's release license defines the Model as the model and associated documentation, "
                    "including weights and configuration files. It requires the license in copies or substantial "
                    "portions and requires compliance with the Acceptable Use Policy. No separate tokenizer "
                    "license is stated in the release. Applicability of Gemma's terms to Ergo remains "
                    "unresolved and is not assessed from vocabulary overlap",
    crosscheck_assets={"tokenizer.model": "8146667a1240dd1078cb744fed064230b0d86fdfeda5321d749cb9109a9e5431"})

# Run once in an isolated environment on 2026-12-03 (not repeated by `atti ergo`; the fixture is tested).
OFFICIAL_CROSSCHECK = {
    "date": "2026-12-03",
    "reference": "official transformers 5.25.0 ErgoTokenizer via AutoTokenizer (built-in class, no "
                 "trust_remote_code, no PyTorch installed), tokenizers 0.23.3, on the pinned tokenizer files",
    "texts": "all 200 corpus texts plus 18 synthetic strings",
    "result": "token ids identical for every text with encode(text, add_special_tokens=False) and with the "
              "default encode(text): 0 mismatches of 200",
    "fixture": "tests/ergo_reference_ids.json",
    "fixture_note": "synthetic, non-legal strings",
    "chat_template_overhead": {
        "note": "observation only; never added to or subtracted from any count",
        "tokens_added_for_one_user_message": {"default system prompt, add_generation_prompt=True": 48,
                                              "default system prompt, add_generation_prompt=False": 44,
                                              "enable_thinking=False, add_generation_prompt=True": 49},
        "chat_template_jinja_sha256": "e97f1384e4a5379843a16a329a5eb049e1ee51d4018525bd96685cfe389e871a"},
    "control_strings": "A literal '<ctrl0>' in text encodes as control id 7 (the documented chat-format "
                       "behaviour unless sanitize_control_tokens is used); ATTI refuses such text rather than "
                       "counting it, and none of the 200 corpus texts contains a control string.",
}


class ErgoError(adapters.FrontierError):
    """The run could not verify the tokenizer; nothing was written and published outputs are unchanged."""


# ----------------------------------------------------------------------------- checks

def official_crosscheck(root: Path, counter, texts: list[str]) -> dict:
    """Encode every text with the official SentencePiece runtime and the repository's tokenizer.model, and
    require the counted tokenizer.json ids on every text (executed on every run)."""
    paths = adapters.fetch_assets(replace(ERGO, assets=ERGO.crosscheck_assets), root / HF_CACHE, ASSET_ALLOWLIST)
    sp, version = R.sentencepiece_processor(paths["tokenizer.model"])
    same = sum(sp.encode(t, out_type=int) == counter.ids(t) for t in texts)
    if same != len(texts):
        raise ErgoError(f"official SentencePiece cross-check failed: {same}/{len(texts)} texts give identical ids")
    return {"reference": f"sentencepiece {version} SentencePieceProcessor.encode with the repository's "
                         f"tokenizer.model (sha256 {ERGO.crosscheck_assets['tokenizer.model']})",
            "texts": len(texts), "identical_ids": same}


def default_call_check(counter, texts: list[str]) -> dict:
    """encode(text) with the library default (add_special_tokens=True) must add nothing on this tokenizer."""
    differ = sum(counter.tok.encode(t).ids != counter.tok.encode(t, add_special_tokens=False).ids for t in texts)
    if differ:
        raise ErgoError(f"the default encode call adds tokens on {differ} texts; post-processor not as pinned")
    return {"texts": len(texts), "identical_ids": len(texts),
            "note": "no BOS/EOS or template tokens are added even with add_special_tokens=True"}


def base_vocab_overlap(ergo_tokenizer, gemma_tokenizer) -> dict:
    ergo_pieces = set(ergo_tokenizer.get_vocab(with_added_tokens=False))
    gemma_pieces = set(gemma_tokenizer.get_vocab(with_added_tokens=False))
    return {"definition": "exact string keys in tokenizer.json model.vocab; exclude the added_tokens list",
            "reference": {"repo_id": R.FANAR2.repo_id, "revision": R.FANAR2.revision,
                          "tokenizer_json_sha256": R.FANAR2.assets["tokenizer.json"]},
            "ergo_base_pieces": len(ergo_pieces), "gemma3_base_pieces": len(gemma_pieces),
            "shared_base_pieces": len(ergo_pieces & gemma_pieces),
            "union_base_pieces": len(ergo_pieces | gemma_pieces)}


def comparison_tokenizers(root: Path, texts: list[str]) -> dict[str, dict]:
    """Every content-only tokenizer already in ATTI (read only): Qwen, Mistral, DeepSeek, GLM, Kimi, and the
    regional tokenizers published as MEASURED. Regional digests must equal their published evidence."""
    out = R.reference_tokenizers(root, texts)
    published = json.loads((root / R.OUTPUTS["manifest"]).read_text(encoding="utf-8"))["adapters"]
    for spec in R.SPECS:
        if published.get(spec.key, {}).get("status") != "MEASURED":
            continue
        c = R.load(spec, root / R.HF_CACHE)
        digest = R.ids_digest(c.ids(t) for t in texts)
        if digest != published[spec.key]["checks"]["ids_sha256"]:
            raise ErgoError(f"{spec.key}: ids do not reproduce its published regional evidence")
        out[spec.repo_id] = {"ids_sha256": digest, "tokenizer_json": spec.assets.get("tokenizer.json"),
                             "tok": getattr(c, "tok", None)}
    return out


# ----------------------------------------------------------------------------- run

def run(root: Path) -> dict:
    """Measure, then publish only if every check held; otherwise raise and write nothing."""
    from atti import v2

    manifest, records = v2.load_verified(root)
    texts = [t for r in records for t in (r.ar_text, r.en_text)]
    try:
        refs = comparison_tokenizers(root, texts)
        st, rows = evaluate(root, records, manifest, refs, texts)
        status = {ERGO.key: st}
        protect_evidence(root, status)
        outputs = build_outputs(root, manifest, rows, status)
    except measure.PublishedResultsError:
        raise
    except Exception as exc:  # noqa: BLE001 - integrity, retrieval or unexpected failure: abort
        raise ErgoError(f"{ERGO.key}: {R._describe(exc)}") from exc
    measure.publish(root, OUTPUTS, outputs, manifest)  # validates; never drops, changes or downgrades rows
    return status


def evaluate(root: Path, records, manifest: dict, refs: dict, texts: list[str]):
    spec = ERGO
    st = {"key": spec.key, "display": spec.display, "repo_id": spec.repo_id, "revision": spec.revision,
          "model_country": spec.model_country, "model_developers": spec.model_developers,
          "model_license": spec.model_license, "tokenizer_name": spec.tokenizer_name,
          "tokenizer_developer": spec.tokenizer_developer, "tokenizer_type": spec.tokenizer_type,
          "tokenizer_origin": spec.tokenizer_origin, "tokenizer_terms": spec.tokenizer_terms,
          "adapter": spec.kind, "measurement_method": spec.method, "source_note": spec.source_note}
    paths = adapters.fetch_assets(spec, root / HF_CACHE, ASSET_ALLOWLIST)
    st["assets"] = {n: {"sha256": d, "bytes": paths[n].stat().st_size} for n, d in spec.assets.items()}
    counter = R.load(spec, root / HF_CACHE, paths)
    st["runtime"] = counter.runtime
    st["vocab_size"] = counter.vocab_size
    st["checks"] = R.check(counter, records)
    if st["checks"]["failed_texts"]:
        st["status"] = "EXCLUDED"
        st["reason"] = ("cannot represent every corpus text faithfully: "
                        + "; ".join(f"{k}: {v}" for k, v in st["checks"]["failures"].items()))
        return st, []
    st["official_crosscheck"] = official_crosscheck(root, counter, texts)
    st["default_call_check"] = default_call_check(counter, texts)
    st["base_vocab_overlap_with_gemma3"] = base_vocab_overlap(counter.tok, refs[R.FANAR2.repo_id]["tok"])
    st["isolated_crosscheck"] = OFFICIAL_CROSSCHECK
    digest = st["checks"]["ids_sha256"]
    same = next((k for k, v in refs.items() if v["ids_sha256"] == digest), None)
    st["compared_with"] = sorted(refs)
    if same is not None:
        files_same = refs[same]["tokenizer_json"] == spec.assets["tokenizer.json"]
        st.update(status="EQUIVALENT", equivalent_to=same,
                  equivalence={"scope": "identical tokenizer files" if files_same else
                               "same token ids on the 200 corpus texts only; tokenizer files differ",
                               "evidence": "ids_sha256 equal on all 200 corpus texts"})
        return st, []
    meta = f"{spec.repo_id}@{spec.revision[:12]}; " + ", ".join(
        f"{n} sha256 {d[:12]}" for n, d in spec.assets.items())
    rows = measure.measure_rows(spec, counter, records, manifest, meta)
    for r in rows:
        r["adapter_version"] = ADAPTER_VERSION
    st["status"] = "MEASURED"
    return st, rows


def protect_evidence(root: Path, status: dict) -> None:
    """A published status, equivalence or verification record must be reproduced exactly, or nothing is
    written. Changing one is a deliberate step: remove the published Ergo files first."""
    path = root / OUTPUTS["manifest"]
    if not path.exists():
        return
    old = json.loads(path.read_text(encoding="utf-8"))["adapters"]
    errs = []
    for k, o in old.items():
        n = status.get(k)
        if n is None:
            errs.append(f"{k}: its published record would be removed")
            continue
        if n["status"] != o["status"]:
            errs.append(f"{k}: published as {o['status']}, would become {n['status']}")
        if n.get("equivalent_to") != o.get("equivalent_to") or n.get("equivalence") != o.get("equivalence"):
            errs.append(f"{k}: its published equivalence would change")
        if any(n.get("checks", {}).get(c) != o.get("checks", {}).get(c) for c in R.PROTECTED_CHECKS):
            errs.append(f"{k}: its published verification evidence would change")
        for c in ("official_crosscheck", "default_call_check", "base_vocab_overlap_with_gemma3"):
            if n.get(c) != o.get(c):
                errs.append(f"{k}: its published {c} would change")
    if errs:
        raise measure.PublishedResultsError("; ".join(errs))


# ----------------------------------------------------------------------------- outputs

def existing_content_rows(root: Path) -> dict[str, list[dict]]:
    """Published content-only rows (Qwen, Mistral, frontier local, regional MEASURED); read only."""
    out = R.reference_rows(root)
    with (root / R.OUTPUTS["csv"]).open(encoding="utf-8", newline="") as f:
        reg = list(csv.DictReader(f))
    for m in dict.fromkeys(r["model"] for r in reg):
        out[m] = [r for r in reg if r["model"] == m]
    return out


def existing_summaries(root: Path) -> tuple[dict, dict, dict]:
    """(content-only published summaries, regional display/provenance, API-method published summaries)."""
    frontier = json.loads((root / F.OUTPUTS["summary"]).read_text(encoding="utf-8"))["models"]
    regional = json.loads((root / R.OUTPUTS["summary"]).read_text(encoding="utf-8"))["models"]
    from atti import gemini

    gem = json.loads((root / gemini.OUTPUTS["summary"]).read_text(encoding="utf-8"))["models"]
    content = {m: s for m, s in {**frontier, **regional}.items() if s["measurement_method"] == adapters.RAW_CONTENT}
    api = {m: s for m, s in {**frontier, **gem}.items() if s["measurement_method"] == adapters.API_INPUT}
    return content, regional, api


API_DISPLAY = {"claude-opus-5-5": "Claude Opus 5.5", "gpt-6.2-sol": "GPT-6.2 Sol", "gemini-4-neon": "Gemini 4 Neon"}


def build_outputs(root: Path, manifest: dict, rows: list[dict], status: dict) -> dict:
    content, regional, api = existing_summaries(root)
    comparison_rows = existing_content_rows(root)
    if comparison_rows.keys() != content.keys():
        raise ErgoError("content-only CSV model set differs from the published summaries")
    articles = {a["key"]: a for a in manifest["articles"]}
    reference = {}
    for m, sel in comparison_rows.items():
        if len(sel) != len(articles) or {r["article"] for r in sel} != articles.keys():
            raise ErgoError(f"{m}: published rows do not cover the accepted corpus")
        for row in sel:
            article = articles[row["article"]]
            fields = ("part", "ar_sha256", "en_sha256", "ar_chars", "en_chars")
            if row["article_id"] != article["id"] or any(str(row[f]) != str(article[f]) for f in fields):
                raise ErgoError(f"{m} article {row['article']}: published row differs from the corpus manifest")
        s = R._stats(sel)
        if (s["ar_tokens_total"], s["en_tokens_total"], s["ttr"], s["median_article_ratio"]) != (
                content[m]["ar_tokens_total"], content[m]["en_tokens_total"], content[m]["ttr"],
                content[m]["median_article_ratio"]):
            raise ErgoError(f"{m}: published rows do not reproduce the published summary")
        reg = regional.get(m)
        reference[m] = {"display": reg["display"] if reg else R.REFERENCE_DISPLAY[m],
                        "results": "regional" if reg else "existing", "ranking": reg["ranking"] if reg else "primary",
                        "source": "existing ATTI results (read only)", **s}
        if reg:  # regional rows are named by tokenizer origin; the others by their model, as published
            reference[m]["tokenizer_name"] = reg["tokenizer_name"]
    models = {}
    for k in dict.fromkeys(r["model_key"] for r in rows):
        sel = [r for r in rows if r["model_key"] == k]
        st = status[k]
        s = R._stats(sel)
        s["ttr_pct_diff_vs"] = {n: (s["ttr"] / reference[m]["ttr"] - 1) * 100 for n, m in {
            "qwen": "Qwen/Qwen2.5-3B-Instruct", "mistral": "mistralai/Mistral-7B-Instruct-v0.3",
            "gemma3_via_fanar2": "QCRI/Fanar-2-27B-Instruct"}.items()}
        models[sel[0]["model"]] = {"display": st["display"], "model_key": k, "model_country": st["model_country"],
                                   "tokenizer_name": st["tokenizer_name"],
                                   "tokenizer_developer": st["tokenizer_developer"],
                                   "tokenizer_origin": st["tokenizer_origin"], "source": str(OUTPUTS["csv"]), **s}
    en_median = statistics.median(s["en_tokens_per_1000_chars"] for s in (*reference.values(), *models.values()))
    for s in models.values():
        s["en_tokens_per_1000_chars_vs_median"] = s["en_tokens_per_1000_chars"] / en_median
        s["ranking"] = "separate" if s["en_tokens_per_1000_chars_vs_median"] > R.ENGLISH_FLAG else "primary"
    api_context = {m: {"display": API_DISPLAY.get(m, m), "measurement_method": s["measurement_method"],
                       **{f: s[f] for f in ("ar_tokens_total", "en_tokens_total", "ttr", "median_article_ratio",
                                            "ar_tokens_per_1000_chars", "en_tokens_per_1000_chars")}}
                   for m, s in api.items()}
    summary = {"corpus": F.CORPUS, "status": "PROVISIONAL", "measurement_method": adapters.RAW_CONTENT,
               "articles": [a["key"] for a in manifest["articles"]],
               "sensitivity_excluded_articles": list(R.SENSITIVITY_EXCLUDED),
               "separate_ranking_rule": f"English tokens per 1,000 characters above {R.ENGLISH_FLAG}x the median "
                                        "of all reported content-only tokenizers",
               "models": models, "reference_models": reference,
               "api_input_tokens_context": {"note": "different method (provider framing included); shown for "
                                                    "context only, never ranked with raw_content_tokens",
                                            "models": api_context}}
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=measure.CSV_FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    fm = {"corpus": F.CORPUS, "corpus_manifest": "manifest/current_law_v2_manifest.json",
          "corpus_status": manifest["status"], "adapter_version": ADAPTER_VERSION, "checked_on": CHECKED_ON,
          "measurement_method": adapters.RAW_CONTENT,
          "status_definitions": {k: v for k, v in json.loads(
              (root / R.OUTPUTS["manifest"]).read_text(encoding="utf-8"))["status_definitions"].items()},
          "failure_policy": "an integrity, retrieval or unexpected failure aborts the run before writing; "
                            "published statuses and evidence must be reproduced exactly",
          "asset_policy": "allow-listed tokenizer files only (" + ", ".join(sorted(ASSET_ALLOWLIST)) + ") at "
                          "the pinned revision, SHA-256 checked before use; no weights; no repository code run; "
                          "no tokenizer file is committed to this repository",
          "adapters": status}
    return {"csv": buf.getvalue(), "summary": measure.dumps(summary), "manifest": measure.dumps(fm),
            "report": render_report(summary, fm)}


def _row(s: dict) -> str:
    return R._row(s)


def render_report(summary: dict, fm: dict) -> str:
    st = fm["adapters"][ERGO.key]
    new, refm = summary["models"], summary["reference_models"]
    head = ("| Σ AR | Σ EN | **TTR** | Token tax | Median | Min–max | TTR without 34, 35, 108 |",
            "|---:|---:|---:|---:|---:|---:|---:|")
    L = [f"# ATTI {F.CORPUS}: Amazon Ergo 1.0 ({len(summary['articles'])} pairs)\n",
         "> **Experimental result.** The corpus was accepted by the maintainer for comparative tokenization "
         "benchmarking (see the README); its hash-bound manifest keeps the PROVISIONAL label. Same 100 pairs, "
         "texts, whitespace normalization, metrics and special-token policy as the existing content-only "
         "results, which are read unchanged.\n",
         "The benchmark measures tokenizer efficiency on input text (`raw_content_tokens`). It excludes special "
         "tokens and chat framing. Arabic model proficiency requires a separate evaluation.\n"]
    if st["status"] != "MEASURED":
        L += [f"**Status: {st['status']}.** " + (st.get("reason") or
              f"Equivalent to {st.get('equivalent_to')} ({st.get('equivalence', {}).get('scope')})."), ""]
    L += ["## Content-only comparison (`raw_content_tokens`)\n",
          "TTR = Σ Arabic tokens / Σ English tokens; token tax = (TTR − 1) × 100. Median and range are over the "
          "100 per-article ratios. The primary ranking covers the evaluated bilingual tokenizers that pass "
          "the eligibility rules on these 100 pairs. The existing CSV rows are checked against the corpus "
          "manifest and published summaries.\n",
          "| # | Tokenizer | Set | " + head[0][2:], "|---:|---|---|" + head[1][1:]]
    primary = [(s["tokenizer_name"] + f" ({s['tokenizer_developer']})", "**new**", s)
               for s in new.values() if s["ranking"] == "primary"]
    primary += [(s.get("tokenizer_name", s["display"]), s["results"], s)
                for s in refm.values() if s["ranking"] == "primary"]
    for i, (name, kind, s) in enumerate(sorted(primary, key=lambda x: x[2]["ttr"]), 1):
        L.append(f"| {i} | {name} | {kind} | {_row(s)} |")
    sep = [s for s in (*new.values(), *refm.values()) if s["ranking"] == "separate"]
    if sep:
        L += ["", "Reported separately (English tokens per 1,000 characters above "
              f"{R.ENGLISH_FLAG}× the median; ratio driven by the English denominator): "
              + "; ".join(f"{s.get('tokenizer_name', s['display'])} TTR {s['ttr']:.4f}" for s in sep) + "."]
    L += ["", "## Per-language efficiency\n",
          "| Tokenizer | AR tok/1k chars | EN tok/1k chars | EN vs median |", "|---|---:|---:|---:|"]
    for s in new.values():
        L.append(f"| {s['tokenizer_name']} (new) | {s['ar_tokens_per_1000_chars']:.1f} | "
                 f"{s['en_tokens_per_1000_chars']:.1f} | {s['en_tokens_per_1000_chars_vs_median']:.2f}× |")
    for s in sorted(refm.values(), key=lambda s: s["ar_tokens_per_1000_chars"]):
        L.append(f"| {s.get('tokenizer_name', s['display'])} | {s['ar_tokens_per_1000_chars']:.1f} | "
                 f"{s['en_tokens_per_1000_chars']:.1f} | |")
    for s in new.values():
        d = s["ttr_pct_diff_vs"]
        L += ["", f"Ergo's TTR differs by {d['qwen']:+.1f}% from Qwen2.5, {d['mistral']:+.1f}% from Mistral and "
              f"{d['gemma3_via_fanar2']:+.1f}% from the Gemma 3 tokenizer (shipped by Fanar 2), whose vocabulary "
              "it partly shares."]
    ctx = summary["api_input_tokens_context"]
    L += ["", "## Context only: provider counting endpoints (`api_input_tokens`)\n",
          "Each count includes the provider's message framing, which can pull the ratio toward 1. "
          "The primary ranking uses content-only counts.\n",
          "| Model | Σ AR | Σ EN | TTR | Median |", "|---|---:|---:|---:|---:|"]
    for s in sorted(ctx["models"].values(), key=lambda s: s["ttr"]):
        L.append(f"| {s['display']} | {s['ar_tokens_total']:,} | {s['en_tokens_total']:,} | {s['ttr']:.4f} | "
                 f"{s['median_article_ratio']:.4f} |")
    c, x = st.get("official_crosscheck", {}), st.get("isolated_crosscheck", {})
    ov = x.get("chat_template_overhead", {}).get("tokens_added_for_one_user_message", {})
    L += ["", "## Model and tokenizer\n",
          "| Field | Value |", "|---|---|",
          f"| Model | {st['display']} ({st['model_developers']}; {st['model_country']}) |",
          f"| Repository @ revision | `{st['repo_id']}@{st['revision']}` |",
          f"| Tokenizer | {st['tokenizer_name']}: {st['tokenizer_type']}; {st['tokenizer_origin']} |",
          f"| Vocabulary | {st.get('vocab_size', 0):,} (including added tokens) |",
          f"| Model license | {st['model_license']} |",
          f"| Tokenizer terms | {st['tokenizer_terms']} |",
          f"| Status | **{st['status']}** |", "",
          "Asset SHA-256s and byte sizes: `manifest/ergo_tokenizer.json`. " + st["source_note"], "",
          "## Verification\n",
          f"- Guards on all {st['checks']['texts']} texts: {st['checks']['guards']}. Failed texts: "
          f"{st['checks']['failed_texts']}. Round-trip: {st['checks'].get('round_trip', 'n/a')}.",
          f"- Runtime: {st['runtime']}."]
    if c:
        L.append(f"- Executed on every run: {c['identical_ids']}/{c['texts']} texts give identical ids with "
                 f"{c['reference']}.")
    if st.get("default_call_check"):
        L.append(f"- Default call: {st['default_call_check']['note']} "
                 f"({st['default_call_check']['identical_ids']}/{st['default_call_check']['texts']} texts).")
    if x:
        L.append(f"- Isolated cross-check ({x['date']}): {x['reference']}; {x['texts']}: {x['result']}. "
                 f"Fixture: `{x['fixture']}` ({x['fixture_note']}).")
    if st["status"] == "MEASURED":
        L.append(f"- Distinct from every previously evaluated content-only tokenizer ({len(st['compared_with'])} "
                 "compared by ids digest over the 200 texts).")
    overlap = st.get("base_vocab_overlap_with_gemma3")
    if overlap:
        shared = overlap["shared_base_pieces"]
        ergo_pieces, gemma_pieces, union = (overlap[key] for key in (
            "ergo_base_pieces", "gemma3_base_pieces", "union_base_pieces"))
        L += ["", "## Base vocabulary overlap with Gemma 3\n",
              f"The pinned files share {shared:,} exact piece strings, or {shared / ergo_pieces:.2%} of Ergo's "
              f"{ergo_pieces:,} base entries and {shared / gemma_pieces:.2%} of Gemma 3's "
              f"{gemma_pieces:,} base entries. The Jaccard overlap is {shared / union:.2%} "
              f"({shared:,} / {union:,} distinct strings in the union). The comparison uses the keys of "
              "`model.vocab` in each `tokenizer.json` and excludes the separate `added_tokens` list. "
              "It compares neither token IDs nor merge rules. The Gemma 3 file is the pinned copy from Fanar 2."]
    L += ["", "## Method and limitations\n",
          "- Special tokens and chat-template overhead are excluded, as for every `raw_content_tokens` result. "
          "For scale, the shipped chat template adds "
          + ", ".join(f"{v} tokens ({k})" for k, v in ov.items())
          + " to a single user message; this is an observation only and is not part of any count.",
          "- " + x.get("control_strings", ""),
          "- The model card lists English and describes a software-engineering model. The vocabulary comparison "
          "provides no evidence of tokenizer ancestry or intentional Arabic optimization.",
          "- One law, one translation; no statistical significance is claimed for differences between tokenizers.",
          "- Verification failures abort before benchmark outputs are written. A run that would change "
          "protected Ergo evidence or measurements exits with code 4.",
          f"- Hub metadata, license and documentation checked on {CHECKED_ON}."]
    return "\n".join(L) + "\n"
