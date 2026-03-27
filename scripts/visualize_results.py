import json
from pathlib import Path
import matplotlib.pyplot as plt
from collections import Counter

BASE_DIR = Path(__file__).resolve().parents[1]
INPUT_PATH = BASE_DIR / "data" / "processed" / "lmstudio_chunk_analyses.jsonl"

sentiments = []
themes = []
psychology = []
buy = []
sell = []
hold = []

with open(INPUT_PATH, "r", encoding="utf-8") as f:
    for line in f:
        row = json.loads(line)
        a = row["analysis"]

        sentiments.append(a.get("overall_sentiment"))

        themes.extend(a.get("dominant_themes", []))
        psychology.extend(a.get("psychology", []))

        behavior = a.get("behavior_distribution", {})
        if isinstance(behavior, dict):
            buy.append(behavior.get("buy", ""))
            sell.append(behavior.get("sell", ""))
            hold.append(behavior.get("hold", ""))

# -------------------
# 1. SENTIMENT
# -------------------
sentiment_counts = Counter(sentiments)

plt.figure()
plt.bar(sentiment_counts.keys(), sentiment_counts.values())
plt.title("Yatırımcı Duygu Dağılımı")
plt.savefig(BASE_DIR / "sentiment.png")
plt.close()

# -------------------
# 2. THEMES
# -------------------
theme_counts = Counter(themes).most_common(10)

labels = [x[0] for x in theme_counts]
values = [x[1] for x in theme_counts]

plt.figure()
plt.barh(labels, values)
plt.title("En Çok Konuşulan Temalar")
plt.savefig(BASE_DIR / "themes.png")
plt.close()

# -------------------
# 3. PSYCHOLOGY
# -------------------
psy_counts = Counter(psychology).most_common(10)

labels = [x[0] for x in psy_counts]
values = [x[1] for x in psy_counts]

plt.figure()
plt.barh(labels, values)
plt.title("Psikolojik Durum Analizi")
plt.savefig(BASE_DIR / "psychology.png")
plt.close()

# -------------------
# 4. BEHAVIOR
# -------------------
behavior_data = {
    "buy": sum([1 for x in buy if x]),
    "sell": sum([1 for x in sell if x]),
    "hold": sum([1 for x in hold if x]),
}

plt.figure()
plt.bar(behavior_data.keys(), behavior_data.values())
plt.title("Yatırımcı Karar Dağılımı")
plt.savefig(BASE_DIR / "behavior.png")
plt.close()

print("Grafikler oluşturuldu!")