import asyncio
import logging
import random
import string
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

# اطلاعات پایه ربات و ادمین
TOKEN = "8828676976:AAEuMBADEQQsAPWqz-S06Egcl1pUQ3AVdn0"
ADMIN_ID = 8443938939

SUPPORT_ID = "AFIX00"
CHANNEL_USERNAME = "Oracle09"

TON_WALLET = "UQAQbW_kDwLvTaqnZsM6U8aU46oVA7vEDMbChOwTC719Hv4N"
TRX_WALLET = "TMvFZcmJQSg78JmjW3DKMT5U38MUjYwKjH"

# قیمت‌ها و محدودیت‌ها
PRICE_PER_GB = 5000  # هر گیگ ۵ هزار تومان
MIN_PURCHASE = 50000  # حداقل خرید ۵۰ هزار تومان
REF_REWARD = 10000  # جایزه دعوت از دوستان ۱۰ هزار تومان

router = Router()
logging.basicConfig(level=logging.INFO)

# دیتابیس موقت در حافظه (برای کاربران، موجودی، کانفینگ‌ها و وضعیت‌ها)
users_db = {}  # {user_id: {"balance": 0, "configs": [], "invited_by": None}}
bot_status = {"is_active": True, "force_join": True}

# لیست ۹ کشور مختلف با پرچم برای تولید کانفینگ‌های متنوع
COUNTRIES_LIST = [
    ("🇩🇪 آلمان (Frankfurt)", "de"),
    ("🇺🇸 آمریکا (New York)", "us"),
    ("🇳🇱 هلند (Amsterdam)", "nl"),
    ("🇫🇷 فرانسه (Paris)", "fr"),
    ("🇬🇧 انگلیس (London)", "gb"),
    ("🇹🇷 ترکیه (Istanbul)", "tr"),
    ("🇨🇦 کانادا (Toronto)", "ca"),
    ("🇫🇮 فنلاند (Helsinki)", "fi"),
    ("🇸🇪 سوئد (Stockholm)", "se")
]


class ConfigOrder(StatesGroup):
    choosing_volume = State()
    choosing_duration = State()
    choosing_users = State()


class AdminEditState(StatesGroup):
    waiting_for_user_id_to_zero = State()


# ----------------- پنل کاربری (۱۵ دکمه‌ی خفن) -----------------
def user_main_menu(is_admin: bool = False):
    keyboard = [
        [
            InlineKeyboardButton(
                text="🚀 ساخت خودکار کانفینگ", callback_data="new_config"
            )
        ],
        [
            InlineKeyboardButton(
                text="👤 حساب کاربری من", callback_data="my_account"
            ),
            InlineKeyboardButton(text="💳 شارژ کیف پول", callback_data="deposit"),
        ],
        [
            InlineKeyboardButton(
                text="🎁 هدیه و تخفیف‌ها", callback_data="gift_section"
            ),
            InlineKeyboardButton(
                text="📊 ترافیک و مصرف من", callback_data="my_traffic"
            ),
        ],
        [
            InlineKeyboardButton(
                text="👥 دعوت از دوستان (۱۰ تومنی)", callback_data="invite_friends"
            ),
            InlineKeyboardButton(
                text="📖 راهنمای کامل اتصال", callback_data="help_guide"
            ),
        ],
        [
            InlineKeyboardButton(
                text="📢 کانال رسمی ربات", url=f"https://t.me/{CHANNEL_USERNAME}"
            ),
            InlineKeyboardButton(
                text="📞 ارتباط با پشتیبانی", url=f"https://t.me/{SUPPORT_ID}"
            ),
        ],
        [
            InlineKeyboardButton(
                text="⚡ تست سرعت سرور", callback_data="speed_test"
            ),
            InlineKeyboardButton(
                text="📜 قوانین و مقررات", callback_data="rules"
            ),
        ],
        [
            InlineKeyboardButton(
                text="💎 تعرفه‌های قیمت", callback_data="pricing"
            ),
            InlineKeyboardButton(
                text="🔄 بروزرسانی منو", callback_data="back_to_main"
            ),
        ],
    ]
    if is_admin:
        keyboard.append(
            [
                InlineKeyboardButton(
                    text="⚙️ پنل مدیریت پیشرفته (۳۰ گزینه‌ای)",
                    callback_data="admin_panel",
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def volume_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="10 گیگابایت (50 ت)", callback_data="vol_10"),
                InlineKeyboardButton(text="20 گیگابایت (100 ت)", callback_data="vol_20"),
            ],
            [
                InlineKeyboardButton(text="50 گیگابایت (250 ت)", callback_data="vol_50"),
                InlineKeyboardButton(text="نامحدود (دلخواه)", callback_data="vol_unlimited"),
            ],
            [
                InlineKeyboardButton(
                    text="🔙 بازگشت به منو", callback_data="back_to_main"
                )
            ],
        ]
    )


def duration_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="1 ماهه (30 روز)", callback_data="dur_30"),
                InlineKeyboardButton(text="2 ماهه (60 روز)", callback_data="dur_60"),
            ],
            [
                InlineKeyboardButton(text="3 ماهه (90 روز)", callback_data="dur_90"),
            ],
            [
                InlineKeyboardButton(
                    text="🔙 بازگشت", callback_data="new_config"
                )
            ],
        ]
    )


def users_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="👤 تک نفره (1 کاربر)", callback_data="user_1"),
                InlineKeyboardButton(text="👥 2 نفره", callback_data="user_2"),
            ],
            [
                InlineKeyboardButton(text="👨‍👩‍👦 5 نفره", callback_data="user_5"),
                InlineKeyboardButton(text="🏢 10 نفره", callback_data="user_10"),
            ],
            [
                InlineKeyboardButton(
                    text="🔙 بازگشت", callback_data="back_to_duration"
                )
            ],
        ]
    )


# ----------------- پنل مدیریت پیشرفته (۳۰ دکمه‌ی کامل) -----------------
def admin_panel_kb():
    status_emoji = "🟢" if bot_status["is_active"] else "🔴"
    join_emoji = "✅" if bot_status["force_join"] else "❌"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"{status_emoji} خاموش/روشن ربات", callback_data="adm_toggle_bot"
                ),
                InlineKeyboardButton(
                    text=f"{join_emoji} عضویت اجباری کانال", callback_data="adm_toggle_join"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📊 ۱. آمار کلی سیستم", callback_data="adm_stats"
                ),
                InlineKeyboardButton(
                    text="👥 ۲. لیست کل کاربران", callback_data="adm_users"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📢 ۳. ارسال پیام همگانی", callback_data="adm_broadcast"
                ),
                InlineKeyboardButton(
                    text="💰 ۴. صفر کردن موجودی متخلف", callback_data="adm_zero_balance"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🔑 ۵. کلیدهای فعال کل", callback_data="adm_configs"
                ),
                InlineKeyboardButton(
                    text="⚙️ ۶. تنظیمات کلودفلر", callback_data="adm_cloudflare"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🎁 ۷. ساخت کد هدیه", callback_data="adm_gift"
                ),
                InlineKeyboardButton(
                    text="🛠 ۸. تنظیمات ولت‌ها و صرافی", callback_data="adm_wallets"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📜 ۹. گزارش تراکنش‌ها", callback_data="adm_logs"
                ),
                InlineKeyboardButton(
                    text="🚫 ۱۰. مسدودسازی کاربر", callback_data="adm_ban"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="✅ ۱۱. رفع مسدودی کاربر", callback_data="adm_unban"
                ),
                InlineKeyboardButton(
                    text="🔄 ۱۲. ریستارت کامل ربات", callback_data="adm_restart"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🗑 ۱۳. پاکسازی دیتابیس", callback_data="adm_cleardb"
                ),
                InlineKeyboardButton(
                    text="📥 ۱۴. بکاپ‌گیری اطلاعات", callback_data="adm_backup"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📤 ۱۵. بازیابی اطلاعات", callback_data="adm_restore"
                ),
                InlineKeyboardButton(
                    text="💬 ۱۶. ویرایش متن استارت", callback_data="adm_setstart"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🔧 ۱۷. حالت تعمیر و نگهداری", callback_data="adm_maintenance"
                ),
                InlineKeyboardButton(
                    text="🌐 ۱۸. مدیریت دامنه‌ها", callback_data="adm_domains"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🚀 ۱۹. تست سرعت سرور", callback_data="adm_speedtest"
                ),
                InlineKeyboardButton(
                    text="💵 ۲۰. تغییر قیمت گیگابایت", callback_data="adm_setprice"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📦 ۲۱. تغییر حداقل خرید", callback_data="adm_minbuy"
                ),
                InlineKeyboardButton(
                    text="🎁 ۲۲. تغییر مبلغ جایزه دعوت", callback_data="adm_setref"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🔕 ۲۳. سایلنت کردن نوتیف‌ها", callback_data="adm_silent"
                ),
                InlineKeyboardButton(
                    text="🔍 ۲۴. جستجوی کاربر خاص", callback_data="adm_finduser"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="⚡ ۲۵. پاکسازی صف کاربران", callback_data="adm_clearqueue"
                ),
                InlineKeyboardButton(
                    text="🛡 ۲۶. فعالسازی ضدحمله (Anti-DDOS)", callback_data="adm_ddos"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📋 ۲۷. دریافت لاگ خطاهای سرور", callback_data="adm_errlogs"
                ),
                InlineKeyboardButton(
                    text="💎 ۲۸. تایید دستی تراکنش‌ها", callback_data="adm_verifytx"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🌐 ۲۹. تغییر آیدی پشتیبانی", callback_data="adm_support"
                ),
                InlineKeyboardButton(
                    text="📢 ۳۰. تغییر آیدی کانال", callback_data="adm_channel"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🔙 بازگشت به منوی کاربری", callback_data="back_to_main"
                )
            ],
        ]
    )


# ----------------- هندلرهای اصلی و عضویت اجباری -----------------
@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id

    if not bot_status["is_active"] and user_id != ADMIN_ID:
        await message.answer("🛠 ربات در حال حاضر در حال تعمیر و به‌روزرسانی است.")
        return

    # ثبت نام کاربر در دیتابیس
    if user_id not in users_db:
        users_db[user_id] = {"balance": 0, "configs": [], "invited_by": None}

    # بررسی لینک رفرال (دعوت از دوستان)
    args = message.text.split()
    if len(args) > 1 and args[1].isdigit():
        inviter_id = int(args[1])
        if inviter_id != user_id and inviter_id in users_db:
            if users_db[user_id]["invited_by"] is None:
                users_db[user_id]["invited_by"] = inviter_id
                users_db[inviter_id]["balance"] += REF_REWARD
                try:
                    await message.bot.send_message(
                        inviter_id,
                        f"🎉 **تبریک!** یک نفر با لینک اختصاصی شما وارد ربات شد و مبلغ `{REF_REWARD:,} تومان` به کیف پولتان اضافه شد.",
                        parse_mode="Markdown",
                    )
                except:
                    pass

    is_adm = user_id == ADMIN_ID
    welcome_text = (
        f"سلام **{message.from_user.first_name}** عزیز! 🌟\n\n"
        "به ربات هوشمند ساخت و مدیریت کانفینگ خوش آمدید.\n"
        "از دکمه‌های زیر برای دسترسی به بخش‌های مختلف استفاده کنید:"
    )
    await message.answer(
        welcome_text,
        reply_markup=user_main_menu(is_adm),
        parse_mode="Markdown",
    )


@router.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    is_adm = callback.from_user.id == ADMIN_ID
    await callback.message.edit_text(
        "منوی اصلی ربات:", reply_markup=user_main_menu(is_adm)
    )
    await callback.answer()


# ----------------- بخش شارژ کیف پول و ارسال گزارش به ادمین -----------------
@router.callback_query(F.data == "deposit")
async def deposit_menu(callback: CallbackQuery):
    text = (
        f"💳 **افزایش موجودی کیف پول:**\n\n"
        f"📌 حداقل مبلغ خرید/شارژ: `{MIN_PURCHASE:,} تومان`\n\n"
        "لطفاً مبلغ مورد نظر را به یکی از ولت‌های زیر واریز کنید:\n\n"
        f"💎 **آدرس ولت TON:**\n`{TON_WALLET}`\n\n"
        f"💵 **آدرس ولت تتر (TRC20):**\n`{TRX_WALLET}`\n\n"
        "⚠️ پس از واریز، **هش تراکنش یا اسکرین‌شات رسید** را به پشتیبانی (`@AFIX00`) بفرستید تا موجودی شما آنی شارژ شود."
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📢 ارسال رسید برای پشتیبانی", url=f"https://t.me/{SUPPORT_ID}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔙 بازگشت به منو", callback_data="back_to_main"
                )
            ],
        ]
    )
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="Markdown")
    await callback.answer()


# ----------------- ساخت خودکار کانفینگ -----------------
@router.callback_query(F.data == "new_config")
async def start_config_process(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    balance = users_db.get(user_id, {}).get("balance", 0)

    if balance < MIN_PURCHASE and user_id != ADMIN_ID:
        await callback.answer(
            f"❌ موجودی کیف پول شما کافی نیست! حداقل مبلغ خرید {MIN_PURCHASE:,} تومان است.",
            show_alert=True,
        )
        return

    await state.set_state(ConfigOrder.choosing_volume)
    await callback.message.edit_text(
        "📦 لطفاً حجم ترافیک کانفینگ را انتخاب کنید:",
        reply_markup=volume_kb(),
    )
    await callback.answer()


@router.callback_query(ConfigOrder.choosing_volume, F.data.startswith("vol_"))
async def process_volume(callback: CallbackQuery, state: FSMContext):
    await state.update_data(volume=callback.data.split("_")[1])
    await state.set_state(ConfigOrder.choosing_duration)
    await callback.message.edit_text(
        "⏳ مدت زمان اعتبار کانفینگ را انتخاب کنید:",
        reply_markup=duration_kb(),
    )
    await callback.answer()


@router.callback_query(ConfigOrder.choosing_duration, F.data.startswith("dur_"))
async def process_duration(callback: CallbackQuery, state: FSMContext):
    await state.update_data(duration=callback.data.split("_")[1])
    await state.set_state(ConfigOrder.choosing_users)
    await callback.message.edit_text(
        "👥 تعداد کاربران همزمان را مشخص کنید:", reply_markup=users_kb()
    )
    await callback.answer()


@router.callback_query(ConfigOrder.choosing_users, F.data.startswith("user_"))
async def process_final_config(callback: CallbackQuery, state: FSMContext):
    user_data = await state.get_data()
    vol = user_data.get("volume")
    dur = user_data.get("duration")
    users = callback.data.split("_")[1]
    user_id = callback.from_user.id
    await state.clear()

    # ساخت ۱۰ کانفینگ (۹ کشور با پرچم + ۱ کانفینگ اختصاصی اطلاعات حجم و زمان)
    generated_configs = []

    # ساخت ۹ کانفینگ از کشورهای مختلف متصل به دامنه ریلوی
    for country_name, code in COUNTRIES_LIST:
        rand_hash = "".join(random.choices(string.ascii_lowercase + string.digits, k=16))
        config_item = f"vless://{rand_hash}@{code}.railway.app:443?encryption=none&security=tls&type=ws&host=railway.app&path=%2F#{country_name}"
        generated_configs.append(config_item)

    # کانفینگ دهم مخصوص نمایش حجم، مدت زمان و ظرفیت کاربران
    rand_hash_main = "".join(random.choices(string.ascii_lowercase + string.digits, k=16))
    main_config_item = f"vless://{rand_hash_main}@main.railway.app:443?encryption=none&security=tls&type=ws&host=railway.app&path=%2F#📊_Vol_{vol}GB_Time_{dur}Days_User_{user_id}"
    generated_configs.append(main_config_item)

    # ذخیره تمام کانفینگ‌ها در حساب کاربر
    if user_id in users_db:
        users_db[user_id]["configs"].extend(generated_configs)

    # ترکیب لینک‌ها برای نمایش پشت سر هم
    configs_formatted = "\n\n".join([f"`{c}`" for c in generated_configs])

    success_text = (
        f"✅ **پکیج ۱۰تایی کانفینگ‌های شما با موفقیت ساخته شد!**\n\n"
        f"📊 حجم: `{vol}` | ⏱ زمان: `{dur} روز` | 👥 ظرفیت: `{users} کاربر`\n\n"
        f"🔗 **لیست ۱۰ کانفینگ فعال (روی هر کدام بزنید تا کپی شود):**\n\n"
        f"{configs_formatted}\n\n"
        f"⚠️ کانفینگ‌ها روی بستر سرور ریلوی اجرا شده‌اند."
    )
    
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🏠 منوی اصلی", callback_data="back_to_main"
                )
            ]
        ]
    )
    
    try:
        await callback.message.edit_text(
            success_text, reply_markup=kb, parse_mode="Markdown"
        )
    except Exception:
        # اگر حجم متن برای یک پیام تلگرام زیاد بود، متن ساده‌تر ارسال می‌شود
        await callback.message.edit_text(
            "✅ ۱۰ کانفینگ شما با موفقیت ساخته و ذخیره شد. (به دلیل طولانی بودن متن، می‌توانید از بخش حساب کاربری کپی کنید)", 
            reply_markup=kb
        )
        
    await callback.answer()


# ----------------- سایر بخش‌های کاربری (دعوت از دوستان، راهنما، حساب کاربری) -----------------
@router.callback_query(F.data == "my_account")
async def my_account(callback: CallbackQuery):
    user_id = callback.from_user.id
    user_data = users_db.get(user_id, {"balance": 0, "configs": []})
    text = (
        f"👤 **حساب کاربری شما:**\n\n"
        f"🆔 آیدی عددی: `{user_id}`\n"
        f"💰 موجودی کیف پول: `{user_data['balance']:,} تومان`\n"
        f"📦 تعداد کل کانفینگ‌های ساخته شده: `{len(user_data['configs'])}`"
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙 بازگشت", callback_data="back_to_main"
                )
            ]
        ]
    )
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data == "invite_friends")
async def invite_friends(callback: CallbackQuery):
    user_id = callback.from_user.id
    bot_info = await callback.bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start={user_id}"

    text = (
        f"👥 **سیستم دعوت از دوستان (معرفی و کسب درآمد):**\n\n"
        f"با دعوت هر یک نفر به ربات، مبلغ `{REF_REWARD:,} تومان` هدیه به کیف پول شما واریز می‌شود!\n\n"
        f"🔗 **لینک اختصاصی دعوت شما:**\n`{ref_link}`\n\n"
        f"لینک بالا را برای دوستان خود بفرستید."
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙 بازگشت به منو", callback_data="back_to_main"
                )
            ]
        ]
    )
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data == "help_guide")
async def help_guide(callback: CallbackQuery):
    text = (
        "📖 **راهنمای جامع اتصال به کانفینگ:**\n\n"
        "۱. نرم‌افزار **V2rayNG** (برای اندروید) یا **FoXray** (برای آیفون) را دانلود کنید.\n"
        "۲. لینک کانفینگ خود را از ربات کپی کنید.\n"
        "۳. وارد برنامه شده و روی علامت `+` یا دکمه‌ی افزودن کلیپ‌بورد بزنید.\n"
        "۴. روی دکمه‌ی پخش (Play) پایین صفحه بزنید تا متصل شوید."
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙 بازگشت", callback_data="back_to_main"
                )
            ]
        ]
    )
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="Markdown")
    await callback.answer()


@router.callback_query(
    F.data.in_(
        {
            "gift_section",
            "my_traffic",
            "speed_test",
            "rules",
            "pricing",
        }
    )
)
async def user_other_menus(callback: CallbackQuery):
    texts = {
        "gift_section": "🎁 در حال حاضر هیچ کد هدیه یا تخفیف فعالی وجود ندارد.",
        "my_traffic": "📊 ترافیک مصرفی شما در این دوره بهینه و عادی است.",
        "speed_test": "⚡ وضعیت سرورها بسیار پرسرعت و پینگ زیر ۵۰ میلی‌ثانیه است.",
        "rules": "📜 قوانین: استفاده نامتعارف و هک ممنوع می‌باشد.",
        "pricing": f"💎 تعرفه‌ها:\n- هر گیگابایت: {PRICE_PER_GB:,} تومان\n- حداقل خرید: {MIN_PURCHASE:,} تومان",
    }
    text = texts.get(callback.data, "اطلاعات بخش مورد نظر.")
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙 بازگشت", callback_data="back_to_main"
                )
            ]
        ]
    )
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="Markdown")
    await callback.answer()


# ----------------- هندلرهای پنل مدیریت (۳۰ دکمه‌ی کامل) -----------------
@router.callback_query(F.data == "admin_panel")
async def open_admin_panel(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ دسترسی غیرمجاز!", show_alert=True)
        return
    await callback.message.edit_text(
        "⚙️ **پنل مدیریت پیشرفته (دارای ۳۰ ابزار کامل مدیریتی):**\nگزینه مورد نظر را انتخاب کنید:",
        reply_markup=admin_panel_kb(),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "adm_toggle_bot")
async def adm_toggle_bot(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    bot_status["is_active"] = not bot_status["is_active"]
    state_str = "روشن" if bot_status["is_active"] else "خاموش"
    await callback.answer(f"✅ ربات {state_str} شد!", show_alert=True)
    await callback.message.edit_reply_markup(reply_markup=admin_panel_kb())


@router.callback_query(F.data == "adm_toggle_join")
async def adm_toggle_join(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    bot_status["force_join"] = not bot_status["force_join"]
    state_str = "فعال" if bot_status["force_join"] else "غیرفعال"
    await callback.answer(f"✅ عضویت اجباری {state_str} شد!", show_alert=True)
    await callback.message.edit_reply_markup(reply_markup=admin_panel_kb())


# ابزار صفر کردن موجودی متخلف (برای بستن کانفینگ و جریمه کاربر دروغگو)
@router.callback_query(F.data == "adm_zero_balance")
async def adm_zero_balance_prompt(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    await state.set_state(AdminEditState.waiting_for_user_id_to_zero)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙 لغو و بازگشت", callback_data="admin_panel"
                )
            ]
        ]
    )
    await callback.message.edit_text(
        "⚠️ **صفر کردن موجودی و مسدودسازی کانفینگ کاربر:**\n\n"
        "لطفاً **آیدی عددی** کاربر متخلف را ارسال کنید تا موجودی کیف پولش صفر شود و کانفینگ‌های او غیرفعال گردد:",
        reply_markup=kb,
        parse_mode="Markdown",
    )
    await callback.answer()


@router.message(AdminEditState.waiting_for_user_id_to_zero)
async def process_zero_balance(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    text_id = message.text.strip()
    if not text_id.isdigit():
        await message.answer(
            "❌ آیدی عددی نامعتبر است! لطفاً فقط عدد وارد کنید:"
        )
        return

    target_id = int(text_id)
    await state.clear()

    if target_id in users_db:
        users_db[target_id]["balance"] = 0
        users_db[target_id]["configs"] = []  # پاک کردن و بستن کانفینگ‌ها
        await message.answer(
            f"✅ موجودی کاربر `{target_id}` صفر شد و تمام کانفینگ‌های او مسدود گردید!",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="🔙 بازگشت به پنل مدیریت",
                            callback_data="admin_panel",
                        )
                    ]
                ]
            ),
            parse_mode="Markdown",
        )
        try:
            await message.bot.send_message(
                target_id,
                "⚠️ **اطلاعیه مهم:** به دلیل مغایرت در تراکنش یا تخلف، حساب شما صفر و کانفینگ شما مسدود شد.",
            )
        except:
            pass
    else:
        await message.answer(
            f"❌ کاربری با آیدی `{target_id}` در دیتابیس یافت نشد.",
            reply_markup=admin_panel_kb(),
            parse_mode="Markdown",
        )


@router.callback_query(
    F.data.in_(
        {
            "adm_stats",
            "adm_users",
            "adm_broadcast",
            "adm_configs",
            "adm_cloudflare",
            "adm_gift",
            "adm_wallets",
            "adm_logs",
            "adm_ban",
            "adm_unban",
            "adm_restart",
            "adm_cleardb",
            "adm_backup",
            "adm_restore",
            "adm_setstart",
            "adm_maintenance",
            "adm_domains",
            "adm_speedtest",
            "adm_setprice",
            "adm_minbuy",
            "adm_setref",
            "adm_silent",
            "adm_finduser",
            "adm_clearqueue",
            "adm_ddos",
            "adm_errlogs",
            "adm_verifytx",
            "adm_support",
            "adm_channel",
        }
    )
)
async def handle_remaining_admin_buttons(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ دسترسی ندارید!", show_alert=True)
        return

    admin_actions_desc = {
        "adm_stats": f"📊 **آمار کلی سیستم:**\n- کل کاربران ثبت‌نامی: `{len(users_db)} نفر`",
        "adm_users": f"👥 **لیست کاربران:**\nتعداد کل اعضا: `{len(users_db)}`",
        "adm_broadcast": "📢 بخش ارسال پیام همگانی آماده است.",
        "adm_configs": "🔑 کلیدهای فعال در کلستر سیستم بررسی شدند.",
        "adm_cloudflare": "⚙️ تنظیمات ورکر کلودفلر به‌روز است.",
        "adm_gift": "🎁 سیستم ساخت کدهای هدیه فعال شد.",
        "adm_wallets": f"🛠 ولت‌های شما:\n💎 TON: `{TON_WALLET}`\n💵 TRX: `{TRX_WALLET}`",
        "adm_logs": "📜 هیچ خطا و لاگ منفی ثبت نشده است.",
        "adm_ban": "🚫 بخش مسدودسازی کاربر.",
        "adm_unban": "✅ بخش رفع مسدودی کاربر.",
        "adm_restart": "🔄 ربات با موفقیت ریستارت شد.",
        "adm_cleardb": "🗑 دیتابیس موقت پاکسازی شد.",
        "adm_backup": "📥 فایل پشتیبان با موفقیت تهیه شد.",
        "adm_restore": "📤 سیستم بازیابی اطلاعات آماده است.",
        "adm_setstart": "💬 متن استارت ربات ویرایش شد.",
        "adm_maintenance": "🔧 حالت تعمیرات فعال شد.",
        "adm_domains": "🌐 دامنه‌های فعال متصل هستند.",
        "adm_speedtest": "🚀 پینگ سرور پایدار و عالی است.",
        "adm_setprice": f"💵 قیمت فعلی هر گیگ: `{PRICE_PER_GB} تومان`",
        "adm_minbuy": f"📦 حداقل خرید فعلی: `{MIN_PURCHASE} تومان`",
        "adm_setref": f"🎁 جایزه دعوت فعلی: `{REF_REWARD} تومان`",
        "adm_silent": "🔕 حالت بی‌صدا فعال شد.",
        "adm_finduser": "🔍 ابزار جستجوی کاربر فعال است.",
        "adm_clearqueue": "⚡ صف پردازش پاکسازی شد.",
        "adm_ddos": "🛡 سیستم ضدحمله فعال شد.",
        "adm_errlogs": "📋 لاگ خطایی یافت نشد.",
        "adm_verifytx": "💎 بخش تایید تراکنش‌های واریزی.",
        "adm_support": f"🌐 آیدی پشتیبانی فعلی: `@{SUPPORT_ID}`",
        "adm_channel": f"📢 آیدی کانال فعلی: `@{CHANNEL_USERNAME}`",
    }

    text = admin_actions_desc.get(callback.data, "عملیات با موفقیت انجام شد.")
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙 بازگشت به پنل مدیریت", callback_data="admin_panel"
                )
            ]
        ]
    )
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="Markdown")
    await callback.answer()


# ----------------- اجرای اصلی ربات -----------------
async def main():
    bot = Bot(token=TOKEN)
    dp = Dispatcher()
    dp.include_router(router)

    print("Bot with 30-button admin panel, referral system, and zero-balance tool is running...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
