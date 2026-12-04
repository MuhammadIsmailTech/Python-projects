
import yt_dlp

# Ask user for video URL
video_url = input("Enter video URL: ")

# Download settings
options = {
    'format': 'bestvideo+bestaudio/best',
    'outtmpl': 'downloads/%(title)s.%(ext)s',
    'merge_output_format': 'mp4'
}

# Download video
with yt_dlp.YoutubeDL(options) as downloader:
    downloader.download([video_url])

print("Video download completed!")