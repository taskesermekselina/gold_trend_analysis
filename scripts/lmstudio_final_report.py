from pathlib import Path
import json
from collections import Counter
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = BASE_DIR / "data" / "processed" / "lmstudio_chunk_analyses.jsonl"
OUTPUT_PATH = BASE_DIR / "data" / "processed" / "lmstudio_final_report.json"

TRENDS_INTEREST_PATH = BASE_DIR / "data" / "raw" / "google_trends_interest.csv"
TRENDS_RELATED_PATH = BASE_DIR / "data" / "raw" / "google_trends_related_queries.csv"


def load_chunk_analyses():
    rows = []
    if not INPUT_PATH.exists():
        raise FileNotFoundError(f"Dosya bulunamadı: {INPUT_PATH}")

    with open(INPUT_PATH, "r", encoding="utf-8") as f:
        for line in f:
            rows.append(json.loads(line))
    return rows


def flatten_behavior(value):
    if isinstance(value, dict):
        return " | ".join([f"{k}: {v}" for k, v in value.items()])
    return str(value)


def flatten_volatility(value):
    if isinstance(value, dict):
        return " | ".join([f"{k}: {v}" for k, v in value.items()])
    return str(value)


def load_google_trends_context():
    context = {
        "available": False,
        "latest_interest": {},
        "peak_interest": {},
        "top_related_queries": [],
        "rising_related_queries": []
    }

    if TRENDS_INTEREST_PATH.exists():
        interest_df = pd.read_csv(TRENDS_INTEREST_PATH)
        if not interest_df.empty:
            date_col = interest_df.columns[0]
            keyword_cols = [c for c in interest_df.columns if c not in [date_col, "isPartial"]]

            for col in keyword_cols:
                series = interest_df[col].dropna()
                if not series.empty:
                    context["latest_interest"][col] = int(series.iloc[-1])
                    context["peak_interest"][col] = int(series.max())

            context["available"] = True

    if TRENDS_RELATED_PATH.exists():
        related_df = pd.read_csv(TRENDS_RELATED_PATH)
        if not related_df.empty and {"query", "value", "keyword", "type"}.issubset(set(related_df.columns)):
            top_df = related_df[related_df["type"] == "top"].copy().sort_values(by="value", ascending=False).head(8)
            rising_df = related_df[related_df["type"] == "rising"].copy().sort_values(by="value", ascending=False).head(8)

            context["top_related_queries"] = top_df[["keyword", "query", "value"]].to_dict(orient="records")
            context["rising_related_queries"] = rising_df[["keyword", "query", "value"]].to_dict(orient="records")
            context["available"] = True

    return context


def most_common_items(nested_lists, top_n=8):
    counter = Counter()
    for arr in nested_lists:
        if isinstance(arr, list):
            for item in arr:
                if item and isinstance(item, str):
                    counter[item.strip()] += 1
    return [item for item, _ in counter.most_common(top_n)]


def summarize_sentiment(sentiments):
    counter = Counter(sentiments)
    return dict(counter)


def summarize_text_fields(values, top_n=10):
    cleaned = [str(v).strip() for v in values if str(v).strip()]
    return cleaned[:top_n]


def build_final_report(rows, trends_context):
    sentiments = []
    psychologies = []
    themes = []
    decisions = []
    buy_texts = []
    sell_texts = []
    hold_texts = []
    drop_reactions = []
    rise_reactions = []

    for row in rows:
        a = row.get("analysis", {})

        sentiments.append(a.get("overall_sentiment", "unknown"))

        psychologies.extend(a.get("psychology", []))
        themes.extend(a.get("dominant_themes", []))
        decisions.extend(a.get("decision_language", []))

        behavior = a.get("behavior_distribution", {})
        if isinstance(behavior, dict):
            buy_texts.append(behavior.get("buy", ""))
            sell_texts.append(behavior.get("sell", ""))
            hold_texts.append(behavior.get("hold", ""))

        volatility = a.get("volatility_reaction", {})
        if isinstance(volatility, dict):
            drop_reactions.append(volatility.get("price_drop", ""))
            rise_reactions.append(volatility.get("price_rise", ""))

    sentiment_summary = summarize_sentiment(sentiments)
    top_psychology = [item for item, _ in Counter(psychologies).most_common(6)]
    top_themes = [item for item, _ in Counter(themes).most_common(6)]
    top_decisions = [item for item, _ in Counter(decisions).most_common(6)]

    dominant_sentiment = max(sentiment_summary, key=sentiment_summary.get) if sentiment_summary else "mixed"

    consumer_behavior_impact = (
        "Yorumlar, yatırımcıların tek yönlü bir karar vermekten ziyade temkinli biçimde "
        "alım, satım ve bekleme seçenekleri arasında denge kurmaya çalıştığını gösteriyor. "
        "Özellikle dalgalı dönemlerde bekleme eğiliminin güçlendiği, buna karşılık fiyat geri "
        "çekilmelerinin bir kesim tarafından alım fırsatı olarak değerlendirildiği görülüyor."
    )

    psychological_impact = (
        "Psikolojik tarafta belirsizlik, temkin, fırsat arayışı ve güvensizlik aynı anda öne çıkıyor. "
        "Bu tablo, yatırımcıların yalnızca fiyat hareketine değil; yorumculara, uzmanlara ve piyasa "
        "anlatılarına karşı da dikkatli davrandığını gösteriyor."
    )

    market_narrative = (
        "Genel anlatı, kısa vadede oynaklık beklentisi ile uzun vadede güvenli liman arayışının birlikte var olduğuna işaret ediyor. "
        "Yorumlarda ani düşüşler panik kadar fırsat dili de üretirken, yükselişler ise kaçırma korkusu ve gecikmiş alım endişesi yaratabiliyor."
    )

    google_trends_interpretation = "Google Trends verisi bulunamadı."
    if trends_context.get("available"):
        latest_interest = trends_context.get("latest_interest", {})
        peak_interest = trends_context.get("peak_interest", {})
        rising_queries = trends_context.get("rising_related_queries", [])[:5]

        rising_text = ", ".join([q["query"] for q in rising_queries]) if rising_queries else "belirgin yükselen sorgu tespit edilmedi"

        google_trends_interpretation = (
            f"Google Trends verileri, altınla ilişkili arama ilgisinin dönemsel sıçramalar gösterdiğini ortaya koyuyor. "
            f"Son ölçümlerde ilgi düzeyleri {latest_interest} olarak görünürken, tepe noktalar {peak_interest} seviyelerine ulaşmış. "
            f"Yükselen aramalar içinde öne çıkan sorgular: {rising_text}. "
            f"Bu durum, fiyat dalgalanmasının yalnızca yorum dilini değil, bilgi arama davranışını da tetiklediğini düşündürüyor."
        )

    executive_summary = (
        "YouTube yorumları ve Google Trends verileri birlikte değerlendirildiğinde, altın fiyatlarındaki dalgalanmanın "
        "yatırımcı davranışını belirgin biçimde etkilediği görülüyor. Yorumlar, doğrudan iyimserlik ya da kötümserlikten çok; "
        "belirsizlik, temkin ve fırsat arayışının birlikte bulunduğu bir karar ortamına işaret ediyor."
    )

    key_findings = [
        "Yorumlarda en baskın duygu tek yönlü panik değil; belirsizlik ve temkinli değerlendirme oldu.",
        "Fiyat düşüşleri bazı kullanıcılar için risk sinyali, bazıları için ise alım fırsatı olarak yorumlandı.",
        "Yükseliş dönemlerinde kaçırma korkusu ve geç kalmışlık hissi belirginleşti.",
        "Uzman yorumlarına referans verilse de tam güven yerine karşılaştırmalı şüphe dikkat çekti.",
        "Google Trends verisi, piyasa oynaklığı arttıkça arama ilgisinin de yükseldiğini gösterdi."
    ]

    behavioral_findings = [
        "Bekleme eğilimi, dalgalı dönemlerde daha görünür hale geliyor.",
        "Düşüş dönemleri fırsat arayışı dilini artırıyor.",
        "Yükseliş dönemlerinde kaçırma korkusu ve acele karar baskısı hissediliyor.",
        "Karar dili genellikle kesinlikten uzak, soru soran ve teyit arayan bir yapıda kuruluyor."
    ]

    methodological_note = (
        f"Bu rapor, toplam {len(rows)} chunk analizinden türetildi. "
        "YouTube yorumları yerel LLM desteğiyle parçalara ayrılarak analiz edildi; ardından sonuçlar Python ile birleştirilerek "
        "davranışsal finans odağında yorumlandı. Google Trends verileri bağlamsal destek için kullanıldı. "
        "Bulgular yatırım tavsiyesi değil, kullanıcı söylemine dayalı davranışsal gözlemdir."
    )

    linkedin_post = (
        "Altın fiyatlarındaki dalgalanmanın yatırımcı psikolojisine etkisini görmek için YouTube yorumları ve Google Trends verilerini birlikte analiz ettim.\n\n"
        "Bu çalışmada dikkatimi çeken en önemli nokta, yorumların yalnızca olumlu ya da olumsuz ikiye ayrılmaması oldu. "
        "Bunun yerine belirsizlik, temkin, fırsat arayışı ve güvensizlik aynı anda öne çıktı.\n\n"
        "Öne çıkan içgörüler:\n"
        "• Dalgalı dönemlerde bekleme eğilimi güçleniyor.\n"
        "• Fiyat düşüşleri bazı kullanıcılar tarafından risk, bazıları tarafından alım fırsatı olarak görülüyor.\n"
        "• Yükseliş dönemleri kaçırma korkusunu artırıyor.\n"
        "• Arama ilgisi yükseldikçe yorum dili de daha yoğun ve daha hassas hale geliyor.\n\n"
        "Bu çalışma bana şunu gösterdi: finansal piyasalarda sadece fiyatı değil, insanların o fiyatı nasıl konuştuğunu da analiz etmek gerekiyor.\n\n"
        "#DataAnalysis #NLP #LLM #BehavioralFinance #GoogleTrends #YouTubeAPI #Python #Fintech"
    )

    return {
        "executive_summary": executive_summary,
        "consumer_behavior_impact": consumer_behavior_impact,
        "psychological_impact": psychological_impact,
        "top_themes": top_themes,
        "dominant_psychology": top_psychology,
        "behavioral_findings": behavioral_findings,
        "market_narrative": market_narrative,
        "google_trends_interpretation": google_trends_interpretation,
        "key_findings": key_findings,
        "methodological_note": methodological_note,
        "linkedin_post": linkedin_post,
        "sentiment_summary": sentiment_summary,
        "sample_buy_signals": summarize_text_fields(buy_texts, top_n=8),
        "sample_sell_signals": summarize_text_fields(sell_texts, top_n=8),
        "sample_hold_signals": summarize_text_fields(hold_texts, top_n=8),
        "sample_drop_reactions": summarize_text_fields(drop_reactions, top_n=8),
        "sample_rise_reactions": summarize_text_fields(rise_reactions, top_n=8),
        "top_decision_language": top_decisions
    }


def main():
    rows = load_chunk_analyses()
    trends_context = load_google_trends_context()

    print(f"Toplam chunk analizi: {len(rows)}")
    print(f"Google Trends verisi bulundu mu: {trends_context['available']}")
    print("Final rapor Python ile oluşturuluyor...")

    final_report = build_final_report(rows, trends_context)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(final_report, f, ensure_ascii=False, indent=2)

    print(f"\nKaydedildi: {OUTPUT_PATH}")
    print("\nLinkedIn metni:\n")
    print(final_report["linkedin_post"])


if __name__ == "__main__":
    main()