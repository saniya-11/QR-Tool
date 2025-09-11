import os
import datetime
from flask import Flask, render_template, request, send_from_directory, redirect, url_for, flash
import qrcode
from PIL import Image
import cv2
import numpy as np

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# Folder to save QR codes
QR_FOLDER = os.path.join('static', 'qrcodes')
if not os.path.exists(QR_FOLDER):
    os.makedirs(QR_FOLDER)

# History storage with IDs
history = []
next_id = 1

def add_history_entry(type_, data, filename=None):
    global next_id
    entry = {'id': next_id, 'type': type_, 'data': data, 'filename': filename}
    history.append(entry)
    next_id += 1
    return entry

@app.route('/', methods=['GET', 'POST'])
def index():
    global history

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'generate':
            url = request.form.get('url')
            if not url:
                flash('Please enter a URL to generate QR code.', 'error')
                return redirect(url_for('index'))

            # Generate QR code
            img = qrcode.make(url)
            filename = f"qr_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            filepath = os.path.join(QR_FOLDER, filename)
            img.save(filepath)

            add_history_entry('Generated', url, filename)
            flash('QR code generated successfully!', 'success')
            return redirect(url_for('index'))

        elif action == 'scan_image':
            file = request.files.get('qr_image')
            if not file or file.filename == '':
                flash('Please upload an image file to scan.', 'error')
                return redirect(url_for('index'))

            file_bytes = np.frombuffer(file.read(), np.uint8)
            img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)

            detector = cv2.QRCodeDetector()
            data, bbox, _ = detector.detectAndDecode(img)

            if data:
                add_history_entry('Scanned Image', data)
                flash(f'QR Code data: {data}', 'success')
            else:
                flash('No QR code detected in the image.', 'error')

            return redirect(url_for('index'))

        elif action == 'delete_history':
            delete_id = request.form.get('delete_id')
            if delete_id:
                delete_id = int(delete_id)
                # Remove entry from history and delete file if exists
                to_remove = None
                for entry in history:
                    if entry['id'] == delete_id:
                        to_remove = entry
                        break
                if to_remove:
                    if to_remove['filename']:
                        filepath = os.path.join(QR_FOLDER, to_remove['filename'])
                        if os.path.exists(filepath):
                            os.remove(filepath)
                    history.remove(to_remove)
                    flash('History entry deleted.', 'success')
                else:
                    flash('History entry not found.', 'error')
            else:
                flash('Invalid delete request.', 'error')
            return redirect(url_for('index'))

    # GET method with optional search query
    search = request.args.get('search', '').strip().lower()
    if search:
        filtered_history = [h for h in history if search in h['data'].lower() or search in h['type'].lower()]
    else:
        filtered_history = history

    return render_template('index.html', history=filtered_history, search=search)

@app.route('/download/<filename>')
def download_qr(filename):
    return send_from_directory(QR_FOLDER, filename, as_attachment=True)

@app.route('/scan_webcam')
def scan_webcam():
    return render_template('webcam.html')

if __name__ == '__main__':
    app.run(debug=True)
