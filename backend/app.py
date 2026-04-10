from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import hashlib
import os

from db import db

app = Flask(__name__)
CORS(app)

# 🔗 MySQL
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:root@localhost/backup_system'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

import models


# 📁 Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORAGE_FOLDER = os.path.abspath(os.path.join(BASE_DIR, "..", "storage"))

if not os.path.exists(STORAGE_FOLDER):
    os.makedirs(STORAGE_FOLDER)


# ✅ Home
@app.route('/')
def home():
    return "Smart Backup System Running 🚀"


# ✅ Upload
@app.route('/upload', methods=['POST'])
def upload_file():
    file = request.files.get('file')

    if not file or file.filename == "":
        return jsonify({"error": "No file uploaded"}), 400

    filename = file.filename

    # 🔐 Generate hash
    file_data = file.read()
    file_hash = hashlib.sha256(file_data).hexdigest()
    file.seek(0)

    # ❌ Duplicate check
    existing = models.Version.query.filter_by(hash=file_hash).first()
    if existing:
        return jsonify({
            "message": "Duplicate file detected!",
            "file_id": existing.file_id
        })

    # 🔍 Check file
    existing_file = models.File.query.filter_by(filename=filename).first()

    if not existing_file:
        new_file = models.File(filename=filename)
        db.session.add(new_file)
        db.session.commit()
        file_id = new_file.id
        version = 1
    else:
        file_id = existing_file.id

        last_version = models.Version.query.filter_by(file_id=file_id)\
            .order_by(models.Version.version_number.desc()).first()

        version = (last_version.version_number + 1) if last_version else 1

    # 📁 Save file
    file_path = os.path.join(STORAGE_FOLDER, f"{filename}_v{version}")
    file.save(file_path)

    # 💾 Save DB
    new_version = models.Version(
        file_id=file_id,
        version_number=version,
        file_path=file_path,
        hash=file_hash
    )

    db.session.add(new_version)
    db.session.commit()

    return jsonify({
        "message": f"File uploaded as version {version}",
        "file_id": file_id
    })


# ✅ History (single file)
@app.route('/history/<int:file_id>', methods=['GET'])
def file_history(file_id):
    versions = models.Version.query.filter_by(file_id=file_id)\
        .order_by(models.Version.version_number).all()

    if not versions:
        return jsonify({"error": "No versions found"}), 404

    file_obj = models.File.query.get(file_id)
    filename = file_obj.filename if file_obj else "Unknown"

    history = []

    for v in versions:
        history.append({
            "filename": filename,
            "version": v.version_number,
            "timestamp": str(v.timestamp)
        })

    return jsonify(history)


# 🆕 ✅ ALL FILES HISTORY (NEW FEATURE)
@app.route('/all-files', methods=['GET'])
def all_files():
    files = models.File.query.all()

    result = []

    for f in files:
        versions = models.Version.query.filter_by(file_id=f.id)\
            .order_by(models.Version.version_number).all()

        file_data = {
            "file_id": f.id,
            "filename": f.filename,
            "versions": []
        }

        for v in versions:
            file_data["versions"].append({
                "version": v.version_number,
                "timestamp": str(v.timestamp)
            })

        result.append(file_data)

    return jsonify(result)


# ✅ Download (Restore)
@app.route('/restore/<int:file_id>/<int:version>', methods=['GET'])
def restore_file(file_id, version):
    v = models.Version.query.filter_by(
        file_id=file_id,
        version_number=version
    ).first()

    if not v:
        return jsonify({"error": "Version not found"}), 404

    if not os.path.exists(v.file_path):
        return jsonify({"error": "File not found on server"}), 404

    return send_file(
        v.file_path,
        as_attachment=True,
        download_name=os.path.basename(v.file_path)
    )


# 🚀 ✅ DELETE VERSION
@app.route('/delete/<int:file_id>/<int:version>', methods=['DELETE'])
def delete_version(file_id, version):
    v = models.Version.query.filter_by(
        file_id=file_id,
        version_number=version
    ).first()

    if not v:
        return jsonify({"error": "Version not found"}), 404

    # 🗑 Delete file
    try:
        if os.path.exists(v.file_path):
            os.remove(v.file_path)
    except Exception as e:
        return jsonify({"error": f"File delete failed: {str(e)}"}), 500

    # 🗑 Delete DB entry
    db.session.delete(v)
    db.session.commit()

    return jsonify({
        "message": f"Version {version} deleted successfully"
    })


# 🚀 Run
if __name__ == '__main__':
    app.run(debug=True)