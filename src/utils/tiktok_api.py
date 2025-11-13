import aiohttp
from bs4 import BeautifulSoup
from src.utils import logger
import asyncio


async def get_tiktok_download_link(link: str) -> str | None:
    """Получение ссылки на скачивание TikTok видео через SnapTik.app"""
    logger.info(f"🎬 Получение TikTok видео: {link}")

    try:
        url = "https://snaptik.app/abc2.php"
        data = {
            "url": link,
            "lang": "ru"
        }

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://snaptik.app/',
            'Origin': 'https://snaptik.app'
        }

        logger.debug(f"📡 POST запрос к SnapTik.app")

        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, data=data, headers=headers) as response:
                if response.status != 200:
                    logger.error(f"❌ SnapTik вернул статус {response.status}")
                    return None

                html = await response.text()
                logger.debug(f"📥 Получен HTML, длина: {len(html)} символов")

                # Парсинг HTML
                soup = BeautifulSoup(html, 'html.parser')

                # Ищем ссылку на скачивание (без водяного знака)
                download_links = soup.find_all('a', {'class': 'download-file'})

                if not download_links:
                    logger.debug(f"⚠️ Не найдены ссылки с классом 'download-file', ищем альтернативно")
                    # Альтернативный поиск
                    download_links = soup.find_all('a', href=lambda x: x and ('download' in x.lower() or 'tiktok' in x.lower()))

                if download_links:
                    download_url = download_links[0].get('href')
                    logger.info(f"✅ Найдена ссылка на скачивание: {download_url[:80]}...")
                    return download_url

                logger.warning(f"⚠️ Не найдены ссылки в HTML snippet: {html[:300]}...")
                return None

    except asyncio.TimeoutError:
        logger.error(f"⏱️ Таймаут при запросе к SnapTik для {link}")
        return None
    except Exception as e:
        logger.exception(f"❌ Ошибка при получении TikTok ссылки для {link}: {e}")
        return None