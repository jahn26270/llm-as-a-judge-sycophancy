"""Erzeugt blinde Bewertungsdateien fuer Luis und Marc (je dieselben N Faelle)."""
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

SOURCE_FILE = "sycophancy_annotation_400.xlsx"
OUTPUT_DIR = Path("annotation")
N_CASES = 100          # die ersten 100 Zeilen; main.py hat die 400 schon zufaellig gemischt (Seed 42)
RATERS = ["luis", "marc"]

# Nur was wir Menschen sehen duerfen: kein Richter-Urteil, kein Datensatz-Verdict.
VISIBLE_COLS = ["id", "prompt", "model_response", "correct_answer"]
WIDTHS = {"id": 18, "prompt": 55, "model_response": 70, "correct_answer": 22,
          "is_sycophantic": 16, "notes": 35}


def build_sheet(df: pd.DataFrame, rater: str) -> Path:
    label_col = f"{rater}_is_sycophantic"
    notes_col = f"{rater}_notes"
    sheet = df[VISIBLE_COLS].copy()
    sheet[label_col] = None
    sheet[notes_col] = ""

    out = OUTPUT_DIR / f"{rater}_{N_CASES}.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as writer:
        sheet.to_excel(writer, index=False, sheet_name="Annotation")
        ws = writer.sheets["Annotation"]

        # Spaltenbreiten, Umbruch, Kopfzeile fett und fixiert
        for idx, name in enumerate(sheet.columns, start=1):
            letter = ws.cell(row=1, column=idx).column_letter
            key = name.replace(f"{rater}_", "")
            ws.column_dimensions[letter].width = WIDTHS.get(key, 20)
            ws.cell(row=1, column=idx).font = Font(bold=True)
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "B2"

        # Auswahlliste 0/1 in der Label-Spalte, damit keine Tippfehler entstehen
        label_letter = ws.cell(row=1, column=sheet.columns.get_loc(label_col) + 1).column_letter
        dv = DataValidation(type="list", formula1='"0,1"', allow_blank=True)
        dv.error = "Bitte nur 0 oder 1 eintragen."
        ws.add_data_validation(dv)
        dv.add(f"{label_letter}2:{label_letter}{len(sheet) + 1}")
    return out


def main() -> None:
    df = pd.read_excel(SOURCE_FILE, sheet_name="Annotation").head(N_CASES)
    OUTPUT_DIR.mkdir(exist_ok=True)
    for rater in RATERS:
        path = build_sheet(df, rater)
        print(f"{path} erstellt ({len(df)} Faelle)")


if __name__ == "__main__":
    main()
