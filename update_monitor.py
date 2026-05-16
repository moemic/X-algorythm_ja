#!/usr/bin/env python3
"""
X Algorithm リポジトリの日本語化自動更新スクリプト
GitHub Webhook 経由で更新検知、変更をローカル md に反映
"""

import os
import json
import subprocess
import hashlib
from datetime import datetime
from pathlib import Path
import requests
import google.generativeai as genai

# 設定
REPO_URL = "https://github.com/xai-org/x-algorithm.git"
REPO_DIR = "/tmp/x-algorithm-monitor"
OUTPUT_DIR = Path(__file__).parent / "ja"
STATE_FILE = OUTPUT_DIR / ".update_state.json"

def get_repo_hash():
    """現在のリポジトリの最新コミットハッシュを取得"""
    try:
        result = subprocess.run(
            ["git", "ls-remote", "--heads", REPO_URL, "main"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            return result.stdout.split()[0]
    except Exception as e:
        print(f"エラー：リポジトリハッシュ取得失敗 - {e}")
    return None

def load_state():
    """前回の更新状態を読み込む"""
    if STATE_FILE.exists():
        with open(STATE_FILE, 'r') as f:
            return json.load(f)
    return {"last_commit": None, "last_update": None}

def save_state(commit_hash):
    """更新状態を保存"""
    state = {
        "last_commit": commit_hash,
        "last_update": datetime.now().isoformat()
    }
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2, ensure_ascii=False)

def clone_or_update_repo():
    """リポジトリをクローンまたは更新"""
    repo_path = Path(REPO_DIR)
    
    if repo_path.exists():
        subprocess.run(["git", "-C", str(repo_path), "fetch", "origin"], 
                      capture_output=True)
        subprocess.run(["git", "-C", str(repo_path), "reset", "--hard", "origin/main"],
                      capture_output=True)
    else:
        repo_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", REPO_URL, str(repo_path)],
                      capture_output=True)
    
    return repo_path

def read_file_content(file_path):
    """ファイル内容を読み込む"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        print(f"ファイル読み込みエラー {file_path}: {e}")
        return None

def translate_with_gemini(english_text, file_name):
    """Gemini API を使って英文を日本語に翻訳"""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set.")
    genai.configure(api_key=api_key)
    
    system_prompt = """以下のルールに従って、GitHub リポジトリの README を日本語に翻訳してください：

1. 技術用語（アルゴリズム、モデル名、ライブラリ名）はそのまま残す
2. 比喩や気取った表現は避け、万人が一読で分かる表現にする
3. 一文の長さや語尾を揺らして機械的なリズムにしない
4. 抽象的・曖昧な表現を減らし、具体的に書く
5. 図・表は構造を保ったまま日本語化
6. 改行やリスト構造は保持

翻訳対象ファイル：""" + file_name

    model = genai.GenerativeModel(
        model_name="gemini-2.5-pro",
        system_instruction=system_prompt
    )
    
    prompt = f"以下の英文を上記ルールに従って日本語に翻訳してください：\n\n{english_text}"
    response = model.generate_content(prompt)
    
    return response.text

def process_readme(repo_path, file_rel_path, output_path):
    """README ファイルを日本語化して保存"""
    file_path = repo_path / file_rel_path
    
    print(f"処理中：{file_rel_path}")
    
    content = read_file_content(file_path)
    if not content:
        return False
    
    # Gemini で翻訳
    translated = translate_with_gemini(content, str(file_rel_path))
    
    # 出力ディレクトリを作成
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # ファイルに保存
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(translated)
    
    print(f"✓ 保存完了：{output_path}")
    return True

def check_for_updates():
    """更新チェックと処理"""
    print("\n[" + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "] 更新チェック開始")
    
    # 現在のハッシュを取得
    current_hash = get_repo_hash()
    if not current_hash:
        print("エラー：ハッシュ取得失敗")
        return
    
    # 前回の状態を読み込む
    state = load_state()
    last_hash = state.get("last_commit")
    
    if current_hash == last_hash:
        print(f"✓ 更新なし（ハッシュ：{current_hash[:7]}）")
        return
    
    print(f"✓ 更新検知 | 前：{last_hash[:7] if last_hash else 'なし'} → 新：{current_hash[:7]}")
    
    # リポジトリを同期
    repo_path = clone_or_update_repo()
    
    # README を処理
    output_dir = Path(OUTPUT_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    files_to_process = [
        ("README.md", "README.md"),
        ("phoenix/README.md", "phoenix_README.md"),
    ]
    
    for src, dst in files_to_process:
        output_file = output_dir / dst
        try:
            process_readme(repo_path, src, output_file)
        except Exception as e:
            print(f"✗ 処理失敗 {src}：{e}")
    
    # 状態を更新
    save_state(current_hash)
    print(f"\n✓ 更新完了（{len(files_to_process)} ファイル）")

def run_continuous_monitoring(interval_hours=24):
    """定期監視モード（バックグラウンド）"""
    import time
    
    print(f"監視開始：{interval_hours}時間ごとにチェック")
    
    while True:
        try:
            check_for_updates()
        except Exception as e:
            print(f"エラー：{e}")
        
        print(f"→ 次回チェック：{interval_hours}時間後\n")
        time.sleep(interval_hours * 3600)

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--continuous":
        # 継続監視モード
        interval = int(sys.argv[2]) if len(sys.argv) > 2 else 24
        run_continuous_monitoring(interval)
    else:
        # ワンショット実行
        check_for_updates()
