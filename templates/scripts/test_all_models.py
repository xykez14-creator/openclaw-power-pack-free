import subprocess
import json
import time
import sys

models_str = """openrouter/auto
openrouter/hunter-alpha
openrouter/stepfun/step-3.5-flash:free
openrouter/nvidia/nemotron-nano-12b-v2-vl:free
openrouter/arcee-ai/trinity-mini:free
openrouter/openrouter/free
openrouter/minimax/minimax-m2.5:free
dashscope/qwen-max
dashscope/qwen-plus
mammouth/kimi-k2.5
google-gemini-cli/gemini-3.1-pro-preview
google-gemini-cli/gemini-3-flash-preview
google-gemini-cli/gemini-3.1-flash-lite
google-gemini-cli/gemini-2.5-pro
google-gemini-cli/gemini-2.5-flash
openrouter/arcee-ai/trinity-large-preview:free
openrouter/cognitivecomputations/dolphin-mistral-24b-venice-edition:free
openrouter/google/gemma-3-12b-it:free
openrouter/google/gemma-3-27b-it:free
openrouter/google/gemma-3-4b-it:free
openrouter/google/gemma-3n-e2b-it:free
openrouter/google/gemma-3n-e4b-it:free
openrouter/liquid/lfm-2.5-1.2b-instruct:free
openrouter/liquid/lfm-2.5-1.2b-thinking:free
openrouter/meta-llama/llama-3.2-3b-instruct:free
openrouter/meta-llama/llama-3.3-70b-instruct:free
openrouter/mistralai/mistral-small-3.1-24b-instruct:free
openrouter/nousresearch/hermes-3-llama-3.1-405b:free
openrouter/nvidia/llama-nemotron-embed-vl-1b-v2:free
openrouter/nvidia/nemotron-3-nano-30b-a3b:free
openrouter/nvidia/nemotron-3-super-120b-a12b:free
openrouter/nvidia/nemotron-nano-9b-v2:free
openrouter/openai/gpt-oss-120b:free
openrouter/openai/gpt-oss-20b:free
openrouter/qwen/qwen3-4b:free
openrouter/qwen/qwen3-coder:free
openrouter/qwen/qwen3-next-80b-a3b-instruct:free
openrouter/z-ai/glm-4.5-air:free"""

models = [m.strip() for m in models_str.split('\n') if m.strip()]

results = []

print(f"Testing {len(models)} models...")

for i, model in enumerate(models):
    print(f"[{i+1}/{len(models)}] Testing {model}...", end=" ", flush=True)
    
    start_time = time.time()
    try:
        # Use openclaw agent command to test. Since we can't specify model on cmd line, 
        # we'll use a hack: spawn a subagent with that model via openclaw agent --agent and message.
        # But wait, openclaw agent doesn't take model. 
        # I'll use the API directly via python request or similar?
        # Actually, I'll use sessions_spawn via internal tool if I could, but I'm in a script.
        # I'll use 'openclaw acp client' with model override? No.
        # Best way is to use 'openclaw gateway' but that's for running the service.
        # I'll use a python script that calls the local gateway websocket.
        
        # But easier: use 'openclaw run' if it existed. It doesn't.
        # Let's try 'openclaw agent --message "Say OK" --agent <something>'
        # Actually I'll use a small python snippet that uses the internal 'sessions_spawn' logic.
        # Since I am an agent, I can just use the tool! 
        # I'll spawn 70 subagents in batches.
        pass
    except Exception as e:
        pass

print("\nDone.")
