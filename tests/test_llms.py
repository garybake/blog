import sys
from pathlib import Path

import pytest
from pelican import Pelican
from pelican.settings import read_settings

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'plugins'))

import llms  # noqa: E402

SITE = 'https://example.com'

FIRST = """Title: First [draft] post
Date: 2024-01-01 09:00
Tags: ai,python
Category: Test
Slug: first
Summary: The first post.

---

![pic]({static}/images/pic.png) and [second]({filename}second.md#part)

[relative](./second.html) [rooted](/second.html) [external](https://other.com/a) [jump](#here)

<img src="{static}/images/pic.png" height="80">

Inline `[code]({static}/images/pic.png)` stays.

```python
x = "[code](/second.html)"
```

[ref]: /second.html
"""

SECOND = """Title: Second post
Date: 2024-02-01 09:00
Category: Test
Slug: second
Summary: It's the second post.

Hello
"""

DRAFT = """Title: Secret
Date: 2024-03-01 09:00
Category: Test
Slug: secret
Status: draft
Summary: Not ready.

Hidden
"""

PAGE = """Title: {0}
Slug: {0}
Summary: About {0}.

Text
"""


@pytest.fixture(scope='module')
def site(tmp_path_factory):
    root = tmp_path_factory.mktemp('site')
    content = root / 'content'
    (content / 'images').mkdir(parents=True)
    (content / 'pages').mkdir()
    (content / 'images' / 'pic.png').write_bytes(b'')
    (content / 'first.md').write_text(FIRST, encoding='utf-8')
    (content / 'second.md').write_text(SECOND, encoding='utf-8')
    (content / 'draft.md').write_text(DRAFT, encoding='utf-8')
    for name in ('Projects', 'About'):
        (content / 'pages' / f'{name}.md').write_text(PAGE.format(name), encoding='utf-8')
    theme = root / 'theme'
    (theme / 'static').mkdir(parents=True)
    (theme / 'templates').mkdir()
    for name in ('index', 'page', 'author', 'category', 'tag',
                 'archives', 'authors', 'categories', 'tags'):
        (theme / 'templates' / f'{name}.html').write_text('{{ INDEX_MARKDOWN_URL }}')
    (theme / 'templates' / 'article.html').write_text('{{ article.markdown_url }}')
    output = root / 'output'
    Pelican(read_settings(override={
        'PATH': str(content),
        'OUTPUT_PATH': str(output),
        'THEME': str(theme),
        'SITEURL': SITE,
        'SITENAME': 'Test site',
        'SITEDESCRIPTION': 'A site for tests',
        'AUTHOR': 'Someone',
        'TIMEZONE': 'UTC',
        'PLUGINS': [llms],
        'LLMS_EXCLUDE_PAGES': ['About'],
        'CACHE_PATH': str(root / 'cache'),
        'FEED_ALL_ATOM': None,
        'CATEGORY_FEED_ATOM': None,
    })).run()
    return output


def read(site, name):
    return (site / name).read_text(encoding='utf-8')


def test_article_header(site):
    text = read(site, 'first.md')
    assert text.startswith('# First [draft] post\n\n> The first post.\n')
    assert '- Published: 2024-01-01' in text
    assert f'- URL: {SITE}/first.html' in text
    assert '- Tags: ai, python' in text
    assert 'Slug:' not in text
    assert text.count('\n---\n') == 1


def test_article_links_are_full_urls(site):
    text = read(site, 'first.md')
    assert f'![pic]({SITE}/images/pic.png)' in text
    assert f'[second]({SITE}/second.html#part)' in text
    assert f'[relative]({SITE}/second.html)' in text
    assert f'[rooted]({SITE}/second.html)' in text
    assert f'<img src="{SITE}/images/pic.png" height="80">' in text
    assert f'[ref]: {SITE}/second.html' in text
    assert '[external](https://other.com/a)' in text
    assert '[jump](#here)' in text


def test_code_is_left_alone(site):
    text = read(site, 'first.md')
    assert '`[code]({static}/images/pic.png)`' in text
    assert 'x = "[code](/second.html)"' in text


def test_llms_txt(site):
    assert read(site, 'llms.txt') == (
        '# Test site\n\n> A site for tests\n\n## Articles\n\n'
        f"- [Second post]({SITE}/second.md): It's the second post.\n"
        f'- [First \\[draft\\] post]({SITE}/first.md): The first post.\n'
        '\n## Pages\n\n'
        f'- [Projects]({SITE}/pages/Projects.html): About Projects.\n')


def test_index_md(site):
    text = read(site, 'index.md')
    assert f'- [Second post]({SITE}/second.md) (2024-02-01)' in text


def test_drafts_are_not_published(site):
    assert not list(site.rglob('secret.md'))
    assert 'Secret' not in read(site, 'llms.txt') + read(site, 'index.md')


def test_templates_can_link_to_markdown(site):
    assert read(site, 'first.html') == 'first.md'
    assert read(site, 'index.html') == 'index.md'


def test_fence_only_closes_with_matching_marker():
    text = '````\n```\n[a](b)\n````\n[a](b)'
    assert llms.rewrite_links(text, str.upper) == '````\n```\n[a](b)\n````\n[a](B)'


def test_one_line_triple_backticks_do_not_open_a_fence():
    assert llms.rewrite_links('```[a](b)```\n[a](b)', str.upper) == '```[a](b)```\n[a](B)'


def test_shorten_keeps_whole_sentences():
    assert llms.shorten('Part 1. Short one.') == 'Part 1. Short one.'
    assert llms.shorten('One two. Three four. Five six.', 21) == 'One two. Three four.'
    assert llms.shorten('A long first sentence. Next.', 5) == 'A long first sentence.'
