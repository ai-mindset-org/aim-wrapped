#!/usr/bin/env python3
"""Build a self-contained AI Mindset Wrapped page."""

import argparse
import base64
import hashlib
import html
import json
import math
from pathlib import Path
import random
import re
import sys

from collect import write_private


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
PALETTE = ('#D92027', '#7BE8BC', '#FFC46B', '#B4A3FF', '#67D4FF', '#F986B6', '#C9E46D', '#F2A08B')
LOCAL_URL = re.compile(r"url\(['\"]?(fonts/[\w.-]+)['\"]?\)")
SCRIPT = re.compile(r'<script src="([\w.-]+)"></script>')

COPY = {
    'ru': {
        'cover': 'Мой год с AI', 'you': 'Твой год', 'promise': 'Это твой год с AI',
        'example': 'вымышленный пример', 'open': 'Смотреть год', 'surprise': 'Число года',
        'months': 'Год по месяцам', 'heat': 'Ритм недели', 'streak': 'Серия и длинный день',
        'models': 'Твои модели', 'tools': 'Твои инструменты', 'projects': 'Твои проекты',
        'files': 'С чем ты работал', 'quarters': 'Как изменился год', 'persona': 'Архетип года',
        'memory': 'Что осталось с тобой', 'share': 'Твой год в карточке', 'next': 'Что дальше',
        'prompts': 'запросов', 'days': 'дней с AI', 'sessions': 'сессий',
        'months_note': 'Точка – месяц вне охвата. Подчёркивание – 0 запросов.',
        'empty': 'В доступных логах записей нет.',
        'no_data': 'Нет данных', 'day_names': 'пн вт ср чт пт сб вс',
        'heat_note': 'Запросы по местному времени. Точка – 0 запросов.',
        'peak': 'Пиковый час', 'peak_day': 'Самый активный день недели',
        'streak_days': 'Дней подряд', 'longest': 'Самый длинный день',
        'busiest': 'Максимум запросов за день', 'hours': 'ч', 'est': 'Активное время по интервалам из логов, оценка.',
        'model_note': 'Доли среди ответов в доступных логах.',
        'tool_note': 'Вызовы инструментов. MCP-серверы выделены отдельно.',
        'project_note': 'Возврат – каждая следующая сессия в той же рабочей папке.',
        'project': 'Проект {letter}', 'returns': 'возвратов', 'return_count': 'Возвратов за период',
        'extension': 'Расширения', 'language': 'Языки файлов', 'file_names': 'Имена файлов',
        'work_note': 'По операциям создания и изменения файлов, найденным в логах.',
        'git_note': 'Коммиты в выбранных локальных репозиториях',
        'first': 'Первая четверть', 'last': 'Последняя четверть',
        'quarter_note': 'Четверти выбранного периода по календарным дням.',
        'night': 'Запросы с 22:00 до 05:00', 'changes': 'Создано и изменено файлов',
        'writing': 'Изменения документов и таблиц', 'mcp': 'Вызовы через MCP',
        'versions': 'Модели в логах', 'basis': 'Игровая метка по ритму и составу работы.',
        'missing_memory': 'Вспомни один момент, когда AI поменял ход конкретной задачи.',
        'memory_prompt': 'Что ты тогда сделал по-другому?', 'share_cta': 'Поделиться картинкой',
        'next_text': 'Какой приём этого года ты возьмёшь в следующий?',
        'credit': 'собрано AI Mindset Wrapped', 'signature': 'AI Mindset Wrapped',
        'conference': 'Конференция «/рефлексия»', 'lab': 'Мини-лаба «Мой 2026 {итоги}»',
        'coverage': '{files_read}/{files_total} файлов · {first} → {last}',
        'source': '{kind} · {files_read}/{files_total} файлов · {sessions} сессий',
    },
    'en': {
        'cover': 'My year with AI', 'you': 'Your year', 'promise': 'This is your year with AI',
        'example': 'fictional example', 'open': 'Start your year', 'surprise': 'Number of the year',
        'months': 'Year by month', 'heat': 'Weekly rhythm', 'streak': 'Streak and longest day',
        'models': 'Your models', 'tools': 'Your tools', 'projects': 'Your projects',
        'files': 'What you worked on', 'quarters': 'How your year changed', 'persona': 'Your archetype',
        'memory': 'What stayed with you', 'share': 'Your year on a card', 'next': 'What’s next',
        'prompts': 'prompts', 'days': 'days with AI', 'sessions': 'sessions',
        'months_note': 'A dot marks a month outside coverage. An underscore marks 0 prompts.',
        'empty': 'No records in the available logs.',
        'no_data': 'No data', 'day_names': 'Mon Tue Wed Thu Fri Sat Sun',
        'heat_note': 'Prompts in local time. A dot represents 0 prompts.',
        'peak': 'Peak hour', 'peak_day': 'Busiest weekday',
        'streak_days': 'Days in a row', 'longest': 'Longest day',
        'busiest': 'Most prompts in a day', 'hours': 'h', 'est': 'Active time estimated from logged intervals.',
        'model_note': 'Shares of replies in the available logs.',
        'tool_note': 'Tool calls, with MCP servers listed separately.',
        'project_note': 'Each session after the first in the same folder counts as a return.',
        'project': 'Project {letter}', 'returns': 'returns', 'return_count': 'Returns in the period',
        'extension': 'File extensions', 'language': 'File languages', 'file_names': 'File names',
        'work_note': 'Based on file creation and edit operations recorded in the logs.',
        'git_note': 'Commits in the selected local repositories',
        'first': 'First quarter', 'last': 'Last quarter',
        'quarter_note': 'Quarters of the selected period, measured in calendar days.',
        'night': 'Prompts from 22:00 to 05:00', 'changes': 'Files created and modified',
        'writing': 'Document and spreadsheet edits', 'mcp': 'Calls through MCP',
        'versions': 'Models in the logs', 'basis': 'A playful label based on your rhythm and work.',
        'missing_memory': 'Think of one moment when AI changed the course of a particular task.',
        'memory_prompt': 'What did you do differently?', 'share_cta': 'Share image',
        'next_text': 'Which habit from this year will you take into the next?',
        'credit': 'Made with AI Mindset Wrapped', 'signature': 'AI Mindset Wrapped',
        'conference': '“/reflection” conference', 'lab': '“My 2026 {recap}” mini-lab',
        'coverage': '{files_read}/{files_total} files · {first} → {last}',
        'source': '{kind} · {files_read}/{files_total} files · {sessions} sessions',
    },
}

TONE = {
    'ru': {
        'warm': ('Столько запросов ты оставил в доступной истории.', 'Столько раз ты снова открывал работу в одном проекте.',
                 'У этой работы был свой ритм. Вот где он виден.'),
        'dry': ('Запросы в доступных журналах.', 'Число повторных сессий в одном проекте.',
                'Три показателя за период.'),
        'roast': ('Похоже, «ещё один вопрос» повторялся весь год.', 'Похоже, у одного проекта был абонемент на возвращения.',
                  'Три улики. Все из твоих же логов.'),
    },
    'en': {
        'warm': ('This many prompts are visible in your history.', 'This many times you picked up work in one project again.',
                 'Your work found a rhythm. Here’s where it shows.'),
        'dry': ('Prompts in the available logs.', 'Repeat sessions in a single project.',
                'Three metrics for the selected period.'),
        'roast': ('Apparently “one more question” lasted all year.', 'One project seems to have had a return ticket.',
                  'Three clues, straight from your own logs.'),
    },
}

ARCHETYPES = {
    'night': ('Ночной исследователь', 'Night researcher'),
    'builder': ('Сборщик систем', 'System builder'),
    'editor': ('Редактор смыслов', 'Editorial explorer'),
    'connector': ('Связующий', 'Connector'),
    'regular': ('Практик', 'Steady practitioner'),
    'observer': ('Наблюдатель', 'Observer'),
}

GAPS = {
    'malformed_rows': ('Строк с ошибкой чтения', 'Unreadable rows'),
    'unreadable_files': ('Файлов прочитано частично или недоступно', 'Partly read or inaccessible files'),
    'zstd_missing_files': ('Сжатых файлов пропущено без zstd', 'Compressed files skipped without zstd'),
    'duplicate_files': ('Дубликатов сессий пропущено', 'Duplicate session files skipped'),
    'missing_claude-code_logs': ('Локальные логи Claude Code отсутствуют.', 'No local Claude Code logs found.'),
    'missing_codex_logs': ('Локальные логи Codex отсутствуют.', 'No local Codex logs found.'),
    'history_only_prompts': ('Запросов восстановлено из истории Claude Code', 'Prompts recovered from Claude Code history'),
    'history_only_sessions': ('Сессий с запросами из истории Claude Code', 'Sessions recovered from Claude Code history'),
    'unlogged_activity': ('Произвольные правки могут отсутствовать в логах.', 'Some edits may be absent from the logs.'),
    'git_unreadable_roots': ('Репозиториев Git пропущено', 'Git repositories skipped'),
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


def archetype(totals, streak, heat, extensions, models, copy, lang):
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
    selected = max(scores, key=scores.get) if totals['prompts'] or totals['days'] else 'observer'
    work = {
        'night': (copy['changes'], fmt(files)), 'builder': (copy['changes'], fmt(files)),
        'editor': (copy['writing'], fmt(documents)), 'connector': (copy['mcp'], fmt(mcp)),
        'regular': (copy['days'], fmt(totals['days'])), 'observer': (copy['versions'], fmt(len(models))),
    }
    bases = [fact(copy['night'], f'{night:.0%}' if totals['prompts'] else copy['no_data']),
             fact(copy['streak_days'], fmt(streak)), fact(*work[selected])]
    return ARCHETYPES[selected][lang == 'en'], bases


def glyphs(name, totals, year):
    material = [name, year, *(totals.get(key, 0) for key in ('prompts', 'days', 'sessions'))]
    rng = random.Random(int.from_bytes(hashlib.sha256(json.dumps(material).encode()).digest(), 'big'))
    spin, warp, bands = rng.uniform(-.62, .62), rng.uniform(2.5, 5), rng.randint(2, 4)
    center_x, center_y = rng.uniform(-.16, .16), rng.uniform(-.10, .10)
    rows = []
    for y in range(24):
        row = ''
        for x in range(48):
            u, v = (x - 23.5) / 22 - center_x, (y - 11.5) / 10 - center_y
            p, q = u * math.cos(spin) - v * math.sin(spin), u * math.sin(spin) + v * math.cos(spin)
            theta = math.atan2(q, p)
            radius = math.hypot(p, q) + .09 * math.sin(warp * theta + spin * 5)
            echo = abs(math.sin((radius * bands + .13 * math.cos(2 * theta)) * math.pi))
            if .26 < radius < .98 and echo < .66:
                row += rng.choice('=+#' if echo < .24 else ':/+')
            elif rng.random() < .045 or (radius < .26 and (x + y) % 4 == 0):
                row += '·'
            else:
                row += ' '
        rows.append(row)
    return rows


def fact(title, value='', text=''):
    return {'title': title, 'value': str(value), 'text': text}


def slide(copy, key, kind, **fields):
    return {'id': key, 'title': copy[key], 'type': kind, **fields}


def rank_rows(rows, limit=5):
    return [fact(short(row['name'], 48), fmt(row['count'])) for row in rows[:limit]]


def project_letter(number):
    if number < 26:
        return chr(ord('A') + number)
    return project_letter(number // 26 - 1) + project_letter(number % 26)


def month_values(data, start, end):
    if not start or not end:
        return [None] * 12
    start, end = max(start, data['period']['since']), min(end, data['period']['until'])
    result = [None] * 12
    values = data['months']
    for year in range(int(start[:4]), int(end[:4]) + 1):
        for index in range(12):
            month = f'{year}-{index + 1:02}'
            if start[:7] <= month <= end[:7]:
                result[index] = (result[index] or 0) + values.get(month, {}).get('prompts', 0)
    return result


def tracked(url, location):
    return f'{url}?utm_source=github&utm_medium=skill&utm_campaign=wrapped-2026&utm_content={location}'


def deck(data, story, lang, accent, theme, tone, credit, show_names=False):
    copy = COPY[lang]
    prompt_caption, returns_caption, persona_caption = TONE[lang][tone]
    totals, period, cov = data['totals'], data['period'], data['coverage']
    year = period['until'][:4]
    label = year if period['since'][:4] == year else f"{period['since'][:4]}–{year}"
    name = short(data.get('name') or copy['you'], 44)
    art = glyphs(name, totals, year)
    window = f"{period['since']} / {period['until']}"
    heat = data['heatmap']
    streak = data['streak']
    models, extensions = data['models'], data.get('extensions', [])
    archetype_name, bases = archetype(totals, streak['days'], heat, extensions, models, copy, lang)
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
    months = month_values(data, cov['first_day'], cov['last_day'])
    git = data.get('git')
    quarter_rows = []
    for key in ('first', 'last'):
        row = data.get('quarters', {}).get(key)
        quarter_rows.append({
            'title': copy[key],
            'period': f"{row['since']} / {row['until']}" if row else '',
            'stats': [[row['prompts'], copy['prompts']], [row['days'], copy['days']]] if row else [],
        })
    share_stats = [[totals['days'], copy['days']], [totals['prompts'], copy['prompts']]]
    slides = [
        slide(copy, 'cover', 'cover', name=name, sub=f"{copy['cover']} · {label}", art=art,
              example=copy['example'] if data.get('fictional') is True else '', promise=copy['promise'],
              scale=f"{fmt(totals['prompts'])} {prompts_label(totals['prompts'], lang)}", cta=copy['open']),
        slide(copy, 'surprise', 'big', number=best_return or totals['prompts'],
              text=(returns_caption if best_return else prompt_caption) if totals['prompts'] or best_return else copy['empty'],
              note=window, art=art[7:16]),
        slide(copy, 'months', 'metrics', values=months, note=copy['months_note'],
              stats=share_stats, git=git['months'] if git else None,
              git_note=f"{fmt(git['commits'])} · {copy['git_note']}" if git else ''),
        slide(copy, 'heat', 'heat', heat=heat, days=days, note=copy['heat_note'],
              entries=[fact(copy['peak'], f'{peak:02}:00' if peak is not None else copy['no_data']),
                       fact(copy['peak_day'], peak_day)]),
        slide(copy, 'streak', 'results', entries=[
            fact(copy['streak_days'], fmt(streak['days']), f"{streak['start']} / {streak['end']}" if streak['start'] else ''),
            fact(copy['longest'], f"{fmt(longest['hours'])} {copy['hours']}" if longest else copy['no_data'],
                 longest['date'] if longest else ''),
            fact(copy['busiest'], fmt(biggest['prompts']) if biggest else copy['no_data'],
                 biggest['date'] if biggest else ''),
        ], note=copy['est']),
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
              note=copy['basis'], art=art[10:18]),
        slide(copy, 'memory', 'memory', cards=story, text=copy['missing_memory'], note=copy['memory_prompt'], art=art[8:19]),
        slide(copy, 'share', 'share', name=name, persona=archetype_name, art=art[3:20],
              example=copy['example'] if data.get('fictional') is True else '', sub=f"{copy['cover']} · {label}",
              stats=share_stats, cta=copy['share_cta']),
        slide(copy, 'next', 'next', text=copy['next_text'], art=art[6:16], items=[
            {'title': copy['conference'], 'date': '15.12',
             'url': tracked('https://reflection-conference.lab.aimindset.org/', 'deck-reflection')},
            {'title': copy['lab'], 'date': '19.12',
             'url': tracked('https://my-2026.lab.aimindset.org/', 'deck-my-2026')},
            {'title': copy['signature'], 'date': '', 'url': 'https://t.me/ai_mind_set'},
        ]),
    ]
    if visible_names:
        projects = slides[7]
        projects['share'] = {**projects, 'entries': public_projects}
        files = slides[8]
        files['share'] = {**files, 'groups': files['groups'][:2]}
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
        'title': f"{name} · {copy['cover']} {label}", 'lang': lang, 'theme': theme, 'accent': accent,
        'label': label, 'credit': credit or '', 'slides': slides,
        'empty': copy['empty'], 'noData': copy['no_data'], 'names': visible_names,
        'coverage': {'summary': copy['coverage'].format(first=cov['first_day'] or copy['no_data'],
                      last=cov['last_day'] or copy['no_data'], **cov), 'details': details},
    }


def make_html(data):
    page = (ASSETS / 'index.html').read_text(encoding='utf-8')
    css = (ASSETS / 'wrapped.css').read_text(encoding='utf-8')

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
    parser.add_argument('wrapped', nargs='?', type=Path)
    parser.add_argument('story', nargs='?', type=Path)
    parser.add_argument('--demo', action='store_true')
    parser.add_argument('--accent', help='hex color, e.g. #7BE8BC')
    parser.add_argument('--theme', choices=('dark', 'paper'), default='dark')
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
        accent = args.accent or PALETTE[by_name]
        credit = '' if args.no_brand else (args.links if args.links is not None else COPY[args.lang]['credit'])
        payload = deck(data, story, args.lang, accent, args.theme, args.tone, credit, args.names)
        if not re.fullmatch(r'https?://[^\s]+', args.share_url):
            raise ValueError('--share-url must be an http or https address')
        payload['shareUrl'] = args.share_url
        payload['caption'] = f"Мой год с AI · {next(s['persona'] for s in payload['slides'] if s['id'] == 'share')}. Собрано skill AI Mindset Wrapped: https://wrapped.lab.aimindset.org/make/?utm_source=telegram&utm_medium=comment&utm_campaign=wrapped-2026&utm_content=share"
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
