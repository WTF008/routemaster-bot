import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup
from dotenv import load_dotenv

from db import (
    add_driver,
    add_order,
    assign_order,
    get_order,
    init_db,
    list_drivers,
    list_orders,
    update_status,
)
from routing import optimize_addresses

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_IDS = {
    int(value)
    for value in os.getenv("ADMIN_IDS", "").split(",")
    if value.strip().isdigit()
}
if not TOKEN:
    raise RuntimeError("BOT_TOKEN .env faylida ko‘rsatilmagan")

bot = Bot(TOKEN)
dp = Dispatcher(storage=MemoryStorage())

menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Buyurtma qo‘shish"), KeyboardButton(text="📦 Buyurtmalar")],
        [KeyboardButton(text="🗺 Marshrut tuzish"), KeyboardButton(text="🚚 Haydovchilar")],
        [KeyboardButton(text="ℹ️ Yordam")],
    ],
    resize_keyboard=True,
)


class OrderForm(StatesGroup):
    title = State()
    address = State()
    phone = State()
    note = State()


class RouteForm(StatesGroup):
    addresses = State()


def is_admin(user_id):
    return user_id in ADMIN_IDS


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "🚚 RouteMaster Botga xush kelibsiz!\n\n"
        "Buyurtmalarni kiriting, manzillarni tartiblang va haydovchilarga topshiriq bering.",
        reply_markup=menu,
    )


@dp.message(F.text == "ℹ️ Yordam")
@dp.message(Command("help"))
async def help_message(message: Message):
    await message.answer(
        "➕ Buyurtma qo‘shish — nomi, manzili, telefon va izoh.\n"
        "📦 Buyurtmalar — buyurtmalar ro‘yxati.\n"
        "🗺 Marshrut tuzish — manzillarni yangi qatordan yuboring.\n"
        "🚚 Haydovchilar — haydovchilar ro‘yxati (admin).\n\n"
        "Admin buyruqlari: /driver ID Ism Familiya, "
        "/assign ORDER_ID DRIVER_ID, /done ORDER_ID"
    )


@dp.message(F.text == "➕ Buyurtma qo‘shish")
async def order_begin(message: Message, state: FSMContext):
    await state.set_state(OrderForm.title)
    await message.answer("Buyurtma nomini kiriting (masalan: 125-sonli buyurtma):")


@dp.message(OrderForm.title)
async def order_title(message: Message, state: FSMContext):
    await state.update_data(title=(message.text or "").strip())
    await state.set_state(OrderForm.address)
    await message.answer("Yetkazib berish manzilini to‘liq kiriting:")


@dp.message(OrderForm.address)
async def order_address(message: Message, state: FSMContext):
    await state.update_data(address=(message.text or "").strip())
    await state.set_state(OrderForm.phone)
    await message.answer("Mijoz telefon raqamini kiriting yoki — yuboring:")


@dp.message(OrderForm.phone)
async def order_phone(message: Message, state: FSMContext):
    value = (message.text or "").strip()
    await state.update_data(phone="" if value == "—" else value)
    await state.set_state(OrderForm.note)
    await message.answer("Qo‘shimcha izoh (bo‘lmasa — yuboring):")


@dp.message(OrderForm.note)
async def order_note(message: Message, state: FSMContext):
    data = await state.get_data()
    note = (message.text or "").strip()
    order_id = add_order(
        data["title"],
        data["address"],
        data.get("phone", ""),
        "" if note == "—" else note,
        message.from_user.id,
    )
    await state.clear()
    await message.answer(f"✅ Buyurtma saqlandi. ID: #{order_id}", reply_markup=menu)


@dp.message(F.text == "📦 Buyurtmalar")
async def orders(message: Message):
    rows = list_orders(message.from_user.id, is_admin(message.from_user.id))
    if not rows:
        await message.answer("Hozircha buyurtmalar yo‘q.")
        return
    lines = ["📦 Buyurtmalar:"]
    for row in rows[:30]:
        lines.append(
            f"#{row['id']} · {row['title']}\n📍 {row['address']}\nHolat: {row['status']}"
        )
    await message.answer("\n\n".join(lines))


@dp.message(F.text == "🗺 Marshrut tuzish")
async def route_begin(message: Message, state: FSMContext):
    await state.set_state(RouteForm.addresses)
    await message.answer(
        "Manzillarni har birini yangi qatordan yuboring.\n"
        "Birinchi manzil — boshlang‘ich nuqta (depo)."
    )


@dp.message(RouteForm.addresses)
async def route_make(message: Message, state: FSMContext):
    addresses = [
        line.strip() for line in (message.text or "").splitlines() if line.strip()
    ]
    await state.clear()
    if len(addresses) < 2:
        await message.answer("Kamida 2 ta manzil kiriting.")
        return
    if len(addresses) > 15:
        await message.answer("Bir marshrutda ko‘pi bilan 15 ta manzil kiriting.")
        return

    await message.answer("⏳ Manzillar tekshirilmoqda va marshrut hisoblanmoqda...")
    try:
        result = await asyncio.to_thread(optimize_addresses, addresses)
        if not result:
            await message.answer(
                "Manzillardan ayrimlarini topib bo‘lmadi. "
                "Shahar va ko‘cha nomini aniqroq kiriting."
            )
            return

        lines = ["🗺 Tavsiya etilgan ketma-ketlik:"]
        lines.extend(f"{index}. {address}" for index, address in enumerate(result["ordered"], 1))
        lines.append(f"\n📏 Taxminiy masofa: {result['distance_km']:.1f} km")
        lines.append(f"🧭 Xarita: {result['map_url']}")
        await message.answer("\n".join(lines), disable_web_page_preview=True)
    except Exception:
        logging.exception("Route calculation failed")
        await message.answer("Marshrut xizmatida vaqtinchalik xatolik. Keyinroq urinib ko‘ring.")


@dp.message(F.text == "🚚 Haydovchilar")
async def drivers(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Bu bo‘lim faqat administrator uchun.")
        return
    rows = list_drivers()
    if not rows:
        await message.answer("Haydovchilar yo‘q. /driver buyrug‘i orqali qo‘shing.")
        return
    await message.answer(
        "\n".join(f"{driver['name']} — Telegram ID: {driver['telegram_id']}" for driver in rows)
    )


@dp.message(Command("driver"))
async def driver_command(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Ruxsat yo‘q.")
        return
    parts = (message.text or "").split(maxsplit=2)
    if len(parts) < 3 or not parts[1].isdigit():
        await message.answer("Format: /driver TELEGRAM_ID Ism Familiya")
        return
    add_driver(int(parts[1]), parts[2])
    await message.answer("✅ Haydovchi qo‘shildi.")


@dp.message(Command("assign"))
async def assign_command(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Ruxsat yo‘q.")
        return
    parts = (message.text or "").split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        await message.answer("Format: /assign ORDER_ID DRIVER_TELEGRAM_ID")
        return
    order_id, driver_id = int(parts[1]), int(parts[2])
    order = get_order(order_id)
    if not order:
        await message.answer("Buyurtma topilmadi.")
        return
    assign_order(order_id, driver_id)
    try:
        await bot.send_message(
            driver_id,
            f"🚚 Sizga yangi yetkazib berish topshirig‘i!\n"
            f"Buyurtma: #{order['id']} — {order['title']}\n"
            f"📍 Manzil: {order['address']}\n"
            f"☎️ Telefon: {order['phone'] or 'Ko‘rsatilmagan'}\n"
            f"Izoh: {order['note'] or 'Yo‘q'}\n\n"
            f"Yetkazilgach /done {order['id']} buyrug‘ini yuboring.",
        )
        await message.answer("✅ Topshiriq haydovchiga yuborildi.")
    except Exception:
        await message.answer(
            "Topshiriq bazaga biriktirildi, lekin xabar yuborilmadi. "
            "Haydovchi botda /start bosganini tekshiring."
        )


@dp.message(Command("done"))
async def done_command(message: Message):
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Format: /done ORDER_ID")
        return
    order_id = int(parts[1])
    order = get_order(order_id)
    if not order:
        await message.answer("Buyurtma topilmadi.")
        return
    if not is_admin(message.from_user.id) and order["driver_id"] != message.from_user.id:
        await message.answer("Bu buyurtma sizga biriktirilmagan.")
        return
    update_status(order_id, "Yetkazildi")
    await message.answer(f"✅ #{order_id} buyurtma yetkazilgan deb belgilandi.")


async def main():
    logging.basicConfig(level=logging.INFO)
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
