import asyncio
import socket
from typing import List

import aiohttp
from loguru import logger

from src.utils.vkpymusic.models.Song import Song
from src.utils.vkpymusic.models.Playlist import Playlist
from .CaptchaDecoder import BaseCaptchaDecoder
from .user_agents import get_vk_user_agent


class Session:
    def __init__(self, name: str, token_for_audio: str, captcha_decoder: BaseCaptchaDecoder):
        self.name = name
        self.__token = token_for_audio
        self.captcha_decoder = captcha_decoder

    ##########################
    # COMMON REQUEST FOR AUDIO
    async def __get_response_content(self, method: str, params: dict) -> dict:
        """Базовый запрос к VK Audio API"""
        url = f"https://api.vk.com/method/audio.{method}"

        params['access_token'] = self.__token
        params['v'] = '5.131'

        headers = {
            'User-Agent': get_vk_user_agent()
        }

        logger.debug(f"📡 [{self.name}] HTTP POST: {url}")

        try:
            # Принудительно используем IPv4 для избежания таймаутов
            connector = aiohttp.TCPConnector(family=socket.AF_INET, ssl=False)

            async with aiohttp.ClientSession(connector=connector, timeout=aiohttp.ClientTimeout(total=30)) as session:
                async with session.post(url, data=params, headers=headers) as response:
                    if response.status != 200:
                        logger.error(f"❌ [{self.name}] VK API вернул статус {response.status}")
                        return {'error': {'error_msg': f'HTTP {response.status}'}}

                    data = await response.json()

                    # Обработка капчи
                    if 'error' in data and data['error'].get('error_code') == 14:
                        logger.warning(f"🔐 [{self.name}] Требуется решение капчи")

                        captcha_sid = data['error']['captcha_sid']
                        captcha_img = data['error']['captcha_img']

                        if not self.captcha_decoder:
                            logger.error(f"❌ [{self.name}] Капча нужна, но декодер не настроен!")
                            return data

                        logger.debug(f"🔓 [{self.name}] Отправка капчи на решение")
                        captcha_key = await self.captcha_decoder.get_captcha_key(captcha_img)
                        logger.debug(f"✅ [{self.name}] Капча решена: {captcha_key}")

                        params['captcha_sid'] = captcha_sid
                        params['captcha_key'] = captcha_key

                        async with session.post(url, data=params, headers=headers) as retry_response:
                            data = await retry_response.json()
                            logger.info(f"✅ [{self.name}] Запрос повторен с капчей")

                    if 'error' in data:
                        logger.error(f"❌ [{self.name}] VK API ошибка: {data['error']}")

                    return data

        except asyncio.TimeoutError:
            logger.error(f"⏱️ [{self.name}] Таймаут при запросе к VK API")
            return {'error': {'error_msg': 'Request timeout'}}
        except Exception as e:
            logger.exception(f"❌ [{self.name}] Сетевая ошибка при запросе к VK: {e}")
            return {'error': {'error_msg': str(e)}}

    ##############
    # ANY REQUESTS

    async def __get(
        self,
        owner_id: int,
        count: int = 100,
        offset: int = 0,
        playlist_id: int or None = None,
        access_key: str or None = None,
    ) -> dict:
        params = {
            "owner_id": owner_id,
            "count": count,
            "offset": offset
        }
        if playlist_id:
            params.update(album_id=playlist_id, access_key=access_key)
        return await self.__get_response_content("get", params)

    async def __search(self, params: dict) -> dict:
        """
        Поиск песен по тексту.
        """
        logger.debug(f"📡 [{self.name}] Отправка запроса к audio.search")
        response = await self.__get_response_content("search", params)
        logger.debug(f"📥 [{self.name}] VK API Response: {str(response)[:200]}...")
        return response

    ############
    # CONVERTERS

    @staticmethod
    def __fetch_songs_from_response(response_content: dict) -> tuple[int, List[Song]]:
        try:
            items = response_content["response"]["items"]
            results_count = response_content["response"]["count"]
        except (KeyError, TypeError):
            items = response_content["response"]
            results_count = len(items)

        songs = [Song.from_json(item) for item in items]
        return results_count, songs

    @staticmethod
    def __fetch_playlists_from_response(response_content: dict) -> List[Playlist]:
        try:
            items = response_content["response"]["items"]
        except (KeyError, TypeError):
            items = response_content["response"]

        playlists: list[Playlist] = [Playlist.from_json(item) for item in items]
        return playlists

    ##############
    # MAIN METHODS

    # region SONGS

    async def get_song(self, owner_id: int, audio_id: int) -> Song | None:
        """Получение конкретной песни"""
        logger.debug(f"🎵 [{self.name}] Запрос песни: {owner_id}_{audio_id}")

        params = {
            'audios': f"{owner_id}_{audio_id}"
        }

        logger.debug(f"📡 [{self.name}] Отправка запроса к audio.getById")
        response = await self.__get_response_content(method='getById', params=params)

        logger.debug(f"📥 [{self.name}] VK Response: {str(response)[:150]}...")

        results_count, songs = self.__fetch_songs_from_response(response)

        if songs:
            logger.info(f"✅ [{self.name}] Получена песня: {songs[0].title} - {songs[0].artist}")
            if songs[0].url:
                logger.debug(f"🔗 [{self.name}] URL: {songs[0].url[:80]}...")
            else:
                logger.warning(f"⚠️ [{self.name}] Песня без URL!")
        else:
            logger.warning(f"⚠️ [{self.name}] Песня {owner_id}_{audio_id} не найдена. Ответ: {response}")

        return songs[0] if songs else None

    async def get_profile_songs(
            self, user_id: int, count: int = 8, offset: int = 0
    ) -> tuple[int, List[Song]]:
        """
        Поиск песен по owner/user id.
        """
        user_id = int(user_id)

        try:
            response = await self.__get(user_id, count, offset)
            results_count, songs = self.__fetch_songs_from_response(response)
            logger.info(f"✅ [{self.name}] Получено {results_count} песен пользователя {user_id} (показано {len(songs)})")
        except Exception as e:
            logger.exception(f"❌ [{self.name}] Ошибка при получении песен пользователя {user_id}: {e}")
            return 0, []
        else:
            return results_count, songs

    async def search_songs_by_text(self, text: str, count: int = 8, offset: int = 0) -> tuple[int, List[Song]]:
        """
        Поиск песен по тексту.
        """
        logger.info(f"🔍 [{self.name}] Начинаю поиск песен: '{text}', count={count}, offset={offset}")
        try:
            params = {
                "q": text,
                "count": count,
                "offset": offset,
                "sort": 2,  # сортировка - по популярности
            }
            response = await self.__search(params)
            results_count, songs = self.__fetch_songs_from_response(response)

            logger.info(f"✅ [{self.name}] Поиск '{text}': Найдено {results_count} песен, извлечено {len(songs)} объектов")
        except KeyError as e:
            logger.error(f"❌ [{self.name}] Ошибка структуры ответа при поиске '{text}': {e}")
            logger.debug(f"Response: {response}")
            return 0, []
        except Exception as e:
            logger.exception(f"❌ [{self.name}] Неожиданная ошибка при поиске '{text}': {e}")
            return 0, []

        if not results_count or len(songs) == 0:
            logger.warning(f"⚠️ [{self.name}] Поиск '{text}' не дал результатов")
            return 0, []
        else:
            return results_count, songs

    async def get_playlist_songs(
            self,
            owner_id: int,
            playlist_id: int,
            access_key: str,
            count: int = 8,
            offset: int = 0,
    ) -> List[Song]:
        logger.debug(f"🎵 [{self.name}] Запрос песен из плейлиста: owner={owner_id}, playlist={playlist_id}, offset={offset}")
        try:
            response = await self.__get(
                owner_id=owner_id, playlist_id=playlist_id,
                access_key=access_key,
                count=count, offset=offset
            )
            results_count, songs = self.__fetch_songs_from_response(response)
            logger.info(f"✅ [{self.name}] Получено {len(songs)} песен из плейлиста {playlist_id} (всего {results_count})")
        except Exception as e:
            logger.exception(f"❌ [{self.name}] Ошибка при получении песен из плейлиста {playlist_id}: {e}")
            return []
        else:
            return songs

    async def get_profile_playlists(
            self, user_id: int, count: int = 50, offset: int = 0
    ) -> tuple[int, List[Playlist]]:
        """
        Поиск плейлистов по owner/user id.
        """
        params = {
            "owner_id": user_id,
            "count": count,
            "offset": offset,
        }
        logger.debug(f"📋 [{self.name}] Запрос плейлистов пользователя: {user_id}, offset={offset}")
        try:
            content = await self.__get_response_content(method="getPlaylists", params=params)
            results_count, playlists = self.__fetch_playlists_from_response(response_content=content)
            logger.info(f"✅ [{self.name}] Получено {len(playlists)} плейлистов пользователя {user_id} (всего {results_count})")
        except Exception as e:
            logger.exception(f"❌ [{self.name}] Ошибка при получении плейлистов пользователя {user_id}: {e}")
            return 0, []
        else:
            return results_count, playlists