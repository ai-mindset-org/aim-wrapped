#!/usr/bin/env python3
"""Build a self-contained AI Mindset Wrapped page."""

import argparse
import base64
from datetime import date
import html
import json
from pathlib import Path
import re
import sys

from collect import write_private


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
CREDIT = 'собрано aim-wrapped · t.me/ai_mind_set'
MIME = {'.png': 'image/png', '.woff2': 'font/woff2'}
LOCAL_URL = re.compile(r"url\(['\"]?((?:fonts/[\w.-]+)|logo\.png)['\"]?\)")
SCRIPT = re.compile(r'<script src="([\w.-]+)"></script>')

COPY = {
    'ru': {
        'cover': 'Мой год с AI', 'open': 'Смотреть', 'demo': 'вымышленный пример',
        'dates': 'Первый день и сегодня', 'first': 'Первый день в логах', 'last': 'Последний день в логах',
        'today': 'Сегодня', 'in_history': 'По этому компьютеру', 'none': 'Нет данных',
        'activity': 'Дни с AI', 'active': 'дней с AI по доступной истории',
        'streak': 'Самая длинная серия: {days} дн. подряд. Активное время: {hours} ч, оценка.',
        'year': 'Год по месяцам', 'requests': 'запросов', 'sessions': 'сессий', 'words': 'слов в запросах',
        'months_note': 'Запросы по месяцам. Точка обозначает месяц вне наблюдаемого периода.',
        'heat': 'Ритм недели', 'heat_kicker': 'День недели × час', 'weekdays': 'пн вт ср чт пт сб вс',
        'heat_note': 'Запросы по местному времени.', 'peak': 'Пиковый час: {hour}:00.',
        'biggest': 'Самый большой день: {date}, {count} зап.',
        'models': 'Модели', 'models_note': 'Доля среди ответов в доступных логах.',
        'tools': 'Инструменты', 'skills': 'Skills', 'mcp': 'MCP', 'changes': 'Следы работы',
        'created': 'Файлов создано', 'edited': 'Файлов изменено', 'lines': 'Строки',
        'agents': 'Запуски субагентов', 'compactions': 'Компакты и прерывания',
        'tokens': 'Токены по отчётам', 'languages': 'Языки файлов',
        'projects': 'Проекты', 'project': 'Проект {number}', 'project_note': 'Сессии по имени рабочей папки.',
        'hide_note': 'Названия скрыты в выгрузке.', 'empty_list': 'В доступных логах записей нет.',
        'theme': 'Тема года', 'project_months': 'Проекты по месяцам', 'through_year': 'На протяжении года',
        'private_activity': 'Работа над проектом', 'growth': 'Что выросло', 'word': 'Слово года',
        'archetype': 'Архетип года', 'forecast': 'Прогноз на 2027', 'next': 'Дальше',
        'conference': 'Конференция «/рефлексия»', 'lab': 'Мини-лаба «Мой 2026 {итоги}»',
        'channel': 'Канал AI Mindset', 'dec15': '15.12', 'dec19': 'с 19.12', 'telegram': 'Telegram',
        'coverage': '{files_read}/{files_total} файлов · {first} → {last}',
        'source': '{kind}: {files_read}/{files_total} файлов, {sessions} сессий',
        'gaps': {
            'malformed_rows': 'Строк с ошибкой чтения: {}.',
            'unreadable_files': 'Файлов прочитано частично или недоступно: {}.',
            'zstd_missing_files': 'Сжатых файлов пропущено без zstd: {}.',
            'duplicate_files': 'Дубликатов сессий пропущено: {}.',
            'missing_claude-code_logs': 'Локальные логи Claude Code отсутствуют.',
            'missing_codex_logs': 'Локальные логи Codex отсутствуют.',
            'history_only_prompts': 'Запросов восстановлено из истории Claude Code: {}.',
            'history_only_sessions': 'Сессий с запросами из истории Claude Code: {}.',
            'unlogged_activity': 'В охват входят сохранившиеся локальные логи. Изменения файлов через произвольные команды учитываются частично.',
        },
        'archetypes': {
            'builder': ('Строитель', 'В логах остались десятки файлов, которые появились или изменились за год.'),
            'orchestrator': ('Оркестратор', 'Часть работы шла через субагентов и отдельные задачи.'),
            'connector': ('Связующий', 'Ты регулярно подключал к работе внешние инструменты через MCP.'),
            'craftsperson': ('Настройщик', 'Повторяющиеся задачи проходили через навыки.'),
            'regular': ('Практик', 'В доступной истории есть длинная серия дней с AI.'),
            'night': ('Ночной исследователь', 'Заметная часть запросов пришлась на поздний вечер и ночь.'),
            'explorer': ('Экспериментатор', 'Модели в твоей истории менялись достаточно часто, чтобы набралось несколько разных.'),
            'observer': ('Наблюдатель', 'На карточках собралось то, что сохранилось в локальной истории.'),
        },
    },
    'en': {
        'cover': 'My year with AI', 'open': 'Start', 'demo': 'fictional example',
        'dates': 'First day and today', 'first': 'First day in logs', 'last': 'Latest day in logs',
        'today': 'Today', 'in_history': 'On this computer', 'none': 'No data',
        'activity': 'Days with AI', 'active': 'days with AI in the available history',
        'streak': 'Longest streak: {days} days. Estimated active time: {hours} h.',
        'year': 'Year by month', 'requests': 'prompts', 'sessions': 'sessions', 'words': 'words in prompts',
        'months_note': 'Prompts by month. A dot marks a month outside the observed period.',
        'heat': 'Weekly rhythm', 'heat_kicker': 'Day of week × hour', 'weekdays': 'Mon Tue Wed Thu Fri Sat Sun',
        'heat_note': 'Prompts in local time.', 'peak': 'Peak hour: {hour}:00.',
        'biggest': 'Busiest day: {date}, {count} prompts.',
        'models': 'Models', 'models_note': 'Share of answers in the available logs.',
        'tools': 'Tools', 'skills': 'Skills', 'mcp': 'MCP', 'changes': 'Work in numbers',
        'created': 'Files created', 'edited': 'Files modified', 'lines': 'Lines',
        'agents': 'Subagent launches', 'compactions': 'Compactions and interruptions',
        'tokens': 'Reported tokens', 'languages': 'File languages',
        'projects': 'Projects', 'project': 'Project {number}', 'project_note': 'Sessions by working folder.',
        'hide_note': 'Names hidden in exports.', 'empty_list': 'No records in the available logs.',
        'theme': 'Theme of the year', 'project_months': 'Projects by month', 'through_year': 'Throughout the year',
        'private_activity': 'Project work', 'growth': 'What grew', 'word': 'Word of the year',
        'archetype': 'Archetype', 'forecast': 'Looking ahead to 2027', 'next': 'Next',
        'conference': '“/reflection” conference', 'lab': '“My 2026 {recap}” mini-lab',
        'channel': 'AI Mindset channel', 'dec15': '15 Dec', 'dec19': 'From 19 Dec', 'telegram': 'Telegram',
        'coverage': '{files_read}/{files_total} files · {first} → {last}',
        'source': '{kind}: {files_read}/{files_total} files, {sessions} sessions',
        'gaps': {
            'malformed_rows': 'Invalid log records: {}.',
            'unreadable_files': 'Partly read or inaccessible files: {}.',
            'zstd_missing_files': 'Compressed files skipped because zstd is unavailable: {}.',
            'duplicate_files': 'Duplicate session files skipped: {}.',
            'missing_claude-code_logs': 'No local Claude Code logs found.',
            'missing_codex_logs': 'No local Codex logs found.',
            'history_only_prompts': 'Prompts recovered from Claude Code history: {}.',
            'history_only_sessions': 'Sessions with prompts recovered from Claude Code history: {}.',
            'unlogged_activity': 'Coverage is limited to surviving local logs. File edits made through arbitrary commands are only partly visible.',
        },
        'archetypes': {
            'builder': ('Builder', 'The logs captured dozens of files you created or changed this year.'),
            'orchestrator': ('Orchestrator', 'You sent part of the work to subagents with tasks of their own.'),
            'connector': ('Connector', 'External tools were a regular part of your work through MCP.'),
            'craftsperson': ('Craftsperson', 'Skills carried recurring tasks through the year.'),
            'regular': ('Regular', 'The available history includes a long streak of days with AI.'),
            'night': ('Night researcher', 'A sizeable share of your prompts arrived late at night.'),
            'explorer': ('Experimenter', 'You tried several models over the course of the year.'),
            'observer': ('Observer', 'These cards reflect what is visible in the local history.'),
        },
    },
}


def archetype(data):
    totals, heat = data['totals'], data['heatmap']
    night = sum(sum(row[:5]) + sum(row[22:]) for row in heat)
    if totals.get('subagents', 0) >= 25:
        return 'orchestrator'
    if totals.get('tool_calls', 0) >= 50 and totals.get('mcp_calls', 0) / totals['tool_calls'] >= 0.25:
        return 'connector'
    if totals.get('skill_calls', 0) >= 20:
        return 'craftsperson'
    if totals.get('files_created', 0) + totals.get('files_modified', 0) >= 60:
        return 'builder'
    if data['streak']['days'] >= 14:
        return 'regular'
    if totals['prompts'] >= 30 and night / totals['prompts'] >= 0.35:
        return 'night'
    if sum(row.get('count', 0) >= 3 for row in data['models'] if row['name'] != 'unknown') >= 4:
        return 'explorer'
    return 'observer'


def slide(key, title, kind, **fields):
    return {'id': key, 'title': title, 'type': kind, 'theme': 'ink', **fields}


def fact(title, value='', text=''):
    return {'title': title, 'value': str(value), 'text': text}


def facts(key, title, entries, note=''):
    return slide(key, title, 'results', head=title, entries=entries, note=note)


def short(text, limit):
    text = ' '.join(text.split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + '…'


def story_field(value, label, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f'{label} must contain 1 to {limit} characters')
    if '\N{EM DASH}' in value:
        raise ValueError(f'{label} contains a long dash')
    return value.strip()


def load_story(path):
    if path is None:
        return {}
    raw = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(raw, dict):
        raise ValueError('story must be an object')
    out = {}
    for key, low, high in [('themes', 3, 5), ('growth', 1, 2)]:
        rows = raw.get(key)
        if not isinstance(rows, list) or not low <= len(rows) <= high:
            raise ValueError(f'{key} must contain {low} to {high} items')
        out[key] = [
            {'title': story_field(row.get('title'), f'{key}.title', 48),
             'text': story_field(row.get('text'), f'{key}.text', 260)}
            for row in rows
        ]
    month_rows = raw.get('months')
    if not isinstance(month_rows, list) or not 1 <= len(month_rows) <= 12:
        raise ValueError('months must contain 1 to 12 items')
    months = {}
    for row in month_rows:
        month = row.get('month')
        if type(month) is not int or not 1 <= month <= 12 or month in months:
            raise ValueError('months need unique month numbers from 1 to 12')
        months[month] = story_field(row.get('label'), 'months.label', 24)
    out['months'] = months
    word = raw.get('word', {})
    out['word'] = {'title': story_field(word.get('title'), 'word.title', 32),
                   'text': story_field(word.get('text'), 'word.text', 200)}
    out['forecast'] = story_field(raw.get('forecast'), 'forecast', 260)
    return out


def story_slides(story, copy):
    if not story:
        return [], None
    cards = []
    for group in ('theme', 'growth', 'word'):
        if group == 'growth':
            month_cards = [{'m': m, 'code': text} for m, text in story['months'].items()]
            timeline = slide('project-months', copy['project_months'], 'timeline',
                             head=copy['project_months'], kicker=copy['through_year'], items=month_cards)
            timeline['share'] = timeline | {
                'items': [{'m': m, 'code': copy['private_activity']} for m in story['months']],
            }
            cards.append(timeline)
        rows = {'theme': story['themes'], 'growth': story['growth'], 'word': [story['word']]}[group]
        for index, row in enumerate(rows, 1):
            cards.append(slide(f'{group}-{index}', row['title'], 'note',
                               kicker=copy[group], text=row['text'], sign=row['title']))
    forecast = slide('forecast', copy['forecast'], 'note', kicker=copy['forecast'], text=story['forecast'], sign='2027')
    return cards, forecast


def month_values(data, year):
    first, last = data['coverage']['first_day'], data['coverage']['last_day']
    start, end = data['period']['since'][:7], data['period']['until'][:7]
    observed_start = max(first[:7], start) if first else ''
    observed_end = min(last[:7], end) if last else ''
    return [
        data['months'].get(month, {}).get('prompts', 0) if observed_start <= month <= observed_end else None
        for month in (f'{year}-{number:02}' for number in range(1, 13))
    ]


def cover_dates(data, copy, demo):
    cov = data['coverage']
    if demo:
        today = data['period']['until']
    else:
        today = date.today().isoformat()
    title = copy['dates']
    return facts('dates', title, [
        fact(copy['first'], cov['first_day'] or copy['none']),
        fact(copy['last'], cov['last_day'] or copy['none']),
        fact(copy['today'], today),
    ], copy['in_history'])


def fmt(number):
    return f'{number:,}'.replace(',', '\u202f')


def tracked(url, location):
    return f'{url}?utm_source=github&utm_medium=skill&utm_campaign=wrapped-2026&utm_content={location}'


def private_copy(slide_data, names, replacement):
    if not names:
        return
    names = sorted((name for name in set(names) if name), key=len, reverse=True)
    pattern = re.compile(r'(?<!\w)(?:' + '|'.join(map(re.escape, names)) + r')(?!\w)', re.IGNORECASE)

    def scrub(value):
        if isinstance(value, str):
            return pattern.sub(lambda _: replacement, value)
        if isinstance(value, list):
            return [scrub(item) for item in value]
        if isinstance(value, dict):
            return {key: (item if key in {'id', 'type', 'theme', 'url'} else scrub(item))
                    for key, item in value.items()}
        return value

    safe = scrub(slide_data.get('share', slide_data))
    safe.pop('share', None)
    if safe != slide_data:
        slide_data['share'] = safe


def deck(data, story, lang, accent, links, demo):
    copy = COPY[lang]
    totals, period, cov = data['totals'], data['period'], data['coverage']
    year = period['until'][:4]
    label = year if period['since'][:4] == year else f"{period['since'][:4]}–{year}"
    name = short(data.get('name') or '', 44)
    sub = ' · '.join(item for item in (name, label, copy['demo'] if demo else '') if item)
    first, last = cov['first_day'] or copy['none'], cov['last_day'] or copy['none']
    peak, busiest = data['peak_hour'], data['biggest_day']
    heat_caption = ' '.join([
        copy['heat_note'],
        copy['peak'].format(hour=f'{peak:02}') if peak is not None else '',
        copy['biggest'].format(date=busiest['date'], count=fmt(busiest['prompts'])) if busiest else '',
    ]).strip()
    model_rows = [fact(short(row['name'] if row['name'] != 'unknown' else copy['none'], 45),
                       f"{row['share']:.1%}", fmt(row['count'])) for row in data['models'][:6]]
    tool_rows = [fact(short(row['name'], 52), fmt(row['count'])) for row in data['tools'][:5]]

    def list_text(rows):
        return ' · '.join(f"{short(row['name'], 22)} {fmt(row['count'])}" for row in rows[:3])

    project_rows = [fact(short(row['name'], 58), fmt(row['count'])) for row in data['projects']]
    project_share = [fact(copy['project'].format(number=index) if row.get('private', True)
                          else short(row['name'], 58), fmt(row['count']))
                     for index, row in enumerate(data['projects'], 1)]
    projects = facts('projects', copy['projects'], project_rows, copy['project_note'] if project_rows else copy['empty_list'])
    private_names = [row['name'] for row in data['projects'] if row.get('private', True)]
    if private_names:
        projects['share'] = facts('projects', copy['projects'], project_share, copy['hide_note'])
    stories, forecast = story_slides(story, copy)
    archetype_name, archetype_text = copy['archetypes'][archetype(data)]
    years = range(int(period['since'][:4]), int(year) + 1)
    if len(years) > 20:
        raise ValueError('a Wrapped deck supports a period of up to 20 calendar years')
    month_cards = []
    for calendar_year in years:
        prefix = str(calendar_year)
        in_year = [metrics for month, metrics in data['months'].items() if month.startswith(prefix + '-')]
        label_text = copy['year'] + (f' · {prefix}' if len(years) > 1 else '')
        month_cards.append(slide(
            f'year-{prefix}', label_text, 'metrics', head=label_text,
            value=sum(month['prompts'] for month in in_year), label=copy['requests'],
            stats=([[totals['sessions'], copy['sessions']]] if len(years) == 1 else [])
            + [[sum(month['words'] for month in in_year), copy['words']]],
            glyph=' + ', values=month_values(data, prefix), note=copy['months_note'],
        ))
    slides = [
        slide('cover', copy['cover'], 'cover', kicker='AIM WRAPPED', head=copy['cover'], sub=sub,
              cta=copy['open'], bg=['{ ai }', '// year', '> wrapped']),
        cover_dates(data, copy, demo),
        slide('activity', copy['activity'], 'big', kicker=copy['activity'], num=totals['days'],
              text=copy['active'], small=copy['streak'].format(
                  days=data['streak']['days'], hours=totals['active_hours_estimate'])),
        *month_cards,
        slide('heat', copy['heat'], 'heat', head=copy['heat'], kicker=copy['heat_kicker'], heat=data['heatmap'],
              days=copy['weekdays'].split(), caption=heat_caption),
        facts('models', copy['models'], model_rows, copy['models_note'] if model_rows else copy['empty_list']),
        facts('tools', copy['tools'], tool_rows, '' if tool_rows else copy['empty_list']),
        facts('skills', f"{copy['skills']} + MCP", [
            fact(copy['skills'], fmt(totals['skill_calls']), list_text(data['skills'])),
            fact(copy['mcp'], fmt(totals['mcp_calls']), list_text(data['mcp'])),
            fact(copy['agents'], fmt(totals['subagents']), list_text(data['agents'])),
            fact(copy['compactions'], f"{totals['compactions']} / {totals['interruptions']}"),
        ]),
        facts('changes', copy['changes'], [
            fact(copy['created'], fmt(totals['files_created'])), fact(copy['edited'], fmt(totals['files_modified'])),
            fact(copy['lines'], f"+{fmt(totals['lines_added'])} / −{fmt(totals['lines_removed'])}"),
            fact(copy['languages'], text=list_text(data['languages'])),
            fact(copy['tokens'], fmt(data['tokens'].get('total', 0))),
        ]),
        projects,
        *stories,
        slide('archetype', copy['archetype'], 'note', kicker=copy['archetype'], text=archetype_text, sign=archetype_name),
    ]
    if forecast:
        slides.append(forecast)
    slides.append(slide('next', copy['next'], 'cta', kicker='AI MINDSET', head=copy['next'],
                        bg=['2027', '// next'], items=[
        {'when': copy['dec15'], 'what': copy['conference'], 'host': 'AI Mindset',
         'url': tracked('https://reflection-conference.lab.aimindset.org/', 'deck-reflection')},
        {'when': copy['dec19'], 'what': copy['lab'], 'host': 'AI Mindset',
         'url': tracked('https://my-2026.lab.aimindset.org/', 'deck-my-2026')},
        {'when': copy['telegram'], 'what': copy['channel'], 'url': 'https://t.me/ai_mind_set'},
    ]))
    for card in slides:
        private_copy(card, private_names, copy['private_activity'])
    details = [
        copy['source'].format(kind={'claude-code': 'Claude Code', 'codex': 'Codex'}.get(kind, kind), **numbers)
        for kind, numbers in cov.get('by_source', {}).items()
    ]
    details.extend(copy['gaps'].get(key, key + ': {}').format(value)
                   for key, value in cov.get('missing', {}).items())
    return {
        'title': f'AI Mindset Wrapped {label}', 'brand': 'AI Mindset', 'label': label, 'lang': lang,
        'accent': accent, 'links': links, 'slides': slides,
        'coverage': {'summary': copy['coverage'].format(first=first, last=last, **cov), 'details': details},
    }


def data_url(filename):
    path = ASSETS / filename
    return f'data:{MIME[path.suffix]};base64,' + base64.b64encode(path.read_bytes()).decode('ascii')


def make_html(data):
    page = (ASSETS / 'index.html').read_text(encoding='utf-8')
    css = (ASSETS / 'wrapped.css').read_text(encoding='utf-8')
    css = LOCAL_URL.sub(lambda match: f"url('{data_url(match[1])}')", css)
    css = re.sub(r'(--red:)#[\da-fA-F]{6}', lambda match: match[1] + data['accent'], css, count=1)
    js_data = json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    js_data = js_data.replace('<', r'\u003c').replace('>', r'\u003e').replace('&', r'\u0026')
    page = page.replace('lang="ru"', f'lang="{data["lang"]}"', 1)
    page = page.replace('<title>AI Mindset Wrapped</title>', f'<title>{html.escape(data["title"])}</title>', 1)
    page = page.replace('<link rel="stylesheet" href="wrapped.css">',
                        f'<link rel="icon" href="{data_url("logo.png")}"><style>\n{css}\n</style>', 1)
    page = page.replace('<!-- WRAPPED_DATA -->', f'<script>window.__WRAPPED__={js_data};</script>', 1)
    return SCRIPT.sub(lambda match: '<script>\n' + (ASSETS / match[1]).read_text(encoding='utf-8') + '\n</script>', page)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('wrapped', nargs='?', type=Path)
    parser.add_argument('story', nargs='?', type=Path)
    parser.add_argument('--demo', action='store_true')
    parser.add_argument('--accent', default='#D92027')
    parser.add_argument('--lang', choices=('ru', 'en'), default='ru')
    parser.add_argument('--links', default=CREDIT, help='card credit, or empty to hide it')
    parser.add_argument('-o', type=Path, default=Path('out/wrapped.html'))
    args = parser.parse_args(argv)
    if args.demo == bool(args.wrapped):
        parser.error('pass either --demo or wrapped.json [story.json]')
    if not re.fullmatch(r'#[\da-fA-F]{6}', args.accent, flags=re.ASCII):
        parser.error('--accent must be a color such as #D92027')
    source = ROOT / 'examples/demo.json' if args.demo else args.wrapped
    story_path = ROOT / 'examples/demo-story.json' if args.demo else args.story
    try:
        data = json.loads(source.read_text(encoding='utf-8'))
        story = load_story(story_path)
        payload = deck(data, story, args.lang, args.accent, args.links, args.demo)
        write_private(args.o, make_html(payload))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(2, f'build: {error}\n')
    print(f'{args.o} · {len(payload["slides"])} cards · {payload["coverage"]["summary"]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
