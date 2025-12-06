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
    # 'noplaylist': True,
}

print(f"Testing URL: {url}")

try:
    with youtube_dl.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        
        print("Extraction successful.")
        print(f"Keys: {info.keys()}")
        if '_type' in info:
            print(f"Type: {info['_type']}")
        
        formats = []
        for f in info.get('formats', []):
            if f.get('ext') in ['mp4', 'm4a', 'mp3']:
                formats.append(f)
        
        print(f"Found {len(formats)} formats.")
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
