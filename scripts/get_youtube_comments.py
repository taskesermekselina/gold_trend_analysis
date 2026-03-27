from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
from googleapiclient.discovery import build
import os
import time


def get_youtube_service():
    load_dotenv()
    api_key = os.getenv("YOUTUBE_API_KEY")

    if not api_key:
        raise ValueError("YOUTUBE_API_KEY .env dosyasında bulunamadı.")

    youtube = build("youtube", "v3", developerKey=api_key)
    return youtube


def fetch_comments(youtube, video_id, max_comments=600):
    comments = []
    next_page_token = None

    while len(comments) < max_comments:
        try:
            request = youtube.commentThreads().list(
                part="snippet",
                videoId=video_id,
                maxResults=100,
                pageToken=next_page_token,
                textFormat="plainText"
            )
            response = request.execute()

            items = response.get("items", [])
            if not items:
                break

            for item in items:
                snippet = item["snippet"]["topLevelComment"]["snippet"]

                comments.append({
                    "video_id": video_id,
                    "author": snippet.get("authorDisplayName"),
                    "comment_text": snippet.get("textDisplay"),
                    "like_count": snippet.get("likeCount"),
                    "published_at": snippet.get("publishedAt")
                })

                if len(comments) >= max_comments:
                    break

            next_page_token = response.get("nextPageToken")
            if not next_page_token:
                break

            # API'yi yormamak için küçük bekleme
            time.sleep(0.5)

        except Exception as e:
            print(f"Hata oluştu - video_id: {video_id} -> {e}")
            break

    return comments


def main():
    base_dir = Path(__file__).resolve().parents[1]
    raw_dir = base_dir / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    youtube = get_youtube_service()

    videos_path = raw_dir / "youtube_top_videos.csv"

    if not videos_path.exists():
        raise FileNotFoundError(
            f"{videos_path} bulunamadı. Önce search_youtube_videos.py çalıştır."
        )

    videos_df = pd.read_csv(videos_path)

    if videos_df.empty:
        print("Video listesi boş.")
        return

    all_comments = []

    for index, row in videos_df.iterrows():
        video_id = row["video_id"]
        title = row["title"]
        channel_title = row.get("channel_title", "")

        print(f"\n[{index + 1}/{len(videos_df)}] Yorumlar çekiliyor:")
        print(f"Video: {title}")
        print(f"Video ID: {video_id}")

        comments = fetch_comments(
            youtube=youtube,
            video_id=video_id,
            max_comments=600
        )

        for c in comments:
            c["video_title"] = title
            c["channel_title"] = channel_title

        all_comments.extend(comments)

        print(f"Bu videodan çekilen yorum: {len(comments)}")
        print(f"Şu ana kadar toplam yorum: {len(all_comments)}")

        time.sleep(0.5)

    comments_df = pd.DataFrame(all_comments)

    if comments_df.empty:
        print("Hiç yorum çekilemedi.")
        return

    # Yorum metni boş olanları sil
    comments_df = comments_df.dropna(subset=["comment_text"]).copy()

    # Aynı video + aynı yorum tekrarlarını temizle
    comments_df = comments_df.drop_duplicates(subset=["video_id", "comment_text"]).copy()

    output_path = raw_dir / "youtube_comments_large.csv"
    comments_df.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"\nToplam {len(comments_df)} yorum kaydedildi.")
    print(f"Dosya: {output_path}")


if __name__ == "__main__":
    main()