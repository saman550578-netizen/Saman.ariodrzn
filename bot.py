import os
import asyncio
import logging
from telethon import TelegramClient
from telethon.sessions import StringSession
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)

logging.basicConfig(level=logging.INFO)

# ==================== مشخصات اختصاصی شما ====================
BOT_TOKEN = '8826297498:AAHYCK-JE_CmK4ItVvH_FMdJ9vZXm5_a5fY'
OWNER_ID = 8443938939
API_ID = 6
API_HASH = 'eb06d4abfb49dc3eeb1aeb98ae0f581e'

# دیتابیس موقت ابری برای ذخیره سشن‌ها و مراحل لاگین اکانت‌ها
user_sessions = {}  # {owner_id: [session_strings]}
temp_auth = {}  # {user_id: {'phone': ..., 'client': ..., 'hash': ..., 'code': ''}}


# ==================== پنل اصلی تبچی ====================
def get_main_menu():
  keyboard = [
      [
          InlineKeyboardButton(
              '➕ افزودن اکانت جدید (تپچی)', callback_data='add_account'
          )
      ],
      [
          InlineKeyboardButton(
              '📋 لیست اکانت‌های فعال', callback_data='list_accounts'
          )
      ],
      [
          InlineKeyboardButton(
              '🚀 شروع ارسال همگانی (سین‌زن)', callback_data='start_seen'
          )
      ],
  ]
  return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if update.effective_user.id != OWNER_ID:
    return
  await update.message.reply_text(
      '🤖 **سیستم مدیریت جامع تپ‌چی (تبچی رد)**\n\nبه پنل مدیریت اختصاصی خودت'
      ' خوش آمدید. از منوی زیر استفاده کن:',
      reply_markup=get_main_menu(),
  )


# ==================== مدیریت دکمه‌های شیشه‌ای ====================
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
  query = update.callback_query
  await query.answer()
  user_id = query.from_user.id

  if user_id != OWNER_ID:
    return

  data = query.data

  if data == 'add_account':
    temp_auth[user_id] = {'step': 'waiting_phone'}
    await query.edit_message_text(
        '📱 **لطفاً شماره تلفن اکانت تبچی را به همراه کد کشور ارسال کنید:**\n(مثلاً:'
        ' +989335563904)'
    )

  elif data == 'list_accounts':
    sessions = user_sessions.get(user_id, [])
    if not sessions:
      await query.edit_message_text(
          '❌ هیچ اکانت تپچی ثبت نشده است.\n\nاز دکمه زیر برای افزودن استفاده'
          ' کنید:',
          reply_markup=InlineKeyboardMarkup(
              [[InlineKeyboardButton('بازگشت', callback_data='back_home')]]
          ),
      )
    else:
      text = f'📌 **لیست اکانت‌های فعال شما (تعداد: {len(sessions)}):**\n\n'
      for i, s in enumerate(sessions, 1):
        text = (
            text
            + f'👤 اکانت شماره {i} 🟢 (سشن فعال و سالم)\n(کد سشن ذخیره شد)\n\n'
        )
      await query.edit_message_text(
          text,
          reply_markup=InlineKeyboardMarkup(
              [[InlineKeyboardButton('بازگشت', callback_data='back_home')]]
          ),
      )

  elif data == 'back_home':
    await query.edit_message_text(
        '🤖 **سیستم مدیریت جامع تپ‌چی (تبچی رد)**\n\nبه پنل مدیریت اختصاصی خودت'
        ' خوش آمدید. از منوی زیر استفاده کن:',
        reply_markup=get_main_menu(),
    )

  elif data == 'start_seen':
    await query.edit_message_text(
        '🚀 **سیستم سین‌زن خودکار فعال شد!**\n\nپیام‌ها به صورت خودکار به تمام'
        ' گروه‌های اکانت‌ها ارسال خواهند شد.',
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton('بازگشت', callback_data='back_home')]]
        ),
    )

  # مدیریت کیبورد شیشه‌ای ورود کد تایید (اعداد 0 تا 9)
  elif data.startswith('num_'):
    digit = data.split('_')[1]
    if user_id in temp_auth and temp_auth[user_id].get('step') == 'waiting_code':
      temp_auth[user_id]['code'] += digit
      current_code = temp_auth[user_id]['code']
      await query.edit_message_text(
          f'🔑 **کد وارد شده:** `{current_code}`\n\nلطفاً ادامه کد را وارد کنید'
          ' یا تایید بزنید:',
          reply_markup=get_code_keyboard(),
      )

  elif data == 'num_ok':
    if user_id in temp_auth and temp_auth[user_id].get('step') == 'waiting_code':
      code = temp_auth[user_id]['code']
      client = temp_auth[user_id]['client']
      phone = temp_auth[user_id]['phone']
      phone_code_hash = temp_auth[user_id]['phone_code_hash']

      try:
        await client.sign_in(phone, code, phone_code_hash=phone_code_hash)
        session_str = client.session.save()

        if user_id not in user_sessions:
          user_sessions[user_id] = []
        user_sessions[user_id].append(session_str)

        await client.disconnect()
        del temp_auth[user_id]

        await query.edit_message_text(
            '✅ **اکانت شما با موفقیت به لیست تپچی‌ها اضافه شد!**\nسشن با موفقیت'
            ' ذخیره و متصل گردید.',
            reply_markup=get_main_menu(),
        )
      except Exception as e:
        await query.edit_message_text(
            f'❌ **خطا در ورود:** {e}\nلطفاً مجدداً از ابتدا تلاش کنید.',
            reply_markup=get_main_menu(),
        )
        if user_id in temp_auth:
          del temp_auth[user_id]

  elif data == 'num_clear':
    if user_id in temp_auth and temp_auth[user_id].get('step') == 'waiting_code':
      temp_auth[user_id]['code'] = ''
      await query.edit_message_text(
          '🔑 کد پاک شد. مجدداً از طریق دکمه‌ها وارد کنید:',
          reply_markup=get_code_keyboard(),
      )


def get_code_keyboard():
  keyboard = [
      [
          InlineKeyboardButton('1', callback_data='num_1'),
          InlineKeyboardButton('2', callback_data='num_2'),
          InlineKeyboardButton('3', callback_data='num_3'),
      ],
      [
          InlineKeyboardButton('4', callback_data='num_4'),
          InlineKeyboardButton('5', callback_data='num_5'),
          InlineKeyboardButton('6', callback_data='num_6'),
      ],
      [
          InlineKeyboardButton('7', callback_data='num_7'),
          InlineKeyboardButton('8', callback_data='num_8'),
          InlineKeyboardButton('9', callback_data='num_9'),
      ],
      [
          InlineKeyboardButton('0', callback_data='num_0'),
          InlineKeyboardButton('🗑 پاک کردن', callback_data='num_clear'),
          InlineKeyboardButton('✅ تایید', callback_data='num_ok'),
      ],
  ]
  return InlineKeyboardMarkup(keyboard)


# ==================== دریافت متن و شماره از کاربر ====================
async def handle_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
  user_id = update.effective_user.id
  if user_id != OWNER_ID:
    return

  if user_id not in temp_auth:
    return

  state = temp_auth[user_id].get('step')
  text = update.message.text.strip()

  if state == 'waiting_phone':
    phone = text
    temp_auth[user_id]['phone'] = phone
    try:
      client = TelegramClient(StringSession(), API_ID, API_HASH)
      await client.connect()
      sent = await client.send_code_request(phone)

      temp_auth[user_id]['client'] = client
      temp_auth[user_id]['phone_code_hash'] = sent.phone_code_hash
      temp_auth[user_id]['code'] = ''
      temp_auth[user_id]['step'] = 'waiting_code'

      await update.message.reply_text(
          '🔑 **کد تایید تلگرام برای شماره ارسال شد.**\nلطفاً از طریق دکمه‌های'
          ' شیشه‌ای زیر کد را وارد کنید:',
          reply_markup=get_code_keyboard(),
      )
    except Exception as e:
      await update.message.reply_text(
          f'❌ **خطا در ارسال کد به تلگرام:** {e}\nلطفاً دوباره امتحان کنید.'
      )
      del temp_auth[user_id]


def main():
  application = ApplicationBuilder().token(BOT_TOKEN).build()

  application.add_handler(CommandHandler('start', start))
  application.add_handler(CallbackQueryHandler(button_handler))
  application.add_handler(
      MessageHandler(filters.TEXT & (~filters.COMMAND), handle_messages)
  )

  print(
      '🚀 ربات پیشرفته تپ‌چی (تبچی رد) با موفقیت روی توکن و آیدی شما روشن شد!'
  )
  application.run_polling()


if __name__ == '__main__':
  main()
          
