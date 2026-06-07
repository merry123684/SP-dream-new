#!/usr/bin/env python3
# ============================================================
# SPCLAW 创想天地 · Flask + SQLite
# ============================================================

import os
import time
import sqlite3
from flask import Flask, request, jsonify, render_template, send_from_directory
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 最大 100MB
app.secret_key = os.environ.get('SECRET_KEY', 'spclaw-dev-key')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, 'uploads')
DB_PATH = os.path.join(BASE_DIR, 'data.db')

# 环境变量覆盖（生产部署时设置）
ADMIN_USERNAME = os.environ.get('ADMIN_USER', 'admin')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASS', 'admin888')
SERVER_PORT = int(os.environ.get('PORT', '3000'))

for d in ['uploads/games', 'uploads/flash', 'uploads/videos', 'uploads/screenshots', 'uploads/score_ss']:
    os.makedirs(os.path.join(BASE_DIR, d), exist_ok=True)


def get_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    db = get_db()
    db.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            class_name TEXT DEFAULT '',
            is_admin INTEGER DEFAULT 0,
            created_at INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS teachers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            avatar TEXT DEFAULT '👨‍🏫',
            parent_id INTEGER DEFAULT NULL,
            sort_order INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            author TEXT DEFAULT '',
            teacher_id INTEGER DEFAULT 0,
            item_type TEXT DEFAULT 'game',
            file_path TEXT DEFAULT '',
            description TEXT DEFAULT '',
            emoji TEXT DEFAULT '🎮',
            color TEXT DEFAULT '#ff6b6b',
            screenshot TEXT DEFAULT '',
            stars INTEGER DEFAULT 4,
            plays INTEGER DEFAULT 0,
            tag TEXT DEFAULT 'new',
            track_score INTEGER DEFAULT 1,
            created_at INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            score INTEGER DEFAULT 0,
            updated_at INTEGER DEFAULT 0,
            UNIQUE(user_id, item_id)
        );
        CREATE TABLE IF NOT EXISTS score_screenshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            file_path TEXT NOT NULL,
            created_at INTEGER DEFAULT 0
        );
    ''')
    admin = db.execute('SELECT id FROM users WHERE username=?', (ADMIN_USERNAME,)).fetchone()
    if not admin:
        db.execute('INSERT INTO users (username, password, class_name, is_admin, created_at) VALUES (?,?,?,?,?)',
                   (ADMIN_USERNAME, ADMIN_PASSWORD, '管理员', 1, int(time.time())))
    teacher = db.execute('SELECT id FROM teachers LIMIT 1').fetchone()
    if not teacher:
        db.execute('INSERT INTO teachers (name, description, avatar) VALUES (?,?,?)',
                   ('默认老师', '平台作品', '👨‍🏫'))
    db.commit()
    db.close()


def migrate_db():
    """为旧数据库补建 score_screenshots 表 和 teachers.parent_id"""
    db = get_db()
    try:
        db.execute('SELECT 1 FROM score_screenshots LIMIT 1')
    except:
        db.execute('''
            CREATE TABLE IF NOT EXISTS score_screenshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                item_id INTEGER NOT NULL,
                file_path TEXT NOT NULL,
                created_at INTEGER DEFAULT 0
            )
        ''')
        db.commit()
    try:
        db.execute('SELECT parent_id FROM teachers LIMIT 1')
    except:
        db.execute('ALTER TABLE teachers ADD COLUMN parent_id INTEGER DEFAULT NULL')
        db.commit()
    try:
        db.execute('SELECT sort_order FROM teachers LIMIT 1')
    except:
        db.execute('ALTER TABLE teachers ADD COLUMN sort_order INTEGER DEFAULT 0')
        db.commit()
    # 设置排序：Mr.Liu在前，MissLi在后
    mrliu = db.execute('SELECT id FROM teachers WHERE name=?', ('Mr.Liu',)).fetchone()
    missli = db.execute('SELECT id FROM teachers WHERE name=?', ('MissLi',)).fetchone()
    if mrliu:
        db.execute('UPDATE teachers SET sort_order=1 WHERE id=?', (mrliu['id'],))
    if missli:
        db.execute('UPDATE teachers SET sort_order=2 WHERE id=?', (missli['id'],))
        db.commit()
    # 为MissLi补充二级分类
    missli = db.execute('SELECT id FROM teachers WHERE name=?', ('MissLi',)).fetchone()
    if missli:
        puzzles = db.execute('SELECT id FROM teachers WHERE name=? AND parent_id=?', ('益智类', missli['id'])).fetchone()
        if not puzzles:
            db.execute('INSERT INTO teachers (name, description, avatar, parent_id) VALUES (?,?,?,?)',
                       ('益智类', 'MissLi · 益智类', '🧩', missli['id']))
        relax = db.execute('SELECT id FROM teachers WHERE name=? AND parent_id=?', ('解压类', missli['id'])).fetchone()
        if not relax:
            db.execute('INSERT INTO teachers (name, description, avatar, parent_id) VALUES (?,?,?,?)',
                       ('解压类', 'MissLi · 解压类', '😌', missli['id']))
        db.commit()
    db.close()


init_db()
migrate_db()
os.makedirs(os.path.join(BASE_DIR, 'uploads', 'score_ss'), exist_ok=True)


@app.route('/favicon.ico')
def favicon():
    return '', 204


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_DIR, filename)


# ====== 用户 ======
@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')
    if not username or not password:
        return jsonify({'ok': False, 'msg': '请填写完整'})
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE username=? AND password=?', (username, password)).fetchone()
    db.close()
    if not user:
        return jsonify({'ok': False, 'msg': '用户名或密码错误'})
    return jsonify({'ok': True, 'user': {
        'id': user['id'], 'username': user['username'],
        'className': user['class_name'], 'isAdmin': bool(user['is_admin'])
    }})


@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.json or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')
    className = data.get('className', '').strip()
    if not username or not password:
        return jsonify({'ok': False, 'msg': '请填写用户名和密码'})
    db = get_db()
    exist = db.execute('SELECT id FROM users WHERE username=?', (username,)).fetchone()
    if exist:
        db.close()
        return jsonify({'ok': False, 'msg': '用户名已存在'})
    db.execute('INSERT INTO users (username, password, class_name, created_at) VALUES (?,?,?,?)',
               (username, password, className, int(time.time())))
    db.commit()
    user = db.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone()
    db.close()
    return jsonify({'ok': True, 'user': {
        'id': user['id'], 'username': user['username'],
        'className': user['class_name'], 'isAdmin': bool(user['is_admin'])
    }})


@app.route('/api/users', methods=['GET'])
def api_users():
    db = get_db()
    users = db.execute('SELECT id, username, class_name, is_admin FROM users ORDER BY id').fetchall()
    db.close()
    return jsonify({'ok': True, 'users': [dict(u) for u in users]})


@app.route('/api/users/<int:uid>', methods=['DELETE'])
def api_delete_user(uid):
    db = get_db()
    db.execute('DELETE FROM users WHERE id=?', (uid,))
    db.execute('DELETE FROM scores WHERE user_id=?', (uid,))
    db.execute('DELETE FROM score_screenshots WHERE user_id=?', (uid,))
    db.commit()
    db.close()
    return jsonify({'ok': True})


@app.route('/api/reset-password', methods=['POST'])
def api_reset_password():
    data = request.json or {}
    user_id = data.get('userId', 0)
    new_pass = data.get('newPassword', '')
    if not user_id or not new_pass:
        return jsonify({'ok': False, 'msg': '请填写完整'})
    db = get_db()
    db.execute('UPDATE users SET password=? WHERE id=?', (new_pass, user_id))
    db.commit()
    db.close()
    return jsonify({'ok': True})


# ====== 老师(分类) ======
@app.route('/api/teachers', methods=['GET'])
def api_teachers():
    db = get_db()
    teachers = db.execute('SELECT * FROM teachers WHERE parent_id IS NULL ORDER BY sort_order, id').fetchall()
    result = []
    for t in teachers:
        d = dict(t)
        children = db.execute('SELECT * FROM teachers WHERE parent_id=? ORDER BY id', (t['id'],)).fetchall()
        if children:
            d['children'] = [dict(c) for c in children]
        else:
            d['children'] = []
        result.append(d)
    db.close()
    return jsonify({'ok': True, 'teachers': result})


@app.route('/api/teachers', methods=['POST'])
def api_add_teacher():
    data = request.json or {}
    name = data.get('name', '').strip()
    desc = data.get('description', '')
    if not name:
        return jsonify({'ok': False, 'msg': '请填名称'})
    db = get_db()
    db.execute('INSERT INTO teachers (name, description, avatar) VALUES (?,?,?)', (name, desc, '👨‍🏫'))
    db.commit()
    db.close()
    return jsonify({'ok': True})


@app.route('/api/teachers/<int:tid>', methods=['DELETE'])
def api_delete_teacher(tid):
    db = get_db()
    db.execute('DELETE FROM teachers WHERE id=?', (tid,))
    db.commit()
    db.close()
    return jsonify({'ok': True})


# ====== 作品 ======
@app.route('/api/items', methods=['GET'])
def api_items():
    db = get_db()
    teacher_id = request.args.get('teacher_id', '')
    if teacher_id:
        placeholders = [teacher_id]
        children = db.execute('SELECT id FROM teachers WHERE parent_id=?', (teacher_id,)).fetchall()
        for c in children:
            placeholders.append(str(c['id']))
        query = 'SELECT * FROM items WHERE teacher_id IN (' + ','.join('?' for _ in placeholders) + ') ORDER BY created_at DESC'
        items = db.execute(query, placeholders).fetchall()
    else:
        items = db.execute('SELECT * FROM items ORDER BY created_at DESC').fetchall()
    db.close()
    return jsonify({'ok': True, 'items': [dict(i) for i in items]})


@app.route('/api/items/add', methods=['POST'])
def api_add_item():
    name = request.form.get('name', '').strip()
    author = request.form.get('author', '').strip()
    teacher_id = request.form.get('teacher_id', '0')
    item_type = request.form.get('item_type', 'game')
    description = request.form.get('description', '')
    emoji = request.form.get('emoji', '🎮')
    color = request.form.get('color', '#ff6b6b')
    tag = request.form.get('tag', 'new')

    if not name:
        return jsonify({'ok': False, 'msg': '请填名称'})
    if not author:
        return jsonify({'ok': False, 'msg': '请填制作者'})

    file_path = ''
    if 'file' in request.files:
        f = request.files['file']
        if f.filename:
            filename = secure_filename(f.filename)
            if not filename:
                filename = 'file_' + str(int(time.time()))
            if item_type == 'game':
                sub = 'games'
            elif item_type == 'flash':
                sub = 'flash'
            else:
                sub = 'videos'
            save_path = os.path.join(UPLOAD_DIR, sub, filename)
            f.save(save_path)
            file_path = 'uploads/' + sub + '/' + filename

    if not file_path:
        return jsonify({'ok': False, 'msg': '请选择文件'})

    screenshot = ''
    if 'screenshot' in request.files:
        ss = request.files['screenshot']
        if ss.filename:
            ss_name = 'ss_' + str(int(time.time())) + '_' + secure_filename(ss.filename)
            if not ss_name or ss_name == 'ss_' + str(int(time.time())) + '_':
                ss_name = 'ss_' + str(int(time.time())) + '.jpg'
            ss_path = os.path.join(UPLOAD_DIR, 'screenshots', ss_name)
            ss.save(ss_path)
            screenshot = 'uploads/screenshots/' + ss_name

    track_score = 1 if item_type == 'game' else 0

    db = get_db()
    db.execute('''INSERT INTO items (name, author, teacher_id, item_type, file_path, description,
                  emoji, color, screenshot, track_score, tag, created_at)
                  VALUES (?,?,?,?,?,?,?,?,?,?,?,?)''',
               (name, author, int(teacher_id or 0), item_type, file_path, description,
                emoji, color, screenshot, track_score, tag, int(time.time())))
    db.commit()
    db.close()
    return jsonify({'ok': True})


@app.route('/api/items/<int:iid>/edit', methods=['POST'])
def api_edit_item(iid):
    name = request.form.get('name', '').strip()
    author = request.form.get('author', '').strip()
    teacher_id = request.form.get('teacher_id', '0')
    item_type = request.form.get('item_type', 'game')
    description = request.form.get('description', '')
    emoji = request.form.get('emoji', '🎮')
    color = request.form.get('color', '#ff6b6b')
    tag = request.form.get('tag', 'new')

    db = get_db()

    if 'file' in request.files:
        f = request.files['file']
        if f.filename:
            filename = secure_filename(f.filename)
            if not filename:
                filename = 'file_' + str(int(time.time()))
            if item_type == 'game':
                sub = 'games'
            elif item_type == 'flash':
                sub = 'flash'
            else:
                sub = 'videos'
            save_path = os.path.join(UPLOAD_DIR, sub, filename)
            f.save(save_path)
            file_path = 'uploads/' + sub + '/' + filename
            db.execute('UPDATE items SET file_path=? WHERE id=?', (file_path, iid))

    if 'screenshot' in request.files:
        ss = request.files['screenshot']
        if ss.filename:
            ss_name = 'ss_' + str(int(time.time())) + '_' + secure_filename(ss.filename)
            if not ss_name or ss_name == 'ss_' + str(int(time.time())) + '_':
                ss_name = 'ss_' + str(int(time.time())) + '.jpg'
            ss_path = os.path.join(UPLOAD_DIR, 'screenshots', ss_name)
            ss.save(ss_path)
            screenshot = 'uploads/screenshots/' + ss_name
            db.execute('UPDATE items SET screenshot=? WHERE id=?', (screenshot, iid))

    track_score = 1 if item_type == 'game' else 0

    db.execute('''UPDATE items SET name=?, author=?, teacher_id=?, item_type=?,
                  description=?, emoji=?, color=?, track_score=?, tag=? WHERE id=?''',
               (name, author, int(teacher_id or 0), item_type, description,
                emoji, color, track_score, tag, iid))
    db.commit()
    db.close()
    return jsonify({'ok': True})


@app.route('/api/items/<int:iid>', methods=['DELETE'])
def api_delete_item(iid):
    db = get_db()
    db.execute('DELETE FROM items WHERE id=?', (iid,))
    db.execute('DELETE FROM scores WHERE item_id=?', (iid,))
    db.commit()
    db.close()
    return jsonify({'ok': True})


# ====== 成绩 ======
@app.route('/api/score', methods=['POST'])
def api_submit_score():
    data = request.json or {}
    user_id = data.get('userId', 0)
    item_id = data.get('itemId', 0)
    score = data.get('score', 0)
    if not user_id or not item_id:
        return jsonify({'ok': False})
    db = get_db()
    item = db.execute('SELECT track_score FROM items WHERE id=?', (item_id,)).fetchone()
    if not item or not item['track_score']:
        db.close()
        return jsonify({'ok': False})
    existing = db.execute('SELECT score FROM scores WHERE user_id=? AND item_id=?', (user_id, item_id)).fetchone()
    if existing:
        if score > existing['score']:
            db.execute('UPDATE scores SET score=?, updated_at=? WHERE user_id=? AND item_id=?',
                       (score, int(time.time()), user_id, item_id))
    else:
        db.execute('INSERT INTO scores (user_id, item_id, score, updated_at) VALUES (?,?,?,?)',
                   (user_id, item_id, score, int(time.time())))
    db.commit()
    db.close()
    return jsonify({'ok': True})


@app.route('/api/scores/<int:user_id>', methods=['GET'])
def api_user_scores(user_id):
    db = get_db()
    scores = db.execute('''SELECT s.item_id, s.score, i.name, i.emoji
                          FROM scores s JOIN items i ON s.item_id=i.id
                          WHERE s.user_id=?''', (user_id,)).fetchall()
    db.close()
    return jsonify({'ok': True, 'scores': [dict(s) for s in scores]})


# ====== 手动提交分数 + 截图 ======
@app.route('/api/score/manual', methods=['POST'])
def api_manual_score():
    user_id = request.form.get('userId', '').strip()
    item_id = request.form.get('itemId', '').strip()
    score_str = request.form.get('score', '').strip()
    if not user_id or not item_id or not score_str:
        return jsonify({'ok': False, 'msg': '缺少参数'})
    try:
        user_id = int(user_id)
        item_id = int(item_id)
        score = int(score_str)
    except:
        return jsonify({'ok': False, 'msg': '参数格式错误'})
    db = get_db()
    item = db.execute('SELECT track_score FROM items WHERE id=?', (item_id,)).fetchone()
    if not item:
        db.close()
        return jsonify({'ok': False, 'msg': '作品不存在'})
    existing = db.execute('SELECT score FROM scores WHERE user_id=? AND item_id=?', (user_id, item_id)).fetchone()
    if existing:
        if score > existing['score']:
            db.execute('UPDATE scores SET score=?, updated_at=? WHERE user_id=? AND item_id=?',
                       (score, int(time.time()), user_id, item_id))
    else:
        db.execute('INSERT INTO scores (user_id, item_id, score, updated_at) VALUES (?,?,?,?)',
                   (user_id, item_id, score, int(time.time())))
    if 'screenshot' in request.files:
        ss = request.files['screenshot']
        if ss.filename:
            ss_name = 'ss_' + str(int(time.time())) + '_' + secure_filename(ss.filename)
            if not ss_name or ss_name == 'ss_' + str(int(time.time())) + '_':
                ss_name = 'ss_' + str(int(time.time())) + '.jpg'
            ss_path = os.path.join(UPLOAD_DIR, 'score_ss', ss_name)
            ss.save(ss_path)
            ss_rel = 'uploads/score_ss/' + ss_name
            old_ss = db.execute('SELECT file_path FROM score_screenshots WHERE user_id=? AND item_id=?', (user_id, item_id)).fetchone()
            if old_ss:
                old_path = os.path.join(BASE_DIR, old_ss['file_path'])
                if os.path.isfile(old_path):
                    try:
                        os.unlink(old_path)
                    except:
                        pass
                db.execute('DELETE FROM score_screenshots WHERE user_id=? AND item_id=?', (user_id, item_id))
            db.execute('INSERT INTO score_screenshots (user_id,item_id,file_path,created_at) VALUES (?,?,?,?)', (user_id, item_id, ss_rel, int(time.time())))
    db.commit()
    db.close()
    return jsonify({'ok': True, 'msg': '成绩已提交！'})


@app.route('/api/score/upload-ss', methods=['POST'])
def api_upload_ss():
    user_id = request.form.get('userId', '').strip()
    item_id = request.form.get('itemId', '').strip()
    if not user_id or not item_id:
        return jsonify({'ok': False, 'msg': '缺少参数'})
    try:
        user_id = int(user_id)
        item_id = int(item_id)
    except:
        return jsonify({'ok': False, 'msg': '参数格式错误'})
    if 'screenshot' not in request.files:
        return jsonify({'ok': False, 'msg': '请选择截图'})
    ss = request.files['screenshot']
    if not ss.filename:
        return jsonify({'ok': False, 'msg': '请选择截图'})
    ss_name = 'ss_' + str(int(time.time())) + '_' + secure_filename(ss.filename)
    if not ss_name or ss_name == 'ss_' + str(int(time.time())) + '_':
        ss_name = 'ss_' + str(int(time.time())) + '.jpg'
    ss_path = os.path.join(UPLOAD_DIR, 'score_ss', ss_name)
    ss.save(ss_path)
    ss_rel = 'uploads/score_ss/' + ss_name
    db = get_db()
    old_ss = db.execute('SELECT file_path FROM score_screenshots WHERE user_id=? AND item_id=?', (user_id, item_id)).fetchone()
    if old_ss:
        old_path = os.path.join(BASE_DIR, old_ss['file_path'])
        if os.path.isfile(old_path):
            try:
                os.unlink(old_path)
            except:
                pass
        db.execute('DELETE FROM score_screenshots WHERE user_id=? AND item_id=?', (user_id, item_id))
    db.execute('INSERT INTO score_screenshots (user_id,item_id,file_path,created_at) VALUES (?,?,?,?)', (user_id, item_id, ss_rel, int(time.time())))
    db.commit()
    db.close()
    return jsonify({'ok': True, 'msg': '截图已上传！', 'url': '/' + ss_rel})


@app.route('/api/screenshots/<int:item_id>', methods=['GET'])
def api_item_screenshots(item_id):
    db = get_db()
    rows = db.execute('SELECT user_id, file_path FROM score_screenshots WHERE item_id=?', (item_id,)).fetchall()
    db.close()
    ss_map = {}
    for r in rows:
        ss_map[r['user_id']] = r['file_path']
    return jsonify({'ok': True, 'screenshots': ss_map})


@app.route('/api/leaderboard/<int:item_id>', methods=['GET'])
def api_leaderboard(item_id):
    db = get_db()
    rows = db.execute('''SELECT s.user_id, u.username, u.class_name, s.score
                        FROM scores s JOIN users u ON s.user_id=u.id
                        WHERE s.item_id=? ORDER BY s.score DESC LIMIT 100''', (item_id,)).fetchall()
    ss_rows = db.execute('SELECT user_id, file_path FROM score_screenshots WHERE item_id=?', (item_id,)).fetchall()
    db.close()
    ss_map = {}
    for r in ss_rows:
        ss_map[r['user_id']] = r['file_path']
    result = []
    for r in rows:
        d = dict(r)
        d['hasScreenshot'] = r['user_id'] in ss_map
        d['screenshot'] = ss_map.get(r['user_id'], '')
        result.append(d)
    return jsonify({'ok': True, 'rows': result})


@app.route('/api/leaderboard/total', methods=['GET'])
def api_leaderboard_total():
    db = get_db()
    rows = db.execute('''SELECT u.username, u.class_name, COALESCE(SUM(s.score),0) as total
                        FROM users u LEFT JOIN scores s ON u.id=s.user_id
                        WHERE u.is_admin=0
                        GROUP BY u.id HAVING total>0
                        ORDER BY total DESC LIMIT 20''').fetchall()
    db.close()
    return jsonify({'ok': True, 'rows': [dict(r) for r in rows]})


# ====== 统计 ======
@app.route('/api/stats', methods=['GET'])
def api_stats():
    db = get_db()
    user_count = db.execute('SELECT COUNT(*) as c FROM users WHERE is_admin=0').fetchone()['c']
    total_plays = db.execute('SELECT COALESCE(SUM(plays),0) as c FROM items').fetchone()['c']
    db.close()
    return jsonify({'ok': True, 'users': user_count, 'plays': total_plays})


@app.route('/api/play/<int:item_id>', methods=['POST'])
def api_add_play(item_id):
    db = get_db()
    db.execute('UPDATE items SET plays=plays+1 WHERE id=?', (item_id,))
    db.commit()
    db.close()
    return jsonify({'ok': True})


# ====== 启动 ======
if __name__ == '__main__':
    print('')
    print('=' * 50)
    print('  SPCLAW 创想天地 已启动！')
    print('=' * 50)
    print('')
    print('  本机访问: http://localhost:' + str(SERVER_PORT))
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        print('  局域网: http://' + ip + ':' + str(SERVER_PORT))
    except:
        pass
    print('')
    print('  管理员: ' + ADMIN_USERNAME + ' / ' + ADMIN_PASSWORD)
    print('  按 Ctrl+C 停止')
    print('=' * 50)
    app.run(host='0.0.0.0', port=SERVER_PORT, debug=False)
