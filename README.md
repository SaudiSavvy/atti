# ATTI: Arabic Token Tax Index

[![CI](https://github.com/SaudiSavvy/atti/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/SaudiSavvy/atti/actions/workflows/ci.yml)

How many more tokens does it take to say the same thing in Arabic than in English?

ATTI measures this on parallel legal text: 100 articles of the current Saudi Labor Law, in the government-published Arabic and the ministry's published English translation. For each model, the **Token Tax Ratio** is

```
TTR = Σ Arabic tokens / Σ English tokens   (over the same 100 article pairs)
```

so 1.0 means parity and 2.0 means Arabic costs twice as many tokens. All three corpora underwent substantive bilingual semantic review and were accepted by the maintainer for comparative tokenization benchmarking. Human review: **COMPLETE**. Corpora (`pilot`, `expanded_v1`, `current_law_v2`): **ACCEPTED**. See [review provenance](docs/methodology.md#review-provenance).

## Results

### Bilingual tokenizer comparison

Nine distinct tokenizers qualified for the primary ranking on the accepted `current_law_v2` corpus of 100 Arabic–English article pairs. The ranking covers these evaluated tokenizers and uses aggregate TTR in ascending order. Counts use `raw_content_tokens`: local encoding of article text, with special tokens and chat framing excluded. Token tax is `(TTR − 1) × 100`. The last column drops Articles 34, 35 and 108 because of known alignment issues. The primary order is the same on the remaining 97 pairs.

| Rank | Tokenizer | Σ AR | Σ EN | TTR | Token tax | Median article ratio | TTR without 34, 35, 108 |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | ALLaM | 6,097 | 7,645 | 0.7975 | −20.2% | 0.8011 | 0.7952 |
| 2 | K2 Horizon (also Jais 3) | 6,015 | 7,202 | 0.8352 | −16.5% | 0.8295 | 0.8321 |
| 3 | Amazon Ergo 1.0 | 7,506 | 7,263 | 1.0335 | +3.3% | 1.0483 | 1.0303 |
| 4 | Gemma 3 (via Fanar 2) | 8,780 | 7,279 | 1.2062 | +20.6% | 1.2301 | 1.2029 |
| 5 | DeepSeek V4.1 Flash 1017 | 9,693 | 7,248 | 1.3373 | +33.7% | 1.3505 | 1.3339 |
| 6 | Qwen2.5-3B-Instruct (AceGPT v2 corpus-equivalent) | 9,811 | 7,293 | 1.3453 | +34.5% | 1.3559 | 1.3404 |
| 7 | GLM-5.3 Flash | 10,609 | 7,277 | 1.4579 | +45.8% | 1.4605 | 1.4543 |
| 8 | Kimi K3.1 Pro | 12,564 | 7,251 | 1.7327 | +73.3% | 1.7590 | 1.7297 |
| 9 | Mistral-7B-Instruct-v0.3 | 23,970 | 7,921 | 3.0261 | +202.6% | 3.0227 | 3.0218 |

The table measures input tokenizer efficiency on this corpus. Arabic comprehension and generation require separate model evaluations. AraGPT2 Mega is reported separately because its English tokens per 1,000 characters exceed 1.5× the median across measured content-only tokenizers. Corpus-equivalent tokenizers share one rank. ArabianGPT V2 failed the coverage guard and Falcon-H1 Arabic lacked a verifiable public tokenizer.

### Provider API counts

Each article is sent as a one-message request to the provider's token-counting endpoint (`api_input_tokens`).

| Model | Σ AR | Σ EN | TTR | Median per article | TTR without 34, 35, 108 |
|---|---:|---:|---:|---:|---:|
| GPT-6.2 Sol | 8,689 | 7,838 | **1.109** | 1.111 | 1.105 |
| Gemini 4 Neon | 12,044 | 10,662 | **1.130** | 1.130 | 1.127 |
| Claude Opus 5.5 | 18,228 | 11,919 | **1.529** | 1.502 | 1.528 |

API counts include the provider's message framing (Gemini reports 35 tokens for the single character `a`). Framing varies by provider and can pull ratios toward 1.0. This method has no place in the primary tokenizer ranking.

### Arabic-focused and Arab-developed tokenizers

`atti regional` measures seven more released tokenizers with the same `raw_content_tokens` method on the same 100 pairs. Every reported count passed the same guards: no truncation, no special or unknown tokens, and a decode round-trip. The round-trip is exact except for each tokenizer's own normalization: K2 Horizon's NFC normalizer puts the combining marks of 4 Arabic texts in canonical order, as Qwen2.5's does, and AraGPT2 adds a leading space. Token tax is (TTR − 1) × 100; a negative tax means the Arabic needs fewer tokens than the English. Their rows appear in the comparison above. Tokenizer and model developers are listed separately because they can differ.

- **The savings come from more efficient Arabic tokenization.** On these 100 pairs, ALLaM's and K2 Horizon's tokenizers use about 38% fewer Arabic tokens than Qwen2.5's. Their English counts, 7,645 and 7,202, fall within the range of the other bilingual tokenizers (7,202–7,921).
- **Tokenizer origin can differ from model origin.** Fanar 2 uses Google's Gemma 3 tokenizer unchanged, and AceGPT v2 uses Qwen1.5's. Jais 3 keeps K2 Horizon's tokenizer, so the two models share one row. AceGPT's and Qwen2.5's tokenizers give identical ids on all 200 texts but are not identical: 19 added-token strings encode differently.
- **AraGPT2 Mega (American University of Beirut, Lebanon) is reported separately:** 5,942 Arabic and 13,796 English tokens (TTR 0.431). Its Arabic count is the lowest measured, but inefficient English tokenization amplifies its low ratio: as an Arabic-only tokenizer, it needs 1.9× the median tokens per English character. It was trained on text with diacritics removed and punctuation padded, and its model card asks for the arabert preprocessor. ATTI applies no preprocessing beyond whitespace normalization, so these counts describe the text as published.
- **Not measured:** ArabianGPT V2 was excluded because its tokenizer maps Arabic diacritics to the unknown token in 48 texts. Falcon-H1 Arabic has no public tokenizer, and the standard Falcon-H1 tokenizer was not substituted.

These results are experimental; their outputs are separate from the v0.1.0 artifacts. Full regional table, provenance, licenses and pinned revisions: [`reports/current_law_v2_regional.md`](reports/current_law_v2_regional.md) and `manifest/regional_tokenizers.json`.

### Amazon Ergo 1.0

`atti ergo` measures the tokenizer released with Amazon Ergo 1.0 (`Amazon-FMR/Ergo`, revision `746d7568…`, released 2026-12-01) with the same `raw_content_tokens` method, guards and metrics on the same 100 pairs. The command downloads three SHA-256-pinned tokenizer files and performs local encoding without model weights or inference.

- **Per-language efficiency.** Ergo used 277.2 tokens per 1,000 Arabic characters and 186.0 per 1,000 English characters. Its TTR is 14.3% lower than the Gemma 3 result on these pairs.
- **Base vocabulary overlap.** Ergo and the Gemma 3 tokenizer shipped with Fanar 2 share 189,375 exact strings from their `tokenizer.json` base vocabularies. Each has 262,144 base entries, giving 72.24% of either vocabulary and 56.54% of their union. This measures string overlap and provides no evidence of tokenizer ancestry or intentional Arabic optimization.
- **Verification.** All 200 texts passed the encoding guards and exact round-trip. Every run checks identical IDs with SentencePiece using the pinned `tokenizer.model`. An independent run with the built-in Transformers 5.25.0 `ErgoTokenizer` also matched all 200 texts.
- **Model scope.** Amazon's model card lists English and describes a software-engineering model. To assess Arabic model proficiency, evaluate the model on Arabic tasks.

Full report, provenance and license notes: [Ergo report](reports/current_law_v2_ergo.md) · [Ergo manifest](manifest/ergo_tokenizer.json)

Per-article rows: [`results/current_law_v2.csv`](results/current_law_v2.csv) (Qwen, Mistral), [`results/current_law_v2_frontier.csv`](results/current_law_v2_frontier.csv) (DeepSeek, GLM, Kimi, Claude, GPT), [`results/current_law_v2_gemini.csv`](results/current_law_v2_gemini.csv), [`results/current_law_v2_regional.csv`](results/current_law_v2_regional.csv) and [`results/current_law_v2_ergo.csv`](results/current_law_v2_ergo.csv). Every aggregate above can be recomputed from those five files. Generated reports: [`current_law_v2`](reports/current_law_v2.md), [`frontier`](reports/current_law_v2_frontier.md), [`gemini`](reports/current_law_v2_gemini.md), [`regional`](reports/current_law_v2_regional.md), [`ergo`](reports/current_law_v2_ergo.md).

## How it works

- **Sources.** The Arabic is the HRSD consolidated PDF of the law (amendments through Royal Decree M/44), pinned by SHA-256. The English comes from the HRSD's English pages. The texts belong to their publishers. They are downloaded at run time and never committed; the repo stores only URLs, article IDs and hashes.
- **Pairs.** An article is eligible only if the PDF text matches the HRSD Arabic web page character for character, it is not repealed, and exactly one matching English article exists. Nothing in the official texts is repaired.
- **Selection.** 100 articles are drawn deterministically across the law's Parts and three length strata, without consulting token counts.
- **Review.** The maintainer carried out a substantive bilingual semantic review of every pair and accepted all three corpora for comparative tokenization benchmarking. An AI agent also read every pair side by side; its notes are recorded per article. Six drawn pairs whose English changes a legal element (a condition, threshold, sanction, and so on) were excluded, and the draw moved on to the next article in the same Part.
- **Counting.** Only whitespace is normalized. Local tokenizers are pinned by revision and file hash, and run-time guards reject any count with truncation, special tokens or uncovered characters.

[`docs/methodology.md`](docs/methodology.md) documents extraction, eligibility, selection, review, validation guards and the earlier corpora, and states [what the tests prove, and what they don't](docs/methodology.md#what-the-tests-prove-and-what-they-dont).

## Reproduce

Requires [uv](https://docs.astral.sh/uv/). The tokenizer results need no GPU and no API keys.

```bash
uv sync
uv run pytest -m "not network" -q   # offline: check and recompute the committed results
uv run atti v2-fetch                # download the HRSD sources into data/ (polite, cached)
uv run atti v2                      # rebuild the Qwen and Mistral results from the sources
uv run pytest -q                    # everything, incl. re-tokenizing all 100 pairs with DeepSeek, GLM and Kimi
uv run atti regional                # re-measure the Arabic-focused tokenizers (tokenizer files only)
uv run atti ergo                    # re-measure Amazon Ergo 1.0 (tokenizer files only)
git status                          # nothing committed should have changed
```

`atti regional` downloads about 110 MB of pinned tokenizer files, never model weights, into `data/`. ALLaM is counted with the official `sentencepiece` 0.2.1 runtime, which `uv sync` installs from the `regional` dependency group; the `atti` package does not depend on it. The command writes only the `*_regional` files. It exits with code 2 and writes nothing if a pinned file cannot be downloaded or verified, and with code 4 if a run would change a published regional result. `atti ergo` downloads about 38 MB (Ergo's `tokenizer.json`, `tokenizer.model` and `tokenizer_config.json`), reads the regional tokenizer cache for its comparison, writes only the `*_ergo` files and uses the same exit codes.

In a fresh clone, the full test run skips 7 tests that need the API count caches, which stay on the machine that measured the counts.

The API counts cannot be reproduced without keys. When `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` or `GEMINI_API_KEY` is set, `atti frontier` and `atti gemini` re-measure by calling the providers. They validate everything before writing and never drop, change or downgrade a published result, so in a fresh clone without keys they stop with exit code 4 and write nothing. Hosted tokenizers can change without notice, so fresh API counts may differ from the committed ones; such runs are also refused. To re-measure from scratch, delete the published files first.

All commands, outputs and exit codes: [`docs/methodology.md`](docs/methodology.md#commands-and-exit-codes).

## Earlier corpora

The project started with a 10-article pilot and a 30-article `expanded_v1`. Both used the 2005 base text from the Bureau of Experts and measured only Qwen and Mistral. They are frozen and still reproduce (`atti pilot`, `atti expanded`):

| Corpus | Pairs | Qwen TTR | Mistral TTR |
|---|---:|---:|---:|
| `pilot` | 10 | 1.437 | 3.171 |
| `expanded_v1` | 30 | 1.410 | 3.203 |
| `current_law_v2` | 100 | 1.345 | 3.026 |

[`reports/current_law_v2.md`](reports/current_law_v2.md) separates how much of that drift comes from the newer source texts and how much from the larger sample.

## Limitations

- **Accepted for benchmarking, not certified as legally equivalent.** All three corpora underwent substantive bilingual semantic review and were accepted by the maintainer for comparative tokenization benchmarking. Acceptance covers use as a tokenization benchmark; it does not certify legal equivalence. The maintainer noted textual observations on `expanded_v1` Articles 32 and 70 that do not affect their inclusion. Independent external validation has not been performed. Reports, manifests and release notes generated before the acceptance keep their PROVISIONAL label and their "not human-approved" or "no human has reviewed" wording as published, hash-bound artifacts; that wording is superseded. The published pilot report says the pairs were "reviewed manually"; its recorded per-article notes (`manifest/review.json`) were written by the AI agent. See [review provenance](docs/methodology.md#review-provenance).
- **Texts as published, not verified translations.** ATTI measures the official texts as published and does not claim they are legally equivalent. Three retained pairs diverge: Article 34's English reverses which permit cannot substitute for which, Article 35 uses "or" where the Arabic has "and", and Article 108's nested list labels make its cross-reference misleading. The sensitivity columns above show that these pairs barely affect the results. Details: [`reports/current_law_v2_discrepancies.md`](reports/current_law_v2_discrepancies.md).
- **Source quirks are kept, not fixed.** The English pages mislabel Articles 101, 197 and 219, list numbering differs between languages in a few articles, and two typos are kept verbatim. Requiring two identical Arabic renderings also biases the pool toward articles without complex lists or layout.
- **API counts have weaker provenance.** The committed Claude, GPT and Gemini counts predate the current cache format. They are replayed from a cache whose counts must reproduce the committed CSVs, but provider, adapter-version and text-identity metadata were never recorded for them and are not reconstructed.
- **API counts are a snapshot.** Hosted tokenizers can change without a version change. The Gemini counts are dated 2026-11-24; no date was recorded for the Claude and GPT counts.
- **Narrow scope.** One law, one document type and one translation. The English is the ministry's published translation, whose official status is not stated. No statistical significance is claimed for differences between models.

## License

The code is released under the [MIT License](LICENSE). It covers this project's own code, documentation, token counts and derived results. It does not cover the Saudi legal texts, which belong to their publishers and are never redistributed here, or third-party tokenizer files and model weights, which keep their own licenses.

## Acknowledgments

Developed with the assistance of Claude Opus 5.5 and DeepSeek V4.1 Flash.
