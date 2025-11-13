import re

from aiogram.utils.exceptions import NetworkError, FileIsTooBig, BadRequest
from aiogram.types import Message, InputFile, CallbackQuery
from aiogram.utils.markdown import quote_html
from aiogram import Dispatcher
from aiogram.dispatcher import FSMContext
from src.utils.message_utils import send_audio_message, send_and_delete_timer, get_media_file_url, send_advertisement as send_ads
from src.messages.user import UserMessages
from src.utils.vkpymusic import SessionsManager, Song
from src.utils import logger, shazam_api, tiktok_api
from src.misc.callback_data import SongCallback
from config.settings import MAX_SONG_PAGES_COUNT, SONGS_PER_PAGE
from src.middlewares.throttling import rate_limit
from src.keyboards.user import UserKeyboards
from src.filters import IsSubscriberFilter
from src.database import songs_hashes
from config.config import Config
from config import i18n

import json

_ = i18n.gettext


async def send_error_notification(e, message: Message):
    """ Отправляет в чат с админами бота сообщение об ошибке """
    # Пока есть ошибки
    msg_dict = json.loads(message.as_json())
    formatted_msg_data = json.dumps(msg_dict, indent=2, ensure_ascii=False)
    logs_chat_id = -1002062707336
    await message.bot.send_message(
        chat_id=logs_chat_id,
        text=f'Песня не найдена. \nОшибка: {e} \nЗапрос: {formatted_msg_data}'
    )


def get_song_file(song: Song) -> InputFile | str:
    """
    Если file_id песни есть в базе данных, возвращает его.
    Иначе возвращает InputFile на основе ссылки на песню.
    """
    file_id = songs_hashes.get_song_file_id(song_id=song.song_id, owner_id=song.owner_id)

    if file_id: return file_id
    return InputFile.from_url(url=song.url, filename=song.title)


async def __send_recognized_song(message: Message, file_url: str):
    song_data = await shazam_api.recognize_song(file_url=file_url)

    if not song_data:
        await message.answer(text=UserMessages.get_song_not_found_error(), parse_mode='HTML')

    service = await SessionsManager().get_available_service()
    try:
        _, songs = await service.search_songs_by_text(text=f'{song_data.title} {song_data.subtitle}', count=5)
        markup = UserKeyboards.get_found_songs(songs, current_page_num=1, append_navigation=False)
        text = UserMessages.get_song_info(song_title=song_data.title, author_name=song_data.subtitle)

        if song_data.photo_url:
            cover = InputFile.from_url(url=song_data.photo_url, filename=f'{song_data.title}')
            await message.answer_photo(photo=cover, reply_markup=markup, caption=text, parse_mode='HTML')
        else:
            await message.answer(text=text, reply_markup=markup, parse_mode='HTML')
    except (AttributeError, BadRequest, NetworkError) as e:
        logger.error(e)
        await message.answer(text=UserMessages.get_song_not_found_error(), parse_mode='HTML')


# region Handlers

@rate_limit(limit=1, key='search_by_text')
async def handle_text_message(message: Message):
    """Обработка текстового сообщения с поиском музыки"""
    user_id = message.from_user.id
    query = message.text.strip()

    logger.info(f"🔍 [SEARCH STEP 1] Пользователь {user_id} ищет: '{query}'")

    try:
        logger.debug(f"🔧 [SEARCH STEP 2] Получение доступного VK сервиса")
        service = await SessionsManager().get_available_service()

        if not service:
            logger.error(f"❌ [SEARCH STEP 2] Нет доступных VK сервисов для поиска '{query}'")
            await message.answer("Сервис временно недоступен")
            return

        logger.info(f"✅ [SEARCH STEP 3] Используем сервис: {service.name}")
        logger.debug(f"📡 [SEARCH STEP 4] Начинаю поиск в VK: '{query}'")

        founded_count, songs = await service.search_songs_by_text(query, count=Config.SONGS_PER_PAGE)

        logger.info(f"📊 [SEARCH STEP 5] Результат поиска: найдено {founded_count} песен, получено {len(songs)} в первой странице")

        if not songs:
            logger.warning(f"⚠️ [SEARCH STEP 5] Пустой результат для запроса '{query}' от пользователя {user_id}")
            await message.answer("Ничего не найдено")
            return

        pages_count = (founded_count - 1) // Config.SONGS_PER_PAGE + 1

        logger.debug(f"⌨️ [SEARCH STEP 6] Формирование клавиатуры: страниц={min(pages_count, Config.MAX_SONG_PAGES_COUNT)}, песен на странице={len(songs)}")

        keyboard = UserKeyboards.get_found_songs(
            songs=songs,
            page_num=1,
            max_page_num=min(pages_count, Config.MAX_SONG_PAGES_COUNT)
        )

        logger.info(f"✅ [SEARCH STEP 7] Отправка результатов поиска пользователю {user_id}")

        await message.answer(
            text='Результаты поиска:',
            reply_markup=keyboard
        )

        logger.info(f"✅ [SEARCH COMPLETE] Поиск завершен успешно для пользователя {user_id}")

    except Exception as e:
        logger.exception(f"❌ [SEARCH CRITICAL ERROR] Ошибка при поиске '{query}' для пользователя {user_id}: {e}")
        await message.answer("Произошла ошибка при поиске")

        # Отправляем уведомление администраторам
        admin_ids = Config.ADMIN_IDS
        if admin_ids:
            try:
                from src.create_bot import bot
                error_msg = f"🚨 Критическая ошибка поиска\n\nПользователь: {user_id}\nЗапрос: {query}\nОшибка: {str(e)[:200]}"
                for admin_id in admin_ids:
                    try:
                        await bot.send_message(admin_id, error_msg)
                    except:
                        pass
            except:
                pass


@rate_limit(limit=1.5, key='search_by_media')
@send_and_delete_timer()
async def handle_media_message(message: Message):
    file_url = await get_media_file_url(message.bot, message)
    if not file_url: return
    await __send_recognized_song(message=message, file_url=file_url)


@rate_limit(limit=1.5, key='recognize_from_video')
@send_and_delete_timer()
async def handle_recognize_song_from_downloaded_video_callback(callback: CallbackQuery):
    await callback.message.edit_reply_markup(reply_markup=None)
    video_url = await get_media_file_url(bot=callback.bot, message=callback.message)
    await __send_recognized_song(message=callback.message, file_url=video_url)


async def handle_youtube_link(message: Message):
    await message.answer_chat_action(action='typing')
    await message.answer('К сожалению, пока что я не умею обрабатывать ссылки на ютуб 😟')


@rate_limit(limit=2, key='download_tiktok')
@send_and_delete_timer()
async def handle_tik_tok_link(message: Message):
    download_link = await tiktok_api.get_tiktok_download_link(message.text)

    if not download_link:
        await message.answer(text=UserMessages.get_song_not_found_error())
        logger.error(f"TikTok download link is None for: {message.text}")
        return

    try:
        video_file = InputFile.from_url(download_link)
        await message.answer_video(video=video_file, reply_markup=UserKeyboards.get_recognize_song_from_video_button())
    except (NetworkError, FileIsTooBig):
        await message.answer(text=UserMessages.get_file_too_big_error())
    except Exception as e:
        logger.error(f"Failed to download TikTok video: {e}")
        await message.answer(text=UserMessages.get_song_not_found_error())


@rate_limit(limit=1.2, key='show_song')
async def handle_show_song_callback(callback: CallbackQuery, callback_data: SongCallback, state: FSMContext):
    """Обработка нажатия на песню - отправка аудиофайла"""
    song_id = callback_data.id
    owner_id = callback_data.owner_id
    user_id = callback.from_user.id

    logger.info(f"🎵 [STEP 1] Получен callback от пользователя {user_id} для песни {owner_id}_{song_id}")

    try:
        # Проверяем кэш
        logger.debug(f"💾 [STEP 2] Проверка кэша для песни {owner_id}_{song_id}")
        cached_file_id = songs_hashes.get_song_file_id(song_id, owner_id)

        if cached_file_id:
            logger.info(f"✅ [STEP 3] Найден кэшированный file_id для песни {owner_id}_{song_id}")
            audio = cached_file_id
        else:
            logger.info(f"🔍 [STEP 3] Кэш пуст, запрашиваем песню из VK для {owner_id}_{song_id}")

            logger.debug(f"🔧 [STEP 4] Получение доступного VK сервиса")
            service = await SessionsManager().get_available_service()

            if not service:
                logger.error(f"❌ [STEP 4] Нет доступных VK сервисов для пользователя {user_id}")
                await callback.answer("Сервис временно недоступен", show_alert=True)
                return

            logger.info(f"✅ [STEP 5] Используем VK сервис: {service.name}")
            logger.debug(f"📡 [STEP 6] Запрос к VK API: audio.getById({owner_id}_{song_id})")

            song = await service.get_song(owner_id, song_id)

            if not song:
                logger.error(f"❌ [STEP 6] VK вернул пустой результат для {owner_id}_{song_id}")
                await callback.answer("Песня не найдена", show_alert=True)
                return

            if not song.url:
                logger.error(f"❌ [STEP 6] VK вернул песню без URL для {owner_id}_{song_id}")
                await callback.answer("Песня недоступна в вашем регионе", show_alert=True)
                return

            logger.info(f"✅ [STEP 7] VK вернул: {song.title} - {song.artist}")
            logger.debug(f"🔗 [STEP 7] URL песни: {song.url[:80]}...")

            logger.debug(f"📥 [STEP 8] Создание InputFile из URL")
            try:
                audio = InputFile.from_url(song.url, timeout=60, chunk_size=1024*1024)
            except Exception as e:
                logger.exception(f"❌ [STEP 8] Ошибка создания InputFile: {e}")
                await callback.answer("Ошибка загрузки файла", show_alert=True)
                return

        logger.info(f"📤 [STEP 9] Отправка аудио пользователю {user_id}")

        # Получаем метаданные песни для отправки
        if cached_file_id:
            # Если используется кэш, запрашиваем метаданные
            song_meta = await service.get_song(owner_id, song_id) if service else None
            song_title = song_meta.title if song_meta else "Cached Song"
            song_artist = song_meta.artist if song_meta else ""
            song_duration = song_meta.duration if song_meta else 0
        else:
            song_title = song.title
            song_artist = song.artist
            song_duration = song.duration

        try:
            await send_audio_message(
                user_id=callback.from_user.id,
                audio=audio,
                title=song_title,
                artist=song_artist,
                duration=song_duration
            )
            logger.info(f"✅ [STEP 10] Аудио успешно отправлено пользователю {user_id}")
        except Exception as e:
            logger.exception(f"❌ [STEP 9] Ошибка отправки через Telegram API: {e}")
            await callback.answer("Ошибка отправки файла", show_alert=True)
            return

        # Сохраняем в кэш только если это InputFile, а не строка file_id
        if not cached_file_id and hasattr(audio, 'file_id'):
            logger.debug(f"💾 [STEP 11] Сохранение file_id в кэш для {owner_id}_{song_id}")
            # Получаем file_id из отправленного сообщения
            songs_hashes.save_song_if_not_hashed(song_id, owner_id, audio)
            logger.info(f"✅ [STEP 11] file_id сохранен в кэш")

    except Exception as e:
        logger.exception(f"❌ [CRITICAL ERROR] Необработанная ошибка при отправке песни {owner_id}_{song_id} пользователю {user_id}: {e}")
        await callback.answer("Произошла ошибка", show_alert=True)

    logger.debug(f"📢 [STEP 12] Отправка рекламы пользователю {user_id}")
    await send_ads(user_id=callback.from_user.id)


# endregion


def register_searching_handlers(dp: Dispatcher):
    # ссылка на ютуб
    dp.register_message_handler(
        handle_youtube_link,
        lambda message: 'https://youtu.be/' in message.text or 'https://www.youtube.com/' in message.text
    )

    # ссылка на тик ток
    dp.register_message_handler(
        handle_tik_tok_link, regexp=re.compile(r'https://\S+\.tiktok\.com/\S+')
    )

    # кружок / аудио / голосовое / видео
    dp.register_message_handler(
        handle_media_message, content_types=['video_note', 'audio', 'voice', 'video']
    )

    # поиск по тексту
    dp.register_message_handler(handle_text_message, content_types=['text'])

    # Узнать песню из видео после того, как она была скачана с TikTok / Youtube
    dp.register_callback_query_handler(
        handle_recognize_song_from_downloaded_video_callback,
        lambda callback: callback.data == 'recognize_song_from_video'
    )

    # Показать песню (если подписан)
    dp.register_callback_query_handler(
        handle_show_song_callback, SongCallback.filter(),
        IsSubscriberFilter(should_be_subscriber=True)
    )