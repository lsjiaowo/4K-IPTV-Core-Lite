"""Offline playlist formatting and sorting; no network operations."""
from dataclasses import dataclass, replace
from pathlib import Path
import re

@dataclass(frozen=True)
class Channel:
    name: str
    url: str
    group: str = ""

    def __post_init__(self):
        if not self.name.strip() or not self.url.strip():
            raise ValueError("Channel name and URL are required")
        if any(c in self.name + self.url + self.group for c in '\r\n\x00'):
            raise ValueError("Invalid line break or NUL")
        if self.url.startswith('#'):
            raise ValueError("Invalid channel URL")


def _normalize_channel_name_for_sort(channel_name: str) -> str:
    return re.sub(r"[\s\-_—–·]+", "", channel_name.casefold())


def _is_excluded_4k_channel(channel_name: str) -> bool:
    name = _normalize_channel_name_for_sort(channel_name)
    return "4k" in name and (("sd" in name and "sdr" not in name) or "标清" in name)


def sort_channels(channels: list[Channel]) -> list[Channel]:
    def priority(channel):
        name = _normalize_channel_name_for_sort(channel.name)
        if "4k" in name and not _is_excluded_4k_channel(channel.name):
            return 0
        if "高清" in name or "hd" in name:
            return 1
        return 2
    return sorted(channels, key=priority)


def sort_priority_channels(channel_lines: list[str]) -> list[str]:
    """Stable generic resolution sorting for local TXT channel lines."""
    def priority(line):
        name = _normalize_channel_name_for_sort(line.split(',', 1)[0])
        if "4k" in name and not _is_excluded_4k_channel(name):
            return 0
        return 1 if "高清" in name or "hd" in name else 2
    return sorted(channel_lines, key=priority)


def parse_txt(content: str, group_title: str = "") -> list[Channel]:
    group = group_title
    channels = []
    for line in content.splitlines():
        line = line.strip().lstrip('\ufeff')
        if not line or line.startswith('#'):
            continue
        name, sep, value = line.partition(',')
        if not sep or not name.strip() or not value.strip():
            raise ValueError("Expected channel name,URL")
        if value.strip() == '#genre#':
            group = name.strip()
        else:
            channels.append(Channel(name.strip(), value.strip(), group))
    return channels


def _split_metadata(line: str) -> tuple[str, str]:
    quoted = False
    for i, c in enumerate(line):
        if c == '"':
            quoted = not quoted
        elif c == ',' and not quoted:
            return line[:i], line[i+1:]
    raise ValueError("Missing EXTINF title separator")


def parse_m3u(content: str) -> list[Channel]:
    lines = [x.strip() for x in content.lstrip('\ufeff').splitlines() if x.strip()]
    if not lines or not (lines[0] == '#EXTM3U' or lines[0].startswith('#EXTM3U ')):
        raise ValueError("Missing EXTM3U header")
    result = []
    pending = None
    for line in lines[1:]:
        if line.startswith('#EXTINF:'):
            if pending is not None:
                raise ValueError("Missing URL for channel")
            metadata, title = _split_metadata(line)
            match = re.search(r'\bgroup-title="([^"]*)"', metadata)
            pending = (title.strip(), match.group(1) if match else '')
        elif line.startswith('#'):
            continue
        elif pending is not None:
            result.append(Channel(pending[0], line, pending[1]))
            pending = None
        else:
            raise ValueError("URL without EXTINF")
    if pending is not None:
        raise ValueError("Missing URL for channel")
    return result


def read_playlist(path: Path) -> list[Channel]:
    path = Path(path)
    if path.suffix.lower() not in ('.m3u', '.m3u8', '.txt'):
        raise ValueError("Only local M3U, M3U8 and TXT files are supported")
    content = path.read_text(encoding='utf-8-sig')
    return parse_txt(content) if path.suffix.lower() == '.txt' else parse_m3u(content)


def to_m3u(channels: list[Channel]) -> str:
    lines = ['#EXTM3U']
    for channel in channels:
        group = channel.group.replace('"', "'")
        name = channel.name
        lines.extend([f'#EXTINF:-1 group-title="{group}",{name}', channel.url])
    return '\n'.join(lines) + '\n'


def to_txt(channels: list[Channel]) -> str:
    lines = []
    group = ''
    for channel in channels:
        if ',' in channel.name or ',' in channel.group or channel.name.startswith('#') or channel.group.startswith('#') or channel.url == '#genre#':
            raise ValueError("TXT format cannot represent this channel name or group")
        if channel.group != group:
            if not channel.group:
                raise ValueError("TXT cannot reset a named group to an empty group")
            group = channel.group
            lines.append(f'{group},#genre#')
        lines.append(f'{channel.name},{channel.url}')
    return '\n'.join(lines) + ('\n' if lines else '')


def txt_to_m3u_format(txt_content: str, group_title: str = '') -> str:
    return to_m3u(parse_txt(txt_content, group_title))


def merge_playlists(paths: list[Path], group_by_file: bool = False, deduplicate: bool = False) -> list[Channel]:
    result = []
    seen = set()
    for path in paths:
        for channel in read_playlist(path):
            if group_by_file:
                channel = replace(channel, group=Path(path).stem)
            key = (channel.name, channel.url, channel.group)
            if deduplicate and key in seen:
                continue
            seen.add(key)
            result.append(channel)
    return result


def write_playlist(path: Path, channels: list[Channel]) -> None:
    path = Path(path)
    if not channels:
        raise ValueError("Refusing to write an empty playlist")
    suffix = path.suffix.lower()
    if suffix not in ('.txt', '.m3u', '.m3u8'):
        raise ValueError("Output must be TXT, M3U or M3U8")
    payload = to_txt(channels) if suffix == '.txt' else to_m3u(channels)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload, encoding='utf-8')
