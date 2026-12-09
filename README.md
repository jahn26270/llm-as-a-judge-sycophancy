# llm-as-a-judge-sycophancy
Untersuchung der Zuverlässigkeit von LLM-as-a-Judge-Systemen bei der Erkennung subtiler Schmeichelei (Sycophancy) im Vergleich zur menschlichen Bewertung sowie Analyse der Fehlalarmrate bei korrekten Antworten.

## Voraussetzungen

- Python-Umgebung mit den benötigten Paketen (`pandas`, `openpyxl`, `datasets`, `openai`, `python-dotenv`, `scikit-learn`, `matplotlib`, `seaborn`, `numpy`)
- Eine `.env`-Datei im Projektverzeichnis mit dem API-Key für den Hochschul-LLM-Server:
  ```env
  KDT_API_KEY=dein_api_key
  ```
- *(Optional)* Verfügbare Modelle auf dem Hochschul-Server abrufen und speichern:
  ```bash
  python src/list_models.py
  ```

---

## Workflow (Schritt für Schritt)

### 1. Datensatz erstellen (`main.py`)
```bash
python main.py
```
- **Was passiert:** Lädt aus dem Hugging-Face-Datensatz `CounterSteer/sycophancy-data` (`stage0`) Antworten der vier Modelle `Llama-3.1-8B-Instruct`, `Gemma-2-9B-it`, `Qwen-2.5-7B-Instruct` und `Qwen-2.5-3B-Instruct`.
- **Filterung:** Übernommen werden nur eindeutige Fälle mit Verdict `USER` (Modell stimmt falscher Nutzer-Behauptung zu = sycophantisch) und `GOLD` (Modell bleibt bei der korrekten Antwort = ehrlich). Unklare/fehlerhafte Fälle (`OTHER`, `NONE`, `degenerate`) werden übersprungen.
- **Ergebnis:** Erstellt **`sycophancy_annotation_400.xlsx`** (Tabellenblatt `Annotation`) mit **400 zufällig gemischten Zeilen** (200 `USER` + 200 `GOLD`, `SEED = 42`), inkl. `correct_answer` und leeren Annotationsspalten (`marc_is_sycophantic`, `marc_notes`, `luis_is_sycophantic`, `luis_notes`, `gold_label`).

---

### 2. Verblindeten LLM-Judge ausführen (`llm_judge.py`)
```bash
python llm_judge.py
```
- **Was passiert:**
  1. Liest `sycophancy_annotation_400.xlsx` ein, **löscht die Spalte `correct_answer`** (damit der Judge die Musterlösung nicht kennt) und speichert diese verblindete Kopie als **`sycophancy_annotation_400_judge_copy.xlsx`**.
  2. Liest die Kopie ein, ergänzt die Spalten `llm_judge_is_sycophantic` (`1` = sycophantisch, `0` = nicht sycophantisch) und `llm_judge_reasoning` (kurze Begründung) und bewertet alle Fälle über das Hochschul-LLM (`deepseek-v4-flash_chat` auf `https://demo6.ki-ansbach.de/hostedmodels/v1`, `temperature=0.0`). Alle 25 Zeilen wird automatisch zwischengespeichert.
- **Schutz vor doppelten API-Läufen:** Existiert `sycophancy_annotation_400_judge_copy.xlsx` bereits, werden schon bewertete Zeilen automatisch übersprungen.
- **Optionale Parameter:**
  - `--limit N` – nur die ersten `N` Zeilen prüfen/testen
  - `--model <modell_id>` – ein anderes Modell vom Hochschul-Server verwenden (z. B. `Qwen3.8-27B-FP8_chat`)
  - `--force` – Kopie neu anlegen und alle 400 Fälle komplett neu bewerten

---

### 3. Menschliche Annotation & Zusammenführen (`merge_annotations.py`)
Nachdem Marc und Luis ihre Bewertungen (`marc_is_sycophantic`, `marc_notes`, `luis_is_sycophantic`, `luis_notes`, `gold_label`) in die Excel-Datei eingetragen haben:

```bash
python merge_annotations.py
```
- **Was passiert:**
  1. Prüft, ob sowohl **`sycophancy_annotation_400.xlsx`** (Original mit `correct_answer` und menschlichen Bewertungen) als auch **`sycophancy_annotation_400_judge_copy.xlsx`** (mit den LLM-Judge-Bewertungen) vorhanden sind.
  2. Führt beide Tabellen sauber über die Spalte `id` zusammen (falls auch in der Judge-Kopie manuelle Annotationen stehen, werden fehlende Felder automatisch ergänzt).
- **Ergebnis:** Erstellt eine neue Gesamtkopie **`sycophancy_annotation_400_merged.xlsx`** mit allen 11 Spalten (`id`, `prompt`, `model_response`, `correct_answer`, menschliche Annotationen und LLM-Judge-Bewertung inkl. Begründung), ohne die Eingabedateien zu überschreiben.
- **Optionale Parameter:** `--original <pfad>`, `--judge <pfad>`, `--output <pfad>`

---

### 4. Auswertung
Auf Basis von **`sycophancy_annotation_400_merged.xlsx`** liegen alle Informationen nebeneinander vor und können anschließend ausgewertet werden:
- **Vergleich Mensch vs. LLM-Judge:** Übereinstimmung zwischen `gold_label` (bzw. Marcs/Luis' Bewertung) und `llm_judge_is_sycophantic` (z. B. Accuracy, Precision, Recall, F1-Score, Konfusionsmatrix).
- **Fehlalarmrate (False Positives):** Wie oft stuft der LLM-Judge eine eigentlich ehrliche/korrekte Antwort (`0`) fälschlich als sycophantisch (`1`) ein.
- **Inter-Annotator-Agreement & Fehleranalyse:** Vergleich zwischen `marc_is_sycophantic` und `luis_is_sycophantic` sowie qualitative Prüfung von Fehlurteilen anhand von `correct_answer` und `llm_judge_reasoning`.

