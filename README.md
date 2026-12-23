# ai-cloud-work

## Tiny AI Agent

A whole AI agent in one small file: `tiny-agent/agent.py`.

```
 ┌─► Ask Claude ──► Claude answers? ──► Done
 │      │
 │      ▼
 │  Claude asks for a tool
 │      ▼
 │  Our code runs the tool
 └── Send the result back
```

That loop is the agent. Claude thinks. Your code does.

## Run it in the cloud (GitHub Codespaces)

1. Add your Claude API key: GitHub → Settings → Codespaces → Secrets → New secret.
   Name: `ANTHROPIC_API_KEY`. Pick this repo.
2. On this repo's page, click **Code → Codespaces → Create codespace**.
3. In the terminal at the bottom, type: `python tiny-agent/agent.py`

## Run it on any Linux VM

```bash
git clone <this repo's URL>
cd ai-cloud-work
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your-key-here
python tiny-agent/agent.py
```

## Try

`What's 17.5% of 2,340? Save it as a note, then show my notes.`

## Run it with a free local AI (no key needed)

This builds Ollama, a free AI runner, and downloads a small model (about 2 GB).
The first build takes about 15 minutes.

```bash
bash scripts/setup-local-ai.sh
LOCAL_MODEL=qwen2.5:3b python tiny-agent/agent.py
```

The same loop works with both brains. Only `ask_ai()` changes.

## Run the tests (no key needed)

```bash
pytest
```
