"""
Migration script to add story_source column to conversations table
Run this once to update existing database schema
"""

import sqlite3
import os

# Get database path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'bedtime_stories.db')

def migrate():
    """Add story_source column to conversations table if it doesn't exist"""
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}")
        print("Database will be created automatically on first run.")
        return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Check if column already exists
        cursor.execute("PRAGMA table_info(conversations)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'story_source' in columns:
            print("✅ Column 'story_source' already exists in conversations table")
        else:
            print("Adding 'story_source' column to conversations table...")
            # Add the column with default value
            cursor.execute("""
                ALTER TABLE conversations 
                ADD COLUMN story_source TEXT DEFAULT 'AI'
            """)
            conn.commit()
            print("✅ Successfully added 'story_source' column")
            
            # Update existing rows to have 'AI' as default
            cursor.execute("""
                UPDATE conversations 
                SET story_source = 'AI' 
                WHERE story_source IS NULL
            """)
            conn.commit()
            print("✅ Updated existing conversations with default 'AI' story_source")
        
    except sqlite3.Error as e:
        print(f"❌ Error during migration: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    print("=" * 60)
    print("Database Migration: Adding story_source column")
    print("=" * 60)
    print()
    migrate()
    print()
    print("=" * 60)
    print("Migration complete!")
    print("=" * 60)






