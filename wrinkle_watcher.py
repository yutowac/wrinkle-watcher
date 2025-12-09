import sys
import time
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import vision
from plyer import notification
import webbrowser  # ★ 梅干し画像用に追加

# ====== 設定値 ======
MODEL_PATH = "face_landmarker_v2_with_blendshapes.task"
CAMERA_INDEX = 0
FROWN_THRESHOLD = 0.40      # 眉間にしわ
RAISE_THRESHOLD = 0.40      # 眉を上げすぎ
MIN_INTERVAL_SEC = 60       # 通知の最小間隔（秒）
SMOOTHING_ALPHA = 0.3

# 梅干し表示のトリガー回数（3回ごと）
UMEBOSHI_INTERVAL = 3       # ★ ここを変えれば「5回ごと」などにできる

# ====== モデルファイルの存在確認 ======
def check_model_file(model_path: str) -> Path:
    """モデルファイルの存在を確認し、絶対パスを返す"""
    # スクリプトのディレクトリを基準にパスを解決
    script_dir = Path(__file__).parent.absolute()
    model_file = script_dir / model_path
    
    if not model_file.exists():
        print("=" * 60)
        print("エラー: モデルファイルが見つかりません")
        print("=" * 60)
        print(f"期待されるパス: {model_file}")
        print()
        print("【解決方法】")
        print("1. 以下のURLからモデルファイルをダウンロードしてください:")
        print("   https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker")
        print()
        print("2. 'with blendshapes' のモデルを選択してください")
        print("   (例: face_landmarker_v2_with_blendshapes.task)")
        print()
        print("3. ダウンロードしたファイルを以下のフォルダに保存してください:")
        print(f"   {script_dir}")
        print()
        print("4. ファイル名が異なる場合は、wrinkle_watcher.py の")
        print("   MODEL_PATH を変更してください")
        print("=" * 60)
        sys.exit(1)
    
    return model_file

# モデルファイルの存在確認
model_file_path = check_model_file(MODEL_PATH)
print(f"モデルファイルを読み込みます: {model_file_path}")

# ====== MediaPipe Face Landmarker 初期化 ======
BaseOptions = mp.tasks.BaseOptions
FaceLandmarker = vision.FaceLandmarker
FaceLandmarkerOptions = vision.FaceLandmarkerOptions
VisionRunningMode = vision.RunningMode

try:
    options = FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model_file_path)),
        running_mode=VisionRunningMode.VIDEO,
        num_faces=1,
        output_face_blendshapes=True,
        min_face_detection_confidence=0.5,
        min_face_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    landmarker = FaceLandmarker.create_from_options(options)
    print("モデルファイルの読み込みに成功しました。")
except (RuntimeError, FileNotFoundError, ValueError) as e:
    print("=" * 60)
    print("エラー: モデルファイルの読み込みに失敗しました")
    print("=" * 60)
    print(f"エラー内容: {e}")
    print()
    print("【確認事項】")
    print("1. モデルファイルが正しい場所にありますか？")
    print(f"   {model_file_path}")
    print("2. ファイルが破損していませんか？")
    print("3. ファイル名が正しいですか？")
    print("=" * 60)
    sys.exit(1)
except Exception as e:
    # その他の予期しないエラー
    print("=" * 60)
    print("予期しないエラーが発生しました")
    print("=" * 60)
    print(f"エラー内容: {e}")
    print(f"エラータイプ: {type(e).__name__}")
    print("=" * 60)
    sys.exit(1)


def blendshape_dict(result: vision.FaceLandmarkerResult) -> dict:
    """blendshape を {名前: スコア} dict で返す"""
    if not result.face_blendshapes:
        return {}
    blends = result.face_blendshapes[0]
    return {b.category_name: b.score for b in blends}


def send_notification(title: str, message: str):
    """デスクトップ通知"""
    notification.notify(
        title=title,
        message=message,
        timeout=5,
        app_name="Wrinkle Watcher",
    )


def open_umeboshi_window():
    """梅干し画像検索のウィンドウを開く"""
    # Google画像検索（好きな検索エンジンに変えてOK）
    url = "https://www.google.com/search?tbm=isch&q=%E6%A2%85%E5%B9%B2%E3%81%97"
    webbrowser.open(url)  # ★ 既定のブラウザで開く


def main():
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print("カメラが開けませんでした")
        return

    # カメラのFPSを取得（デフォルトは30fps）
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30.0  # デフォルト値
    
    last_notify_time = 0.0
    ema_frown = 0.0
    ema_raise = 0.0
    notify_count = 0  # ★ 通知回数カウンタ
    frame_count = 0  # フレームカウンタ（デバッグ用）
    detection_count = 0  # 検出成功回数（デバッグ用）
    
    # タイムスタンプ用の開始時刻
    start_time = time.time()

    print("Wrinkle Watcher 起動中。CTRL+C で終了します。")
    print(f"カメラFPS: {fps:.1f}")

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("フレーム取得に失敗しました。")
                break

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=frame_rgb
            )

            # VIDEOモードでは、タイムスタンプは連続的に増加する必要がある
            # 実際の経過時間ベースのタイムスタンプを使用（ミリ秒）
            elapsed_time = time.time() - start_time
            ts_ms = int(elapsed_time * 1000)
            frame_count += 1

            result = landmarker.detect_for_video(mp_image, ts_ms)

            if result.face_blendshapes:
                detection_count += 1
                scores = blendshape_dict(result)

                # 眉間のしわ（縦じわ）
                frown_score = (
                    scores.get("browDownLeft", 0.0)
                    + scores.get("browDownRight", 0.0)
                ) / 2.0

                # 眉を上に上げている（横じわ）
                raise_score = (
                    scores.get("browInnerUp", 0.0)
                    + scores.get("browOuterUpLeft", 0.0)
                    + scores.get("browOuterUpRight", 0.0)
                ) / 3.0

                # 平滑化
                ema_frown = (1 - SMOOTHING_ALPHA) * ema_frown + SMOOTHING_ALPHA * frown_score
                ema_raise = (1 - SMOOTHING_ALPHA) * ema_raise + SMOOTHING_ALPHA * raise_score

                now = time.time()
                can_notify = (now - last_notify_time) > MIN_INTERVAL_SEC

                if can_notify and (ema_frown > FROWN_THRESHOLD or ema_raise > RAISE_THRESHOLD):
                    # 通知回数に応じてメッセージを変更
                    notify_count += 1
                    print(f"通知回数: {notify_count}")
                    
                    # 通知回数を3で割った余りで判定
                    remainder = notify_count % 3
                    
                    if remainder == 1:
                        # 余りが1（1回目、4回目、7回目...）: 「しわです」
                        title = "しわです"
                        msg = "眉間に力が入っています。リラックスしましょう。"
                        send_notification(title, msg)
                        last_notify_time = now
                    elif remainder == 2:
                        # 余りが2（2回目、5回目、8回目...）: 「しわしわです」
                        title = "しわしわです"
                        msg = "まだ力が入っています。深呼吸してみましょう。"
                        send_notification(title, msg)
                        last_notify_time = now
                    else:  # remainder == 0
                        # 余りが0（3回目、6回目、9回目...）: 梅干し検索のみ
                        print("梅干しタイム！ブラウザを開きます。")
                        open_umeboshi_window()
                        last_notify_time = now
            else:
                # 顔が検出されない場合、EMA値を少し減衰させる（検出が止まった場合の対策）
                ema_frown *= 0.95
                ema_raise *= 0.95

            # デバッグ情報（100フレームごとに表示）
            if frame_count % 100 == 0:
                detection_rate = (detection_count / 100) * 100 if frame_count > 0 else 0
                print(f"フレーム: {frame_count}, 検出率: {detection_rate:.1f}%, "
                      f"EMA(眉間): {ema_frown:.3f}, EMA(眉上げ): {ema_raise:.3f}")
                detection_count = 0  # リセット

            # 完全裏で動かすので表示はしない（デバッグ用）
            # cv2.imshow("debug", frame)
            # if cv2.waitKey(1) & 0xFF == ord("q"):
            #     break

            # フレームレートに合わせて待機（30fpsなら約33ms）
            time.sleep(1.0 / fps)

    except KeyboardInterrupt:
        print("\nユーザーにより停止されました。")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        landmarker.close()
        print("終了しました。")


if __name__ == "__main__":
    main()

