from pathlib import Path
from pytrends.request import TrendReq
import pandas as pd


def main():
    base_dir = Path(__file__).resolve().parents[1]
    raw_dir = base_dir / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    # Türkçe arayüz, Türkiye verisi
    pytrends = TrendReq(hl="tr-TR", tz=180)

    keywords = ["altın", "gram altın", "ons altın"]

    # son 3 ay
    pytrends.build_payload(
        kw_list=keywords,
        cat=0,
        timeframe="today 3-m",
        geo="TR",
        gprop=""
    )

    interest_df = pytrends.interest_over_time()

    if interest_df.empty:
        print("Google Trends verisi alınamadı.")
        return

    interest_output = raw_dir / "google_trends_interest.csv"
    interest_df.to_csv(interest_output, encoding="utf-8-sig")

    print(f"Interest over time kaydedildi: {interest_output}")
    print(interest_df.head())

    # related queries
    related_queries = pytrends.related_queries()

    all_related = []

    for keyword, value in related_queries.items():
        top_df = value.get("top")
        rising_df = value.get("rising")

        if top_df is not None:
            temp_top = top_df.copy()
            temp_top["keyword"] = keyword
            temp_top["type"] = "top"
            all_related.append(temp_top)

        if rising_df is not None:
            temp_rising = rising_df.copy()
            temp_rising["keyword"] = keyword
            temp_rising["type"] = "rising"
            all_related.append(temp_rising)

    if all_related:
        related_df = pd.concat(all_related, ignore_index=True)
        related_output = raw_dir / "google_trends_related_queries.csv"
        related_df.to_csv(related_output, index=False, encoding="utf-8-sig")

        print(f"Related queries kaydedildi: {related_output}")
        print(related_df.head())
    else:
        print("Related queries verisi bulunamadı.")


if __name__ == "__main__":
    main()