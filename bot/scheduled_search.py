"""Script run by cron to process active searches and send results to Telegram."""

import asyncio
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from telegram import Bot
from config.settings import settings

from bot.handlers.formatters import (
    build_delete_keyboard,
    build_offer_keyboard,
    format_offer_message,
    format_status_message,
    get_offer_image_url,
)
from bot.services import search_manager
from bot.services.flight_search import run_search


async def send_search_results(chat_id: int, search_id: str, result: dict) -> None:
    """Send status message + findings to chat."""
    if not settings.TELEGRAM_BOT_TOKEN:
        return
    bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
    config = result["config"]
    deal_offers = result.get("deal_offers", [])
    total = result.get("total_found", 0)

    status_text = format_status_message(config, len(deal_offers), total, from_cron=True)
    await bot.send_message(
        chat_id=chat_id,
        text=status_text,
        reply_markup=build_delete_keyboard(search_id),
    )

    for offer in deal_offers[:10]:
        offer_text = format_offer_message(offer, config)
        kb = build_offer_keyboard(offer, config)
        img_url = get_offer_image_url(offer, config)
        try:
            if img_url:
                await bot.send_photo(
                    chat_id=chat_id,
                    photo=img_url,
                    caption=offer_text,
                    reply_markup=kb,
                )
            else:
                await bot.send_message(
                    chat_id=chat_id,
                    text=offer_text,
                    reply_markup=kb,
                )
        except Exception:
            await bot.send_message(chat_id=chat_id, text=offer_text, reply_markup=kb)
        await asyncio.sleep(0.5)


async def main() -> None:
    if not settings.TELEGRAM_BOT_TOKEN:
        print("TELEGRAM_BOT_TOKEN not set")
        sys.exit(1)

    searches = search_manager.get_all_active_searches_for_cron()
    if not searches:
        print("No active searches")
        return

    print(f"Processing {len(searches)} active searches...")
    for chat_id, search_id, config in searches:
        try:
            result = await run_search(config)
            await send_search_results(chat_id, search_id, result)
            print(f"Sent results for {search_id} to chat {chat_id}")
        except Exception as e:
            print(f"Error processing {search_id}: {e}")
        await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(main())
