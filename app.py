import asyncio
import os
import edge_tts
from flask import Flask, render_template, request, send_file, jsonify

app = Flask(__name__)

# Directory to store temporary audio files
# On Render, /tmp is usually writable
OUTPUT_DIR = "/tmp/audio"
os.makedirs(OUTPUT_DIR, exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/voices')
async def get_voices():
    try:
        voices = await edge_tts.VoicesManager.create()
        voice_list = voices.voices
        return jsonify(voice_list)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/convert', methods=['POST'])
async def convert():
    text = request.form.get('text')
    voice = request.form.get('voice')
    
    if not text or not voice:
        return "Missing text or voice", 400

    # Use a unique filename to avoid collisions
    import uuid
    output_filename = f"{uuid.uuid4()}.mp3"
    output_path = os.path.join(OUTPUT_DIR, output_filename)
    
    try:
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(output_path)
        return send_file(output_path, as_attachment=True, download_name="speech.mp3")
    except Exception as e:
        return str(e), 500

if __name__ == '__main__':
    # For local testing
    app.run(debug=True, host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
