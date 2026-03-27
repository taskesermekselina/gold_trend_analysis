from pathlib import Path
import json
import time
import pandas as pd
from tqdm import tqdm
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_PATH = BASE_DIR / "data" / "raw" / "youtube_comments_large.csv"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_PATH = PROCESSED_DIR / "lmstudio_chunk_analyses.jsonl"

client = OpenAI(
    base_url="http://127.0.0.1:1234/v1",
    api_key="lm-studio"
)

# LM Studio'da çalışan gerçek model adı
MODEL_NAME = "qwen2.5-7b-instruct-1m"

# Stabilite için küçük chunk
CHUNK_SIZE = 20
MAX_CHARS_PER_COMMENT = 140

MAX_RETRIES = 3
RETRY_WAIT_SECONDS = 8

ANALYSIS_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "behavioral_comment_analysis",
        "schema": {
            "type": "object",
            "properties": {
                "overall_sentiment": {
                    "type": "string",
                    "enum": ["positive", "negative", "neutral", "mixed"]
                },
                "behavior_distribution": {
                    "type": "object",
                    "properties": {
                        "buy": {"type": "string"},
                        "sell": {"type": "string"},
                        "hold": {"type": "string"}
                    },
                    "required": ["buy", "sell", "hold"],
                    "additionalProperties": False
                },
                "psychology": {
                    "type": "array",
                    "items": {"type": "string"}
                },
                "volatility_reaction": {
                    "type": "object",
                    "properties": {
                        "price_drop": {"type": "string"},
                        "price_rise": {"type": "string"}
                    },
                    "required": ["price_drop", "price_rise"],
                    "additionalProperties": False
                },
                "decision_language": {
                    "type": "array",
                    "items": {"type": "string"}
                },
                "dominant_themes": {
                    "type": "array",
                    "items": {"type": "string"}
                },
                "linkedin_ready_summary": {"type": "string"}
            },
            "required": [
                "overall_sentiment",
                "behavior_distribution",
                "psychology",
                "volatility_reaction",
                "decision_language",
                "dominant_themes",
                "linkedin_ready_summary"
            ],
            "additionalProperties": False
        }
    }
}

SYSTEM_PROMPT = """
Sen finansal davranış analizi yapan bir veri bilimcisin.

Görevin:
YouTube yorumlarından yatırımcı davranışını ve psikolojisini analiz etmek.

Odak noktaların:
- yatırımcı ne yapmayı düşünüyor (al / sat / bekle)
- hangi psikoloji baskın (korku, fırsat arayışı, FOMO, umut, güvensizlik, panik, sabır)
- fiyat dalgalanmasına verilen tepki
- uzmanlara güven / güvensizlik
- karar dili nasıl kuruluyor

Kurallar:
- sadece verilen veriye dayan
- yatırım tavsiyesi verme
- uydurma yapma
- Türkçe yaz
- kısa ama analitik yaz
- yüzde uydurma; sadece "baskın", "sınırlı", "yüksek", "zayıf" gibi nitel ifadeler kullan
"""

USER_PROMPT_TEMPLATE = """
Aşağıdaki altın yorumlarını davranışsal olarak analiz et.

Şunları çıkar:
1. Genel duygu
2. Yatırımcı davranışı dağılımı:
   - alım eğilimi
   - satım eğilimi
   - bekleme eğilimi
3. Psikolojik durum
4. Dalgalanma etkisi:
   - fiyat düşüşüne tepki
   - fiyat yükselişine tepki
5. Karar dili
6. Baskın temalar
7. LinkedIn için kısa profesyonel özet

Yorumlar:
{comments_block}
"""


def chunk_list(items, chunk_size):
    for i in range(0, len(items), chunk_size):
        yield items[i:i + chunk_size]


def clean_comment_text(text: str) -> str:
    text = str(text).strip().replace("\n", " ")
    return text[:MAX_CHARS_PER_COMMENT]


def main():
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Dosya bulunamadı: {RAW_PATH}")

    df = pd.read_csv(RAW_PATH)
    df = df.dropna(subset=["comment_text"]).copy()

    comments = [clean_comment_text(x) for x in df["comment_text"].tolist() if str(x).strip()]
    chunks = list(chunk_list(comments, CHUNK_SIZE))

    print(f"Toplam yorum: {len(comments)}")
    print(f"Toplam chunk: {len(chunks)}")

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        for idx, chunk in enumerate(tqdm(chunks, desc="Chunk analizleri")):
            comments_block = "\n".join([f"- {c}" for c in chunk])

            parsed = None

            for attempt in range(1, MAX_RETRIES + 1):
                try:
                    response = client.chat.completions.create(
                        model=MODEL_NAME,
                        messages=[
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {
                                "role": "user",
                                "content": USER_PROMPT_TEMPLATE.format(comments_block=comments_block)
                            }
                        ],
                        temperature=0.2,
                        response_format=ANALYSIS_SCHEMA
                    )

                    content = response.choices[0].message.content
                    parsed = json.loads(content)
                    break

                except Exception as e:
                    print(f"\nChunk {idx + 1} deneme {attempt}/{MAX_RETRIES} hata verdi: {e}")
                    time.sleep(RETRY_WAIT_SECONDS)

            if parsed is None:
                print(f"Chunk {idx + 1} tamamen atlandı.")
                continue

            row = {
                "chunk_id": idx + 1,
                "comment_count": len(chunk),
                "analysis": parsed
            }

            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            time.sleep(1.5)

    print(f"Kaydedildi: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()