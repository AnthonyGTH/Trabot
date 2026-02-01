"""Telegram command handlers."""

import asyncio
from typing import Any, Dict

from telegram import Update
from telegram.ext import ContextTypes

from bot.ai.query_parser import parse_search_query
from bot.handlers.formatters import (
    build_delete_keyboard,
    build_offer_keyboard,
    format_offer_message,
    format_status_message,
    get_offer_image_url,
)
from bot.models import SearchConfig
from bot.services import search_manager
from bot.services.flight_search import run_search
from config.settings import settings


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Hola. Envía /search seguido de tu búsqueda en lenguaje natural.\n"
        "Ejemplo: /search vuelo a japon desde CDMX, días 8 feb para regresar el 14 feb\n\n"
        "/mysearches - Ver búsquedas activas\n"
        "/remove - Eliminar una búsqueda"
    )


async def cmd_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (update.message.text or "").strip()
    if text.startswith("/search"):
        text = text[7:].strip().strip('"\'')
    if not text:
        await update.message.reply_text("Escribe tu búsqueda. Ej: /search vuelo a japon desde CDMX, 8 feb ida, 14 feb vuelta")
        return

    msg = await update.message.reply_text("Extrayendo información...")
    config = await parse_search_query(text)

    if config.needs_clarification and config.clarification_question:
        await msg.edit_text(config.clarification_question)
        return

    search_id, err = search_manager.add_search(update.effective_chat.id, config)
    if err:
        await msg.edit_text(err)
        return

    await msg.edit_text(f"Buscando vuelos: {config.to_summary()}...")

    try:
        result = await run_search(config)
    except Exception:
        await msg.edit_text("Error al buscar. Revisa la configuración de las APIs.")
        search_manager.remove_search(update.effective_chat.id, search_id)
        return

    deal_offers = result.get("deal_offers", [])
    total = result.get("total_found", 0)
    from_cron = False

    status_text = format_status_message(config, len(deal_offers), total, from_cron)
    await msg.edit_text(
        status_text,
        reply_markup=build_delete_keyboard(search_id),
    )

    for offer in deal_offers[:10]:
        offer_text = format_offer_message(offer, config)
        kb = build_offer_keyboard(offer, config)
        img_url = get_offer_image_url(offer, config)
        try:
            if img_url:
                await update.message.reply_photo(
                    photo=img_url,
                    caption=offer_text,
                    reply_markup=kb,
                    parse_mode=None,
                )
            else:
                await update.message.reply_text(offer_text, reply_markup=kb)
        except Exception:
            await update.message.reply_text(offer_text, reply_markup=kb)
        await asyncio.sleep(0.5)


async def cmd_mysearches(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    searches = search_manager.list_searches(chat_id)
    if not searches:
        await update.message.reply_text("No tienes búsquedas activas.")
        return

    lines = []
    for sid, cfg, created in searches:
        lines.append(f"• {sid}: {cfg.to_summary()}")
    text = "Búsquedas activas:\n\n" + "\n".join(lines)
    text += "\n\nUsa /remove para eliminar una."
    await update.message.reply_text(text)


async def cmd_remove(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    args = (context.args or [])
    if args:
        sid = args[0]
        if search_manager.remove_search(chat_id, sid):
            await update.message.reply_text(f"Búsqueda {sid} eliminada.")
        else:
            await update.message.reply_text("No se encontró esa búsqueda.")
        return

    searches = search_manager.list_searches(chat_id)
    if not searches:
        await update.message.reply_text("No tienes búsquedas activas.")
        return

    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"Eliminar {sid}: {cfg.to_summary()[:20]}...", callback_data=f"remove:{sid}")]
        for sid, cfg, _ in searches[:5]
    ])
    await update.message.reply_text("Selecciona la búsqueda a eliminar:", reply_markup=kb)


async def callback_remove(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = (query.data or "").strip()
    if not data.startswith("remove:"):
        return
    search_id = data[7:].strip()
    chat_id = query.message.chat_id if query.message else 0
    if search_manager.remove_search(chat_id, search_id):
        await query.edit_message_text(f"Búsqueda {search_id} eliminada.")
    else:
        await query.edit_message_text("No se pudo eliminar.")
