# ATTI current_law_v2: Amazon Ergo 1.0 (100 pairs)

> **Experimental result.** The corpus was accepted by the maintainer for comparative tokenization benchmarking (see the README); its hash-bound manifest keeps the PROVISIONAL label. Same 100 pairs, texts, whitespace normalization, metrics and special-token policy as the existing content-only results, which are read unchanged.

The benchmark measures tokenizer efficiency on input text (`raw_content_tokens`). It excludes special tokens and chat framing. Arabic model proficiency requires a separate evaluation.

## Content-only comparison (`raw_content_tokens`)

TTR = Σ Arabic tokens / Σ English tokens; token tax = (TTR − 1) × 100. Median and range are over the 100 per-article ratios. The primary ranking covers the evaluated bilingual tokenizers that pass the eligibility rules on these 100 pairs. The existing CSV rows are checked against the corpus manifest and published summaries.

| # | Tokenizer | Set | Σ AR | Σ EN | **TTR** | Token tax | Median | Min–max | TTR without 34, 35, 108 |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | ALLaM tokenizer | regional | 6,097 | 7,645 | **0.7975** | -20.2% | 0.8011 | 0.5517–1.2222 | 0.7952 |
| 2 | K2 Horizon tokenizer | regional | 6,015 | 7,202 | **0.8352** | -16.5% | 0.8295 | 0.6232–1.3333 | 0.8321 |
| 3 | Ergo tokenizer (Amazon) | **new** | 7,506 | 7,263 | **1.0335** | +3.3% | 1.0483 | 0.7600–1.6346 | 1.0303 |
| 4 | Gemma 3 tokenizer | regional | 8,780 | 7,279 | **1.2062** | +20.6% | 1.2301 | 0.7778–1.9020 | 1.2029 |
| 5 | DeepSeek V4.1 Flash 1017 | existing | 9,693 | 7,248 | **1.3373** | +33.7% | 1.3505 | 0.7778–2.1538 | 1.3339 |
| 6 | Qwen2.5-3B-Instruct | existing | 9,811 | 7,293 | **1.3453** | +34.5% | 1.3559 | 0.8889–1.8846 | 1.3404 |
| 7 | GLM-5.3 Flash | existing | 10,609 | 7,277 | **1.4579** | +45.8% | 1.4605 | 1.0000–2.2885 | 1.4543 |
| 8 | Kimi K3.1 Pro | existing | 12,564 | 7,251 | **1.7327** | +73.3% | 1.7590 | 1.2963–2.6154 | 1.7297 |
| 9 | Mistral-7B-Instruct-v0.3 | existing | 23,970 | 7,921 | **3.0261** | +202.6% | 3.0227 | 2.3125–4.6964 | 3.0218 |

Reported separately (English tokens per 1,000 characters above 1.5× the median; ratio driven by the English denominator): AraGPT2 tokenizer TTR 0.4307.

## Per-language efficiency

| Tokenizer | AR tok/1k chars | EN tok/1k chars | EN vs median |
|---|---:|---:|---:|
| Ergo tokenizer (new) | 277.2 | 186.0 | 1.00× |
| AraGPT2 tokenizer | 219.5 | 353.2 | |
| K2 Horizon tokenizer | 222.2 | 184.4 | |
| ALLaM tokenizer | 225.2 | 195.7 | |
| Gemma 3 tokenizer | 324.3 | 186.4 | |
| DeepSeek V4.1 Flash 1017 | 358.0 | 185.6 | |
| Qwen2.5-3B-Instruct | 362.4 | 186.7 | |
| GLM-5.3 Flash | 391.9 | 186.3 | |
| Kimi K3.1 Pro | 464.1 | 185.7 | |
| Mistral-7B-Instruct-v0.3 | 885.4 | 202.8 | |

Ergo's TTR differs by -23.2% from Qwen2.5, -65.8% from Mistral and -14.3% from the Gemma 3 tokenizer (shipped by Fanar 2), whose vocabulary it partly shares.

## Context only: provider counting endpoints (`api_input_tokens`)

Each count includes the provider's message framing, which can pull the ratio toward 1. The primary ranking uses content-only counts.

| Model | Σ AR | Σ EN | TTR | Median |
|---|---:|---:|---:|---:|
| GPT-6.2 Sol | 8,689 | 7,838 | 1.1086 | 1.1111 |
| Gemini 4 Neon | 12,044 | 10,662 | 1.1296 | 1.1303 |
| Claude Opus 5.5 | 18,228 | 11,919 | 1.5293 | 1.5017 |

## Model and tokenizer

| Field | Value |
|---|---|
| Model | Amazon Ergo 1.0 (Amazon; Hub organization Amazon-FMR; United States) |
| Repository @ revision | `Amazon-FMR/Ergo@746d7568105afa62f08e88f7632cef007897e1be` |
| Tokenizer | Ergo tokenizer: SentencePiece-style BPE (byte fallback); Released by Amazon with Ergo 1.0; tokenizer ancestry is undocumented in the model card |
| Vocabulary | 262,144 (including added tokens) |
| Model license | Amazon Ergo Open-Weights License (Hub tag 'other', license_name amazon-ergo-open-weight-license; LICENSE.md in the pinned repository, SHA-256 8d5d4e7df1df6709a71c014875ea1b773ca4f896ac485f1c82ea2a26f7354fb9) |
| Tokenizer terms | Amazon's release license defines the Model as the model and associated documentation, including weights and configuration files. It requires the license in copies or substantial portions and requires compliance with the Acceptable Use Policy. No separate tokenizer license is stated in the release. Applicability of Gemma's terms to Ergo remains unresolved and is not assessed from vocabulary overlap |
| Status | **MEASURED** |

Asset SHA-256s and byte sizes: `manifest/ergo_tokenizer.json`. Released tokenizer.json (SentencePiece-style BPE, 262,144 base strings, 249 also in added_tokens, byte fallback; normalizer replaces ' ' with '▁'; no pre-tokenizer and no post-processor, so no BOS/EOS is added even by the default call). tokenizer_config.json: ErgoTokenizer, add_bos_token=false, add_eos_token=false. The chat format (chat_template.jinja: role labels, <ctrl0>/<ctrl100> turn markers and a default system prompt) is excluded from the benchmark. The model card lists only English as a language and describes Ergo as a model for software engineering and agentic workflows.

## Verification

- Guards on all 200 texts: no truncation/overflow; every character covered; no special or unknown ids; decode round-trip; identical ids on repeat. Failed texts: 0. Round-trip: exact.
- Runtime: tokenizers 0.22.1 Tokenizer.encode(text, add_special_tokens=False).
- Executed on every run: 200/200 texts give identical ids with sentencepiece 0.2.1 SentencePieceProcessor.encode with the repository's tokenizer.model (sha256 8146667a1240dd1078cb744fed064230b0d86fdfeda5321d749cb9109a9e5431).
- Default call: no BOS/EOS or template tokens are added even with add_special_tokens=True (200/200 texts).
- Isolated cross-check (2026-12-03): official transformers 5.25.0 ErgoTokenizer via AutoTokenizer (built-in class, no trust_remote_code, no PyTorch installed), tokenizers 0.23.3, on the pinned tokenizer files; all 200 corpus texts plus 18 synthetic strings: token ids identical for every text with encode(text, add_special_tokens=False) and with the default encode(text): 0 mismatches of 200. Fixture: `tests/ergo_reference_ids.json` (synthetic, non-legal strings).
- Distinct from every previously evaluated content-only tokenizer (9 compared by ids digest over the 200 texts).

## Base vocabulary overlap with Gemma 3

The pinned files share 189,375 exact piece strings, or 72.24% of Ergo's 262,144 base entries and 72.24% of Gemma 3's 262,144 base entries. The Jaccard overlap is 56.54% (189,375 / 334,913 distinct strings in the union). The comparison uses the keys of `model.vocab` in each `tokenizer.json` and excludes the separate `added_tokens` list. It compares neither token IDs nor merge rules. The Gemma 3 file is the pinned copy from Fanar 2.

## Method and limitations

- Special tokens and chat-template overhead are excluded, as for every `raw_content_tokens` result. For scale, the shipped chat template adds 48 tokens (default system prompt, add_generation_prompt=True), 44 tokens (default system prompt, add_generation_prompt=False), 49 tokens (enable_thinking=False, add_generation_prompt=True) to a single user message; this is an observation only and is not part of any count.
- A literal '<ctrl0>' in text encodes as control id 7 (the documented chat-format behaviour unless sanitize_control_tokens is used); ATTI refuses such text rather than counting it, and none of the 200 corpus texts contains a control string.
- The model card lists English and describes a software-engineering model. The vocabulary comparison provides no evidence of tokenizer ancestry or intentional Arabic optimization.
- One law, one translation; no statistical significance is claimed for differences between tokenizers.
- Verification failures abort before benchmark outputs are written. A run that would change protected Ergo evidence or measurements exits with code 4.
- Hub metadata, license and documentation checked on 2026-12-03.
