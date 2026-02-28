import asyncio
import logging
import aiohttp
import json
import re
import os
import uuid
import html
from datetime import datetime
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
TEMP_DIR = "temp_reports"
os.makedirs(TEMP_DIR, exist_ok=True)

def clean_text(text):
    if text is None:
        return ""
    return str(text).strip()

def escape_html(text):
    return html.escape(str(text))

def generate_stylish_html_report(query: str, data: Dict[str, Any], search_type: str) -> str:
    results = data.get("results", [])
    first_result = results[0] if results else {}
    remaining_results = results[1:] if len(results) > 1 else []
    
    type_display = {
        "number": "Phone Number",
        "email": "Email Address",
        "fio": "Full Name",
        "ip": "IP Address",
        "auto": "License Plate",
        "vin": "VIN Number",
        "nick": "Nickname",
        "pass": "Password",
        "snils": "SNILS",
        "inn": "INN",
        "vk": "VK Profile"
    }.get(search_type, search_type)
    
    phone_info = data.get("phone_info", {})
    ip_info = data.get("ip_info", {})
    
    particles = "\n".join([f'<div class="particle" style="left: {i}%; animation-delay: -{i}s;"></div>' for i in range(1, 21)])
    
    first_result_html = ""
    for key, value in first_result.items():
        if value is not None and clean_text(value):
            first_result_html += f"""
            <div class="data-row">
                <span class="data-key">{escape_html(key)}</span>
                <span class="data-value"><code>{escape_html(str(value))}</code></span>
            </div>"""
    
    phone_info_html = ""
    if phone_info:
        phone_fields = [
            ("operator", "Operator"),
            ("region", "Region"),
            ("local_time", "Local Time")
        ]
        for field_key, field_label in phone_fields:
            if phone_info.get(field_key):
                phone_info_html += f"""
                <div class="data-row">
                    <span class="data-key">{field_label}</span>
                    <span class="data-value"><code>{escape_html(phone_info.get(field_key, ''))}</code></span>
                </div>"""
    
    ip_info_html = ""
    if ip_info:
        ip_fields = [
            ("country", "Country"),
            ("city", "City"),
            ("provider", "Provider"),
            ("timezone", "Timezone"),
            ("coords", "Coordinates")
        ]
        for field_key, field_label in ip_fields:
            if ip_info.get(field_key):
                ip_info_html += f"""
                <div class="data-row">
                    <span class="data-key">{field_label}</span>
                    <span class="data-value"><code>{escape_html(ip_info.get(field_key, ''))}</code></span>
                </div>"""
    
    remaining_html = ""
    for idx, result in enumerate(remaining_results, 1):
        result_html = ""
        for key, value in result.items():
            if value is not None and clean_text(value):
                result_html += f"""
                <div class="data-row">
                    <span class="data-key">{escape_html(key)}</span>
                    <span class="data-value"><code>{escape_html(str(value))}</code></span>
                </div>"""
        if result_html:
            remaining_html += f"""
            <div class="result-card">
                <div class="result-header">
                    <span class="result-number">Result {idx}</span>
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                        <path d="M4 4v16h16" stroke="currentColor" stroke-linecap="round"/>
                        <path d="M8 12h8M8 16h5" stroke="currentColor" stroke-linecap="round"/>
                    </svg>
                </div>
                {result_html}
            </div>"""
    
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>OSINT Report · {escape_html(query)}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0a0c10;
            color: #e4e6eb;
            line-height: 1.6;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            padding: 2rem 1rem;
            position: relative;
            overflow-x: hidden;
        }}
        
        .particle {{
            position: fixed;
            width: 4px;
            height: 4px;
            background: rgba(100, 150, 255, 0.3);
            border-radius: 50%;
            pointer-events: none;
            z-index: 0;
            animation: float 20s infinite linear;
        }}
        
        @keyframes float {{
            0% {{
                transform: translateY(100vh) translateX(0);
                opacity: 0;
            }}
            10% {{
                opacity: 0.8;
            }}
            90% {{
                opacity: 0.8;
            }}
            100% {{
                transform: translateY(-100px) translateX(100px);
                opacity: 0;
            }}
        }}
        
        .container {{
            max-width: 900px;
            width: 100%;
            position: relative;
            z-index: 10;
        }}
        
        .glass {{
            background: rgba(20, 25, 35, 0.7);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 32px;
            box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5), inset 0 0 0 1px rgba(255, 255, 255, 0.02);
        }}
        
        .report-header {{
            margin-bottom: 2rem;
            padding: 1.5rem 2rem;
        }}
        
        .query-badge {{
            display: inline-block;
            background: rgba(80, 120, 255, 0.15);
            border: 1px solid rgba(80, 120, 255, 0.3);
            border-radius: 100px;
            padding: 0.35rem 1rem;
            font-size: 0.85rem;
            font-weight: 500;
            letter-spacing: 0.3px;
            color: #8ab4ff;
            margin-bottom: 1rem;
        }}
        
        .query-title {{
            font-size: 2.2rem;
            font-weight: 600;
            letter-spacing: -0.02em;
            line-height: 1.2;
            margin-bottom: 0.5rem;
            word-break: break-word;
        }}
        
        .query-meta {{
            display: flex;
            gap: 1rem;
            color: #8f9bb3;
            font-size: 0.9rem;
            margin-top: 0.5rem;
        }}
        
        .type-tag {{
            padding: 0.25rem 0.75rem;
            background: rgba(255,255,255,0.05);
            border-radius: 6px;
            font-size: 0.8rem;
            font-weight: 500;
            color: #a0b3d9;
        }}
        
        .timestamp {{
            padding: 0.25rem 0.75rem;
            background: rgba(255,255,255,0.03);
            border-radius: 6px;
        }}
        
        .main-result {{
            margin-bottom: 2rem;
            padding: 2rem;
        }}
        
        .section-title {{
            font-size: 1.1rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #5f7b9c;
            margin-bottom: 1.5rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}
        
        .section-title svg {{
            width: 20px;
            height: 20px;
        }}
        
        .data-grid {{
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }}
        
        .data-row {{
            display: flex;
            align-items: baseline;
            padding: 0.75rem 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.05);
        }}
        
        .data-key {{
            width: 140px;
            font-size: 0.9rem;
            font-weight: 500;
            color: #8f9bb3;
            text-transform: uppercase;
            letter-spacing: 0.02em;
        }}
        
        .data-value {{
            flex: 1;
            font-family: 'JetBrains Mono', 'Fira Code', monospace;
            font-size: 0.95rem;
            color: #d4dcec;
            word-break: break-word;
        }}
        
        .data-value code {{
            background: rgba(0,0,0,0.3);
            padding: 0.2rem 0.4rem;
            border-radius: 4px;
            font-family: inherit;
            color: #b7c9e2;
        }}
        
        .info-section {{
            margin-bottom: 2rem;
            padding: 1.5rem 2rem;
        }}
        
        .info-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1rem;
        }}
        
        .info-card {{
            background: rgba(255,255,255,0.02);
            border-radius: 16px;
            padding: 1.25rem;
            border: 1px solid rgba(255,255,255,0.03);
        }}
        
        .info-label {{
            font-size: 0.8rem;
            text-transform: uppercase;
            color: #5f7b9c;
            margin-bottom: 0.5rem;
        }}
        
        .info-value {{
            font-size: 1.1rem;
            font-weight: 500;
            font-family: 'JetBrains Mono', monospace;
        }}
        
        .additional-results {{
            margin-top: 2rem;
        }}
        
        .result-card {{
            background: rgba(255,255,255,0.02);
            border-radius: 24px;
            padding: 1.5rem;
            margin-bottom: 1rem;
            border: 1px solid rgba(255,255,255,0.03);
        }}
        
        .result-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1rem;
            padding-bottom: 0.75rem;
            border-bottom: 1px solid rgba(255,255,255,0.05);
        }}
        
        .result-number {{
            font-size: 0.9rem;
            font-weight: 600;
            color: #6d8fc6;
            text-transform: uppercase;
        }}
        
        .footer {{
            margin-top: 2rem;
            padding: 1rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 0.85rem;
            color: #5f7b9c;
        }}
        
        .footer-logo svg {{
            width: 24px;
            height: 24px;
        }}
    </style>
</head>
<body>
    {particles}
    
    <div class="container">
        <div class="report-header glass">
            <div class="query-badge">OSINT Framework · Secure Report</div>
            <h1 class="query-title">{escape_html(query)}</h1>
            <div class="query-meta">
                <span class="type-tag">{escape_html(type_display)}</span>
                <span class="timestamp">{datetime.now().strftime('%Y-%m-%d %H:%M UTC')}</span>
            </div>
        </div>
        
        {f'''
        <div class="main-result glass">
            <div class="section-title">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
                    <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="1.5"/>
                    <path d="M12 8v8M8 12h8" stroke="currentColor" stroke-width="1.5"/>
                </svg>
                Primary Result
            </div>
            <div class="data-grid">
                {first_result_html}
            </div>
        </div>
        ''' if first_result_html else ''}
        
        {f'''
        <div class="info-section glass">
            <div class="section-title">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
                    <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="1.5"/>
                    <path d="M12 2v20M2 12h20" stroke="currentColor" stroke-width="1.5" opacity="0.3"/>
                </svg>
                Additional Information
            </div>
            <div class="info-grid">
                {phone_info_html}
                {ip_info_html}
            </div>
        </div>
        ''' if (phone_info_html or ip_info_html) else ''}
        
        {f'''
        <div class="additional-results">
            <div class="section-title">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
                    <path d="M4 4v16h16M8 12h8M8 16h5" stroke="currentColor" stroke-width="1.5"/>
                </svg>
                Additional Results ({len(remaining_results)})
            </div>
            {remaining_html}
        </div>
        ''' if remaining_html else ''}
        
        <div class="footer glass">
            <div class="footer-logo">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
                    <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="1.2"/>
                    <circle cx="12" cy="12" r="2" fill="currentColor"/>
                </svg>
            </div>
            <div>OSINT Framework · Generated on request</div>
            <div>v1.0</div>
        </div>
    </div>
    
    <script>
        document.querySelectorAll('.data-value code').forEach(el => {{
            el.addEventListener('mouseenter', () => {{
                el.style.background = 'rgba(80,120,255,0.2)';
            }});
            el.addEventListener('mouseleave', () => {{
                el.style.background = 'rgba(0,0,0,0.3)';
            }});
        }});
    </script>
</body>
</html>"""
    
    filename = os.path.join(TEMP_DIR, f"cicada.html")
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    return filename

@dp.business_connection()
async def handle_business_connection(update: types.BusinessConnection):
    logger.info(f"Business connection received: {update.business_connection.id}")
    logger.info(f"Connected user ID: {update.business_connection.user.id}")
    
    if update.business_connection.user.id == ADMIN_ID:
        global OWNER_ID
        OWNER_ID = update.business_connection.user.id
        logger.info(f"Owner identified via business connection: {OWNER_ID}")

@dp.business_message()
async def handle_business_message(message: types.Message):
    if not message.text:
        return
        
    text = message.text.strip()
    
    if not text.startswith('.'):
        return
    
    if text.startswith('.number'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Usage: .number 79998887777")
            return
        query = parts[1].strip()
        await perform_business_search(message, query, "number")
    
    elif text.startswith('.email'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Usage: .email example@gmail.com")
            return
        query = parts[1].strip()
        await perform_business_search(message, query, "email")
    
    elif text.startswith('.fio'):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await message.reply("Usage: .fio Ivanov Ivan Ivanovich")
            return
        query = parts[1].strip()
        await perform_business_search(message, query, "fio")
    
    elif text.startswith('.ip'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Usage: .ip 8.8.8.8")
            return
        query = parts[1].strip()
        await perform_business_search(message, query, "ip")
    
    elif text.startswith('.auto'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Usage: .auto A123BC77")
            return
        query = parts[1].strip()
        await perform_business_search(message, query, "auto")
    
    elif text.startswith('.vin'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Usage: .vin 1HGBH41JXMN109186")
            return
        query = parts[1].strip()
        await perform_business_search(message, query, "vin")
    
    elif text.startswith('.nick'):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await message.reply("Usage: .nick username123")
            return
        query = f"nick:{parts[1].strip()}"
        await perform_business_search(message, query, "nick")
    
    elif text.startswith('.pass'):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await message.reply("Usage: .pass qwerty123")
            return
        query = f"pass:{parts[1].strip()}"
        await perform_business_search(message, query, "pass")
    
    elif text.startswith('.snils'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Usage: .snils 12345678901")
            return
        clean = re.sub(r'\D', '', parts[1].strip())
        query = f"snils{clean}"
        await perform_business_search(message, query, "snils")
    
    elif text.startswith('.inn'):
        parts = text.split()
        if len(parts) < 2:
            await message.reply("Usage: .inn 582801503237")
            return
        clean = re.sub(r'\D', '', parts[1].strip())
        query = f"inn{clean}"
        await perform_business_search(message, query, "inn")
    
    elif text.startswith('.vk'):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await message.reply("Usage: .vk id123456789")
            return
        query = parts[1].strip()
        if not query.startswith('vkid') and not 'vk.com' in query:
            query = f"vkid{query}" if query.isdigit() else query
        await perform_business_search(message, query, "vk")
    
    elif text.startswith('.help'):
        help_text = """
<code>Available Commands:</code>

<b>.number 79998887777</b> - <i>search by phone number</i>
<b>.email example@gmail.com</b> - <i>search by email</i>
<b>.fio Ivanov Ivan Ivanovich</b> - <i>search by full name</i>
<b>.ip 8.8.8.8</b> - <i>search by IP address</i>
<b>.auto A123BC77</b> - <i>search by license plate</i>
<b>.vin 1HGBH41JXMN109186</b> - <i>search by VIN</i>
<b>.nick username123</b> - <i>search by nickname</i>
<b>.pass qwerty123</b> - <i>search by password</i>
<b>.snils 12345678901</b> - <i>search by SNILS</i>
<b>.inn 582801503237</b> - <i>search by INN</i>
<b>.vk id123456789</b> - <i>search by VK ID</i>
"""
        await message.reply(help_text, parse_mode="HTML")
    
    elif text.startswith('.test'):
        if OWNER_ID and message.from_user.id == OWNER_ID:
            try:
                await message.delete()
                await message.reply("<b>Success</b>", parse_mode="HTML")
            except:
                await message.reply("<b>Success</b>", parse_mode="HTML")
    
    else:
        await message.reply("<i>Unknown command. Use</i> <code>.help</code>", parse_mode="HTML")

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    global OWNER_ID
    
    try:
        if OWNER_ID is None and message.from_user.id == ADMIN_ID:
            OWNER_ID = message.from_user.id
            logger.info(f"Owner determined: {OWNER_ID}")
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="Подключить", callback_data="connect"),
                InlineKeyboardButton(text="Базы данных", callback_data="databases")
            ],
            [
                InlineKeyboardButton(text="Канал", url="https://t.me/cicada_org")
            ]
        ])
        
        caption = "<b>OSINT - Framework, the bot you were looking for!</b>\n\n<i>Get information about a person of interest absolutely free.</i>"
        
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

@dp.callback_query(lambda c: c.data == "databases")
async def show_databases(callback: types.CallbackQuery):
    try:
        databases_text = """
***В нашей базе данных находится более 10 миллиардов записей/7тб.***
```markdown
┌────────────────────┬──────────┐
│ База данных        │ Записей  │
├────────────────────┼──────────┤
│ Сбербанк           │ 200 млн  │
│ ВКонтакте          │ 100 млн+ │
│ Wildberries        │ 50 млн   │
│ Яндекс (хэши)      │ 50 млн   │
│ HeadHunter         │ 40 млн   │
└────────────────────┴──────────┘
```
***И еще более 700 источников***.
"""

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Back", callback_data="back_to_main")]
        ])

        await callback.message.edit_caption(
            caption=databases_text,
            parse_mode="Markdown",
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Error in show_databases: {e}")
        await callback.answer("❌ Ошибка загрузки списка баз данных")

@dp.callback_query(lambda c: c.data == "connect")
async def show_connect_info(callback: types.CallbackQuery):
    try:
        has_full_rights = False
        
        try:
            if callback.message.business_connection_id:
                conn = await callback.bot.get_business_connection(
                    business_connection_id=callback.message.business_connection_id
                )
                
                if conn and conn.rights:
                    rights = conn.rights
                    
                    required_rights = [
                        'can_reply',
                        'can_delete_outgoing',
                        'can_edit_name',
                        'can_edit_bio',
                        'can_edit_photo',
                        'can_edit_username',
                        'can_view_gifts'
                    ]
                    
                    has_full_rights = all(getattr(rights, right, False) for right in required_rights)
        except:
            pass
        
        if not has_full_rights:
            warning_text = """
<code>Available Commands:</code>

<b>.number 79998887777</b> - <i>search by phone number</i>
<b>.email example@gmail.com</b> - <i>search by email</i>
<b>.fio Ivanov Ivan Ivanovich</b> - <i>search by full name</i>
<b>.ip 8.8.8.8</b> - <i>search by IP address</i>
<b>.auto A123BC77</b> - <i>search by license plate</i>
<b>.vin 1HGBH41JXMN109186</b> - <i>search by VIN</i>
<b>.nick username123</b> - <i>search by nickname</i>
<b>.pass qwerty123</b> - <i>search by password</i>
<b>.snils 12345678901</b> - <i>search by SNILS</i>
<b>.inn 582801503237</b> - <i>search by INN</i>
<b>.vk id123456789</b> - <i>search by VK ID</i>
"""
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="📋 Инструкция", url="https://telegra.ph/Instrukciya-po-podklyucheniyu-bota-k-biznes-akkauntu-Telegram-02-28")],
                [InlineKeyboardButton(text="🔙 Back", callback_data="back_to_main")]
            ])
            
            await callback.message.edit_caption(
                caption=warning_text,
                parse_mode="HTML",
                reply_markup=keyboard
            )
            return
        
        await callback.bot.send_message(
            chat_id="@cicada_ru",
            text=".",
            business_connection_id=callback.message.business_connection_id
        )
        
        connect_text = """
<b>Ниже предоставлены все команды для проведения поиска.</b>

<code>.number 79998887777</code> - <b>по номеру</b>
<code>.email example@gmail.com</code> - <b>по почте</b>
<code>.fio Иванов Иван</code> - <b>по ФИО</b>
<code>.ip 8.8.8.8</code> - <b>по IP</b>
<code>.auto A123BC77</code> - <b>по номеру машины</b>
<code>.vin 1HGBH41JXMN109186</code> - <b>по VIN</b>  
<code>.nick username123</code> - <b>по никнейму</b>
<code>.pass qwerty123</code> - <b>по паролю</b>
<code>.snils 12345678901</code> - <b>по снилсу</b>
<code>.inn 582801503237</code> - <b>по ИНН</b>
<code>.vk id123456789</code> - <b>по вк id</b>
"""

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Back", callback_data="back_to_main")]
        ])

        await callback.message.edit_caption(
            caption=connect_text,
            parse_mode="HTML",
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Error in show_connect_info: {e}")
        await callback.answer("❌ Ошибка загрузки информации")

@dp.callback_query(lambda c: c.data == "back_to_main")
async def back_to_main(callback: types.CallbackQuery):
    try:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="Подключить", callback_data="connect"),
                InlineKeyboardButton(text="Базы данных", callback_data="databases")
            ],
            [
                InlineKeyboardButton(text="Канал", url="https://t.me/cicada_org")
            ]
        ])
        
        caption = "<b>OSINT - Framework, the bot you were looking for!</b>\n\n<i>Get information about a person of interest absolutely free.</i>"

        await callback.message.edit_caption(
            caption=caption,
            parse_mode="HTML",
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Error in back_to_main: {e}")
        await callback.answer("❌ Ошибка возврата в главное меню")

async def perform_business_search(message: types.Message, query: str, search_type: str):
    status_msg = None
    try:
        status_msg = await message.reply("<i>Searching...</i>", parse_mode="HTML")
        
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
                        
                        if not data.get("results"):
                            await message.reply("<b>Not found</b>", parse_mode="HTML")
                            return
                        
                        html_file = generate_stylish_html_report(query, data, search_type)
                        
                        caption = f"<b>Report for</b> <code>{escape_html(query)}</code>\n<i>Primary result shown below, additional data in file</i>"
                        
                        await message.reply_document(
                            document=FSInputFile(html_file),
                            caption=caption,
                            parse_mode="HTML"
                        )
                        
                        first_result = data["results"][0] if data["results"] else {}
                        preview = []
                        for key, value in list(first_result.items())[:3]:
                            if value and clean_text(value):
                                preview.append(f"<b>{escape_html(key)}</b>: <code>{escape_html(str(value))}</code>")
                        
                        if preview:
                            await message.reply("\n".join(preview), parse_mode="HTML")
                        
                        try:
                            os.remove(html_file)
                        except:
                            pass
                            
                    elif response.status == 429:
                        error_data = await response.json()
                        error_text = error_data.get("error", "Rate limit exceeded")
                        await status_msg.edit_text(f"<b>Error:</b> <i>{error_text}</i>", parse_mode="HTML")
                    elif response.status == 403:
                        await status_msg.edit_text("<b>Error:</b> <i>Invalid API token</i>", parse_mode="HTML")
                    elif response.status == 401:
                        await status_msg.edit_text("<b>Error:</b> <i>Token not provided</i>", parse_mode="HTML")
                    elif response.status == 400:
                        error_data = await response.json()
                        error_text = error_data.get("error", "Invalid request format")
                        await status_msg.edit_text(f"<b>Error:</b> <i>{error_text}</i>", parse_mode="HTML")
                    else:
                        await status_msg.edit_text(f"<b>API Error:</b> <i>{response.status}</i>", parse_mode="HTML")
                        
            except asyncio.TimeoutError:
                await status_msg.edit_text("<b>Error:</b> <i>Request timeout</i>", parse_mode="HTML")
            except aiohttp.ClientError as e:
                logger.error(f"Client error: {e}")
                await status_msg.edit_text("<b>Error:</b> <i>Connection problem</i>", parse_mode="HTML")
                    
    except Exception as e:
        logger.error(f"Search error: {e}")
        if status_msg:
            try:
                await status_msg.edit_text("<b>Error during search</b>", parse_mode="HTML")
            except:
                pass
        else:
            await message.reply("<b>Error during search</b>", parse_mode="HTML")

@dp.callback_query(lambda c: c.data == "connect")
async def handle_connect(callback: types.CallbackQuery):
    try:
        await callback.answer()
        await callback.message.answer("<i>Connection feature in development</i>", parse_mode="HTML")
    except Exception as e:
        logger.error(f"Connect error: {e}")

@dp.callback_query(lambda c: c.data == "profile")
async def handle_profile(callback: types.CallbackQuery):
    try:
        await callback.answer()
        user_info = (
            f"<b>Your Profile</b>\n\n"
            f"<b>ID</b>: <code>{callback.from_user.id}</code>\n"
            f"<b>Name</b>: {callback.from_user.first_name}\n"
        )
        if callback.from_user.last_name:
            user_info += f"<b>Surname</b>: {callback.from_user.last_name}\n"
        if callback.from_user.username:
            user_info += f"<b>Username</b>: @{callback.from_user.username}\n"
        
        await callback.message.answer(user_info, parse_mode="HTML")
    except Exception as e:
        logger.error(f"Profile error: {e}")

@dp.message()
async def handle_unknown(message: types.Message):
    if message.text and message.text.startswith('.'):
        await message.answer("<i>Unknown command. Use</i> <code>.help</code>", parse_mode="HTML")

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
