import argparse
import os

import pandas as pd

from llm_judge import COPY_FILE, SHEET_NAME, SOURCE_FILE, save_formatted_excel

MERGED_FILE = "sycophancy_annotation_400_merged.xlsx"
ANNOTATION_COLS = [
    "marc_is_sycophantic",
    "marc_notes",
    "luis_is_sycophantic",
    "luis_notes",
    "gold_label",
]
JUDGE_COLS = ["llm_judge_is_sycophantic", "llm_judge_reasoning"]


def check_required_files(original_path: str, judge_path: str) -> bool:
    """Verify that both the original Excel file and the judge Excel file exist."""
    missing = [p for p in (original_path, judge_path) if not os.path.isfile(p)]
    if missing:
        print("Fehlende Datei(en) – Zusammenführen abgebrochen:")
        for path in missing:
            print(f"  - {path}")
        return False
    return True


def merge_excel_files(
    original_path: str = SOURCE_FILE,
    judge_path: str = COPY_FILE,
    output_path: str = MERGED_FILE,
) -> None:
    """Merge the original annotation Excel with the LLM judge copy into a new file."""
    if not check_required_files(original_path, judge_path):
        return

    df_orig = pd.read_excel(original_path, sheet_name=SHEET_NAME, na_values=[""], keep_default_na=False)
    df_judge = pd.read_excel(judge_path, sheet_name=SHEET_NAME, na_values=[""], keep_default_na=False)

    if "id" not in df_orig.columns or "id" not in df_judge.columns:
        raise ValueError("Beide Excel-Dateien müssen die Spalte 'id' enthalten.")

    # Falls in der Judge-Kopie manuelle Annotationen eingetragen wurden, fehlende Werte ergänzen
    judge_indexed = df_judge.drop_duplicates(subset=["id"]).set_index("id")
    merged = df_orig.copy()
    for col in ANNOTATION_COLS:
        if col in merged.columns and col in judge_indexed.columns:
            mapped = merged["id"].map(judge_indexed[col])
            merged[col] = merged[col].combine_first(mapped)

    # Judge-Spalten über 'id' anhängen (alte Judge-Spalten ggf. sauber ersetzen)
    available_judge_cols = [col for col in JUDGE_COLS if col in judge_indexed.columns]
    if not available_judge_cols:
        raise ValueError(f"Keine Judge-Spalten ({', '.join(JUDGE_COLS)}) in {judge_path} gefunden.")

    merged = merged.drop(columns=[c for c in available_judge_cols if c in merged.columns])
    merged = merged.merge(
        judge_indexed[available_judge_cols].reset_index(),
        on="id",
        how="left",
    )

    save_formatted_excel(merged, output_path)

    print(f"Zusammengeführte Kopie erstellt: {output_path} ({len(merged)} Zeilen)")
    for col in ["correct_answer", *ANNOTATION_COLS, *available_judge_cols]:
        if col in merged.columns:
            filled = int(merged[col].notna().sum())
            print(f"  - {col}: {filled}/{len(merged)} ausgefüllt")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Prüft, ob Original- und Judge-Excel vorhanden sind, und führt beide in einer neuen Kopie zusammen."
    )
    parser.add_argument("--original", type=str, default=SOURCE_FILE, help="Pfad zur Original-Excel-Datei.")
    parser.add_argument("--judge", type=str, default=COPY_FILE, help="Pfad zur Judge-Excel-Datei.")
    parser.add_argument("--output", type=str, default=MERGED_FILE, help="Pfad für die neue zusammengeführte Kopie.")
    args = parser.parse_args()

    merge_excel_files(
        original_path=args.original,
        judge_path=args.judge,
        output_path=args.output,
    )
