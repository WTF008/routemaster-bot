# RouteMaster Bot

Telegram orqali yetkazib berish buyurtmalarini boshqarish va manzillar bo‘yicha marshrut tuzish boti.

## Texnologiyalar
- Python 3.11+
- Aiogram 3
- SQLite (boshlang‘ich MVP)
- OpenStreetMap Nominatim geocoding
- OSRM driving route

## Lokal ishga tushirish
1. Python 3.11 yoki 3.12 o‘rnating.
2. `python -m venv .venv` orqali virtual muhit yarating.
3. Windows: `.venv\\Scripts\\Activate.ps1`; macOS/Linux: `source .venv/bin/activate`.
4. `pip install -r requirements.txt`
5. `.env.example` faylidan `.env` nusxa oling.
6. `.env` ichida yangi `BOT_TOKEN` va `ADMIN_IDS` qiymatlarini kiriting.
7. `python bot.py`

## Buyruqlar
- `/start` — menyu
- `/driver TELEGRAM_ID Ism Familiya` — haydovchi qo‘shish (admin)
- `/assign ORDER_ID DRIVER_TELEGRAM_ID` — buyurtmani haydovchiga biriktirish (admin)
- `/done ORDER_ID` — yetkazildi deb belgilash

Haydovchi botga birinchi bo‘lib `/start` yuborishi kerak.

## Render
Bot polling rejimida ishlaydi. Render’da Background Worker yarating:
- Build command: `pip install -r requirements.txt`
- Start command: `python bot.py`
- Environment: `BOT_TOKEN`, `ADMIN_IDS`, `DB_PATH`

**Muhim:** SQLite fayli doimiy disk ulanmagan Render instansiyasida qayta deploy/restart paytida yo‘qolishi mumkin. Ishlab chiqarish muhiti uchun PostgreSQL migratsiyasi yoki doimiy disk kerak.

## Marshrutlash cheklovlari
Birinchi manzil boshlang‘ich nuqta (depo) hisoblanadi. Qolgan manzillar eng yaqin keyingi nuqta heuristikasi bilan tartiblanadi; bu global optimal yechim kafolati emas. Ommaviy Nominatim va OSRM xizmatlari SLA bermaydi, shuning uchun katta hajmda alohida routing provayderi kerak.
