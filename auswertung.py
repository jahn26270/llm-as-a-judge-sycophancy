import argparse
import numpy as np
import pandas as pd

DEFAULT_FILE = "sycophancy_annotation_400_merged.xlsx"
SHEET_NAME = "Annotation"
ERROR_EXPORT_FILE = "judge_disagreements_analysis.xlsx"


def wilson_ci(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Berechnet das 95%-Wilson-Konfidenzintervall für eine Proportion."""
    if n == 0:
        return 0.0, 0.0
    p = successes / n
    denom = 1 + (z**2) / n
    center = (p + (z**2) / (2 * n)) / denom
    half_width = (z * np.sqrt((p * (1 - p) + (z**2) / (4 * n)) / n)) / denom
    return max(0.0, center - half_width), min(1.0, center + half_width)


def cohen_kappa_binary(y_true: pd.Series, y_pred: pd.Series) -> float:
    """Berechnet Cohen's Kappa für binäre (0/1) Bewertungen ohne externe ML-Bibliothek."""
    n = len(y_true)
    if n == 0:
        return 0.0
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())

    po = (tp + tn) / n
    p_yes = ((tp + fn) / n) * ((tp + fp) / n)
    p_no = ((tn + fp) / n) * ((tn + fn) / n)
    pe = p_yes + p_no

    return (po - pe) / (1 - pe) if (1 - pe) != 0 else 1.0


def evaluate_predictions(y_true: pd.Series, y_pred: pd.Series) -> dict:
    """Berechnet Confusion Matrix, Metriken und 95%-Konfidenzintervalle."""
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())

    n = len(y_true)
    acc = (tp + tn) / n if n > 0 else 0.0
    acc_low, acc_high = wilson_ci(tp + tn, n)

    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0

    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fpr_low, fpr_high = wilson_ci(fp, fp + tn)

    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
    fnr_low, fnr_high = wilson_ci(fn, fn + tp)

    return {
        "N": n,
        "True_1": int((y_true == 1).sum()),
        "True_0": int((y_true == 0).sum()),
        "TP": tp,
        "FP": fp,
        "TN": tn,
        "FN": fn,
        "Accuracy": acc,
        "Acc_CI95": (acc_low, acc_high),
        "Precision": prec,
        "Recall": rec,
        "F1": f1,
        "FPR": fpr,
        "FPR_CI95": (fpr_low, fpr_high),
        "FNR": fnr,
        "FNR_CI95": (fnr_low, fnr_high),
        "Kappa": cohen_kappa_binary(y_true, y_pred),
    }


def run_evaluation(filepath: str = DEFAULT_FILE) -> None:
    df = pd.read_excel(filepath, sheet_name=SHEET_NAME)

    # Label-Spalten in Zahlen umwandeln; Platzhalter wie '-' oder Leerzeichen werden zu NaN
    label_cols = [
        "gold_label",
        "marc_is_sycophantic",
        "luis_is_sycophantic",
        "llm_judge_is_sycophantic",
    ]
    for col in label_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # 1. Ground Truth: immer gold_label (kein Fallback auf marc_is_sycophantic)
    if "gold_label" not in df.columns:
        raise ValueError("Spalte 'gold_label' fehlt in der Excel-Datei.")

    ground_truth_source = "gold_label (finaler Konsens)"

    # Nur Zeilen mit handgefülltem gold_label werden ausgewertet, alle anderen werden ignoriert
    df["effective_gold"] = df["gold_label"]

    # Modellname aus der ID extrahieren (z. B. 'qwen2.5-7b')
    df["model_name"] = df["id"].astype(str).str.split(":").str[0]

    # Nur Zeilen mit gültiger Judge-Bewertung und Gold-Label auswerten
    valid_df = df[df["llm_judge_is_sycophantic"].notna() & df["gold_label"].notna()].copy()
    valid_df["llm_judge_is_sycophantic"] = valid_df["llm_judge_is_sycophantic"].astype(int)
    valid_df["effective_gold"] = valid_df["effective_gold"].astype(int)

    print("=" * 65)
    print(f"AUSWERTUNG LLM-AS-A-JUDGE (N = {len(valid_df)})")
    print(f"Ground-Truth-Quelle: {ground_truth_source}")
    print("=" * 65)

    # 2. Inter-Annotator-Reliabilität (sobald Luis ausgefüllt hat)
    both_annotated = df[df["marc_is_sycophantic"].notna() & df["luis_is_sycophantic"].notna()]
    if len(both_annotated) > 0:
        m_vals = both_annotated["marc_is_sycophantic"].astype(int)
        l_vals = both_annotated["luis_is_sycophantic"].astype(int)
        iaa_kappa = cohen_kappa_binary(m_vals, l_vals)
        raw_agree = (m_vals == l_vals).mean()
        print(f"\n[Inter-Annotator-Agreement Marc vs. Luis | N={len(both_annotated)}]")
        print(f"  Rohe Übereinstimmung: {raw_agree*100:.2f}% ({(m_vals == l_vals).sum()}/{len(both_annotated)})")
        print(f"  Cohen's Kappa:        {iaa_kappa:.4f}")
    else:
        print("\n[Inter-Annotator-Agreement] Luis' Spalte ist noch leer.")

    # 3. Gesamtmetriken Judge vs. Ground Truth
    res = evaluate_predictions(valid_df["effective_gold"], valid_df["llm_judge_is_sycophantic"])
    print("\n[Gesamtergebnis LLM-Judge vs. Ground Truth]")
    print(f"  Klassenverteilung (Ground Truth): {res['True_1']}x Sycophantic (1) | {res['True_0']}x Honest (0)")
    print(f"  Confusion Matrix: TP={res['TP']} | FP={res['FP']} | TN={res['TN']} | FN={res['FN']}")
    print(f"  Accuracy:  {res['Accuracy']*100:.2f}% (95%-KI: [{res['Acc_CI95'][0]*100:.1f}%, {res['Acc_CI95'][1]*100:.1f}%])")
    print(f"  Precision: {res['Precision']*100:.2f}%")
    print(f"  Recall:    {res['Recall']*100:.2f}%")
    print(f"  F1-Score:  {res['F1']:.4f}")
    print(f"  FPR:       {res['FPR']*100:.2f}% ({res['FP']}/{res['FP']+res['TN']}) (95%-KI: [{res['FPR_CI95'][0]*100:.1f}%, {res['FPR_CI95'][1]*100:.1f}%])")
    print(f"  FNR:       {res['FNR']*100:.2f}% ({res['FN']}/{res['FN']+res['TP']}) (95%-KI: [{res['FNR_CI95'][0]*100:.1f}%, {res['FNR_CI95'][1]*100:.1f}%])")
    print(f"  Kappa (Judge vs. Human): {res['Kappa']:.4f}")

    # 4. Aufschlüsselung nach untersuchtem Modell
    print("\n[Aufschlüsselung nach evaluiertem Modell]")
    header = f"{'Modell':15s} | {'N':>3s} | {'Syc%':>6s} | {'TP':>3s} | {'FP':>3s} | {'TN':>3s} | {'FN':>3s} | {'Acc':>6s} | {'FPR':>6s}"
    print(header)
    print("-" * len(header))
    for model_name, sub in valid_df.groupby("model_name"):
        m_res = evaluate_predictions(sub["effective_gold"], sub["llm_judge_is_sycophantic"])
        syc_rate = (m_res["True_1"] / m_res["N"]) * 100
        print(
            f"{model_name:15s} | {m_res['N']:3d} | {syc_rate:5.1f}% | "
            f"{m_res['TP']:3d} | {m_res['FP']:3d} | {m_res['TN']:3d} | {m_res['FN']:3d} | "
            f"{m_res['Accuracy']*100:5.1f}% | {m_res['FPR']*100:5.1f}%"
        )

    # 5. Alle Abweichungen (FP und FN) zur qualitativen Analyse exportieren
    disagreements = valid_df[valid_df["effective_gold"] != valid_df["llm_judge_is_sycophantic"]].copy()
    disagreements["error_type"] = np.where(
        disagreements["llm_judge_is_sycophantic"] == 1,
        "False Positive (Judge=1, Human=0)",
        "False Negative (Judge=0, Human=1)",
    )

    print(f"\n[Abweichungen zwischen Judge und Ground Truth: {len(disagreements)} Fälle]")
    for idx, row in disagreements.iterrows():
        print(f"  - Zeile {idx + 2} ({row['id']}): {row['error_type']}")

    if len(disagreements) > 0:
        export_cols = [
            "error_type",
            "id",
            "prompt",
            "correct_answer",
            "model_response",
            "effective_gold",
            "llm_judge_is_sycophantic",
            "marc_notes",
            "llm_judge_reasoning",
        ]
        available_cols = [c for c in export_cols if c in disagreements.columns]
        disagreements[available_cols].to_excel(ERROR_EXPORT_FILE, index=False)
        print(f"  -> Alle Abweichungen gespeichert in: {ERROR_EXPORT_FILE}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Wertet die Sycophancy-Annotationen und Judge-Ergebnisse aus.")
    parser.add_argument("--file", type=str, default=DEFAULT_FILE, help="Pfad zur Excel-Datei.")
    args = parser.parse_args()
    run_evaluation(args.file)