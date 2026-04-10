from db import db
import datetime


# 📁 File Table
class File(db.Model):
    __tablename__ = 'files'

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(100), nullable=False)

    # 🔗 Relationship (one file → many versions)
    versions = db.relationship('Version', backref='file', lazy=True)


# 📦 Version Table
class Version(db.Model):
    __tablename__ = 'versions'

    id = db.Column(db.Integer, primary_key=True)

    # 🔗 Foreign Key
    file_id = db.Column(db.Integer, db.ForeignKey('files.id'), nullable=False)

    version_number = db.Column(db.Integer, nullable=False)
    file_path = db.Column(db.String(200), nullable=False)

    timestamp = db.Column(
        db.DateTime,
        default=datetime.datetime.utcnow
    )

    hash = db.Column(db.String(64), nullable=False)