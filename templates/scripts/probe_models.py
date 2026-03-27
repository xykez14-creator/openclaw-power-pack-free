import subprocess
import json

models_to_test = [
    "arcee-ai/trinity-mini:free",
    "google/gemma-3-4b-it:free",
    "liquid/lfm-2.5-1.2b-instruct:free",
    "meta-llama/llama-3.2-3b-instruct:free",
    "nvidia/nemotron-nano-9b-v2:free",
    "qwen/qwen3-4b:free",
    "z-ai/glm-4.5-air:free",
    "openrouter/nvidia/nemotron-3-super-120b-a12b-free"
]

results = {}

for model in models_to_test:
    print(f"Testing {model}...")
    try:
        # Using a 30s timeout per model to keep it moving
        process = subprocess.run(
            ["openclaw", "run", "--model", model, "Say exactly 'OK' and nothing else."],
            capture_output=True,
            text=True,
            timeout=30
        )
        if process.returncode == 0:
            output = process.stdout.strip()
            results[model] = {"status": "PASS", "output": output}
        else:
            results[model] = {"status": "FAIL", "error": process.stderr.strip()}
    except subprocess.TimeoutExpired:
        results[model] = {"status": "TIMEOUT"}
    except Exception as e:
        results[model] = {"status": "ERROR", "message": str(e)}

print("\n--- TEST RESULTS ---")
print(json.dumps(results, indent=2))
