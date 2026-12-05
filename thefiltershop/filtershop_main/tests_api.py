import shutil
import tempfile

import PIL.Image
from django.contrib.auth.models import Group as AuthGroup
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import (
    Filter, Game_Category, Platform, Profile, Publisher, Review, Studio,
    TypeOfEntity, User, ValueForFilter, Videogame_common,
)

class ApiTestCase(TestCase):
    """Common data: one artisan, one indie and one big-studio game."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Entity and Profile save() open (and may resize) their default images: use a
        # throwaway MEDIA_ROOT holding small defaults instead of the repository's media folder.
        cls.media_root = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, cls.media_root, ignore_errors=True)
        for default_image in ('avatar.jpg', 'none.jpg'):
            PIL.Image.new('RGB', (10, 10)).save(f'{cls.media_root}/{default_image}')
        media_override = override_settings(MEDIA_ROOT=cls.media_root)
        media_override.enable()
        cls.addClassCleanup(media_override.disable)

    def setUp(self):
        self.client = APIClient()
        game_type = TypeOfEntity.objects.create(name='Video Game')
        company_type = TypeOfEntity.objects.create(name='Company')

        self.artisan_studio = Studio.objects.create(name='Artisan Studio', for_type=company_type, size_of_studio='AR')
        self.artisan_publisher = Publisher.objects.create(name='Artisan Publisher', for_type=company_type, size_of_publisher='AR')
        self.indie_studio = Studio.objects.create(name='Indie Studio', for_type=company_type, size_of_studio='IN')
        self.big_studio = Studio.objects.create(name='Big Studio', for_type=company_type, size_of_studio='BI')
        self.big_publisher = Publisher.objects.create(name='Big Publisher', for_type=company_type, size_of_publisher='BI')

        self.category = Game_Category.objects.create(name='Puzzle')
        self.platform = Platform.objects.create(name='PC')

        self.artisan_game = self._game('Artisan Game', self.artisan_studio, self.artisan_publisher, known_popularity=10)
        self.artisan_game.categories.add(self.category)
        self.artisan_game.platforms.add(self.platform)
        # An artisan studio with a big publisher is not an artisan game.
        self.published_artisan_game = self._game('Published Artisan Game', self.artisan_studio, self.big_publisher, known_popularity=5)
        self.indie_game = self._game('Indie Game', self.indie_studio, self.artisan_publisher, known_popularity=30, they_have_made_it='YE')
        self.big_game = self._game('Big Game', self.big_studio, self.big_publisher, known_popularity=90, special_sale=40)

        self.negative_filter = Filter.objects.create(name='Abusive IAP', is_positive=False)
        self.positive_filter = Filter.objects.create(name='Relaxing', is_positive=True)

    def _game(self, name, studio, publisher, **fields):
        game = Videogame_common.objects.create(name=name, for_type=TypeOfEntity.objects.get(name='Video Game'), game_type='Indie', **fields)
        game.studios.add(studio)
        game.publishers.add(publisher)
        return game

    def get_json(self, url, **params):
        response = self.client.get(url, params, HTTP_ACCEPT='application/json')
        return response, (response.json() if response['Content-Type'].startswith('application/json') else None)

    @staticmethod
    def names(results):
        return [item['name'] for item in results]


class ApiSetupTests(ApiTestCase):
    def test_api_root_lists_endpoints(self):
        response, data = self.get_json('/api/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('games', data)
        self.assertIn('studios', data)

    def test_browsable_api_renders(self):
        # Fails with TemplateDoesNotExist (rest_framework/api.html) if rest_framework is not installed.
        response = self.client.get('/api/studios/', HTTP_ACCEPT='text/html')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Artisan Studio')

    def test_api_is_read_only(self):
        response = self.client.post('/api/games/', {'name': 'New game'}, format='json')
        self.assertEqual(response.status_code, 405)


class GameApiTests(ApiTestCase):
    def test_list_is_paginated_and_least_known_first(self):
        response, data = self.get_json('/api/games/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['total_count'], 4)
        self.assertEqual(self.names(data['results']),
                         ['Published Artisan Game', 'Artisan Game', 'Indie Game', 'Big Game'])

    def test_page_size_parameter(self):
        _, data = self.get_json('/api/games/', page_size=1, page=2)
        self.assertEqual(data['total_pages'], 4)
        self.assertEqual(self.names(data['results']), ['Artisan Game'])

    def test_special_sale_is_never_exposed(self):
        _, list_data = self.get_json('/api/games/')
        _, detail_data = self.get_json(f'/api/games/{self.big_game.pk}/')
        for game in list_data['results']:
            self.assertNotIn('special_sale', game)
        self.assertNotIn('special_sale', detail_data)
        self.assertEqual(detail_data['name'], 'Big Game')

    def test_detail_404(self):
        response, _ = self.get_json('/api/games/999999/')
        self.assertEqual(response.status_code, 404)

    def test_filter_by_studio_size_artisan_requires_artisan_publisher(self):
        _, data = self.get_json('/api/games/', studio_size='ar')
        self.assertEqual(self.names(data['results']), ['Artisan Game'])

    def test_filter_by_category_and_platform(self):
        _, data = self.get_json('/api/games/', category=self.category.pk, platform=self.platform.pk)
        self.assertEqual(self.names(data['results']), ['Artisan Game'])

    def test_invalid_query_params_return_400(self):
        for params in ({'studio_size': 'XX'}, {'category': 'abc'}, {'platform': '1.5'}):
            response, _ = self.get_json('/api/games/', **params)
            self.assertEqual(response.status_code, 400, params)

    def test_artisans(self):
        _, data = self.get_json('/api/games/artisans/')
        self.assertEqual(self.names(data['results']), ['Artisan Game'])

    def test_artisans_accepts_category(self):
        other_category = Game_Category.objects.create(name='Racing')
        _, data = self.get_json('/api/games/artisans/', category=other_category.pk)
        self.assertEqual(data['results'], [])

    def test_indies(self):
        _, data = self.get_json('/api/games/indies/')
        self.assertEqual(self.names(data['results']), ['Indie Game'])

    def test_made_it(self):
        _, data = self.get_json('/api/games/made-it/')
        self.assertEqual(self.names(data['results']), ['Indie Game'])

    def test_best_of_rest_lists_bigger_studios(self):
        _, data = self.get_json('/api/games/best-of-rest/')
        self.assertEqual(self.names(data['results']), ['Big Game'])

    def test_random_artisan_skips_games_with_negative_filters(self):
        response, data = self.get_json('/api/games/random-artisan/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['name'], 'Artisan Game')

        ValueForFilter.objects.create(filter=self.negative_filter, for_entity=self.artisan_game)
        response, _ = self.get_json('/api/games/random-artisan/')
        self.assertEqual(response.status_code, 404)

    def test_random_indie_ignores_positive_filters(self):
        ValueForFilter.objects.create(filter=self.positive_filter, for_entity=self.indie_game)
        response, data = self.get_json('/api/games/random-indie/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['name'], 'Indie Game')

    def test_detail_includes_filters(self):
        ValueForFilter.objects.create(filter=self.negative_filter, for_entity=self.artisan_game, value=80)
        _, data = self.get_json(f'/api/games/{self.artisan_game.pk}/')
        self.assertEqual([f['filter']['name'] for f in data['filters']], ['Abusive IAP'])

    def test_reviews(self):
        user = User.objects.create(username='reviewer')
        profile = Profile.objects.create(user=user, name='p', full_name='Reviewer', biography='bio')
        Review.objects.create(profile=profile, game=self.indie_game, name='r', review_txt='Great', note=4)

        response, data = self.get_json(f'/api/games/{self.indie_game.pk}/reviews/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['total_count'], 1)
        self.assertEqual(data['results'][0]['reviewer_name'], 'Reviewer')

    def test_reviews_for_missing_game_is_404(self):
        response, _ = self.get_json('/api/games/999999/reviews/')
        self.assertEqual(response.status_code, 404)


class OtherEndpointTests(ApiTestCase):
    def test_studios_filter_by_size(self):
        _, data = self.get_json('/api/studios/', size='IN')
        self.assertEqual(self.names(data['results']), ['Indie Studio'])

    def test_publishers_filter_by_size(self):
        _, data = self.get_json('/api/publishers/', size='BI')
        self.assertEqual(self.names(data['results']), ['Big Publisher'])

    def test_studio_detail(self):
        response, data = self.get_json(f'/api/studios/{self.indie_studio.pk}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['size_of_studio_display'], str(Studio.SizeInPersons.INDIE.label))

    def test_filters_positive_and_negative(self):
        _, positive = self.get_json('/api/filters/positive/')
        _, negative = self.get_json('/api/filters/negative/')
        self.assertEqual(self.names(positive['results']), ['Relaxing'])
        self.assertEqual(self.names(negative['results']), ['Abusive IAP'])

    def test_filter_detail(self):
        response, data = self.get_json(f'/api/filters/{self.negative_filter.pk}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['related_from'], [])

    def test_categories_and_platforms(self):
        _, categories = self.get_json('/api/categories/')
        _, platforms = self.get_json('/api/platforms/')
        self.assertEqual(self.names(categories['results']), ['Puzzle'])
        self.assertEqual(self.names(platforms['results']), ['PC'])

    def test_curators_are_members_of_the_curator_group(self):
        curator_group = AuthGroup.objects.create(name='Curator')
        curator = User.objects.create(username='curator')
        curator.groups.add(curator_group)
        Profile.objects.create(user=curator, name='c', full_name='A Curator', biography='bio',
                               contribution_level=Profile.ContributorLevel.CURATOR)
        Profile.objects.create(user=User.objects.create(username='supporter'), name='s', full_name='A Supporter',
                               biography='bio', contribution_level=Profile.ContributorLevel.SUPPORTER)

        _, data = self.get_json('/api/curators/')
        self.assertEqual([c['full_name'] for c in data['results']], ['A Curator'])

    def test_hall_of_shame(self):
        self.big_studio.in_hall_of_shame = True
        self.big_studio.save()
        _, data = self.get_json('/api/hall-of-shame/')
        self.assertEqual(self.names(data['studios']), ['Big Studio'])
        self.assertEqual(data['games'], [])
        for key in ('publishers', 'sponsors', 'online_shops', 'physical_shops'):
            self.assertEqual(data[key], [])

    def test_sponsors_and_recommendations(self):
        for url in ('/api/sponsors/', '/api/sponsor-recommendations/'):
            response, data = self.get_json(url)
            self.assertEqual(response.status_code, 200, url)
            self.assertEqual(data['results'], [])


class SearchApiTests(ApiTestCase):
    def test_query_too_short(self):
        for q in ('', 'ab', '  ab  '):
            response, _ = self.get_json('/api/search/', q=q)
            self.assertEqual(response.status_code, 400, q)

    def test_search_across_types(self):
        _, data = self.get_json('/api/search/', q='indie')
        self.assertEqual(self.names(data['games']), ['Indie Game'])
        self.assertEqual(self.names(data['studios']), ['Indie Studio'])
        self.assertEqual(data['publishers'], [])
        self.assertEqual(data['filters'], [])
        self.assertNotIn('special_sale', data['games'][0])
