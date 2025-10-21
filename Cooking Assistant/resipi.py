# smart_cook_prototype_v2.py

import sys
import re
import pyttsx3
import speech_recognition as sr
from PIL import Image
import pytesseract

# --- 1. OCRとレシピ解析 ---

def extract_text_from_image(image_path):
    """画像ファイルから日本語テキストを抽出します。"""
    try:
        with Image.open(image_path) as img:
            # 日本語（縦書きも含む）を指定してOCRを実行
            text = pytesseract.image_to_string(img, lang='jpn+jpn_vert')
            print(f"--- 📜 {image_path} からテキストを抽出 ---")
            print(text)
            print("------------------------------------------\n")
            return text
    except FileNotFoundError:
        print(f"エラー: 画像ファイルが見つかりません: {image_path}")
        return None
    except Exception as e:
        if "Tesseract is not installed or it's not in your PATH" in str(e):
            print("エラー: Tesseract OCRがインストールされていないか、PATHが通っていません。")
        else:
            print(f"OCR処理中にエラーが発生しました ({image_path}): {e}")
        return None

def parse_recipe(text):
    """抽出したテキストを「材料」と「手順」に分割するシンプルな関数。"""
    ingredients = "材料リストを抽出できませんでした。"
    steps = ["手順を抽出できませんでした。"]
    try:
        ingredients_match = re.search(r'(材料.*?)(\n\s*\n|作り方|手順)', text, re.DOTALL)
        if ingredients_match:
            ingredients = ingredients_match.group(1).strip()
        steps_text = ""
        steps_match = re.search(r'(作り方|手順)(.*)', text, re.DOTALL)
        if steps_match:
            steps_text = steps_match.group(2).strip()
            raw_steps = re.split(r'\n\s*\d+[.\s]', steps_text)
            steps = [s.strip().replace('\n', ' ') for s in raw_steps if s.strip()]
    except Exception as e:
        print(f"レシピの解析中にエラーが発生しました: {e}")
    return {"ingredients": ingredients, "steps": steps}


# --- 2. 音声入出力 ---

def speak(text):
    """テキストを音声で読み上げます。"""
    print(f"🔊 Assistant: {text}")
    try:
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print(f"音声の読み上げ中にエラーが発生しました: {e}")

def listen_for_command():
    """マイクから音声コマンドを受け付け、テキストに変換して返します。"""
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("\n🎤 コマンドをどうぞ (次, 戻る, もう一回, 材料, 終了)...")
        r.adjust_for_ambient_noise(source)
        try:
            audio = r.listen(source, timeout=5, phrase_time_limit=3)
            command = r.recognize_google(audio, language='ja-JP')
            print(f"👤 User: {command}")
            return command.lower()
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            speak("すみません、うまく聞き取れませんでした。")
            return ""
        except sr.RequestError:
            speak("音声認識サービスに接続できません。インターネット接続を確認してください。")
            return "終了"


# --- 3. メイン処理 ---

def main(image_paths):
    """スマートクッキングアシスタントのメイン処理。"""
    
    # ======================================================
    # ▼▼▼▼▼【コメント追記箇所】画像読み込みとテキスト抽出 ▼▼▼▼▼
    # ======================================================
    # 複数の画像ファイルパスを受け取り、ループ処理で一つずつ解析します。
    full_raw_text = ""
    for path in image_paths:
        # 各画像ファイルパスに対してテキスト抽出関数を呼び出します。
        text = extract_text_from_image(path)
        if text:
            # 抽出に成功した場合、全てのテキストを一つの変数に結合していきます。
            # これにより、複数ページのレシピをまとめて解析できます。
            full_raw_text += text + "\n"
    # ======================================================
    # ▲▲▲▲▲【コメント追記箇所】画像読み込みとテキスト抽出 ▲▲▲▲▲
    # ======================================================

    if not full_raw_text:
        speak("画像を処理できませんでした。ファイルパスが正しいか確認してください。")
        return

    recipe = parse_recipe(full_raw_text)
    ingredients = recipe["ingredients"]
    steps = recipe["steps"]
    current_step_index = 0

    speak("レシピの解析が完了しました。最初の工程を読み上げます。")

    if not steps or "手順を抽出できませんでした" in steps[0]:
        speak("手順をうまく見つけられませんでした。OCRの精度か、解析ルールに課題があるかもしれません。")
    else:
        speak(f"手順1。 {steps[current_step_index]}")

    while True:
        command = listen_for_command()
        if "次" in command:
            current_step_index += 1
            if current_step_index < len(steps):
                speak(f"手順{current_step_index + 1}。 {steps[current_step_index]}")
            else:
                speak("これが最後の手順です。")
                current_step_index = len(steps) - 1
        elif "戻る" in command:
            if current_step_index > 0:
                current_step_index -= 1
                speak(f"手順{current_step_index + 1}。 {steps[current_step_index]}")
            else:
                speak("これが最初の手順です。")
        elif "もう一回" in command or "もういちど" in command:
            speak(f"はい。手順{current_step_index + 1}。 {steps[current_step_index]}")
        elif "材料" in command:
            print("\n--- 🧂 材料リスト ---")
            print(ingredients)
            print("--------------------")
            speak("材料リストをターミナルに表示しました。")
        elif "終了" in command:
            speak("お疲れ様でした。アシスタントを終了します。")
            break
if __name__ == "__main__":
    # コマンドライン引数ではなく、固定ファイル名で実行
    image_files = ["sample1.png", "sample2.png"]
    main(image_files)
