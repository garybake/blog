"""Pelican plugin that publishes the site in a form LLMs can read easily.

On every build it writes:

- a markdown copy of each article next to its HTML page (seams1.html -> seams1.md)
- /index.md, a markdown version of the home page
- /llms.txt, an index of the site (https://llmstxt.org)

Templates can link to the copies with `article.markdown_url` and
`INDEX_MARKDOWN_URL`. Both are only set when the file is going to be written.

Settings:
    LLMS_EXCLUDE_PAGES: slugs of pages to leave out of llms.txt and index.md
"""
import logging
import os
import re
from html import unescape
from urllib.parse import urljoin, urlsplit

from markdown import Markdown
from markupsafe import Markup
from pelican import signals
from pelican.generators import Generator

logger = logging.getLogger(__name__)

INDEX_MD = 'index.md'
LLMS_TXT = 'llms.txt'
MARKDOWN_EXTENSIONS = ('.md', '.markdown', '.mkd', '.mdown')
MAX_SUMMARY_LENGTH = 200

# A backtick fence can't have more backticks after it: ```x = 1``` is inline code
FENCE = re.compile(r'^ {0,3}(`{3,}(?=[^`]*$)|~{3,})(.*)$')
INLINE_CODE = re.compile(r'(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)')
LINK_PATTERNS = (
    re.compile(r'(\]\(\s*<?)([^\s)>]+)'),                           # [text](target)
    re.compile(r'(<[^>]*?\b(?:href|src|poster)\s*=\s*["\'])([^"\']+)'),  # <img src="target">
    re.compile(r'^( {0,3}\[[^\]^][^\]]*\]:\s*<?)([^\s>]+)'),        # [ref]: target
)


def markdown_path(path):
    """foo.html -> foo.md"""
    return os.path.splitext(path)[0] + '.md'


def plain_text(html):
    return ' '.join(unescape(Markup(html or '').striptags()).split())


def shorten(text, limit=MAX_SUMMARY_LENGTH):
    """Keep as many whole sentences as fit in limit, and always the first."""
    if len(text) <= limit:
        return text
    sentences = re.split(r'(?<=[.!?])\s+', text)
    result = sentences[0]
    for sentence in sentences[1:]:
        if len(result) + 1 + len(sentence) > limit:
            break
        result += ' ' + sentence
    return result


def rewrite_links(text, resolve):
    """Pass every link target in text through resolve, except inside code."""
    def rewrite(segment):
        for pattern in LINK_PATTERNS:
            segment = pattern.sub(lambda m: m.group(1) + resolve(m.group(2)), segment)
        return segment

    lines = []
    fence = None
    for line in text.split('\n'):
        match = FENCE.match(line)
        if fence:
            if (match and match.group(1).startswith(fence)
                    and not match.group(2).strip()):
                fence = None
        elif match:
            fence = match.group(1)
        else:
            parts = []
            position = 0
            for code in INLINE_CODE.finditer(line):
                parts += [rewrite(line[position:code.start()]), code.group(0)]
                position = code.end()
            line = ''.join(parts) + rewrite(line[position:])
        lines.append(line)
    return '\n'.join(lines)


def read_body(source_path):
    """Return the markdown source without its metadata header."""
    with open(source_path, encoding='utf-8-sig') as f:
        lines = f.read().split('\n')
    # Use the same parser as Pelican so both agree where the header ends
    md = Markdown(extensions=['markdown.extensions.meta'])
    body = '\n'.join(md.preprocessors['meta'].run(lines)).strip()
    # Some articles open with a rule, which would double up with ours
    return re.sub(r'\A-{3,}[ \t]*\n+', '', body)


class LLMSGenerator(Generator):

    def generate_context(self):
        for article in self.context['articles']:
            if article.source_path.lower().endswith(MARKDOWN_EXTENSIONS):
                article.markdown_url = markdown_path(article.url)
            else:
                logger.warning('llms: no markdown copy of %s, it is not a markdown file',
                               article.source_path)
        self.context['INDEX_MARKDOWN_URL'] = INDEX_MD

    def generate_output(self, writer):
        for article in self.context['articles']:
            if hasattr(article, 'markdown_url'):
                self._write(markdown_path(article.save_as), self._article(article))
        self._write(INDEX_MD, self._index(with_dates=True))
        self._write(LLMS_TXT, self._index())

    def _write(self, name, text):
        path = os.path.join(self.output_path, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text.rstrip() + '\n')
        logger.info('llms: writing %s', path)

    def _url(self, path):
        return f"{self.settings['SITEURL']}/{path}"

    def _resolve(self, article, target):
        """Turn a link target from an article's source into a full URL."""
        if target.startswith(('{', '|')):
            # Let Pelican resolve {static}, {filename} and friends
            link = article._update_content(f'<a href="{target}">', self.settings['SITEURL'])
            return link[len('<a href="'):-len('">')]
        if target.startswith('#') or urlsplit(target).scheme:
            return target
        return urljoin(self._url(article.url), target)

    def _article(self, article):
        header = [f'# {plain_text(article.title)}', '']
        summary = plain_text(article.metadata.get('summary'))
        if summary:
            header += [f'> {summary}', '']
        header += [
            f'- Author: {article.author}',
            f'- Published: {article.date:%Y-%m-%d}',
            f'- URL: {self._url(article.url)}',
        ]
        tags = ', '.join(str(tag) for tag in getattr(article, 'tags', []))
        if tags:
            header.append(f'- Tags: {tags}')
        body = rewrite_links(read_body(article.source_path),
                             lambda target: self._resolve(article, target))
        return '\n'.join(header + ['', '---', '', body])

    def _index(self, with_dates=False):
        settings = self.settings
        lines = [
            f"# {settings.get('SITETITLE') or settings['SITENAME']}",
            '',
            f"> {settings.get('SITEDESCRIPTION') or settings['SITENAME']}",
            '',
            '## Articles',
            '',
        ]
        articles = sorted(self.context['articles'], key=lambda a: a.date, reverse=True)
        for article in articles:
            url = getattr(article, 'markdown_url', article.url)
            date = f' ({article.date:%Y-%m-%d})' if with_dates else ''
            lines.append(self._entry(article, url, date))

        excluded = settings.get('LLMS_EXCLUDE_PAGES', [])
        pages = [page for page in self.context['pages'] if page.slug not in excluded]
        if pages:
            lines += ['', '## Pages', '']
            lines += [self._entry(page, page.url) for page in pages]
        return '\n'.join(lines)

    def _entry(self, content, url, suffix=''):
        title = re.sub(r'([\[\]])', r'\\\1', plain_text(content.title))
        summary = shorten(plain_text(content.metadata.get('summary')))
        entry = f'- [{title}]({self._url(url)}){suffix}'
        return f'{entry}: {summary}' if summary else entry


def get_generators(pelican):
    return LLMSGenerator


def register():
    signals.get_generators.connect(get_generators)
