import asyncio
import os
import uuid
import edge_tts
from flask import Flask, render_template, request, send_file, jsonify

app = Flask(__name__)

# Directory to store temporary audio files
# On Render, /tmp is usually writable and cleared on restart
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
        app.logger.error(f"Error fetching voices: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/convert', methods=['POST'])
async def convert():
    text = request.form.get('text')
    voice = request.form.get('voice')
    
    if not text or not voice:
        return "Missing text or voice", 400

    # Use a unique filename to avoid collisions
    output_filename = f"{uuid.uuid4()}.mp3"
    output_path = os.path.join(OUTPUT_DIR, output_filename)
    
    try:
        # edge-tts is inherently async, so we await it
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(output_path)
        
        # Check if file was created
        if not os.path.exists(output_path):
            return "Failed to generate audio file", 500
            
        return send_file(
            output_path, 
            as_attachment=True, 
            download_name="speech.mp3",
            mimetype="audio/mpeg"
        )
    except Exception as e:
        app.logger.error(f"Conversion error: {e}")
        return f"Error: {str(e)}", 500

# Cleanup old files periodically (optional but good for production)
def cleanup_old_files():
    import time
    now = time.time()
    for f in os.listdir(OUTPUT_DIR):
        f_path = os.path.join(OUTPUT_DIR, f)
        if os.stat(f_path).st_mtime < now - 3600: # 1 hour old
            try:
                os.remove(f_path)
            except:
                pass

if __name__ == '__main__':
    # For local testing
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)
