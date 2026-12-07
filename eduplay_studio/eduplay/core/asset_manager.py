"""
Asset Manager - Manages game assets and resources
"""

import os
import sys
import sqlite3
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

from eduplay.core.path_resolver import PathResolver

DB_PATH = str(PathResolver.resolve_asset_db_path())

class AssetManager:
    """Manages game assets and resources"""
    
    def __init__(self, db_path: str = None):
        """Initialize asset manager"""
        if db_path is None:
            self.db_path = DB_PATH
        else:
            self.db_path = db_path
        
        # Ensure the directory for the database exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.init_database()
    
    def init_database(self):
        """Initialize the assets database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create assets table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                path TEXT NOT NULL UNIQUE,
                type TEXT NOT NULL,
                category TEXT,
                tags TEXT,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                modified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create categories table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create tags table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Insert default categories
        default_categories = [
            ("fish", "Fish sprites for fishing games"),
            ("background", "Background images and textures"),
            ("ui", "User interface elements"),
            ("sound", "Sound effects and music"),
            ("effects", "Visual effects and particles")
        ]
        
        cursor.executemany('''
            INSERT OR IGNORE INTO categories (name, description) VALUES (?, ?)
        ''', default_categories)
        
        # Insert default tags
        default_tags = [
            "fish", "blue", "green", "orange", "red", "pink",
            "skeleton", "outline", "platformer", "kenney"
        ]
        
        cursor.executemany('''
            INSERT OR IGNORE INTO tags (name) VALUES (?)
        ''', [(tag,) for tag in default_tags])
        
        conn.commit()
        conn.close()
    
    def scan_bundled_assets(self):
        """Scan and register bundled assets"""
        assets_bundle_dir = Path(__file__).parent.parent.parent / "assets_bundle"
        
        if not assets_bundle_dir.exists():
            return
        
        # Scan Kenney platformer kit
        kenney_dir = assets_bundle_dir / "kenney_platformer-kit"
        if kenney_dir.exists():
            self._scan_kenney_assets(kenney_dir)
        
        # Scan sound assets
        sound_dir = assets_bundle_dir / "sound"
        if sound_dir.exists():
            self._scan_sound_assets(sound_dir)
    
    def _scan_kenney_assets(self, kenney_dir: Path):
        """Scan Kenney platformer kit assets"""
        categories = {
            "fish": ["fish"],
            "background": ["background", "terrain"],
            "effects": ["bubble", "hud"]
        }
        
        for png_dir in kenney_dir.glob("PNG/*"):
            if png_dir.is_dir():
                for file_path in png_dir.glob("*.png"):
                    relative_path = file_path.relative_to(Path(__file__).parent.parent)
                    
                    # Determine category and tags
                    category = "other"
                    tags = []
                    
                    filename = file_path.stem.lower()
                    
                    # Determine category
                    for cat, keywords in categories.items():
                        if any(keyword in filename for keyword in keywords):
                            category = cat
                            break
                    
                    # Extract tags from filename
                    if "fish" in filename:
                        tags.append("fish")
                        if "blue" in filename:
                            tags.append("blue")
                        elif "green" in filename:
                            tags.append("green")
                        elif "orange" in filename:
                            tags.append("orange")
                        elif "red" in filename:
                            tags.append("red")
                        elif "pink" in filename:
                            tags.append("pink")
                        
                        if "skeleton" in filename:
                            tags.append("skeleton")
                        if "outline" in filename:
                            tags.append("outline")
                    
                    # Add asset to database
                    self.add_asset(
                        name=file_path.stem,
                        path=str(relative_path),
                        type="image",
                        category=category,
                        tags=tags,
                        metadata={
                            "width": 64,  # Default size, can be updated
                            "height": 64,
                            "format": "PNG",
                            "source": "kenney_platformer-kit"
                        }
                    )
    
    def _scan_sound_assets(self, sound_dir: Path):
        """Scan sound assets"""
        sound_files = list(sound_dir.glob("*.mp3")) + list(sound_dir.glob("*.wav"))
        
        for file_path in sound_files:
            relative_path = file_path.relative_to(Path(__file__).parent.parent)
            
            # Determine category based on filename
            filename = file_path.stem.lower()
            category = "sound"
            tags = ["sound"]
            
            if "background" in filename or "music" in filename:
                category = "music"
                tags.append("background")
            elif "correct" in filename:
                category = "effect"
                tags.extend(["correct", "positive"])
            elif "wrong" in filename:
                category = "effect"
                tags.extend(["wrong", "negative"])
            elif "click" in filename:
                category = "effect"
                tags.append("click")
            
            self.add_asset(
                name=file_path.stem,
                path=str(relative_path),
                type="audio",
                category=category,
                tags=tags,
                metadata={
                    "format": file_path.suffix[1:].upper(),
                    "duration": 1.0,  # Default duration
                    "source": "bundled"
                }
            )
    
    def add_asset(self, name: str, path: str, type: str, 
                  category: str = None, tags: List[str] = None, 
                  metadata: Dict = None) -> bool:
        """Add a new asset to the database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Check if asset already exists
            cursor.execute('SELECT id FROM assets WHERE path = ?', (path,))
            if cursor.fetchone():
                # Update existing asset
                cursor.execute('''
                    UPDATE assets 
                    SET name = ?, type = ?, category = ?, tags = ?, metadata = ?, modified_at = ?
                    WHERE path = ?
                ''', (name, type, category, json.dumps(tags or []), 
                      json.dumps(metadata or {}), datetime.now(), path))
            else:
                # Insert new asset
                cursor.execute('''
                    INSERT INTO assets (name, path, type, category, tags, metadata)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (name, path, type, category, json.dumps(tags or []), 
                      json.dumps(metadata or {})))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            return False


    def search_assets(self, query: str) -> List[Dict]:
        """Search assets by name or tags"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Search in name and tags
            cursor.execute('''
                SELECT id, name, path, type, category, tags, metadata, created_at, modified_at
                FROM assets 
                WHERE name LIKE ? OR tags LIKE ? OR category LIKE ?
                ORDER BY name
            ''', (f"%{query}%", f"%{query}%", f"%{query}%"))
            
            rows = cursor.fetchall()
            conn.close()
            
            assets = []
            for row in rows:
                assets.append({
                    "id": row[0],
                    "name": row[1],
                    "path": row[2],
                    "type": row[3],
                    "category": row[4],
                    "tags": json.loads(row[5]) if row[5] else [],
                    "metadata": json.loads(row[6]) if row[6] else {},
                    "created_at": row[7],
                    "modified_at": row[8]
                })
            
            return assets
            
        except Exception as e:
            return []


"""
Nguyen-Thanh-Tan ¬_¬
"""