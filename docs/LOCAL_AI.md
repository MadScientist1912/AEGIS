# Local Ollama research

User-selected on 5 December 2026. The verified official portable Ollama **0.40.21** runtime is under the parent `.local/ollama/v0.40.21`. Its Windows archive SHA-256 was checked against the release's `sha256sum.txt`:

`fa72024c5efea1161a595d09838e045f2a100feb8ab0c01f4d5b3c9d92c64130`

Downloaded **qwen3:4b**, model manifest digest:

`359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`

The observed host has 32 GB installed RAM and Intel Arc integrated graphics. Initial validation used local inference; no dedicated GPU performance or multi-user capacity claim is made. No cloud API key is required.

```powershell
.\Start-LocalAI.ps1
.\Start-Aegis.ps1
# Only needed to download again or after selecting another local model:
.\Start-LocalAI.ps1 -PullModel
# Stop the matching project-owned service:
.\Stop-LocalAI.ps1
```

The helper binds Ollama to `127.0.0.1:11434`, disables cloud models, limits parallelism to one, and stores weights under the project `.local/ollama/models`. It records the owned PID and start time; the stop helper verifies both before stopping it. The app always calls the fixed loopback endpoint with redirects and environment proxies disabled. `AEGIS_OLLAMA_MODEL` optionally selects a locally installed model; the default is `qwen3:4b`.

**Integrations → Exercise local research** ran successfully through the browser and durable worker. It supplied two synthetic revenue records (100 and 90), received schema-validated JSON with both exact citation IDs, and stored the model digest and unreviewed interpretation. AEGIS calculated `-10%` separately using deterministic code. There are no model tools, broker credentials or order commands in this path. Citation validation does not prove every sentence is correct; interpretation remains explicitly unreviewed.

This first-party exercise does not yet connect the complete TradingAgents/AI Hedge Fund/RD-Agent research pipelines to a common local model. Their component exercises and local-model inference are verified separately; dataset/tool adapters, research evaluation and execution isolation remain in the integration backlog. TradingAgents supports its `ollama` provider; AI Hedge Fund exposes an LLMClient protocol; RD-Agent has configurable LiteLLM routing. No upstream environment files were overwritten or cloud fallback enabled.

Official references: [Ollama Windows](https://docs.ollama.com/windows), [official release](https://github.com/ollama/ollama/releases/tag/v0.40.21), [Qwen3 model](https://ollama.com/library/qwen3:4b).
