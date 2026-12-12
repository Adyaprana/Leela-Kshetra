"""Read-only offline Odia Panjika and seasonal fallback; no runtime astronomy engine."""
from calendar import Calendar, monthrange, month_name
from datetime import date, datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
# (name, Odia name, category, traditional rule, start month/day, end month/day,
#  short description). A day of None means the end of that month.
# These are intentionally broad typical seasonal windows, never exact predictions.
FESTIVALS = (
    ('English New Year', 'ଇଂରାଜୀ ନବବର୍ଷ', 'Gregorian', 'Gregorian · January 1', (1, 1), (1, 1), 'A new beginning and a moment for reflection.'),
    ('Makar Sankranti', 'ମକର ସଂକ୍ରାନ୍ତି', 'Solar', 'Sun enters Makara (Capricorn)', (1, 14), (1, 15), 'Harvest traditions and gratitude for the changing season.'),
    ('Saraswati Puja', 'ସରସ୍ୱତୀ ପୂଜା', 'Lunar', 'Magha Shukla Panchami', (1, 1), (2, None), 'Worship of the goddess of learning, music and knowledge.'),
    ('Maha Shivaratri', 'ମହା ଶିବରାତ୍ରି', 'Lunar', 'Phalguna Krishna Chaturdashi (Purnimanta); night observance', (2, 1), (3, None), 'A sacred night of devotion to Lord Shiva.'),
    ('Dola Purnima', 'ଦୋଳ ପୂର୍ଣ୍ଣିମା', 'Lunar', 'Phalguna Purnima', (2, 1), (3, None), 'The swing festival of Radha and Krishna.'),
    ('Holi', 'ହୋଲି', 'Lunar', 'Regional observance around Dola Purnima', (2, 1), (3, None), 'Celebration of colour, joy and togetherness.'),
    ('Ram Navami', 'ରାମ ନବମୀ', 'Lunar', 'Chaitra Shukla Navami', (3, 1), (4, None), 'Celebrates the birth of Lord Rama.'),
    ('Pana Sankranti', 'ପଣା ସଂକ୍ରାନ୍ତି', 'Solar', 'Mesha Sankranti · Odia New Year', (4, 13), (4, 15), 'The Odia solar new year and the tradition of pana.'),
    ('Odia Hanuman Jayanti', 'ହନୁମାନ ଜୟନ୍ତୀ', 'Solar', 'Pana Sankranti tradition in Odisha', (4, 13), (4, 15), 'Honours Lord Hanuman and his devotion.'),
    ('Akshaya Tritiya', 'ଅକ୍ଷୟ ତୃତୀୟା', 'Lunar', 'Vaishakha Shukla Tritiya', (4, 1), (5, None), 'An auspicious occasion linked to agricultural beginnings and chariot construction in Puri.'),
    ('Chandan Yatra', 'ଚନ୍ଦନ ଯାତ୍ରା', 'Jagannath', 'Begins on Vaishakha Shukla Tritiya', (4, 1), (5, None), 'Sandalwood and cooling rituals; the window refers to the start, not the duration.'),
    ('Sabitri Brata', 'ସାବିତ୍ରୀ ବ୍ରତ', 'Lunar', 'Jyeshtha Amavasya (Purnimanta)', (5, 1), (6, None), 'An Odia observance honouring Savitri and family well-being.'),
    ('Snana Purnima', 'ସ୍ନାନ ପୂର୍ଣ୍ଣିମା', 'Jagannath', 'Jyeshtha Purnima', (5, 1), (6, None), 'The ceremonial bathing of the Jagannath deities.'),
    ('Raja Parba', 'ରଜ ପର୍ବ', 'Solar', 'Around Mithuna Sankranti', (6, 13), (6, 17), 'Honours womanhood, the earth and the agricultural cycle.'),
    ('Rath Yatra', 'ରଥ ଯାତ୍ରା', 'Jagannath', 'Ashadha Shukla Dwitiya', (6, 1), (7, None), 'The sacred chariot journey of Jagannath, Balabhadra and Subhadra.'),
    ('Hera Panchami', 'ହେରା ପଞ୍ଚମୀ', 'Jagannath', 'Fifth-day tradition of the Rath Yatra cycle; ritual schedule applies', (6, 1), (7, None), 'A ritual centred on Goddess Lakshmi during the chariot festival.'),
    ('Bahuda Yatra', 'ବାହୁଡ଼ା ଯାତ୍ରା', 'Jagannath', 'Ashadha Shukla Dashami', (6, 1), (7, None), 'The return journey of the sacred chariots.'),
    ('Suna Besha', 'ସୁନା ବେଶ', 'Jagannath', 'Ashadha Shukla Ekadashi after Bahuda', (6, 1), (7, None), 'The golden adornment of the deities during the chariot festival cycle.'),
    ('Niladri Bije', 'ନୀଳାଦ୍ରି ବିଜେ', 'Jagannath', 'Ashadha Shukla Trayodashi tradition; ritual schedule applies', (6, 1), (7, None), 'The return of the deities to the sanctum.'),
    ('Raksha Bandhan / Gamha Purnima', 'ଗହ୍ମା ପୂର୍ଣ୍ଣିମା', 'Lunar', 'Shravana Purnima', (7, 1), (8, None), 'Family bonds and the celebration of Lord Balabhadra in Odisha.'),
    ('Krishna Janmashtami', 'ଜନ୍ମାଷ୍ଟମୀ', 'Lunar', 'Bhadrapada Krishna Ashtami (Purnimanta); night observance', (8, 1), (9, None), 'Celebrates the birth of Lord Krishna.'),
    ('Ganesh Chaturthi', 'ଗଣେଶ ଚତୁର୍ଥୀ', 'Lunar', 'Bhadrapada Shukla Chaturthi', (8, 1), (9, None), 'Worship of Lord Ganesha, the remover of obstacles.'),
    ('Nuakhai', 'ନୂଆଖାଇ', 'Lunar', 'Bhadrapada Shukla Panchami tradition; local lagna applies', (8, 1), (9, None), 'A harvest festival particularly cherished in western Odisha.'),
    ('Radha Ashtami', 'ରାଧାଷ୍ଟମୀ', 'Lunar', 'Bhadrapada Shukla Ashtami', (8, 1), (9, None), 'Honours Sri Radha and the spirit of divine love.'),
    ('Navratri', 'ନବରାତ୍ରି', 'Lunar', 'Ashwina Shukla Paksha, beginning with Pratipada', (9, 1), (10, None), 'The autumn observance of the Divine Mother.'),
    ('Durga Puja', 'ଦୁର୍ଗା ପୂଜା', 'Lunar', 'Ashwina Shukla Paksha; Saptami to Navami among the main days', (9, 1), (10, None), 'Celebrates Goddess Durga and the triumph of good.'),
    ('Vijaya Dashami', 'ବିଜୟା ଦଶମୀ', 'Lunar', 'Ashwina Shukla Dashami', (9, 1), (10, None), 'Marks the victory of righteousness.'),
    ('Gajalakshmi Puja', 'ଗଜଲକ୍ଷ୍ମୀ ପୂଜା', 'Lunar', 'Ashwina Purnima tradition in Odisha', (9, 1), (10, None), 'Worship of Goddess Lakshmi in the autumn season.'),
    ('Kumar Purnima', 'କୁମାର ପୂର୍ଣ୍ଣିମା', 'Lunar', 'Ashwina Purnima', (9, 1), (10, None), 'An Odia full-moon tradition.'),
    ('Kartika Masa', 'କାର୍ତ୍ତିକ ମାସ', 'Lunar', 'Traditional Kartika lunar month (Purnimanta)', (10, 1), (11, None), 'A period of devotion and sacred observances; not a calculated duration.'),
    ('Diwali', 'ଦୀପାବଳି', 'Lunar', 'Kartika Amavasya (Purnimanta); evening rule applies', (10, 1), (11, None), 'The festival of lights and spiritual renewal.'),
    ('Kali Puja', 'କାଳୀ ପୂଜା', 'Lunar', 'Kartika Amavasya (Purnimanta); night rule applies', (10, 1), (11, None), 'Night worship of Goddess Kali.'),
    ('Panchuka', 'ପଞ୍ଚୁକ', 'Lunar', 'Concluding Kartika observances through Purnima', (10, 1), (11, None), 'The concluding sacred days of Kartika.'),
    ('Kartika Purnima', 'କାର୍ତ୍ତିକ ପୂର୍ଣ୍ଣିମା', 'Lunar', 'Kartika Purnima', (10, 1), (11, None), 'A sacred full moon associated with worship and pilgrimage.'),
    ('Boita Bandana', 'ବୋଇତ ବନ୍ଦାଣ', 'Lunar', 'Kartika Purnima', (10, 1), (11, None), 'Recalls the maritime heritage of Odisha through symbolic boats.'),
    ('Prathamastami', 'ପ୍ରଥମାଷ୍ଟମୀ', 'Lunar', 'Margashira Krishna Ashtami', (11, 1), (12, None), 'A tradition honouring the eldest child in the family.'),
    ('Manabasa Gurubara', 'ମାଣବସା ଗୁରୁବାର', 'Lunar', 'Thursdays of the traditional Margashira month', (11, 1), (12, None), 'Thursday worship of Goddess Lakshmi; exact Thursdays need Panjika confirmation.'),
)


def bounds(item, year):
    start, end = item[4:6]
    end_year = year + (end[0] < start[0])
    return date(year, start[0], start[1]), date(end_year, end[0], end[1] or monthrange(end_year, end[0])[1])


def label(start, end):
    if start == end:
        return f'{start.day} {month_name[start.month]}'
    if start.month == end.month and start.year == end.year:
        return f'{start.day}–{end.day} {month_name[start.month]}'
    return f'{start.day} {month_name[start.month]} – {end.day} {month_name[end.month]}'


def occurrence(item, year):
    start, end = bounds(item, year)
    return dict(name=item[0], odia=item[1], kind=item[2], rule=item[3], description=item[6],
                start=start, end=end, window=label(start, end), year=year,
                fixed=item[2] == 'Gregorian')


def month_calendar(year, month, today):
    """Civil dates only; never assign unverified lunar observances to cells."""
    previous = date(year, month, 1) - timedelta(days=1)
    following = date(year, month, monthrange(year, month)[1]) + timedelta(days=1)
    weeks = []
    for week in Calendar(firstweekday=6).monthdayscalendar(year, month):
        cells = []
        for number in week:
            if not number:
                cells.append(None)
                continue
            day = date(year, month, number)
            cells.append(dict(number=number, iso=day.isoformat(), today=day == today,
                              fixed='English New Year' if (month, number) == (1, 1) else '', observances=[]))
        weeks.append(cells)
    return dict(weeks=weeks, label=f'{month_name[month]} {year}', previous=previous,
                following=following, month=month, year=year)


def _seasonal_context(month='all', year=None, *, today=None):
    today = today or datetime.now(IST).date()
    years = tuple(range(min(today.year, 2020), max(today.year + 1, 2030) + 1))
    year = int(year) if str(year) in tuple(map(str, years)) else today.year
    months = [('all', 'All months')] + [(str(m), month_name[m]) for m in range(1, 13)]
    month = str(month) if str(month) in dict(months) else 'all'
    annual = sorted((occurrence(item, year) for item in FESTIVALS), key=lambda row: row['start'])
    if month != 'all':
        m = int(month)
        first, last = date(year, m, 1), date(year, m, monthrange(year, m)[1])
        annual = [row for row in annual if row['start'] <= last and row['end'] >= first]
    next_rows = []
    for item in FESTIVALS:
        row = occurrence(item, today.year)
        if row['end'] < today:
            row = occurrence(item, today.year + 1)
        # Do not rank a festival as upcoming while its broad window includes today.
        if row['start'] > today or row['fixed']:
            next_rows.append(row)
    next_rows.sort(key=lambda row: row['start'])
    grid_month = today.month if month == 'all' and year == today.year else (1 if month == 'all' else int(month))
    grid = month_calendar(year, grid_month, today)
    first = date(year, grid_month, 1)
    last = date(year, grid_month, monthrange(year, grid_month)[1])
    month_observances = [row for row in (occurrence(item, year) for item in FESTIVALS)
                         if row['start'] <= last and row['end'] >= first]
    return dict(calendar_grid=grid, month_observances=month_observances, festivals=annual, upcoming=next_rows[:4], selected_month=month, selected_year=year,
                years=years, months=months, today=today, total=len(FESTIVALS))

# Optional offline data source. No upstream code is imported or executed.
import os
import sqlite3
from pathlib import Path
from contextlib import closing
import logging

LOG = logging.getLogger(__name__)
GRAND = frozenset({
    'Makar Sankranti', 'Vasanta Panchami / Saraswati Puja', 'Maha Shivaratri',
    'Dola Purnima', 'Rama Navami', 'Pana Sankranti (Odia New Year)',
    'Akshaya Tritiya', 'Chandan Yatra Begins', 'Savitri Amavasya', 'Snana Yatra',
    'Mithuna Sankranti (Raja Parba)', 'Rath Yatra', 'Hera Panchami', 'Bahuda Yatra',
    'Suna Besha', 'Adhara Pana', 'Niladri Bije', 'Gamha Purnima', 'Janmashtami',
    'Ganesh Chaturthi', 'Nuakhai', 'Maa Biraja Ashtami', 'Durga Saptami',
    'Durga Ashtami', 'Mahanavami', 'Dussehra / Vijaya Dashami', 'Kumar Purnima',
    'Diwali / Lakshmi Puja', 'Kartik Purnima / Boita Bandana', 'Prathamastami',
    'English New Year',
})


def _read_month(year, month):
    path = Path(os.environ.get('LK_PANJIKA_DB') or
                Path(__file__).resolve().parent / 'instance' / 'panchang.db')
    if not path.is_file():
        return None
    first = date(year, month, 1).isoformat()
    last = date(year, month, monthrange(year, month)[1]).isoformat()
    try:
        uri = Path(path).resolve().as_uri() + '?mode=ro'
        with closing(sqlite3.connect(uri, uri=True, timeout=2)) as db:
            db.row_factory = sqlite3.Row
            days = {r['date']: dict(r) for r in db.execute('''
                SELECT date, tithi_en, tithi_or, tithi_end_ts, paksha_en,
                       paksha_or, chandra_masa_en, chandra_masa_or,
                       soura_masa_en, soura_masa_or, nakshatra_en,
                       nakshatra_or, nakshatra_end_ts, sunrise, sunset,
                       yoga_en, karana_en
                FROM panchang_days WHERE date BETWEEN ? AND ? ORDER BY date
            ''', (first, last))}
            rows = [dict(r) for r in db.execute('''
                SELECT date, name_en, name_or, tradition FROM festivals
                WHERE date BETWEEN ? AND ? AND tradition IN ('common','jagannath','biraja')
                GROUP BY date, name_en, name_or, tradition ORDER BY date, name_en, tradition
            ''', (date(year, 1, 1).isoformat(), date(year, 12, 31).isoformat()))]
        if len(days) != monthrange(year, month)[1] or any(
            not day.get('tithi_en') or not day.get('paksha_en') for day in days.values()
        ):
            return None
    except (OSError, sqlite3.Error, ValueError):
        LOG.warning('Offline Panjika unavailable; using seasonal guide.', exc_info=True)
        return None
    return days, rows


def festival_context(month='all', year=None, *, today=None):
    context = _seasonal_context(month, year, today=today)
    grid = context['calendar_grid']
    data = _read_month(grid['year'], grid['month'])
    context.update(source_available=False, daily_data={}, grand_festivals=[], source_month=[],
                   today_summary=panjika_today(context['today']))
    if data is None:
        return context
    days, rows = data
    # Fixed Gregorian recurrence is independent of the source data.
    fixed = dict(date=f"{grid['year']}-01-01", name_en='English New Year',
                 name_or='ଇଂରାଜୀ ନବବର୍ଷ', tradition='gregorian')
    rows = sorted([*rows, fixed], key=lambda r: (r['date'], r['name_en']))
    for row in rows:
        row['date_label'] = date.fromisoformat(row['date']).strftime('%d %B')
        if row['date'] in days:
            days[row['date']].setdefault('observances', []).append(row)
    for week in grid['weeks']:
        for cell in week:
            if cell:
                cell['observances'] = days[cell['iso']].get('observances', [])
    context.update(source_available=True, daily_data=days,
                   source_month=[r for r in rows if r['date'] in days],
                   grand_festivals=[r for r in rows if r['name_en'] in GRAND])
    return context


def panjika_today(today=None):
    """Current civil day in IST, independent of the browsed calendar month."""
    today = today or datetime.now(IST).date()
    result = _read_month(today.year, today.month)
    info = result[0].get(today.isoformat(), {}) if result else {}
    observances = [r for r in result[1] if r['date'] == today.isoformat()] if result else []
    if (today.month, today.day) == (1, 1):
        observances.append(dict(name_en='English New Year', name_or='ଇଂରାଜୀ ନବବର୍ଷ', tradition='gregorian'))
    # Combine identical names in the compact summary; the calendar retains traditions.
    names = list(dict.fromkeys(r['name_en'] for r in observances))
    return dict(date=today, date_label=f'{today:%A}, {today.day} {today:%B %Y}',
                available=bool(info), tithi=info.get('tithi_en'), paksha=info.get('paksha_en'),
                tithi_or=info.get('tithi_or'), observances=names)
