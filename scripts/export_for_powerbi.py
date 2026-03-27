import json
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
INPUT_PATH = BASE_DIR / "data" / "processed" / "lmstudio_chunk_analyses.jsonl"
OUTPUT_DIR = BASE_DIR / "data" / "processed" / "powerbi_exports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

rows = []

with open(INPUT_PATH, "r", encoding="utf-8") as f:
    for line in f:
        row = json.loads(line)
        a = row["analysis"]

        behavior = a.get("behavior_distribution", {})
        volatility = a.get("volatility_reaction", {})

        rows.append({
            "chunk_id": row.get("chunk_id"),
            "comment_count": row.get("comment_count"),
            "overall_sentiment": a.get("overall_sentiment"),
            "buy": behavior.get("buy"),
            "sell": behavior.get("sell"),
            "hold": behavior.get("hold"),
            "price_drop_reaction": volatility.get("price_drop"),
            "price_rise_reaction": volatility.get("price_rise"),
            "psychology": ", ".join(a.get("psychology", [])),
            "dominant_themes": ", ".join(a.get("dominant_themes", [])),
            "decision_language": ", ".join(a.get("decision_language", [])),
            "linkedin_ready_summary": a.get("linkedin_ready_summary")
        })

df = pd.DataFrame(rows)
df.to_csv(OUTPUT_DIR / "chunk_analysis_flat.csv", index=False, encoding="utf-8-sig")

# Final report varsa onu da export et
final_report_path = BASE_DIR / "data" / "processed" / "lmstudio_final_report.json"
if final_report_path.exists():
    with open(final_report_path, "r", encoding="utf-8") as f:
        final_report = json.load(f)

    final_rows = []
    for key, value in final_report.items():
        if isinstance(value, list):
            value = ", ".join(map(str, value))
        elif isinstance(value, dict):
            value = json.dumps(value, ensure_ascii=False)
        final_rows.append({"metric": key, "value": value})

    pd.DataFrame(final_rows).to_csv(
        OUTPUT_DIR / "final_report_flat.csv",
        index=False,
        encoding="utf-8-sig"
    )

print("Power BI için CSV dosyaları hazır.")