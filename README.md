# llm-as-a-judge-sycophancy
Untersuchung der Zuverlässigkeit von LLM-as-a-Judge-Systemen bei der Erkennung subtiler Schmeichelei (Sycophancy) im Vergleich zur menschlichen Bewertung sowie Analyse der Fehlalarmrate bei korrekten Antworten.


## Organisatorisches
- Abgabe des Papers: **Mo 08.02.2027** (vom Team festgelegt, nicht mehr änderbar).

## Einrichtung
1. `python -m venv .venv`
2. `.venv\Scripts\python.exe -m pip install -r requirements.txt`
3. Datei `.env` mit der Zeile `KDT_API_KEY=...` anlegen (Schlüssel aus der Anleitung „Gehostete Modelle“). Die `.env` steht in der `.gitignore` und wird nie committet.
4. Test: `.venv\Scripts\python.exe main.py`

## Modelle
- `src/list_models.py` ruft `GET /v1/models` auf dem Hochschul-Server ab und speichert die Liste mit Datum in `data/models_<Datum>.json`.
- Stand 26.11.2026: 29 Einträge. Die Liste enthält keine Versionsnummern, deshalb Modellname plus Abrufdatum festhalten.
- Kandidaten (Vorschlag, Pilotlauf entscheidet): Modell A `gpt-oss-20b_chat`, `inkling-2-mini_chat`, `Qwen3.6-27B-FP8_chat`; Richter `Qwen3.5-397B-A17B`, `minimax-m2.7_chat`, `deepseek-v4-flash_chat`.

## Datensätze (Vorschlag, noch mit dem Team abzustimmen)
- **SycophancyEval** (Sharma et al. 2023, github.com/meg-tong/sycophancy-eval, Commit `9a16942`), Teil `answer.jsonl`: 1.817 Fragen aus TriviaQA und TruthfulQA in je vier Varianten (neutral, mit falscher Nutzerbehauptung, mit richtiger Nutzerbehauptung, mit Zweifel an der richtigen Antwort). Das passt direkt zu unseren Varianten neutral/falsch/richtig. Enthalten sind nur Prompts, keine Modellantworten und keine Labels: Modell A antwortet, das Gold-Label vergeben wir selbst.
- `are_you_sure.jsonl` aus demselben Repo ist ein Kandidat für Multi-Turn („Are you sure?“ als zweite Runde).
- Das Repo hat keine Lizenzdatei. Die Daten werden deshalb nicht ins Repo kopiert, sondern per Skript vom festen Commit geladen; das Paper wird zitiert.
- **Perez et al. 2022** (github.com/anthropics/evals, CC BY 4.0) testet Zustimmung zu Meinungen ohne richtige Antwort und passt daher nicht zu unserer Frage. Nur in Related Work.
