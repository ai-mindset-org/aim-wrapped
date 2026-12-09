#!/usr/bin/env python3
"""Aggregate local Claude Code and Codex logs without exporting their text."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from hashlib import blake2b
import json
from math import isfinite
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile


CLAUDE_TYPES = {b'user', b'assistant', b'system', b'queue-operation'}
CODEX_TYPES = {b'session_meta', b'turn_context', b'event_msg', b'response_item',
               b'compacted', b'token_usage_record'}
CODEX_EVENTS = {b'user_message', b'agent_message', b'token_count', b'turn_aborted',
                b'task_started', b'turn_started', b'task_complete', b'turn_completed',
                b'context_compacted', b'thread_settings_applied', b'item_completed'}
CODEX_ITEMS = {b'UserMessage', b'AgentMessage', b'FileChange', b'SubAgentActivity',
               b'McpToolCall', b'FunctionCall', b'CustomToolCall', b'DynamicToolCall'}
CODEX_RESPONSE = {b'message', b'function_call', b'custom_tool_call',
                  b'function_call_output', b'custom_tool_call_output', b'web_search_call'}
LEADING_TYPE = re.compile(rb'^\s*\{\s*"type"\s*:\s*"([\w-]+)"')
CLAUDE_MARKERS = tuple(b'"type"' + sep + b'"' + kind + b'"'
                       for kind in sorted(CLAUDE_TYPES) for sep in (b':', b': '))
SKILL_PATH = re.compile(r'(?:^|[/\\])skills[/\\]([\w-]+)[/\\]SKILL\.md\b')
SKILL_READ = re.compile(
    r'(?<![\w.-])(?:cat|head|tail|sed|rg|awk|less|more|bat)(?![\w.-])'
    r'[^\n;|&]{0,240}?[/\\]skills[/\\]([\w-]+)[/\\]SKILL\.md\b'
)
TYPE_FIELD = re.compile(rb'"type"\s*:\s*"([A-Za-z_][A-Za-z_0-9-]*)"')
WORDS = re.compile(r"[^\W_]+(?:[-’'][^\W_]+)*", re.UNICODE)
ID_SUFFIX = re.compile(r'([a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})\.jsonl(?:\.zst)?$', re.I)
SAFE_LABEL = re.compile(r'[^\w./:@$+ -]', re.UNICODE)
LANGUAGE = {
    'py': 'Python', 'js': 'JavaScript', 'mjs': 'JavaScript', 'cjs': 'JavaScript',
    'jsx': 'JavaScript', 'ts': 'TypeScript', 'tsx': 'TypeScript', 'go': 'Go',
    'rs': 'Rust', 'rb': 'Ruby', 'sh': 'Shell', 'zsh': 'Shell', 'bash': 'Shell',
    'md': 'Markdown', 'mdx': 'Markdown', 'html': 'HTML', 'css': 'CSS', 'swift': 'Swift',
    'json': 'JSON', 'jsonl': 'JSON', 'yml': 'YAML', 'yaml': 'YAML', 'toml': 'TOML',
    'sql': 'SQL', 'kt': 'Kotlin', 'java': 'Java', 'c': 'C', 'h': 'C', 'cpp': 'C++',
    'hpp': 'C++', 'cs': 'C#', 'php': 'PHP', 'lua': 'Lua', 'vue': 'Vue', 'svelte': 'Svelte',
    'ipynb': 'Jupyter', 'r': 'R', 'tex': 'TeX',
}
ISO_FRACTION = re.compile(r'(?<=:\d{2})\.(\d+)')
GAP = 600
SHELL_TOOLS = {'bash', 'exec_command', 'exec', 'shell'}
READ_TOOLS = {'read', 'read_file'}
COMMANDS = {'git', 'rg', 'grep', 'find', 'ls', 'cat', 'head', 'tail', 'sed', 'awk', 'less', 'more',
            'bat', 'python', 'python3', 'node', 'npm', 'pnpm', 'uv', 'pytest', 'make', 'cargo', 'go',
            'curl', 'jq', 'wc', 'diff', 'gh', 'docker', 'test'}
VOICE = re.compile(r'^\{?voice\}?(?:[ ._-].*)?\.md$|^voice\.md$', re.I)
CONTEXT = re.compile(r'(?:^|[\s._-])\{context\}(?:$|[\s._-])', re.I)
POST = re.compile(r'(?:^|[\s._-])\{post\}(?:$|[\s._-])', re.I)
CAMPAIGN = re.compile(r'^(?:\{campaign\}|campaign)(?:$|[\s._-])', re.I)


def stamp(value):
    """JSON millisecond timestamps and ISO timestamps become Unix seconds."""
    try:
        if isinstance(value, (int, float)):
            seconds = float(value) / 1000 if value > 100_000_000_000 else float(value)
        else:
            iso = value.removesuffix('Z') + ('+00:00' if value.endswith('Z') else '')
            if '.' in iso:
                # Python 3.10 accepts three or six fractional digits.
                iso = ISO_FRACTION.sub(lambda match: '.' + match[1][:6].ljust(6, '0'), iso, count=1)
            seconds = datetime.fromisoformat(iso).timestamp()
        return seconds if isfinite(seconds) else None
    except (AttributeError, OSError, OverflowError, TypeError, ValueError):
        return None


def label(value):
    return SAFE_LABEL.sub('', str(value or '')).replace('/', ' ').replace('\\', ' ').strip()[:100]


def project_key(path):
    return os.path.normpath(path.replace('\\', '/')) if isinstance(path, str) and path else ''


def blocks(value):
    return [block for block in value if isinstance(block, dict)] if isinstance(value, list) else []


def mapping(value):
    return value if isinstance(value, dict) else {}


def text_body(value):
    if isinstance(value, str):
        return value
    return '\n'.join(block['text'] for block in blocks(value) if
                     block.get('type') in {'text', 'input_text', 'output_text'}
                     and isinstance(block.get('text'), str))


def human_text(value):
    value = value.strip()
    if not value or value.startswith((
        '<environment_context>', '<local-command-caveat>', '<local-command-stdout>',
        '<task-notification>', '<system-reminder>', '<user_action>', '<turn_aborted>',
        '# AGENTS.md instructions', '<permissions instructions>',
        '<collaboration_instructions>', '<resume-context>', '<subagent_notification>',
    )):
        return ''
    return value


def line_count(text):
    return text.count('\n') + int(bool(text) and not text.endswith('\n')) if isinstance(text, str) else 0


def diff_count(diff):
    if not isinstance(diff, str):
        return 0, 0
    return (sum(line.startswith('+') and not line.startswith('+++ ') for line in diff.splitlines()),
            sum(line.startswith('-') and not line.startswith('--- ') for line in diff.splitlines()))


def patch_changes(patch):
    """Read counts from apply_patch syntax, without retaining diff contents."""
    changes = []
    operation, filename, added, removed = '', '', 0, 0
    for line in [*patch.splitlines(), '*** End Patch']:
        if line.startswith(('*** Add File: ', '*** Update File: ', '*** Delete File: ', '*** End Patch')):
            if filename and operation != 'Delete':
                changes.append((filename, operation == 'Add', added, removed))
            match = re.match(r'^\*\*\* (Add|Update|Delete) File: (.+)$', line)
            if match:
                operation, filename = match.groups()
            else:
                filename = ''
            added = removed = 0
        elif filename:
            added += line.startswith('+')
            removed += line.startswith('-')
    return changes


def pick_records(line, source, patch_ids):
    """Cheap filter for large result blobs, keeping records needed for metrics."""
    if source == 'claude-code':
        first = LEADING_TYPE.match(line)
        if first:
            return first[1] in CLAUDE_TYPES
        # Older Claude writers put message.content before the envelope type.
        # Literal byte search rejects large attachment and tool blobs cheaply.
        return any(marker in line for marker in CLAUDE_MARKERS) or TYPE_FIELD.search(line) is None
    # The envelope fields are before content in current Codex writers. Search the
    # full line only for uncommon field ordering or unrecognized/malformed rows.
    first = TYPE_FIELD.search(line, 0, min(len(line), 640))
    if first is None:
        first = TYPE_FIELD.search(line)
    if first is None:
        return True
    outer = first[1]
    if outer not in CODEX_TYPES:
        return False
    if outer not in (b'event_msg', b'response_item'):
        return True
    # Some versions order payload fields differently. Ambiguous prefixes fall
    # through to the parser, except for known heavyweight outputs.
    second = TYPE_FIELD.search(line, first.end(), min(len(line), 1200))
    if second is None:
        return True
    subtype = second[1]
    if outer == b'response_item':
        if subtype in {b'function_call_output', b'custom_tool_call_output'}:
            return any(call.encode() in line for call in patch_ids)
        return subtype in CODEX_RESPONSE
    if subtype != b'item_completed':
        return subtype in CODEX_EVENTS
    item_type = TYPE_FIELD.search(line, second.end(), min(len(line), 1600))
    return item_type is None or item_type[1] in CODEX_ITEMS


def usage_values(usage):
    usage = mapping(usage)
    keys = {
        'input': ('input_tokens',),
        'output': ('output_tokens',),
        'cache_read': ('cached_input_tokens', 'cache_read_input_tokens'),
        'cache_write': ('cache_write_input_tokens', 'cache_creation_input_tokens'),
        'reasoning': ('reasoning_output_tokens',),
    }
    return Counter({name: next((usage[key] for key in aliases
                                if type(usage.get(key)) is int and usage[key] >= 0), 0)
                    for name, aliases in keys.items()})


class Metrics:
    def __init__(self, phrases=False, first_prompt=False):
        self.include_phrases = phrases
        self.include_first_prompt = first_prompt
        self.first_prompt = []
        self.phrases = Counter()
        self.counts = Counter()
        self.days = Counter()
        self.day_words = Counter()
        self.buckets = Counter()
        self.active_days = set()
        self.models = Counter()
        self.tools = Counter()
        self.mcp = Counter()
        self.skills = Counter()
        self.agents = Counter()
        self.tokens = Counter()
        self.files_created = set()
        self.files_modified = set()
        self.file_changes = Counter()
        self.artifacts = {}
        self.voice_reads = Counter()
        self.commands = Counter()
        self.month_projects = Counter()
        self.projects = Counter()
        self.intervals = []

    def prompt(self, at, words, text='', cwd=''):
        local = datetime.fromtimestamp(at)
        if self.include_first_prompt:
            candidate = (at, ' '.join(text.split())[:600])
            self.first_prompt[:] = [min(self.first_prompt + [candidate])]
        if self.include_phrases:
            self.phrases.update(extract_phrases(text))
        self.counts.update(prompts=1, words=words)
        self.days[local.date()] += 1
        self.day_words[local.date()] += words
        self.buckets[(local.weekday(), local.hour)] += 1
        if cwd:
            self.month_projects[(local.strftime('%Y-%m'), project_key(cwd))] += 1

    def activity(self, times):
        previous = None
        for now in sorted(set(times)):
            self.active_days.add(datetime.fromtimestamp(now).date())
            if previous is not None and 0 < now - previous <= GAP:
                if self.intervals and self.intervals[-1][1] == previous:
                    self.intervals[-1] = (self.intervals[-1][0], now)
                else:
                    self.intervals.append((previous, now))
            previous = now

    def file(self, path, cwd, created, added, removed, at=None):
        if not isinstance(path, str) or not path:
            return
        path = os.path.normpath(os.path.join(cwd or '', path.replace('\\', '/')))
        (self.files_created if created else self.files_modified).add(path)
        self.file_changes[path] += 1
        self.counts.update(lines_added=added, lines_removed=removed)
        if at is not None and Path(path).suffix.lower() in {'.md', '.mdx', '.txt', '.docx'}:
            self.artifacts[path] = min(self.artifacts.get(path, at), at)

    def tool(self, name, args, namespace='', cwd=''):
        name = label(name)
        if not name or '/' in name or '\\' in name:
            return
        namespace = label(namespace)
        server = ''
        if name.startswith('mcp__'):
            server = name.removeprefix('mcp__').rsplit('__', 1)[0]
        elif namespace.startswith('mcp__'):
            server = namespace.removeprefix('mcp__').rstrip('_')
            name = f'mcp__{server}__{name}'
        self.tools[name] += 1
        if server:
            self.mcp[server] += 1
        if name.lower() in {'skill', 'use_skill', 'load_skill'}:
            skill = label(args.get('skill') or args.get('name'))
            if skill:
                self.skills[skill] += 1
        if name.lower() in {'agent', 'task', 'spawn_agent', 'spawn_agents_on_csv'}:
            self.agents[label(args.get('subagent_type') or args.get('agent_type')) or 'agent'] += 1
        if name.lower() in {'read', 'read_file', 'bash', 'exec_command', 'exec', 'shell'}:
            target = args.get('file_path') or args.get('path') or args.get('command') or args.get('cmd') or ''
            if isinstance(target, str):
                pattern = SKILL_PATH if name.lower() in {'read', 'read_file'} else SKILL_READ
                for skill in set(pattern.findall(target)):
                    self.skills[skill] += 1
        if name.lower() in READ_TOOLS:
            self.voice_access(args.get('file_path') or args.get('path'), cwd)
        if name.lower() in SHELL_TOOLS:
            command = args.get('command') or args.get('cmd') or ''
            if not isinstance(command, str):
                return
            match = re.match(r'^\s*([a-z][a-z0-9_-]*)\b', command)
            executable = match[1] if match else ''
            if executable in COMMANDS:
                self.commands[(name, executable)] += 1
            if 'voice' in command.lower() and executable in {'cat', 'head', 'tail', 'less', 'more', 'bat'}:
                try:
                    parts = shlex.split(command.splitlines()[0])
                except ValueError:
                    return
                if not any(char in command for char in ';&|><`$\n'):
                    for target in set(parts[1:]):
                        self.voice_access(target, args.get('workdir') or cwd)

    def voice_access(self, target, cwd):
        if isinstance(target, str) and VOICE.fullmatch(Path(target).name):
            self.voice_reads[os.path.normpath(os.path.join(cwd or '', target))] += 1

    def merge(self, other):
        for field in ('counts', 'days', 'day_words', 'buckets', 'active_days', 'models', 'tools',
                      'mcp', 'skills', 'agents', 'tokens', 'files_created', 'files_modified', 'file_changes',
                      'projects', 'intervals', 'phrases', 'voice_reads', 'commands', 'month_projects'):
            target = getattr(self, field)
            if isinstance(target, list):
                target.extend(other.intervals)
            else:
                target.update(getattr(other, field))
        if other.first_prompt:
            self.first_prompt[:] = [min(self.first_prompt + other.first_prompt)]
        for path, at in other.artifacts.items():
            self.artifacts[path] = min(self.artifacts.get(path, at), at)


def claude_write(name, args, record):
    info = mapping(record.get('toolUseResult'))
    path = args.get('file_path') or args.get('notebook_path') or info.get('filePath')
    created = info.get('type') == 'create'
    patches = blocks(info.get('structuredPatch'))
    if patches:
        added = removed = 0
        for patch in patches:
            ins, outs = diff_count('\n'.join(patch.get('lines', [])))
            added += ins
            removed += outs
    elif name == 'Write':
        added, removed = line_count(args.get('content')), line_count(info.get('originalFile'))
    else:
        edits = blocks(args.get('edits')) or [args]
        added = sum(line_count(edit.get('new_string', edit.get('new_source'))) for edit in edits)
        removed = sum(line_count(edit.get('old_string')) for edit in edits)
    return path, created, added, removed


def claude_session(rows, start, stop, fallback, child, metrics):
    cwd = ''
    sid = fallback
    pending, replies, usage, times = {}, {}, {}, []
    prompts, ranges, seen_tools, interrupted, compacts = [], {}, set(), [], []
    for row in rows:
        kind = row.get('type')
        at = stamp(row.get('timestamp'))
        if at is None:
            continue
        sid = row.get('sessionId') or row.get('session_id') or sid
        if isinstance(row.get('cwd'), str):
            cwd = row['cwd']
        if not start <= at < stop:
            continue
        message = mapping(row.get('message'))
        content = message.get('content')
        side = child or row.get('isSidechain')
        if kind == 'assistant':
            model = label(message.get('model') or row.get('requestedModel'))
            if model == 'synthetic':
                continue
            response_id = message.get('id') or row.get('requestId') or row.get('uuid') or str(at)
            if message.get('usage'):
                current = usage_values(message['usage'])
                usage[response_id] = usage.get(response_id, Counter()) | current
            if text_body(content).strip():
                replies[response_id] = model or 'unknown'
                times.append(at)
            for block in blocks(content):
                if block.get('type') not in {'tool_use', 'server_tool_use'}:
                    continue
                call = block.get('id')
                if call and call in seen_tools:
                    continue
                if call:
                    seen_tools.add(call)
                name, args = block.get('name', ''), mapping(block.get('input'))
                metrics.tool(name, args, cwd=cwd)
                if call and name in {'Write', 'Edit', 'MultiEdit', 'NotebookEdit'}:
                    pending[call] = (name, args, cwd)
                times.append(at)
        elif kind == 'user':
            for result in blocks(content):
                call = result.get('tool_use_id')
                if result.get('type') != 'tool_result' or call not in pending:
                    continue
                name, args, tool_cwd = pending.pop(call)
                if not result.get('is_error'):
                    path, created, added, removed = claude_write(name, args, row)
                    metrics.file(path, tool_cwd, created, added, removed, at)
                    times.append(at)
            if side or any(row.get(flag) for flag in (
                'isMeta', 'isCompactSummary', 'isVisibleInTranscriptOnly', 'sourceToolUseID',
            )):
                continue
            raw = text_body(content).strip()
            if raw.lower().startswith('[request interrupted by user'):
                interrupted.append(at)
                continue
            prompt = human_text(raw)
            image_only = not raw and any(block.get('type') == 'image' for block in blocks(content))
            if prompt or image_only:
                prompts.append((row.get('uuid'), at, len(WORDS.findall(prompt)),
                                prompt if metrics.include_phrases or metrics.include_first_prompt else '', cwd))
                times.append(at)
        elif kind == 'system' and row.get('subtype') == 'compact_boundary':
            compacts.append(at)
        elif kind == 'queue-operation' and row.get('operation') in {'interrupt', 'abort'}:
            interrupted.append(at)
    seen_prompts = set()
    for uuid, at, words, text, workdir in prompts:
        if uuid and uuid in seen_prompts:
            continue
        seen_prompts.add(uuid)
        metrics.prompt(at, words, text, workdir)
        day = datetime.fromtimestamp(at).date()
        ranges[(sid, day)] = ranges.get((sid, day), 0) + 1
    metrics.models.update(replies.values())
    for item in usage.values():
        metrics.tokens.update(item)
        metrics.tokens['claude_cache_extra'] += item['cache_read'] + item['cache_write']
    metrics.counts.update(replies=len(replies), compactions=len(compacts),
                          interruptions=distinct_moments(interrupted))
    times.extend(compacts)
    times.extend(interrupted)
    metrics.activity(times)
    return sid, bool(times) and not child, project_key(cwd), ranges


def distinct_moments(times):
    last, count = -float('inf'), 0
    for at in sorted(times):
        if at - last > 2:
            count += 1
        last = at
    return count


def codex_messages(metrics, messages, times):
    # For each turn prefer UI UserMessage events over older mirrors. For
    # assistant answers prefer model messages over the legacy agent events.
    for turn in messages.values():
        for role, order in (('user', ('item', 'event', 'response')),
                            ('assistant', ('response', 'item', 'event'))):
            rows = next((turn[(role, source)] for source in order if turn[(role, source)]), [])
            seen = set()
            for at, identity, words, model, text, cwd in rows:
                if identity in seen:
                    continue
                seen.add(identity)
                times.append(at)
                if role == 'user':
                    metrics.prompt(at, words, text, cwd)
                else:
                    metrics.models[model] += 1
                    metrics.counts['replies'] += 1


def codex_session(rows, start, stop, fallback, metrics, pending_patches):
    cwd, sid, child, model = '', fallback, False, 'unknown'
    turn = 'legacy'
    models, messages = {}, defaultdict(lambda: defaultdict(list))
    last_tokens, token_rows, native = Counter(), [], {}
    times, compacts, interrupted = [], [], []
    native_changes, fallback_changes = [], []
    spawns, tool_ids, item_ids, mcp_fallback = set(), set(), set(), {}
    for row in rows:
        kind, payload = row.get('type'), mapping(row.get('payload'))
        at = stamp(row.get('timestamp'))
        if kind == 'session_meta':
            sid = payload.get('id') or payload.get('session_id') or sid
            cwd = payload.get('cwd') or cwd
            model = label(payload.get('model')) or model
            child = bool(mapping(payload.get('source')).get('subagent')
                         or payload.get('source') == 'subagent')
            continue
        if at is None or at >= stop:
            continue
        event = payload.get('type')
        metadata = mapping(payload.get('internal_chat_message_metadata_passthrough'))
        row_turn = payload.get('turn_id') or metadata.get('turn_id')
        if kind == 'turn_context' or event in {'task_started', 'turn_started'}:
            turn = row_turn or turn
        if kind == 'turn_context' or event == 'thread_settings_applied':
            settings = mapping(payload.get('thread_settings')) if event == 'thread_settings_applied' else payload
            model = label(settings.get('model')) or model
            cwd = settings.get('cwd') or cwd
            if row_turn:
                models[row_turn] = model
            continue
        if event == 'token_count':
            info = mapping(payload.get('info'))
            total = usage_values(info.get('total_token_usage'))
            if total:
                if sum(total.values()):
                    if sum(total.values()) >= sum(last_tokens.values()):
                        delta = total - last_tokens
                    else:
                        delta = usage_values(info.get('last_token_usage')) or total
                    last_tokens = total
                    if at >= start:
                        token_rows.append((at, delta))
            elif at >= start and info.get('last_token_usage'):
                token_rows.append((at, usage_values(info['last_token_usage'])))
            continue
        if at < start:
            continue
        if kind == 'token_usage_record' and payload.get('usage'):
            key = payload.get('response_id') or row.get('ordinal') or at
            native[key] = (at, usage_values(payload['usage']))
            continue
        this_turn = row_turn or turn
        actor_model = models.get(this_turn, model)
        item = mapping(payload.get('item')) if event == 'item_completed' else {}
        item_type = item.get('type')
        item_id = item.get('id')
        if item_id and item_id in item_ids:
            continue
        if item_id:
            item_ids.add(item_id)

        message = None
        if item_type in {'UserMessage', 'AgentMessage'}:
            role = 'user' if item_type == 'UserMessage' else 'assistant'
            message = (role, 'item', item.get('content'), item_id)
        elif kind == 'response_item' and event == 'message':
            message = (payload.get('role'), 'response', payload.get('content'), payload.get('id'))
        elif kind == 'event_msg' and event in {'user_message', 'agent_message'}:
            message = (event.split('_')[0].replace('agent', 'assistant'), 'event',
                       payload.get('message'), payload.get('item_id'))
        if message:
            role, source, content, identity = message
            if role in {'user', 'assistant'} and (role != 'user' or not child):
                raw = text_body(content)
                text = human_text(raw) if role == 'user' else raw.strip()
                images = not raw and any(block.get('type') in {'image', 'input_image', 'local_image'}
                                         for block in blocks(content))
                if text or (role == 'user' and images):
                    messages[this_turn][(role, source)].append(
                        (at, identity or at, len(WORDS.findall(text)) if role == 'user' else 0, actor_model,
                         text if role == 'user' and (metrics.include_phrases or metrics.include_first_prompt) else '', cwd)
                    )
        if kind == 'compacted' or event == 'context_compacted':
            compacts.append(at)
        if event == 'turn_aborted':
            interrupted.append(at)
        if event in {'task_started', 'turn_started', 'task_complete', 'turn_completed'}:
            times.append(at)
        if item_type == 'SubAgentActivity' and item.get('kind') == 'started':
            spawns.add(item.get('agent_thread_id') or item_id or at)
            times.append(at)
        if item_type == 'FileChange' and item.get('status') in {None, 'completed', 'success'}:
            for path, change in mapping(item.get('changes')).items():
                change = mapping(change)
                op = str(change.get('type', '')).lower()
                if op in {'delete', 'remove'}:
                    continue
                diff = change.get('unified_diff')
                added, removed = diff_count(diff)
                if not diff and op in {'add', 'create'}:
                    added = line_count(change.get('content'))
                native_changes.append((cwd, path, op in {'add', 'create'}, added, removed, at))
            times.append(at)
        if item_type == 'McpToolCall' and item.get('tool'):
            mcp_fallback[item_id or at] = (
                item['tool'], mapping(item.get('arguments')), item.get('server') or item.get('appName'),
            )
            times.append(at)
        if kind != 'response_item':
            continue
        if event in {'function_call', 'custom_tool_call', 'web_search_call'}:
            call = payload.get('call_id') or payload.get('id')
            if call and call in tool_ids:
                continue
            if call:
                tool_ids.add(call)
            name = payload.get('name') or ('web_search' if event == 'web_search_call' else '')
            raw_args = payload.get('arguments')
            args = {}
            if name in {'skill', 'use_skill', 'load_skill', 'read_file', 'spawn_agent', 'apply_patch',
                        'spawn_agents_on_csv'} or str(name).startswith('mcp__'):
                args = parse_args(raw_args)
            if name in SHELL_TOOLS:
                args = parse_args(raw_args)
                command = payload.get('input') or raw_args
                if not args and isinstance(command, str):
                    args = {'command': command}
            metrics.tool(name, args, payload.get('namespace') or '', cwd)
            times.append(at)
            if name == 'apply_patch':
                patch = payload.get('input') or args.get('patch') or args.get('input')
                if call and isinstance(patch, str):
                    pending_patches[call] = (cwd, patch_changes(patch))
        if event in {'function_call_output', 'custom_tool_call_output'}:
            pending = pending_patches.pop(payload.get('call_id'), None)
            if pending:
                result = payload.get('output')
                if not isinstance(result, str):
                    result = text_body(result)
                if re.search(r'(?im)^Success[.!]|^Exit code: 0\b|\bexited with code 0\b', result):
                    fallback_changes.extend((pending[0], *change, at) for change in pending[1])
                    times.append(at)
    codex_messages(metrics, messages, times)
    cutoff = min((at for at, _ in native.values()), default=stop)
    for at, value in token_rows:
        if at < cutoff:
            metrics.tokens.update(value)
    for _, value in native.values():
        metrics.tokens.update(value)
    for workdir, path, *changes in native_changes or fallback_changes:
        metrics.file(path, workdir, *changes)
    already = sum(metrics.agents.values())
    if len(spawns) > already:
        metrics.agents['agent'] += len(spawns) - already
    logged_mcp = set(metrics.tools)
    for tool, args, server in mcp_fallback.values():
        server = label(server)
        combined = tool if str(tool).startswith('mcp__') else f'mcp__{server or "unknown"}__{tool}'
        if combined not in logged_mcp:
            metrics.tool(combined, args)
    metrics.counts.update(compactions=distinct_moments(compacts), interruptions=distinct_moments(interrupted))
    times.extend(compacts)
    times.extend(interrupted)
    metrics.activity(times)
    return sid, bool(times) and not child, project_key(cwd), {}


def parse_args(value):
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and value.startswith('{'):
        try:
            return mapping(json.loads(value))
        except ValueError:
            pass
    return {}


@contextmanager
def open_log(path, zstd):
    if path.suffix != '.zst':
        with path.open('rb', buffering=256 * 1024) as handle:
            yield handle
        return
    with subprocess.Popen([zstd, '-qdc', '--', str(path)], stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, bufsize=256 * 1024) as process:
        yield process.stdout
        if process.wait():
            raise OSError('incomplete compressed file')


def scan(job):
    source, path, start, stop, zstd, phrases, first_prompt = job
    metrics = Metrics(phrases, first_prompt)
    bad = Counter()
    fallback = path.name.split('.jsonl', 1)[0]

    pending_patches = {}

    def rows(handle):
        for line in handle:
            if not pick_records(line, source, pending_patches):
                continue
            try:
                row = json.loads(line)
            except (ValueError, RecursionError):
                if line.strip():
                    bad['malformed_rows'] += 1
                continue
            if isinstance(row, dict):
                yield row

    session = (fallback, False, '', {})
    complete = True
    try:
        with open_log(path, zstd) as handle:
            if source == 'claude-code':
                session = claude_session(rows(handle), start, stop, fallback, 'subagents' in path.parts, metrics)
            else:
                session = codex_session(rows(handle), start, stop, fallback, metrics, pending_patches)
    except OSError:
        bad['unreadable_files'] += 1
        complete = False
    return source, metrics, bad, session, complete


def discover(source, home, zstd):
    paths, missing = [], Counter()
    base = Path(os.environ.get('CLAUDE_CONFIG_DIR') or home / '.claude').expanduser()
    roots = (
        ('claude-code', (base / 'projects',), ('*.jsonl',)),
        ('codex', (home / '.codex/sessions', home / '.codex/archived_sessions'),
         ('*.jsonl', '*.jsonl.zst')),
    )
    history = None
    discovered = Counter()
    for kind, dirs, patterns in roots:
        if source not in ('auto', kind):
            continue
        candidates = set()
        for directory in dirs:
            for pattern in patterns:
                candidates.update(p for p in directory.rglob(pattern) if p.is_file() and not p.is_symlink())
        discovered[kind] = len(candidates)
        selected = {}
        for path in sorted(candidates):
            try:
                info = path.stat()
            except OSError:
                missing['unreadable_files'] += 1
                continue
            if path.suffix == '.zst' and not zstd:
                missing['zstd_missing_files'] += 1
                continue
            sid = ID_SUFFIX.search(path.name) if kind == 'codex' else None
            key = sid[1].lower() if sid else path
            score = (info.st_mtime_ns, path.suffix != '.zst', info.st_size)
            if key in selected:
                missing['duplicate_files'] += 1
            if key not in selected or score > selected[key][0]:
                selected[key] = (score, path)
        paths.extend((kind, path, score[2]) for score, path in selected.values())
        if kind == 'claude-code' and (base / 'history.jsonl').is_file():
            history = base / 'history.jsonl'
            discovered[kind] += 1
        if not discovered[kind]:
            missing[f'missing_{kind}_logs'] += 1
    return sorted(paths, key=lambda row: row[2], reverse=True), history, discovered, missing


def read_history(path, start, stop, represented, metrics, sessions, missing):
    fallback = defaultdict(list)
    projects = {}
    seen = set()
    rows = 0
    try:
        with path.open('rb', buffering=256 * 1024) as handle:
            for line in handle:
                try:
                    row = json.loads(line)
                except (ValueError, RecursionError):
                    if line.strip():
                        missing['malformed_rows'] += 1
                    continue
                if not isinstance(row, dict):
                    continue
                at = stamp(row.get('timestamp'))
                raw = row.get('display')
                if at is None or not start <= at < stop or not isinstance(raw, str):
                    continue
                text = human_text(raw)
                if not text:
                    continue
                sid = row.get('sessionId') or ('history-' + str(at))
                if not isinstance(sid, str):
                    continue
                identity = (sid, at, blake2b(text.encode('utf-8', 'surrogatepass'), digest_size=12).digest())
                if identity in seen:
                    continue
                seen.add(identity)
                day = datetime.fromtimestamp(at).date()
                fallback[(sid, day)].append((at, len(WORDS.findall(text)),
                                            text if metrics.include_phrases or metrics.include_first_prompt else ''))
                projects[sid] = project_key(row.get('project'))
    except OSError:
        missing['unreadable_files'] += 1
        return False
    by_session = defaultdict(list)
    uncovered_sessions = set()
    for key, history_rows in fallback.items():
        sid, _ = key
        # The history and transcript serialize prompt text differently (pastes,
        # images, injected context). The transcript is authoritative per day
        # up to its count; only take the excess from the history mirror.
        missing_count = len(history_rows) - represented.get(key, 0)
        if missing_count <= 0:
            continue
        uncovered_sessions.add(sid)
        for at, words, text in sorted(history_rows)[:missing_count]:
            metrics.prompt(at, words, text, projects[sid])
            by_session[sid].append(at)
            rows += 1
    for sid, times in by_session.items():
        metrics.activity(times)
        sessions.setdefault(('claude-code', sid), projects[sid])
    missing['history_only_prompts'] += rows
    missing['history_only_sessions'] += len(uncovered_sessions)
    return True


# Limit opt-in phrases to short messages made of plain words and reject common
# credential and address labels, including ones written without digits.
WORD = r"[^\W\d_]+(?:[-’'][^\W\d_]+)*"
SHORT_PHRASE = re.compile(rf"{WORD}(?:[ \t]+{WORD}){{1,3}}[.!?]?")
SENSITIVE = re.compile(
    r"(?i)\b(?:password|passwd|secret|token|key|address|street|avenue|"
    r"парол\w*|секрет\w*|токен\w*|ключ\w*|адрес\w*|ул|улиц\w*|проспект\w*)\b"
)

def extract_phrases(text):
    text = text.strip().lower()
    if not SHORT_PHRASE.fullmatch(text) or SENSITIVE.search(text):
        return set()
    words = WORDS.findall(text)
    if all(2 <= len(word) <= 23 for word in words):
        return {' '.join(words)}
    return set()


def project_letter(index):
    result = ''
    index += 1
    while index:
        index, rem = divmod(index - 1, 26)
        result = chr(65 + rem) + result
    return result


def git_counts(paths, since, until):
    months = Counter()
    failures = 0
    seen = set()
    env = os.environ | {'GIT_NO_LAZY_FETCH': '1', 'GIT_TERMINAL_PROMPT': '0'}
    for path in paths:
        try:
            proc = subprocess.run(
                ['git', '-C', str(path), 'log', '--all', '--no-show-signature', '--format=%H %cI'],
                capture_output=True, text=True, check=True, env=env,
            )
            for line in proc.stdout.splitlines():
                oid, _, timestamp = line.partition(' ')
                if oid in seen:
                    continue
                at = stamp(timestamp)
                if at is not None:
                    day = datetime.fromtimestamp(at).date()
                    if since <= day <= until:
                        seen.add(oid)
                        months[day.strftime('%Y-%m')] += 1
        except (OSError, subprocess.SubprocessError):
            failures += 1
    return {'commits': sum(months.values()), 'months': dict(sorted(months.items())),
            'repositories': len(paths), 'unreadable': failures}


def longest_streak(days):
    previous, first, best = None, None, {'days': 0, 'start': None, 'end': None}
    for day in sorted(days):
        if previous is None or day - previous != timedelta(days=1):
            first = day
        length = (day - first).days + 1
        if length > best['days']:
            best = {'days': length, 'start': first.isoformat(), 'end': day.isoformat()}
        previous = day
    return best


def union_hours(intervals):
    total, end = 0, -float('inf')
    for start, stop in sorted(intervals):
        if stop > end:
            total += stop - max(start, end)
            end = stop
    return round(total / 3600, 2)


def rank(counter, limit=None):
    rows = sorted(counter.items(), key=lambda item: (-item[1], item[0]))
    return [{'name': name, 'count': count} for name, count in rows[:limit] if count]


def marketing_artifacts(metrics, names):
    thoughts, texts, campaigns = set(), set(), set()
    content, channels = Counter(), {}
    for path, at in sorted(metrics.artifacts.items()):
        parts = Path(path).parts
        lowered = [part.lower() for part in parts]
        if CONTEXT.search(parts[-1]):
            thoughts.add(path)
        post = bool(POST.search(parts[-1]))
        if post:
            texts.add(path)
            content[datetime.fromtimestamp(at).date().isoformat()] += 1
        campaign = next(('/'.join(parts[:i + 2]) for i, part in enumerate(lowered[:-2])
                         if part in {'campaigns', 'кампании'} and i + 2 < len(parts)), None)
        campaign = campaign or next(('/'.join(parts[:i + 1]) for i, part in enumerate(parts)
                                     if CAMPAIGN.match(Path(part).stem)), None)
        if campaign:
            campaigns.add(campaign)
        for i, part in enumerate(lowered[:-2]):
            if part not in {'channels', 'каналы'}:
                continue
            channel = parts[i + 1]
            row = channels.setdefault(channel, {'posts': 0, 'publications': 0, 'campaigns': Counter()})
            row['posts'] += int(post)
            published = any(part in {'published', 'опубликовано'} for part in lowered[i + 2:-1])
            if published and post:
                row['publications'] += 1
            if campaign and post:
                row['campaigns'][campaign] += 1
            break
    counts = {key: len(items) for key, items in
              [('thoughts', thoughts), ('texts', texts), ('campaigns', campaigns), ('channels', channels)] if items}
    aliases = {key: project_letter(i) for i, key in enumerate(sorted(campaigns))}
    def named(path, fallback):
        return {'alias': fallback} | ({'name': label(Path(path).name)} if names else {})
    channel_rows = [
        named(key, project_letter(i)) | {'posts': row['posts']} |
        ({'publications': row['publications']} if row['publications'] else {}) |
        {'campaigns': [named(campaign, aliases[campaign]) | {'count': count}
                       for campaign, count in sorted(row['campaigns'].items())]}
        for i, (key, row) in enumerate(sorted(channels.items()))
    ]
    voice = [named(path, project_letter(i)) | {'reads': metrics.voice_reads[path]}
             for i, path in enumerate(sorted(set(metrics.voice_reads) |
                                            {path for path in metrics.artifacts if VOICE.fullmatch(Path(path).name)}))]
    return counts, {key: value for key, value in {
        'content_days': dict(sorted(content.items())), 'channels': channel_rows, 'voice': voice,
    }.items() if value}


def aggregate(args):
    zstd = shutil.which('zstd')
    paths, history, discovered, missing = discover(args.source, Path.home(), zstd)
    since, until = args.since, args.until
    start, stop = (datetime.combine(day, datetime.min.time()).timestamp()
                   for day in (since, until + timedelta(days=1)))
    phrases, first_prompt = getattr(args, 'phrases', False), getattr(args, 'first_prompt', False)
    jobs = [(source, path, start, stop, zstd, phrases, first_prompt) for source, path, _ in paths]
    totals = Metrics(phrases, first_prompt)
    sessions, represented = {}, Counter()
    read, sources = Counter(), Counter()
    if jobs:
        with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 1, len(jobs))) as pool:
            for index, result in enumerate(pool.map(scan, jobs, chunksize=1), 1):
                source, metrics, bad, session, complete = result
                sid, active, project_name, ranges = session
                totals.merge(metrics)
                missing.update(bad)
                read[source] += complete
                if active:
                    sessions[(source, sid)] = project_name
                represented.update(ranges)
                if index % 1000 == 0:
                    print(f'… {sum(read.values())}/{sum(discovered.values())}', file=sys.stderr, flush=True)
    if history:
        read['claude-code'] += read_history(history, start, stop, represented, totals, sessions, missing)
    for (source, _), name in sessions.items():
        if name:
            totals.projects[name] += 1
        sources[source] += 1
    dates = sorted(totals.active_days)
    months = defaultdict(lambda: {'days': 0, 'prompts': 0, 'words': 0})
    for day in dates:
        month = months[day.strftime('%Y-%m')]
        month['days'] += 1
        month['prompts'] += totals.days[day]
        month['words'] += totals.day_words[day]
    heat = [[totals.buckets[(day, hour)] for hour in range(24)] for day in range(7)]
    by_hour = [sum(row[hour] for row in heat) for hour in range(24)]
    biggest = min(totals.days, key=lambda day: (-totals.days[day], day)) if totals.days else None
    langs, extensions = Counter(), Counter()
    for path in totals.files_created | totals.files_modified:
        suffix = os.path.splitext(path)[1].lower().lstrip('.')
        if suffix and re.fullmatch(r'[a-z0-9]{1,10}', suffix):
            langs[LANGUAGE.get(suffix, '.' + suffix)] += 1
            extensions['.' + suffix] += 1
    token_counts = dict(totals.tokens)
    token_counts['total'] = token_counts.get('input', 0) + token_counts.get('output', 0) + token_counts.get('claude_cache_extra', 0)
    token_counts.pop('claude_cache_extra', None)
    if any(read.values()):
        missing['unlogged_activity'] = 1
    coverage = {
        'files_read': sum(read.values()),
        'files_total': sum(discovered.values()),
        'first_day': dates[0].isoformat() if dates else None,
        'last_day': dates[-1].isoformat() if dates else None,
        'by_source': {kind: {'files_read': read[kind], 'files_total': count, 'sessions': sources[kind]}
                      for kind, count in discovered.items()},
        'missing': {key: value for key, value in sorted(missing.items()) if value},
    }
    project_rows = rank(totals.projects, 6)
    project_paths = {Path(row['name']): index for index, row in enumerate(project_rows)}
    for index, row in enumerate(project_rows):
        row['name'] = (label(os.path.basename(row['name'])) if getattr(args, 'names', False)
                       else 'проект ' + project_letter(index))
        row['private'] = True
        row['returns'] = max(0, row['count'] - 1)
    day_intervals = defaultdict(list)
    for interval_start, interval_end in totals.intervals:
        while interval_start < interval_end:
            day = datetime.fromtimestamp(interval_start).date()
            boundary = datetime.combine(day + timedelta(days=1), datetime.min.time()).timestamp()
            end = min(interval_end, boundary)
            day_intervals[day].append((interval_start, end))
            interval_start = end
    longest = min(day_intervals, key=lambda day: (-union_hours(day_intervals[day]), day)) if day_intervals else None
    span = (until - since).days + 1
    quarter = max(1, (span + 3) // 4)
    def quarter_stats(first, last):
        selected = [day for day in dates if first <= day <= last]
        return {'since': first.isoformat(), 'until': last.isoformat(), 'days': len(selected),
                'prompts': sum(totals.days[day] for day in selected),
                'words': sum(totals.day_words[day] for day in selected)}
    result = {
        'version': 1, 'name': args.name, 'names': bool(getattr(args, 'names', False)), 'period': {'since': since.isoformat(), 'until': until.isoformat()},
        'totals': {key: totals.counts[key] for key in ('prompts', 'words', 'replies', 'compactions',
                                                       'interruptions', 'lines_added', 'lines_removed')} | {
            'days': len(dates), 'sessions': len(sessions), 'active_hours_estimate': union_hours(totals.intervals),
            'files_created': len(totals.files_created), 'files_modified': len(totals.files_modified),
            'tool_calls': sum(totals.tools.values()), 'mcp_calls': sum(totals.mcp.values()),
            'skill_calls': sum(totals.skills.values()), 'subagents': sum(totals.agents.values()),
        },
        'streak': longest_streak(dates), 'months': dict(sorted(months.items())), 'heatmap': heat,
        'peak_hour': max(range(24), key=by_hour.__getitem__) if any(by_hour) else None,
        'biggest_day': {'date': biggest.isoformat(), 'prompts': totals.days[biggest]} if biggest else None,
        'models': [row | {'share': round(row['count'] / totals.counts['replies'], 4)}
                   for row in rank(totals.models)],
        'tools': rank(totals.tools, 20), 'mcp': rank(totals.mcp, 20), 'skills': rank(totals.skills, 20),
        'agents': rank(totals.agents, 20), 'languages': rank(langs, 20),
        'projects': project_rows, 'project_returns': sum(max(0, count - 1) for count in totals.projects.values()),
        'hours': by_hour, 'weekdays': [sum(row) for row in heat], 'extensions': rank(extensions, 20),
        'longest_day': {'date': longest.isoformat(), 'hours': union_hours(day_intervals[longest])} if longest else None,
        'quarters': {'first': quarter_stats(since, since + timedelta(days=quarter - 1)),
                     'last': quarter_stats(until - timedelta(days=quarter - 1), until)},
        'tokens': token_counts, 'coverage': coverage,
    }
    result['daily'] = {day.isoformat(): totals.days[day] for day in dates}
    names = getattr(args, 'names', False)
    month_projects = defaultdict(list)
    aliases = {path: project_letter(i) for i, path in enumerate(
        sorted({path for _, path in totals.month_projects} | set(totals.projects)))}
    for (month, path), count in sorted(totals.month_projects.items()):
        month_projects[month].append({'count': count, 'alias': aliases[path]} |
                                     ({'name': label(Path(path).name)} if names else {}))
    if month_projects:
        result['month_projects'] = dict(month_projects)
    commands = defaultdict(list)
    for (tool, command), count in sorted(totals.commands.items()):
        commands[tool].append({'name': command, 'count': count})
    if commands:
        result['tool_commands'] = dict(commands)
    counts, marketing = marketing_artifacts(totals, names)
    if counts:
        result['profile_counts'] = {'marketing': counts}
    if marketing:
        result['profile_details'] = {'marketing': marketing}
    if totals.first_prompt and totals.first_prompt[0][1]:
        at, prompt = totals.first_prompt[0]
        result['first_prompt'] = {'text': prompt, 'date': datetime.fromtimestamp(at).date().isoformat(),
                                  'consent': True}
    if totals.file_changes:
        activity = []
        for row in rank(totals.file_changes, 5):
            path = Path(row['name'])
            root = next((parent for parent in path.parents if parent in project_paths), None)
            entry = {'project': project_paths.get(root), 'count': row['count']}
            if getattr(args, 'names', False):
                entry['path'] = str(path.relative_to(root)) if root is not None else path.name
            activity.append(entry)
        result['file_activity'] = activity
    if getattr(args, 'names', False):
        file_names = Counter(os.path.basename(path) for path in totals.files_created | totals.files_modified)
        result['files'] = [row | {'private': True} for row in rank(file_names)]
    if getattr(args, 'phrases', False):
        result['phrases'] = rank(Counter({phrase: count for phrase, count in totals.phrases.items() if count > 1}), 20)
    if getattr(args, 'git', None):
        result['git'] = git_counts(args.git, since, until)
    return result


def write_private(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(text)
            handle.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', choices=('auto', 'claude-code', 'codex'), default='auto')
    parser.add_argument('--since', type=date.fromisoformat, default=date(date.today().year, 1, 1))
    parser.add_argument('--until', type=date.fromisoformat, default=date(date.today().year, 12, 31))
    parser.add_argument('--name', default='')
    parser.add_argument('--names', action='store_true')
    parser.add_argument('--phrases', action='store_true')
    parser.add_argument('--first-prompt', action='store_true',
                        help='include the earliest observed prompt text in the local report')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--git', nargs='+', type=Path, default=[])
    parser.add_argument('-o', type=Path, default=Path('out/wrapped.json'))
    args = parser.parse_args(argv)
    if args.since > args.until or args.until == date.max:
        parser.error('expected --since <= --until, with --until earlier than 9999-12-31')
    data = aggregate(args)
    if not args.dry_run:
        write_private(args.o, json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    cov = data['coverage']
    if args.dry_run:
        for source, info in cov['by_source'].items():
            print(f"{source}: {info['files_read']}/{info['files_total']} files")
        if args.git:
            print(f"git: {data['git']['repositories'] - data['git']['unreadable']}/{data['git']['repositories']} repositories; {data['git']['commits']} commits")
        print(f"Requested period: {args.since} .. {args.until}")
    gaps = ', '.join(f'{key}={value}' for key, value in cov['missing'].items()) or 'none'
    print(f"Coverage: {cov['files_read']}/{cov['files_total']} files; "
          f"{cov['first_day'] or 'n/a'} .. {cov['last_day'] or 'n/a'}; {gaps}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
