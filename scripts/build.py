#!/usr/bin/env python3
"""Build a self-contained AI Mindset Wrapped page."""

import argparse
import base64
from datetime import date
import hashlib
import html
import json
import math
from pathlib import Path
import re
import sys

from collect import project_letter, write_private


__version__ = '0.5.0'

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
PALETTE = ('#D92027', '#7BE8BC', '#FFC46B', '#B4A3FF', '#67D4FF', '#F986B6', '#C9E46D', '#F2A08B')
LOCAL_URL = re.compile(r"url\(['\"]?(fonts/[\w.-]+)['\"]?\)")
SCRIPT = re.compile(r'<script src="([\w.-]+)"></script>')
THEME_STYLES = {'dark': 'aim', 'paper': 'paper'}
STYLE_ACCENTS = {'terminal': '#7CFFB2', 'blue': '#9fdcff', 'native': '#78cff0', 'classic': '#D92027'}
STYLE_SHEETS = {'native': 'native.css', 'classic': 'classic.css'}
PROFILES = {
    'dev': {
        'style': 'terminal', 'order': ('profile', 'tools', 'file-paths', 'heat', 'projects'),
        'archetypes': ('builder', 'night', 'regular', 'observer'),
        'title': ('код и инструменты', 'code and tools'),
        'metrics': {'commits': ('коммиты', 'commits'), 'repositories': ('репозитории', 'repositories'),
                    'tool_calls': ('вызовы инструментов', 'tool calls')},
    },
    'marketing': {
        'style': 'native', 'order': ('profile', 'months', 'quarters'),
        'archetypes': ('editor', 'connector', 'regular', 'observer'),
        'title': ('тексты и кампании', 'texts and campaigns'),
        'metrics': {'texts': ('тексты', 'texts'), 'campaigns': ('кампании', 'campaigns'),
                    'channels': ('каналы', 'channels')},
    },
    'founder': {
        'style': 'classic', 'order': ('profile', 'decision', 'projects', 'quarters'),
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
        'funnel': 'от текста до канала', 'month_map': 'карта месяцев',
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
        'funnel': 'from drafts to channels', 'month_map': 'month map',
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
        'caption': 'мой год с AI · {archetype}. Собрано в AI Mindset Wrapped',
        'credit': 'собрано AI Mindset Wrapped', 'signature': 'AI Mindset Wrapped',
        'final_credit': 'собрано skill AI Mindset Wrapped · wrapped.lab.aimindset.org',
        'conference': 'конференция «/рефлексия»', 'lab': 'мини-лаба «Мой 2026 {итоги}»',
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
        'caption': 'my year with AI · {archetype}. Made with AI Mindset Wrapped',
        'credit': 'made with AI Mindset Wrapped', 'signature': 'AI Mindset Wrapped',
        'final_credit': 'made with the AI Mindset Wrapped skill · wrapped.lab.aimindset.org',
        'conference': '“/reflection” conference', 'lab': '“My 2026 {recap}” mini-lab',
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
        'regular': (copy['days'], fmt(totals['days'])), 'observer': (copy['versions'], fmt(len(models))),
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


def slide(copy, key, kind, **fields):
    return {'id': key, 'title': copy[key], 'type': kind, **fields}


def rank_rows(rows, limit=5):
    return [fact(short(row['name'], 48), fmt(row['count'])) for row in rows[:limit]]


def month_values(data, start, end, observed_only=False):
    if not start or not end:
        return [None] * 12
    start, end = max(start, data['period']['since']), min(end, data['period']['until'])
    result = [None] * 12
    values = data.get('months', {})
    for year in range(int(start[:4]), int(end[:4]) + 1):
        for index in range(12):
            month = f'{year}-{index + 1:02}'
            if start[:7] <= month <= end[:7]:
                count = values.get(month, {}).get('prompts', None if observed_only else 0)
                if type(count) is int and count >= 0:
                    result[index] = (result[index] or 0) + count
    return result


def tracked(url, location):
    return f'{url}?utm_source=github&utm_medium=skill&utm_campaign=wrapped-2026&utm_content={location}'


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
    return fact(title, text.replace('.', ',') if lang == 'ru' else text)


def valid_rank(rows):
    return sorted(
        (row for row in rows if isinstance(row, dict) and type(row.get('count')) is int and row['count'] > 0),
        key=lambda row: (-row['count'], row.get('name', '')),
    )


def tool_dna(data, lang):
    copy = PROFILE_COPY[lang]
    total = data['totals'].get('tool_calls', 0)
    rows = valid_rank(data['tools'])[:5]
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
        project = row.get('project')
        if type(project) is int and 0 <= project < len(data['projects']):
            alias = f"{COPY[lang]['project'].format(letter=project_letter(project))} / {alias}"
        path = row.get('path') or row.get('name')
        redacted.append(fact(alias, fmt(row['count'])))
        entries.append(fact(short(path, 90), fmt(row['count'])) if visible_names and path else redacted[-1])
    return {'id': 'file-paths', 'type': 'paths', 'title': copy['file_paths'], 'note': note,
            'entries': entries, 'share': {'entries': redacted}}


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


def deck(data, story, lang, accent, style, tone, credit, show_names=False, profile=None):
    copy = COPY[lang]
    profile_copy = PROFILE_COPY[lang]
    profile_spec = PROFILES.get(profile, {})
    prompt_caption, returns_caption, persona_caption = TONE[lang][tone]
    totals, period, cov = data['totals'], data['period'], data['coverage']
    year = period['until'][:4]
    label = year if period['since'][:4] == year else f"{period['since'][:4]}–{year}"
    name = short(data.get('name') or copy['you'], 44)
    window = f"{period['since']} / {period['until']}"
    heat = data['heatmap']
    streak = data['streak']
    models, extensions = data['models'], data.get('extensions', [])
    counts = profile_counts(data, profile)
    metrics = [(value, profile_spec['metrics'][key][lang == 'en']) for key, value in counts.items()]
    role = role_archetype(profile, counts, totals, heat, metrics, lang)
    active = bool(totals['prompts'] or totals['days'])
    archetype_key, archetype_name, bases = role or archetype(
        totals, streak['days'], heat, extensions, models, copy, lang, profile_spec.get('archetypes'))
    if not role and not active:
        archetype_name = ''
    art = glyphs(archetype_key, name, totals, year)
    days = copy['day_names'].split()
    weekdays = data.get('weekdays', [sum(row) for row in heat])
    peak_day = days[weekdays.index(max(weekdays))] if any(weekdays) else copy['no_data']
    peak = data['peak_hour']
    longest, biggest = data.get('longest_day'), data['biggest_day']
    project_list = data['projects'][:5]
    returns = [row.get('returns', max(0, row['count'] - 1)) for row in project_list]
    best_return = max(returns, default=0)
    private_projects = [
        fact(short(row['name'], 48), fmt(row['count']), f"{fmt(returns[i])} {copy['returns']}")
        for i, row in enumerate(project_list)
    ]
    public_projects = [
        {**row, 'title': copy['project'].format(letter=project_letter(i))}
        for i, row in enumerate(private_projects)
    ]
    visible_names = show_names or data.get('names') is True
    months = (month_values(data, period['since'], period['until'], observed_only=True)
              if profile == 'marketing' else month_values(data, cov['first_day'], cov['last_day']))
    git = data.get('git')
    quarter_rows = []
    for key in ('first', 'last'):
        row = data.get('quarters', {}).get(key)
        quarter_rows.append({
            'title': copy[key],
            'period': f"{row['since']} / {row['until']}" if row else '',
            'stats': [[row['prompts'], copy['prompts']], [row['days'], copy['days']]] if row else [],
        })
    core_stats = [[totals[key], copy[key]] for key in ('days', 'prompts') if totals[key]]
    share_stats = core_stats
    fictional = copy['example'] if data.get('fictional') is True else ''
    number = best_return or totals['prompts'] or None
    number_label = copy['one_project'] if best_return else prompts_label(number or 0, lang)
    number_text = returns_caption if best_return else prompt_caption
    highlight = next((item for item in metrics if item[0]), None)
    if highlight:
        number, number_label = highlight
        number_text = PROFILE_TONE[lang][tone].format(label=number_label)
        share_stats = [highlight] + core_stats[-1:]
    stickers = [[totals[key], copy[key]] for key in ('days', 'sessions') if totals[key]]
    if totals['prompts'] and (best_return or highlight):
        stickers.insert(0, [totals['prompts'], prompts_label(totals['prompts'], lang)])
    streak_entries = []
    if streak['days']:
        streak_entries.append(fact(copy['streak_days'], fmt(streak['days']), f"{streak['start']} / {streak['end']}"))
    if longest:
        streak_entries.append(fact(copy['longest'], f"{fmt(longest['hours'])} {copy['hours']}", longest['date']))
    if biggest:
        streak_entries.append(fact(copy['busiest'], fmt(biggest['prompts']), biggest['date']))
    slides = [
        slide(copy, 'cover', 'cover', name=name, sub=f"{copy['cover']} · {label}", art=art,
              example=fictional, number=number, number_label=number_label, year=year,
              number_title=copy['surprise'], stickers=stickers, cta=copy['open']),
        slide(copy, 'surprise', 'big', number=number,
              text=number_text if number else copy['empty'],
              note=window),
        slide(copy, 'months', 'metrics', values=months, note=copy['months_note'],
              stats=core_stats, git=git['months'] if git else None,
              git_note=f"{fmt(git['commits'])} · {copy['git_note']}" if git else ''),
        slide(copy, 'heat', 'heat', heat=heat, days=days, note=copy['heat_note'],
              entries=[fact(copy['peak'], f'{peak:02}:00' if peak is not None else copy['no_data']),
                       fact(copy['peak_day'], peak_day)]),
        slide(copy, 'streak', 'results', entries=streak_entries, note=copy['est'] if longest else ''),
        slide(copy, 'models', 'results',
              entries=[fact(short(row['name'], 48) if row['name'] != 'unknown' else copy['no_data'],
                            f"{row['share']:.1%}", fmt(row['count'])) for row in models[:5]],
              note=copy['model_note'] if models else ''),
        slide(copy, 'tools', 'results', entries=rank_rows(data['tools'], 3) + [
            {**row, 'title': f"MCP · {row['title']}"}
            for row in rank_rows(data.get('mcp_servers', data.get('mcp', [])), 2)
        ], note=copy['tool_note']),
        slide(copy, 'projects', 'results', entries=private_projects if visible_names else public_projects,
              note=copy['project_note'], summary=f"{fmt(data.get('project_returns', sum(returns)))} · {copy['return_count']}"),
        slide(copy, 'files', 'groups', groups=[(copy['extension'], rank_rows(extensions, 3)),
              (copy['language'], rank_rows(data.get('languages', []), 3))]
              + ([(copy['file_names'], rank_rows(data.get('files', []), 2))] if visible_names and data.get('files') else []),
              note=copy['work_note']),
        slide(copy, 'quarters', 'quarters', rows=quarter_rows, note=copy['quarter_note']),
        slide(copy, 'persona', 'persona', head=archetype_name, text=persona_caption, entries=bases,
              note=profile_copy['basis'] if role else copy['basis'], art=art),
        slide(copy, 'memory', 'memory', cards=story, text=copy['missing_memory'], note=copy['memory_prompt'], art=art[8:19]),
        slide(copy, 'share', 'share', name=name, persona=archetype_name, art=art,
              example=fictional, sub=f"{copy['cover']} · {label}",
              stats=share_stats, cta=copy['share_cta']),
        slide(copy, 'next', 'next', text=copy['next_text'], art=art[6:16], items=[
            {'title': copy['conference'], 'date': '15.12',
             'url': tracked('https://reflection-conference.lab.aimindset.org/', 'deck-reflection')},
            {'title': copy['lab'], 'date': '19.12',
             'url': tracked('https://my-2026.lab.aimindset.org/', 'deck-my-2026')},
            {'title': copy['signature'], 'date': '', 'url': 'https://t.me/ai_mind_set'},
        ]),
    ]
    cards = {card['id']: card for card in slides}
    if visible_names:
        cards['projects']['share'] = {**cards['projects'], 'entries': public_projects}
        cards['files']['share'] = {**cards['files'], 'groups': cards['files']['groups'][:2]}
    cards['files']['groups'] = [group for group in cards['files']['groups'] if group[1]]
    for key, present in {
        'surprise': number is not None, 'months': any(value is not None for value in months) or bool(git and git['months']),
        'heat': any(weekdays), 'streak': bool(streak_entries), 'models': bool(models),
        'tools': bool(cards['tools']['entries']), 'projects': bool(project_list),
        'files': bool(cards['files']['groups']),
        'quarters': any(value for row in quarter_rows for value, _ in row['stats']),
        'persona': bool(archetype_name), 'memory': bool(story or active),
    }.items():
        if not present:
            cards.pop(key)
    decisions = decision_log(data) if profile == 'founder' else []
    if counts or decisions:
        cards['profile'] = {
            'id': 'profile', 'type': 'results', 'title': profile_spec['title'][lang == 'en'],
            'entries': [fact(label, fmt(value)) for value, label in metrics],
            'note': PROFILE_NOTES[lang][profile][tone == 'roast'],
        }
        cards.pop('files', None)
    if profile == 'dev':
        dna = tool_dna(data, lang)
        paths = file_paths(data, lang, visible_names)
        if dna:
            cards['tools'] = dna
        if paths:
            cards['file-paths'] = paths
        if 'heat' in cards:
            cards['heat']['hours'] = data.get('hours') or [sum(column) for column in zip(*heat)]
    if profile == 'marketing':
        if counts:
            cards['profile'].update(type='funnel', title=profile_copy['funnel'],
                                    ratio=ratio(counts, 'texts', 'campaigns', profile_copy['text_ratio'], lang))
        if 'months' in cards and any(value is not None for value in months):
            cards['months'].update(type='month-map', title=profile_copy['month_map'], note=profile_copy['month_map_note'])
    if profile == 'founder' and 'profile' in cards:
        cards['profile'].update(
            type='register', ratio=ratio(counts, 'decisions', 'meetings', profile_copy['decision_ratio'], lang),
            decisions=decisions, columns=[profile_copy[key] for key in ('metric', 'total', 'date', 'decision_label')],
            share={'decisions': []})
        if decisions:
            cards['decision'] = {'id': 'decision', 'type': 'decision', 'title': profile_copy['decision'],
                                 **decisions[0], 'share': {'label': '', 'date': ''}}
    if profile_spec:
        priority = profile_spec['order']
        opening = ('cover', 'surprise') if profile == 'marketing' else ('cover', 'surprise', 'months')
        closing = ('persona', 'memory', 'share', 'next')
        middle = [key for key in cards if key not in (*opening, *priority, *closing)]
        slides = [cards[key] for key in (*opening, *priority, *middle, *closing) if key in cards]
    else:
        slides = list(cards.values())
    details = [
        copy['source'].format(kind={'claude-code': 'Claude Code', 'codex': 'Codex'}.get(kind, kind), **numbers)
        for kind, numbers in cov.get('by_source', {}).items()
    ]
    missing = dict(cov.get('missing', {}))
    if git and git.get('unreadable'):
        missing['git_unreadable_roots'] = git['unreadable']
    for key, value in missing.items():
        if key in GAPS:
            description = GAPS[key][lang == 'en']
            details.append(description if description.endswith('.') else f'{description} · {value}')
    return {
        'title': f"{name} · {copy['cover']} {label}", 'version': __version__, 'lang': lang,
        'theme': 'paper' if style == 'paper' else 'dark', 'style': style, 'accent': accent, 'profile': profile,
        'label': label, 'credit': credit or '', 'slides': slides, 'example': bool(fictional),
        'finalCredit': copy['final_credit'] if credit else '',
        'logo': 'data:image/png;base64,' + base64.b64encode((ASSETS / 'logo.png').read_bytes()).decode('ascii') if credit else '',
        'empty': copy['empty'], 'noData': copy['no_data'], 'names': visible_names,
        'coverage': {'summary': copy['coverage'].format(first=cov['first_day'] or copy['no_data'],
                      last=cov['last_day'] or copy['no_data'], **cov), 'details': details},
    }


def make_html(data):
    page = (ASSETS / 'index.html').read_text(encoding='utf-8')
    css = (ASSETS / 'wrapped.css').read_text(encoding='utf-8')
    style_sheet = STYLE_SHEETS.get(data['style'])
    if style_sheet:
        css += '\n' + (ASSETS / style_sheet).read_text(encoding='utf-8')

    def font_url(match):
        encoded = base64.b64encode((ASSETS / match[1]).read_bytes()).decode('ascii')
        return f"url('data:font/woff2;base64,{encoded}')"

    css = LOCAL_URL.sub(font_url, css)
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
    parser.add_argument('--style', choices=('aim', 'terminal', 'blue', 'paper', *STYLE_SHEETS))
    parser.add_argument('--profile', choices=PROFILES)
    parser.add_argument('--tone', choices=('warm', 'dry', 'roast'), default='warm')
    parser.add_argument('--lang', choices=('ru', 'en'), default='ru')
    parser.add_argument('--no-brand', action='store_true')
    parser.add_argument('--names', action='store_true', help='show project names in a legacy wrapped.json')
    parser.add_argument('--links', default=None, help=argparse.SUPPRESS)
    parser.add_argument('--share-url', default='https://t.me/ai_mind_set')
    parser.add_argument('--cards', type=Path, help='folder for HTML and share.txt; PNGs are made in the browser')
    parser.add_argument('-o', type=Path, default=Path('out/wrapped.html'))
    args = parser.parse_args(argv)
    if args.demo == bool(args.wrapped):
        parser.error('pass either --demo or wrapped.json [story.json]')
    if args.accent is not None and not re.fullmatch(r'#[\da-fA-F]{6}', args.accent, flags=re.ASCII):
        parser.error('--accent must be a color such as #7BE8BC')
    demo_dir = ROOT / 'examples/mira'
    source = demo_dir / 'wrapped.json' if args.demo else args.wrapped
    story_path = demo_dir / 'story.json' if args.demo else args.story
    try:
        data = json.loads(source.read_text(encoding='utf-8'))
        story = load_story(story_path)
        name = data.get('name') or ''
        by_name = hashlib.sha256(name.encode()).digest()[0] % len(PALETTE)
        style = args.style or THEME_STYLES.get(args.theme) or PROFILES.get(args.profile, {}).get('style', 'aim')
        accent = args.accent or STYLE_ACCENTS.get(style, PALETTE[by_name])
        credit = '' if args.no_brand else (args.links if args.links is not None else COPY[args.lang]['credit'])
        payload = deck(data, story, args.lang, accent, style, args.tone, credit, args.names, args.profile)
        if not re.fullmatch(r'https?://[^\s]+', args.share_url):
            raise ValueError('--share-url must be an http or https address')
        payload['shareUrl'] = args.share_url
        copy = COPY[args.lang]
        shared = next(s for s in payload['slides'] if s['id'] == 'share')
        caption = (copy['caption'].format(archetype=shared['persona']) if shared['persona'] else
                   f"{copy['cover']} · {copy['signature']}")
        payload['caption'] = ' · '.join(filter(None, (shared['example'], caption,
            'https://wrapped.lab.aimindset.org/make/?utm_source=telegram&utm_medium=comment&utm_campaign=wrapped-2026&utm_content=share')))
        if args.cards:
            args.o = args.cards / args.o.name
        write_private(args.o, make_html(payload))
        if args.cards:
            write_private(args.o.parent / 'share.txt', payload['caption'] + '\n' + args.share_url + '\n')
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(2, f'build: {error}\n')
    print(f'{args.o} · {len(payload["slides"])} cards · {payload["coverage"]["summary"]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
