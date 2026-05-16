# X Algorithm 日本語化リポジトリ 運用ガイド

## 概要

このディレクトリは xai-org/x-algorithm を日本語化し、自動更新機能を備えたローカル参考書です。

```
x-algorithm-ja/
├── README.md              # メインドキュメント（日本語化）
├── phoenix_README.md      # Phoenix 詳細ドキュメント（日本語化）
├── update_monitor.py      # 自動更新スクリプト
├── .update_state.json     # 更新状態ファイル（自動生成）
└── このファイル
```

---

## セットアップ

### 1. 環境準備

```bash
# Claude Code のセットアップ（初回のみ）
# → https://github.com/anthropics/claude-code

# 必要な Python パッケージ
pip install anthropic requests gitpython
```

### 2. API キーの設定

```bash
# .env または環境変数で ANTHROPIC_API_KEY を設定
export ANTHROPIC_API_KEY="sk-ant-..."
```

### 3. スクリプトの実行権限付与

```bash
chmod +x update_monitor.py
```

---

## 使い方

### ワンショット更新（手動実行）

```bash
python update_monitor.py
```

**実行内容：**
- GitHub リポジトリの最新コミットを確認
- 前回から変更があれば検知
- 変更されたファイルを Claude API で日本語化
- ローカル md ファイルを更新

**出力例：**
```
[2026-05-16 10:30:45] 更新チェック開始
✓ 更新検知 | 前：abc1234 → 新：def5678
処理中：README.md
処理中：phoenix/README.md
✓ 保存完了：/home/user/x-algorithm-ja/README.md
✓ 保存完了：/home/user/x-algorithm-ja/phoenix_README.md

✓ 更新完了（2 ファイル）
```

### 定期監視モード（バックグラウンド）

```bash
# 24 時間ごとに自動チェック
python update_monitor.py --continuous 24
```

**cron で自動実行（推奨）：**

```bash
# crontab -e で追加
0 9 * * * cd ~/x-algorithm-ja && python update_monitor.py >> update.log 2>&1
```

これにより、毎日 9:00 に自動チェックされます。

---

## 状態管理

### `.update_state.json`

スクリプトが前回の更新情報を保存する自動ファイル。

```json
{
  "last_commit": "abc123def456...",
  "last_update": "2026-05-16T10:30:45.123456"
}
```

**リセットしたい場合（強制再生成）：**

```bash
rm .update_state.json
python update_monitor.py
```

---

## 日本語化の品質基準

スクリプトが以下のルールで翻訳しています：

1. **技術用語**：algorithm、transformer、embedding など英語のまま
2. **わかりやすさ**：一読で理解できる日本語表現
3. **リズム**：一文の長さや語尾を揺らして自然にする
4. **具体性**：抽象的・曖昧な表現を避ける
5. **構造保持**：図、表、コードブロックは形式を保つ

---

## トラブルシューティング

### 「API キーが見つからない」エラー

```bash
# API キーを確認
echo $ANTHROPIC_API_KEY

# 未設定の場合
export ANTHROPIC_API_KEY="sk-ant-..."
```

### 「Git コマンドが見つからない」

```bash
# Git をインストール
# macOS
brew install git

# Ubuntu/Debian
sudo apt install git

# Windows (PowerShell)
winget install Git.Git
```

### 「Python パッケージが見つからない」

```bash
pip install --upgrade anthropic requests
```

### ネットワークタイムアウト

リポジトリが大きい場合、初回クローンに時間がかかることがあります。タイムアウト設定を増やす場合、スクリプトの `timeout=10` を変更：

```python
# update_monitor.py 内を編集
timeout=30  # 秒数を増やす
```

---

## ログの確認

### 定期実行のログを確認

```bash
# tail でログを監視
tail -f update.log

# 最新の更新を確認
tail -20 update.log
```

### エラーが出た場合

```bash
# スクリプトを verbose モードで実行
python -u update_monitor.py 2>&1 | tee debug.log
```

---

## フォルダ構成の拡張

現在のスクリプトは以下をカバーしています：

```
対応ファイル：
├── README.md (メインドキュメント)
└── phoenix/README.md (Phoenix 詳細)
```

他のドキュメントも日本語化したい場合、`update_monitor.py` の `files_to_process` リストに追加：

```python
files_to_process = [
    ("README.md", "README.md"),
    ("phoenix/README.md", "phoenix_README.md"),
    # 追加例
    ("home-mixer/README.md", "home-mixer_README.md"),
    ("thunder/README.md", "thunder_README.md"),
]
```

---

## 本番環境での運用

### オプション 1：GitHub Actions（推奨）

`.github/workflows/auto-update.yml` を作成：

```yaml
name: X Algorithm 日本語化 自動更新

on:
  schedule:
    - cron: '0 9 * * *'  # 毎日 9:00 UTC
  workflow_dispatch:     # 手動実行も可

jobs:
  update:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - run: pip install anthropic requests gitpython
      - run: python update_monitor.py
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
      - uses: actions/upload-artifact@v3
        if: always()
        with:
          name: update-logs
          path: update.log
```

### オプション 2：クラウド定期実行

- **AWS Lambda**：Eventbridge でトリガー
- **Google Cloud Scheduler**：Cloud Run 関数で実行
- **Heroku Scheduler**：無料で時間ごと実行

---

## カスタマイズ例

### 翻訳スタイルを変更

`update_monitor.py` の `system_prompt` を編集：

```python
system_prompt = """
フレンドリーな日本語カジュアル体で翻訳してください：

1. 「です・ます」を避け、「〜になります」「〜します」の形で統一
2. 文末に「w」や「笑」は使わない
3. 技術用語の日本語訳を統一...
"""
```

### 更新通知を追加

Slack や Email で更新を通知：

```python
def notify_update(file_list):
    """Slack に通知"""
    import requests
    webhook_url = os.getenv("SLACK_WEBHOOK")
    
    message = {
        "text": f"✓ X Algorithm が更新されました\n{', '.join(file_list)}"
    }
    requests.post(webhook_url, json=message)

# check_for_updates() 内で実行
if files_updated:
    notify_update(files_updated)
```

---

## FAQ

**Q：日本語化に何時間かかる？**
A：ファイルサイズにもよりますが、README.md と phoenix/README.md なら 2〜3 分です。

**Q：翻訳の精度は？**
A：Claude Opus 4 を使用しているため、技術文の翻訳精度は高いです。必要に応じて手動修正も可能です。

**Q：オリジナルリポジトリと同期を外したい？**
A：`.update_state.json` を削除すれば自動更新は停止します。

**Q：ローカル修正の内容を保持したい？**
A：スクリプトが完全に上書きするため、別ファイルで管理してください。例：`README_custom.md`

---

## サポート

問題が発生した場合：

1. ログファイルを確認（`update.log`）
2. API キーが有効か確認
3. Git リポジトリに接続可能か確認（`git clone https://github.com/xai-org/x-algorithm.git` で試す）
4. スクリプトの `timeout` を増やしてリトライ

---

最終更新：2026-05-16
