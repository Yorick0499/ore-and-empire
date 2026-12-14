from .faction_choice import equipment_camp_allowed
"""Bounded real-needs market model, including equipment and NPC substitutes."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from statistics import median
from django.db import connection
from django.utils import timezone
from .models import PlayerProfile,OwnedItem,ItemBluePrint,MarketTrade,CraftRecipe
from .equipment import allowed,jewelry_set_bonuses
from .market_availability import available_seller

_cache={}
def invalidate(world_id):
    _cache.clear()
def usable(p,b):return allowed(p,b) and p.strength>=b.required_strength and p.dexterity>=b.required_dexterity
def _bonus_score(p,s):
    magic=bool(p.prepared_magic_id or p.magic_skill)
    return s.get('weapon_prot',0)*3+s.get('arrow_prot',0)+s.get('fire_prot',0)+2*s.get('magic_prot',0)+s.get('life_bonus',0)//2+s.get('mana_bonus',0)*(2 if magic else 0)+s.get('strength_bonus',0)*(1 if magic else 3)+s.get('dexterity_bonus',0)*(3 if p.dexterity>p.strength else 0)
def score(p,item):
    b=item.blueprint if isinstance(item,OwnedItem) else item
    from .enhancements import STAT_FIELDS
    s=item.effective_stats if isinstance(item,OwnedItem) else {f:getattr(b,f) for f in STAT_FIELDS}
    if b.kind=='weapon':
        attribute='dexterity' if b.weapon_type in {'bow','crossbow'} else 'strength'
        return (getattr(p,attribute)+s[attribute+'_bonus']+s['damage'])*(100+getattr(p,b.weapon_type+'_skill'))//100
    return _bonus_score(p,s)
def fists(p):return p.strength*(100+p.onehand_skill)//100


def jewelry_loadout_score(p, items):
    return sum(score(p, item) for item in items) + _bonus_score(p, jewelry_set_bonuses(items))


def _is_jewelry_set_item(item):
    bp = item.blueprint if isinstance(item, OwnedItem) else item
    return bool((bp.original_stats or {}).get('browser_jewelry_set'))


def best_jewelry_loadout(p, items):
    """Best amulet + up to 2 rings considering distinct-piece jewelry set bonuses."""
    amulets = [i for i in items if (i.blueprint.kind if isinstance(i, OwnedItem) else i.kind) == 'amulet']
    rings = [i for i in items if (i.blueprint.kind if isinstance(i, OwnedItem) else i.kind) == 'ring']

    def _order(item):
        return (score(p, item), bool(getattr(item, 'is_equipped', False)), -(getattr(item, 'pk', 0) or 0))

    def _prune(pool, plain_limit):
        ordered = sorted(pool, key=_order, reverse=True)
        chosen, seen_set_keys, plain = [], set(), 0
        for entry in ordered:
            bp = entry.blueprint if isinstance(entry, OwnedItem) else entry
            if _is_jewelry_set_item(entry):
                if bp.catalog_key not in seen_set_keys:
                    seen_set_keys.add(bp.catalog_key)
                    chosen.append(entry)
            elif plain < plain_limit:
                plain += 1
                chosen.append(entry)
        return chosen

    amulet_choices = [()] + [(a,) for a in _prune(amulets, 2)]
    ring_pool = _prune(rings, 2)
    ring_choices = [()] + [(r,) for r in ring_pool] + [
        (ring_pool[i], ring_pool[j]) for i in range(len(ring_pool)) for j in range(i + 1, len(ring_pool))
    ]
    best_combo = ()
    best_rank = (-1, -1, 0)
    for a_part in amulet_choices:
        for r_part in ring_choices:
            combo = a_part + r_part
            rank = (
                jewelry_loadout_score(p, combo),
                sum(1 for x in combo if getattr(x, 'is_equipped', False)),
                -sum(getattr(x, 'pk', 0) or 0 for x in combo),
            )
            if rank > best_rank:
                best_rank = rank
                best_combo = combo
    return best_combo, max(0, best_rank[0])


def best_jewelry_equip(p, equipped_jewelry, candidate):
    """Return (score_gain, target_slot) for equipping a ring/amulet with set bonuses."""
    kind = candidate.blueprint.kind
    current = jewelry_loadout_score(p, equipped_jewelry.values())
    if kind == 'amulet':
        slots = ['amulet']
    else:
        empty = [s for s in ('ring1', 'ring2') if s not in equipped_jewelry]
        slots = [empty[0]] if empty else ['ring1', 'ring2']
    best_gain, best_slot = None, None
    for slot in slots:
        after = {k: v for k, v in equipped_jewelry.items() if v.pk != candidate.pk}
        after[slot] = candidate
        gain = jewelry_loadout_score(p, after.values()) - current
        if best_gain is None or gain > best_gain:
            best_gain, best_slot = gain, slot
    return best_gain or 0, best_slot

def restorative_reserves(profile, items):
    from .consumables import potential
    choices = [(item, potential(profile, item.blueprint)) for item in items
               if item.blueprint.kind == 'consumable' and not item.is_market_listed]
    reserves = set()
    for resource in range(3):
        best = max(choices, key=lambda choice: (choice[1][resource], -choice[0].pk), default=None)
        if best and best[1][resource] > 0:
            reserves.add(best[0].pk)
    return reserves


def retention(p,items,reserved=()):
    keep={i.pk for i in items if i.is_equipped or i.is_protected or i.pk==p.prepared_magic_id or i.blueprint_id in reserved or not i.blueprint.tradeable or i.blueprint.catalog_key=='rune-dust'}
    usable_jewelry = [i for i in items if i.blueprint.kind in {'amulet','ring'} and usable(p,i.blueprint)]
    if any(_is_jewelry_set_item(i) for i in usable_jewelry):
        best_combo, _ = best_jewelry_loadout(p, usable_jewelry)
        keep.update(i.pk for i in best_combo)
    for kind,slots in [('weapon',1),('armor',1),('amulet',1),('belt',1),('ring',2)]:
        choices=sorted((i for i in items if i.blueprint.kind==kind and usable(p,i.blueprint)),key=lambda i:(score(p,i),i.is_equipped,-i.pk),reverse=True)
        keep.update(i.pk for i in choices[:slots])
        best=score(p,choices[0]) if choices else 0
        future=[i for i in items if i.blueprint.kind==kind and not usable(p,i.blueprint) and i.blueprint.min_level<=p.level+2 and equipment_camp_allowed(p,i.blueprint.required_camp) and i.blueprint.min_camp_tier<=p.camp_tier+1 and i.blueprint.required_strength<=p.strength+10 and i.blueprint.required_dexterity<=p.dexterity+10 and score(p,i)>best]
        if future:keep.add(max(future,key=lambda i:(score(p,i),-i.pk)).pk)
    keep.update(restorative_reserves(p, items))
    return keep

@dataclass(frozen=True)
class Quote:
    price:int
    buyers:int
    supply:int
    sales:int

class MarketState:
    def __init__(self,world_id):
        self.now=timezone.now();self.world_id=world_id
        from .barrier import region_ids
        worlds=region_ids(world_id)
        from django.db.models import Exists,OuterRef
        from .models import StoryRun
        from .jarkendar import PORTAL_QUEST
        from .release_equipment import GEAR as RELEASE_GEAR, filter_stock
        portal=StoryRun.objects.filter(profile_id=OuterRef('pk'),status='claimed',snapshot__key=PORTAL_QUEST)
        self.people=list(PlayerProfile.objects.filter(available_seller(),world_id__in=worlds).select_related('world','faction_membership__rank_progress').annotate(_jarkendar_unlocked=Exists(portal)))
        self.items=defaultdict(list);self.listings=[]
        for i in OwnedItem.objects.filter(available_seller('owner__'),owner__world_id__in=worlds).select_related('blueprint','owner'):
            self.items[i.owner_id].append(i)
            if i.is_market_listed:self.listings.append(i)
        self.merchants=list(filter_stock(world_id, ItemBluePrint.objects.filter(merchant=True)))
        self.release_armors = [bp for bp in self.merchants if bp.kind == 'armor' and bp.catalog_key in RELEASE_GEAR]
        from .crafting import valid_recipe
        self.recipe_inputs = defaultdict(list)
        for recipe in CraftRecipe.objects.filter(enabled=True).select_related('output'):
            if valid_recipe(recipe):
                for ingredient in recipe.ingredients:
                    self.recipe_inputs[ingredient['blueprint']].append((recipe, ingredient['count']))
        self.history=defaultdict(dict);self._need={};self._value={};self._ceil={}
        for row in MarketTrade.objects.filter(seller__world_id__in=worlds,buyer__world_id__in=worlds,created_at__gte=self.now-timedelta(days=7),rarity__isnull=False,quantity__gt=0).order_by('-created_at','-pk').values('blueprint_id','rarity','upgrade_level','buyer__user_id','price','quantity')[:2000]:
            h=self.history[(row['blueprint_id'],row['rarity'],row['upgrade_level'])]
            if len(h)<20:h.setdefault(row['buyer__user_id'],row['price']/row['quantity'])
    def value(self,p,i):
        b=i.blueprint if isinstance(i,OwnedItem) else i
        key=(p.pk,b.pk,i.rarity if isinstance(i,OwnedItem) else 0,i.upgrade_level if isinstance(i,OwnedItem) else 0)
        if key not in self._value:self._value[key]=score(p,i)
        return self._value[key]
    def need(self,p,i):
        key=(p.pk,i.blueprint_id,i.rarity,i.upgrade_level)
        if key not in self._need:self._need[key]=self._need_for(p,i)
        return self._need[key]
    def _need_for(self,p,i):
        b=i.blueprint
        if not usable(p,b):return 0
        held=[x for x in self.items[p.pk] if not x.is_market_listed]
        if b.equippable:
            if b.kind in {'amulet','ring'}:
                held_jewelry = [x for x in self.items[p.pk] if x.blueprint.kind in {'amulet','ring'} and usable(p, x.blueprint)]
                if _is_jewelry_set_item(b) or any(_is_jewelry_set_item(x) for x in held_jewelry):
                    _, before_score = best_jewelry_loadout(p, held_jewelry)
                    _, after_score = best_jewelry_loadout(p, held_jewelry + [i])
                    same_kind_count = sum(1 for x in held_jewelry if x.blueprint.kind == b.kind)
                    slots = 2 if b.kind == 'ring' else 1
                    if same_kind_count < slots:
                        return int(after_score > before_score)
                    return int(after_score - before_score >= max(5, before_score // 20))
            values=sorted((self.value(p,x) for x in self.items[p.pk] if x.blueprint.kind==b.kind and usable(p,x.blueprint)),reverse=True)
            slots=2 if b.kind=='ring' else 1
            if b.kind != 'weapon' and len(values) < slots:
                return int(self.value(p, i) > 0)
            current=values[slots-1] if len(values)>=slots else fists(p) if b.kind=='weapon' else 0
            return int(self.value(p,i)-current>=max(5,current//20))
        if b.kind=='consumable':
            from .consumables import potential
            amounts = potential(p, b)
            magic = bool(p.magic_skill or p.prepared_magic_id)
            targets = (1 + (p.current_health < p.max_health * 3 // 4),
                       1 + (p.current_energy < 30),
                       int(magic) + (magic and p.current_mana < p.max_mana * 3 // 4))
            stocked = [0, 0, 0]
            for owned in held:
                if owned.blueprint.kind == 'consumable':
                    for resource, amount in enumerate(potential(p, owned.blueprint)):
                        if amount > 0:
                            stocked[resource] += owned.quantity
            return max((max(0, targets[r] - stocked[r]) for r, amount in enumerate(amounts) if amount > 0),
                       default=0)
        if b.kind=='ammo':
            weapon=next((x for x in held if x.is_equipped and x.equipped_slot=='weapon'),None)
            kind='arrow' if weapon and weapon.blueprint.weapon_type=='bow' else 'bolt' if weapon and weapon.blueprint.weapon_type=='crossbow' else None
            if kind and b.original_stats.get('ammo_type')==kind:return max(0,10-sum(x.quantity for x in held if x.blueprint.kind=='ammo' and x.blueprint.original_stats.get('ammo_type')==kind))
        if b.catalog_key=='rune-dust' and any(x.is_equipped and x.upgrade_level<3 for x in held):return max(0,10-sum(x.quantity for x in held if x.blueprint_id==b.pk))
        if b.kind=='material':
            from .crafting import wants_restorative
            def interested(r):
                return wants_restorative(p, r.output, held) or (r.output.kind=='weapon' and not any(x.blueprint_id==r.output_id for x in held) and not any(x.is_equipped and x.blueprint.kind=='weapon' and self.value(p,x)>=self.value(p,r.output) for x in held))
            counts = [count for r, count in self.recipe_inputs[b.pk]
                      if p.level >= r.level and getattr(p, r.discipline + '_skill') >= r.skill and interested(r)]
            return max(0,max(counts,default=0)-sum(x.quantity for x in held if x.blueprint_id==b.pk))
        return 0
    def ceiling(self,p,i):
        b=i.blueprint;key=(p.pk,b.pk,i.rarity,i.upgrade_level)
        if key not in self._ceil:
            from .consumables import potential
            offered = potential(p, b) if b.kind == 'consumable' else ()
            # Recipe ingredients can be bought from the workshop even when the
            # item is absent from the ordinary merchant's catalogue.
            prices = [b.base_value] if b.tradeable and b.base_value > 0 and b.pk in self.recipe_inputs else []
            for other in self.merchants:
                if other.kind!=b.kind or not usable(p,other):continue
                equivalent=(b.equippable and self.value(p,other)>=self.value(p,i)) or other.pk==b.pk
                if b.kind == 'weapon' and b.weapon_type != other.weapon_type:
                    equivalent = equivalent and {b.weapon_type, other.weapon_type} <= {'onehand', 'twohand'}
                if b.kind == 'consumable':
                    equivalent = all(available >= needed for available, needed in
                                     zip(potential(p, other), offered))
                if equivalent:prices.append(other.base_value)
            self._ceil[key]=min(prices) if prices else None
        return self._ceil[key]

    def unit_budget(self, buyer, item, quantity):
        budget = max(0, buyer.ore_balance - 20) // quantity
        ceiling = self.ceiling(buyer, item)
        if ceiling is None:
            return budget
        discount = round(ceiling * .95)
        if item.blueprint_id in self.recipe_inputs:
            discount = min(discount, ceiling - 1)
        return min(budget, discount)

    @staticmethod
    def anchor(item):
        return max(1, round(item.blueprint.base_value * (1 + .18 * item.rarity + .08 * item.upgrade_level)))

    def can_buy(self, buyer, item):
        if item.quantity < 1 or buyer.user_id == item.owner.user_id or self.need(buyer, item) < item.quantity:
            return False
        price_limit = min(self.unit_budget(buyer, item, item.quantity), round(self.anchor(item) * 1.45))
        return 0 < (item.market_price or 0) <= price_limit * item.quantity

    @staticmethod
    def comparable(a,b):
        if a.blueprint.kind!=b.blueprint.kind:return False
        if not a.blueprint.equippable:return a.blueprint_id==b.blueprint_id
        if a.blueprint_id==b.blueprint_id and a.rarity==b.rarity and a.upgrade_level==b.upgrade_level:return True
        if a.blueprint.kind=='weapon' and a.blueprint.weapon_type!=b.blueprint.weapon_type:return False
        x=sum(a.effective_stats.values());y=sum(b.effective_stats.values())
        return min(x,y)>=max(x,y)*.85
    def quote(self,seller,i, *, quantity=None):
        quantity = i.quantity if quantity is None else quantity
        b=i.blueprint;floor=max(1,b.base_value//2+1);budgets=[]
        for p in self.people:
            if p.user_id==seller.user_id or self.need(p,i)<quantity:continue
            budget=self.unit_budget(p,i,quantity)
            if budget>=floor:budgets.append(budget)
        supply=sum(x.quantity for x in self.listings if x.pk!=i.pk and self.comparable(x,i))
        history=self.history[(b.pk,i.rarity,i.upgrade_level)]
        if not budgets or floor*quantity>1_000_000:return Quote(0,len(budgets),supply,len(history))
        anchor=self.anchor(i)
        prior=max(anchor*.65,min(anchor*1.45,median(history.values()) if history else anchor))
        pressure=max(-.4,min(.3,(len(budgets)+len(history)*.5-supply*.8)/max(2,len(budgets)+len(history)*.5)))
        price=min(round(prior*(1+pressure*.25)),sorted(budgets)[len(budgets)//2])
        return Quote(min(1_000_000,max(floor,price)*quantity),len(budgets),supply,len(history))

def state(world_id,fresh=False):
    key=(connection.alias,str(connection.settings_dict['NAME']),world_id);old=_cache.get(key)
    if not fresh and not connection.in_atomic_block and old and abs((timezone.now()-old.now).total_seconds())<15:return old
    result=MarketState(world_id)
    if not connection.in_atomic_block:
        if len(_cache)>8:_cache.clear()
        _cache[key]=result
    return result

def sale_lot(market, seller, item, *, allow_split=True, reserve=0):
    can_split = allow_split and item.blueprint.stackable and item.blueprint.kind in {'material', 'consumable'}
    available = item.quantity - reserve
    if available <= 0 or (reserve and not can_split):
        return item.quantity, Quote(0, 0, 0, 0)
    quote = market.quote(seller, item, quantity=available)
    if quote.price or not can_split:
        return available, quote
    # Small lots meet a buyer's shortfall without clearing out the seller's reserve.
    for quantity in range(min(2, available - 1), 0, -1):
        quote = market.quote(seller, item, quantity=quantity)
        if quote.price:
            return quantity, quote
    return item.quantity, quote


def sale_offer(p,items,reserved=(),market=None,*,craft_reserves=None):
    from .crafting import reserved_ingredient_stacks

    market=market or state(p.world_id);keep=retention(p,items,reserved)
    reserves = restorative_reserves(p, items)
    craft_stacks = reserved_ingredient_stacks(items, craft_reserves)
    own=[i for i in items if i.is_market_listed]
    if len(own)>=3:return None
    choices=[]
    for i in items:
        if (i.is_market_listed or i.is_equipped or i.is_protected or i.pk == p.prepared_magic_id
                or i.blueprint_id in reserved or not i.blueprint.tradeable or i.blueprint.base_value <= 0):
            continue
        if i.pk in keep and i.pk not in reserves:
            continue
        if any(x.blueprint_id==i.blueprint_id and x.rarity==i.rarity and x.upgrade_level==i.upgrade_level for x in own):continue
        quantity, quote = sale_lot(market, p, i, allow_split=len(items) < 12,
                                   reserve=max(craft_stacks.get(i.pk, 0), int(i.pk in reserves)))
        if quote.price and quote.supply < max(2, quote.buyers):
            choices.append((quote.price - i.blueprint.base_value * quantity // 2, -i.pk, (i, quantity, quote)))
    return max(choices, key=lambda choice: choice[:2])[-1] if choices else None


def sale_candidate(p,items,reserved=(),market=None,*,craft_reserves=None):
    offer = sale_offer(p, items, reserved, market, craft_reserves=craft_reserves)
    return offer[0] if offer else None
