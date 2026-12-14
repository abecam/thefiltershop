"""Load fictional demo content so the public pages can be reviewed locally.

Every game, studio, curator and review created here is invented. Never run this on a
production database: the command refuses to run when games already exist, unless --force.
"""
import colorsys
import random
from datetime import datetime, timezone
from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group as AuthGroup
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from PIL import Image as PImage, ImageDraw, ImageFont

from filtershop_main.models import (
    Filter, Game_Category, Image, Links_to_shops, Online_Shop, Platform, Profile, Publisher,
    Recommended_Games_By_Sponsor, Review, Sponsor, Studio, TypeOfEntity, TypeOfRelationBetweenFilter,
    RelatedFilters, ValueForFilter, Videogame_common, Videogame_rating,
)

NEGATIVE_FILTERS = [
    ('Pay to win', 'Spending money gives a gameplay advantage over other players.'),
    ('Loot boxes', 'Random paid rewards, similar to gambling.'),
    ('Energy system', 'You must wait or pay to keep playing.'),
    ('Forced ads', 'Unskippable ads interrupt the game.'),
    ('Fake ads', 'The ads show a game that is not this one.'),
    ('Battle pass FOMO', 'Time-limited rewards push you to play every day or pay.'),
    ('Always online DRM', 'Needs a permanent connection even for solo play.'),
]
POSITIVE_FILTERS = [
    ('Relaxing', 'Calm, no time pressure.'),
    ('Educative', 'You learn something real.'),
    ('Fully offline', 'Plays without any connection.'),
    ('Fair demo', 'A real demo of the full game.'),
]
# name, studio, publisher, categories, description, made it, popularity, positive filters, negative filters
GAMES = [
    ('Paper Tide', 'Two Owls', 'Self-published', ['Puzzle', 'Cozy'], 'A calm folding puzzle about a paper boat crossing a flooded town.', 'NO', 3, ['Relaxing', 'Fully offline'], []),
    ('Lantern Below', 'Lone Lantern', 'Self-published', ['Narrative'], 'A short narrative game about a lighthouse keeper and the voices under the sea.', 'NO', 2, ['Fully offline'], []),
    ('Crumbquest', 'Pixel Crumb', 'Self-published', ['Platformer'], 'A tiny platformer where you play a crumb escaping a giant breakfast table.', 'NO', 1, ['Fair demo'], []),
    ('Owl Post', 'Two Owls', 'Self-published', ['Puzzle'], 'Route letters across a forest of grumpy owls.', 'NO', 1, ['Relaxing'], []),
    ('Signal Garden', 'Lone Lantern', 'Self-published', ['Cozy', 'Strategy'], 'Grow a radio garden and listen to what it picks up.', 'NO', 0, ['Relaxing', 'Educative'], []),
    ('Gearheart', 'Moss & Gear', 'Little Lamp', ['Strategy'], 'A clockwork city builder with no timers and no shop.', 'NO', 4, ['Fair demo'], []),
    ('Brightfold Rally', 'Brightfold', 'Little Lamp', ['Racing'], 'Arcade rally on folded paper landscapes, split-screen for four.', 'NO', 6, [], ['Always online DRM']),
    ('Moss Knight', 'Moss & Gear', 'Self-published', ['Roguelike', 'Platformer'], 'A roguelike about a very slow knight covered in moss.', 'YE', 30, ['Fully offline'], []),
    ('Hollow Hours', 'Hollow Peak', 'Northwind', ['Narrative', 'Puzzle'], 'A time-loop mystery in a mountain hotel.', 'NO', 45, [], []),
    ('Titan Wars Online', 'Titan Forge', 'Northwind', ['Strategy'], 'Massive online war game. Build, raid, and buy speed-ups.', 'NO', 80, [], ['Pay to win', 'Energy system', 'Battle pass FOMO']),
    ('Candy Kingdom Saga', 'MegaPlay', 'MegaPlay Publishing', ['Puzzle'], 'Match-three with lives, boosters and a daily pass.', 'NO', 95, [], ['Loot boxes', 'Energy system', 'Forced ads', 'Fake ads', 'Battle pass FOMO']),
    ('Turbo Legends', 'MegaPlay', 'MegaPlay Publishing', ['Racing'], 'Racing where the fastest cars come from loot crates.', 'NO', 90, [], ['Pay to win', 'Loot boxes', 'Forced ads']),
]
CURATORS = [
    ('mira', 'Mira Okafor', 'Plays tiny puzzle games on the train. Writes about calm design.'),
    ('jonas', 'Jonas Lindqvist', 'Roguelike fan. Former QA tester. Hates energy timers.'),
    ('sato', 'Aiko Sato', 'Narrative games and anything with a lighthouse.'),
]
REVIEWS = {
    'Paper Tide': 'Folded my evening into a paper boat. No timers, no shop, just calm.',
    'Signal Garden': 'Strange and gentle. I left it running just to hear what the garden picks up.',
    'Crumbquest': 'Short, sharp and funny. The breakfast table boss fight is a joy.',
    'Lantern Below': 'An hour long and I still think about the ending.',
    'Gearheart': 'A city builder that never asks you to come back tomorrow. Refreshing.',
    'Owl Post': 'Clever routing puzzles with very grumpy owls.',
}


def picture(text, size=(300, 300), hue=None):
    """A flat placeholder image with the given text, so no real artwork is used."""
    hue = random.random() if hue is None else hue
    img = PImage.new('RGB', size)
    draw = ImageDraw.Draw(img)
    for y in range(size[1]):
        r, g, b = colorsys.hsv_to_rgb(hue, 0.45, 0.45 + 0.4 * y / size[1])
        draw.line([(0, y), (size[0], y)], fill=(int(r * 255), int(g * 255), int(b * 255)))
    try:
        font = ImageFont.load_default(size=max(12, size[0] // 12))
    except TypeError:
        font = ImageFont.load_default()
    draw.text((size[0] // 12, size[1] // 2 - size[0] // 16), text, fill='white', font=font)
    buf = BytesIO()
    img.save(buf, 'JPEG', quality=80)
    return ContentFile(buf.getvalue(), name='demo_' + text.lower().replace(' ', '_')[:30] + '.jpg')


class Command(BaseCommand):
    help = 'Load fictional demo games, studios, filters and curators for local review. Refuses to run on a database that already has games.'

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Run even if games already exist (adds demo data next to them).')

    @transaction.atomic
    def handle(self, *args, **options):
        if Videogame_common.objects.exists() and not options['force']:
            raise CommandError('Games already exist. seed_demo is only for an empty local database (use --force to add demo data anyway).')
        random.seed(7)

        game_type, _ = TypeOfEntity.objects.get_or_create(name='Video Game', defaults={'description': 'Games on any platform'})
        company_type, _ = TypeOfEntity.objects.get_or_create(name='Company')
        shop_type, _ = TypeOfEntity.objects.get_or_create(name='Shop')

        categories = {n: Game_Category.objects.get_or_create(name=n)[0] for n in ['Puzzle', 'Platformer', 'Strategy', 'Narrative', 'Racing', 'Roguelike', 'Cozy']}
        platforms = {n: Platform.objects.get_or_create(name=n)[0] for n in ['PC (Steam)', 'Nintendo Switch', 'Android', 'iOS']}

        filters = {}
        for name, desc in NEGATIVE_FILTERS:
            filters[name] = Filter.objects.create(
                name=name, description=desc, is_positive=False,
                long_description=desc + ' The fun is built around making you pay or come back, not around playing.',
                what_to_change='Remove the mechanic, or make it purely cosmetic and optional.')
            game_type.filters.add(filters[name])
        for name, desc in POSITIVE_FILTERS:
            filters[name] = Filter.objects.create(name=name, description=desc, is_positive=True, long_description=desc)
            game_type.filters.add(filters[name])
        leads_to = TypeOfRelationBetweenFilter.objects.create(name='Leads to', reverse_name='Caused by')
        RelatedFilters.objects.create(from_filter=filters['Energy system'], to_filter=filters['Pay to win'], with_type=leads_to)

        def studio(name, size, **kw):
            return Studio.objects.create(name=name, for_type=company_type, size_of_studio=size, vignette=picture(name),
                                         description=f'{name} is a fictional studio made up for this demo.', url='https://example.com', **kw)

        def publisher(name, size, **kw):
            return Publisher.objects.create(name=name, for_type=company_type, size_of_publisher=size, vignette=picture(name),
                                            description=f'{name} is a fictional publisher made up for this demo.', url='https://example.com', **kw)

        studios = {
            'Two Owls': studio('Two Owls', 'AR'), 'Pixel Crumb': studio('Pixel Crumb', 'AR'), 'Lone Lantern': studio('Lone Lantern', 'AR'),
            'Brightfold': studio('Brightfold', 'IN'), 'Moss & Gear': studio('Moss & Gear', 'IN'), 'Hollow Peak': studio('Hollow Peak', 'ME'),
            'Titan Forge': studio('Titan Forge', 'BI', crapometer=60, hidden_full_cost=70),
            'MegaPlay': studio('MegaPlay', 'HU', crapometer=90, hidden_full_cost=95, in_hall_of_shame=True,
                               descriptionOfShame='Every game is built around loot boxes and energy timers.'),
        }
        publishers = {
            'Self-published': publisher('Self-published', 'AR'), 'Little Lamp': publisher('Little Lamp', 'IN'),
            'Northwind': publisher('Northwind', 'BI'),
            'MegaPlay Publishing': publisher('MegaPlay Publishing', 'HU', crapometer=85, hidden_full_cost=90, in_hall_of_shame=True,
                                             descriptionOfShame='Buys small studios and adds pay-to-win to their games.'),
        }
        steam = Online_Shop.objects.create(name='Steam', for_type=shop_type, shop_type='Digital store', ethical_rating=60, vignette=picture('Steam'))
        itch = Online_Shop.objects.create(name='itch.io', for_type=shop_type, shop_type='Digital store', ethical_rating=90, vignette=picture('itch io'))

        games = {}
        for i, (name, st, pb, cats, desc, made, popularity, positives, negatives) in enumerate(GAMES):
            small = studios[st].size_of_studio in ('AR', 'IN')
            bad = len(negatives) >= 3
            game = Videogame_common.objects.create(
                name=name, for_type=game_type, game_type='Indie' if small else 'Commercial', description=desc,
                headline=desc.split('.')[0], vignette=picture(name), url='https://example.com', they_have_made_it=made,
                known_popularity=popularity, general_rating=random.randint(55, 92),
                crapometer=random.randint(70, 95) if bad else (25 if negatives else random.randint(0, 10)),
                hidden_full_cost=random.randint(60, 100) if bad else (10 if negatives else random.choice([0, 0, 5])),
                link_sold_from_dev='https://example.com/buy' if small else None,
                special_bonuses='Includes the soundtrack and an art book.' if i % 4 == 0 else None,
                in_hall_of_shame=name == 'Candy Kingdom Saga',
                descriptionOfShame='Lives, boosters and a pass designed to make you pay to finish levels.' if name == 'Candy Kingdom Saga' else None)
            game.studios.add(studios[st])
            game.publishers.add(publishers[pb])
            for c in cats:
                game.categories.add(categories[c])
            game.platforms.add(platforms['PC (Steam)'])
            if i % 2:
                game.platforms.add(platforms['Nintendo Switch'])
            if bad:
                game.platforms.add(platforms['Android'], platforms['iOS'])
            Image.objects.create(title='title', photo=picture(name, (920, 430)), Entity=game)
            for n in range(3):
                Image.objects.create(title=f'screenshot {n + 1}', photo=picture(f'{name} {n + 1}', (640, 360)), Entity=game)
            Links_to_shops.objects.create(link='https://example.com/steam', identity=name, shop=steam, for_Entity=game)
            if small:
                Links_to_shops.objects.create(link='https://example.com/itch', identity=name, shop=itch, for_Entity=game)
            for f in positives + negatives:
                ValueForFilter.objects.create(filter=filters[f], for_entity=game, value=random.randint(60, 100))
            for p in list(game.platforms.all())[:2]:
                Videogame_rating.objects.create(
                    Videogame_common=game, for_platform=p, name=f'{name} on {p.name}', gameplay_rating=random.randint(50, 95),
                    money_rating=random.randint(10, 95), f2play=bad, f2pay=bad, crapometer=game.crapometer,
                    would_be_good_if='Would be good if the shop was removed.' if bad else '', could_be_good_if='')
            games[name] = game

        # Two clean spotlight games, already chosen, so the home page is stable on first load.
        now = datetime.now(timezone.utc)
        for name in ('Paper Tide', 'Gearheart'):
            games[name].in_the_spotlight = True
            games[name].in_the_spotlight_since = now
            games[name].spotlight_count = 1
            games[name].save(update_fields=['in_the_spotlight', 'in_the_spotlight_since', 'spotlight_count'])

        User = get_user_model()
        curator_group, _ = AuthGroup.objects.get_or_create(name='Curator')
        profiles = []
        for username, full_name, bio in CURATORS:
            user, _ = User.objects.get_or_create(username=f'demo_{username}')
            user.groups.add(curator_group)
            profiles.append(Profile.objects.create(user=user, name=full_name, full_name=full_name, biography=bio,
                                                   contribution_level='CUR', number_of_contrib=random.randint(5, 60),
                                                   avatar=picture(full_name, (200, 200))))
        for i, (game_name, text) in enumerate(REVIEWS.items()):
            Review.objects.create(name=f'{profiles[i % 3].full_name} on {game_name}', profile=profiles[i % 3],
                                  game=games[game_name], note=random.randint(4, 5), review_txt=text)
            profiles[i % 3].recommended_games.add(games[game_name])

        sponsor = Sponsor.objects.create(name='Cosy Corner Bookshop', description='A fictional small bookshop that also sells indie games.',
                                         url='https://example.com', sponsor_logo=picture('Cosy Corner', (200, 200)))
        for name in ('Paper Tide', 'Lantern Below'):
            Recommended_Games_By_Sponsor.objects.create(sponsor=sponsor, game=games[name], review_txt=f'We love {name} at the shop.', note=5)

        self.stdout.write(self.style.SUCCESS(
            f'Demo data loaded: {len(games)} games, {len(filters)} filters, {Review.objects.count()} reviews. All of it is fictional.'))
