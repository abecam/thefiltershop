import random
from django.shortcuts import render
from django.db.models import Q
from django.db.models import Count, Case, When, IntegerField
from django.core.paginator import Paginator

from .view_a_game import game

from ..models import Videogame_common, Game_Category, Studio, Publisher
from .main import CARD_PREFETCH

def with_filter_line_order(queryset):
    """Clean games first, least known first. Games with a negative filter always come after them (below the filter line)."""
    return (queryset
            .annotate(number_of_bad=Count("valueforfilter", filter=Q(valueforfilter__filter__is_positive=False), distinct=True))
            .annotate(below_the_line=Case(When(number_of_bad=0, then=0), default=1, output_field=IntegerField()))
            .order_by("below_the_line", "known_popularity", "name")
            .prefetch_related(*CARD_PREFETCH))

def split_by_filter_line(page_obj):
    """The games of one page, split in two lists: above and below the filter line."""
    games = list(page_obj)
    return {"clean_games": [game for game in games if not game.number_of_bad],
            "below_the_line_games": [game for game in games if game.number_of_bad]}

def get_selected_category(request):
    """Return the category chosen with ?category_id=, or None if it is missing, not a number or unknown."""
    category_id = request.GET.get('category_id')
    if not category_id:
        return None
    try:
        return Game_Category.objects.get(pk=int(category_id))
    except (ValueError, Game_Category.DoesNotExist):
        return None

def category_context(selected_category):
    """Template variables used by the category filter, the page titles and the pagination links."""
    return {
        "categories": Game_Category.objects.all(),
        "selected_category": selected_category.id if selected_category else None,
        "selected_category_name": selected_category.name if selected_category else None,
    }

def get_artisans_games(request):
    selected_category = get_selected_category(request)
    page_number = request.GET.get("page")

    # Get all artisan games
    list_of_games_artisan = get_all_games_for_size(Studio.SizeInPersons.ARTISAN)

    # Apply category filtering if a category is selected
    if selected_category:
        list_of_games_artisan = list_of_games_artisan.filter(categories=selected_category)

    paginator = Paginator(with_filter_line_order(list_of_games_artisan), 8)  

    page_obj = paginator.get_page(page_number)

    context = {"page_obj": page_obj, **split_by_filter_line(page_obj), **category_context(selected_category)}

    return render(request, "thefiltershop/artisans_games.html", context)


def get_indies_games(request):
    selected_category = get_selected_category(request)
    
    list_of_games_indies = get_all_games_for_size(Studio.SizeInPersons.INDIE)

    # Apply category filtering if a category is selected
    if selected_category:
        list_of_games_indies = list_of_games_indies.filter(categories=selected_category)
        
    paginator = Paginator(with_filter_line_order(list_of_games_indies), 8)

    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {"page_obj": page_obj, **split_by_filter_line(page_obj), **category_context(selected_category)}

    return render(request, "thefiltershop/indies_games.html", context)

def get_artisans_and_indies_games_that_made_it(request):
    selected_category = get_selected_category(request)
    
    list_of_games_that_made_it = get_all_games_that_made_it()
    
    # Apply category filtering if a category is selected
    if selected_category:
        list_of_games_that_made_it = list_of_games_that_made_it.filter(categories=selected_category)

    paginator = Paginator(with_filter_line_order(list_of_games_that_made_it), 25)  # Show 25 contacts per page.

    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {"page_obj": page_obj, **split_by_filter_line(page_obj), **category_context(selected_category)}
    
    return render(request, "thefiltershop/they_made_it.html", context)

def get_best_of_the_rest(request):
    selected_category = get_selected_category(request)
    
    list_of_best_of_the_rest = get_all_games_for_size(Studio.SizeInPersons.MEDIUM) | get_all_games_for_size(Studio.SizeInPersons.BIG) | get_all_games_for_size(Studio.SizeInPersons.HUGE)

    # Apply category filtering if a category is selected
    if selected_category:
        list_of_best_of_the_rest = list_of_best_of_the_rest.filter(categories=selected_category)
        
    paginator = Paginator(with_filter_line_order(list_of_best_of_the_rest), 25)  # Show 25 contacts per page.

    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {"page_obj": page_obj, **split_by_filter_line(page_obj), **category_context(selected_category)}

    return render(request, "thefiltershop/best_of_the_rest.html", context)

def get_all_games_for_size(max_size_of_studio) :
    if not isinstance(max_size_of_studio, Studio.SizeInPersons):
        raise TypeError('max_size_of_studio_or_publisher must be a Studio_and_Publisher_Size')
    
    if max_size_of_studio != Studio.SizeInPersons.ARTISAN :
        # No filter on publisher size for non-artisan
        all_for_size = Videogame_common.objects.filter(studios__size_of_studio = max_size_of_studio).order_by("known_popularity").distinct()
    else :
        all_for_size = Videogame_common.objects.filter(studios__size_of_studio = Studio.SizeInPersons.ARTISAN, publishers__size_of_publisher = Publisher.SizeInPersons.ARTISAN).order_by("known_popularity").distinct()
    
    return all_for_size

def get_all_games_that_made_it() :
    # Here we don't care about the Publisher size
    all_for_size = Videogame_common.objects.filter(Q(studios__size_of_studio =  Studio.SizeInPersons.ARTISAN) | Q(studios__size_of_studio =  Studio.SizeInPersons.INDIE), ~Q(they_have_made_it = Videogame_common.TheyHaveMadeIt.NO))
    
    return all_for_size

def get_a_random_unfiltered_artisan_game(request) :
    found_game = get_a_random_game_for_size(Studio.SizeInPersons.ARTISAN)
    if found_game is None :
        return render(request, "thefiltershop/artisans_games.html", {"error_message": "No unfiltered artisans game found."})
    return game(request, found_game.id)

def get_a_random_unfiltered_indie_game(request) :
    found_game = get_a_random_game_for_size(Studio.SizeInPersons.INDIE)
    if found_game is None :
        return render(request, "thefiltershop/indies_games.html", {"error_message": "No unfiltered indie game found."})
    return game(request, found_game.id)

def get_a_random_game_for_size(max_size_of_studio) :
    ''' Find the max ID, get a limited number of entries (after filtering) at a random position from there '''
    if not isinstance(max_size_of_studio, Studio.SizeInPersons):
        raise TypeError('max_size_of_studio_or_publisher must be a Studio_and_Publisher_Size')
    
    if max_size_of_studio != Studio.SizeInPersons.ARTISAN :
        unfiltered_games = Videogame_common.objects.annotate(number_of_filters=Count('valueforfilter', filter=Q(valueforfilter__filter__is_positive=False))).filter( studios__size_of_studio = max_size_of_studio, number_of_filters = 0)
    else :
        unfiltered_games = Videogame_common.objects.annotate(number_of_filters=Count('valueforfilter', filter=Q(valueforfilter__filter__is_positive=False))).filter(studios__size_of_studio = Studio.SizeInPersons.ARTISAN, publishers__size_of_publisher = Publisher.SizeInPersons.ARTISAN, number_of_filters = 0)
        
    if len(unfiltered_games) >= 1 :
        max_games = unfiltered_games.count()
        
        print(str(unfiltered_games.query))
        
        random_pos = random.randint(0,max_games-1)
        
        print(f'Fetching at {random_pos} on {max_games}')
        
        game_to_show = unfiltered_games[random_pos]
    else :
        return None
            
    return game_to_show