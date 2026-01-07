#!/usr/bin/env python3
"""Test YouTube download to debug format issues."""

import yt_dlp

# Test URL (the one that's failing)
url = "https://www.youtube.com/watch?v=lNArC2DPds0"

print("=" * 60)
print("Testing YouTube Download")
print("=" * 60)
print(f"URL: {url}\n")

# Test 1: List available formats
print("1️⃣ Listing available formats...")
print("-" * 60)

ydl_opts_list = {
    'quiet': False,
    'no_warnings': False,
    'listformats': True,
}

try:
    with yt_dlp.YoutubeDL(ydl_opts_list) as ydl:
        ydl.extract_info(url, download=False)
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "=" * 60)
print("2️⃣ Trying to download with 'bestaudio/best'...")
print("-" * 60)

ydl_opts_download = {
    'quiet': False,
    'format': 'bestaudio/best',
    'outtmpl': 'test_audio.%(ext)s',
}

try:
    with yt_dlp.YoutubeDL(ydl_opts_download) as ydl:
        info = ydl.extract_info(url, download=True)
        print(f"\n✅ Downloaded: {info.get('title')}")
        print(f"Format: {info.get('format')}")
        print(f"Ext: {info.get('ext')}")
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "=" * 60)
print("3️⃣ Trying with Android client...")
print("-" * 60)

ydl_opts_android = {
    'quiet': False,
    'format': 'bestaudio/best',
    'outtmpl': 'test_audio_android.%(ext)s',
    'extractor_args': {
        'youtube': {
            'player_client': ['android'],
        }
    },
}

try:
    with yt_dlp.YoutubeDL(ydl_opts_android) as ydl:
        info = ydl.extract_info(url, download=True)
        print(f"\n✅ Downloaded with Android client: {info.get('title')}")
        print(f"Format: {info.get('format')}")
        print(f"Ext: {info.get('ext')}")
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "=" * 60)
print("Done!")
print("=" * 60)
