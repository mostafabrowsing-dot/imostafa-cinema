import unittest
from unittest.mock import patch
import bot as b

class BookingDateTests(unittest.TestCase):
    def test_unavailable_date_reopening_is_not_new(self):
        previous = {'title':'Film','dates':['20261216'],'listed_dates':['20261216','20261217']}
        movie = {'title':'Film','dates':['20261216','20261217'],'listed_dates':['20261216','20261217']}
        self.assertEqual(b.added_booking_dates(previous, movie), [])
        with patch.object(b, 'get_page', return_value=''):
            self.assertEqual(b.changes({'film':previous},{'film':movie}), [])
        movie['dates'].append('20261218')
        movie['listed_dates'].append('20261218')
        self.assertEqual(b.added_booking_dates(previous, movie), ['20261218'])
        self.assertEqual(b.added_booking_dates(b.merge_seen(previous,movie), movie), [])

    def test_closed_movie_and_formats_remain_known(self):
        page = '<article class="movie-compare" data-slug="film"><h2>Film</h2><h3>City Centre Almaza</h3><strong>GOLD</strong><a href="/booking/1">3:30pm</a><strong>Standard</strong><span class="action showtime unavailable">3:30pm</span></article>'
        self.assertEqual(b.parse_formats(page), {'film':['GOLD']})
        page = page.replace('<a href="/booking/1">3:30pm</a>', '<span class="action showtime unavailable">3:30pm</span>')
        self.assertEqual(b.parse_listed_movies(page), {'film':'Film'})
        self.assertEqual(b.parse_movies(page), {})
        self.assertEqual(b.parse_formats(page), {'film':[]})
        previous = b.merge_seen({}, {'title':'Film','dates':[],'listed_dates':['20261217']})
        self.assertEqual(previous['listed_dates'], ['20261217'])
        self.assertEqual(b.added_booking_dates(previous, {'dates':['20261217']}), [])
        self.assertEqual(b.added_booking_dates({}, {'dates':['20261217']}), ['20261217'])

    def test_new_showtime_on_existing_date_alerts(self):
        # "New showtime added" alerts are on (re-enabled at the user's
        # request, 2026-12-15): a genuinely new session on an existing
        # date alerts.
        old = {'title':'Film','dates':['20261217'],'listed_dates':['20261217'],'sessions_by_date':{'20261217':{}},'session_baseline_v2':True}
        movie = {'title':'Film','dates':['20261217'],'sessions_by_date':{'20261217':{'gold|900':{'format':'GOLD','minutes':900,'time':'3:00pm','booking_link_present':True}}}}
        with patch.object(b, 'get_page', return_value=''):
            events = b.changes({'film':old},{'film':movie})
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].get('kind'), 'new_times')
        self.assertIn('New showtime added', events[0]['caption'])
        self.assertIn('3:00pm', events[0]['caption'])
        # A sold-out time that becomes bookable again is not new.
        old2 = b.merge_seen(old, movie)
        movie2 = {'title':'Film','dates':['20261217'],'sessions_by_date':{'20261217':{'gold|900':{'format':'GOLD','minutes':900,'time':'3:00pm','booking_link_present':True}}}}
        with patch.object(b, 'get_page', return_value=''):
            self.assertEqual(b.changes({'film':old2},{'film':movie2}), [])

if __name__ == '__main__':
    unittest.main()
