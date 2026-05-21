@echo off
echo Запуск вспомогательной системы PharmaMia на порту 8000...
cd pharma_mock
python -m uvicorn main:app --reload --port 8000
