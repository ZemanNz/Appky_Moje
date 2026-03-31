import os
import socket
import threading
import webbrowser
import base64
import io
import signal
import atexit
import shutil
import zipfile
from flask import Flask, render_template_string, request, send_from_directory, send_file
import qrcode

app = Flask(__name__)

# Složka pro uložení přijatých souborů
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Funkce pro smazání souborů
def cleanup_uploads():
    """Smaže všechny soubory ze složky uploads."""
    if os.path.exists(UPLOAD_FOLDER):
        for filename in os.listdir(UPLOAD_FOLDER):
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
            except Exception as e:
                print(f"Nepodařilo se smazat {file_path}: {e}")

# Registrace funkce při ukončení programu (např. přes Ctrl+C)
atexit.register(cleanup_uploads)

# Globální paměť pro sdílený text
shared_text = ""

# HTML šablona s moderním vzhledem (Glassmorphism / Clean UI)
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="cs">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sdílení PC <-> Mobil</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
    <style>
        body {
            font-family: 'Inter', sans-serif;
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            display: flex;
            justify-content: center;
            min-height: 100vh;
            margin: 0;
            padding: 20px;
            color: #333;
            box-sizing: border-box;
        }
        .container {
            width: 100%;
            max-width: 900px;
            display: flex;
            flex-direction: column;
            gap: 20px;
        }
        .header {
            text-align: center;
            margin-bottom: 10px;
        }
        .header h1 {
            color: #2d3748;
            font-weight: 600;
            margin: 0;
            font-size: 28px;
        }
        .grid {
            display: grid;
            grid-template-columns: 1fr;
            gap: 20px;
        }
        @media(min-width: 768px) {
            .grid {
                grid-template-columns: 1fr 1fr;
            }
        }
        .card {
            background-color: rgba(255, 255, 255, 0.95);
            padding: 25px;
            border-radius: 16px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            backdrop-filter: blur(10px);
            display: flex;
            flex-direction: column;
            gap: 15px;
        }
        .card h2 {
            margin-top: 0;
            margin-bottom: 5px;
            color: #4a5568;
            font-size: 20px;
            border-bottom: 2px solid #edf2f7;
            padding-bottom: 10px;
        }
        textarea {
            width: 100%;
            height: 100px;
            padding: 12px;
            border: 2px solid #e2e8f0;
            border-radius: 8px;
            resize: vertical;
            font-family: inherit;
            box-sizing: border-box;
            transition: border-color 0.3s;
        }
        textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        .file-upload {
            position: relative;
            display: inline-block;
            width: 100%;
        }
        input[type="file"] {
            border: 2px dashed #cbd5e0;
            padding: 20px 10px;
            border-radius: 8px;
            width: 100%;
            box-sizing: border-box;
            background-color: #f8fafc;
            cursor: pointer;
            text-align: center;
            transition: all 0.3s;
        }
        input[type="file"]:hover {
            border-color: #667eea;
            background-color: #edf2f7;
        }
        button {
            background: linear-gradient(to right, #667eea, #764ba2);
            color: white;
            border: none;
            padding: 12px 20px;
            border-radius: 8px;
            font-size: 15px;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.2s, box-shadow 0.2s;
            width: 100%;
        }
        button:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
        }
        .btn-copy {
            background: #48bb78;
        }
        .btn-copy:hover {
            box-shadow: 0 4px 12px rgba(72, 187, 120, 0.4);
        }
        .btn-download {
            background: #4299e1;
            text-decoration: none;
            display: inline-block;
            text-align: center;
            padding: 8px 15px;
            border-radius: 6px;
            width: auto;
            color: white;
            font-size: 14px;
        }
        .btn-shutdown {
            background: #f56565;
            max-width: 300px;
            margin: 0 auto;
        }
        .btn-shutdown:hover {
            box-shadow: 0 4px 12px rgba(245, 101, 101, 0.4);
        }
        .message {
            padding: 12px;
            border-radius: 8px;
            text-align: center;
            font-weight: 500;
            background-color: #c6f6d5;
            color: #22543d;
            border: 1px solid #9ae6b4;
            display: {% if message %}block{% else %}none{% endif %};
        }
        .file-list {
            list-style: none;
            padding: 0;
            margin: 0;
            display: flex;
            flex-direction: column;
            gap: 10px;
            max-height: 250px;
            overflow-y: auto;
        }
        .file-list li {
            background: #f8fafc;
            padding: 10px 15px;
            border-radius: 8px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border: 1px solid #e2e8f0;
        }
        .file-list li span {
            word-break: break-all;
            margin-right: 15px;
            font-size: 14px;
        }
        .qr-section {
            text-align: center;
        }
        .qr-section img {
            border: 4px solid white;
            border-radius: 12px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            max-width: 250px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 Sdílení PC &harr; Mobil</h1>
        </div>

        <div class="message">{{ message }}</div>

        <div class="grid">
            <!-- Sekce pro ODESLÁNÍ (Upload) -->
            <div class="card">
                <h2>📤 Odeslat na server</h2>
                <form action="/" method="post" enctype="multipart/form-data" style="display: flex; flex-direction: column; gap: 15px;">
                    <div>
                        <label for="text" style="font-weight: 500; font-size: 14px; color: #718096; margin-bottom: 5px; display: block;">Vložit text</label>
                        <textarea name="text" id="text" placeholder="Sem vlož text schránky...">{{ shared_text }}</textarea>
                    </div>
                    
                    <div>
                        <label style="font-weight: 500; font-size: 14px; color: #718096; margin-bottom: 5px; display: block;">Nahrát soubor(y)</label>
                        <div class="file-upload">
                            <input type="file" name="files" id="fileInput" multiple title="Klikni pro výběr souborů/fotek">
                        </div>
                    </div>

                    <div>
                        <label style="font-weight: 500; font-size: 14px; color: #718096; margin-bottom: 5px; display: block;">Nebo nahrát celou složku (PC prohlížeče)</label>
                        <div class="file-upload">
                            <input type="file" name="files" id="folderInput" webkitdirectory directory multiple title="Klikni pro výběr složky">
                        </div>
                    </div>
                    
                    <button type="submit">Nahrát a uložit</button>
                </form>
            </div>

            <!-- Sekce pro PŘIJETÍ (Download) -->
            <div class="card">
                <h2>📥 Přijmout ze serveru</h2>
                <div style="display: flex; flex-direction: column; gap: 15px;">
                    <div>
                        <label for="sharedText" style="font-weight: 500; font-size: 14px; color: #718096; margin-bottom: 5px; display: block;">Aktuální text na serveru</label>
                        <textarea readonly id="sharedText">{{ shared_text }}</textarea>
                        <button type="button" class="btn-copy" onclick="copyText()" style="margin-top: 10px;">📋 Kopírovat text</button>
                    </div>

                    <div>
                        <label style="font-weight: 500; font-size: 14px; color: #718096; margin-bottom: 5px; display: block;">Uložené soubory</label>
                        {% if files %}
                        <a href="/download_all" class="btn-download" style="display: block; margin-bottom: 10px; background: #ed8936; text-align: center; padding: 10px; font-weight: bold;">📦 Stáhnout úplně vše (ZIP)</a>
                        <ul class="file-list">
                            {% for f in files %}
                            <li>
                                <span>{{ f }}</span>
                                <a href="/download/{{ f }}" class="btn-download" download>Stáhnout</a>
                            </li>
                            {% endfor %}
                        </ul>
                        {% else %}
                        <p style="color: #a0aec0; font-size: 14px; margin: 0;">Zatím nebyly nahrány žádné soubory.</p>
                        {% endif %}
                    </div>
                </div>
            </div>
        </div>

        <!-- QR Kód a vypnutí serveru se zobrazí jen na lokálním PC -->
        {% if qr_b64 %}
        <div class="card qr-section">
            <h2>📱 Připojit Mobil</h2>
            <p style="color: #718096; font-size: 14px;">Zkontroluj, že jsi na stejné Wi-Fi. Naskenuj tento QR kód fotoaparátem v mobilu.</p>
            <img src="data:image/png;base64,{{ qr_b64 }}" alt="QR Kód">
            <p style="font-size: 18px; font-weight: 600; color: #2d3748;">{{ url }}</p>

            <form action="/shutdown" method="post" style="margin-top: 20px;">
                <button type="submit" class="btn-shutdown">🛑 Vypnout server</button>
            </form>
        </div>
        {% endif %}

    </div>

    <script>
        function copyText() {
            var copyText = document.getElementById("sharedText");
            copyText.select();
            document.execCommand("copy");
            
            // Dočasná změna textu tlačítka pro efekt
            var btn = document.querySelector('.btn-copy');
            var originalText = btn.innerHTML;
            btn.innerHTML = '✅ Zkopírováno!';
            setTimeout(function() {
                btn.innerHTML = originalText;
            }, 2000);
        }
    </script>
</body>
</html>
"""

def get_local_ip():
    """Zjistí lokální IP adresu počítače v síti."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

def generate_qr_b64(url):
    """Vygeneruje QR kód a vrátí ho jako base64 pro vložení do HTML."""
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode("utf-8")

@app.route('/', methods=['GET', 'POST'])
def index():
    global shared_text
    message = ''
    
    if request.method == 'POST':
        # Zpracování nově přijatého textu
        text = request.form.get('text', '').strip()
        if text:
            shared_text = text
            message = "Aktualizováno! 🎉"
            
        # Zpracování přijatých souborů a složek
        uploaded_files = request.files.getlist('files')
        saved_count = 0
        
        for file in uploaded_files:
            if file and file.filename != '':
                # Zachovat strukturu složek (z webkitdirectory)
                safe_name = os.path.normpath(file.filename).lstrip('/')
                if '..' in safe_name or safe_name.startswith('/'):
                    safe_name = os.path.basename(file.filename)
                
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], safe_name)
                # Vytvořit podsložky, pokud existují
                os.makedirs(os.path.dirname(filepath), exist_ok=True)
                
                file.save(filepath)
                saved_count += 1
                
        if saved_count > 0:
            message = f"Úspěšně nahráno: {saved_count} souborů! 🎉"

    # Seznam nahraných souborů (rekurzivně přes podadresáře)
    files = []
    for root, _, filenames in os.walk(app.config['UPLOAD_FOLDER']):
        for f in filenames:
            full_path = os.path.join(root, f)
            rel_path = os.path.relpath(full_path, app.config['UPLOAD_FOLDER'])
            files.append(rel_path)
            
    # Seřadit od nejnovějších
    files.sort(key=lambda x: os.path.getmtime(os.path.join(app.config['UPLOAD_FOLDER'], x)), reverse=True)

    # Detekce, zda jsme na PC (localhost)
    is_localhost = request.remote_addr in ['127.0.0.1', '::1', get_local_ip()]
    
    qr_b64 = None
    
    # Adresa je dostupná přes request.host, což obsahuje zjištěnou IP i přiřazený volný port
    local_url = f"http://{get_local_ip()}:{request.host.split(':')[-1]}" if ':' in request.host else request.host_url.rstrip('/')
    
    # QR kód se tvoří jen pokud jsme na lokálním PC
    if is_localhost:
        # Přenastavení local_url čistě pro mobil
        qr_b64 = generate_qr_b64(local_url)
        
    return render_template_string(
        HTML_TEMPLATE, 
        message=message, 
        shared_text=shared_text,
        files=files,
        qr_b64=qr_b64,
        url=local_url
    )

@app.route('/download/<path:filename>')
def download_file(filename):
    """Endpoint pro stáhnutí souboru na zařízení."""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)

@app.route('/download_all')
def download_all():
    """Zabalí celou složku uploads do jednoho ZIP souboru a pošle ho ke stažení."""
    memory_file = io.BytesIO()
    with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, _, filenames in os.walk(app.config['UPLOAD_FOLDER']):
            for filename in filenames:
                file_path = os.path.join(root, filename)
                # Chceme v ZIPu zachovat strukturu, takže přidáme cestu relativně k uploads
                arcname = os.path.relpath(file_path, app.config['UPLOAD_FOLDER'])
                zf.write(file_path, arcname)
    
    memory_file.seek(0)
    return send_file(
        memory_file, 
        mimetype='application/zip',
        as_attachment=True,
        download_name='sdilene_soubory.zip'
    )

@app.route('/shutdown', methods=['POST'])
def shutdown():
    """Vypne server vyvoláním SIGINT (Ctrl+C)."""
    print("\n🧹 Mažu dočasné nahrané soubory před vypnutím...")
    cleanup_uploads()
    os.kill(os.getpid(), signal.SIGINT)
    return """
    <html>
        <body style="font-family: sans-serif; text-align: center; margin-top: 50px;">
            <h2>Server byl úspěšně vypnut. ✅</h2>
            <p>Můžeš tuto záložku bezpečně zavřít.</p>
            <script>setTimeout(function() { window.close(); }, 3000);</script>
        </body>
    </html>
    """

def open_browser(port):
    """Po chvíli automaticky otevře domovskou stránku serveru na PC."""
    import time
    time.sleep(1)
    webbrowser.open(f'http://127.0.0.1:{port}')

def find_free_port(start_port=5000, max_port=5100):
    for port in range(start_port, max_port):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(('127.0.0.1', port)) != 0:
                return port
    return 5000

if __name__ == '__main__':
    # Pro jistotu vyčistíme staré soubory při startu, kdyby minule server spadl nestandardně
    cleanup_uploads()

    # Najdeme reálně volný port
    port = find_free_port()

    # Otevřít prohlížeč na PC v novém vlákně
    threading.Thread(target=open_browser, args=(port,), daemon=True).start()
    
    # Skryjeme zbytečné logy Werkzeug, necháme to čisté
    import logging
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.ERROR)
    
    print("\n" + "*"*50)
    print(f"🚀 Spouštím aplikaci a otevírám prohlížeč na portu {port}...")
    print("*"*50 + "\n")
    
    # Spustit server (všechna rozhraní, aby mobil mohl přistoupit)
    app.run(host='0.0.0.0', port=port)
