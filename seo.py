"""Search metadata and discovery endpoints for the production website."""
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

from flask import Response, request

SITE_URL = 'https://leela-kshetra.vercel.app'
SITE_NAME = 'Leela Kshetra'
SOCIAL_IMAGE = SITE_URL + '/static/images/temple-social.jpg'
PUBLIC_PATHS = ('/', '/about', '/deities', '/events', '/gallery', '/services',
                '/quotes', '/blog', '/visit', '/donation')


def page_metadata(path, args):
    """Ignore tracking parameters; retain meaningful pagination and filters."""
    query = {}
    noindex = path not in PUBLIC_PATHS
    if path == '/gallery':
        category = args.get('category', 'all')
        if category in {'temple', 'deities', 'festivals', 'community', 'other'}:
            query['category'] = category
            noindex = True
        try:
            page = int(args.get('page', '1'))
        except (TypeError, ValueError):
            page = 1
        if page > 1:
            query['page'] = page
    elif path == '/events':
        # Calendar archives remain available to visitors but are not indexed
        # as hundreds of separate month/year filter results.
        for key in ('year', 'month'):
            value = args.get(key, '')
            if value and value != 'all':
                query[key] = value
        noindex = bool(query)
    elif path == '/blog':
        category = args.get('category', 'All')
        if category and category != 'All':
            query['category'] = category
            noindex = True
    canonical = SITE_URL + path
    if query:
        canonical += '?' + urlencode(query)
    return dict(canonical=canonical, robots='noindex, follow' if noindex else 'index, follow',
                image=SOCIAL_IMAGE, site_name=SITE_NAME)


def temple_schema():
    return {
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebSite', '@id': SITE_URL + '/#website',
                'url': SITE_URL + '/', 'name': SITE_NAME,
                'alternateName': 'ଲୀଳାକ୍ଷେତ୍ର', 'inLanguage': ['en', 'or'],
            },
            {
                '@type': 'HinduTemple', '@id': SITE_URL + '/#temple',
                'name': 'Leela Kshetra – Jagannath & Radhakrishna Temple',
                'alternateName': 'ଲୀଳାକ୍ଷେତ୍ର', 'url': SITE_URL + '/',
                'image': SOCIAL_IMAGE,
                'address': {
                    '@type': 'PostalAddress', 'streetAddress': 'P8XF+27V, Badamandaruni',
                    'addressLocality': 'Balasore', 'addressRegion': 'Odisha',
                    'postalCode': '756034', 'addressCountry': 'IN',
                },
                'telephone': '+91 94387 52572',
            },
        ],
    }


def register_seo(app):
    @app.context_processor
    def inject_seo():
        metadata = page_metadata(request.path, request.args)
        metadata['schema'] = temple_schema() if request.path in ('/', '/visit') else None
        return {'seo': metadata}

    @app.get('/robots.txt')
    def robots_txt():
        return Response(f'User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n',
                        mimetype='text/plain')

    @app.get('/sitemap.xml')
    def sitemap_xml():
        root = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
        for path in PUBLIC_PATHS:
            ET.SubElement(ET.SubElement(root, 'url'), 'loc').text = SITE_URL + path
        return Response(ET.tostring(root, encoding='utf-8', xml_declaration=True),
                        mimetype='application/xml')
