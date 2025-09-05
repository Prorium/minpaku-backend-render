from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import json
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)

# データベース初期化
def init_db():
    conn = sqlite3.connect('minpaku.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS simulations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            data TEXT,
            result TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

@app.route('/')
def home():
    # アプリ起動時にデータベースを初期化
    init_db()
    return jsonify({"message": "民泊シミュレーター API", "status": "running"})

@app.route('/init')
def initialize():
    init_db()
    return jsonify({"message": "データベース初期化完了", "status": "success"})

@app.route('/webhook', methods=['POST'])
def webhook():
    try:
        data = request.get_json()
        
        if not data or 'events' not in data:
            return jsonify({"status": "no events"}), 200
        
        for event in data['events']:
            if event['type'] == 'message' and event['message']['type'] == 'text':
                user_message = event['message']['text'].strip()
                reply_token = event['replyToken']
                
                if user_message == '結果':
                    # 最新のシミュレーション結果を取得
                    conn = sqlite3.connect('minpaku.db')
                    cursor = conn.cursor()
                    cursor.execute('''
                        SELECT data, result FROM simulations 
                        ORDER BY created_at DESC LIMIT 1
                    ''')
                    row = cursor.fetchone()
                    conn.close()
                    
                    if row:
                        data_json = json.loads(row[0])
                        result_json = json.loads(row[1])
                        
                        # 結果メッセージを作成
                        message = f"""🏠 民泊シミュレーション結果

📍 地域: {get_region_name(data_json.get('region', ''))}
🏢 運営形態: {'転貸' if data_json.get('operationType') == 'rental' else '購入'}
🏠 物件タイプ: {data_json.get('propertyType', '')}
📐 面積: {data_json.get('area', data_json.get('customArea', ''))}㎡
👥 収容人数: {data_json.get('capacity', '')}名

💰 収益予測:
・月間売上: {result_json.get('monthlyRevenue', 0):,}円
・月間支出: {result_json.get('monthlyExpenses', 0):,}円
・月間利益: {result_json.get('monthlyProfit', 0):,}円
・年間利益: {result_json.get('annualProfit', 0):,}円

📊 投資指標:
・総投資額: {result_json.get('totalInvestment', 0):,}円
・ROI: {result_json.get('roi', 0):.1f}%
・回収期間: {result_json.get('recoveryPeriod', 0):.1f}年

詳細な分析や追加のシミュレーションをご希望の場合は、お気軽にお声かけください！"""
                        
                        send_line_message(reply_token, message)
                    else:
                        send_line_message(reply_token, "シミュレーション結果が見つかりません。まずはWebサイトでシミュレーションを実行してください。\n\n🌐 https://prorium.github.io/arikon-minpaku/")
                
                elif user_message == 'ヘルプ':
                    help_message = """📱 民泊シミュレーター LINE Bot

使い方:
・「結果」→ 最新のシミュレーション結果を表示
・「ヘルプ」→ この使い方を表示

🌐 シミュレーション実行:
https://prorium.github.io/arikon-minpaku/

ご質問やサポートが必要でしたら、お気軽にメッセージをお送りください！"""
                    send_line_message(reply_token, help_message)
                
                else:
                    welcome_message = """🏠 有村昆の民泊塾へようこそ！

このLINE Botでは、民泊シミュレーションの結果を確認できます。

📱 利用方法:
1. まずWebサイトでシミュレーションを実行
   🌐 https://prorium.github.io/arikon-minpaku/

2. LINEで「結果」と送信して結果を確認

💡 コマンド:
・「結果」→ シミュレーション結果を表示
・「ヘルプ」→ 使い方を表示

お気軽にご利用ください！"""
                    send_line_message(reply_token, welcome_message)
        
        return jsonify({"status": "success"}), 200
    
    except Exception as e:
        print(f"Webhook error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

def send_line_message(reply_token, message):
    import requests
    
    LINE_CHANNEL_ACCESS_TOKEN = os.environ.get('LINE_CHANNEL_ACCESS_TOKEN', 'YOUR_CHANNEL_ACCESS_TOKEN')
    
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {LINE_CHANNEL_ACCESS_TOKEN}'
    }
    
    data = {
        'replyToken': reply_token,
        'messages': [
            {
                'type': 'text',
                'text': message
            }
        ]
    }
    
    try:
        response = requests.post(
            'https://api.line.me/v2/bot/message/reply',
            headers=headers,
            data=json.dumps(data)
        )
        print(f"LINE API response: {response.status_code}")
    except Exception as e:
        print(f"LINE message send error: {e}")

def get_region_name(region_code):
    regions = {
        'tokyo': '東京都',
        'osaka': '大阪府',
        'kyoto': '京都府',
        'kanagawa': '神奈川県',
        'aichi': '愛知県',
        'fukuoka': '福岡県'
    }
    return regions.get(region_code, region_code)

@app.route('/api/simulation/save', methods=['POST'])
def save_simulation():
    try:
        data = request.get_json()
        user_id = data.get('userId', 'anonymous')
        simulation_data = data.get('data', {})
        simulation_result = data.get('result', {})
        
        conn = sqlite3.connect('minpaku.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO simulations (user_id, data, result)
            VALUES (?, ?, ?)
        ''', (user_id, json.dumps(simulation_data), json.dumps(simulation_result)))
        conn.commit()
        conn.close()
        
        return jsonify({"status": "success", "message": "シミュレーション結果を保存しました"})
    
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/simulation/get/<user_id>')
def get_simulation(user_id):
    try:
        conn = sqlite3.connect('minpaku.db')
        cursor = conn.cursor()
        
        if user_id == 'anonymous':
            cursor.execute('''
                SELECT data, result, created_at FROM simulations 
                ORDER BY created_at DESC LIMIT 1
            ''')
        else:
            cursor.execute('''
                SELECT data, result, created_at FROM simulations 
                WHERE user_id = ? ORDER BY created_at DESC LIMIT 1
            ''', (user_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return jsonify({
                "status": "success",
                "data": json.loads(row[0]),
                "result": json.loads(row[1]),
                "created_at": row[2]
            })
        else:
            return jsonify({"status": "not_found", "message": "シミュレーション結果が見つかりません"})
    
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)

