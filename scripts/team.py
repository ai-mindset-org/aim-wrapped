#!/usr/bin/env python3
"""Командный срез AI Mindset Wrapped: несколько личных JSON → один экран команды.

Каждый участник собирает свой Wrapped у себя и передаёт только файл с цифрами.
Скрипт понимает два формата:
  * wrapped.json этого skill (scripts/collect.py);
  * aim-wrapped-<год>.json со стены команды AI Mindset (skill AIM-wrapped Миши Яценко).

Наружу идут только числа и имя, которое человек сам вписал. Тексты промптов,
пути и названия проектов в срез не попадают.

  python3 scripts/team.py a.json b.json c.json --team "AI Mindset" -o team.json
  python3 scripts/team.py examples/team/team.json --html out/team/index.html
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

NIGHT = (23, 0, 1, 2, 3, 4)


def plural(n, one, few, many):
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    return few if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else many


def fmt(n):
    return f'{n:,}'.replace(',', ' ')


def night_share(hours):
    total = sum(hours or []) or 0
    return round(sum(hours[h] for h in NIGHT) / total * 100, 1) if total and len(hours) == 24 else None


def person(raw, fallback):
    """Одна строка среза из личного файла любого из двух форматов."""
    n = lambda v: v or 0
    if raw.get('tool') == 'aim-wrapped':  # стена команды
        heat = (raw.get('days') or {}).get('heat') or {}
        months = {}
        for day, count in heat.items():
            months[day[:7]] = months.get(day[:7], 0) + (count or 0)
        return {
            'name': raw.get('name') or fallback,
            'hours': n((raw.get('hours') or {}).get('you')),
            'prompts': n((raw.get('talk') or {}).get('prompts')),
            'days': n((raw.get('days') or {}).get('active')),
            'streak': n((raw.get('days') or {}).get('longestStreak')),
            'bigday': n((raw.get('biggestDay') or {}).get('prompts')),
            'marathon': round(n((raw.get('longestSession') or {}).get('minutes')) / 60, 1) or None,
            'words': (raw.get('talk') or {}).get('agentWords'),
            'night': night_share((raw.get('clock') or {}).get('hours')),
            'months': months,
        }
    if 'totals' in raw and 'period' in raw:  # wrapped.json этого skill
        totals = raw['totals']
        return {
            'name': raw.get('name') or fallback,
            'hours': round(n(totals.get('active_hours_estimate'))),
            'prompts': n(totals.get('prompts')),
            'days': n(totals.get('days')),
            'streak': n((raw.get('streak') or {}).get('days')),
            'bigday': n((raw.get('biggest_day') or {}).get('prompts')),
            'marathon': None,
            'words': None,
            'night': night_share(raw.get('hours')),
            'months': {k: n(v.get('prompts')) for k, v in (raw.get('months') or {}).items()},
        }
    if 'people' in raw:  # уже готовый срез
        return None
    raise ValueError(f'{fallback}: неизвестный формат файла')


def merge(paths, team='', short=None):
    people = []
    for path in paths:
        raw = json.loads(Path(path).read_text(encoding='utf-8'))
        if 'people' in raw and 'board' not in raw:
            people.extend(raw['people'])
            team = team or raw.get('team', '')
            continue
        row = person(raw, Path(path).stem)
        people.append(row)
    if short:
        for row in people:
            row['name'] = short.get(row['name'], row['name'])
    people.sort(key=lambda row: -row['hours'])
    return {'version': 1, 'tool': 'aim-wrapped-team', 'team': team, 'people': people}


def slide(cut, lang='ru'):
    """Экран type=team для деки skill."""
    people = cut['people']
    count = len(people)
    total = {k: sum(row.get(k) or 0 for row in people) for k in ('hours', 'prompts', 'days')}
    words = [row['words'] for row in people if row.get('words')]
    months = {}
    for row in people:
        for key, value in (row.get('months') or {}).items():
            months[key] = months.get(key, 0) + value
    year = max(months)[:4] if months else ''
    values = [months.get(f'{year}-{m:02d}') or None for m in range(1, 13)] if year else []
    records = []
    best = lambda key: max((row for row in people if row.get(key)), key=lambda row: row[key], default=None)
    if (r := best('streak')):
        records.append({'v': f"{fmt(r['streak'])} {plural(r['streak'], 'день', 'дня', 'дней')} подряд", 'who': r['name']})
    if (r := best('marathon')):
        hours = round(r['marathon'])
        records.append({'v': f"{hours} {plural(hours, 'час', 'часа', 'часов')} в одной сессии", 'who': r['name']})
    if (r := best('bigday')):
        records.append({'v': f"{fmt(r['bigday'])} {plural(r['bigday'], 'промпт', 'промпта', 'промптов')} за день", 'who': r['name']})
    if (r := best('night')) and r['night'] >= 5:
        records.append({'v': f"{round(r['night'])}% промптов ночью", 'who': r['name']})
    stats = [[total['prompts'], plural(total['prompts'], 'промпт агенту', 'промпта агенту', 'промптов агенту')]]
    stats.append([str(round(sum(words) / 1e6, 1)).replace('.', ','), 'млн слов от агента'] if words and sum(words) >= 1e6
                 else [total['days'], plural(total['days'], 'активный день', 'активных дня', 'активных дней')])
    name = cut.get('team') or 'команда'
    return {
        'id': 'team', 'type': 'team', 'theme': 'ink', 'flow': True,
        'title': 'год с агентом · команда', 'head': 'год с агентом',
        'kicker': f'командный срез · {name}',
        'value': total['hours'],
        'label': f"{plural(total['hours'], 'час', 'часа', 'часов')} с агентом на {count} {plural(count, 'человека', 'человека', 'человек')}",
        'board': [[row['name'], row['hours']] for row in people],
        'stats': stats, 'records': records[:3], 'values': values,
        'note': 'каждый собрал свой Wrapped у себя и отдал в срез только цифры.',
        'tree': {'root': name, 'nodes': [{'title': row['name'], 'value': fmt(row['hours'])} for row in people[:6]]},
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('files', nargs='+', type=Path)
    parser.add_argument('--team', default='', help='название команды на экране')
    parser.add_argument('-o', '--out', type=Path, help='куда записать team.json')
    parser.add_argument('--html', type=Path, help='собрать страницу командного среза')
    parser.add_argument('--no-brand', action='store_true')
    args = parser.parse_args(argv)
    cut = merge(args.files, args.team)
    if not cut['people']:
        parser.error('в файлах нет ни одного человека')
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(cut, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    if args.html:
        import base64
        import build
        s = slide(cut)
        data = {
            'id': 'team-' + str(abs(hash(json.dumps(cut, sort_keys=True, ensure_ascii=False))) % 10 ** 12),
            'title': f"{cut.get('team') or 'команда'} · год с агентом", 'version': build.__version__,
            'lang': 'ru', 'style': 'aim', 'accent': '#D92027', 'profile': None, 'label': s['values'] and 'год',
            'credit': not args.no_brand,
            'mark': '' if args.no_brand else 'AI Mindset Wrapped · wrapped.lab.aimindset.org',
            'logo': '' if args.no_brand else 'data:image/png;base64,' + base64.b64encode((build.ASSETS / 'logo.png').read_bytes()).decode('ascii'),
            'slides': [s], 'example': False, 'empty': '',
            'coverage': {'summary': f"{len(cut['people'])} {plural(len(cut['people']), 'файл', 'файла', 'файлов')} участников, только цифры", 'details': []},
        }
        args.html.parent.mkdir(parents=True, exist_ok=True)
        args.html.write_text(build.make_html(data), encoding='utf-8')
    total = sum(row['hours'] for row in cut['people'])
    print(f"срез: {len(cut['people'])} чел. · {fmt(total)} ч" + (f' → {args.html}' if args.html else ''))


if __name__ == '__main__':
    main()
