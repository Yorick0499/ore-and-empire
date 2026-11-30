from collections import Counter
from datetime import timedelta
from io import StringIO
from unittest.mock import patch
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from .models import PlayerProfile,StoryQuest,CampGuild,World,ItemBluePrint,OwnedItem,AdventureTemplate,WorldEvent
from .worlds import current_world
from .realms import world_scope
from .character_selection import create_character
from . import game_logic as game

class TwoRealmTests(TestCase):
    def setUp(self):
        from .world_management import seed_clean_world
        seed_clean_world();self.colony=current_world();self.colony.configured=True;self.colony.bot_count=0;self.colony.save()
        call_command('open_khorinis',bots=3,stdout=StringIO())
        self.island=World.objects.get(universe='GOTHIC_II',is_open=True)
        self.user=User.objects.create_user('dwa-swiaty');self.original=self.user.playerprofile
        self.p=create_character(self.user,'Portowy przybysz',self.island.pk)
    def test_both_worlds_have_separate_characters_context_and_safe_old_forms(self):
        self.client.force_login(self.user);self.assertContains(self.client.get('/postacie/'),'Latarnia')
        self.client.post('/postacie/',{'profile':self.p.pk})
        page=self.client.get('/');self.assertEqual(page.context['profile'].pk,self.p.pk)
        self.assertEqual(page.context['server_world'].pk,self.island.pk)
        self.assertContains(page,'Port Khorinis');self.assertNotContains(page,'Zamek Starego Obozu')
        self.assertContains(self.client.get('/zycie-kolonii/'), '<h1>Khorinis nie śpi</h1>', html=True)
        quarry = self.client.get('/kopalnia/')
        self.assertContains(quarry, 'Przy trakcie Khorinis')
        self.assertNotContains(quarry, 'pod kopułą')
        self.assertContains(self.client.get('/fabula/'),'Szlaki zaopatrzenia')
        from django.urls import reverse
        rankings=self.client.get(reverse('rankings_page'))
        self.assertEqual({row[0] for row in rankings.context['camps']},{'CITY_WATCH','FIRE_ORDER','ONAR_MERCS'})
        self.assertNotContains(rankings,'Stary Obóz')
        self.assertEqual(self.client.get('/polowanie/?location=forest').status_code,403)
        self.assertEqual(self.client.get('/polowanie/?location=k2_fields').status_code,200)
        self.assertEqual(current_world().pk,self.colony.pk) # ContextVar reset after response.
        self.client.post('/postacie/',{'profile':self.original.pk})
        self.assertContains(self.client.get('/'),'Zamek Starego Obozu')
        self.assertContains(self.client.get('/zycie-kolonii/'), '<h1>Kolonia nie śpi</h1>', html=True)
        self.assertContains(self.client.get('/kopalnia/'), 'Ruda z kopalń Górniczej Doliny')
        self.assertEqual(self.client.get('/polowanie/?location=k2_fields').status_code,403)

    def test_island_bot_gives_local_mining_advice(self):
        from .bots import tick_bot
        from .community import post_message

        topic = post_message(self.p, 'Gdzie wydobyć rudę?', title='Praca dla górnika')
        bot = PlayerProfile.objects.filter(world=self.island, is_bot=True).first()
        with world_scope(self.island):
            self.assertTrue(tick_bot(bot, force_active=True)[1])
        reply = topic.messages.get(author=bot)
        self.assertIsNotNone(reply.decision_id)
        self.assertIn('kamieniołomie Khorinis', reply.body)
        self.assertNotIn('Starej Kopalni', reply.body)
    def test_cross_realm_market_events_story_adventures_and_gear_are_rejected(self):
        bp=ItemBluePrint.objects.filter(source_game='GOTHIC_I',merchant=True).first()
        self.assertFalse(game.buy_item_from_npc(self.p,bp))
        item=OwnedItem.objects.create(owner=self.original,blueprint=bp,is_market_listed=True,market_price=1)
        self.assertFalse(game.buy_item_on_market(self.p,item,1))
        self.assertFalse(game.execute_hunt(self.p,'young_scavenger','forest'))
        self.assertFalse(game.execute_hunt(self.original,'k2_scavenger','k2_fields'))
        from .story_quests import accept_story
        self.assertFalse(accept_story(self.p,StoryQuest.objects.get(key='prologue-arrival').pk))
        from .economy import start_adventure
        self.assertFalse(start_adventure(self.p,AdventureTemplate.objects.get(key='courier').pk))
        self.assertFalse(start_adventure(self.original,AdventureTemplate.objects.get(key='k2-port').pk))
        WorldEvent.objects.create(world=self.island,key='island-only',name='Tylko wyspa',starts_at=timezone.now()-timedelta(hours=1),ends_at=timezone.now()+timedelta(hours=1),ore_percent=200)
        from .world_events import active_events
        with world_scope(self.island):self.assertTrue(active_events().filter(key='island-only').exists())
        self.assertFalse(active_events().filter(key='island-only').exists())
        self.assertEqual(self.p.inventory.count(),0)
    def test_jarkendar_and_postmerge_bosses_are_not_available_even_with_shards(self):
        self.p.premium_balance=100000;self.p.level=100;self.p.save();self.client.force_login(self.user);self.client.post('/postacie/',{'profile':self.p.pk})
        for key in ('jarkendar','raven','ice_dragon','sleeper_sanctum'):
            self.assertFalse(game.execute_boss(self.p,key))
        self.assertEqual(self.client.get('/polowanie/?location=jarkendar').status_code,404)
        from .locations import LOCATIONS
        self.assertFalse(any(l.accessible(self.p) for l in LOCATIONS if l.key.startswith('jark_')))
        self.assertFalse(game.choose_camp(self.p,'CITY_WATCH'))
        self.assertFalse(game.choose_camp(self.p,'OLD_CAMP'))
    def test_native_hunting_yields_tradeable_crafting_ingredients(self):
        from .models import MarketTrade

        self.p.level = 5
        self.p.strength = 100
        self.p.save(update_fields=["level", "strength"])
        buyer = PlayerProfile.objects.filter(world=self.island, is_bot=True).first()
        for creature, location, material, roll in (
            ("k2_scavenger", "k2_fields", "raw-meat", 5000),
            ("k2_wolf", "k2_road", "wolf-skin", 5000),
            ("k2_goblin", "k2_road", "craft-herbs", 2000),
            ("k2_field_raider", "k2_farms", "craft-steel", 1500),
        ):
            with self.subTest(creature=creature), patch("characters.loot.random.randrange", return_value=roll):
                self.assertTrue(game.execute_hunt(self.p, creature, location))
                battle = self.p.battles.get(monster_key=creature)
                self.assertTrue(battle.won)
                item = self.p.inventory.get(blueprint__catalog_key=material)
                self.assertEqual(battle.loot[0]["blueprint"], item.blueprint_id)
                self.assertEqual(item.quantity, 1)
                self.assertTrue(game.list_item_on_market(self.p, item, 3))
                self.assertFalse(game.buy_item_on_market(self.original, item, 3))
                self.assertTrue(game.buy_item_on_market(buyer, item, 3))
                item.refresh_from_db()
                self.assertEqual(item.owner_id, buyer.pk)
        self.assertEqual(MarketTrade.objects.filter(seller=self.p, buyer=buyer).count(), 4)

    def test_island_bot_buys_a_useful_player_bargain_through_its_normal_turn(self):
        from .bots import tick_bot
        from .models import MarketTrade

        buyer = PlayerProfile.objects.filter(world=self.island, is_bot=True).order_by('pk').first()
        ring = ItemBluePrint.objects.create(
            catalog_key='test-island-ring', name='Pierścień rzemieślnika', source_game='GOTHIC_II',
            kind='ring', strength_bonus=3, base_value=100, merchant=False,
        )
        item = OwnedItem.objects.create(owner=self.p, blueprint=ring)
        self.assertTrue(game.list_item_on_market(self.p, item, 4))
        self.assertFalse(game.buy_item_on_market(self.original, item, 4))
        self.assertEqual(tick_bot(buyer, force_active=True), ('market_buy', True))
        trade = MarketTrade.objects.get()
        self.assertEqual((trade.seller_id, trade.buyer_id, trade.price), (self.p.pk, buyer.pk, 4))
        buyer.refresh_from_db()
        self.assertEqual(buyer.ore_balance, 46)

    def test_seeding_island_materials_preserves_operator_loot_tables(self):
        from .models import LootTable

        table = LootTable.objects.get(key="k2_scavenger")
        table.entries = []
        table.version = 7
        table.enabled = False
        table.save(update_fields=["entries", "version", "enabled"])
        call_command("seed_khorinis", stdout=StringIO())
        table.refresh_from_db()
        self.assertEqual((table.entries, table.version, table.enabled), ([], 7, False))
        self.assertEqual(LootTable.objects.filter(key="k2_wolf").count(), 1)

    def test_open_is_idempotent_and_does_not_touch_colony(self):
        before=list(CampGuild.objects.filter(world=self.colony).values())
        call_command('open_khorinis',bots=100,name='Nie nadpisuj',stdout=StringIO())
        self.island.refresh_from_db();self.assertEqual(self.island.bot_count,3);self.assertEqual(self.island.name,'Latarnia — Khorinis')
        self.assertEqual(before,list(CampGuild.objects.filter(world=self.colony).values()))
        self.assertEqual(PlayerProfile.objects.filter(world=self.island,is_bot=True).count(),3)
        self.assertEqual(PlayerProfile.objects.filter(world=self.colony,is_bot=True).count(),0)
    def test_three_factions_finish_story_by_ordinary_bot_actions(self):
        import random
        state=random.getstate();self.addCleanup(random.setstate,state);random.seed(4926)
        from .bots import tick_bot
        bots=list(PlayerProfile.objects.filter(world=self.island,is_bot=True).order_by('pk'))
        # Select a combat mage persona explicitly: PostgreSQL sequences do not
        # roll back between TestCases, so PK-based assignments are not fixtures.
        from .realms import camps
        for bot in bots:
            if list(camps(self.island))[(bot.pk-1)%3]=='FIRE_ORDER':
                bot.bot_role='hunter';bot.bot_personality='grinder'
                bot.save(update_fields=['bot_role','bot_personality'])
        from datetime import datetime
        from .world_clock import POLISH_TIME
        now=datetime(2026,11,11,9,tzinfo=POLISH_TIME);done={};actions=Counter()
        for step in range(700):
            with patch('django.utils.timezone.now',return_value=now+timedelta(minutes=30*step)):
                for bot in bots:
                    if bot.pk in done:continue
                    action,ok=tick_bot(bot,force_active=True);self.assertTrue(ok,(step,bot.pk,action));actions[action]+=1
                    if bot.story_runs.filter(status='claimed',snapshot__key='k2-supply-8').exists():done[bot.pk]=step
            if len(done)==3:break
        # Keep playing until the earned native ranks catch up with the story.
        # The fixed cadence allows one decision per turn, including ordinary
        # shopping, crafting and refilling between the last patrols.
        promoted_at = {}
        for extra in range(360):
            turn = step + extra + 1
            with patch('django.utils.timezone.now', return_value=now + timedelta(minutes=30 * turn)):
                for bot in bots:
                    action, ok = tick_bot(bot, force_active=True)
                    self.assertTrue(ok, (extra, bot.pk, action))
                    actions[action] += 1
                    bot.refresh_from_db()
                    if bot.camp_tier == 3:
                        promoted_at.setdefault(bot.camp, turn / 2)
            mage_actor = next((bot for bot in bots if bot.camp == 'FIRE_ORDER'), None)
            if len(promoted_at) == 3 and mage_actor and mage_actor.battles.filter(combat_details__casts__gt=0).exists():
                break
        status=list(PlayerProfile.objects.filter(pk__in=[b.pk for b in bots]).values('id','camp','guild','level','strength','mana','ore_balance'))
        self.assertEqual(len(done),3,(status,actions,{b.pk:list(b.story_runs.exclude(status='claimed').values('snapshot__key','progress')) for b in bots}))
        self.assertEqual({p['camp'] for p in status},{'CITY_WATCH','FIRE_ORDER','ONAR_MERCS'})
        mage=next(b for b in bots if PlayerProfile.objects.get(pk=b.pk).camp=='FIRE_ORDER')
        if not mage.battles.filter(combat_details__casts__gt=0).exists():
            from .models import BotDecision
            self.fail((status, dict(actions), list(mage.inventory.values_list('blueprint__catalog_key', flat=True)),
                       list(mage.camp_quests.filter(promoted_at__isnull=True).values('rank_key', 'progress')),
                       list(BotDecision.objects.filter(profile=mage).values_list('action', 'observation')[:3])))
        for bot in bots:
            bot.refresh_from_db()
            if bot.camp_tier != 3:
                from .models import BotDecision
                recent = [
                    (action, {key: observations.get(key) for key in (
                        'energy', 'health', 'mana', 'hunt_key', 'hunt_location', 'quest_hunt', 'boss_key',
                        'market_action', 'forge_action', 'story_recover', 'magic_action', 'training_needed', 'inventory_id',
                    )})
                    for action, observations in BotDecision.objects.filter(profile=bot).values_list('action', 'observation')[:12]
                ]
                self.fail((bot.camp, bot.level,
                           list(bot.camp_quests.filter(promoted_at__isnull=True).values('rank_key', 'progress')), recent))
            self.assertEqual(bot.story_runs.filter(status='claimed').count(),17)
            self.assertFalse(bot.story_runs.exclude(snapshot__universe='GOTHIC_II').exists())
        self.assertEqual(current_world().pk,self.colony.pk)
        from .release_probe import record_scenario
        record_scenario('khorinis-trzy-frakcje',{'ticks':step+1,'cadence_minutes':30,'forces_sessions':True,'finish_hours':{b.camp:done[b.pk]/2 for b in bots},'quests_each':17,'top_rank_hours':promoted_at,'actions':dict(actions),'characters':status,'ordinary_services_without_grants':True})

    def test_human_completes_island_campaign_using_forms_without_grants(self):
        from .story_quests import available
        from .locations import LOCATIONS
        self.client.force_login(self.user);self.client.post('/postacie/',{'profile':self.p.pk})
        now=timezone.now();step=0
        def advance():
            nonlocal step
            step+=1
            return patch('django.utils.timezone.now',return_value=now+timedelta(minutes=30*step))
        def post(action,target,**kwargs):
            with advance():
                response=self.client.post('/fabula/',{'action':action,'target':target,**kwargs})
                if response.url.startswith('/konto/logowanie/'):
                    self.client.force_login(self.user);self.client.post('/postacie/',{'profile':self.p.pk})
                    response=self.client.post('/fabula/',{'action':action,'target':target,**kwargs})
                self.assertEqual(response.status_code,302)
            self.p.refresh_from_db()
            if self.p.camp=='NONE' and self.p.story_runs.filter(snapshot__key='k2-citizenship',status='claimed').exists():
                with advance():self.client.post('/',{'camp':'CITY_WATCH'})
                self.p.refresh_from_db();self.assertEqual(self.p.camp,'CITY_WATCH')
        def mine():
            with advance():self.assertTrue(game.start_mining(self.p,15))
            with advance():self.assertTrue(game.claim_ore_reward(self.p))
        def prepare():
            with advance():game.refresh_player(self.p)
            for _ in range(self.p.skill_points):
                if self.p.ore_balance<30:mine()
                with advance():self.assertTrue(game.train_attribute(self.p,'strength'))
            from .equipment import allowed
            bp=next(b for b in ItemBluePrint.objects.filter(source_game='GOTHIC_II',merchant=True,kind='weapon',weapon_type='onehand',min_level__lte=self.p.level,required_strength__lte=self.p.strength).order_by('-damage') if allowed(self.p,b))
            equipped=self.p.inventory.filter(is_equipped=True,equipped_slot='weapon').first()
            if not equipped or equipped.blueprint.damage<bp.damage:
                while self.p.ore_balance<bp.base_value:mine()
                with advance():self.assertTrue(game.buy_item_from_npc(self.p,bp))
                with advance():self.assertTrue(game.equip_item(self.p,self.p.inventory.filter(blueprint=bp,is_equipped=False).first()))
        for _ in range(17):
            self.p.refresh_from_db()
            quest=next((q for q in StoryQuest.objects.filter(universe='GOTHIC_II') if not self.p.story_runs.filter(quest=q).exists() and available(self.p,q)),None)
            self.assertIsNotNone(quest,(self.p.level,list(self.p.story_runs.values_list('snapshot__key',flat=True))))
            post('accept',quest.pk);run=self.p.story_runs.get(quest=quest);post('start',run.pk)
            for goal in run.snapshot['objectives']:
                kind=goal['kind']
                if kind=='talk':post('talk',run.pk,goal=goal['id'],option=next(iter(goal['options'])))
                elif kind=='travel':post('travel',run.pk,goal=goal['id'])
                elif kind=='mine':
                    for _ in range(goal.get('count',1)):mine()
                elif kind=='train':
                    with advance():self.assertTrue(game.train_attribute(self.p,goal['target']))
                elif kind in {'hunt','boss'}:
                    prepare()
                    for _ in range(goal.get('count',1)):
                        with advance():
                            if kind=='hunt':
                                loc=next(l for l in LOCATIONS if l.accessible(self.p) and goal['target'] in l.monsters)
                                self.assertTrue(game.execute_hunt(self.p,goal['target'],loc.key))
                                self.assertTrue(self.p.battles.first().won)
                            else:self.assertTrue(game.execute_boss(self.p,goal['target']).won)
                elif kind=='wait':
                    with advance():game.refresh_player(self.p)
            post('claim',run.pk);run.refresh_from_db();self.assertEqual(run.status,'claimed',run.snapshot['key'])
        self.assertTrue(self.p.story_runs.filter(snapshot__key='k2-supply-8',status='claimed').exists())
        self.assertFalse(self.p.campaigncompletion_set.exists() if hasattr(self.p,'campaigncompletion_set') else hasattr(self.p,'campaign_completion'))
        self.assertEqual(World.objects.filter(is_open=True,universe='GOTHIC_II').count(),1)
        from .release_probe import record_scenario
        record_scenario('khorinis-gracz-od-zera',{'steps':step,'quests':17,'level':self.p.level,'ore':self.p.ore_balance,'experience':self.p.experience,'ordinary_forms_without_grants':True})

    def test_scheduler_has_distinct_leases_and_one_shared_population_queue(self):
        from contextlib import ExitStack
        from .realm_scheduler import ParallelRealms
        from .scheduler_lease import SchedulerGuard,LeaseLost
        from .health import ready
        from django.test import RequestFactory
        from .bots import tick_bot
        self.island.bot_personality_cycles=False;self.island.save()
        with ExitStack() as cleanup,SchedulerGuard(self.colony) as primary:
            realms=ParallelRealms();ids=realms.sync(primary,cleanup)
            self.assertEqual(len(ids),3)
            self.assertEqual(ready(RequestFactory().get('/health/ready/')).status_code,200)
            self.assertEqual(set(realms.guards),{self.colony.pk,self.island.pk})
            with self.assertRaises(LeaseLost):SchedulerGuard(self.island).acquire()
            bot=PlayerProfile.objects.get(pk=ids[0])
            with self.assertRaises(LeaseLost):tick_bot(bot,lease=primary,force_active=True)
            action,ok=tick_bot(bot,lease=realms.for_profile(bot),force_active=True);self.assertTrue(ok,action)
            realms.sync(primary,cleanup) # Must not release the primary lease on refresh.
            with primary.work():pass
        self.assertEqual(ready(RequestFactory().get('/health/ready/')).status_code,503)

    def test_manager_selects_world_without_changing_played_character(self):
        self.user.is_superuser=True;self.user.is_staff=True;self.user.save()
        self.client.force_login(self.user)
        response=self.client.get('/zarzadca/swiat/reset/?server='+str(self.island.pk))
        self.assertEqual(response.context['world'].pk,self.island.pk)
        self.assertEqual(self.user.characters.count(),2) # Manager GET must not create an implicit character.
        self.assertEqual(response.context['server_world'].pk,self.island.pk)
        self.assertEqual(self.client.get('/').context['profile'].pk,self.original.pk)
        response=self.client.post('/zarzadca/swiat/reset/?server='+str(self.island.pk),{'action':'configure','name':'Latarnia testowa','bot_count':4,'bot_personality_cycles':'on'})
        self.assertEqual(response.status_code,302);self.island.refresh_from_db();self.colony.refresh_from_db()
        self.assertEqual(self.island.bot_count,4);self.assertEqual(self.colony.bot_count,0)
        self.assertEqual(PlayerProfile.objects.filter(world=self.island,is_bot=True).count(),4)
        manager=self.client.get('/zarzadca/?server='+str(self.island.pk)+'&profile='+str(self.p.pk))
        self.assertContains(manager,'name="server" value="'+str(self.island.pk)+'"')
        response=self.client.post('/zarzadca/?server='+str(self.island.pk),{'action':'restore','profile':self.p.pk})
        self.assertIn('server='+str(self.island.pk),response.url)
        self.assertEqual(self.client.get(response.url).status_code,200)
        before=list(World.objects.order_by('pk').values_list('name','bot_count'))
        for bad in ('999999','', 'x', '9'*200):
            response=self.client.post('/zarzadca/swiat/reset/?server='+bad,{'action':'configure','name':'Nie zmieniaj','bot_count':99})
            self.assertEqual(response.status_code,404)
        self.assertEqual(before,list(World.objects.order_by('pk').values_list('name','bot_count')))


class HuntingMaterialsMigrationTests(TransactionTestCase):
    def test_existing_island_only_receives_missing_defaults(self):
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor

        previous = ("characters", "0055_manual_camp_raids")
        current = ("characters", "0056_khorinis_hunting_materials")
        targets = MigrationExecutor(connection).loader.graph.leaf_nodes("characters")
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(targets))
        executor = MigrationExecutor(connection)
        executor.migrate([previous])
        apps = executor.loader.project_state([previous]).apps
        world = apps.get_model("characters", "World")
        blueprint = apps.get_model("characters", "ItemBluePrint")
        loot = apps.get_model("characters", "LootTable")
        world.objects.create(name="Latarnia", universe="GOTHIC_II", is_open=True)
        for key in ("raw-meat", "wolf-skin"):
            blueprint.objects.create(catalog_key=key, name=key, kind="material", stackable=True)
        loot.objects.create(key="k2_scavenger", version=7, enabled=False, entries=[])

        MigrationExecutor(connection).migrate([current])

        custom = loot.objects.get(key="k2_scavenger")
        self.assertEqual((custom.entries, custom.version, custom.enabled), ([], 7, False))
        wolf = loot.objects.get(key="k2_wolf")
        self.assertEqual(wolf.entries, [{"blueprint": blueprint.objects.get(catalog_key="wolf-skin").pk, "weight": 6000}])

    def test_existing_campaign_hunts_receive_only_missing_material_defaults(self):
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor

        previous = ('characters', '0061_dark_order_names')
        current = ('characters', '0062_khorinis_campaign_hunting_materials')
        targets = MigrationExecutor(connection).loader.graph.leaf_nodes('characters')
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(targets))
        executor = MigrationExecutor(connection)
        executor.migrate([previous])
        apps = executor.loader.project_state([previous]).apps
        world = apps.get_model('characters', 'World')
        blueprint = apps.get_model('characters', 'ItemBluePrint')
        loot = apps.get_model('characters', 'LootTable')
        world.objects.create(name='Stara Latarnia', universe='GOTHIC_II', is_open=True)
        blueprint.objects.get_or_create(catalog_key='craft-herbs', defaults={'name': 'Zioła'})
        steel, _ = blueprint.objects.get_or_create(catalog_key='craft-steel', defaults={'name': 'Stal'})
        loot.objects.update_or_create(key='k2_goblin', defaults={'version': 7, 'enabled': False, 'entries': []})
        loot.objects.filter(key='k2_field_raider').delete()

        MigrationExecutor(connection).migrate([current])

        self.assertEqual(loot.objects.values_list('entries', 'version', 'enabled').get(key='k2_goblin'), ([], 7, False))
        self.assertEqual(loot.objects.get(key='k2_field_raider').entries, [{'blueprint': steel.pk, 'weight': 1800}])
