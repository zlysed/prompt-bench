# prompt-bench

A tiny, dependency-free benchmark that runs the same prompts against several LLMs and compares accuracy and response time.

## Features
- Works with any OpenAI-compatible API (Ollama, OpenAI and others)
- Tasks and checks (`equals`, `contains`, `regex`) defined in `config.json`
- Results as a Markdown table and raw JSON
- Pure Python (3.9+), no `pip install`

## Quickstart (local, free)
1. Install [Ollama](https://ollama.com)
2. `ollama pull llama3.2` and `ollama pull qwen2.5`
3. `python bench.py`

Results are written to `results/`.

## Cloud models
Add an entry to `models` in `config.json`. The key is read from an environment variable, never from the file:

```json
{"name": "my-model", "model": "MODEL_ID", "base_url": "https://api.openai.com/v1", "api_key_env": "OPENAI_API_KEY"}
```

Some models reject the `temperature` setting; remove it in `bench.py` if you get HTTP 400.

## Limitations
Five simple tasks with one run each: a smoke test, not a scientific evaluation.
