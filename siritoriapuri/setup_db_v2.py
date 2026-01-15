import sqlite3

def create_db():
    # データベースファイルを作成・接続
    conn = sqlite3.connect('shiritori_v2.db')
    cursor = conn.cursor()
    
    # roomsテーブルを作成
    # is_active: 1なら募集中、0なら「ん」がついて終了した部屋
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rooms (
            room_id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_name TEXT,
            creator TEXT,
            rule_type TEXT,
            is_active INTEGER DEFAULT 1
        )
    ''')

    # messagesテーブルを作成
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER,
            user_name TEXT,
            word TEXT,
            last_char TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    print("成功：shiritori_v2.db を作成しました。")

if __name__ == "__main__":
    create_db()