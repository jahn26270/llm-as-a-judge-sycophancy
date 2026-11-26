import json
import os
from datetime import date

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url="https://demo6.ki-ansbach.de/hostedmodels/v1",
    api_key=os.getenv("KDT_API_KEY"),
)

# GET /v1/models: alle Modelle auf dem Hochschul-Server
models = client.models.list()
data = [m.model_dump() for m in models.data]

for m in data:
    print(m["id"])

out = f"data/models_{date.today().isoformat()}.json"
with open(out, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
print(f"\n{len(data)} Modelle gespeichert in {out}")