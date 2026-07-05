import ctypes
import json
import random
import subprocess
import sys
import logging
from pathlib import Path

BASE_DIR = Path(sys.argv[0]).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
LOG_PATH = BASE_DIR / "wallpaper_log.txt"
TASK_NAME = "WallpaperChanger"

SPI_SETDESKWALLPAPER = 20
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDCHANGE = 0x02

logging.basicConfig(
    filename=str(LOG_PATH),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s"
)


def load_config():
    if not CONFIG_PATH.exists():
        return create_default_config()
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def create_default_config():
    import tkinter as tk
    from tkinter import filedialog, messagebox

    root = tk.Tk()
    root.withdraw()

    messagebox.showinfo(
        "初回セットアップ",
        "壁紙に使う画像フォルダを選択してください。"
    )

    folder = filedialog.askdirectory(title="壁紙用の画像フォルダを選択してください")

    if not folder:
        logging.error("フォルダが選択されませんでした。セットアップを中止します。")
        messagebox.showerror("エラー", "フォルダが選択されませんでした。処理を終了します。")
        sys.exit(1)

    config = {"wallpaper_folder": folder, "mode": "random"}
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    logging.info(f"初回セットアップ完了: {config}")
    return config


def pick_image(folder: str, mode: str) -> Path | None:
    folder_path = Path(folder)
    exts = ("*.jpg", "*.jpeg", "*.JPG", "*.JPEG", "*.png", "*.PNG")
    images = []
    for ext in exts:
        images.extend(folder_path.glob(ext))

    if not images:
        return None

    if mode == "random":
        return random.choice(images)
    return images[0]


def set_wallpaper(image_path: Path):
    ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER,
        0,
        str(image_path),
        SPIF_UPDATEINIFILE | SPIF_SENDCHANGE
    )


def is_task_registered(task_name: str = TASK_NAME) -> bool:
    result = subprocess.run(
        ["schtasks", "/query", "/tn", task_name],
        capture_output=True
    )
    return result.returncode == 0


def register_task(task_name: str = TASK_NAME):
    if getattr(sys, "frozen", False):
        exe_path = Path(sys.executable).resolve()
        tr_value = f'"{exe_path}"'
    else:
        pyw_path = Path(r"C:\Users\user\AppData\Local\Programs\Python\Launcher\pyw.exe")
        script_path = Path(sys.argv[0]).resolve()
        tr_value = f'"{pyw_path}" "{script_path}"'

    cmd = [
        "schtasks", "/create", "/tn", task_name,
        "/tr", tr_value,
        "/sc", "onlogon",
        "/f"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        logging.info(f"タスク登録成功: {tr_value}")
    else:
        logging.error(f"タスク登録失敗: {result.stderr}")
    return result.returncode == 0


def main():
    logging.info("=== スクリプト開始 ===")

    if not is_task_registered():
        logging.info("タスク未登録のため登録を試行")
        register_task()

    try:
        config = load_config()
        logging.info(f"config読み込み完了: {config}")

        image = pick_image(config["wallpaper_folder"], config.get("mode", "random"))
        if image is None:
            logging.warning("画像フォルダに対応形式の画像が見つかりません")
            return

        set_wallpaper(image)
        logging.info(f"壁紙変更完了: {image}")

    except Exception:
        logging.exception("エラー発生")


if __name__ == "__main__":
    main()