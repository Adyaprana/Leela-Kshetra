"""Run from project root: python -m scripts.check_seo"""
from html.parser import HTMLParser
import json
from xml.etree import ElementTree as ET

from app import app
from seo import PUBLIC_PATHS, SITE_URL, SOCIAL_IMAGE


class Head(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.canonical = []
        self.title = ''
        self.ld = []
        self.capture = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta':
            key = attrs.get('name') or attrs.get('property')
            if key:
                self.meta.setdefault(key, []).append(attrs.get('content', ''))
        elif tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical.append(attrs.get('href'))
        elif tag == 'title':
            self.capture = 'title'
        elif tag == 'script' and attrs.get('type') == 'application/ld+json':
            self.capture = 'json'
            self.ld.append('')

    def handle_data(self, data):
        if self.capture == 'title':
            self.title += data
        elif self.capture == 'json':
            self.ld[-1] += data

    def handle_endtag(self, tag):
        if tag in ('title', 'script'):
            self.capture = None


def main():
    app.testing = True
    client = app.test_client()
    titles, descriptions = set(), set()
    for path in PUBLIC_PATHS:
        response = client.get(path)
        assert response.status_code == 200, (path, response.status_code)
        head = Head(response.get_data(as_text=True))
        assert head.canonical == [SITE_URL + path], path
        assert head.meta['robots'] == ['index, follow'], path
        assert head.title.strip() and head.title not in titles, path
        description, = head.meta['description']
        assert description and description not in descriptions, path
        assert head.meta['og:title'] == [head.title.strip()], path
        assert head.meta['og:description'] == [description], path
        assert head.meta['og:url'] == head.canonical, path
        assert head.meta['og:image'] == [SOCIAL_IMAGE], path
        assert head.meta['twitter:card'] == ['summary_large_image'], path
        if path in ('/', '/visit'):
            graph = json.loads(head.ld[0])['@graph']
            assert any(node['@type'] == 'HinduTemple' for node in graph), path
        titles.add(head.title)
        descriptions.add(description)
        print(f'{path}: SEO PASS')
    cases = (
        ('/?utm_source=chatgpt.com', '/', 'index, follow'),
        ('/gallery?page=2&utm_source=test', '/gallery?page=2', 'index, follow'),
        ('/gallery?category=temple', '/gallery?category=temple', 'noindex, follow'),
        ('/events?year=2027&month=7&utm_source=test', '/events?year=2027&month=7', 'noindex, follow'),
        ('/blog?category=Featured', '/blog?category=Featured', 'noindex, follow'),
    )
    for url, canonical, robots in cases:
        response = client.get(url)
        assert response.status_code == 200, url
        head = Head(response.get_data(as_text=True))
        assert head.canonical == [SITE_URL + canonical], url
        assert head.meta['robots'] == [robots], url
    sitemap = client.get('/sitemap.xml')
    assert sitemap.status_code == 200 and sitemap.mimetype == 'application/xml'
    root = ET.fromstring(sitemap.data)
    urls = [n.text for n in root.findall('{*}url/{*}loc')]
    assert urls == [SITE_URL + path for path in PUBLIC_PATHS]
    robots = client.get('/robots.txt')
    assert robots.status_code == 200 and robots.mimetype == 'text/plain'
    assert f'Sitemap: {SITE_URL}/sitemap.xml' in robots.get_data(as_text=True)
    image = client.get('/static/images/temple-social.jpg')
    assert image.status_code == 200 and image.mimetype == 'image/jpeg'
    assert image.data.startswith(b'\xff\xd8')
    assert client.get('/contact').status_code == 301
    print('ALL SEO CHECKS PASSED (10 pages, filters, sitemap, robots, image and redirect)')


if __name__ == '__main__':
    main()
