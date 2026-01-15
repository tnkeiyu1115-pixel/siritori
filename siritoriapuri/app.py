import streamlit as st
import sqlite3

# --- 1. データベース接続設定 ---
def get_connection():
    return sqlite3.connect('shiritori_v2.db', check_same_thread=False)

# --- 2. 縛り判定アルゴリズム（最初と最後の両方を厳格にチェック） ---
def check_gyo_rule(word, rule_type):
    if not word or rule_type == "なし": 
        return True
    
    gyo_map = {
        "ア行": "あいうえおぁぃぅぇぉアイウエオァィゥェォ",
        "カ行": "かきくけこがぎぐげごカキクケコガギグゲゴ",
        "サ行": "さしすせそざじずぜぞサシスセソザジズゼゾ",
        "タ行": "たちつてとだぢづでどっタチツテトダヂヅデドッ",
        "ナ行": "なにぬねのナニヌネノ",
        "ハ行": "はひふへほばびぶべぼぱぴぷぺぽハヒフヘホバビブベボパピプペポ",
        "マ行": "まみむめもマミムメモ",
        "ヤ行": "やゆよゃゅょヤユヨャュョ",
        "ラ行": "らりるれろラリルレロ",
        "ワ行": "わをんワヲン"
    }
    
    target = gyo_map.get(rule_type)
    if not target: return True
    
    # 最初の文字
    start_char = word[0]
    
    # 最後の文字（特殊文字対応）
    ignore_chars = "ーぁぃぅぇぉっゃゅょァィゥェォッャュョ"
    end_char = word[-1]
    if end_char in ignore_chars and len(word) > 1:
        end_char = word[-2]

    # 最初も最後も指定の行に含まれているか
    is_start_ok = start_char in target
    is_end_ok = end_char in target
    
    return is_start_ok and is_end_ok

# --- 3. セッション状態の初期化 ---
if 'user_name' not in st.session_state:
    st.session_state.user_name = None
if 'room_id' not in st.session_state:
    st.session_state.room_id = None

# --- 4. メイン画面制御 ---

# 【ログイン画面】
if st.session_state.user_name is None:
    st.title("しりとり掲示板")
    st.subheader("名前を入力してログインしよう")
    with st.form("login_form"):
        name = st.text_input("プレイヤー名を入力")
        submit = st.form_submit_button("ゲーム開始")
        if submit and name:
            st.session_state.user_name = name
            st.rerun()

# 【ロビー画面（部屋選択・作成）】
elif st.session_state.room_id is None:
    st.title("ロビー")
    st.write(f"ログイン中: **{st.session_state.user_name}** さん")
    
    with st.expander("新しい部屋を作って縛りを決める"):
        with st.form("create_room"):
            r_name = st.text_input("部屋の名前")
            # セレクトボックスの選択肢を gyo_map のキーと完全に一致させる
            r_rule = st.selectbox("縛りルールを選択", ["なし", "ア行", "カ行", "サ行", "タ行", "ナ行", "ハ行", "マ行", "ヤ行", "ラ行", "ワ行"])
            create_btn = st.form_submit_button("部屋を作成して入室")
            if create_btn and r_name:
                conn = get_connection()
                cur = conn.cursor()
                cur.execute('INSERT INTO rooms (room_name, creator, rule_type) VALUES (?, ?, ?)', 
                            (r_name, st.session_state.user_name, r_rule))
                st.session_state.room_id = cur.lastrowid
                conn.commit()
                conn.close()
                st.rerun()

    st.divider()
    
    st.subheader("進行中の部屋リスト")
    conn = get_connection()
    rooms = conn.execute('SELECT room_id, room_name, rule_type, creator, is_active FROM rooms').fetchall()
    conn.close()
    
    if not rooms:
        st.write("まだ部屋がありません。")
    
    for rid, rname, rrule, rcreator, is_active in rooms:
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])
            status = "【進行中】" if is_active == 1 else "【終了】"
            col1.write(f"**{status} {rname}** (縛り: {rrule})")
            col1.caption(f"オーナー: {rcreator}")
            
            if is_active == 1:
                if col2.button("入室", key=f"join_{rid}"):
                    st.session_state.room_id = rid
                    st.rerun()
            else:
                col2.write("受付終了")

# 【しりとり対戦画面】
else:
    conn = get_connection()
    room_info = conn.execute('SELECT room_name, rule_type, is_active FROM rooms WHERE room_id = ?', 
                             (st.session_state.room_id,)).fetchone()
    
    st.title(f"💬 {room_info[0]}")
    st.info(f"現在のルール: **{room_info[1]} 縛り**")
    
    if st.sidebar.button("ロビーへ戻る"):
        st.session_state.room_id = None
        st.rerun()

    if room_info[2] == 0:
        st.error("この部屋は「ん」がついたため終了しました。")
    else:
        last_data = conn.execute('SELECT word, last_char FROM messages WHERE room_id = ? ORDER BY id DESC LIMIT 1', 
                                 (st.session_state.room_id,)).fetchone()
        target_char = last_data[1] if last_data else None
        
        with st.form("shiritori_input", clear_on_submit=True):
            if target_char:
                st.warning(f"次は 「**{target_char}**」 から始まる単語！")
            else:
                st.success("あなたが最初の投稿者です！")
                
            new_word = st.text_input("単語を入力")
            submit = st.form_submit_button("送信")
            
            if submit and new_word:
                # 1. 重複チェック（DB内の単語と一致するか）
                already_used = conn.execute('SELECT id FROM messages WHERE room_id = ? AND word = ?', 
                                            (st.session_state.room_id, new_word)).fetchone()

                hira = "あいうえおかがきぎくぐけげこごさざしじすずせぜそぞたちつづてでとどなにぬねのはばぱひびぴふぶぷへべぺほぼぽまみむめもやゆよらりるれろわをんぁぃぅぇぉっゃゅょ"
                kana = "アイウエオカガキギクグケゲコゴサザシジスズセゼソゾタチツヅテデトドナニヌネノハバパヒビピフブプヘベペホボポマミムメモヤユヨラリルレロワヲンァィゥェォッャュョ"
                ignore_chars = "ーぁぃぅぇぉっゃゅょァィゥェォッャュョ"

                # 始まりの文字のチェック準備
                check_target = target_char
                if target_char and target_char in kana:
                    check_target = hira[kana.index(target_char)]
                
                first_char = new_word[0]
                check_first = first_char
                if first_char in kana:
                    check_first = hira[kana.index(first_char)]

                # 次の人に回す文字の決定
                next_char = new_word[-1]
                if next_char in ignore_chars and len(new_word) > 1:
                    next_char = new_word[-2]

                # 判定
                if already_used:
                    st.error(f"「{new_word}」はすでにこの部屋で使われています！")
                elif target_char and check_first != check_target:
                    st.error(f"「{target_char}」から始まっていません！")
                elif not check_gyo_rule(new_word, room_info[1]):
                    st.error(f"この部屋は【{room_info[1]}】の文字で始まり、その行で終わる必要があります。")
                elif new_word.endswith("ん") or new_word.endswith("ン"):
                    conn.execute('UPDATE rooms SET is_active = 0 WHERE room_id = ?', (st.session_state.room_id,))
                    conn.execute('INSERT INTO messages (room_id, user_name, word, last_char) VALUES (?, ?, ?, ?)',
                                 (st.session_state.room_id, st.session_state.user_name, new_word, "終了"))
                    conn.commit()
                    st.rerun()
                else:
                    conn.execute('INSERT INTO messages (room_id, user_name, word, last_char) VALUES (?, ?, ?, ?)',
                                 (st.session_state.room_id, st.session_state.user_name, new_word, next_char))
                    conn.commit()
                    st.rerun()

    st.subheader("しりとり履歴")
    history = conn.execute('SELECT user_name, word FROM messages WHERE room_id = ? ORDER BY id DESC', 
                           (st.session_state.room_id,)).fetchall()
    conn.close()
    
    for user, w in history:
        st.markdown(f"**{w}** （投稿者: {user} さん）")