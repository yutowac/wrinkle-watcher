# Wrinkle Watcher

PC作業中にカメラで表情を見張って、しわが強く出たら通知で教えてくれる常駐アプリです。

## 機能

- Webカメラからリアルタイムで顔を検出
- MediaPipe Face Landmarker の blendshape（表情スコア）を分析
- 眉をひそめる（縦じわ）または眉を上げすぎる（横じわ）状態を検出
- 一定以上のスコアになったら Windows のポップアップ通知でお知らせ
- 通知は3回ごとのサイクルで動作：
  - 1回目、4回目、7回目...: 「しわです」
  - 2回目、5回目、8回目...: 「しわしわです」
  - 3回目、6回目、9回目...: 梅干し画像を検索してブラウザで開く

## 技術スタック

| カテゴリ | 技術・ツール | バージョン | 用途 |
|---------|------------|-----------|------|
| **言語** | Python | 3.x | メインプログラミング言語 |
| **機械学習** | MediaPipe | >=0.10.0 | 顔検出・表情分析（blendshape） |
| **画像処理** | OpenCV | >=4.8.0 | カメラ映像の取得・処理 |
| **通知** | Plyer | >=2.1.0 | Windows デスクトップ通知 |
| **モデル** | MediaPipe Face Landmarker | v2 (with blendshapes) | 顔のランドマーク検出・表情スコア算出 |
| **プラットフォーム** | Windows | 10/11 | 実行環境 |
| **標準ライブラリ** | webbrowser | - | ブラウザで梅干し画像検索を開く |

## セットアップ

### 1. 仮想環境の作成と有効化

#### PowerShell の場合

```powershell
# 仮想環境を作成（.venv という名前で作成）
python -m venv .venv

# 実行ポリシーの設定（初回のみ）
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# 仮想環境を有効化
.\.venv\Scripts\Activate.ps1
```

#### コマンドプロンプト (cmd) の場合

```cmd
# 仮想環境を作成
python -m venv .venv

# 仮想環境を有効化
.venv\Scripts\activate.bat
```

**注意**: PowerShellで実行ポリシーのエラーが出る場合は、以下のコマンドを実行してください：
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 2. ライブラリのインストール

仮想環境を有効化した状態で、以下のコマンドを実行：

```bash
pip install -r requirements.txt
```

### 3. モデルファイルのダウンロード

MediaPipe Face Landmarker の **"with blendshapes"** モデルをダウンロードします。

1. [MediaPipe Face Landmarker の公式ページ](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker) にアクセス
2. `face_landmarker_v2_with_blendshapes.task` をダウンロード
3. このファイルを `wrinkle_watcher.py` と同じフォルダに保存

（ファイル名が違う場合は、`wrinkle_watcher.py` の `MODEL_PATH` を変更してください）

## 使い方

### 起動方法

#### 方法1: スクリプトを使用（推奨）

**PowerShell:**
```powershell
.\.venv\Scripts\Activate.ps1
.\run.ps1
```

**コマンドプロンプト:**
```cmd
.venv\Scripts\activate.bat
run.bat
```

#### 方法2: 直接実行

仮想環境を有効化した状態で：

```bash
python wrinkle_watcher.py
```

#### 方法3: バックグラウンド実行（コンソール非表示）

```cmd
run_silent.bat
```

または：

```bash
pythonw wrinkle_watcher.py
```

### 仮想環境の無効化

終了後、仮想環境を無効化するには：

```bash
deactivate
```

### 終了方法

- `CTRL+C` を押す（コンソールが表示されている場合）
- タスクマネージャーから Python プロセスを終了

## 設定のカスタマイズ

`wrinkle_watcher.py` の設定値を変更することで、動作を調整できます：

- `FROWN_THRESHOLD`: 眉間にしわ判定のしきい値（デフォルト: 0.40）
- `RAISE_THRESHOLD`: 眉を上げすぎた判定のしきい値（デフォルト: 0.40）
- `MIN_INTERVAL_SEC`: 通知の最小間隔（秒）（デフォルト: 60）
- `SMOOTHING_ALPHA`: スコアの平滑化係数（0〜1。大きいほど反応早い）（デフォルト: 0.3）
- `UMEBOSHI_INTERVAL`: 梅干し画像を表示する通知回数の間隔（デフォルト: 3）

## デバッグモード

カメラの映像を表示したい場合は、`wrinkle_watcher.py` の以下の行のコメントを外してください：

```python
cv2.imshow("debug", frame)
if cv2.waitKey(1) & 0xFF == ord("q"):
    break
```

## 注意事項

- Webカメラが必要です
- カメラのインデックスが0以外の場合は、`CAMERA_INDEX` を変更してください
- プライバシーにご注意ください。カメラの映像はローカルで処理され、外部に送信されることはありません

## ライセンス

このプロジェクトは自由に使用・改変できます。

