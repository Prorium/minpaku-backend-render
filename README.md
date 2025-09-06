# 民泊シミュレーター バックエンド

LINE Bot統合付きの民泊収益シミュレーターのバックエンドAPI

## 機能

- 民泊シミュレーション結果の保存
- LINE Botからの結果取得
- 日本語表示対応

## API エンドポイント

- `POST /api/simulation/save` - シミュレーション結果保存
- `GET /api/simulation/results/<user_id>` - 結果取得
- `POST /webhook` - LINE Bot Webhook

## デプロイ

Railway.appでのデプロイに対応

## 環境変数

- `PORT` - サーバーポート（自動設定）
- `LINE_CHANNEL_ACCESS_TOKEN` - LINE Bot APIトークン（必要に応じて）

