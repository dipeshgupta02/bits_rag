import os
import httpx
from dotenv import load_dotenv

load_dotenv()  # read .env
base_url = os.environ["LLM_BASE_URL"]
headers = {"Authorization": f"Bearer {os.environ['LLM_API_KEY']}"}

# 1. Check the key works (this does NOT use your 50 daily requests)
info = httpx.get(f"{base_url}/key", headers=headers).json()
print("Key check:", info)

# 2. List the free models we can choose from on Day 5
models = httpx.get(f"{base_url}/models").json()["data"]
free = [m["id"] for m in models if m["id"].endswith(":free")]
print(f"\n{len(free)} free models available. First 15:")
for model_id in free[:15]:
    print(" -", model_id)