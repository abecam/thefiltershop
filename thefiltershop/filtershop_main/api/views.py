"""Read-only REST API for The Filter Shop.

The listings follow the same rules as the website views (see
filtershop_main/views/list_games.py): the less popular games come first,
artisan games need both an artisan studio and an artisan publisher, and
"unfiltered" means without any negative filter.
"""
import random

from django.db.models import Prefetch
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from filtershop_main.models import (
    Filter, Platform, Game_Category,
    Studio, Publisher, Videogame_common,
    Review, Profile, Sponsor, Recommended_Games_By_Sponsor,
    Online_Shop, Physical_shop,
)
from filtershop_main.api.serializers import (
    FilterSerializer, FilterDetailSerializer,
    PlatformSerializer, GameCategorySerializer,
    StudioListSerializer, StudioDetailSerializer,
    PublisherListSerializer, PublisherDetailSerializer,
    VideogameListSerializer, VideogameDetailSerializer,
    ReviewSerializer,
    CuratorSerializer, SponsorSerializer,
    SponsorRecommendationSerializer,
    OnlineShopSerializer, PhysicalShopSerializer,
)

SEARCH_MIN_LENGTH = 3
SEARCH_MAX_RESULTS = 50

# Related objects needed by VideogameListSerializer, to avoid one query per game.
GAME_LIST_PREFETCH = ('studios', 'publishers', 'platforms', 'categories')


def _int_query_param(request, name):
    """Return an integer query parameter, None if absent, 400 if not an integer."""
    value = request.query_params.get(name)
    if value in (None, ''):
        return None
    try:
        return int(value)
    except ValueError:
        raise ValidationError({name: 'Must be an integer.'})


def _size_query_param(request, name):
    """Return a studio/publisher size code (AR, IN, ME, BI, HU), None if absent, 400 if unknown."""
    value = request.query_params.get(name)
    if value in (None, ''):
        return None
    value = value.upper()
    if value not in Studio.SizeInPersons.values:
        raise ValidationError({name: f'Must be one of {", ".join(Studio.SizeInPersons.values)}.'})
    return value


def _games_for_size(size):
    """Games for a studio size, with the same rules as the website lists."""
    queryset = Videogame_common.objects.filter(studios__size_of_studio=size)
    if size == Studio.SizeInPersons.ARTISAN:
        queryset = queryset.filter(publishers__size_of_publisher=Publisher.SizeInPersons.ARTISAN)
    return queryset.distinct()


def _without_negative_filter(queryset):
    return queryset.exclude(valueforfilter__filter__is_positive=False)


class FilterViewSet(viewsets.ReadOnlyModelViewSet):
    """Filters (positive and negative quality attributes)."""
    queryset = Filter.objects.order_by('name', 'id')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return FilterDetailSerializer
        return FilterSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == 'retrieve':
            queryset = queryset.prefetch_related('from_filter__to_filter', 'from_filter__with_type')
        return queryset

    def _paginated(self, queryset):
        page = self.paginate_queryset(queryset)
        return self.get_paginated_response(FilterSerializer(page, many=True).data)

    @action(detail=False, url_path='positive')
    def positive(self, request):
        return self._paginated(self.get_queryset().filter(is_positive=True))

    @action(detail=False, url_path='negative')
    def negative(self, request):
        return self._paginated(self.get_queryset().filter(is_positive=False))


class PlatformViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Platform.objects.order_by('name', 'id')
    serializer_class = PlatformSerializer


class GameCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Game_Category.objects.order_by('name', 'id')
    serializer_class = GameCategorySerializer


class StudioViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Studios, the least known first.

    Query params:
    - size: AR, IN, ME, BI, HU
    """
    queryset = Studio.objects.order_by('known_popularity', 'id')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return StudioDetailSerializer
        return StudioListSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        size = _size_query_param(self.request, 'size')
        if size:
            queryset = queryset.filter(size_of_studio=size)
        if self.action == 'retrieve':
            queryset = queryset.prefetch_related('tags', 'valueforfilter_set__filter')
        return queryset


class PublisherViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Publishers, the least known first.

    Query params:
    - size: AR, IN, ME, BI, HU
    """
    queryset = Publisher.objects.order_by('known_popularity', 'id')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return PublisherDetailSerializer
        return PublisherListSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        size = _size_query_param(self.request, 'size')
        if size:
            queryset = queryset.filter(size_of_publisher=size)
        if self.action == 'retrieve':
            queryset = queryset.prefetch_related('tags', 'valueforfilter_set__filter')
        return queryset


class VideogameViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Video games, the least known first.

    Query params (also accepted by the list actions below):
    - studio_size: AR, IN, ME, BI, HU (list only)
    - category: category id
    - platform: platform id
    """
    queryset = Videogame_common.objects.all()

    def get_serializer_class(self):
        if self.action in ('retrieve', 'random_artisan', 'random_indie'):
            return VideogameDetailSerializer
        return VideogameListSerializer

    def _with_common_filters(self, queryset):
        category = _int_query_param(self.request, 'category')
        if category is not None:
            queryset = queryset.filter(categories__id=category)

        platform = _int_query_param(self.request, 'platform')
        if platform is not None:
            queryset = queryset.filter(platforms__id=platform)

        return queryset.distinct()

    def _for_serializer(self, queryset):
        """Order and prefetch what the serializer of the current action needs."""
        queryset = queryset.order_by('known_popularity', 'id').prefetch_related(*GAME_LIST_PREFETCH)
        if self.get_serializer_class() is VideogameDetailSerializer:
            queryset = queryset.prefetch_related(
                'tags',
                'valueforfilter_set__filter',
                'videogame_rating_set__for_platform',
                'videogame_rating_set__filtersforavideogamerating_set__filter',
                'image_set',
                'links_to_shops_set__shop',
            )
        return queryset

    def _paginated(self, queryset):
        page = self.paginate_queryset(self._for_serializer(self._with_common_filters(queryset)))
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    def _random(self, queryset):
        # Pick by offset: ORDER BY RANDOM() cannot be combined with DISTINCT on PostgreSQL.
        game_ids = _without_negative_filter(self._with_common_filters(queryset)).order_by('id').values_list('id', flat=True)
        count = game_ids.count()
        if count == 0:
            return Response({'detail': 'No matching game found.'}, status=status.HTTP_404_NOT_FOUND)
        game_id = game_ids[random.randrange(count)]
        game = self._for_serializer(Videogame_common.objects.filter(id=game_id)).get()
        return Response(self.get_serializer(game).data)

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == 'list':
            studio_size = _size_query_param(self.request, 'studio_size')
            if studio_size:
                queryset = _games_for_size(studio_size)
            queryset = self._with_common_filters(queryset)
        return self._for_serializer(queryset)

    @action(detail=False, url_path='artisans')
    def artisans(self, request):
        """Games from artisan studios published by artisan publishers (5 persons or less)."""
        return self._paginated(_games_for_size(Studio.SizeInPersons.ARTISAN))

    @action(detail=False, url_path='indies')
    def indies(self, request):
        """Games from indie studios."""
        return self._paginated(_games_for_size(Studio.SizeInPersons.INDIE))

    @action(detail=False, url_path='made-it')
    def made_it(self, request):
        """Artisan and indie games that achieved commercial success."""
        queryset = Videogame_common.objects.filter(
            studios__size_of_studio__in=[Studio.SizeInPersons.ARTISAN, Studio.SizeInPersons.INDIE],
        ).exclude(they_have_made_it=Videogame_common.TheyHaveMadeIt.NO)
        return self._paginated(queryset)

    @action(detail=False, url_path='best-of-rest')
    def best_of_rest(self, request):
        """Games from medium to huge studios, as on the website's "Best of the rest" page."""
        queryset = Videogame_common.objects.filter(studios__size_of_studio__in=[
            Studio.SizeInPersons.MEDIUM, Studio.SizeInPersons.BIG, Studio.SizeInPersons.HUGE,
        ])
        return self._paginated(queryset)

    @action(detail=False, url_path='random-artisan')
    def random_artisan(self, request):
        """A random artisan game without any negative filter."""
        return self._random(_games_for_size(Studio.SizeInPersons.ARTISAN))

    @action(detail=False, url_path='random-indie')
    def random_indie(self, request):
        """A random indie game without any negative filter."""
        return self._random(_games_for_size(Studio.SizeInPersons.INDIE))

    @action(detail=True, url_path='reviews')
    def reviews(self, request, pk=None):
        """Reviews for a specific game (404 if the game does not exist)."""
        game = self.get_object()
        reviews = Review.objects.filter(game=game).select_related('profile', 'game').order_by('-date_creation', 'id')
        page = self.paginate_queryset(reviews)
        return self.get_paginated_response(ReviewSerializer(page, many=True).data)


class HallOfShameViewSet(viewsets.GenericViewSet):
    """Entities in the Hall of Shame, as on the website's Hall of Shame page."""

    def list(self, request):
        context = {'request': request}
        games = Videogame_common.objects.filter(in_hall_of_shame=True).prefetch_related(*GAME_LIST_PREFETCH)
        return Response({
            'games': VideogameListSerializer(games, many=True, context=context).data,
            'studios': StudioListSerializer(Studio.objects.filter(in_hall_of_shame=True), many=True, context=context).data,
            'publishers': PublisherListSerializer(Publisher.objects.filter(in_hall_of_shame=True), many=True, context=context).data,
            'sponsors': SponsorSerializer(Sponsor.objects.filter(in_hall_of_shame=True), many=True, context=context).data,
            'online_shops': OnlineShopSerializer(Online_Shop.objects.filter(in_hall_of_shame=True), many=True, context=context).data,
            'physical_shops': PhysicalShopSerializer(Physical_shop.objects.filter(in_hall_of_shame=True), many=True, context=context).data,
        })


class CuratorViewSet(viewsets.ReadOnlyModelViewSet):
    """Curators (members of the Curator group), the most active first, as on the website."""
    queryset = Profile.objects.filter(user__groups__name='Curator').order_by('-number_of_contrib', 'id').prefetch_related(
        Prefetch('recommended_games', queryset=Videogame_common.objects.prefetch_related(*GAME_LIST_PREFETCH)),
    )
    serializer_class = CuratorSerializer


class SponsorViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Sponsor.objects.order_by('name', 'id')
    serializer_class = SponsorSerializer


class SponsorRecommendationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Recommended_Games_By_Sponsor.objects.select_related('sponsor', 'game').prefetch_related(
        *(f'game__{name}' for name in GAME_LIST_PREFETCH)
    ).order_by('id')
    serializer_class = SponsorRecommendationSerializer


@api_view(['GET'])
def search(request):
    """
    Search by name across games, studios, publishers and filters.

    Query params:
    - q: at least 3 characters. Each category returns at most 50 results, the least known first.
    """
    q = request.query_params.get('q', '').strip()
    if len(q) < SEARCH_MIN_LENGTH:
        return Response(
            {'detail': f'Search query must be at least {SEARCH_MIN_LENGTH} characters.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    context = {'request': request}
    games = Videogame_common.objects.filter(name__icontains=q).order_by('known_popularity', 'id').prefetch_related(*GAME_LIST_PREFETCH)
    studios = Studio.objects.filter(name__icontains=q).order_by('known_popularity', 'id')
    publishers = Publisher.objects.filter(name__icontains=q).order_by('known_popularity', 'id')
    filters = Filter.objects.filter(name__icontains=q).order_by('name', 'id')

    return Response({
        'games': VideogameListSerializer(games[:SEARCH_MAX_RESULTS], many=True, context=context).data,
        'studios': StudioListSerializer(studios[:SEARCH_MAX_RESULTS], many=True, context=context).data,
        'publishers': PublisherListSerializer(publishers[:SEARCH_MAX_RESULTS], many=True, context=context).data,
        'filters': FilterSerializer(filters[:SEARCH_MAX_RESULTS], many=True).data,
    })
