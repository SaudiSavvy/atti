"""Amazon Ergo 1.0: pins, separation from published artifacts, guards, metrics, reproducibility, failure
handling."""

import csv
import hashlib
import json
import re
import shutil
import statistics
from dataclasses import replace
from fractions import Fraction

import pytest

from atti import adapters, cli, measure, v2
from atti import ergo as E
from atti import frontier as F
from atti import gemini
from atti import regional as R
from atti import tokenization
from tests.conftest import ROOT


# ---------------------------------------------------------------- pins and provenance

def test_spec_pinned_and_tokenizer_files_only():
    s = E.ERGO
    assert (s.repo_id, s.revision) == ("Amazon-FMR/Ergo", "746d7568105afa62f08e88f7632cef007897e1be")
    assert s.method == adapters.RAW_CONTENT and s.kind == "tokenizers"
    for assets in (s.assets, s.crosscheck_assets):
        assert all(re.fullmatch(r"[0-9a-f]{64}", d) for d in assets.values())
        assert set(assets) <= E.ASSET_ALLOWLIST and not any(n.endswith(adapters.WEIGHT_SUFFIXES) for n in assets)
    assert s.assets == {"tokenizer.json": "c93b11a3d64e1cd925d2264178fce1741f31bf44d20ee1f2259ea2bdd01f8282",
                        "tokenizer_config.json": "de4a4da1aa15630d853359abaae977b0dc5c1566b97b0925eacdc03942e2b627"}
    assert s.crosscheck_assets == {"tokenizer.model": "8146667a1240dd1078cb744fed064230b0d86fdfeda5321d749cb9109a9e5431"}
    assert E.ASSET_ALLOWLIST == {"tokenizer.json", "tokenizer.model", "tokenizer_config.json"}
    for f in ("model_country", "model_developers", "model_license", "tokenizer_name", "tokenizer_developer",
              "tokenizer_type", "tokenizer_origin", "tokenizer_terms"):
        assert getattr(s, f), f
    assert "Acceptable Use Policy" in s.tokenizer_terms and "not assessed" in s.tokenizer_terms


def test_not_in_any_existing_set():
    existing = {t.repo_id for t in tokenization.TOKENIZERS} | {x.repo_id for x in (*F.LOCAL, *R.SPECS)}
    assert E.ERGO.repo_id not in existing
    assert E.ERGO.key not in {x.key for x in (*F.ALL, *R.SPECS, gemini.GEMINI)}


def test_outputs_separate_from_published_artifacts():
    published = set(json.loads((ROOT / "tests" / "historical_sha256.json").read_text()))
    published |= {str(p) for p in (*F.OUTPUTS.values(), *v2.OUTPUTS.values(), *gemini.OUTPUTS.values(),
                                   *R.OUTPUTS.values())}
    assert not {str(p) for p in E.OUTPUTS.values()} & published
    assert all("ergo" in str(p) for p in E.OUTPUTS.values())
    assert E.HF_CACHE not in (F.HF_CACHE, R.HF_CACHE)


def test_no_tokenizer_file_committed():
    import subprocess

    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert not any(n.rsplit("/", 1)[-1] in E.ASSET_ALLOWLIST | {"LICENSE.md", "chat_template.jinja"}
                   for n in tracked.splitlines())


# ---------------------------------------------------------------- committed outputs

@pytest.fixture(scope="module")
def outputs():
    with (ROOT / E.OUTPUTS["csv"]).open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return (rows, json.loads((ROOT / E.OUTPUTS["summary"]).read_text()),
            json.loads((ROOT / E.OUTPUTS["manifest"]).read_text()))


def test_status_and_evidence(outputs):
    rows, summary, fm = outputs
    st = fm["adapters"]["amazon-ergo-1.0"]
    assert st["status"] == "MEASURED" and set(fm["adapters"]) == {"amazon-ergo-1.0"}
    assert st["checks"]["texts"] == 200 and st["checks"]["failed_texts"] == 0
    assert st["checks"]["round_trip"] == "exact"
    assert st["runtime"].startswith("tokenizers 0.22.1 ") and st["vocab_size"] == 262144
    assert st["official_crosscheck"]["identical_ids"] == st["official_crosscheck"]["texts"] == 200
    assert "sentencepiece 0.2.1" in st["official_crosscheck"]["reference"]
    assert st["default_call_check"]["identical_ids"] == 200
    assert len(st["compared_with"]) == 9  # Qwen, Mistral, DeepSeek, GLM, Kimi, ALLaM, Jais 3, Fanar 2, AraGPT2
    assert {r["model_key"] for r in rows} == {"amazon-ergo-1.0"}
    assert all(r["measurement_method"] == adapters.RAW_CONTENT for r in rows)
    assert fm["corpus_status"] == "provisional" and summary["status"] == "PROVISIONAL"


def test_ids_distinct_from_every_existing_tokenizer(outputs):
    _, _, fm = outputs
    digest = fm["adapters"]["amazon-ergo-1.0"]["checks"]["ids_sha256"]
    reg = json.loads((ROOT / R.OUTPUTS["manifest"]).read_text())["adapters"]
    regsum = json.loads((ROOT / R.OUTPUTS["summary"]).read_text())
    others = [a["checks"]["ids_sha256"] for a in reg.values() if "ids_sha256" in a.get("checks", {})]
    others += [m["ids_sha256"] for m in regsum["reference_models"].values()]
    assert digest not in others and len(others) >= 9


def test_accepted_numbers(outputs):
    _, summary, _ = outputs
    s = summary["models"]["Amazon-FMR/Ergo"]
    assert (s["ar_tokens_total"], s["en_tokens_total"]) == (7506, 7263)
    assert round(s["ttr"], 4) == 1.0335 and round(s["median_article_ratio"], 4) == 1.0483
    assert s["ranking"] == "primary"


def test_statistics_and_sensitivity_recompute_exactly(outputs):
    rows, summary, _ = outputs
    manifest = json.loads((ROOT / v2.MANIFEST_PATH).read_text())
    by_key = {a["key"]: a for a in manifest["articles"]}
    assert [r["article"] for r in rows] == list(by_key)
    for r in rows:
        a = by_key[r["article"]]
        assert (r["article_id"], r["ar_sha256"], r["en_sha256"]) == (a["id"], a["ar_sha256"], a["en_sha256"])
        assert (int(r["ar_chars"]), int(r["en_chars"])) == (a["ar_chars"], a["en_chars"])
        assert r["tokenizer_revision_or_api_model"] == E.ERGO.revision
    s = summary["models"]["Amazon-FMR/Ergo"]
    ar, en = [int(r["ar_tokens"]) for r in rows], [int(r["en_tokens"]) for r in rows]
    assert (s["ar_tokens_total"], s["en_tokens_total"]) == (sum(ar), sum(en))
    assert s["ttr"] == float(Fraction(sum(ar), sum(en)))
    assert s["token_tax_pct"] == pytest.approx((s["ttr"] - 1) * 100)
    ratios = [Fraction(a, e) for a, e in zip(ar, en)]
    assert s["median_article_ratio"] == float(statistics.median(ratios))
    assert (s["min_article_ratio"], s["max_article_ratio"]) == (float(min(ratios)), float(max(ratios)))
    arc, enc = sum(int(r["ar_chars"]) for r in rows), sum(int(r["en_chars"]) for r in rows)
    assert s["ar_tokens_per_1000_chars"] == float(Fraction(1000 * sum(ar), arc))
    assert s["en_tokens_per_1000_chars"] == float(Fraction(1000 * sum(en), enc))
    keep = [i for i, r in enumerate(rows) if r["article"] not in ("34", "35", "108")]
    assert len(keep) == 97
    assert s["ttr_without_34_35_108"] == float(Fraction(sum(ar[i] for i in keep), sum(en[i] for i in keep)))
    assert measure.validate_rows(rows, manifest) == []


def test_comparison_reads_published_results_unchanged(outputs):
    _, summary, _ = outputs
    published = json.loads((ROOT / F.OUTPUTS["summary"]).read_text())["models"]
    published.update(json.loads((ROOT / R.OUTPUTS["summary"]).read_text())["models"])
    ref = summary["reference_models"]
    assert set(ref) == {m for m, s in published.items() if s["measurement_method"] == adapters.RAW_CONTENT}
    for m, s in ref.items():
        for f in ("ar_tokens_total", "en_tokens_total", "ttr", "median_article_ratio"):
            assert s[f] == published[m][f]
    api = summary["api_input_tokens_context"]["models"]
    assert set(api) == {"claude-opus-5-5", "gpt-6.2-sol", "gemini-4-neon"}
    assert all(s["measurement_method"] == adapters.API_INPUT for s in api.values())


def test_report_regenerates_and_keeps_methods_apart(outputs):
    _, summary, fm = outputs
    rep = (ROOT / E.OUTPUTS["report"]).read_text(encoding="utf-8")
    assert E.render_report(summary, fm) == rep
    ranking = rep.split("## Content-only comparison")[1].split("## Per-language")[0]
    context = rep.split("## Context only")[1].split("## Model and tokenizer")[0]
    for s in (*F.API, gemini.GEMINI):
        assert s.display not in ranking and s.display in context
    assert "AraGPT2" not in ranking.split("Reported separately")[0]
    assert "chat-template overhead are excluded" in rep and "observation only" in rep


def test_overlap_uses_base_vocab_denominator(outputs):
    _, _, fm = outputs
    overlap = fm["adapters"][E.ERGO.key]["base_vocab_overlap_with_gemma3"]
    assert overlap["reference"]["tokenizer_json_sha256"] == R.FANAR2.assets["tokenizer.json"]
    assert overlap["ergo_base_pieces"] == overlap["gemma3_base_pieces"] == 262_144
    assert overlap["shared_base_pieces"] == 189_375
    assert overlap["union_base_pieces"] == 334_913


def test_comparison_rejects_row_from_other_corpus(outputs, monkeypatch):
    _, _, fm = outputs
    references = E.existing_content_rows(ROOT)
    next(iter(references.values()))[0]["ar_sha256"] = "0" * 64
    monkeypatch.setattr(E, "existing_content_rows", lambda root: references)
    manifest = json.loads((ROOT / v2.MANIFEST_PATH).read_text())
    with pytest.raises(E.ErgoError, match="published row differs from the corpus manifest"):
        E.build_outputs(ROOT, manifest, [], fm["adapters"])


# ---------------------------------------------------------------- needs the pinned tokenizer files

REF = json.loads((ROOT / "tests" / "ergo_reference_ids.json").read_text(encoding="utf-8"))


@pytest.mark.network
def test_counter_reproduces_official_transformers_ids():
    c = R.load(E.ERGO, ROOT / E.HF_CACHE)
    for text, ref in zip(REF["samples"], REF["ids"]):
        assert c.tok.encode(text, add_special_tokens=False).ids == ref, text
        assert c.tok.encode(text).ids == ref, text  # the default call adds nothing


@pytest.mark.network
def test_literal_control_string_is_refused():
    c = R.load(E.ERGO, ROOT / E.HF_CACHE)
    with pytest.raises(tokenization.TokenCountError, match="special/unknown"):
        c.ids("<ctrl0> literal")


@pytest.mark.network
def test_rows_reproduce_byte_for_byte(outputs):
    rows, _, _ = outputs
    m = json.loads((ROOT / v2.MANIFEST_PATH).read_text())
    records = v2.verify(m, ROOT / v2.RAW)
    fresh = measure.measure_rows(E.ERGO, R.load(E.ERGO, ROOT / E.HF_CACHE), records, m, rows[0]["measurement_meta"])
    assert [{k: str(v) for k, v in r.items()} for r in fresh] == rows
    assert adapters.weights_present(ROOT / E.HF_CACHE) == []


def _sandbox(tmp_path, link_ergo_cache=True):
    for d in ("manifest", "results", "reports"):
        shutil.copytree(ROOT / d, tmp_path / d)
    (tmp_path / "data").mkdir()
    for d in ("raw_v2", "hf", F.HF_CACHE.name, R.HF_CACHE.name) + ((E.HF_CACHE.name,) if link_ergo_cache else ()):
        (tmp_path / "data" / d).symlink_to(ROOT / "data" / d)
    return tmp_path


def _hashes(root):
    return {str(p): hashlib.sha256((root / p).read_bytes()).hexdigest() for p in E.OUTPUTS.values()}


@pytest.mark.network
def test_full_run_regenerates_every_ergo_artifact_and_touches_nothing_else(tmp_path):
    root = _sandbox(tmp_path)
    E.run(root)
    assert _hashes(root) == _hashes(ROOT)
    for d in ("manifest", "results", "reports"):
        for p in (ROOT / d).iterdir():
            assert (root / d / p.name).read_bytes() == p.read_bytes(), p


@pytest.mark.network
def test_tampered_asset_pin_fails_closed(tmp_path, monkeypatch, capsys):
    root = _sandbox(tmp_path)
    monkeypatch.setattr(E, "ERGO", replace(E.ERGO, assets={**E.ERGO.assets, "tokenizer.json": "0" * 64}))
    monkeypatch.chdir(root)
    before = _hashes(root)
    assert cli.main(["ergo"]) == 2
    assert "AssetIntegrityError" in capsys.readouterr().err
    assert _hashes(root) == before


@pytest.mark.network
def test_crosscheck_disagreement_fails_closed(tmp_path, monkeypatch):
    root = _sandbox(tmp_path)
    real = R.sentencepiece_processor

    class OneOff:
        def __init__(self, sp):
            self.sp, self.calls = sp, 0

        def encode(self, text, out_type=int):
            self.calls += 1
            ids = self.sp.encode(text, out_type=out_type)
            return ids + [0] if self.calls == 1 else ids

    def patched(model_file):  # only Ergo's reference model disagrees; ALLaM's runtime is untouched
        sp, version = real(model_file)
        ours = hashlib.sha256(model_file.read_bytes()).hexdigest() == E.ERGO.crosscheck_assets["tokenizer.model"]
        return (OneOff(sp) if ours else sp), version

    monkeypatch.setattr(R, "sentencepiece_processor", patched)
    before = _hashes(root)
    with pytest.raises(E.ErgoError, match="cross-check failed: 199/200"):
        E.run(root)
    assert _hashes(root) == before


@pytest.mark.network
def test_offline_cache_miss_fails_closed(tmp_path, monkeypatch):
    import huggingface_hub
    from huggingface_hub.errors import LocalEntryNotFoundError

    root = _sandbox(tmp_path, link_ergo_cache=False)
    (root / E.HF_CACHE).mkdir()
    real = huggingface_hub.hf_hub_download

    def offline(repo_id, *a, **k):
        if repo_id == E.ERGO.repo_id:
            raise LocalEntryNotFoundError("offline mode is enabled and the file is not cached")
        return real(repo_id, *a, **k)

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", offline)
    before = _hashes(root)
    with pytest.raises(E.ErgoError, match="not in the local cache"):
        E.run(root)
    assert _hashes(root) == before


@pytest.mark.network
def test_changed_evidence_is_refused_with_exit_4(tmp_path, monkeypatch, capsys):
    root = _sandbox(tmp_path)
    path = root / E.OUTPUTS["manifest"]
    doc = json.loads(path.read_text())
    doc["adapters"]["amazon-ergo-1.0"]["checks"]["ids_sha256"] = "0" * 64
    path.write_text(measure.dumps(doc))
    monkeypatch.chdir(root)
    before = _hashes(root)
    assert cli.main(["ergo"]) == 4
    assert "published verification evidence would change" in capsys.readouterr().err
    assert _hashes(root) == before


@pytest.mark.network
def test_changed_published_rows_are_refused(tmp_path):
    root = _sandbox(tmp_path)
    path = root / E.OUTPUTS["csv"]
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    head, first = lines[0], lines[1].split(",")
    col = head.strip().split(",").index("ar_tokens")
    first[col] = str(int(first[col]) + 1)
    path.write_text(head + ",".join(first) + "".join(lines[2:]), encoding="utf-8")
    before = _hashes(root)
    with pytest.raises(measure.PublishedResultsError, match="would change"):
        E.run(root)
    assert _hashes(root) == before
