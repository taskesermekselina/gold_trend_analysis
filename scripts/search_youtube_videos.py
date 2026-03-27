from pathlib import Path
from dotenv import load_dotenv
from googleapiclient.discovery import build
import pandas as pd
import os


def get_youtube_service():
    load_dotenv()
    api_key = os.getenv("YOUTUBE_API_KEY")

    if not api_key:
        raise ValueError("YOUTUBE_API_KEY bulunamadı. .env dosyanı kontrol et.")

    return build("youtube", "v3", developerKey=api_key)


def search_videos(youtube, query, max_results=20, published_after=None):
    request = youtube.search().list(
        part="snippet",
        q=query,
        type="video",
        order="relevance",
        maxResults=max_results,
        publishedAfter=published_after
    )
    response = request.execute()

    results = []
    for item in response.get("items", []):
        video_id = item["id"]["videoId"]
        snippet = item["snippet"]

        results.append({
            "video_id": video_id,
            "title": snippet.get("title"),
            "channel_title": snippet.get("channelTitle"),
            "published_at": snippet.get("publishedAt"),
            "query": query
        })

    return results


def enrich_video_stats(youtube, video_ids):
    stats_map = {}

    # YouTube API tek seferde en fazla 50 ID alır
    chunk_size = 50
    for i in range(0, len(video_ids), chunk_size):
        chunk = video_ids[i:i + chunk_size]

        request = youtube.videos().list(
            part="statistics,snippet",
            id=",".join(chunk)
        )
        response = request.execute()

        for item in response.get("items", []):
            stats = item.get("statistics", {})
            snippet = item.get("snippet", {})

            stats_map[item["id"]] = {
                "view_count": int(stats.get("viewCount", 0)),
                "like_count": int(stats.get("likeCount", 0)) if "likeCount" in stats else 0,
                "comment_count": int(stats.get("commentCount", 0)) if "commentCount" in stats else 0,
                "channel_title": snippet.get("channelTitle"),
                "title": snippet.get("title")
            }

    return stats_map


def main():
    base_dir = Path(__file__).resolve().parents[1]
    raw_dir = base_dir / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    youtube = get_youtube_service()

    queries = [
        "altın yorum",
        "gram altın yorum",
        "altın analiz",
        "ons altın yorum",
        "altın yükselecek mi",
        "altın düşer mi",
        "altın yatırım",
        "altın tahmin",
        "islam memiş altın",
        "altın teknik analiz"
    ]

    all_videos = []

    # Çok yeni videolarda yorum az olabilir, birkaç ay geriden tarıyoruz
    published_after = "2025-12-01T00:00:00Z"

    for query in queries:
        print(f"Video aranıyor: {query}")
        results = search_videos(
            youtube=youtube,
            query=query,
            max_results=20,
            published_after=published_after
        )
        all_videos.extend(results)

    if not all_videos:
        print("Hiç video bulunamadı.")
        return

    df = pd.DataFrame(all_videos)
    df = df.drop_duplicates(subset=["video_id"]).copy()

    stats_map = enrich_video_stats(youtube, df["video_id"].tolist())

    df["view_count"] = df["video_id"].map(lambda x: stats_map.get(x, {}).get("view_count", 0))
    df["like_count"] = df["video_id"].map(lambda x: stats_map.get(x, {}).get("like_count", 0))
    df["comment_count"] = df["video_id"].map(lambda x: stats_map.get(x, {}).get("comment_count", 0))

    # Yorumu olmayanları ele
    df = df[df["comment_count"] > 0].copy()

    # Yorum sayısı ve görüntülenmeye göre sırala
    df = df.sort_values(by=["comment_count", "view_count"], ascending=False)

    # İlk 15 videoyu al
    top_videos = df.head(15).copy()

    output_path = raw_dir / "youtube_top_videos.csv"
    top_videos.to_csv(output_path, index=False, encoding="utf-8-sig")

    print("\nSeçilen videolar:")
    print(top_videos[["video_id", "title", "channel_title", "comment_count", "view_count"]])

    print(f"\nToplam seçilen video sayısı: {len(top_videos)}")
    print(f"Kaydedildi: {output_path}")


if __name__ == "__main__":
    main()