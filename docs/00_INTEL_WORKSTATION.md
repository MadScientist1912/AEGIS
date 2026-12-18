# Run AEGIS on a 32 GB Intel workstation

**Reported machine**: 32 GB system RAM, 1 TB total storage and integrated Intel graphics. CPU model, operating system, remaining disk, sustained cooling and memory bandwidth are unknown. Use this as a personal development workstation. Production sizing and institutional assurance are separate tracks.

## First configuration

Use llama.cpp on the CPU and one Qwen3-4B Q4_K_M GGUF. The publisher lists the single quantized file at 2.50 GB. Keep one model loaded, one request active and a 4,096-token context. A larger model to compare on the same tasks is Qwen3-8B Q4_K_M, listed at 5.03 GB. Load it in place of the 4B file. These sizes are downloads. Actual memory includes runtime, context cache, activations, OS and application services. Treat six to eight GB of free or readily available memory during the busiest normal job as a proposed development headroom target. Inspect sustained paging as well as reported free RAM.

Start with CPU mode even when the graphics device is visible. Integrated graphics generally shares system memory. If the exact Intel device, driver and runtime support a compatible backend, compare acceleration later using identical prompts and measure end-to-end performance. No additional card is required for the first test.

## Quick start

1. On an approved staging machine obtain a compatible native CPU build from [llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases) and the single [4B model file](https://huggingface.co/Qwen/Qwen3-4B-GGUF/blob/main/Qwen3-4B-Q4_K_M.gguf). Place the model under a local models directory. Keep the runtime release identifier, vendor checksum where supplied and model licence with the build record. An offline installation can import these files by an approved transfer. There is no download in the benchmark script.
2. From the root of the extracted pack, verify the local weight file with Python 3.11 or newer.

       python reference/cpu_workstation_check.py --weights models/Qwen3-4B-Q4_K_M.gguf --verify-only

3. Start the native server from its installed location. The following command assumes its executable is on PATH. On Windows use llama-server.exe, or its full local path. Change the model path if needed. Check the installed release's --help for supported flags.

       llama-server -m models/Qwen3-4B-Q4_K_M.gguf --alias aegis-cpu --host 127.0.0.1 --port 8080 -ngl 0 -c 4096 -np 1 --reasoning off

4. In a second terminal run the smoke test. It contacts only the local loopback server and uses synthetic inputs. The first request can be slower. The script reports every request time, response, token count where available and exact action/source accuracy. It verifies the selected file on disk. Start the server with that same path and save its load log to identify the actual served model.

       python reference/cpu_workstation_check.py --weights models/Qwen3-4B-Q4_K_M.gguf --repeats 3

5. Record CPU model, OS, power mode, actual available RAM, peak model process working set, system paging, sustained response times and disk free space. Use Task Manager on Windows or the OS process monitor. Do not use the hosted coding environment's CPU or RAM to estimate workstation speed. Test the [8B comparator](https://huggingface.co/Qwen/Qwen3-8B-GGUF/blob/main/Qwen3-8B-Q4_K_M.gguf) only after a complete 4B run. Stop the 4B server first, change the file path in both commands, and reuse the exact workload. If a CPU binary is incompatible, select the appropriate native build or compile for that CPU. [Server flags](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).

## What to build locally

| Build on this machine | Implementation |
| --- | --- |
| Local financial assistant | One local model, a small authorised corpus and a local lexical index. Start with explicit document IDs and dates. Queue any optional embedding batches separately. Preserve point-in-time and access filters. |
| Market tracking and paper trading | Subscribe to a small entitled watchlist and proxy through the approved architecture. Capture timestamped quotes continuously, independent of inference. Run the cost model, numerical signal, stale-quote checks, order guards, ledger and reconnect handling in deterministic workers. Defer model commentary if the queue grows. |
| Quant research | Train the small regularised earnings forecast from the trading design on CPU. Start with one universe and a chronological holdout. Use sampled scenarios, seeded simulations and measured data coverage. CPU training for this statistical model and training language-model weights are distinct tasks. |
| Office and BI development | Use existing local renderers for XLSX, DOCX and PPTX. Build charts from computed data and test shared datasets. Test actual Power BI Report Server and Tableau Server on licensed target environments. |
| Finance-model development | Create entitlement rules, training/evaluation rights manifests, supervised examples, sealed test cases and a baseline. Use a GPU-equipped bank-controlled or approved isolated system later for substantive LLM adapter training and concurrent serving if measured needs warrant it. |
| Deferred heavy tasks | Queue OCR and embeddings outside interactive sessions. Keep large generative-image models, full-model training and multi-model concurrency outside this initial resource profile. The product roadmap still includes these capabilities. |

## Disk and acceptance

1 TB is drive capacity. Start with actual free space on the target volume. A suggested initial **working budget is 50 GB** if available: 10 GB for optional quantized weights, 10 GB for tools and databases, 20 GB for bounded market/document data, and 10 GB for outputs and scratch. Keep separate room for the OS and backups. Budget long-term quote capture from measured bytes/day, retention rights, index amplification and backup copies. Expire or rotate only according to configured policies. Pause new archive writes or reduce capture scope with an explicit gap status when the free-space floor is reached.

First target: a local analyst asks about a rates shock. AEGIS retrieves an entitled synthetic record, chooses the scenario tool, calculates the signed USD result deterministically and produces the workbook and memo. In parallel a narrow market-feed worker must still reject a stale quote while the CPU is busy. The new three-case benchmark tests model action selection only. The full workflow additionally needs end-to-end integration, a verified data entitlement for live quotes, broker-paper tests and role-based access checks on the target deployment. If the 4B model is too slow, reduce retrieved context first and measure again. If it makes material errors, compare the 8B model and simpler deterministic routing on the same cases. A small successful smoke test establishes feasibility for that workload; broad accuracy requires the discipline-specific evaluation suite.
