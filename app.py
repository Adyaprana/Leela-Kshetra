from flask import Flask, render_template, request, redirect, url_for
from datetime import datetime
from festival_calendar import IST, festival_context, panjika_today
from pathlib import Path
from markupsafe import Markup
import json
import os

app = Flask(__name__)

from seo import register_seo
register_seo(app)


# ==================================================
# RESPONSIVE IMAGE SYSTEM
# ==================================================

STATIC_ROOT = Path(app.static_folder)

MANIFEST_PATH = (
    STATIC_ROOT / 'images' / 'optimized' / 'manifest.json'
)

with MANIFEST_PATH.open(encoding='utf-8') as file:
    IMAGE_MANIFEST = json.load(file)['images']


@app.template_global()
def image_attrs(
    filename,
    preferred=768,
    sizes='(max-width: 600px) 92vw, '
          '(max-width: 1000px) 45vw, 400px',
    full=False
):
    entry = IMAGE_MANIFEST[filename]

    variants = sorted(
        entry['variants'],
        key=lambda variant: variant['width']
    )

    selected = next(
        (
            variant for variant in variants
            if variant['width'] >= preferred
        ),
        variants[-1]
    )

    src = url_for(
        'static',
        filename=selected['file']
    )

    srcset = ', '.join(
        f"{url_for('static', filename=v['file'])} "
        f"{v['width']}w"
        for v in variants
    )

    attributes = Markup(
        'src="{}" '
        'srcset="{}" '
        'sizes="{}" '
        'width="{}" '
        'height="{}" '
        'loading="lazy" '
        'decoding="async"'
    ).format(
        src,
        srcset,
        sizes,
        selected['width'],
        selected['height']
    )

    if full:
        attributes += Markup(
            ' data-full="{}"'
        ).format(
            url_for(
                'static',
                filename=variants[-1]['file']
            )
        )

    return attributes

# Shared reflections for Home and Spiritual Wisdom
quotes = [
    {
        "text": "You have the right to perform your prescribed duties, but you are not entitled to the fruits of your actions.",
        "source": "Bhagavad Gita, Chapter 2, Verse 47"
    },
    {
        "text": "When meditation is mastered, the mind is unwavering like the flame of a lamp in a windless place.",
        "source": "Bhagavad Gita, Chapter 6, Verse 19"
    },
    {
        "text": "The soul is neither born, and nor does it die.",
        "source": "Bhagavad Gita, Chapter 2, Verse 20"
    }
]


@app.route('/')
def home():
    return render_template(
        'index.html',
        quotes=quotes[:1],
        today_summary=panjika_today()
    )

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/deities')
def deities():
    return render_template('deities.html')

@app.route('/services')
def services():
    return render_template('services.html')

@app.route('/events')
def events_page():
    return render_template(
        'events.html',
        **festival_context(
            month=request.args.get('month', 'all'),
            year=request.args.get('year')
        )
    )

@app.route('/visit')
def visit():
    return render_template('visit.html')

@app.route('/donation')
def donation():
    return render_template('donation.html')

@app.route('/blog')
def blog():
    return render_template('blog.html')

@app.route('/quotes')
def quotes_page():
    return render_template('quotes.html', quotes=quotes)

@app.route('/contact')
def contact():
    return redirect(url_for('visit', _anchor='temple-contact'), code=301)


@app.route('/gallery')
def gallery():

    images = sorted(
        (
            filename
            for filename, entry in IMAGE_MANIFEST.items()
            if filename == entry['canonical']
            and Path(filename).suffix.lower()
            in {'.jpg', '.jpeg', '.png'}
        ),
        key=str.casefold
    )

    return render_template(
        'gallery.html',
        images=images
    )



# Add context processor for current year
@app.context_processor
def inject_current_year():
    return {'current_year': datetime.now(IST).year}

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=int(os.environ.get('PORT', 5000)))
