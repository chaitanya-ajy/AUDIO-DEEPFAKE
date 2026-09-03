-- Reference schema — SQLAlchemy creates these automatically via db.create_all()
-- when the Flask app starts. Use this file if you'd rather set the schema up
-- by hand, or for reference when inspecting the database.

CREATE DATABASE IF NOT EXISTS audio_detect_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE audio_detect_db;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(180) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS detections (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NULL,
  file_name VARCHAR(255) NOT NULL,
  upload_path VARCHAR(512) NOT NULL,
  duration_seconds FLOAT NULL,
  prediction VARCHAR(30) NOT NULL,
  confidence FLOAT NOT NULL,
  prob_real FLOAT NOT NULL,
  prob_fake FLOAT NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);
