# -*- coding: utf-8 -*-
from flask import Flask, render_template, jsonify, session, request, redirect, url_for
from dotenv import load_dotenv
import os
import pymysql

app = Flask(__name__)

# Flask JSON 한글 깨짐 방지
app.json.ensure_ascii = False

# 세션 관리를 위한 비밀키 (아무 문자열이나 설정 가능)
app.secret_key = 'web_secret_key_1234'

db_host = os.getenv('DB_HOST')
db_user = os.getenv('DB_USER')
db_password = os.getenv('DB_PASSWORD')
db_name = os.getenv('DB_NAME')

def get_db_connection():
    connection = pymysql.connect(
        host=db_host,
        port=3306,
        user=db_user,
        password=db_password,
        db=db_name,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )
    return connection

@app.route('/')
def home():
    current_user = session.get('user')
    return render_template('index.html', user=current_user)

@app.route('/api/test-db')
def test_db():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT VERSION() AS version;")
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        return jsonify({
            "status": "success",
            "message": "MySQL DB 연결 성공!",
            "mysql_version": result['version']
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"DB 연결 실패: {str(e)}"
        }), 500


# 회원가입 API
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    nickname = data.get('nickname')

    if not username or not password or not nickname:
        return jsonify({"status": "error", "message": "모든 항목을 입력해주세요."}), 400

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # 아이디 중복 확인
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            return jsonify({"status": "error", "message": "이미 존재하는 아이디입니다."}), 400

        # 회원 정보 저장
        sql = "INSERT INTO users (username, password, nickname) VALUES (%s, %s, %s)"
        cursor.execute(sql, (username, password, nickname))
        conn.commit()

        return jsonify({"status": "success", "message": "회원가입 성공! 로그인해 주세요."})
    except Exception as e:
        conn.rollback()
        return jsonify({"status": "error", "message": f"오류 발생: {str(e)}"}), 500
    finally:
        cursor.close()
        conn.close()

# 로그인 API
@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # DB에서 유저 검증
        sql = "SELECT id, username, nickname FROM users WHERE username = %s AND password = %s"
        cursor.execute(sql, (username, password))
        user = cursor.fetchone()

        if user:
            # 세션에 로그인 정보 저장
            session['user'] = {
                'id': user['id'],
                'username': user['username'],
                'nickname': user['nickname']
            }
            return jsonify({"status": "success", "message": f"환영합니다, {user['nickname']}님!"})
        else:
            return jsonify({"status": "error", "message": "아이디 또는 비밀번호가 올바르지 않습니다."}), 401
    finally:
        cursor.close()
        conn.close()

# 로그아웃 API
@app.route('/api/logout', methods=['POST'])
def logout():
    session.pop('user', None)
    return jsonify({"status": "success", "message": "로그아웃 되었습니다."})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)