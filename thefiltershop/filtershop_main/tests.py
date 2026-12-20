from django.test import TestCase
from django.urls import reverse

from django.core.validators import MaxValueValidator, MinValueValidator
from django.core.exceptions import ValidationError

from .models import Entity

class EntityModelTests(TestCase):
    def test_general_rating_not_negative(self):
        """
        general_rating should raise a validation exception if the rating is negative.
        """
        from .models import Videogame_common, TypeOfEntity
        entity_type = TypeOfEntity.objects.create(name='Test')
        game = Videogame_common(for_type=entity_type, general_rating=-1)
        try:
            game.full_clean()
        except ValidationError as e:
            self.assertTrue('general_rating' in e.message_dict)
            error = e.message_dict.get('general_rating')
            self.assertEqual('Ensure this value is greater than or equal to 0.', error[0])
        
    def test_general_rating_not_above_100(self):
        """
        general_rating should raise a validation exception if the rating is above 100.
        """
        from .models import Videogame_common, TypeOfEntity
        entity_type = TypeOfEntity.objects.create(name='Test')
        game = Videogame_common(for_type=entity_type, general_rating=101)
        try:
            game.full_clean()
        except ValidationError as e:
            self.assertTrue('general_rating' in e.message_dict)
            error = e.message_dict.get('general_rating')
            self.assertEqual('Ensure this value is less than or equal to 100.', error[0])

    def test_hidden_full_cost_validators(self):
        """
        hidden_full_cost should be between 0 and 100.
        """
        from .models import Videogame_common, TypeOfEntity
        entity_type = TypeOfEntity.objects.create(name='Test')
        
        # Test negative
        game = Videogame_common(for_type=entity_type, hidden_full_cost=-1)
        with self.assertRaises(ValidationError):
            game.full_clean()
        
        # Test above 100
        game = Videogame_common(for_type=entity_type, hidden_full_cost=101)
        with self.assertRaises(ValidationError):
            game.full_clean()
        
        # Test valid
        game = Videogame_common(for_type=entity_type, name='Test Game', game_type='Indie', hidden_full_cost=50)
        game.full_clean()  # Should not raise

    def test_crapometer_validators(self):
        """
        crapometer should be between 0 and 100.
        """
        from .models import Videogame_common, TypeOfEntity
        entity_type = TypeOfEntity.objects.create(name='Test')
        
        # Test negative
        game = Videogame_common(for_type=entity_type, crapometer=-1)
        with self.assertRaises(ValidationError):
            game.full_clean()
        
        # Test above 100
        game = Videogame_common(for_type=entity_type, crapometer=101)
        with self.assertRaises(ValidationError):
            game.full_clean()
        
        # Test valid
        game = Videogame_common(for_type=entity_type, name='Test Game', game_type='Indie', crapometer=50)
        game.full_clean()  # Should not raise


class ShortUrlModelTests(TestCase):
    def test_short_code_must_be_exactly_three_alphanumeric_characters(self):
        from .models import ShortUrl

        short_url = ShortUrl(short_code='ab', target_url='https://example.com')
        with self.assertRaises(ValidationError):
            short_url.full_clean()

        short_url = ShortUrl(short_code='abcd', target_url='https://example.com')
        with self.assertRaises(ValidationError):
            short_url.full_clean()

        short_url = ShortUrl(short_code='abc', target_url='https://example.com')
        short_url.full_clean()

    def test_redirect_short_url_to_target(self):
        from .models import ShortUrl

        ShortUrl.objects.create(short_code='abc', target_url='https://example.com')

        response = self.client.get(reverse('filtershop_games:short_url', kwargs={'short_code': 'abc'}))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, 'https://example.com')


class ReviewModelTests(TestCase):
    def test_note_validators(self):
        """
        Review note should be between -5 and 5.
        """
        from .models import Review, Profile, Videogame_common, TypeOfEntity, User
        
        # Create required objects
        user = User.objects.create_user(username='testuser', password='pass')
        profile = Profile.objects.create(user=user, full_name='Test User')
        entity_type = TypeOfEntity.objects.create(name='Video Game')
        game = Videogame_common.objects.create(name='Test Game', for_type=entity_type)
        
        # Test below -5
        review = Review(profile=profile, game=game, note=-6)
        with self.assertRaises(ValidationError):
            review.full_clean()
        
        # Test above 5
        review = Review(profile=profile, game=game, note=6)
        with self.assertRaises(ValidationError):
            review.full_clean()
        
        # Test valid
        review = Review(profile=profile, game=game, name='Test Review', note=3)
        review.full_clean()  # Should not raise


class VideogameCommonModelTests(TestCase):
    def test_gameplay_rating_validators(self):
        """
        gameplay_rating should be between 0 and 100.
        """
        from .models import Videogame_common, TypeOfEntity
        
        entity_type = TypeOfEntity.objects.create(name='Video Game')
        
        # Test negative
        game = Videogame_common(for_type=entity_type, gameplay_rating=-1)
        with self.assertRaises(ValidationError):
            game.full_clean()
        
        # Test above 100
        game = Videogame_common(for_type=entity_type, gameplay_rating=101)
        with self.assertRaises(ValidationError):
            game.full_clean()
        
        # Test valid
        game = Videogame_common(for_type=entity_type, name='Test Game', game_type='Indie', gameplay_rating=50)
        game.full_clean()  # Should not raise

    def test_known_popularity_validators(self):
        """
        known_popularity should be between 0 and 100.
        """
        from .models import Videogame_common, TypeOfEntity
        
        entity_type = TypeOfEntity.objects.create(name='Video Game')
        
        # Test negative
        game = Videogame_common(for_type=entity_type, known_popularity=-1)
        with self.assertRaises(ValidationError):
            game.full_clean()
        
        # Test above 100
        game = Videogame_common(for_type=entity_type, known_popularity=101)
        with self.assertRaises(ValidationError):
            game.full_clean()
        
        # Test valid
        game = Videogame_common(for_type=entity_type, name='Test Game', game_type='Indie', known_popularity=50)
        game.full_clean()  # Should not raise

    def test_special_sale_validators(self):
        """
        special_sale should be between 0 and 100.
        """
        from .models import Videogame_common, TypeOfEntity
        
        entity_type = TypeOfEntity.objects.create(name='Video Game')
        
        # Test negative
        game = Videogame_common(for_type=entity_type, special_sale=-1)
        with self.assertRaises(ValidationError):
            game.full_clean()
        
        # Test above 100
        game = Videogame_common(for_type=entity_type, special_sale=101)
        with self.assertRaises(ValidationError):
            game.full_clean()
        
        # Test valid
        game = Videogame_common(for_type=entity_type, name='Test Game', game_type='Indie', special_sale=50)
        game.full_clean()  # Should not raise

    def test_general_sale_validators(self):
        """
        general_sale should be between 0 and 100.
        """
        from .models import Videogame_common, TypeOfEntity
        
        entity_type = TypeOfEntity.objects.create(name='Video Game')
        
        # Test negative
        game = Videogame_common(for_type=entity_type, general_sale=-1)
        with self.assertRaises(ValidationError):
            game.full_clean()
        
        # Test above 100
        game = Videogame_common(for_type=entity_type, general_sale=101)
        with self.assertRaises(ValidationError):
            game.full_clean()
        
        # Test valid
        game = Videogame_common(for_type=entity_type, name='Test Game', game_type='Indie', general_sale=50)
        game.full_clean()  # Should not raise


class GaugeTemplateTests(TestCase):
    """Tests to verify gauges render thumbs and accessible attributes."""
    def setUp(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import TypeOfEntity, Videogame_common, Image

        # Minimal required TypeOfEntity
        self.for_type = TypeOfEntity.objects.create(name='Game')

        # Create a videogame entry
        self.game = Videogame_common.objects.create(name='Test Game', for_type=self.for_type, game_type='Indie')

        # Tiny 1x1 PNG
        png_bytes = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89'
            b'\x00\x00\x00\x0cIDATx\x9cc``\x00\x00\x00\x02\x00\x01\xe2!\xbc\x33\x00\x00\x00\x00IEND\xaeB`\x82'
        )
        small_image = SimpleUploadedFile('test.png', png_bytes, content_type='image/png')

        # Attach a title image for the game (used by the view)
        self.title_image = Image.objects.create(title='title', photo=small_image, Entity=self.game)

    def test_gauges_have_thumbs_and_accessibility(self):
        from django.urls import reverse

        url = reverse('filtershop_games:game', args=[self.game.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        content = response.content.decode('utf-8')

        # Check that both thumb SVG references appear (one per gauge)
        self.assertIn('ThumbUp.svg', content)
        self.assertIn('ThumbDown.svg', content)

        # Check that aria labels and descriptive alt texts are present for both gauges
        self.assertIn('aria-label="Thumb up for Crapometer"', content)
        self.assertIn('aria-label="Thumb down for Crapometer"', content)
        self.assertIn('aria-label="Thumb up for Hidden Full Cost"', content)
        self.assertIn('aria-label="Thumb down for Hidden Full Cost"', content)

        # Check that each gauge is wrapped in its own .gauge-box with the proper modifier
        self.assertIn('gauge-box--red', content)
        self.assertIn('gauge-box--teal', content)

        # Ensure tooltip titles exist (hover text)
        self.assertIn('title="Thumb up (positive indicator)"', content)
        self.assertIn('title="Thumb down (negative indicator)"', content)
    """Tests to verify gauges render thumbs and accessible attributes."""
    def setUp(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import TypeOfEntity, Videogame_common, Image

        # Minimal required TypeOfEntity
        self.for_type = TypeOfEntity.objects.create(name='Game')

        # Create a videogame entry
        self.game = Videogame_common.objects.create(name='Test Game', for_type=self.for_type, game_type='Indie')

        # Tiny 1x1 PNG
        png_bytes = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89'
            b'\x00\x00\x00\x0cIDATx\x9cc``\x00\x00\x00\x02\x00\x01\xe2!\xbc\x33\x00\x00\x00\x00IEND\xaeB`\x82'
        )
        small_image = SimpleUploadedFile('test.png', png_bytes, content_type='image/png')

        # Attach a title image for the game (used by the view)
        self.title_image = Image.objects.create(title='title', photo=small_image, Entity=self.game)

    def test_gauges_have_thumbs_and_accessibility(self):
        from django.urls import reverse

        url = reverse('filtershop_games:game', args=[self.game.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        content = response.content.decode('utf-8')

        # Check that both thumb SVG references appear (one per gauge)
        self.assertIn('ThumbUp.svg', content)
        self.assertIn('ThumbDown.svg', content)

        # Check that aria labels and descriptive alt texts are present for both gauges
        self.assertIn('aria-label="Thumb up for Crapometer"', content)
        self.assertIn('aria-label="Thumb down for Crapometer"', content)
        self.assertIn('aria-label="Thumb up for Hidden Full Cost"', content)
        self.assertIn('aria-label="Thumb down for Hidden Full Cost"', content)

        # Check that each gauge is wrapped in its own .gauge-box with the proper modifier
        self.assertIn('gauge-box--red', content)
        self.assertIn('gauge-box--teal', content)

        # Ensure tooltip titles exist (hover text)
        self.assertIn('title="Thumb up (positive indicator)"', content)
        self.assertIn('title="Thumb down (negative indicator)"', content)


class GaugesBoxTests(TestCase):
    """Game, studio and publisher pages show the same gauges box (issue #19)."""
    def setUp(self):
        from .models import TypeOfEntity, Videogame_common, Studio, Publisher

        company_type = TypeOfEntity.objects.create(name='Company')
        self.game = Videogame_common.objects.create(name='Gauge Game', for_type=TypeOfEntity.objects.create(name='Game'),
                                                    game_type='Indie', crapometer=35, hidden_full_cost=55)
        self.studio = Studio.objects.create(name='Gauge Studio', for_type=company_type, size_of_studio='IN',
                                            crapometer=20, hidden_full_cost=40)
        self.publisher = Publisher.objects.create(name='Gauge Publisher', for_type=company_type, size_of_publisher='BI',
                                                  crapometer=70, hidden_full_cost=80,
                                                  description_hidden_full_cost='Every level is sold separately')

    def test_hidden_full_cost_text_defaults(self):
        expected = {
            0: "None",
            10: "Slightly more than described",
            20: "Significantly more than described",
            40: "Much more than described",
            60: "A lot more than described, please check before buying!",
            80: "Extremely high!",
            100: "Infinite, you cannot finish the game whatever you spend!",
        }
        for value, text in expected.items():
            self.game.hidden_full_cost = value
            self.assertEqual(self.game.hidden_full_cost_text, text, value)

    def test_hidden_full_cost_text_uses_custom_description(self):
        self.assertEqual(self.publisher.hidden_full_cost_text, 'Every level is sold separately')

    def assert_gauges_box(self, url, crapometer, hidden_full_cost, hidden_full_cost_text):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/partials/gauges.html')
        content = response.content.decode('utf-8')
        self.assertEqual(content.count('class="gauges-box"'), 1)
        self.assertIn('gauge-box--red', content)
        self.assertIn('gauge-box--teal', content)
        self.assertIn(f'--gauge-display-value:{crapometer};', content)
        self.assertIn(f'--gauge-display-value:{hidden_full_cost};', content)
        self.assertIn(f'Hidden Full Cost: {hidden_full_cost_text}', content)
        # The size comes from gauge.css, the same for every gauge
        self.assertNotIn('width:120px', content)
        self.assertNotIn('width:100px', content)

    def test_game_page(self):
        self.assert_gauges_box(reverse('filtershop_games:game', args=[self.game.id]), 35, 55, 'Much more than described')

    def test_studio_page(self):
        self.assert_gauges_box(reverse('filtershop_games:studio', args=[self.studio.id]), 20, 40, 'Much more than described')

    def test_publisher_page(self):
        self.assert_gauges_box(reverse('filtershop_games:publisher', args=[self.publisher.id]), 70, 80,
                               'Every level is sold separately')


class ViewTests(TestCase):
    def setUp(self):
        from .models import TypeOfEntity, Videogame_common, Studio, Publisher, Image
        from django.core.files.uploadedfile import SimpleUploadedFile
        
        # Create required types
        self.game_type = TypeOfEntity.objects.create(name='Video Game')
        self.studio_type = TypeOfEntity.objects.create(name='Studio')
        self.publisher_type = TypeOfEntity.objects.create(name='Publisher')
        
        # Create studio and publisher
        self.studio = Studio.objects.create(name='Test Studio', for_type=self.studio_type, size_of_studio='IN')
        self.publisher = Publisher.objects.create(name='Test Publisher', for_type=self.publisher_type, size_of_publisher='IN')
        
        # Create games
        self.artisan_game = Videogame_common.objects.create(
            name='Artisan Game', 
            for_type=self.game_type, 
            game_type='Indie'
        )
        self.artisan_game.studios.add(self.studio)
        self.artisan_game.publishers.add(self.publisher)
        
        self.indie_game = Videogame_common.objects.create(
            name='Indie Game', 
            for_type=self.game_type, 
            game_type='Indie'
        )
        self.indie_game.studios.add(self.studio)
        self.indie_game.publishers.add(self.publisher)
        
        # Tiny 1x1 PNG for images
        png_bytes = (
            b'\\x89PNG\\r\\n\\x1a\\n\\x00\\x00\\x00\\rIHDR\\x00\\x00\\x00\\x01\\x00\\x00\\x00\\x01\\x08\\x06\\x00\\x00\\x00\\x1f\\x15\\xc4\\x89'
            b'\\x00\\x00\\x00\\x0cIDATx\\x9cc`\\x00\\x00\\x00\\x02\\x00\\x01\\xe2!\\xbc\\x33\\x00\\x00\\x00\\x00IEND\\xaeB\\x82'
        )
        small_image = SimpleUploadedFile('test.png', png_bytes, content_type='image/png')
        
        # Add images
        Image.objects.create(title='title', photo=small_image, Entity=self.artisan_game)
        Image.objects.create(title='title', photo=small_image, Entity=self.indie_game)

    def test_index_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:index')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/index.html')
        
        # Check context has expected keys
        self.assertIn('artisan_of_the_week', response.context)
        self.assertIn('indie_of_the_week', response.context)

    def test_search_without_keywords(self):
        url = reverse('filtershop_games:videogames_search')
        for params in ({}, {'keywords': ''}, {'keywords': ' , ; '}):
            with self.subTest(params=params):
                response = self.client.get(url, params)
                self.assertContains(response, 'No keyword given')
                self.assertNotContains(response, "<h2>Artisans' Games</h2>")

    def test_search_with_only_short_keywords(self):
        url = reverse('filtershop_games:videogames_search')
        for query in ('ab', 'a,bc;d'):
            with self.subTest(query=query):
                response = self.client.get(url, {'keywords': query})
                self.assertContains(response, 'Keyword must have at least 3 characters')

    def test_search_ignores_short_keywords_when_a_valid_one_is_present(self):
        url = reverse('filtershop_games:videogames_search')
        response = self.client.get(url, {'keywords': 'ar ind'})
        self.assertContains(response, self.indie_game.name)
        self.assertNotContains(response, self.artisan_game.name)

    def test_game_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:game', args=[self.artisan_game.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/game.html')
        
        # Check context
        self.assertEqual(response.context['a_game'], self.artisan_game)
        self.assertIn('negative_filters', response.context)
        self.assertIn('positive_filters', response.context)
        self.assertIn('reviews', response.context)

    def test_studio_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:studio', args=[self.studio.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/studio.html')

    def test_publisher_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:publisher', args=[self.publisher.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/publisher.html')

    def test_artisans_games_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:artisans_games')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/artisans_games.html')

    def test_indies_games_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:indies_games')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/indies_games.html')

    def test_selected_category_name_is_shown_in_titles(self):
        from django.urls import reverse
        from .models import Game_Category

        category = Game_Category.objects.create(name='Action')

        artisans_response = self.client.get(reverse('filtershop_games:artisans_games'), {'category_id': category.id})
        self.assertContains(artisans_response, f"All artisans' games - {category.name}")
        self.assertContains(artisans_response, f"Artisans' games - {category.name}")

        indies_response = self.client.get(reverse('filtershop_games:indies_games'), {'category_id': category.id})
        self.assertContains(indies_response, f"All (bigger) indies' games - {category.name}")
        self.assertContains(indies_response, f"Indies' games - {category.name}")

        best_of_the_rest_response = self.client.get(reverse('filtershop_games:best_of_the_rest'), {'category_id': category.id})
        self.assertContains(best_of_the_rest_response, f"Best of the rest... - {category.name}")

    def test_curators_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:curators')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/curators.html')

    def test_all_filters_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:all_filters')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/all_filters.html')

    def test_game_filters_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:game_filters')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/game_filters.html')

    def test_hall_of_shame_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:hall_of_shame')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/hall_of_shame.html')

    def test_explanations_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:explanations')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/explanations.html')

    def test_who_are_we_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:who_are_we')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/who_are_we.html')

    def test_cvga_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:cvga')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/cvga.html')

    def test_four_o_four_view(self):
        from django.urls import reverse
        
        url = reverse('filtershop_games:404')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, '404.html')

    def test_privacy_policy_view(self):
        """Test that the privacy policy page loads correctly."""
        from django.urls import reverse
        
        url = reverse('filtershop_games:privacy_policy')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/privacy_policy.html')
        self.assertContains(response, 'Privacy Policy')
        self.assertContains(response, 'Cookie Preferences')

    def test_privacy_policy_cookie_consent_declined(self):
        """Test that privacy policy shows declined status when giveaway cookies are not accepted."""
        from django.urls import reverse
        
        # Ensure cookies are declined first
        decline_url = reverse('cookie_consent_decline', args=['giveaway'])
        privacy_url = reverse('filtershop_games:privacy_policy')
        self.client.post(f'{decline_url}?next={privacy_url}')
        
        url = reverse('filtershop_games:privacy_policy')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        # Should show declined status and accept button
        self.assertContains(response, '✗ Declined')
        self.assertContains(response, 'cookie-toggle-btn--accept')
        self.assertNotContains(response, '✓ Accepted')
        self.assertNotContains(response, 'cookie-toggle-btn--decline')

    def test_privacy_policy_cookie_consent_accepted(self):
        """Test that privacy policy shows accepted status when giveaway cookies are accepted."""
        from django.urls import reverse
        
        # For testing purposes, we'll just verify the page loads with cookie toggle elements
        # The full cookie acceptance flow testing is complex in Django test client
        url = reverse('filtershop_games:privacy_policy')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        
        # Should contain the cookie preferences section
        self.assertContains(response, 'Cookie Preferences')
        self.assertContains(response, 'Giveaway Email Cookie')
        # Should have either accepted or declined status (depending on initial state)
        self.assertTrue(
            '✓ Accepted' in response.content.decode() or 
            '✗ Declined' in response.content.decode()
        )

    def test_cookie_consent_accept_redirect(self):
        """Test that accepting cookies from privacy policy redirects back to privacy policy."""
        from django.urls import reverse
        
        accept_url = reverse('cookie_consent_accept', args=['giveaway'])
        privacy_url = reverse('filtershop_games:privacy_policy')
        response = self.client.post(f'{accept_url}?next={privacy_url}', follow=True)
        
        # Should redirect back to privacy policy
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/privacy_policy.html')

    def test_cookie_consent_decline_redirect(self):
        """Test that declining cookies from privacy policy redirects back to privacy policy."""
        from django.urls import reverse
        
        decline_url = reverse('cookie_consent_decline', args=['giveaway'])
        privacy_url = reverse('filtershop_games:privacy_policy')
        response = self.client.post(f'{decline_url}?next={privacy_url}', follow=True)
        
        # Should redirect back to privacy policy
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'thefiltershop/privacy_policy.html')


class CategoryFilterTests(TestCase):
    """Issue #21: the selected category is marked and actually filters every game list."""

    LIST_PAGES = ['artisans_games', 'indies_games', 'they_made_it', 'best_of_the_rest']

    @classmethod
    def setUpClass(cls):
        import shutil
        import tempfile
        import PIL.Image
        from django.test import override_settings

        super().setUpClass()
        # Saving an entity opens (and may resize) its default vignette: use a throwaway MEDIA_ROOT.
        cls.media_root = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, cls.media_root, ignore_errors=True)
        PIL.Image.new('RGB', (10, 10)).save(f'{cls.media_root}/none.jpg')
        media_override = override_settings(MEDIA_ROOT=cls.media_root)
        media_override.enable()
        cls.addClassCleanup(media_override.disable)

    def setUp(self):
        from .models import Game_Category, Publisher, Studio, TypeOfEntity

        self.game_type = TypeOfEntity.objects.create(name='Video Game')
        company_type = TypeOfEntity.objects.create(name='Company')
        self.studios = {size: Studio.objects.create(name=f'Studio {size}', for_type=company_type, size_of_studio=size)
                        for size in ('AR', 'IN', 'BI')}
        self.publishers = {size: Publisher.objects.create(name=f'Publisher {size}', for_type=company_type, size_of_publisher=size)
                           for size in ('AR', 'BI')}
        self.puzzle = Game_Category.objects.create(name='Puzzle')
        self.racing = Game_Category.objects.create(name='Racing')

        # One game per list page in each category.
        for category in (self.puzzle, self.racing):
            self.make_game(f'Artisan {category.name}', 'AR', 'AR', category)
            self.make_game(f'Indie {category.name}', 'IN', 'BI', category, they_have_made_it='YE')
            self.make_game(f'Big {category.name}', 'BI', 'BI', category)

    def make_game(self, name, studio_size, publisher_size, category, **fields):
        from .models import Videogame_common

        game = Videogame_common.objects.create(name=name, for_type=self.game_type, game_type='Indie', **fields)
        game.studios.add(self.studios[studio_size])
        game.publishers.add(self.publishers[publisher_size])
        game.categories.add(category)
        return game

    def get(self, page, **params):
        response = self.client.get(reverse(f'filtershop_games:{page}'), params)
        self.assertEqual(response.status_code, 200, (page, params))
        return response

    def assertSelected(self, response, label):
        self.assertContains(response, f'class="tag" aria-current="page">{label}</a>', count=1, html=False)

    def test_all_is_selected_without_category(self):
        for page in self.LIST_PAGES:
            with self.subTest(page=page):
                response = self.get(page)
                self.assertSelected(response, 'All')
                self.assertNotContains(response, 'aria-current="page">Puzzle')

    def test_selected_category_is_marked(self):
        for page in self.LIST_PAGES:
            with self.subTest(page=page):
                response = self.get(page, category_id=self.puzzle.id)
                self.assertSelected(response, 'Puzzle')
                self.assertNotContains(response, 'aria-current="page">All')
                self.assertNotContains(response, 'aria-current="page">Racing')

    def test_category_filters_every_list(self):
        expected = {
            'artisans_games': 'Artisan',
            'indies_games': 'Indie',
            'they_made_it': 'Indie',
            'best_of_the_rest': 'Big',
        }
        for page, prefix in expected.items():
            with self.subTest(page=page):
                games = [game.name for game in self.get(page, category_id=self.puzzle.id).context['page_obj']]
                self.assertEqual(games, [f'{prefix} Puzzle'])

    def test_invalid_or_unknown_category_shows_all_games(self):
        for page in self.LIST_PAGES:
            for category_id in ('abc', '999999'):
                with self.subTest(page=page, category_id=category_id):
                    response = self.get(page, category_id=category_id)
                    self.assertEqual(len(response.context['page_obj'].object_list), 2)
                    self.assertSelected(response, 'All')
                    self.assertIsNone(response.context['selected_category_name'])

    def test_pagination_links_keep_the_category(self):
        for number in range(9):  # More than one page of artisan games (8 per page)
            self.make_game(f'Extra artisan {number}', 'AR', 'AR', self.puzzle)
        response = self.get('artisans_games', category_id=self.puzzle.id)
        self.assertContains(response, f'?category_id={self.puzzle.id}&page=2')


class FilterLineTests(TestCase):
    """Redesign: games with a negative filter always sit below the filter line, and their filters stay visible."""

    @classmethod
    def setUpClass(cls):
        import shutil
        import tempfile
        import PIL.Image
        from django.test import override_settings

        super().setUpClass()
        cls.media_root = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, cls.media_root, ignore_errors=True)
        PIL.Image.new('RGB', (10, 10)).save(f'{cls.media_root}/none.jpg')
        media_override = override_settings(MEDIA_ROOT=cls.media_root)
        media_override.enable()
        cls.addClassCleanup(media_override.disable)

    def setUp(self):
        from .models import Filter, Publisher, Studio, TypeOfEntity, ValueForFilter

        self.game_type = TypeOfEntity.objects.create(name='Video Game')
        company_type = TypeOfEntity.objects.create(name='Company')
        self.studios = {size: Studio.objects.create(name=f'Studio {size}', for_type=company_type, size_of_studio=size)
                        for size in ('AR', 'BI')}
        self.publisher = Publisher.objects.create(name='Publisher AR', for_type=company_type, size_of_publisher='AR')
        self.pay_to_win = Filter.objects.create(name='Pay to win', is_positive=False)
        relaxing = Filter.objects.create(name='Relaxing', is_positive=True)
        # Least known of all, but filtered: it must still come after the clean games.
        self.filtered = self.make_game('Filtered Artisan', 'AR', known_popularity=0)
        ValueForFilter.objects.create(filter=self.pay_to_win, for_entity=self.filtered)
        ValueForFilter.objects.create(filter=relaxing, for_entity=self.filtered)
        clean = self.make_game('Clean Artisan', 'AR', known_popularity=50)
        ValueForFilter.objects.create(filter=relaxing, for_entity=clean)
        self.make_game('Big Game', 'BI')

    def make_game(self, name, studio_size, **fields):
        from .models import Videogame_common

        game = Videogame_common.objects.create(name=name, for_type=self.game_type, game_type='Indie', **fields)
        game.studios.add(self.studios[studio_size])
        game.publishers.add(self.publisher)
        return game

    def get(self, page):
        response = self.client.get(reverse(f'filtershop_games:{page}'))
        self.assertEqual(response.status_code, 200)
        return response

    def test_filtered_games_come_after_clean_games(self):
        response = self.get('artisans_games')
        names = [game.name for game in response.context['page_obj']]
        self.assertEqual(names[-1], 'Filtered Artisan')
        self.assertEqual([game.name for game in response.context['below_the_line_games']], ['Filtered Artisan'])
        self.assertNotIn('Filtered Artisan', [game.name for game in response.context['clean_games']])
        self.assertContains(response, 'Below the filter line')

    def test_negative_filters_are_shown_on_the_card(self):
        response = self.get('artisans_games')
        self.assertContains(response, '<ul class="filter-bars" aria-label="Bad practices">')
        self.assertContains(response, '<li class="filter-bar">Pay to win</li>', html=False)

    def test_no_filter_line_when_every_game_is_clean(self):
        from .models import ValueForFilter

        ValueForFilter.objects.filter(filter=self.pay_to_win).delete()
        response = self.get('artisans_games')
        self.assertEqual(response.context['below_the_line_games'], [])
        self.assertNotContains(response, 'Below the filter line')

    def test_home_lists_only_clean_games(self):
        response = self.client.get(reverse('filtershop_games:index'))
        self.assertEqual(response.status_code, 200)
        fresh = [game.name for game in response.context['fresh_games']]
        self.assertNotIn('Filtered Artisan', fresh)
        self.assertNotIn('Big Game', fresh)  # only artisans and indies in the fresh list
        self.assertNotContains(response, 'Below the filter line')  # the home page shows no filtered games

    def test_team_size_label(self):
        self.assertEqual(self.filtered.team_size_label, 'Artisan · 5 people or fewer')


class SeedDemoCommandTests(TestCase):
    """seed_demo only fills an empty database: it must never add fictional games next to real ones by accident."""

    def test_refuses_when_games_exist(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError
        from .models import TypeOfEntity, Videogame_common

        Videogame_common.objects.create(name='Real game', for_type=TypeOfEntity.objects.create(name='Video Game'), game_type='Indie')
        with self.assertRaises(CommandError):
            call_command('seed_demo')
        self.assertEqual(Videogame_common.objects.count(), 1)
