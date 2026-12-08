from pathlib import Path

import yt_dlp


download_dir = Path(__file__).resolve().parent / "downloads"
download_dir.mkdir(parents=True, exist_ok=True)

video_url = input("Enter video URL: ").strip()
if not video_url:
    raise SystemExit("A video URL is required.")

options = {
    "format": "bestvideo+bestaudio/best",
    "outtmpl": str(download_dir / "%(title)s.%(ext)s"),
    "merge_output_format": "mp4",
}

with yt_dlp.YoutubeDL(options) as downloader:
    downloader.download([video_url])

print("Video download completed!")
