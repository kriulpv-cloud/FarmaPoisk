"""
Скрипт для автоматической настройки аптеки-партнёра PharmaMia в основной системе.
Запускать ПОСЛЕ того, как обе системы запущены:
  - PharmaMia на http://127.0.0.1:8000
  - ФармаПоиск на http://127.0.0.1:5000

Использование:
    python setup_partner.py
"""
import requests
import sys

BASE = "http://127.0.0.1:5000"


def main():
    print("=== Настройка партнёра PharmaMia ===\n")

    # 1. Создать партнёра
    print("1. Создаём запись аптеки-партнёра...")
    resp = requests.post(f"{BASE}/partners/", json={
        "name": "PharmaMia",
        "website_url": "http://127.0.0.1:8000",
        "data_url": "http://127.0.0.1:8000/full_stock_json_load",
        "description": "Имитационная сеть аптек для тестирования",
        "is_active": True,
    })
    if resp.status_code not in (200, 201):
        print(f"   Ошибка: {resp.status_code} — {resp.text}")
        sys.exit(1)
    partner = resp.json()
    partner_id = partner["id"]
    print(f"   Партнёр создан, ID={partner_id}\n")

    # 2. Загрузить данные
    print("2. Загружаем данные от PharmaMia...")
    resp = requests.post(f"{BASE}/partners/{partner_id}/update_data")
    if resp.status_code != 200:
        print(f"   Ошибка: {resp.status_code} — {resp.text}")
        sys.exit(1)
    print(f"   {resp.json()['detail']}\n")

    print("=== Готово! ===")
    print(f"Откройте http://127.0.0.1:5000/search для проверки поиска.")


if __name__ == "__main__":
    main()
