from pathlib import Path
import shutil
from urllib.parse import urlparse

import streamlit as st
import yt_dlp

try:
    from imageio_ffmpeg import get_ffmpeg_exe
except ImportError:
    get_ffmpeg_exe = None


st.set_page_config(
    page_title="Video Downloader",
    page_icon=":material/download:",
    layout="centered",
)

DOWNLOAD_DIR = Path(__file__).resolve().parent / "downloads"
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)


with st.container(horizontal_alignment="center"):
    st.markdown("## :material/downloading:")
    st.title("Video Downloader", text_alignment="center")
    st.write(
        "Paste a video link, choose a quality, and save the result to your device."
    )

st.space("small")

with st.container(border=True):
    with st.form("download_form", border=False):
        url = st.text_input(
            "Video URL",
            placeholder="https://example.com/video",
        )

        st.caption("Output quality")
        quality = st.segmented_control(
            "Quality",
            options=["Best", "1080p", "720p", "Audio only"],
            default="Best",
            selection_mode="single",
            label_visibility="collapsed",
            width="stretch",
        )

        submitted = st.form_submit_button(
            "Download video",
            icon=":material/download:",
            type="primary",
            width="stretch",
        )

if submitted:
    video_url = url.strip()
    parsed_url = urlparse(video_url)

    if not video_url:
        st.error("Enter a video URL before downloading.", icon=":material/error:")
    elif parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
        st.error(
            "Enter a valid HTTP or HTTPS video URL.",
            icon=":material/error:",
        )
    else:
        ffmpeg_path = shutil.which("ffmpeg")
        if not ffmpeg_path and get_ffmpeg_exe:
            ffmpeg_path = get_ffmpeg_exe()

        if quality == "1080p":
            format_string = "bestvideo[height<=1080]+bestaudio/best[height<=1080]"
        elif quality == "720p":
            format_string = "bestvideo[height<=720]+bestaudio/best[height<=720]"
        elif quality == "Audio only":
            format_string = "bestaudio/best"
        else:
            format_string = "bestvideo+bestaudio/best"

        if not ffmpeg_path:
            if quality == "Audio only":
                st.error(
                    "Audio downloads require FFmpeg. Install FFmpeg and restart the app.",
                    icon=":material/error:",
                )
                st.stop()
            format_string = "best"

        progress_slot = st.status("Preparing download...", expanded=True)
        progress_bar = st.progress(0)
        downloaded_filename = {"path": None}

        def progress_hook(event):
            info = event.get("info_dict") or {}
            filename = info.get("_filename") or event.get("filename")
            if filename:
                downloaded_filename["path"] = str(filename)

            if event["status"] == "downloading":
                downloaded = event.get("downloaded_bytes", 0)
                total = event.get("total_bytes") or event.get("total_bytes_estimate")

                if total:
                    progress = downloaded / total
                    progress_bar.progress(min(max(progress, 0.0), 1.0))
                    progress_slot.update(
                        label=f"Downloading — {progress:.1%}",
                        state="running",
                    )
                else:
                    progress_slot.update(label="Downloading...", state="running")
            elif event["status"] == "finished":
                progress_slot.update(label="Processing and merging...", state="running")

        options = {
            "format": format_string,
            "outtmpl": str(DOWNLOAD_DIR / "%(title)s.%(ext)s"),
            "merge_output_format": "mp4" if quality != "Audio only" else None,
            "progress_hooks": [progress_hook],
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "restrictfilenames": True,
            "windowsfilenames": True,
            "retries": 3,
            "fragment_retries": 3,
        }

        if ffmpeg_path:
            options["ffmpeg_location"] = ffmpeg_path

        if quality == "Audio only":
            options.pop("merge_output_format")
            options["postprocessors"] = [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }]

        try:
            title = "Downloaded video"
            final_path = None

            try:
                with yt_dlp.YoutubeDL(options) as downloader:
                    info = downloader.extract_info(video_url, download=True)
            except yt_dlp.utils.DownloadError as format_error:
                if "Requested format is not available" not in str(format_error):
                    raise

                fallback_options = dict(options)
                fallback_options["format"] = "best"
                with yt_dlp.YoutubeDL(fallback_options) as downloader:
                    info = downloader.extract_info(video_url, download=True)

            if info:
                title = info.get("title", "Downloaded video")
                expected_path = (
                    downloaded_filename["path"] or downloader.prepare_filename(info)
                )

                if quality == "Audio only":
                    final_path = Path(expected_path).with_suffix(".mp3")
                else:
                    final_path = Path(expected_path)
                    if final_path.suffix.lower() != ".mp4":
                        final_path = final_path.with_suffix(".mp4")

                if not final_path.exists():
                    candidates = sorted(
                        DOWNLOAD_DIR.iterdir(),
                        key=lambda item: item.stat().st_mtime,
                        reverse=True,
                    )
                    if candidates:
                        final_path = candidates[0]

            progress_slot.update(
                label="Download complete",
                state="complete",
                expanded=False,
            )
            progress_bar.progress(1.0)

            if final_path and final_path.exists():
                mime = "audio/mpeg" if quality == "Audio only" else "video/mp4"

                with st.container(border=True):
                    result_icon, result_details = st.columns(
                        [0.12, 0.88],
                        vertical_alignment="center",
                    )
                    with result_icon:
                        st.markdown("## :material/check_circle:")
                    with result_details:
                        st.subheader(title)
                        st.caption(f"{quality} · {final_path.name}")

                    with final_path.open("rb") as file:
                        st.download_button(
                            "Save to device",
                            data=file,
                            file_name=final_path.name,
                            mime=mime,
                            icon=":material/download:",
                            type="primary",
                            width="stretch",
                        )
            else:
                st.error(
                    "The download finished, but the saved file could not be located.",
                    icon=":material/error:",
                )

        except yt_dlp.utils.DownloadError as error:
            progress_slot.update(
                label="Download failed",
                state="error",
                expanded=True,
            )
            error_text = str(error).strip()
            st.error(
                "The video could not be downloaded. Check that the URL is valid "
                "and that the site allows downloads.",
                icon=":material/error:",
            )
            with st.expander("Technical details", icon=":material/build:"):
                st.code(error_text[-4000:], language="text")

        except (OSError, ValueError) as error:
            progress_slot.update(
                label="Download failed",
                state="error",
                expanded=True,
            )
            st.error(str(error), icon=":material/error:")

        except Exception as error:
            progress_slot.update(
                label="Download failed",
                state="error",
                expanded=True,
            )
            st.error(
                f"An unexpected download error occurred: {error}",
                icon=":material/error:",
            )
