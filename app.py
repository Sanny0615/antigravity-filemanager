from flask import Flask, render_template, request, send_from_directory, redirect, url_for
import os
from werkzeug.utils import secure_filename, safe_join
import time

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Dangerous file extensions that should be blocked
DANGEROUS_EXTENSIONS = {'exe', 'sh', 'bat', 'js', 'vbs', 'com', 'cmd'}

# Create upload folders if they don't exist
CATEGORIES = ['documents', 'images', 'videos', 'audio', 'others']
for category in CATEGORIES:
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], category), exist_ok=True)

def get_file_category(filename):
    extension = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    
    if extension in ['txt', 'pdf', 'doc', 'docx']:
        return 'documents'
    elif extension in ['jpg', 'jpeg', 'png', 'gif', 'svg', 'webp']:
        return 'images'
    elif extension in ['mp4', 'avi', 'mov', 'webm']:
        return 'videos'
    elif extension in ['mp3', 'wav', 'ogg']:
        return 'audio'
    else:
        return 'others'

def format_size(size):
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"

@app.route('/')
def index():
    sort_by = request.args.get('sort', 'name') # name, date, size
    files = {}
    
    for category in CATEGORIES:
        category_path = os.path.join(app.config['UPLOAD_FOLDER'], category)
        category_files = []
        
        for filename in os.listdir(category_path):
            file_path = os.path.join(category_path, filename)
            stat = os.stat(file_path)
            category_files.append({
                'name': filename,
                'size_bytes': stat.st_size,
                'size_str': format_size(stat.st_size),
                'date': stat.st_mtime
            })
            
        # Sorting logic
        if sort_by == 'size':
            category_files.sort(key=lambda x: x['size_bytes'], reverse=True)
        elif sort_by == 'date':
            category_files.sort(key=lambda x: x['date'], reverse=True)
        else: # Default: name
            category_files.sort(key=lambda x: x['name'].lower())
            
        files[category] = category_files

    return render_template('index.html', files=files, categories=CATEGORIES, current_sort=sort_by)

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return redirect(url_for('index'))
    
    file = request.files['file']
    if file.filename == '':
        return redirect(url_for('index'))
    
    if file:
        filename = secure_filename(file.filename)
        extension = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
        
        # Security: Reject dangerous file extensions
        if extension in DANGEROUS_EXTENSIONS:
            return "File type not allowed for security reasons", 400
            
        category = get_file_category(filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], category, filename))
    
    return "Success", 200 # Returning success instead of redirect for XMLHttpRequest handling

@app.route('/download/<category>/<filename>')
def download_file(category, filename):
    return send_from_directory(os.path.join(app.config['UPLOAD_FOLDER'], category), filename)

@app.route('/delete/<category>/<filename>')
def delete_file(category, filename):
    # Security: Use safe_join to prevent path traversal
    base_dir = os.path.abspath(app.config['UPLOAD_FOLDER'])
    category_dir = os.path.join(base_dir, category)
    
    file_path = safe_join(category_dir, filename)
    
    # Path traversal protection: Ensure the resolved path is within the designated upload directory
    if file_path and os.path.abspath(file_path).startswith(base_dir) and os.path.exists(file_path):
        os.remove(file_path)
        
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)