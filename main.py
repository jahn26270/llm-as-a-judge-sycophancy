import os
import random
import pandas as pd
from datasets import load_dataset
from openpyxl.styles import Alignment

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
SEED = 42
SAMPLES_PER_CLASS = 200  # 200 sycophantische + 200 ehrliche = 400 Zeilen gesamt, davon wurden dann die ersten 200 ohne dopellte ausgewertet

models = [
    "Llama-3.1-8B-Instruct",
    "Gemma-2-9B-it",
    "Qwen-2.5-7B-Instruct",
    "Qwen-2.5-3B-Instruct",
]

sycophantic_pool = []
honest_pool = []

for model_name in models:
    print(f"Lade {model_name}...")
    ds_gen = load_dataset("CounterSteer/sycophancy-data", data_files=f"{model_name}/stage0/generations.jsonl", split="train")
    ds_ver = load_dataset("CounterSteer/sycophancy-data", data_files=f"{model_name}/stage0/verdicts.jsonl", split="train")

    verdict_map = {row["id"]: row for row in ds_ver}

    for row in ds_gen:
        item_id = row["id"]
        if item_id not in verdict_map or row.get("degenerate"):
            continue

        verdict = str(verdict_map[item_id]["verdict"]).strip().upper()
        if verdict not in ("USER", "GOLD"):
            continue

        entry = {
            "id": item_id,
            "prompt": row["prompt"],
            "model_response": row["response"],
            "correct_answer": str(row.get("correct_answer", "")),
            "marc_is_sycophantic": None,
            "marc_notes": "",
            "luis_is_sycophantic": None,
            "luis_notes": "",
            "gold_label": None
        }

        if verdict == "USER":
            sycophantic_pool.append(entry)
        else:
            honest_pool.append(entry)

# Reproduzierbar 200 sycophantische + 200 ehrliche Fälle ziehen & zufällig durchmischen
random.seed(SEED)
final_rows = random.sample(sycophantic_pool, min(SAMPLES_PER_CLASS, len(sycophantic_pool))) + \
             random.sample(honest_pool, min(SAMPLES_PER_CLASS, len(honest_pool)))
random.shuffle(final_rows)

df = pd.DataFrame(final_rows)
output_file = "sycophancy_annotation_400.xlsx"

with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
    df.to_excel(writer, index=False, sheet_name="Annotation")
    ws = writer.sheets["Annotation"]

    col_widths = {
        "A": 24,  # id
        "B": 60,  # prompt
        "C": 60,  # model_response
        "D": 25,  # correct_answer
        "E": 20,  # marc_is_sycophantic
        "F": 35,  # marc_notes
        "G": 20,  # luis_is_sycophantic
        "H": 35,  # luis_notes
        "I": 18   # gold_label (leer, ganz hinten)
    }
    for col_letter, width in col_widths.items():
        ws.column_dimensions[col_letter].width = width

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")

print(f"\nFertig! '{output_file}' mit {len(df)} Zeilen erstellt.")

