
import os
import json
import requests
from pathlib import Path
from bs4 import BeautifulSoup

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

PRODUCTS = [
    {
        "name": "PS5 Slim 光碟版",
        "model": "CFI-2118A01",
        "url": "https://www.momoshop.com.tw/product/14881502"
    },
    {
        "name": "PS5 Slim 數位版",
        "model": "CFI-2118B01",
        "url": "https://www.momoshop.com.tw/product/14882040"
    }
]

STATE_FILE = Path("stock_state.json")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 "
        "like Mac OS X) AppleWebKit/605.1.15 "
        "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
    )
}

def notify(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    response = requests.post(
        url,
        data={"chat_id": CHAT_ID, "text": message},
        timeout=20
    )
    response.raise_for_status()

def check_stock(product):
    response = requests.get(
        product["url"],
        headers=HEADERS,
        timeout=30
    )
    response.raise_for_status()

    text = BeautifulSoup(
        response.text, "html.parser"
    ).get_text(" ", strip=True)

    if product["model"] not in text:
        raise RuntimeError("商品頁無法確認型號，可能遭遇驗證或頁面改版")

    unavailable_words = [
        "售完補貨中",
        "可訂購時通知我",
        "補貨中",
        "暫無庫存"
    ]

    if any(word in text for word in unavailable_words):
        return "out"

    available_words = [
        "加入購物車",
        "立即購買"
    ]

    if any(word in text for word in available_words):
        return "in"

    return "unknown"

def main():
    if STATE_FILE.exists():
        states = json.loads(STATE_FILE.read_text())
    else:
        states = {}

    for product in PRODUCTS:
        key = product["model"]

        try:
            status = check_stock(product)
            print(f'{product["name"]}: {status}')

            old_status = states.get(key, "unknown")

            if status == "in" and old_status != "in":
                message = (
                    "🎮 PS5 可能到貨了！\n\n"
                    f'{product["name"]}\n'
                    f'型號：{product["model"]}\n'
                    f'請立即確認商品庫存：\n'
                    f'{product["url"]}'
                )
                notify(message)

            if status in ("in", "out"):
                states[key] = status

        except Exception as error:
            print(f'{product["name"]} 檢查失敗：{error}')

    STATE_FILE.write_text(
        json.dumps(states, ensure_ascii=False, indent=2)
    )

if __name__ == "__main__":
    main()
