#!/usr/bin/env python3
"""Build a self-contained AI Mindset Wrapped page."""

import argparse
import base64
from datetime import date, timedelta
import hashlib
import html
import json
import math
from pathlib import Path
import re
import sys

from collect import project_letter, write_private


__version__ = '0.8.0'

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
PALETTE = ('#D92027', '#7BE8BC', '#FFC46B', '#B4A3FF', '#67D4FF', '#F986B6', '#C9E46D', '#F2A08B')
LOCAL_URL = re.compile(r"url\(['\"]?((?:fonts|cursor)/[\w.-]+)['\"]?\)")
SCRIPT = re.compile(r'<script src="([\w.-]+)"></script>')
THEME_STYLES = {'dark': 'aim', 'paper': 'paper'}
STYLE_ACCENTS = {'terminal': '#7CFFB2', 'blue': '#9fdcff', 'native': '#78cff0', 'classic': '#D92027'}
STYLES = ('classic', 'terminal', 'native', 'aim', 'blue', 'paper')
PROFILES = {
    'dev': {
        'archetypes': ('builder', 'night', 'regular', 'observer'),
        'title': ('код и инструменты', 'code and tools'),
        'metrics': {'commits': ('коммиты', 'commits'), 'repositories': ('репозитории', 'repositories'),
                    'tool_calls': ('вызовы инструментов', 'tool calls')},
    },
    'marketing': {
        'archetypes': ('editor', 'connector', 'regular', 'observer'),
        'title': ('тексты и кампании', 'texts and campaigns'),
        'metrics': {'thoughts': ('мысли', 'ideas'), 'texts': ('тексты', 'texts'), 'campaigns': ('кампании', 'campaigns'),
                    'channels': ('каналы', 'channels')},
    },
    'founder': {
        'archetypes': ('connector', 'builder', 'regular', 'observer'),
        'title': ('журнал решений', 'decision register'),
        'metrics': {'decisions': ('решения', 'decisions'), 'meetings': ('встречи', 'meetings'),
                    'people': ('люди', 'people')},
    },
}

PROFILE_COPY = {
    'ru': {
        'dna': 'ДНК инструментов', 'other_tools': 'остальные инструменты', 'calls': 'выз.',
        'dna_note': 'доля от всех вызовов инструментов за период.',
        'file_paths': 'файлы, от которых не оторваться', 'file_alias': 'файл {letter}',
        'file_note': 'создания и правки одного и того же файла в логах.',
        'funnel': 'от мысли до канала', 'month_map': 'карта месяцев',
        'month_map_note': 'запросы к AI по календарным месяцам. Точка – в отчёте нет значения.',
        'text_ratio': 'текстов на кампанию', 'decision_ratio': 'решений на встречу',
        'decision': 'решение года', 'date': 'дата', 'decision_label': 'решение',
        'metric': 'показатель', 'total': 'за период',
        'created': 'файлов создано', 'modified': 'файлов изменено', 'night_prompts': 'ночных запросов',
        'night_dev': 'ночной разработчик', 'refactor': 'рефакторщик', 'build_dev': 'сборщик систем',
        'edit_marketing': 'тихий редактор', 'broadcast': 'рассыльщик', 'campaigner': 'сборщик кампаний',
        'decide': 'фиксатор решений', 'facilitate': 'собиратель встреч', 'people_founder': 'связующий',
        'basis': 'архетип по счётчикам за выбранный период.',
    },
    'en': {
        'dna': 'tool DNA', 'other_tools': 'other tools', 'calls': 'calls',
        'dna_note': 'share of all tool calls in the selected period.',
        'file_paths': 'files you kept coming back to', 'file_alias': 'file {letter}',
        'file_note': 'recorded creations and edits of the same file.',
        'funnel': 'from ideas to channels', 'month_map': 'month map',
        'month_map_note': 'AI prompts by calendar month. A dot marks a missing value.',
        'text_ratio': 'drafts per campaign', 'decision_ratio': 'decisions per meeting',
        'decision': 'decision of the year', 'date': 'date', 'decision_label': 'decision',
        'metric': 'metric', 'total': 'period total',
        'created': 'files created', 'modified': 'files edited', 'night_prompts': 'night prompts',
        'night_dev': 'night developer', 'refactor': 'refactorer', 'build_dev': 'system builder',
        'edit_marketing': 'quiet editor', 'broadcast': 'broadcaster', 'campaigner': 'campaign builder',
        'decide': 'decision keeper', 'facilitate': 'meeting convener', 'people_founder': 'connector',
        'basis': 'archetype based on counts for the selected period.',
    },
}

PROFILE_NOTES = {
    'ru': {
        'dev': ('следы работы в репозиториях и инструментах.', 'даже у «быстрой правки» есть след в журнале.'),
        'marketing': ('объём работы на каждом этапе. У одного текста может быть несколько маршрутов.',
                      'у черновика уже есть маршрут. У финального финала, возможно, тоже.'),
        'founder': ('решения, встречи и люди за период. Отношение рассчитано по общим итогам.',
                    'календарь всё помнит. Хорошо, когда у решений тоже есть запись.'),
    },
    'en': {
        'dev': ('work recorded across repositories and tools.', 'even the quick fix left a trail.'),
        'marketing': ('work at each stage. One draft can take several routes.',
                      'the draft has a route. So might final-final.'),
        'founder': ('decisions, meetings and people. The ratio uses the period totals.',
                    'the calendar remembers. Good thing the decisions are written down too.'),
    },
}

COPY = {
    'ru': {
        'cover': 'мой год с AI', 'you': 'твой год',
        'example': 'пример · выдуманный человек', 'open': 'смотреть год', 'surprise': 'число года',
        'months': 'год по месяцам', 'heat': 'ритм недели', 'streak': 'серия и длинный день',
        'models': 'твои модели', 'tools': 'твои инструменты', 'projects': 'твои проекты',
        'files': 'с чем ты работал', 'quarters': 'как изменился год', 'persona': 'архетип года',
        'memory': 'что осталось с тобой', 'share': 'твой год в карточке', 'next': 'что дальше',
        'prompts': 'запросов', 'days': 'дней с AI', 'sessions': 'сессий',
        'months_note': 'точка – месяц вне охвата. Подчёркивание – 0 запросов.',
        'empty': 'в доступных логах записей нет.',
        'no_data': 'нет данных', 'day_names': 'пн вт ср чт пт сб вс',
        'heat_note': 'запросы по местному времени. Точка – 0 запросов.',
        'peak': 'пиковый час', 'peak_day': 'самый активный день недели',
        'streak_days': 'дней подряд', 'longest': 'самый длинный день',
        'busiest': 'максимум запросов за день', 'hours': 'ч', 'est': 'активное время по интервалам из логов, оценка.',
        'model_note': 'доли среди ответов в доступных логах.',
        'tool_note': 'вызовы инструментов. MCP-серверы выделены отдельно.',
        'project_note': 'возврат – каждая следующая сессия в той же рабочей папке.',
        'project': 'проект {letter}', 'returns': 'возвратов', 'return_count': 'возвратов за период', 'one_project': 'возвраты в один проект',
        'extension': 'расширения', 'language': 'языки файлов', 'file_names': 'имена файлов',
        'work_note': 'по операциям создания и изменения файлов, найденным в логах.',
        'git_note': 'коммиты в выбранных локальных репозиториях',
        'first': 'первая четверть', 'last': 'последняя четверть',
        'quarter_note': 'четверти выбранного периода по календарным дням.',
        'night': 'запросы с 22:00 до 05:00', 'changes': 'создано и изменено файлов',
        'writing': 'изменения документов и таблиц', 'mcp': 'вызовы через MCP',
        'versions': 'модели в логах', 'basis': 'игровая метка по ритму и составу работы.',
        'missing_memory': 'вспомни один момент, когда AI поменял ход конкретной задачи.',
        'memory_prompt': 'что ты тогда сделал по-другому?', 'share_cta': 'поделиться картинкой',
        'next_text': 'какой приём этого года ты возьмёшь в следующий?',
        'caption': 'мой год с AI · {archetype}',
        'credit': 'собрано skill AI Mindset Wrapped', 'signature': 'AI Mindset Wrapped',
        'coverage': '{files_read}/{files_total} файлов · {first} → {last}',
        'source': '{kind} · {files_read}/{files_total} файлов · {sessions} сессий',
    },
    'en': {
        'cover': 'my year with AI', 'you': 'your year',
        'example': 'example · fictional person', 'open': 'start your year', 'surprise': 'number of the year',
        'months': 'year by month', 'heat': 'weekly rhythm', 'streak': 'streak and longest day',
        'models': 'your models', 'tools': 'your tools', 'projects': 'your projects',
        'files': 'what you worked on', 'quarters': 'how your year changed', 'persona': 'your archetype',
        'memory': 'what stayed with you', 'share': 'your year on a card', 'next': 'what’s next',
        'prompts': 'prompts', 'days': 'days with AI', 'sessions': 'sessions',
        'months_note': 'a dot marks a month outside coverage. An underscore marks 0 prompts.',
        'empty': 'no records in the available logs.',
        'no_data': 'no data', 'day_names': 'mon tue wed thu fri sat sun',
        'heat_note': 'prompts in local time. A dot represents 0 prompts.',
        'peak': 'peak hour', 'peak_day': 'busiest weekday',
        'streak_days': 'days in a row', 'longest': 'longest day',
        'busiest': 'most prompts in a day', 'hours': 'h', 'est': 'active time estimated from logged intervals.',
        'model_note': 'shares of replies in the available logs.',
        'tool_note': 'tool calls, with MCP servers listed separately.',
        'project_note': 'each session after the first in the same folder counts as a return.',
        'project': 'project {letter}', 'returns': 'returns', 'return_count': 'returns in the period', 'one_project': 'returns to one project',
        'extension': 'file extensions', 'language': 'file languages', 'file_names': 'file names',
        'work_note': 'based on file creation and edit operations recorded in the logs.',
        'git_note': 'commits in the selected local repositories',
        'first': 'first quarter', 'last': 'last quarter',
        'quarter_note': 'quarters of the selected period, measured in calendar days.',
        'night': 'prompts from 22:00 to 05:00', 'changes': 'files created and modified',
        'writing': 'document and spreadsheet edits', 'mcp': 'calls through MCP',
        'versions': 'models in the logs', 'basis': 'a playful label based on your rhythm and work.',
        'missing_memory': 'think of one moment when AI changed the course of a particular task.',
        'memory_prompt': 'what did you do differently?', 'share_cta': 'share image',
        'next_text': 'which habit from this year will you take into the next?',
        'caption': 'my year with AI · {archetype}',
        'credit': 'made with the AI Mindset Wrapped skill', 'signature': 'AI Mindset Wrapped',
        'coverage': '{files_read}/{files_total} files · {first} → {last}',
        'source': '{kind} · {files_read}/{files_total} files · {sessions} sessions',
    },
}

TONE = {
    'ru': {
        'warm': ('столько запросов ты оставил в доступной истории.', 'столько раз ты снова открывал работу в одном проекте.',
                 'у этой работы был свой ритм. Вот где он виден.'),
        'dry': ('запросы в доступных журналах.', 'число повторных сессий в одном проекте.',
                'три показателя за период.'),
        'roast': ('похоже, «ещё один вопрос» повторялся весь год.', 'похоже, у одного проекта был абонемент на возвращения.',
                  'три улики. Все из твоих же логов.'),
    },
    'en': {
        'warm': ('this many prompts are visible in your history.', 'this many times you picked up work in one project again.',
                 'your work found a rhythm. Here’s where it shows.'),
        'dry': ('prompts in the available logs.', 'repeat sessions in a single project.',
                'three metrics for the selected period.'),
        'roast': ('apparently “one more question” lasted all year.', 'one project seems to have had a return ticket.',
                  'three clues, straight from your own logs.'),
    },
}

ARCHETYPES = {
    'night': ('ночной исследователь', 'night researcher'),
    'builder': ('сборщик систем', 'system builder'),
    'editor': ('редактор смыслов', 'editorial explorer'),
    'connector': ('связующий', 'connector'),
    'regular': ('практик', 'steady practitioner'),
    'observer': ('наблюдатель', 'observer'),
}

GAPS = {
    'malformed_rows': ('строк с ошибкой чтения', 'unreadable rows'),
    'unreadable_files': ('файлов прочитано частично или недоступно', 'partly read or inaccessible files'),
    'zstd_missing_files': ('сжатых файлов пропущено без zstd', 'compressed files skipped without zstd'),
    'duplicate_files': ('дубликатов сессий пропущено', 'duplicate session files skipped'),
    'missing_claude-code_logs': ('локальные логи Claude Code отсутствуют.', 'no local Claude Code logs found.'),
    'missing_codex_logs': ('локальные логи Codex отсутствуют.', 'no local Codex logs found.'),
    'history_only_prompts': ('запросов восстановлено из истории Claude Code', 'prompts recovered from Claude Code history'),
    'history_only_sessions': ('сессий с запросами из истории Claude Code', 'sessions recovered from Claude Code history'),
    'unlogged_activity': ('произвольные правки могут отсутствовать в логах.', 'some edits may be absent from the logs.'),
    'git_unreadable_roots': ('репозиториев Git пропущено', 'git repositories skipped'),
}

PROFILE_TONE = {
    'ru': {
        'warm': 'вот сколько за год набралось в категории «{label}».',
        'dry': '«{label}» · за выбранный период.',
        'roast': '«{label}» · у календаря есть показания.',
    },
    'en': {
        'warm': 'here’s what you tallied this year under “{label}”.',
        'dry': '“{label}” · for the selected period.',
        'roast': '“{label}” · your calendar has receipts.',
    },
}


def fmt(number):
    return f'{number:,}'.replace(',', '\u202f')


def short(text, limit):
    text = ' '.join(text.split()).replace('\N{EM DASH}', '–')
    return text if len(text) <= limit else text[:limit - 1].rstrip() + '…'


RU_FORMS = {'prompts': ('запрос', 'запроса', 'запросов'), 'days': ('день с AI', 'дня с AI', 'дней с AI'),
            'sessions': ('сессия', 'сессии', 'сессий')}


def count_label(key, number, copy, lang):
    """Подпись к числу с русским склонением: 323 дня с AI, 21 сессия."""
    forms = RU_FORMS.get(key)
    if lang == 'en' or not forms or not isinstance(number, int):
        return copy[key]
    if number % 100 not in range(11, 15):
        if number % 10 == 1:
            return forms[0]
        if number % 10 in (2, 3, 4):
            return forms[1]
    return forms[2]


def prompts_label(number, lang):
    if lang == 'en':
        return 'prompt' if number == 1 else 'prompts'
    if number % 100 not in range(11, 15):
        if number % 10 == 1:
            return 'запрос'
        if number % 10 in (2, 3, 4):
            return 'запроса'
    return 'запросов'


def story_field(value, label, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f'{label} must contain 1 to {limit} characters')
    if '\N{EM DASH}' in value:
        raise ValueError(f'{label} contains U+2014')
    return value.strip()


def load_story(path):
    if path is None:
        return []
    raw = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(raw, dict):
        raise ValueError('story must be an object')
    legacy = 'cards' not in raw
    cards = raw.get('themes' if legacy else 'cards')
    if not isinstance(cards, list) or not 3 <= len(cards) <= 5:
        raise ValueError('story.cards must contain 3 to 5 entries')
    result = []
    for row in cards:
        kind = row.get('kind', 'built')
        if kind not in {'built', 'changed', 'turn', 'quote', 'next'}:
            raise ValueError(f'unknown story kind: {kind}')
        if kind == 'quote' and row.get('consent') is not True:
            raise ValueError('a quotation requires consent: true')
        text = story_field(row.get('text'), 'story.cards.text', 260 if legacy else 170)
        result.append({
            'kind': kind,
            'title': story_field(row.get('title'), 'story.cards.title', 48),
            'text': short(text, 170) if legacy else text,
        })
    return result


def archetype(totals, streak, heat, extensions, models, copy, lang, candidates=None):
    # Scoring approach adapted from Nate Herk’s claude-wrapped. See THIRD_PARTY.md.
    def clamp(value):
        return max(0, min(1, value))

    night = sum(sum(row[:5]) + sum(row[22:]) for row in heat) / max(1, totals['prompts'])
    files = totals.get('files_created', 0) + totals.get('files_modified', 0)
    documents = sum(item['count'] for item in extensions
                    if item['name'].lower().lstrip('.') in {'txt', 'md', 'docx', 'csv', 'xlsx', 'tsv', 'rtf', 'ods'})
    mcp = totals.get('mcp_calls', 0)
    cadence = clamp(streak / 28)
    activity = clamp(totals['days'] / 100)
    scores = {
        'night': clamp(night / .70) * .75 + cadence * .15 + activity * .10,
        'builder': clamp(files / 120) * .55 + cadence * .25 + (1 - night) * .20,
        'editor': clamp(documents / 60) * .64 + activity * .21 + (1 - night) * .15,
        'connector': clamp(mcp / 130) * .65 + cadence * .20 + activity * .15,
        'regular': cadence * .65 + activity * .35,
        'observer': .32,
    }
    selected = max(candidates or scores, key=scores.get) if totals['prompts'] or totals['days'] else 'observer'
    work = {
        'night': (copy['changes'], fmt(files)), 'builder': (copy['changes'], fmt(files)),
        'editor': (copy['writing'], fmt(documents)), 'connector': (copy['mcp'], fmt(mcp)),
        'regular': (count_label('days', totals['days'], copy, lang), fmt(totals['days'])), 'observer': (copy['versions'], fmt(len(models))),
    }
    bases = [fact(copy['night'], f'{night:.0%}' if totals['prompts'] else copy['no_data']),
             fact(copy['streak_days'], fmt(streak)), fact(*work[selected])]
    return selected, ARCHETYPES[selected][lang == 'en'], bases


def glyphs(archetype_key, name, totals, year):
    """Plot each archetype on a fixed grid of monospaced characters."""
    width, height = 47, 21
    grid = [[' '] * width for _ in range(height)]
    seed = hashlib.sha256(f"{name}/{year}/{totals['prompts']}".encode()).digest()

    def stroke(point, count=120):
        for i in range(count + 1):
            px, py = point(i / count)
            x, y = round(px + width // 2), round(py + height // 2)
            if 0 <= x < width and 0 <= y < height:
                grid[y][x] = '+≡×#'[seed[(x + y * 3) % len(seed)] % 4]

    def line(x1, y1, x2, y2):
        stroke(lambda t: (x1 + (x2 - x1) * t, y1 + (y2 - y1) * t), 48)

    if archetype_key == 'night':
        for tilt in (-.30, .30):
            stroke(lambda t: (19 * math.cos(math.tau * t),
                              5 * math.sin(math.tau * t) + 19 * tilt * math.cos(math.tau * t)))
        stroke(lambda t: (4.8 * math.cos(math.tau * t), 2.8 * math.sin(math.tau * t)))
        grid[10][23] = '✦'
    elif archetype_key == 'builder':
        for i in range(5):
            x = i * 4
            line(-16 + x, -4 - i, x, i - 4)
            line(x, -8 + i, -16 + x, i - 4)
            line(-16 + x, i - 4, -16 + x, i + 4)
            line(x, -i, x, 8 - i)
        for y in range(-4, 5, 2):
            line(-16, y, 0, y + 4)
            line(0, y + 4, 16, y)
    elif archetype_key == 'editor':
        for offset in (-4.2, 0, 4.2):
            stroke(lambda t: (40 * t - 20, offset + 4.4 * math.sin(math.tau * t - 2.4)))
    elif archetype_key == 'connector':
        for center in (-10, 10):
            stroke(lambda t: (center + 11.5 * math.cos(math.tau * t), 6.6 * math.sin(math.tau * t)))
        line(-10, 0, 10, 0)
        grid[10][13] = grid[10][33] = '✦'
    elif archetype_key == 'regular':
        for i in range(6):
            x, y = -20 + 7 * i, 7 - 3 * i
            line(x, y, x + 7, y)
            if i < 5:
                line(x + 7, y, x + 7, y - 3)
    else:
        stroke(lambda t: (21 * t * math.cos(5.5 * math.pi * t),
                          10 * t * math.sin(5.5 * math.pi * t)), 240)
        grid[10][23] = '✦'

    return [''.join(row) for row in grid]


def fact(title, value='', text=''):
    return {'title': title, 'value': str(value), 'text': text}


def profile_counts(data, profile):
    spec = PROFILES.get(profile)
    if not spec:
        return {}
    if profile == 'dev':
        git = data.get('git') or {}
        repositories = git.get('repositories', 0) - git.get('unreadable', 0)
        counts = {
            'commits': git.get('commits') if repositories > 0 else None,
            'repositories': repositories if repositories > 0 else None,
            'tool_calls': data['totals'].get('tool_calls') if data['coverage']['files_read'] else None,
        }
    else:
        groups = data.get('profile_counts')
        counts = groups.get(profile) if isinstance(groups, dict) else None
        if not isinstance(counts, dict):
            return {}
    return {key: counts[key] for key in spec['metrics']
            if type(counts.get(key)) is int and counts[key] >= 0}


def role_archetype(profile, counts, totals, heat, metrics, lang):
    copy = PROFILE_COPY[lang]
    if profile == 'dev':
        night = sum(sum(row[:5]) + sum(row[22:]) for row in heat)
        observed = sum(map(sum, heat))
        if night and night * 2 >= observed:
            return 'night', copy['night_dev'], [fact(copy['night_prompts'], fmt(night)),
                                               fact(COPY[lang]['prompts'], fmt(observed))]
        created, modified = totals.get('files_created'), totals.get('files_modified')
        if created is not None and modified is not None and modified > created:
            return 'builder', copy['refactor'], [fact(copy['modified'], fmt(modified)),
                                                 fact(copy['created'], fmt(created))]
        if counts.get('commits') or created:
            return 'builder', copy['build_dev'], [fact(label, fmt(value)) for value, label in metrics if value] or [
                fact(copy['created'], fmt(created))]
    if profile == 'marketing' and any(counts.values()):
        texts, campaigns, channels = (counts.get(key, 0) for key in ('texts', 'campaigns', 'channels'))
        if texts and texts >= 4 * campaigns:
            return 'editor', copy['edit_marketing'], [fact(label, fmt(value)) for value, label in metrics]
        if channels > 1 or (channels and not campaigns):
            return 'connector', copy['broadcast'], [fact(label, fmt(value)) for value, label in metrics]
        return 'builder', copy['campaigner'], [fact(label, fmt(value)) for value, label in metrics]
    if profile == 'founder' and any(counts.values()):
        decisions, meetings = counts.get('decisions', 0), counts.get('meetings', 0)
        entries = [fact(label, fmt(value)) for value, label in metrics]
        if decisions and decisions >= meetings:
            return 'builder', copy['decide'], entries
        if meetings:
            return 'connector', copy['facilitate'], entries
        return 'connector', copy['people_founder'], entries
    return None


def ratio(counts, numerator, denominator, title, lang):
    if numerator not in counts or not counts.get(denominator):
        return None
    value = counts[numerator] / counts[denominator]
    text = '<0.01' if 0 < value < .01 else f'{value:.2f}'.rstrip('0').rstrip('.')
    forms = RATIO_FORMS.get(title)
    if lang == 'ru' and forms:
        # дробь берёт родительный единственного: 5,33 текста; целое склоняется по числу: 3 текста, 5 текстов
        whole = '.' not in text and text.isdigit()
        title = plural_ru(int(text), forms) if whole else forms[1]
    return fact(title, text.replace('.', ',') if lang == 'ru' else text)


RATIO_FORMS = {'текстов на кампанию': ('текст на кампанию', 'текста на кампанию', 'текстов на кампанию'),
               'решений на встречу': ('решение на встречу', 'решения на встречу', 'решений на встречу')}


def plural_ru(number, forms):
    if number % 100 not in range(11, 15):
        if number % 10 == 1:
            return forms[0]
        if number % 10 in (2, 3, 4):
            return forms[1]
    return forms[2]


def valid_rank(rows):
    return sorted(
        (row for row in rows if isinstance(row, dict) and type(row.get('count')) is int and row['count'] > 0),
        key=lambda row: (-row['count'], row.get('name', '')),
    )


def tool_dna(data, lang):
    copy = PROFILE_COPY[lang]
    total = data['totals'].get('tool_calls', 0)
    rows = valid_rank(data.get('tools', []))[:5]
    shown = sum(row['count'] for row in rows)
    if not rows or type(total) is not int or shown > total:
        return None
    if shown < total:
        rows.append({'name': copy['other_tools'], 'count': total - shown})
    entries = []
    for row in rows:
        share = row['count'] / total
        text = f'{share:.1%}'
        entries.append(fact(short(row['name'], 48), text.replace('.', ',') if lang == 'ru' else text)
                       | {'count': row['count'], 'share': share})
    return {'id': 'tools', 'type': 'dna', 'title': copy['dna'], 'entries': entries, 'note': copy['dna_note'],
            'calls': copy['calls']}


def file_paths(data, lang, visible_names):
    copy = PROFILE_COPY[lang]
    rows = valid_rank(data.get('file_activity', []))[:5]
    if not rows:
        # Older reports have basename counts only, and only when opted in.
        rows = valid_rank(data.get('files', []))[:5]
        if not rows:
            return None
        note = COPY[lang]['work_note']
    else:
        note = copy['file_note']
    entries, redacted = [], []
    for i, row in enumerate(rows):
        alias = copy['file_alias'].format(letter=project_letter(i))
        path = row.get('path') or row.get('name')
        redacted.append(fact(alias, fmt(row['count'])))
        entries.append(fact(short(path, 90), fmt(row['count'])) if visible_names and path else redacted[-1])
    return entries, redacted, note


def decision_log(data):
    details = data.get('profile_details', {})
    founder = details.get('founder', {}) if isinstance(details, dict) else {}
    rows = founder.get('decision_log', []) if isinstance(founder, dict) else []
    period = data['period']
    decisions = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or not isinstance(row.get('label'), str) or not row['label'].strip():
            continue
        when = row.get('date') or ''
        if when:
            try:
                when = date.fromisoformat(when).isoformat()
            except (TypeError, ValueError):
                continue
            if not period['since'] <= when <= period['until']:
                continue
        entry = {'date': when, 'label': short(row['label'], 120)}
        if entry not in decisions:
            decisions.append(entry)
        if len(decisions) == 3:
            break
    return decisions


def loc(lang, ru, en):
    return en if lang == 'en' else ru


def node(title, value=None, children=None):
    row = {'t': title}
    if value is not None:
        row['v'] = value
    if children:
        row['nodes'] = children
    return row


def fact_nodes(entries):
    return [node(row['title'], row['value'], [node(row['text'])] if row.get('text') else None)
            for row in entries]


def valid_daily(values, period):
    result = {}
    for key, value in values.items():
        try:
            day = date.fromisoformat(key)
        except (ValueError, TypeError):
            continue
        if period['since'] <= day.isoformat() <= period['until'] and type(value) is int and value >= 0:
            result[day] = value
    return result


def calendar_rows(values):
    """Monday to Sunday, grouped by the month containing the start of the week."""
    first, last = min(values), max(values)
    start = first - timedelta(days=first.weekday())
    return [{'date': (start + timedelta(days=offset)).isoformat(),
             'days': [values.get(start + timedelta(days=offset + day)) for day in range(7)]}
            for offset in range(0, (last - start).days + 1, 7)]


def deck(data, story, lang, accent, style, tone, credit, show_names=False, profile=None):
    copy, roles = COPY[lang], PROFILE_COPY[lang]
    def t(ru, en):
        return loc(lang, ru, en)

    totals, period, coverage = data['totals'], data['period'], data['coverage']
    year, first_year = period['until'][:4], period['since'][:4]
    label = year if first_year == year else f'{first_year}–{year}'
    name = short(data.get('name') or copy['you'], 44)
    window = f"{period['since']} / {period['until']}"
    fictional = copy['example'] if data.get('fictional') is True else ''
    visible_names = show_names or data.get('names') is True
    counts, heat = profile_counts(data, profile), data['heatmap']
    profile_spec = PROFILES.get(profile, {})
    labels = profile_spec.get('metrics', {})
    metrics = [(value, labels[key][lang == 'en']) for key, value in counts.items()]
    prompt_caption, returns_caption, persona_caption = TONE[lang][tone]
    core = [(totals[key], count_label(key, totals[key], copy, lang)) for key in ('prompts', 'days', 'sessions') if totals.get(key)]
    highlight = next((pair for key, pair in zip(counts, metrics) if key != 'thoughts' and pair[0]), None)
    if highlight:
        number, unit = highlight
        number_text = PROFILE_TONE[lang][tone].format(label=unit)
    else:
        returns = max((row.get('returns', max(0, row['count'] - 1))
                       for row in data.get('projects', [])), default=0)
        number = returns or totals.get('prompts')
        unit = copy['one_project'] if returns else prompts_label(number or 0, lang)
        number_text = returns_caption if returns else prompt_caption
    main_stats = ([highlight] if highlight else []) + core[:2 if not highlight else 1]
    core_tree = [node(title, value) for value, title in core]
    slides = {}

    def add(key, kind, title, *, branches=None, theme='ink', kicker='', tree=None,
            stickers=(), use='', **fields):
        branches = branches if branches is not None else fact_nodes(fields.get('entries', []))
        slides[key] = {'id': key, 'type': kind, 'title': title, 'head': title, 'theme': theme,
                       'kicker': kicker, 'flow': key != 'cover', 'stickers': [
                           {'text': f'{fmt(value)} {tag}', 'style': ['red', 'tag'][i],
                            'x': [202, 27][i], 'y': [1, 402][i], 'rot': [-7, 5][i]}
                           for i, (value, tag) in enumerate(stickers[:2])], **fields}
        if branches:
            slides[key]['tree'] = {'root': tree or title, 'nodes': branches}
        if use:
            slides[key]['use'] = {'take': use}

    streak = data.get('streak', {})
    role = role_archetype(profile, counts, totals, heat, metrics, lang)
    kind, persona, bases = role or archetype(
        totals, streak.get('days', 0), heat, data.get('extensions', []), data.get('models', []),
        copy, lang, profile_spec.get('archetypes'))
    evidence = list(bases[:3])
    for value, title in core:
        if len(evidence) == 3:
            break
        if title not in {row['title'] for row in evidence}:
            evidence.append(fact(title, fmt(value)))
    art = glyphs(kind, name, totals, year)
    has_persona = bool((core or role) and len(evidence) == 3)
    payload_art = {'name': name, 'persona': persona if has_persona else '', 'art': art, 'artKey': kind}

    add('cover', 'cover', copy['cover'], branches=[node(window, children=core_tree)] if core_tree else [],
        stickers=core[:2], number=number or None, number_label=unit, year=label, example=fictional, **payload_art)
    if number:
        add('surprise', 'big', copy['surprise'], theme='paper', enter='tear',
            kicker=t('у года есть своё число', 'the year has a number'),
            num=number, unit=unit, text=number_text, note=window,
            branches=[node(unit, number, [node(window)]), *[row for row in core_tree if row['t'] != unit]],
            stickers=core[1:2])

    def quote_card(key, title, item, kicker):
        if not isinstance(item, dict) or item.get('consent') is not True:
            return
        text = item.get('text')
        when = item.get('date')
        if not isinstance(text, str) or not text.strip():
            return
        if when and (not isinstance(when, str) or not valid_daily({when: 1}, period)):
            return
        add(key, 'prompt' if key == 'first-prompt' else 'quote', title, theme='ink' if key == 'first-prompt' else 'paper',
            kicker=kicker, branches=[node(t('дата', 'date'), when)] if when else [node(t('выбрано тобой', 'chosen by you'))],
            quote=short(text, 420), date=when or '', localOnly=True)

    quote_card('first-prompt', t('первый запрос года', 'first prompt of the year'), data.get('first_prompt'),
               t('с этого началась история в логах', 'this is where the recorded year began'))

    calendar, months = valid_daily(data.get('daily', {}), period), data.get('months', {})
    month_projects = data.get('month_projects', {})
    month_rows, month_branches = [], []
    for month, values in sorted(months.items()):
        if not period['since'][:7] <= month <= period['until'][:7]:
            continue
        value = values.get('prompts')
        if type(value) is not int or value < 0:
            continue
        children = []
        projects = valid_rank(month_projects.get(month, []))
        if visible_names:
            children.extend(node(short(row['name'], 48), row['count']) for row in projects if row.get('name'))
        elif projects:
            children.append(node(t('рабочих папок', 'work folders'), len(projects)))
        if type(values.get('days')) is int:
            children.append(node(count_label('days', values['days'], copy, lang), values['days']))
        month_rows.append({'date': month, 'value': value})
        month_branches.append(node(month, value, children))
    if visible_names and not month_projects:
        legacy = [node(short(row['name'], 48), row['count'])
                  for row in valid_rank(data.get('projects', [])) if row.get('name')]
        if legacy:
            month_branches.append(node(t('папки за весь период', 'folders in the whole period'), children=legacy))
    if month_rows and any(row['value'] for row in month_rows):
        add('months', 'timeline', copy['months'], kicker=t('запросы оставили след по месяцам', 'prompts left a trail month by month'),
            rows=month_rows, branches=month_branches,
            note=t('из доступной истории запросов.', 'from the available prompt history.'))

    def matrix(key, title, values, kicker):
        if not values:
            return
        weekly = calendar_rows(values)
        monthly = {}
        for day, value in sorted(values.items()):
            month = day.isoformat()[:7]
            previous = monthly.get(month, 0)
            monthly[month] = previous + (value if key == 'content' else 1)
        add(key, 'matrix', title, theme='paper', kicker=kicker,
            weeks=weekly, days=copy['day_names'].split(),
            branches=[node(month, value) for month, value in monthly.items()],
            note=(t('дата первой правки текста в доступных логах.', 'date of the first recorded edit to each draft.')
                  if key == 'content' else t('яркость показывает число запросов. Прочие активные дни отмечены точкой.',
                                             'brightness indicates prompt volume. Other active days are marked with a dot.')))

    matrix('heat', t('дни с AI', 'days with AI'), calendar,
           t('год виден по отдельным дням', 'see the year one day at a time'))
    hours = data.get('hours') or [sum(column) for column in zip(*heat)]
    if not calendar and any(map(sum, heat)):
        add('heat', 'heat', t('запросы в течение недели', 'prompts across the week'),
            theme='paper', kicker=t('неделя складывается из запросов', 'a week built in prompts'),
            heat=heat, days=copy['day_names'].split(), note=copy['heat_note'],
            branches=[node(day, sum(row)) for day, row in zip(copy['day_names'].split(), heat) if sum(row)])
    if any(hours):
        peak = max(range(len(hours)), key=hours.__getitem__)
        peak_label = f'{peak:02}:00'
        estimate = totals.get('active_hours_estimate')
        add('clock', 'clock', t('часы, в которые ты работал с AI', 'when you worked with AI'),
            hours=hours, peak=peak_label, estimate=round(estimate) if estimate else None,
            kicker=t('у запросов есть свой час', 'prompts have a favourite hour'),
            note=(copy['est'] if estimate else t('запросы по местному времени.', 'prompts in local time.')),
            branches=[node(f'{hour:02}:00', value) for hour, value in enumerate(hours) if value],
            stickers=[(hours[peak], prompts_label(hours[peak], lang))])

    stats = ([fact(title, fmt(value)) for value, title in metrics] if profile == 'dev' else [])
    stats += [fact(title, fmt(value)) for value, title in core]
    if stats:
        key = 'profile' if profile == 'dev' else 'receipt'
        add(key, 'receipt', t('чек за год', 'yearly receipt'), theme='paper', enter='tear',
            kicker=t('то, что осталось в записях', 'what the records kept'), entries=stats,
            note=PROFILE_NOTES[lang][profile][tone == 'roast'] if profile == 'dev' else
                 t('по доступным записям за выбранный период.', 'from the available records for this period.'))

    dna = tool_dna(data, lang)
    if dna:
        branches = []
        for row in dna['entries']:
            commands = valid_rank(data.get('tool_commands', {}).get(row['title'], []))
            branches.append(node(row['title'], row['count'], [node(c['name'], c['count']) for c in commands]))
        add('tools', 'dna', dna['title'], kicker=t('из каких действий складывалась работа', 'the actions that added up'),
            entries=dna['entries'], note=dna['note'], branches=branches)

    paths = file_paths(data, lang, visible_names)
    if paths:
        entries, redacted, note = paths
        add('file-paths', 'paths', roles['file_paths'], theme='paper', entries=entries, note=note,
            kicker=t('к этим файлам ты возвращался', 'the files you returned to'),
            share={'entries': redacted})

    extensions = valid_rank(data.get('extensions', []))
    if extensions:
        abbreviations = {
            'documents': {'.md', '.mdx', '.txt', '.docx', '.pdf', '.rtf'},
            'tables': {'.csv', '.tsv', '.xls', '.xlsx', '.ods'},
            'images': {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg'},
        }
        groups = {}
        for row in extensions:
            category = next((key for key, suffixes in abbreviations.items() if row['name'] in suffixes), 'other')
            groups.setdefault(category, []).append(row)
        names = dict(zip(abbreviations, [t('документы', 'documents'), t('таблицы', 'tables'), t('изображения', 'images')]))
        names['other'] = t('прочие форматы', 'other formats')
        add('files', 'bars', t('форматы работы', 'working formats'), theme='paper',
            kicker=t('у работы были разные расширения', 'the work took different forms'), note=copy['work_note'],
            entries=[fact(short(row['name'], 20), fmt(row['count'])) | {'count': row['count']} for row in extensions[:6]],
            branches=[node(names[group], sum(row['count'] for row in rows),
                           [node(row['name'], row['count']) for row in rows]) for group, rows in groups.items()])

    models = valid_rank([row for row in data.get('models', []) if row.get('name') != 'unknown'])
    if models:
        add('models', 'results', copy['models'], theme='paper',
            kicker=t('кто отвечал на запросы', 'who answered your prompts'), note=copy['model_note'],
            entries=[fact(short(row['name'], 40), f"{row['share']:.1%}", fmt(row['count'])) for row in models[:5]])

    quarter_rows = [data.get('quarters', {}).get(key) for key in ('first', 'last')]
    if all(row and (row.get('prompts') or row.get('days')) for row in quarter_rows):
        rows = [fact(copy[key], fmt(row['prompts']), f"{row['since']} / {row['until']}")
                for key, row in zip(('first', 'last'), quarter_rows)]
        add('quarters', 'versus', copy['quarters'], kicker=t('начало и конец периода', 'the start and the end'),
            entries=rows, note=copy['quarter_note'])

    if profile == 'marketing':
        details = data.get('profile_details', {}).get('marketing', {})
        if any(counts.values()):
            entries = [fact(title, fmt(value)) for value, title in metrics]
            relation = ratio(counts, 'texts', 'campaigns', roles['text_ratio'], lang)
            chain = []
            for entry in reversed(entries):
                chain = [node(entry['title'], entry['value'], chain)]
            if relation:
                chain += fact_nodes([relation])
            add('profile', 'funnel', roles['funnel'], theme='paper',
                kicker=t('у текста есть путь', 'every draft takes a route'), branches=chain,
                entries=entries, ratio=relation, note=PROFILE_NOTES[lang][profile][tone == 'roast'],
                use=(t('сохрани связку между текстом и кампанией в имени папки.',
                       'keep the link between a draft and its campaign in the folder name.') if relation else ''))
        matrix('content', t('карта контента', 'content map'), valid_daily(details.get('content_days', {}), period),
               t('когда появлялись тексты', 'when drafts appeared'))
        voice = details.get('voice', [])
        if voice:
            reads = t('обращения из логов', 'recorded accesses')
            def voice_entries(named):
                return [fact(short(row.get('name') or 'voice.md', 40) if named else 'voice.md',
                             fmt(row['reads']), reads) for row in voice[:5] if type(row.get('reads')) is int and row['reads'] > 0]
            entries = voice_entries(visible_names)
            if entries:
                add('voice', 'voice', t('файл голоса', 'voice file'), entries=entries,
                    kicker=t('правила, к которым возвращался агент', 'the rules the agent came back to'),
                    share={'entries': voice_entries(False)},
                    use=t('положи рядом с редактурой примеры фраз, которые выдержали публикацию.',
                          'keep examples that survived editing next to your voice rules.'))
        quote_card('hook', t('крючок года', 'hook of the year'), details.get('hook'),
                   t('заголовок, который ты выбрал', 'the headline you chose'))
        channels = details.get('channels', [])
        if channels:
            def channel_nodes(named):
                def display(row, generic):
                    return short(row['name'], 35) if named and row.get('name') else f"{generic} {row.get('alias', '')}".strip()
                return [node(display(row, t('канал', 'channel')), row.get('publications'), [
                    *([node(t('текстов в папке', 'drafts in folder'), row['posts'])] if 'posts' in row else []),
                    *[node(display(item, t('кампания', 'campaign')), item['count']) for item in row.get('campaigns', [])],
                ]) for row in channels]
            channel_list = channel_nodes(visible_names)
            add('channels', 'channel-tree', t('куда вышли тексты', 'where drafts went'), branches=channel_list,
                entries=channel_list[:6], share={'entries': channel_nodes(False)[:6]},
                kicker=t('каналы и кампании по рабочим папкам', 'channels and campaigns by working folder'),
                note=t('число рядом с каналом – отмеченные публикации. В ветке видны тексты и кампании.',
                       'a number beside a channel counts marked publications. The branch lists drafts and campaigns.'))

    if profile == 'founder':
        decisions = decision_log(data)
        relation = ratio(counts, 'decisions', 'meetings', roles['decision_ratio'], lang)
        if any(counts.values()) or decisions:
            entries = [fact(title, fmt(value)) for value, title in metrics]
            entries += [relation] if relation else []
            branches = fact_nodes(entries) + [node(row['label'], row['date']) for row in decisions]
            add('profile', 'register', profile_spec['title'][lang == 'en'], theme='paper',
                kicker=t('после встреч остались решения', 'meetings left a record of decisions'),
                entries=entries, decisions=decisions, ratio=relation, branches=branches,
                note=PROFILE_NOTES[lang][profile][tone == 'roast'], share={'decisions': []},
                use=t('сохрани дату и формулировку решения сразу после встречи.',
                      'record the date and wording of a decision right after the meeting.') if decisions else '')
        if decisions:
            chosen = decisions[0]
            add('decision', 'decision', roles['decision'], label=chosen['label'], date=chosen['date'], localOnly=True,
                kicker=t('формулировка из журнала', 'a line from the register'),
                branches=[node(roles['date'], chosen['date']), node(chosen['label'])])

    if has_persona:
        add('persona', 'persona', copy['persona'], theme='paper', kicker=persona_caption,
            head=persona, entries=evidence[:3], art=art, artKey=kind)
    memories = [row for row in story if row['kind'] != 'next']
    if memories:
        add('memory', 'memory', copy['memory'], kicker=t('эпизоды, которые ты сохранил', 'moments you chose to keep'),
            cards=memories[:3], localOnly=True,
            branches=[node(row['title'], children=[node(row['text'])]) for row in memories])

    next_step = next((row['text'] for row in story if row['kind'] == 'next'), '')
    summary = [node(title, value) for value, title in main_stats]
    add('share', 'share', copy['share'], theme='ink', kicker=t('сведём год в одну карточку', 'the year on one card'),
        branches=summary, stats=main_stats, example=fictional, nextTitle=copy['next'],
        nextText=next_step or copy['next_text'], share={'nextText': copy['next_text']}, year=label, **payload_art)

    opening = ('cover', 'surprise', 'first-prompt')
    common = ('months', 'heat', 'clock', 'receipt', 'models', 'files', 'quarters')
    paths = {
        'dev': ('months', 'profile', 'tools', 'file-paths', 'heat', 'clock', 'files', 'models', 'quarters'),
        'marketing': ('profile', 'content', 'voice', 'hook', 'channels', 'heat', 'clock', 'months', 'receipt'),
        'founder': ('months', 'profile', 'decision', 'heat', 'clock', 'receipt', 'quarters', 'models'),
    }
    priority = (*paths.get(profile, (*common, 'tools', 'file-paths')), *common, 'tools', 'file-paths')
    selected = [slides[key] for key in dict.fromkeys(priority) if key in slides]
    # Optional cards may leave two equal layouts adjacent. Keep the primary one
    # and keep the story beats in the requested order.
    result = [slides[key] for key in opening if key in slides]
    closing = [slides[key] for key in ('persona', 'memory', 'share') if key in slides]
    for card in selected:
        if len(result) + len(closing) >= 15:
            break
        if result[-1]['type'] != card['type']:
            result.append(card)
    result.extend(closing)
    title = f"{name} · {copy['cover']} {label}"
    identity = [name, period, profile, main_stats, [(s['id'], s.get('tree')) for s in result]]
    deck_id = hashlib.sha256(json.dumps(identity, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:20]
    details = [
        copy['source'].format(kind={'claude-code': 'Claude Code', 'codex': 'Codex'}.get(kind, kind), **numbers)
        for kind, numbers in coverage.get('by_source', {}).items()
    ]
    missing = dict(coverage.get('missing', {}))
    if (data.get('git') or {}).get('unreadable'):
        missing['git_unreadable_roots'] = data['git']['unreadable']
    details.extend(GAPS[key][lang == 'en'] + ('' if GAPS[key][lang == 'en'].endswith('.') else f' · {value}')
                   for key, value in missing.items() if key in GAPS)
    return {
        'id': deck_id, 'title': title, 'version': __version__, 'lang': lang, 'style': style, 'accent': accent,
        'profile': profile, 'label': label, 'credit': credit,
        'mark': 'AI Mindset Wrapped · wrapped.lab.aimindset.org' if credit else '',
        'logo': 'data:image/png;base64,' + base64.b64encode((ASSETS / 'logo.png').read_bytes()).decode('ascii') if credit else '',
        'slides': result, 'example': bool(fictional), 'empty': copy['empty'],
        'coverage': {'summary': copy['coverage'].format(first=coverage['first_day'] or copy['no_data'],
                     last=coverage['last_day'] or copy['no_data'], **coverage), 'details': details},
    }


def make_html(data):
    page = (ASSETS / 'index.html').read_text(encoding='utf-8')
    css = (ASSETS / 'wrapped.css').read_text(encoding='utf-8')
    def asset_url(match):
        path = match[1]
        mime = 'font/woff2' if path.startswith('fonts/') else 'image/png'
        encoded = base64.b64encode((ASSETS / path).read_bytes()).decode('ascii')
        return f"url('data:{mime};base64,{encoded}')"

    css = LOCAL_URL.sub(asset_url, css)
    css = css.replace('--red:#D92027', f"--red:{data['accent']}")
    js_data = json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    js_data = js_data.replace('<', r'\u003c').replace('>', r'\u003e').replace('&', r'\u0026')
    page = page.replace('lang="ru"', f'lang="{data["lang"]}"', 1)
    page = page.replace('<title>AI Mindset Wrapped</title>', f'<title>{html.escape(data["title"])}</title>', 1)
    page = page.replace('<link rel="stylesheet" href="wrapped.css">', f'<style>\n{css}\n</style>', 1)
    page = page.replace('<!-- WRAPPED_DATA -->', f'<script>window.__WRAPPED__={js_data};</script>', 1)
    return SCRIPT.sub(lambda match: '<script>\n' + (ASSETS / match[1]).read_text(encoding='utf-8') + '\n</script>', page)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', action='version', version=__version__)
    parser.add_argument('wrapped', nargs='?', type=Path)
    parser.add_argument('story', nargs='?', type=Path)
    parser.add_argument('--demo', action='store_true')
    parser.add_argument('--accent', help='hex color, e.g. #7BE8BC')
    parser.add_argument('--theme', choices=THEME_STYLES, help='legacy alias for --style aim or paper')
    parser.add_argument('--style', choices=STYLES)
    parser.add_argument('--profile', choices=PROFILES)
    parser.add_argument('--tone', choices=('warm', 'dry', 'roast'), default='warm')
    parser.add_argument('--lang', choices=('ru', 'en'), default='ru')
    parser.add_argument('--no-brand', action='store_true')
    parser.add_argument('--names', action='store_true', help='show project names in a legacy wrapped.json')
    parser.add_argument('--links', default=None, help=argparse.SUPPRESS)
    parser.add_argument('--share-url')
    parser.add_argument('--team', type=Path, help='team.json from scripts/team.py: adds the team screen before the closing cards')
    parser.add_argument('--cards', type=Path, help='folder for HTML and share.txt; PNGs are made in the browser')
    parser.add_argument('-o', type=Path, default=Path('out/wrapped.html'))
    args = parser.parse_args(argv)
    if args.demo == bool(args.wrapped):
        parser.error('pass either --demo or wrapped.json [story.json]')
    if args.accent is not None and not re.fullmatch(r'#[\da-fA-F]{6}', args.accent, flags=re.ASCII):
        parser.error('--accent must be a color such as #7BE8BC')
    demo_dir = ROOT / 'examples' / {'marketing': 'lev', 'founder': 'taya'}.get(args.profile, 'mira')
    source = demo_dir / 'wrapped.json' if args.demo else args.wrapped
    story_path = demo_dir / 'story.json' if args.demo else args.story
    try:
        data = json.loads(source.read_text(encoding='utf-8'))
        story = load_story(story_path)
        name = data.get('name') or ''
        by_name = hashlib.sha256(name.encode()).digest()[0] % len(PALETTE)
        style = args.style or THEME_STYLES.get(args.theme) or 'classic'
        accent = args.accent or STYLE_ACCENTS.get(style, PALETTE[by_name])
        credit = '' if args.no_brand else (args.links if args.links is not None else COPY[args.lang]['credit'])
        payload = deck(data, story, args.lang, accent, style, args.tone, credit, args.names, args.profile)
        if args.team:
            import team as team_cut
            screen = team_cut.slide(team_cut.merge([args.team]))
            at = next((i for i, s in enumerate(payload['slides']) if s['id'] in ('persona', 'memory', 'share')), len(payload['slides']))
            payload['slides'].insert(at, screen)
        if args.share_url and not re.fullmatch(r'https?://[^\s]+', args.share_url):
            raise ValueError('--share-url must be an http or https address')
        copy = COPY[args.lang]
        shared = next(s for s in payload['slides'] if s['id'] == 'share')
        caption = copy['caption'].format(archetype=shared['persona']) if shared['persona'] else copy['cover']
        payload['caption'] = ' · '.join(filter(None, (shared['example'], caption)))
        if args.cards:
            args.o = args.cards / args.o.name
        write_private(args.o, make_html(payload))
        if args.cards:
            write_private(args.o.parent / 'share.txt', '\n'.join(filter(None, (payload['caption'], args.share_url))) + '\n')
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(2, f'build: {error}\n')
    print(f'{args.o} · {len(payload["slides"])} cards · {payload["coverage"]["summary"]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
