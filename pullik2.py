import subprocess

def download_audio(video_id):
    url = f"https://www.youtube.com/watch?v={video_id}"

    cmd = [
        "yt-dlp",
        "-x",
        "--audio-format", "mp3",
        "--no-playlist",
        url
    ]

    subprocess.run(cmd, check=True)
