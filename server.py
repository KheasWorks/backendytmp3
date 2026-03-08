"""
YT→MP3 Backend — Render.com ready
"""

import os
import re
import tempfile
import urllib.parse
from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
import yt_dlp

app = Flask(__name__)
CORS(app)

DOWNLOAD_DIR = tempfile.mkdtemp()


def sanitize(name):
    return re.sub(r'[\\/*?:"<>|]', '', name).strip()


@app.route('/download', methods=['POST'])
def download():
    data = request.get_json()
    url = data.get('url', '').strip()

    if not url:
        return jsonify({'error': 'No URL provided'}), 400
    if 'youtube.com' not in url and 'youtu.be' not in url:
        return jsonify({'error': 'Invalid YouTube URL'}), 400

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(DOWNLOAD_DIR, '%(title)s.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'quiet': True,
        'no_warnings': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = sanitize(info.get('title', 'audio'))
            mp3_path = os.path.join(DOWNLOAD_DIR, f"{title}.mp3")

        if not os.path.exists(mp3_path):
            return jsonify({'error': 'Conversion failed.'}), 500

        encoded_name = urllib.parse.quote(f"{title}.mp3")
        response = send_file(mp3_path, mimetype='audio/mpeg',
                             as_attachment=True, download_name=f"{title}.mp3")
        response.headers['X-Filename'] = encoded_name
        response.headers['Access-Control-Expose-Headers'] = 'X-Filename'
        return response

    except yt_dlp.utils.DownloadError as e:
        return jsonify({'error': str(e)}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/')
def index():
    return jsonify({'status': 'YT→MP3 API running'})


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
