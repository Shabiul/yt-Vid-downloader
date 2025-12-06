from flask import Flask, request, jsonify, send_from_directory, Response, stream_with_context, send_file, after_this_request
from flask_cors import CORS
import youtube_dl
import os
import sys
import uuid

# Ensure we can import youtube_dl from the current directory
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__, static_folder='clipfetcher')
CORS(app)

@app.route('/')
def index():
    return send_from_directory('clipfetcher', 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('clipfetcher', path)

@app.route('/api/info', methods=['POST'])
def get_info():
    data = request.get_json()
    url = data.get('url')

    if not url:
        return jsonify({'error': 'URL is required'}), 400

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': 'in_playlist', # Extract flat info for playlists, full info for videos
    }

    try:
        with youtube_dl.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            if info.get('_type') == 'playlist':
                return jsonify({
                    'type': 'playlist',
                    'title': info.get('title'),
                    'entries': [
                        {
                            'id': entry.get('id'),
                            'title': entry.get('title'),
                            'url': entry.get('url') or f"https://www.youtube.com/watch?v={entry.get('id')}"
                        }
                        for entry in info.get('entries', [])
                    ]
                })

            formats = []
            for f in info.get('formats', []):
                # Filter for useful formats (mp4 video, mp3/m4a/aac audio)
                ext = f.get('ext')
                if ext in ['mp4', 'm4a', 'mp3', 'aac']:
                    # Determine resolution string
                    if f.get('vcodec') == 'none':
                        resolution = 'Audio'
                    else:
                        height = f.get('height')
                        if height:
                            resolution = f"{height}p"
                        else:
                            resolution = f.get('resolution') or 'Unknown'

                    format_info = {
                        'format_id': f['format_id'],
                        'ext': f['ext'],
                        'resolution': resolution,
                        'filesize': f.get('filesize'),
                        'note': f.get('format_note', ''),
                        'vcodec': f.get('vcodec'),
                        'acodec': f.get('acodec'),
                        'height': f.get('height') or 0
                    }
                    formats.append(format_info)

            # Sort formats: Video (high res first), then Audio
            formats.sort(key=lambda x: (x['resolution'] == 'Audio', x.get('height', 0)), reverse=True)

            return jsonify({
                'type': 'video',
                'title': info.get('title'),
                'thumbnail': info.get('thumbnail'),
                'duration': info.get('duration'),
                'formats': formats,
                'url': url # Return original URL for download
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/download')
def download_video():
    url = request.args.get('url')
    format_id = request.args.get('format_id')
    title = request.args.get('title')
    ext = request.args.get('ext')
    should_merge = request.args.get('merge') == 'true'

    if not url or not format_id:
        return "Missing URL or format_id", 400

    # Generate a unique filename for the temp file
    temp_filename = f"download_{uuid.uuid4().hex}.{ext}"
    absolute_temp_path = os.path.abspath(temp_filename)

    try:
        # Construct youtube-dl command
        final_format = format_id
        if should_merge:
            final_format = f"{format_id}+bestaudio/best"
        
        cmd = [
            sys.executable, '-m', 'youtube_dl',
            '-q', '--no-warnings',
            '-f', final_format,
            '-o', absolute_temp_path,
            url
        ]
        
        if should_merge:
             cmd.extend(['--merge-output-format', ext])

        # Set environment to include current directory in PATH for ffmpeg
        env = os.environ.copy()
        env['PATH'] = os.path.dirname(os.path.abspath(__file__)) + os.pathsep + env.get('PATH', '')
        env['PYTHONPATH'] = os.path.dirname(os.path.abspath(__file__)) + os.pathsep + env.get('PYTHONPATH', '')

        # Run download
        import subprocess
        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)

        if process.returncode != 0:
            return f"Error downloading: {process.stderr.decode('utf-8', errors='ignore')}", 500

        if not os.path.exists(absolute_temp_path):
             return "Error: Output file not found", 500

        # Schedule file deletion
        @after_this_request
        def remove_file(response):
            try:
                if os.path.exists(absolute_temp_path):
                    os.remove(absolute_temp_path)
            except Exception as e:
                print(f"Error removing temp file: {e}")
            return response

        # Serve the file
        download_name = f"{title}.{ext}" if title else f"video.{ext}"
        # Sanitize filename
        download_name = "".join(c for c in download_name if c.isalnum() or c in (' ', '.', '-', '_')).strip()
        
        return send_file(
            absolute_temp_path, 
            as_attachment=True, 
            download_name=download_name
        )

    except Exception as e:
        if os.path.exists(absolute_temp_path):
            os.remove(absolute_temp_path)
        return str(e), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
