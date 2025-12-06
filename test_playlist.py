import youtube_dl
import json
import sys
import os

# Ensure we can import youtube_dl from the current directory
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

url = "https://www.youtube.com/watch?v=gcm6_1olWCE&list=RDGMEMQ1dJ7wXfLlqCjwV0xfSNbAVMgcm6_1olWCE&start_radio=1"

ydl_opts = {
    'quiet': True,
    'no_warnings': True,
    'extract_flat': 'in_playlist',
}

print(f"Testing URL: {url}")

try:
    with youtube_dl.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        
        print(f"Type: {info.get('_type')}")
        if info.get('_type') == 'playlist':
            print(f"Title: {info.get('title')}")
            entries = list(info.get('entries', []))
            print(f"Entries count: {len(entries)}")
            if entries:
                print(f"First entry: {entries[0]}")
        else:
            print("Not a playlist")
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
