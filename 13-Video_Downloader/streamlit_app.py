from pathlib import Path

import streamlit as st
import yt_dlp


st.set_page_config(
    page_title="Video Downloader",
    page_icon=":material/download:",
    layout="centered",
)

DOWNLOAD_DIR = Path(__file__).resolve().parent / "downloads"
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)


st.title("Video Downloader", text_alignment="center")
st.write("Paste a supported video link and save it to your downloads.")
st.caption("Downloads are saved in the downloads folder.")

with st.container(border=True):
    with st.form("download_form", border=False):
        url = st.text_input(
            "Video URL",
            placeholder="https://example.com/video",
            label_visibility="collapsed",
        )

        quality = st.segmented_control(
            "Quality",
            options=["Best", "1080p", "720p", "Audio only"],
            default="Best",
            selection_mode="single",
        )

        submitted = st.form_submit_button(
            "Download",
            icon=":material/download:",
            type="primary",
            width="stretch",
        )

if submitted:
    if not url.strip():
        st.error("Enter a video URL before downloading.", icon=":material/error:")
    else:
        if quality == "1080p":
            format_string = "bestvideo[height<=1080]+bestaudio/best[height<=1080]"
        elif quality == "720p":
            format_string = "bestvideo[height<=720]+bestaudio/best[height<=720]"
        elif quality == "Audio only":
            format_string = "bestaudio/best"
        else:
            format_string = "bestvideo+bestaudio/best"

        progress_slot = st.status("Preparing download...", expanded=True)
        latest_filename = None

        def progress_hook(event):
            global latest_filename

            if event.get("info_dict") and event["info_dict"].get("_filename"):
                latest_filename = event["info_dict"]["_filename"]

            if event["status"] == "downloading":
                downloaded = event.get("downloaded_bytes", 0)
                total = event.get("total_bytes") or event.get("total_bytes_estimate")

                if total:
                    progress = downloaded / total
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
        }

        if quality == "Audio only":
            options.pop("merge_output_format")
            options["postprocessors"] = [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }]

        try:
            with yt_dlp.YoutubeDL(options) as downloader:
                info = downloader.extract_info(url.strip(), download=True)

            if info:
                title = info.get("title", "Downloaded video")
                expected_path = downloader.prepare_filename(info)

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

            st.success(f"Downloaded: {title}", icon=":material/check_circle:")

            if final_path and final_path.exists():
                mime = "audio/mpeg" if quality == "Audio only" else "video/mp4"
                with final_path.open("rb") as file:
                    st.download_button(
                        "Save to device",
                        data=file,
                        file_name=final_path.name,
                        mime=mime,
                        icon=":material/download:",
                        width="stretch",
                    )

        except Exception as error:
            progress_slot.update(
                label="Download failed",
                state="error",
                expanded=True,
            )
            st.error(str(error), icon=":material/error:")
