import os
from pathlib import Path
import pandas as pd
import yfinance as yf


def main():
    # Proje kök dizini
    base_dir = Path(__file__).resolve().parents[1]
    raw_dir = base_dir / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    # Altın vadeli işlem verisi
    # GC=F -> Gold Futures
    df = yf.download("GC=F", period="30d", interval="1d")

    if df.empty:
        print("Veri çekilemedi.")
        return

    df.reset_index(inplace=True)

    output_path = raw_dir / "gold_prices.csv"
    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"Altın verisi kaydedildi: {output_path}")
    print(df.head())


if __name__ == "__main__":
    main()