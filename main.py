import os
import sqlite3
import json
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# データベース初期化
def init_db():
    conn = sqlite3.connect('minpaku.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS simulations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            result_data TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()
    print("データベース初期化完了")

# アプリ起動時にデータベースを初期化
init_db()

@app.route('/', methods=['GET'])
def home():
    return jsonify({"message": "民泊シミュレーター API", "status": "running"})

@app.route('/api/simulation/save', methods=['POST'])
def save_simulation():
    try:
        data = request.get_json()
        user_id = data.get('userId', 'anonymous')
        simulation_data = data.get('simulationData', {})
        
        # データベースに保存
        conn = sqlite3.connect('minpaku.db')
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO simulations (user_id, result_data) VALUES (?, ?)',
            (user_id, json.dumps(simulation_data, ensure_ascii=False))
        )
        conn.commit()
        conn.close()
        
        print(f"シミュレーション結果を保存: ユーザーID={user_id}")
        return jsonify({"status": "success", "message": "シミュレーション結果を保存しました"})
    
    except Exception as e:
        print(f"保存エラー: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/simulation/results/<user_id>', methods=['GET'])
def get_simulation_results(user_id):
    try:
        conn = sqlite3.connect('minpaku.db')
        cursor = conn.cursor()
        cursor.execute(
            'SELECT result_data, created_at FROM simulations WHERE user_id = ? ORDER BY created_at DESC LIMIT 1',
            (user_id,)
        )
        result = cursor.fetchone()
        conn.close()
        
        if result:
            result_data = json.loads(result[0])
            return jsonify({
                "status": "success",
                "data": result_data,
                "created_at": result[1]
            })
        else:
            return jsonify({
                "status": "not_found",
                "message": "シミュレーション結果が見つかりません"
            }), 404
    
    except Exception as e:
        print(f"取得エラー: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/webhook', methods=['POST'])
def line_webhook():
    try:
        body = request.get_json()
        events = body.get('events', [])
        
        for event in events:
            if event['type'] == 'message' and event['message']['type'] == 'text':
                user_id = event['source']['userId']
                message_text = event['message']['text']
                
                if message_text == '結果':
                    # データベースから最新のシミュレーション結果を取得
                    conn = sqlite3.connect('minpaku.db')
                    cursor = conn.cursor()
                    cursor.execute(
                        'SELECT result_data FROM simulations WHERE user_id = ? ORDER BY created_at DESC LIMIT 1',
                        (user_id,)
                    )
                    result = cursor.fetchone()
                    conn.close()
                    
                    if result:
                        data = json.loads(result[0])
                        
                        # 地域の日本語表示
                        region_map = {
                            'tokyo': '東京都',
                            'osaka': '大阪府',
                            'kyoto': '京都府',
                            'fukuoka': '福岡県'
                        }
                        region = region_map.get(data.get('region', ''), data.get('region', '不明'))
                        
                        # 運用方式の日本語表示
                        operation_map = {
                            'purchase': '購入',
                            'rental': '転貸（サブリース）'
                        }
                        operation = operation_map.get(data.get('operationType', ''), data.get('operationType', '不明'))
                        
                        # 面積の表示（N/A対策）
                        area = data.get('area', '不明')
                        if area == 'N/A' or area is None:
                            area = '35'  # デフォルト値
                        
                        response_text = f"""📊 民泊シミュレーション結果

🏠 物件情報:
地域: {region}
運用方式: {operation}
物件タイプ: {data.get('propertyType', '不明')}
面積: {area}㎡
収容人数: {data.get('capacity', '不明')}名

💰 収益予測:
月間売上: ¥{data.get('monthlyRevenue', 0):,}
月間経費: ¥{data.get('monthlyExpenses', 0):,}
月間利益: ¥{data.get('monthlyProfit', 0):,}
年間利益: ¥{data.get('annualProfit', 0):,}

📈 投資指標:
初期投資: ¥{data.get('initialInvestment', 0):,}
投資回収期間: {data.get('paybackPeriod', '不明')}年
ROI: {data.get('roi', 0):.1f}%"""
                        
                        print(f"LINE応答送信: ユーザーID={user_id}")
                        print(f"応答内容: {response_text}")
                    else:
                        response_text = "シミュレーション結果が見つかりません。まずはWebサイトでシミュレーションを実行してください。"
                        print(f"結果なし: ユーザーID={user_id}")
        
        return jsonify({"status": "success"})
    
    except Exception as e:
        print(f"Webhook エラー: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)

