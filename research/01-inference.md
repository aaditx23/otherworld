# Running a language model on this PC

## Recommendation

Use **llama.cpp with its Vulkan backend**, one shared `llama-server`, one request at a time.
Vulkan is the graphics standard this card already supports well on Linux. Keep the processor as
the fallback.

## This PC (checked here, 1 January 2027)

| Item | Value |
|---|---|
| GPU | RX 5500 XT, Navi 14, driver RADV, Mesa 26.3.3, Vulkan 1.4 |
| Useful features | Half-precision and fast 8-bit integer maths are available |
| Video memory | 7.98 GiB in total, about 1.4 GiB used by the desktop, **about 6.5 GiB free** |
| System memory | 15.5 GiB in total, about 7.3 GiB available, swap already in use |
| Installed | Neither `llama-cpp` nor `ggml-vulkan` yet |
| Packaged by CachyOS | `llama-cpp` 1.2.0, `ggml-vulkan` 1.3.0, `ollama-vulkan` 0.40.26 |

System memory is a real limit. A model that spills out of video memory competes with the desktop.

## Options compared

| Option | Status on this card | Verdict |
|---|---|---|
| llama.cpp + Vulkan | Works; packaged; in active use on this card by others | **Use this** |
| llama.cpp on the processor | Works, slow | Fallback |
| Ollama + Vulkan | Packaged. A wrapper that gives less control over memory and caching | Not needed |
| ROCm (AMD's own compute system) | [Not on the official list](https://rocm.docs.amd.com/en/latest/release/gpu_os_support.html) for ROCm 10.2.0 | Avoid |
| [rocm-gfx1012](https://github.com/PetarKomsic/rocm-gfx1012) | Unofficial patches. Reads prompts about 1.7 times faster than Vulkan; writing speed is similar | Revisit only if reading speed becomes a problem |

The ROCm patches were written with AI and tested on a single card. Eight test programs at once
hung that card and killed the desktop.

## Speed (measured by others)

"Reading" is processing the prompt. "Writing" is producing the answer. Tokens are word pieces.

| Card and model | Reading, tokens/s | Writing, tokens/s | Source |
|---|---|---|---|
| RX 5500 XT, Qwen3-4B Q4_K_M | 655 to 752 | 62 | rocm-gfx1012, Vulkan column |
| RX 5500 XT, Qwen2.5-7B Q4_K_M | 427 to 452 | 38 | same |
| Radeon Pro W5500 (same chip family), Llama 2 7B Q4_0 | 315 | 37 | [llama.cpp benchmark thread](https://github.com/ggml-org/llama.cpp/discussions/10879) |

Two independent sources agree on roughly 37 tokens per second of writing for a 7B model. At those
speeds a 2,000-token prompt plus a 200-token answer takes about 10 seconds. Repeat requests are
faster when the start of the prompt is unchanged, because that part is cached.

## Known problems

**Slower reading on related cards.** An
[open report](https://github.com/ggml-org/llama.cpp/issues/30039) traces a slowdown to one change
in the Vulkan code. On an RX 5700 XT under Windows, Qwen3.5-9B lost 29% of its reading speed at
4,096 tokens and 55% at 16,384. Writing speed was unaffected. It has not been reported on this
exact card or on Linux. Short prompts limit the damage, which suits our design.

**Crashes with very long prompts.** An [open report](https://github.com/ggml-org/llama.cpp/issues/30010)
describes the GPU connection being lost, including on CachyOS, mostly with contexts of around
100,000 tokens or more on newer cards. We plan about 8,000. The engine must still survive a crashed server.

**Limited cache reuse with some models.** Qwen3.5 and Gemma 4 use designs where a changed prompt
can only be reused from saved checkpoints. By default those are at least 8,192 tokens apart. Put
fixed text (who the character is) in the system message and changing text in the last message,
then check in testing that the cache is really being used. See the
[server documentation](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).

## Setup

```bash
sudo pacman -S llama-cpp ggml-vulkan
```

`vulkan-radeon` is already installed. Then measure, starting with a model from
[02-models.md](02-models.md):

```bash
llama-bench -hf mradermacher/Ditto-8B-GGUF:Q4_K_S -ngl 99 -p 512,2048,4096 -n 128
```

```bash
llama-server -hf mradermacher/Ditto-8B-GGUF:Q4_K_S -ngl 99 -c 8192 -np 1 -cram 1024 --no-mmproj --sleep-idle-seconds 900
```

| Setting | Why |
|---|---|
| `-c 8192` | Fixes the context size, so memory use is predictable |
| `-np 1` | One request at a time, all memory for one conversation |
| `-cram 1024` | Limits the prompt cache in system memory; the default is 8 GB |
| `--no-mmproj` | Skips the image part |
| `--reasoning off` | Add for Qwen3.5, which otherwise thinks at length before answering |
| `--sleep-idle-seconds 900` | Unloads the model after 15 quiet minutes, freeing video memory. The next request reloads it |

The sleep option suits this project: the world runs on rules, so the model can be absent for hours.
