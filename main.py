import asyncio
import logging
import aiohttp
import json
import re
from typing import Optional, Dict, Any, List
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest, TelegramForbiddenError
import sys
from urllib.parse import quote

TOKEN = "8720944712:AAG3l5YTYyIMo1KD8e6n3_Ac8ZV7Dh6SxuY"
ADMIN_ID = 87560475
API_TOKEN = "0jv8SQHONMpyRmyRKImo8jT1d4AYqsNu"
API_BASE_URL = "https://api.depsearch.sbs"

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

bot = Bot(token=TOKEN)
dp = Dispatcher()

OWNER_ID = None

def clean_text(text):
    if text is None:
        return ""
    return str(text).strip()

@dp.business_connection()
async def handle_business_connection(update: types.BusinessConnection):
    """Обработчик подключения бизнес-аккаунта"""
    logger.info(f"Business connection received: {update.business_connection.id}")
    logger.info(f"Connected user ID: {update.business_connection.user.id}")
    
    if update.business_connection.user.id == ADMIN_ID:
        global OWNER_ID
        OWNER_ID = update.business_connection.user.id
        logger.info(f"✅ Owner identified via business connection: {OWNER_ID}")

@dp.business_message()
async def handle_business_message(message: types.Message):
    """Обработчик сообщений в бизнес-чатах (от имени аккаунта)"""
    if not message.text:
        return
        
    text = message.text.strip()
    
    if not text.startswith('.'):
        return
    
    if text.startswith('.number'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Использование: .number 79998887777")
            return
        query = parts[1].strip()
        await perform_business_search(message, query, "number")
    
    elif text.startswith('.email'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Использование: .email example@gmail.com")
            return
        query = parts[1].strip()
        await perform_business_search(message, query, "email")
    
    elif text.startswith('.fio'):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await message.reply("Использование: .fio Иванов Иван Иванович")
            return
        query = parts[1].strip()
        await perform_business_search(message, query, "fio")
    
    elif text.startswith('.ip'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Использование: .ip 8.8.8.8")
            return
        query = parts[1].strip()
        await perform_business_search(message, query, "ip")
    
    elif text.startswith('.auto'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Использование: .auto A123BC77")
            return
        query = parts[1].strip()
        await perform_business_search(message, query, "auto")
    
    elif text.startswith('.vin'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Использование: .vin 1HGBH41JXMN109186")
            return
        query = parts[1].strip()
        await perform_business_search(message, query, "vin")
    
    elif text.startswith('.nick'):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await message.reply("Использование: .nick username123")
            return
        query = f"nick:{parts[1].strip()}"
        await perform_business_search(message, query, "nick")
    
    elif text.startswith('.pass'):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await message.reply("Использование: .pass qwerty123")
            return
        query = f"pass:{parts[1].strip()}"
        await perform_business_search(message, query, "pass")
    
    elif text.startswith('.snils'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Использование: .snils 12345678901")
            return
        clean = re.sub(r'\D', '', parts[1].strip())
        query = f"snils{clean}"
        await perform_business_search(message, query, "snils")
    
    elif text.startswith('.inn'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Использование: .inn 582801503237")
            return
        clean = re.sub(r'\D', '', parts[1].strip())
        query = f"inn{clean}"
        await perform_business_search(message, query, "inn")
    
    elif text.startswith('.vk'):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await message.reply("Использование: .vk id123456789")
            return
        query = parts[1].strip()
        if not query.startswith('vkid') and not 'vk.com' in query:
            query = f"vkid{query}" if query.isdigit() else query
        await perform_business_search(message, query, "vk")
    
    elif text.startswith('.help'):
        help_text = """
Доступные команды:

.number 79998887777 - поиск по номеру телефона
.email example@gmail.com - поиск по email
.fio Иванов Иван Иванович - поиск по ФИО
.ip 8.8.8.8 - поиск по IP адресу
.auto A123BC77 - поиск по госномеру
.vin 1HGBH41JXMN109186 - поиск по VIN
.nick username123 - поиск по никнейму
.pass qwerty123 - поиск по паролю
.snils 12345678901 - поиск по СНИЛС
.inn 582801503237 - поиск по ИНН
.vk id123456789 - поиск по VK ID
"""
        await message.reply(help_text)
    
    elif text.startswith('.test'):
        if OWNER_ID and message.from_user.id == OWNER_ID:
            try:
                await message.delete()
                await message.reply("Успешно")
            except:
                await message.reply("Успешно")
    
    else:
        await message.reply("Неизвестная команда. Используйте .help")

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    """Обычный обработчик для личных сообщений с ботом"""
    global OWNER_ID
    
    try:
        if OWNER_ID is None and message.from_user.id == ADMIN_ID:
            OWNER_ID = message.from_user.id
            logger.info(f"Владелец определен: {OWNER_ID}")
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="Подключить", callback_data="connect"),
                InlineKeyboardButton(text="Базы данных", callback_data="databases")
            ],
            [
                InlineKeyboardButton(text="Профиль", callback_data="profile"),
                InlineKeyboardButton(text="Канал", url="https://t.me/cicada_org")
            ]
        ])
        
        caption = "<b>OSINT - Framework, бот который вы искали!\n\nПолучайте информацию о личности которая вам интересна абсолютно бесплатно.</b>"
        
        try:
            gif_file = FSInputFile("osint.gif")
            await message.answer_animation(
                animation=gif_file,
                caption=caption,
                parse_mode="HTML",
                reply_markup=keyboard
            )
        except FileNotFoundError:
            await message.answer(caption, parse_mode="HTML", reply_markup=keyboard)
            
    except Exception as e:
        logger.error(f"Start error: {e}")

async def perform_business_search(message: types.Message, query: str, search_type: str):
    """Поиск с отправкой через бизнес-подключение"""
    status_msg = None
    try:
        status_msg = await message.reply("Поиск...")
        
        async with aiohttp.ClientSession() as session:
            encoded_query = quote(query)
            url = f"{API_BASE_URL}/quest={encoded_query}&token={API_TOKEN}"
            
            logger.info(f"Request URL: {url}")
            
            try:
                async with session.get(url, timeout=30) as response:
                    logger.info(f"Response status: {response.status}")
                    
                    if response.status == 200:
                        data = await response.json()
                        try:
                            await status_msg.delete()
                        except:
                            pass
                        await format_and_send_business_results(message, query, data, search_type)
                    elif response.status == 429:
                        error_data = await response.json()
                        error_text = error_data.get("error", "Лимит запросов")
                        await status_msg.edit_text(f"Ошибка: {error_text}")
                    elif response.status == 403:
                        await status_msg.edit_text("Ошибка: Неверный токен API (403)")
                    elif response.status == 401:
                        await status_msg.edit_text("Ошибка: Токен не передан (401)")
                    elif response.status == 400:
                        error_data = await response.json()
                        error_text = error_data.get("error", "Неверный формат запроса")
                        await status_msg.edit_text(f"Ошибка: {error_text}")
                    else:
                        await status_msg.edit_text(f"Ошибка API: {response.status}")
                        
            except asyncio.TimeoutError:
                await status_msg.edit_text("Ошибка: Превышено время ожидания")
            except aiohttp.ClientError as e:
                logger.error(f"Client error: {e}")
                await status_msg.edit_text("Ошибка: Проблема с соединением")
                    
    except Exception as e:
        logger.error(f"Search error: {e}")
        if status_msg:
            try:
                await status_msg.edit_text("Ошибка при выполнении поиска")
            except:
                pass
        else:
            await message.reply("Ошибка при выполнении поиска")

async def format_and_send_business_results(message: types.Message, query: str, data: Dict[str, Any], search_type: str):
    """Форматирование и отправка результатов через бизнес-подключение"""
    try:
        if "results" not in data or not data["results"]:
            await message.reply("Ничего не найдено")
            return
        
        results = data["results"]
        if len(results) > 2:
            results = results[:2]
        
        output = []
        
        type_display = {
            "number": "number",
            "email": "email",
            "fio": "name",
            "ip": "IP",
            "auto": "auto",
            "vin": "VIN",
            "nick": "nickname",
            "pass": "password",
            "snils": "SNILS",
            "inn": "INN",
            "vk": "VK"
        }.get(search_type, search_type)
        
        output.append(f"Information by {type_display}: {query}")
        
        if "phone_info" in data:
            phone_info = data["phone_info"]
            if phone_info.get('operator'):
                output.append(f"├─<b>Operator</b>: <code>{clean_text(phone_info.get('operator'))}</code>.")
            if phone_info.get('region'):
                output.append(f"├─<b>Region</b>: <code>{clean_text(phone_info.get('region'))}</code>.")
            if phone_info.get('local_time'):
                output.append(f"├─<b>Local time</b>: <code>{clean_text(phone_info.get('local_time'))}</code>.")
        
        if "ip_info" in data:
            ip_info = data["ip_info"]
            if ip_info.get('country'):
                output.append(f"├─<b>Country</b>: <code>{clean_text(ip_info.get('country'))}</code>.")
            if ip_info.get('city'):
                output.append(f"├─<b>City</b>: <code>{clean_text(ip_info.get('city'))}</code>.")
            if ip_info.get('provider'):
                output.append(f"├─<b>Provider</b>: <code>{clean_text(ip_info.get('provider'))}</code>.")
            if ip_info.get('timezone'):
                output.append(f"├─<b>Timezone</b>: <code>{clean_text(ip_info.get('timezone'))}</code>.")
            if ip_info.get('coords'):
                output.append(f"├─<b>Coordinates</b>: <code>{clean_text(ip_info.get('coords'))}</code>.")
        
        for i, result in enumerate(results):
            if i > 0:
                output.append("")
            
            for key, value in result.items():
                if value is not None and clean_text(value):
                    output.append(f"├─<b>{clean_text(key)}</b>: <code>{clean_text(value)}</code>.")
        
        if output:
            if len(output) > 1:
                last_line = output[-1]
                if last_line.startswith("├─"):
                    output[-1] = "└─" + last_line[2:]
            
            formatted = "\n".join(output)
            
            if len(formatted) > 4000:
                formatted = formatted[:4000] + "..."
            
            await message.reply(formatted, parse_mode="HTML")
        
    except Exception as e:
        logger.error(f"Format error: {e}")
        await message.reply("Ошибка форматирования результатов")

@dp.callback_query()
async def handle_callbacks(callback: types.CallbackQuery):
    try:
        await callback.answer()
        
        if callback.data == "connect":
            await callback.message.answer("Функция подключения в разработке")
        elif callback.data == "databases":
            await callback.message.answer("Используйте команды поиска")
        elif callback.data == "profile":
            user_info = (
                f"Ваш профиль\n\n"
                f"ID: {callback.from_user.id}\n"
                f"Имя: {callback.from_user.first_name}\n"
            )
            if callback.from_user.last_name:
                user_info += f"Фамилия: {callback.from_user.last_name}\n"
            if callback.from_user.username:
                user_info += f"Username: @{callback.from_user.username}\n"
            
            await callback.message.answer(user_info)
            
    except Exception as e:
        logger.error(f"Callback error: {e}")

async def main():
    try:
        logger.info("Запуск бота...")
        
        bot_info = await bot.get_me()
        logger.info(f"Бот: @{bot_info.username}")
        logger.info("✅ Бот запущен в Business Mode")
        logger.info("Ожидание подключения бизнес-аккаунта...")
        
        await dp.start_polling(bot)
    except KeyboardInterrupt:
        logger.info("Бот остановлен")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())