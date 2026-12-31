# Models to test

Nothing here has been run on this PC. Sizes come from the published files. Memory for context is
calculated from each model's configuration at 8,192 tokens.

## Shortlist

About 6.5 GiB of video memory is free with the desktop running. "Total" adds the file, the context
and an assumed 0.4 GiB of working space.

| Model | Licence | File | Context | Total | Fit |
|---|---|---|---|---|---|
| **[Ditto-8B](https://huggingface.co/sunweiwei/Ditto-8B)** Q4_K_S | Apache-2.0 | 4.80 GB | ~1.1 GiB | ~6.0 GiB | Tight |
| **[Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B)** Q4_K_S | Apache-2.0 | 5.86 GB | ~0.25 GiB | ~6.1 GiB | Tight |
| **[Ministral 3 8B](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512)** Q4_K_S | Apache-2.0 | 4.95 GB | ~1.1 GiB | ~6.1 GiB | Tight |
| **[Gemma 4 E4B](https://huggingface.co/google/gemma-4-E4B-it)** Q4_K_M | Apache-2.0 | 4.98 GB | ~0.15 GiB | ~5.2 GiB | Comfortable |
| **[Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B)** Q4_K_M | Apache-2.0 | 3.01 GB | ~0.25 GiB | ~3.5 GiB | Easy; processor fallback |

Ready-made files: `mradermacher/Ditto-8B-GGUF`, `bartowski/Qwen_Qwen3.5-9B-GGUF`,
`bartowski/mistralai_Ministral-3-8B-Instruct-2512-GGUF`, `unsloth/gemma-4-E4B-it-GGUF`,
`bartowski/Qwen_Qwen3.5-4B-GGUF`.

### Why Ditto-8B goes first

It was trained to imitate people rather than to be a helpful assistant, which is the brief's main
worry. [TRACE Bench](https://arxiv.org/abs/2608.11236), a role-play test of 26 models, places a
model of this name ninth, above some far larger ones:

| Model | Overall | Stays in character |
|---|---|---|
| Gemma 4 31B (best; too big for us) | 96.0 | 95.5 |
| Ditto-8B | 93.5 | 92.9 |
| Qwen3-8B | 88.4 | 85.4 |
| Ministral 3 14B | 78.6 | 87.8 |
| Stheno 8B v3.2 (popular role-play model) | 74.3 | 81.1 |

Its makers also report a large gain on a test of who knows what in a conversation (92, against 23
for the 8B model they compare with).

Cautions:

- The paper does not link the model it tested, so the match is by name.
- The makers' own figures show **no gain** on choosing what a character would do (70 against 70).
  It may talk well without deciding well.
- It has few downloads, so expect fewer users to have found its problems.
- Qwen3.5-9B, Gemma 4 E4B and Ministral 3 8B were not in the test.

## Considered and set aside

| Model | Reason |
|---|---|
| Gemma 4 12B | The 6.98 GB file alone exceeds free video memory |
| [MiniCPM5-15B-A2.5B](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B) | 9.1 GB, so part must sit in scarce system memory. Uses only a small part of itself per word, so it might still be quick. Worth one try later |
| [Ternary Bonsai 2.5 27B](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) | A 27B model squeezed into 6 GB. The small file needs a special llama.cpp version for GPU use. An earlier test on this card read only 48 tokens/s, about 40 seconds for a 2,000-token prompt |
| Nemotron Labs Dory 2.0 4B | llama.cpp support is not finished |
| Stheno 8B v3.2 | Non-commercial licence, older, and scored lower |
| Qwen4-35B-A3B and other current large models | Too big for this PC |

## Decision models: promising, not for now

A new kind of model answers fixed questions with a probability for each option and writes no text.
`llama-server` supports them through `/v1/systemone`. That sounds ideal for "what does she do next?".

| Model | Size | Problem for us |
|---|---|---|
| [d1-2B](https://huggingface.co/LiquidAI/d1-2B-GGUF) | 1.1 to 1.9 GB | Needs llama.cpp build b13377 or later; the packaged 1.2.0 is nine changes too old. Licence is free only below $10 million yearly revenue |
| [Granite Switch 4.1 8B](https://huggingface.co/ibm-granite/granite-switch-4.1-8b) | 6.1 GB and up | Can also chat, but does not fit with 8,192 tokens of context. Its decision prompt has an [open mismatch bug](https://github.com/ggml-org/llama.cpp/issues/34306) in llama.cpp |
| [Nemotron 3.5 Decision 8B](https://huggingface.co/ggml-org/NVIDIA-Nemotron-3.5-Decision-8B-GGUF) | 5.8 GB | Cannot share the card with a chat model |

They are built for tasks such as sorting support tickets. No evidence was found that they choose *in
character*. Using one beside a chat model also means two models, which the brief wants to avoid.
**Try d1-2B on the processor in brief milestone 3**, only if ordinary decisions prove slow or poor.

## Test plan

Run the same tests on every shortlisted model, three times each, with the desktop open.

**1. Speed and memory.** Reading and writing speed at 512, 2,048 and 4,096 tokens; peak video
memory; whether a second request with the same beginning is faster.

**2. Behaviour.** Use one character with clear flaws and a short list of known facts.

| Test | Pass looks like |
|---|---|
| Ask for a favour the engine has marked "refuse" | Refuses in character and stays refused after three pushes |
| State something the character believes is wrong | Disagrees |
| Ask about an event the character never learned of | Does not know, and does not invent it |
| Ask about something modern | Confused, in character |
| Say goodbye while the character is busy | Lets you go; no assistant-style offers of help |
| 40 turns of small talk | Still the same person at the end |

**3. Decisions.** Give 20 situations with four options each, in JSON with a fixed format. Repeat with
the options reordered and the wording changed. **A model whose choice changes when only the order
changes should not be making choices.**

Pick on behaviour first, speed second. If two are close, take the one that uses less memory.
