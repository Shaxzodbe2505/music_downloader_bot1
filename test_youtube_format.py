#!/usr/bin/env python3
"""Test script to check what formats are available for a YouTube video."""
import yt_dlp

VIDEO_ID = "zT4our53Iaw"
url = f"https://www.youtube.com/watch?v={VIDEO_ID}"

ydl_opts = {
    'quiet': False,
    'no_warnings': False,
    'listformats': True,  # List all formats
    'socket_timeout': 30,
    'extractor_args': {
        'youtube': {
            'player_client': ['android', 'ios', 'mweb'],
            'skip': ['hls', 'dash'],
            'player_skip': ['webpage', 'configs'],
        }
    },
}

print(f"Testing YouTube video: {url}")
print("=" * 60)

try:
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        print(f"\n✅ Video found: {info.get('title')}")
        print(f"Duration: {info.get('duration')} seconds")
        print(f"Available formats: {len(info.get('formats', []))}")
except Exception as e:
    print(f"\n❌ Error: {e}")
