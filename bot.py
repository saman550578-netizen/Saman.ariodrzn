import logging
import asyncio
import random
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.messages import GetDialogsRequest
from telethon.tl.types import Channel, Chat

TOKEN = "8826297498:AAHYCK-JE_CmK4ItVvH_FMdJ9vZXm5_a5fY"
ADMIN_ID = 8443938939

API_ID = 32819654
API_HASH = "6046205bd4d902b0682a8b31d490019f"
SESSION_STRING = "1BJWap1wBu32CZnWnYeYA4ENQh-3ggVuUGol5MO1_fBOp-4PK_fmbM-BikTbLLLbA4N7lHn3qQkCmDouaAXvTV4QG8O8Oi7qp17gx13hN_l_H2cvHZYaEVfKN79pi5ZzLhptUPh6wCSw3M4DQ5yeCqPkpqLkacZPcqxn7-_OZYhexsgWZYEJPOHbePebqvvA5V8OInBuhoC5L2xs-B57Re7J_4ksyeXXavTjaPoRXzL3r3FXm-E2InIwn6Ff3jOr65qXg7JP-30g87kSZgrfx6KHw2EhnsmZu_mVFEyxxN1AhRozLGoiP0_z1mpotlMY7XS_Y4mXqaUy-mlUwz7ti_1WpZzMvQnA="

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN)
dp = Dispatcher()

storage = {
    "banner_message": None,
    "is_running": False,
    "auto_groups": []  # لیست گروه‌هایی که ربات باید توشون جوین بشه
}

client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)

def get_main_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📢 ارسال بنر", callback_data="set_banner_prompt"),
                InlineKeyboardButton(text="➕ افزودن لیست گروه‌ها", callback_data="add_groups_prompt"),
                InlineKeyboardButton(text="🔄 جوین و پخش خودکار", callback_data="start_cycle"),
            ],
            [
                InlineKeyboardButton(text="🛑 توقف عملیات", callback_data="stop_cycle"),
                InlineKeyboardButton(text="📊 آمار و وضعیت", callback_data="stats"),
                InlineKeyboardButton(text="❌ بستن پنل", callback_data="exit_panel"),
            ]
        ]
    )

@dp.message(Command("start"))
async def send_welcome(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.reply("⛔ شما دسترسی ندارید.")
        return
    await message.reply(
        "🔥 **پنل اصلی تبچی و یوزربات** 🔥\n\n"
        "۱. اول تبلیغ یا بنرت رو از کانال فوروارد کن اینجا.\n"
        "۲. بعد لینک گروه‌ها رو بفرست تا جوین بشه.\n"
        "۳. در نهایت روی «جوین و پخش خودکار» بزن.",
        reply_markup=get_main_keyboard(),
        parse_mode="Markdown"
    )

@dp.message(F.from_user.id == ADMIN_ID)
async def handle_admin_input(message: Message):
    if message.text and message.text.startswith("/"):
        return
        
    # اگر کاربر لینک گروه فرستاده باشد، به لیست اضافه شود
    if message.text and ("t.me/" in message.text or "@" in message.text):
        links = message.text.split()
        added = 0
        for link in links:
            clean_link = link.strip().replace("https://t.me/", "").replace("@", "")
            if clean_link and clean_link not in storage["auto_groups"]:
                storage["auto_groups"].append(clean_link)
                added += 1
        await message.reply(f"✅ تعداد **{added}** لینک گروه به لیست خودکار اضافه شد.")
        return

    # در غیر این صورت به عنوان بنر/تبلیغ ذخیره می‌شود
    storage["banner_message"] = message
    await message.reply("✅ **تبلیغ شما (عکس/فیلم/متن) با موفقیت ذخیره شد!**")

@dp.callback_query()
async def process_callbacks(callback_query: types.CallbackQuery):
    if callback_query.from_user.id != ADMIN_ID:
        await callback_query.answer("⛔ دسترسی غیرمجاز!", show_alert=True)
        return
        
    code = callback_query.data
    await callback_query.answer()
    
    if code == "set_banner_prompt":
        await callback_query.message.answer("📩 لطفاً بنر یا پست مورد نظرتان را از کانال به اینجا فوروارد کنید.")
    elif code == "add_groups_prompt":
        await callback_query.message.answer("➕ یوزرنیم یا لینک گروه‌ها را بفرستید (می‌توانید چند لینک را با فاصله بفرستید).")
    elif code == "start_cycle":
        if not storage["banner_message"]:
            await callback_query.message.answer("⚠️ اول باید تبلیغ یا بنر رو بفرستید!")
            return
        if not storage["auto_groups"]:
            await callback_query.message.answer("⚠️ اول باید لینک گروه‌ها رو به ربات بدید!")
            return
        if storage["is_running"]:
            await callback_query.message.answer("⚠️ عملیات از قبل در حال اجراست.")
            return
            
        storage["is_running"] = True
        await callback_query.message.answer("🚀 **عملیات عضویت خودکار و ارسال بنر استارت شد!**")
        asyncio.create_task(run_auto_join_and_broadcast(callback_query.message))
    elif code == "stop_cycle":
        storage["is_running"] = False
        await callback_query.message.answer("🛑 عملیات متوقف شد.")
    elif code == "stats":
        await callback_query.message.answer(f"📊 تعداد گروه‌های در صف: {len(storage['auto_groups'])}")
    elif code == "exit_panel":
        await callback_query.message.answer("❌ پنل بسته شد.")

async def run_auto_join_and_broadcast(message: Message):
    try:
        if not client.is_connected():
            await client.connect()
            
        banner = storage["banner_message"]
        success_count = 0
        
        for group in storage["auto_groups"]:
            if not storage["is_running"]:
                break
            try:
                # ۱. جوین شدن خودکار به گروه
                await client(JoinChannelRequest(group))
                await asyncio.sleep(5)
                
                # ۲. ارسال بنر (فوروارد یا ارسال مستقیم متن/عکس/فیلم)
                if banner.text:
                    await client.send_message(group, banner.text)
                elif banner.photo or banner.video or banner.document:
                    await client.forward_messages(group, banner)
                else:
                    await client.forward_messages(group, banner)
                    
                success_count += 1
                # ۳. تاخیر تصادفی و امن برای جلوگیری از ریپورت و بلاک
                await asyncio.sleep(random.randint(15, 30))
            except Exception:
                continue
                
        storage["is_running"] = False
        await message.answer(f"✅ **عملیات با موفقیت به پایان رسید!**\nارسال موفق به {success_count} گروه انجام شد.")
    except Exception as e:
        storage["is_running"] = False
        await message.answer(f"[!] خطا در اجرا: {e}")

async def main():
    print("--------------------------------------------------")
    print("🚀 سیستم کامل جوین و پخش خودکار روشن شد...")
    print("--------------------------------------------------")
    await client.start()
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())
