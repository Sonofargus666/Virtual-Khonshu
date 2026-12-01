"""Separate, user-visible local chat transcript, independent of the AI context window."""
MAX_ARCHIVE_MESSAGES = 600
MAX_ARCHIVE_CHARS = 3600


def clean_archive(raw):
    if not isinstance(raw, list):
        return []
    result = []
    for item in raw[-MAX_ARCHIVE_MESSAGES:]:
        if not isinstance(item, dict) or item.get('role') not in ('user', 'assistant'):
            continue
        content = item.get('content')
        if isinstance(content, str) and content.strip():
            result.append({'role': item['role'], 'content': content[:MAX_ARCHIVE_CHARS]})
    return result


def append_archive(raw, user_text, assistant_text):
    return clean_archive(clean_archive(raw) + [
        {'role': 'user', 'content': user_text},
        {'role': 'assistant', 'content': assistant_text},
    ])
