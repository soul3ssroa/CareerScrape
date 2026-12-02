from datetime import date
from unittest.mock import patch

from django.test import SimpleTestCase

from jobs.scraper import scrape_paylocity_site


class PaylocityScraperTests(SimpleTestCase):
    def setUp(self):
        self.listing_html = (
            '<script>window.pageData = {"ModuleId":"8446","ModuleTitle":"Park Bank",'
            '"Jobs":[{"JobId":123,"JobTitle":"Teller",'
            '"PublishedDate":"2026-12-01T16:45:34-06:00",'
            '"LocationName":"Park Bank Center",'
            '"JobLocation":{"City":"Madison","State":"WI","Name":"Park Bank Center"},'
            '"Description":""}]};</script>'
        )
        self.detail_html = (
            '<meta property="og:description" content="Help customers at Park Bank.">'
        )
        self.site = {
            'company': 'Park Bank',
            'url': (
                'https://recruiting.paylocity.com/recruiting/jobs/All/'
                '94a42749-e47d-42cb-a9b7-95da7bb9fb99/Park-Bank'
            ),
        }

    def test_scrapes_page_data_and_enriches_description(self):
        with (
            patch(
                'jobs.scraper._fetch_html',
                side_effect=[self.listing_html, self.detail_html],
            ),
            patch(
                'jobs.scraper._save_job_source',
                side_effect=lambda job, source: job['url'],
            ) as save_job,
        ):
            urls = scrape_paylocity_site(self.site)

        self.assertEqual(
            urls,
            [
                'https://recruiting.paylocity.com/Recruiting/Jobs/Details/'
                '123?moduleId=8446'
            ],
        )
        saved_job = save_job.call_args.args[0]
        self.assertEqual(saved_job['company'], 'Park Bank')
        self.assertEqual(saved_job['location'], 'Madison, WI')
        self.assertEqual(saved_job['posted_date'], date(2026, 12, 1))
        self.assertEqual(saved_job['description'], 'Help customers at Park Bank.')
        self.assertEqual(save_job.call_args.args[1], 'paylocity')

    def test_applies_location_filter(self):
        with (
            patch(
                'jobs.scraper._fetch_html',
                side_effect=[self.listing_html, self.detail_html],
            ),
            patch('jobs.scraper._save_job_source') as save_job,
        ):
            urls = scrape_paylocity_site(self.site, location_filter='New York')

        self.assertEqual(urls, [])
        save_job.assert_not_called()
