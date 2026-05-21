@echo off
echo Запуск основной системы ФармаПоиск на порту 5000...
cd pharma_search
python -m uvicorn main:app --reload --port 5000
