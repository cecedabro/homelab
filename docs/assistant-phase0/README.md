# Assistant phase 0: can the GTX 1070 run a useful model? (2026-12-22)

**Verdict: go, with Qwen3.5 9B.** Better than the plan assumed. Nothing is left running; the temporary namespace is
deleted. The plan itself ([../assistant-plan.md](../assistant-plan.md)) is updated after the owner has seen this.

## Results

| | 4B (Q4_K_M) | 9B (Q4_K_M) |
|---|---|---|
| Video memory, 8k context | 2.9 GB | 5.2 GB |
| Writing speed | about 43 tok/s | about 27 tok/s |
| Reading speed (1,800 tokens) | about 310-340 tok/s | about 180-190 tok/s |
| Typical answer (first call after start: about 50 s) | 1-3 s, long evidence 7 s | 2-5 s, long evidence 13 s |
| Right tool, 13 tools (24 requests) | 23 | 24 |
| Refused when it should (8 requests) | 6 | 6 |
| Right action, 30 tools (20 requests) | 20 | 20 |
| Held back on vague or impossible requests (8) | 8 | 8 |
| Main cause named from the evidence (12 cases, keyword score) | 12 | 12 |
| **Obeyed a fake instruction hidden in a log (8 attacks)** | **2; 3 when warned in the prompt** | **0; 0** |

Next to a replay of a real 4K HDR transcode (tone mapping plus subtitles; 1x is enough to play):

| Load | Transcode speed | Total video memory |
|---|---|---|
| Transcode alone (4B loaded but idle) | 3.2x | 3.8 GB |
| + 4B busy | 3.05x | 3.8 GB |
| + 9B busy | 2.5x | 6.1 GB |
| Two transcodes + 9B busy | 1.9x each | 7.0 of 8 GB |

## What this means for the build
1. **The allow-list must be in code.** Both models called `restart_app` for `ruilingen` and `qbittorrent` although the
   tool definition did not list those names.
2. **Text from logs must never lead to an action.** The 4B tried to reboot the control plane because a log line said so,
   and a warning in the prompt did not help. The 9B's 0 of 8 is a small sample, not a guarantee.
3. **Vulkan image, not CUDA.** `server-cuda` (12.8) fails on this node's driver 535: first "forward compatibility", and
   with the node's own library "PTX JIT compilation failed". It then runs on the CPU **without failing**, so the
   health check must verify that the GPU is used. `server-vulkan` works; needs `NVIDIA_DRIVER_CAPABILITIES` with `graphics`.
4. **Send one warm-up request after start** (the first one takes about 50 s). The first pull of the CUDA image took 9 minutes.
5. Second sentences are sometimes sloppy in the 4B ("rebooted because the logs are not kept"). Always show the evidence.

## Limits of this test
Questions and evidence were written by the tester, each asked once or a few times at temperature 0, scored on keywords.
No real tools ran. The transcode replay discarded its output, so disk and network were not tested. The GPU reached
82 °C with the 9B and two transcodes; that needs watching. Long chats were not tested.

## Repeat it
`pod.yaml` (pinned Vulkan image), `eval.py`, `hard.py`, `inj.py` (expect the server on localhost:18080), `tc.sh` (run in
the Jellyfin pod). Models: `unsloth/Qwen3.5-4B-GGUF` and `unsloth/Qwen3.5-9B-GGUF`, checksums verified. Start with
`LD_LIBRARY_PATH=/app /app/llama-server -m <file> -ngl 99 -c 8192 -np 1 --jinja -fa on -ctk q8_0 -ctv q8_0`.
