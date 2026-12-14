from datetime import timedelta
from io import StringIO
from unittest.mock import patch
from django.core.management import call_command
from django.test import TestCase,SimpleTestCase
from django.utils import timezone
from .test_faction_succession import fixture,person,succeed
from .models import ItemBluePrint,OwnedItem
from . import game_logic as game
from .equipment import compare_equipment

class NkEquipmentTests(TestCase):
    def setUp(self):
        self.c,self.i,self.race=fixture();call_command('seed_khorinis',stdout=StringIO());self.p=person(self.c,'OLD_CAMP','BARON');self.p.level=45;self.p.life=600;self.p.current_health=600;self.p.ore_balance=20000;self.p.mana=150;self.p.current_mana=150;self.p.save();succeed(self.race)
    def buy(self,key):
        bp=ItemBluePrint.objects.get(catalog_key=key);self.assertTrue(game.buy_item_from_npc(self.p,bp));return self.p.inventory.get(blueprint=bp)
    def test_belt_has_own_slot_and_six_reviewed_armor_sets_apply_once(self):
        armor=self.buy('g2nk-itar_leather_l');belt=self.buy('g2nk-itbe_addon_leather_01');self.assertTrue(game.equip_item(self.p,armor));before=self.p.equipment_stats.copy()
        comparison=compare_equipment(self.p,belt);wp=next(r for r in comparison['rows'] if r['label']=='Ochrona przed bronią');self.assertEqual(wp['delta'],10)
        self.assertTrue(game.equip_item(self.p,belt));belt.refresh_from_db();self.assertEqual(belt.equipped_slot,'belt');self.assertEqual(self.p.equipment_stats['weapon_prot'],before['weapon_prot']+10)
        other=self.buy('g2nk-itbe_addon_prot_edge');comparison=compare_equipment(self.p,other);wp=next(r for r in comparison['rows'] if r['label']=='Ochrona przed bronią');self.assertEqual(wp['delta'],0)
        fire=next(r for r in comparison['rows'] if r['label']=='Ochrona przed ogniem');self.assertEqual(fire['delta'],-5)
        self.assertTrue(game.equip_item(self.p,other));self.assertEqual(self.p.inventory.filter(is_equipped=True,equipped_slot='belt').count(),1)
        self.assertEqual(self.p.equipment_stats['fire_prot'],armor.blueprint.fire_prot)
        self.assertTrue(game.unequip_item(self.p,other));self.assertEqual(self.p.equipment_stats['weapon_prot'],before['weapon_prot'])
    def test_mana_and_health_restoration_consumes_one_unit_and_no_energy_refill(self):
        from .models import EnergyRefill
        potion=ItemBluePrint.objects.get(catalog_key='g2nk-itpo_mana_03');self.assertTrue(game.buy_item_from_npc(self.p,potion,2));owned=self.p.inventory.get(blueprint=potion)
        self.p.current_mana=0;self.p.save();self.assertTrue(game.use_item(self.p,owned));self.p.refresh_from_db();owned.refresh_from_db();self.assertEqual((self.p.current_mana,owned.quantity),(100,1))
        self.assertTrue(game.use_item(self.p,owned));self.p.refresh_from_db();self.assertEqual(self.p.current_mana,150);self.assertFalse(self.p.inventory.filter(pk=owned.pk).exists());self.assertFalse(EnergyRefill.objects.exists())
        hp=self.buy('g2nk-itpo_health_01');self.assertFalse(game.use_item(self.p,hp));self.assertTrue(self.p.inventory.filter(pk=hp.pk).exists())
        self.p.current_health=10;self.p.save();self.assertTrue(game.use_item(self.p,hp));self.p.refresh_from_db();self.assertEqual(self.p.current_health,60)
    def test_permanent_source_potions_cannot_grant_free_stats(self):
        bp=ItemBluePrint.objects.get(catalog_key='g2nk-itpo_perm_str');self.assertFalse(bp.merchant)
        item=OwnedItem.objects.create(owner=self.p,blueprint=bp);before=self.p.strength
        self.assertFalse(game.use_item(self.p,item));self.p.refresh_from_db();self.assertEqual(self.p.strength,before)
    def test_market_and_bot_keep_a_useful_mana_potion(self):
        from .market_intelligence import retention,MarketState
        potion=self.buy('g2nk-itpo_mana_03');self.p.current_mana=0;self.p.magic_skill=1;self.p.save()
        self.assertIn(potion.pk,retention(self.p,[potion]))
        seller=person(self.i,'CITY_WATCH','K2_COMMANDER');other=OwnedItem.objects.create(owner=seller,blueprint=potion.blueprint,is_market_listed=True,market_price=20)
        market=MarketState(self.c.pk);buyer=next(p for p in market.people if p.pk==self.p.pk)
        self.assertGreater(market.need(buyer,other),0)

    def unlock_jarkendar(self, profile):
        from .jarkendar import PORTAL_QUEST
        from .models import StoryQuest, StoryRun
        quest, _ = StoryQuest.objects.get_or_create(key=PORTAL_QUEST, defaults={'title': 'Droga za portal', 'world_universe': 'GOTHIC_I'})
        StoryRun.objects.get_or_create(profile=profile, quest=quest, defaults={'status': 'claimed', 'snapshot': {'key': PORTAL_QUEST}})
        if hasattr(profile, '_jarkendar_unlocked'):
            del profile._jarkendar_unlocked

    def test_jarkendar_jewelry_sets_apply_bonuses_and_block_duplicate_ring_exploit(self):
        self.p.ore_balance = 50000; self.p.save()
        warrior_amulet_bp = ItemBluePrint.objects.get(catalog_key='g2nk-itam_addon_str')
        # Blocked before Jarkendar portal is unlocked
        self.assertFalse(game.buy_item_from_npc(self.p, warrior_amulet_bp))
        self.unlock_jarkendar(self.p)

        # Warrior set: 5 / 10 / 15 (2 rings) / 20 (amulet+ring) / 40 (full set) weapon_prot
        w_am = self.buy('g2nk-itam_addon_str')
        w_r1 = self.buy('g2nk-itri_addon_str_01')
        w_r2 = self.buy('g2nk-itri_addon_str_02')
        self.assertTrue(game.equip_item(self.p, w_r1))
        self.assertEqual(self.p.equipment_stats['weapon_prot'], 5)

        # Duplicate copy of ring 01 must NOT trigger the 2-piece set bonus
        w_r1_dup = OwnedItem.objects.create(owner=self.p, blueprint=w_r1.blueprint)
        cmp_dup = compare_equipment(self.p, w_r1_dup, 'ring2')
        wp_dup = next(r for r in cmp_dup['rows'] if r['label'] == 'Ochrona przed bronią')
        self.assertEqual(wp_dup['delta'], 5)
        self.assertTrue(game.equip_item(self.p, w_r1_dup, slot='ring2'))
        self.assertEqual(self.p.equipment_stats['weapon_prot'], 10)
        self.assertTrue(game.unequip_item(self.p, w_r1_dup))

        # Distinct ring 02 gives +5 base + 5 set bonus = +10 delta (total 15)
        cmp_r2 = compare_equipment(self.p, w_r2, 'ring2')
        wp_r2 = next(r for r in cmp_r2['rows'] if r['label'] == 'Ochrona przed bronią')
        self.assertEqual(wp_r2['delta'], 10)
        self.assertTrue(game.equip_item(self.p, w_r2, slot='ring2'))
        self.assertEqual(self.p.equipment_stats['weapon_prot'], 15)

        # Adding amulet completes 3/3 set: +10 base + 15 extra set bonus (5->20) = +25 delta (total 40)
        cmp_am = compare_equipment(self.p, w_am)
        wp_am = next(r for r in cmp_am['rows'] if r['label'] == 'Ochrona przed bronią')
        self.assertEqual(wp_am['delta'], 25)
        self.assertTrue(game.equip_item(self.p, w_am))
        self.assertEqual(self.p.equipment_stats['weapon_prot'], 40)

        # Removing ring 02 leaves amulet + ring 01 = 10 + 5 + 5 = 20
        self.assertTrue(game.unequip_item(self.p, w_r2))
        self.assertEqual(self.p.equipment_stats['weapon_prot'], 20)

        # Inventory and comparison pages render set badges cleanly
        from django.urls import reverse
        self.client.force_login(self.p.user)
        inv_resp = self.client.get(reverse('inventory_page'))
        self.assertContains(inv_resp, 'Komplet wojownika')
        self.assertContains(inv_resp, 'aktywna premia: +5')
        cmp_resp = self.client.get(reverse('equipment_comparison', args=[w_r2.pk]), {'slot': 'ring2'})
        self.assertContains(cmp_resp, 'Komplet po zmianie:')
        self.assertContains(cmp_resp, '(3/3)')

        # Priest set (mana: 40 total) and Healer set (life: 160 total) sync max pools safely
        for item in (w_am, w_r1):
            self.assertTrue(game.unequip_item(self.p, item))
        base_mana, base_health = self.p.max_mana, self.p.max_health
        p_am, p_r1, p_r2 = self.buy('g2nk-itam_addon_mana'), self.buy('g2nk-itri_addon_mana_01'), self.buy('g2nk-itri_addon_mana_02')
        self.p.current_mana = 50; self.p.save()
        for item, slot in ((p_am, 'amulet'), (p_r1, 'ring1'), (p_r2, 'ring2')):
            self.assertTrue(game.equip_item(self.p, item, slot=slot))
        self.p.refresh_from_db()
        self.assertEqual((self.p.equipment_stats['mana_bonus'], self.p.max_mana, self.p.current_mana), (40, base_mana + 40, 50))

        h_am, h_r1, h_r2 = self.buy('g2nk-itam_addon_health'), self.buy('g2nk-itri_addon_health_01'), self.buy('g2nk-itri_addon_health_02')
        for item, slot in ((h_am, 'amulet'), (h_r1, 'ring1'), (h_r2, 'ring2')):
            self.assertTrue(game.equip_item(self.p, item, slot=slot))
        self.p.refresh_from_db()
        self.assertEqual((self.p.equipment_stats['life_bonus'], self.p.max_health), (160, base_health + 160))
        self.p.current_health = self.p.max_health; self.p.save()
        self.assertTrue(game.unequip_item(self.p, h_r2))
        self.p.refresh_from_db()
        self.assertEqual((self.p.equipment_stats['life_bonus'], self.p.current_health), (80, base_health + 80))

    def test_bots_and_market_retain_complete_and_demand_missing_jewelry_set_pieces(self):
        from .market_intelligence import MarketState, best_jewelry_equip, retention
        self.p.ore_balance = 50000; self.p.save()
        self.unlock_jarkendar(self.p)
        w_am = self.buy('g2nk-itam_addon_str')
        w_r1 = self.buy('g2nk-itri_addon_str_01')
        w_r2 = self.buy('g2nk-itri_addon_str_02')
        plain_ring = self.buy('g2nk-itri_prot_edge_01')  # standalone +5 weapon_prot
        # Equip amulet + ring 01 + plain ring; best_jewelry_equip must replace plain ring (ring2), not ring 01 (ring1)
        self.assertTrue(game.equip_item(self.p, w_am))
        self.assertTrue(game.equip_item(self.p, w_r1, slot='ring1'))
        self.assertTrue(game.equip_item(self.p, plain_ring, slot='ring2'))
        equipped_jewelry = {i.equipped_slot: i for i in self.p.inventory.filter(is_equipped=True, equipped_slot__in=['amulet', 'ring1', 'ring2']).select_related('blueprint')}
        gain, slot = best_jewelry_equip(self.p, equipped_jewelry, w_r2)
        self.assertEqual(slot, 'ring2')
        self.assertGreater(gain, 0)

        # Retention keeps all 3 set pieces even alongside stronger standalone rings
        stronger_ring = self.buy('g2nk-itri_prot_total_01')
        kept = retention(self.p, [w_am, w_r1, w_r2, plain_ring, stronger_ring])
        self.assertTrue({w_am.pk, w_r1.pk, w_r2.pk}.issubset(kept))

        # Market demands missing ring 02 but NOT duplicate ring 01
        w_r2.delete()
        seller = person(self.i, 'CITY_WATCH', 'K2_COMMANDER')
        listing_missing = OwnedItem.objects.create(owner=seller, blueprint=ItemBluePrint.objects.get(catalog_key='g2nk-itri_addon_str_02'), is_market_listed=True, market_price=500)
        listing_dup = OwnedItem.objects.create(owner=seller, blueprint=w_r1.blueprint, is_market_listed=True, market_price=500)
        market = MarketState(self.c.pk)
        buyer = next(p for p in market.people if p.pk == self.p.pk)
        self.assertEqual(market.need(buyer, listing_missing), 1)
        self.assertEqual(market.need(buyer, listing_dup), 0)

class NkEffectParserTests(SimpleTestCase):
    def test_restoratives_are_bounded_and_never_parse_permanent_stats(self):
        from .gothic2_sources import restorative_effect
        self.assertEqual(restorative_effect({'Działanie':'Przywraca 50 punktów many'}),{'mana':50})
        self.assertEqual(restorative_effect({'Działanie':'Przywraca 100 % many'}),{'mana_percent':100})
        for text in ['+3 do siły na stałe','Przywraca 1000 % many','Przywraca -10 punktów many','Przemiana w smoka']:
            self.assertFalse(restorative_effect({'Działanie':text}))

from django.test import TransactionTestCase,skipUnlessDBFeature
class NkRestorationContentionTests(TransactionTestCase):
    @skipUnlessDBFeature('has_select_for_update')
    def test_one_mana_potion_cannot_restore_twice_in_two_workers(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import connections
        from .models import PlayerProfile
        c,i,race=fixture();call_command('seed_khorinis',stdout=StringIO())
        p=person(c,'OLD_CAMP','BARON');p.level=45;p.mana=300;p.current_mana=0;p.mana_updated_at=timezone.now();p.ore_balance=10000;p.save();succeed(race)
        bp=ItemBluePrint.objects.get(catalog_key='g2nk-itpo_mana_03');self.assertTrue(game.buy_item_from_npc(p,bp));item=p.inventory.get(blueprint=bp);gate=Barrier(2);now=timezone.now()
        def worker(_):
            connections.close_all()
            try:
                actor=PlayerProfile.objects.get(pk=p.pk);owned=OwnedItem.objects.get(pk=item.pk);gate.wait(timeout=10);return game.use_item(actor,owned)
            finally:connections.close_all()
        with patch('django.utils.timezone.now',return_value=now),ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(worker,range(2)))
        self.assertEqual(sorted(results),[False,True]);p.refresh_from_db();self.assertEqual(p.current_mana,100);self.assertFalse(p.inventory.filter(pk=item.pk).exists())
