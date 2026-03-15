import sqlite3

conn = sqlite3.connect('essays.db')
cursor = conn.cursor()

try:
    # Check if column exists
    cursor.execute("PRAGMA table_info(rubrics)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if 'grading_mode' not in columns:
        print("Adding grading_mode column...")
        cursor.execute("ALTER TABLE rubrics ADD COLUMN grading_mode VARCHAR DEFAULT 'ai'")
        conn.commit()
        print("Column added successfully!")
    else:
        print("Column already exists")
        
except Exception as e:
    print(f"Error: {e}")
finally:
    conn.close()
