from .barrier import region_ids,source_games,region,joined
from .text_search import literal_pattern
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET
from .worlds import current_world
from .realms import camps as realm_camps,open_worlds
from uuid import uuid4
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse
from django.db import transaction
from django.db.models import Count, Sum, Avg
from .locations import LOCATIONS, BY_KEY
from .models import MarketTrade
from .game_logic import refresh_player
from .models import ItemBluePrint, PlayerProfile, OwnedItem
from .game_logic import (
    BESTIARY, WEAPON_SKILLS,
    buy_item_from_npc,
    delist_item_from_market,
    equip_item,
    use_item,
    execute_hunt,
    sell_item_from_npc,
    start_mining,
    claim_ore_reward,
    buy_item_on_market,
    list_item_on_market,
    train_attribute,
    unequip_item,
)
from django.shortcuts import render, redirect, get_object_or_404


@login_required
def mine_view(request):
    profile = request.user.playerprofile
    refresh_player(profile)
    location = current_location(request, profile, "old_mine", "mine_page")
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "mine":
            report_action(request, start_mining(profile, 15))
            return redirect(request.get_full_path())
        elif action == "claim":
            report_action(request, claim_ore_reward(profile))
            return redirect(request.get_full_path())
    return render(
        request, "characters/mine.html", {"profile": profile, "location": location}
    )


@login_required
def hunt_view(request):
    profile = request.user.playerprofile
    refresh_player(profile)
    location = current_location(request, profile, "forest", "hunt_page")
    from .world_events import reward_snapshot
    from .world_events import reward_rates
    from .regional_events import context as event_context
    rates=reward_rates();regional=event_context(profile)
    available = {key: {**BESTIARY[key], "current_reward":reward_snapshot(0,BESTIARY[key]["exp_reward"],rates=rates,profile=profile,activity="hunt",target=key,regional_context=regional)[1]} for key in location.monsters}
    from .combat_preparation import hunt_preparation
    preparation=hunt_preparation(profile,available)
    for key,row in available.items():row['preparation']=preparation['forecasts'][key]
    combat_log = request.session.pop("combat_log", None)
    if request.method == "POST":
        monster = request.POST.get("monster_key")
        if monster not in available:
            messages.error(request, "Nie ma tutaj takiego przeciwnika.")
            return redirect(request.get_full_path())
        combat_log = execute_hunt(profile, monster, location.key, request.POST.get("request_key"))
        if combat_log is False:
            current=hunt_preparation(profile,available)
            messages.error(request,current['blocks'][0]['text'] if current['blocks'] else "Nie udało się rozliczyć walki. Odśwież teren i wybierz cel ponownie.")
            combat_log = None
        request.session["combat_log"] = combat_log
        return redirect(request.get_full_path())
    return render(
        request,
        "characters/hunt.html",
        {
            "profile": profile,
            "combat_log": combat_log,
            "preparation":preparation,
            "request_key": uuid4(),
            "BESTIARY": available,
            "location": location,
        },
    )


@login_required
def market_view(request):
    profile = request.user.playerprofile
    refresh_player(profile)
    location = current_location(request, profile, "old_camp", "market_page")
    if request.method == "POST":
        action = request.POST.get("action")
        unavailable = "Oferta już nie jest dostępna. Sprawdź aktualne oferty na targu."
        if action == "list":
            sell_item_id = request.POST.get("sell_item_id")
            price = request.POST.get("item_price")
            if not price:
                return redirect(request.get_full_path())
            sell_item = get_object_or_404(
                OwnedItem, pk=positive_id(sell_item_id), owner=profile
            )
            try:
                item_price = int(price)
            except (ValueError, TypeError):
                messages.error(request, "Podaj cenę w całych bryłkach rudy.")
                return redirect(request.get_full_path())
            if item_price <= 0:
                return redirect(request.get_full_path())
            report_action(request, list_item_on_market(profile, sell_item, item_price))
            return redirect(request.get_full_path())
        if action == "buy":
            from .market_availability import listings_in

            buy_item_id = request.POST.get("buy_item_id")
            owned_item = listings_in(region_ids(profile.world_id)).filter(pk=positive_id(buy_item_id)).first()
            if owned_item is None:
                messages.error(request, unavailable)
                return redirect(request.get_full_path())
            try:expected_price=int(request.POST.get('expected_price',''))
            except (TypeError,ValueError):expected_price=0
            if expected_price <= 0:
                messages.error(request,'Odśwież ofertę i potwierdź jej aktualną cenę.')
            else:
                success = buy_item_on_market(profile, owned_item, expected_price)
                if not success and not owned_item.is_market_listed:
                    messages.error(request, unavailable)
                elif not success and owned_item.market_price != expected_price:
                    messages.error(request,'Oferta lub jej cena zmieniła się. Odśwież targ i potwierdź aktualną ofertę.')
                else:
                    report_action(request, success)
            return redirect(request.get_full_path())
        if action in {"reprice", "delist"}:
            id_field = "item" if action == "reprice" else "delist_item_id"
            item = OwnedItem.objects.filter(
                pk=positive_id(request.POST.get(id_field)), owner=profile, is_market_listed=True,
            ).first()
            if item is None:
                messages.error(request, unavailable)
                return redirect(request.get_full_path())
            if action == "reprice":
                from .market_policy import reprice_listing

                try:
                    price = int(request.POST.get("price"))
                    expected = int(request.POST.get("expected"))
                except (TypeError, ValueError):
                    price = expected = 0
                success = reprice_listing(profile, item, price, expected)
            else:
                success = delist_item_from_market(profile, item)
            if not success and (not item.is_market_listed or item.owner_id != profile.pk):
                messages.error(request, unavailable)
            else:
                report_action(request, success)
            return redirect(request.get_full_path())
    from .market_browse import browse_market
    return render(request, "characters/market.html", {"profile": profile, "location": location, **browse_market(profile, request.GET)})


@login_required
def inventory_view(request):
    profile = request.user.playerprofile
    refresh_player(profile)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "protect":
            from .equipment import set_item_protection
            state = request.POST.get('protected')
            report_action(request, state in {'0','1'} and set_item_protection(profile, positive_id(request.POST.get('item_id')), state == '1'))
            return redirect(request.get_full_path())
        if action in {"improve","salvage"}:
            from .enhancements import improve_item,salvage_item
            item_id=positive_id(request.POST.get('item_id'))
            try:expected=int(request.POST.get('expected_level','-1'))
            except (TypeError,ValueError):expected=-1
            result=improve_item(profile,item_id,expected,request.POST.get('request_key')) if action=='improve' else salvage_item(profile,item_id,request.POST.get('request_key'))
            report_action(request,result)
            return redirect('inventory_page')
        if action == "use":
            item = get_object_or_404(OwnedItem, pk=positive_id(request.POST.get("item_id")), owner=profile)
            report_action(request, use_item(profile,item))
            return redirect(request.get_full_path())
        if action == "equip":
            item_id = request.POST.get("item_id")
            item = get_object_or_404(OwnedItem, pk=positive_id(item_id), owner=profile)
            report_action(request, equip_item(profile, item, request.POST.get('slot') or None))
            return redirect(request.get_full_path())
        if action == "unequip":
            item_id = request.POST.get("item_id")
            item = get_object_or_404(OwnedItem, pk=positive_id(item_id), owner=profile)
            report_action(request, unequip_item(profile, item))
            return redirect(request.get_full_path())
    player_inventory = OwnedItem.objects.filter(owner=profile,is_equipped=False, is_market_listed=False).select_related("blueprint")
    from django.core.paginator import Paginator
    from .enhancements import QUALITY_RANKS, FORGE_STEPS
    query=request.GET.get('q','').strip()[:100]
    kind=request.GET.get('kind','')
    quality=request.GET.get('quality','')
    if query:player_inventory=player_inventory.filter(blueprint__name__iregex=literal_pattern(query))
    if kind in dict(ItemBluePrint._meta.get_field('kind').choices):player_inventory=player_inventory.filter(blueprint__kind=kind)
    quality_keys=[rank['key'] for rank in QUALITY_RANKS]
    if quality in quality_keys:
        rank=quality_keys.index(quality)
        player_inventory=player_inventory.filter(rarity=rank)
    player_inventory=Paginator(player_inventory.order_by("blueprint__kind","blueprint__name","pk"),24).get_page(request.GET.get("page"))
    equipped_weapon = OwnedItem.objects.filter(owner=profile, is_equipped=True, equipped_slot="weapon").first()
    from .enhancements import QUALITY_RANKS, FORGE_STEPS
    from .equipment import jewelry_set_summary
    equipped_items = list(profile.inventory.filter(is_equipped=True).select_related("blueprint"))
    return render(
        request,
        "characters/inventory.html",
        {
            "profile": profile,
            "player_inventory": player_inventory,
            "equipped_weapon": equipped_weapon,
            "quality_ranks":FORGE_STEPS,
            "all_quality_ranks":QUALITY_RANKS,"query":query,"kind":kind,"quality":quality,
            "item_kinds":[(k,ItemBluePrint(kind=k).kind_name) for k,_ in ItemBluePrint._meta.get_field("kind").choices],
            "request_key":uuid4(),
            "dust_count":profile.inventory.filter(blueprint__catalog_key="rune-dust",is_market_listed=False).aggregate(total=Sum("quantity"))["total"] or 0,
            "equipped_items": equipped_items,
            "active_jewelry_sets": jewelry_set_summary(equipped_items),
            "battles": profile.battles.all()[:10],
        },
    )


@login_required
@require_GET
def equipment_comparison_view(request, item_id):
    from .equipment import compare_equipment
    profile = request.user.playerprofile
    item = get_object_or_404(OwnedItem.objects.select_related('blueprint'), pk=item_id, owner=profile)
    comparison = compare_equipment(profile, item, request.GET.get('slot'))
    if comparison is None:
        raise Http404('Nieprawidłowy slot rynsztunku.')
    return render(request, 'characters/equipment_comparison.html', {'profile':profile, 'owned':item, 'comparison':comparison})


@login_required
def shop_view(request):
    profile = request.user.playerprofile
    refresh_player(profile)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "buy":
            item_id = request.POST.get("buy_item_id")
            item = get_object_or_404(ItemBluePrint, pk=positive_id(item_id))
            try:quantity=int(request.POST.get('quantity','1'))
            except (ValueError,TypeError):quantity=0
            report_action(request, buy_item_from_npc(profile, item,quantity))
            return redirect(request.get_full_path())
        if action == "sell":
            item_id = request.POST.get("sell_item_id")
            item = get_object_or_404(OwnedItem, pk=positive_id(item_id), owner=profile)
            report_action(request, sell_item_from_npc(profile, item))
            return redirect(request.get_full_path())
    from .merchant_browse import merchant_context
    return render(request,"characters/shop.html",{"profile":profile,**merchant_context(profile,request.GET)})


@login_required
def train_view(request):
    profile = request.user.playerprofile
    refresh_player(profile)
    location = current_location(request, profile, "new_camp", "train_page")
    if request.method == "POST":
        try:count=int(request.POST.get("count",1))
        except (TypeError,ValueError):count=0
        report_action(request, train_attribute(profile,request.POST.get("attribute"),count))
        return redirect(request.get_full_path())
    return render(request, "characters/train.html", {"profile": profile, "location": location, "attributes": [("strength", "Siła", profile.strength), ("dexterity", "Zręczność", profile.dexterity), ("mana", "Mana", profile.mana)], "weapon_skills":[{'key':key,'label':label,'value':getattr(profile,key),'remaining':max(0,100-getattr(profile,key))} for key,label in WEAPON_SKILLS.items()]})


def positive_id(value):
    try:
        result = int(value)
    except (TypeError, ValueError):
        raise Http404("Nieprawidłowy przedmiot")
    if not 0 < result <= 9223372036854775807:
        raise Http404("Nieprawidłowy przedmiot")
    return result


def report_action(request, success):
    if success:
        messages.success(request, "Działanie zakończone.")
    else:
        messages.error(
            request,
            "Nie możesz teraz wykonać tej czynności. Sprawdź rudę, energię i wymagania.",
        )


def current_location(request, profile, default, route):
    if region(profile).universe=="GOTHIC_II":
        default={"old_mine":"k2_quarry","forest":"k2_fields","exchange":"k2_fields","old_camp":"k2_market","new_camp":"k2_onar","crawler_nest":"k2_bandit_boss"}.get(default,default)
    key = request.GET.get("location", default)
    location = BY_KEY.get(key)
    if location is None or location.route != route:
        raise Http404("Nieznana lokacja")
    if not location.accessible(profile):
        raise PermissionDenied(
            "Ta lokacja wymaga wyższego poziomu, właściwego obozu lub rangi."
        )
    return location


def register_view(request):
    if request.user.is_authenticated:
        return redirect("locations_page")
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user = form.save()
            user.characters.filter(world=current_world()).update(is_draft=True)
        login(request, user)
        return redirect("characters_page")
    from .public_chronicle import public_chronicle
    return render(request, "registration/register.html", {"form": form, "chronicle": public_chronicle()})


@login_required
def locations_view(request):
    profile = request.user.playerprofile
    refresh_player(profile)
    if request.method == "POST":
        camp = request.POST.get("camp")
        from .game_logic import choose_camp
        from .story_gates import missing
        blockers=missing(profile)
        if blockers:messages.error(request,"Najpierw ukończ i odbierz: "+", ".join(row["title"] for row in blockers))
        else:report_action(request, choose_camp(profile, camp))
        return redirect("locations_page")
    from .jarkendar import unlocked as jarkendar_unlocked
    portal_open=jarkendar_unlocked(profile)
    from .world_releases import RELEASES
    release_titles = {key: title for key, _, title, *_ in RELEASES}
    visited = region(profile)
    worlds_joined = joined(profile.world_id)
    cards = []
    for loc in LOCATIONS:
        if loc.universe != visited.universe or loc.post_barrier and not worlds_joined:
            continue
        cards.append({"location": loc, "unlocked": loc.accessible(profile),
                      "rank_requirement": loc.rank_requirement(profile),
                      "release_needed": release_titles.get(loc.missing_release(profile))})
    area=request.GET.get("area","all")
    if area=="jarkendar":cards=[c for c in cards if c["location"].requires_portal or c["location"].key=="jark_portal"]
    elif area=="khorinis":cards=[c for c in cards if not c["location"].requires_portal and c["location"].key!="jark_portal" and c["location"].required_story!="nk-sailing"]
    elif area=="irdorath":cards=[c for c in cards if c["location"].required_story=="nk-sailing"]
    availability = request.GET.get("availability", "all")
    activity = request.GET.get("activity", "all")
    try:
        max_level = max(0, min(1000, int(request.GET.get("level", 1000))))
    except (ValueError, TypeError):
        max_level = 1000
    edition = request.GET.get("edition", str(region(profile).edition))
    cards = [card for card in cards if card["location"].level <= max_level
             and (availability == "all" or card["unlocked"] == (availability == "open"))
             and (activity == "all" or card["location"].route == activity)
             and edition == str(region(profile).edition)]
    from .player_journey import journey
    next_steps=journey(profile)
    from .story_gates import missing
    from .community import activity_rows
    recent_activity=activity_rows(limit=5)
    from .factions import recruitment_choices
    return render(
        request,
        "characters/locations.html",
        {
            "profile": profile,
            "cards": cards,
            "jarkendar_open":portal_open,
            "worlds_joined":joined(profile.world_id),
            "journey":next_steps,
            "camp_choices":recruitment_choices(profile),
            "membership_missing":missing(profile) if profile.camp=="NONE" else [],
            "recent_activity":recent_activity,
            "population": PlayerProfile.objects.filter(
                world=current_world(),is_bot=True, user__is_active=True
            )
            .values("bot_role")
            .annotate(total=Count("pk")),
        },
    )


@user_passes_test(lambda user: user.is_active and user.is_staff)
def market_monitor_view(request):
    from .models import BotDecision

    decisions = BotDecision.objects.filter(profile__world=current_world())
    if request.GET.get("format") == "bots-csv":
        import csv
        import json

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="bot-decisions.csv"'
        writer = csv.writer(response)
        writer.writerow([
            "decision_id", "timestamp_utc", "schema_version", "profile_id",
            "role", "action", "target_id", "success", "ore_delta",
            "energy_delta", "health_delta", "premium_delta", "observation_json", "policy_version", "reason", "experience_delta",
        ])
        for decision in decisions.iterator():
            writer.writerow([
                decision.pk, decision.created_at.isoformat(), decision.schema_version,
                decision.profile_id, decision.role, decision.action, decision.target_id,
                decision.success, decision.ore_delta, decision.energy_delta, decision.health_delta, decision.premium_delta,
                json.dumps(decision.observation, sort_keys=True), decision.policy_version, decision.reason, decision.experience_delta,
            ])
        return response
    trades = MarketTrade.objects.filter(seller__world_id__in=region_ids(current_world())).select_related(
        "blueprint", "seller__user", "buyer__user"
    )
    if request.GET.get("format") == "csv":
        import csv

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="market-trades.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "trade_id",
                "timestamp_utc",
                "blueprint_id",
                "seller_id",
                "buyer_id",
                "seller_is_bot",
                "buyer_is_bot",
                "price",
            ]
        )
        for trade in trades.iterator():
            writer.writerow(
                [
                    trade.pk,
                    trade.created_at.isoformat(),
                    trade.blueprint_id,
                    trade.seller_id,
                    trade.buyer_id,
                    trade.seller.is_bot,
                    trade.buyer.is_bot,
                    trade.price,
                ]
            )
        return response
    from .market_policy import market_effectiveness
    effectiveness=market_effectiveness(current_world())
    summary = trades.aggregate(
        count=Count("id"), volume=Sum("price"), average=Avg("price")
    )
    return render(
        request,
        "characters/market_monitor.html",
        {
            "summary": summary, "effectiveness":effectiveness,"trades": trades[:100],
            "bot_summary": decisions.values("role", "action", "success")
                .annotate(count=Count("id"), ore_delta=Sum("ore_delta"))
                .order_by("role", "action", "success"),
            "decisions": decisions[:50],
        },
    )


@login_required
def boss_view(request):
    from datetime import timedelta
    from django.utils import timezone
    from .bosses import BOSSES
    from .models import BossAttempt
    from .game_logic import execute_boss

    profile = request.user.playerprofile
    refresh_player(profile)
    location = current_location(request, profile, "crawler_nest", "boss_page")
    boss = BOSSES[location.key]
    from .world_events import reward_snapshot
    current_ore,current_xp,_,_ = reward_snapshot(boss.ore,boss.experience,profile=profile,activity="boss",target=boss.key)
    from .bosses import MECHANICS
    from .finale import finale_ready
    if request.method == "POST":
        attempt = execute_boss(profile, boss.key, request.POST.get("request_key"))
        if attempt is False:
            messages.error(
                request,
                "Wyprawa niemożliwa. Sprawdź energię, pracę w kopalni i czas do kolejnej próby.",
            )
        else:
            messages.success(request, "Zapisano raport wyprawy.")
        return redirect(request.get_full_path())
    last = BossAttempt.objects.filter(profile=profile, boss_key=boss.key).first()
    next_attempt = (
        last.created_at + timedelta(minutes=boss.cooldown_minutes) if last else None
    )
    waiting = next_attempt is not None and timezone.now() < next_attempt
    from .combat_preparation import hunt_preparation
    preparation=hunt_preparation(profile,{boss.key:boss.monster},energy_cost=boss.energy_cost)
    return render(
        request,
        "characters/boss.html",
        {
            "profile": profile,
            "location": location,
            "boss": boss,
            "preparation":preparation,"forecast":preparation["forecasts"][boss.key],
            "mechanics": MECHANICS[boss.key],
            "current_ore":current_ore,"current_xp":current_xp,
            "finale_gate": boss.key == "sleeper_sanctum" and not finale_ready(profile),
            "request_key": uuid4(),
            "last_attempt": last,
            "next_attempt": next_attempt if waiting else None,
            "can_fight": (boss.key != "sleeper_sanctum" or finale_ready(profile)) and not waiting
            and not profile.is_busy
            and profile.current_energy >= boss.energy_cost
            and profile.current_health >= 10 and not preparation["blocks"],
        },
    )


def credits_view(request):
    import json
    from django.conf import settings
    from .gothic_assets import MANIFEST_PATH

    return render(request, "characters/credits.html", {
        "assets": json.loads(MANIFEST_PATH.read_text(encoding="utf-8")).values(),
        "source_url": settings.ORE_PUBLIC_SOURCE_URL,
    })


@login_required
def bestiary_view(request):
    from django.core.paginator import Paginator
    query = request.GET.get("q", "").strip()[:100]
    entries = []
    for key, monster in sorted(BESTIARY.items(), key=lambda entry: (entry[1]["level"], entry[1]["nazwa"])):
        if query.casefold() not in monster["nazwa"].casefold():
            continue
        habitats = [loc for loc in LOCATIONS if key in loc.monsters and loc.universe==region(request.user.playerprofile).universe]
        if not habitats:continue
        entries.append({"key": key, "monster": monster, "habitats": habitats})
    return render(request, "characters/bestiary.html", {
        "page": Paginator(entries, 12).get_page(request.GET.get("page")),
        "query": query, "total": len(BESTIARY),
    })


@login_required
def camp_view(request):
    from .camp_progression import rank_cards, accept_camp_quest, abandon_camp_quest, promote_in_camp, CAMP_PATHS
    profile = request.user.playerprofile
    refresh_player(profile)
    if request.method == "POST":
        from .faction_choice import choose
        if request.POST.get("action")=="choose_faction":
            report_action(request,choose(profile,request.POST.get("faction")))
            return redirect("camp_page")
        actions = {"accept": accept_camp_quest, "abandon": abandon_camp_quest, "promote": promote_in_camp}
        action = actions.get(request.POST.get("action"))
        report_action(request, action(profile, request.POST.get("rank")) if action else False)
        return redirect("camp_page")
    from .realms import camps as realm_camps
    camp_choices=[(key,name) for key,name in PlayerProfile.CAMP_LIST if key in realm_camps(profile.world)]
    camps = dict(camp_choices)
    selected = request.GET.get("camp", profile.camp if profile.camp != "NONE" else realm_camps(profile.world)[0])
    if selected not in camps or selected == "NONE":
        raise Http404("Nieznany obóz")
    from .factions import FACTIONS,RANK_NAMES,membership
    from .camp_progression import promotion_parents
    from .faction_choice import card as choice_card
    from .faction_advancement import cards as advanced_cards,current_tier
    member=membership(profile)
    cards=rank_cards(profile,selected)
    if member:
        cards.sort(key=lambda card:0 if card["quest"] and card["quest"].promoted_at is None else 1 if profile.guild in promotion_parents(profile,card["rank"]) else 2 if card["current"] else 3)
    faction_paths=[{"key":key,"name":name,"basic":RANK_NAMES[key][:4],"advanced":RANK_NAMES[key][4:]} for key,name in FACTIONS] if member or joined(profile.world_id) else []
    return render(request, "characters/camp.html", {
        "faction_paths":faction_paths,"membership":member,"brotherhood":choice_card(profile),"advanced_cards":advanced_cards(profile),"advanced_path_open":current_tier(profile)>=3 and not profile.camp_quests.filter(promoted_at__isnull=True).exclude(rank_key__startswith="ADV_").exists(),
        "profile": profile, "cards": cards,
        "selected": selected, "camp_name": camps[selected], "paths": CAMP_PATHS[selected],
        "camps": camp_choices,
    })


@login_required
def adventures_view(request):
    from django.utils import timezone
    from .economy import start_adventure, claim_adventure
    profile = request.user.playerprofile
    refresh_player(profile)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "start":
            result = start_adventure(profile, positive_id(request.POST.get("template")))
        elif action == "claim":
            result = claim_adventure(profile, positive_id(request.POST.get("run")))
        else:
            result = False
        report_action(request, result)
        return redirect(request.get_full_path())
    from .adventure_browse import adventure_context
    context=adventure_context(profile,request.GET)
    return render(request, "characters/adventures.html", {"profile":profile,**context,"ready":context['run'] and timezone.now()>=context['run'].ends_at,"history":profile.adventures.filter(claimed_at__isnull=False).select_related('template')[:10]})


@login_required
def itemshop_view(request):
    from uuid import uuid4
    from .models import StoreProduct
    from .economy import purchase_product
    profile = request.user.playerprofile
    refresh_player(profile)
    if request.method == "POST":
        report_action(request, purchase_product(profile, positive_id(request.POST.get("product")), request.POST.get("request_key")))
        return redirect("itemshop_page")
    from .economic_ledger import refills_remaining
    energy_left = refills_remaining(profile)
    from .itemshop_rules import unavailable_reason,remaining
    limits=remaining(profile)
    from django.db.models import Q
    offers=StoreProduct.objects.filter(enabled=True).filter(Q(blueprint__isnull=True)|Q(blueprint__source_game__in=source_games(profile))).select_related('blueprint')
    products=[]
    for product in offers:
        reason=unavailable_reason(profile,product,energy_left,limits)
        products.append({'product':product,'available':not reason,'unavailable_reason':reason,'request_key':uuid4()})
    return render(request, "characters/itemshop.html", {"energy_refills_left": energy_left,"profile": profile, "products": products, "entries": profile.premium_entries.all()[:15]})


def events_view(request):
    from django.utils import timezone
    from .models import WorldEvent
    from .world_events import active_events
    from .barrier import region_ids
    from .regional_events import context,REGIONS,actions
    from .world_releases import release_cards
    p=request.user.playerprofile if request.user.is_authenticated else None
    world=p.world if p else current_world()
    ids=region_ids(world)
    now=timezone.now();regional=context(p) if p else None
    rows=list(active_events(now,world_ids=ids,include_regional=True))
    # Identical pre-merge holiday records are one announcement after joining.
    unique={}
    for e in rows:
        if not e.region:unique.setdefault((e.name,e.starts_at,e.ends_at,e.ore_percent,e.experience_percent,e.premium_bonus),e)
    local=[{'event':e,'region':REGIONS.get(e.region,e.region),'actions':actions(e,p) if p else []} for e in rows if e.region and p and e in (regional or {}).get('events',[])]
    future_rows=WorldEvent.objects.filter(world_id__in=ids,enabled=True,region='',starts_at__gt=now).order_by('starts_at','pk')[:16]
    future_unique={}
    for e in future_rows:future_unique.setdefault((e.name,e.starts_at,e.ends_at),e)
    future=list(future_unique.values())[:6]
    from .regional_events import eligible
    upcoming_local=[{'event':e,'region':REGIONS.get(e.region,e.region)} for e in WorldEvent.objects.filter(world_id__in=ids,enabled=True,starts_at__gt=now).exclude(region='').order_by('starts_at','pk')[:16] if p and eligible(p,e)][:8]
    from .event_narratives import stage_for
    release_rows=release_cards(world)
    stage=stage_for(world.universe,{r['key'] for r in release_rows if r['available']})
    return render(request,"characters/events.html",{'calendar_stage':stage,'active':list(unique.values()),'upcoming':future,'regional_events':local,'regional_upcoming':upcoming_local,'regional_budget':regional,'releases':release_rows})


@login_required
def rankings_view(request):
    from django.core.paginator import Paginator
    populations = {"all": "Wszyscy", "humans": "Gracze", "bots": "Boty"}
    population = request.GET.get("population", "all")
    camp = request.GET.get("camp", "")
    camps = [(key, name) for key, name in PlayerProfile.CAMP_LIST if key in realm_camps(current_world())]
    from .factions import FACTIONS
    from .models import FactionSuccession
    successor=FactionSuccession.objects.filter(race__colony_id__in=region_ids(current_world())).exists()
    if successor:camps=list(FACTIONS)
    elif joined(current_world()):camps=PlayerProfile.CAMP_LIST[1:]
    if population not in populations or camp not in {"", *(key for key, _ in camps)}:
        raise Http404("Nieznany ranking")
    profiles = PlayerProfile.objects.filter(world_id__in=region_ids(current_world()),is_draft=False,user__is_active=True, user__is_staff=False).select_related("user","faction_membership__rank_progress")
    if population != "all":
        profiles = profiles.filter(is_bot=population == "bots")
    grouping="faction_membership__faction" if successor else "camp"
    totals = {row[grouping]: row for row in profiles.values(grouping).annotate(players=Count("pk"), experience=Sum("experience"), average=Avg("level"))}
    camp_ranking = sorted([{"key": key, "name": name, **totals.get(key, {"players": 0, "experience": 0, "average": 0})} for key, name in camps], key=lambda row: (-row["experience"], -row["players"], row["key"]))
    if camp:
        profiles = profiles.filter(**{grouping:camp})
    page = Paginator(profiles.order_by("-level", "-experience", "pk"), 50).get_page(request.GET.get("page"))
    return render(request, "characters/rankings.html", {"page": page, "camp_ranking": camp_ranking, "camps": camps, "populations": populations.items(), "population": population, "camp": camp})


@login_required
def game_master_view(request):
    from .admin_tools import ProfileStatsForm, administer_player
    from .models import AdminAction
    from .backups import backup_status
    from django.conf import settings
    if not request.user.is_superuser:
        raise PermissionDenied("Panel zarządcy wymaga konta administratora.")
    profiles = PlayerProfile.objects.filter(world=current_world()).select_related("user").order_by("user__username")
    selected = request.POST.get("profile") if request.method == "POST" else request.GET.get("profile")
    target = get_object_or_404(PlayerProfile, world=current_world(),pk=positive_id(selected)) if selected else profiles.first()
    if request.method == "POST":
        if target is None:
            raise Http404("Brak postaci do zarządzania.")
        success, message = administer_player(request.user, target.pk, request.POST.get("action"), request.POST)
        (messages.success if success else messages.error)(request, message)
        return redirect(reverse_url("game_master") + "?profile=" + str(target.pk)+"&server="+str(target.world_id))
    return render(request, "characters/game_master.html", {"backup_status": backup_status(settings.BASE_DIR / "backups"), "profiles": profiles, "target": target, "stats_form": ProfileStatsForm(instance=target), "blueprints": ItemBluePrint.objects.all(), "audit": AdminAction.objects.filter(profile__world=current_world()).select_related("actor", "profile__user")[:30]})


def reverse_url(name):
    from django.urls import reverse
    return reverse(name)


@login_required
def tavern_view(request):
    from django.core.paginator import Paginator
    from .community import post_message
    from .models import TavernTopic
    topic_id = request.GET.get('topic')
    topic = get_object_or_404(TavernTopic,author__world=current_world(), pk=positive_id(topic_id)) if topic_id else None
    if request.method == 'POST':
        try:
            posted = post_message(request.user.playerprofile, request.POST.get('body'), topic_id=topic.pk if topic else None, title=request.POST.get('title'))
            return redirect(f'{request.path}?topic={posted.pk}')
        except ValueError as exc:
            messages.error(request, str(exc))
    topics = Paginator(TavernTopic.objects.filter(author__world=current_world()).select_related('author__user'), 20).get_page(request.GET.get('page'))
    entries = Paginator(topic.messages.select_related('author__user').all(), 30).get_page(request.GET.get('messages')) if topic else None
    return render(request, 'characters/tavern.html', {'topic': topic, 'topics': topics, 'entries': entries})


@login_required
def colony_life_view(request):
    from datetime import timedelta
    from django.core.paginator import Paginator
    from django.utils import timezone
    from .community import activity_rows
    now = timezone.now()
    world=current_world()
    people=PlayerProfile.objects.filter(world=world,is_bot=True,user__is_active=True).order_by('pk')
    configured=set(people.values_list('pk',flat=True)[:world.bot_count])
    page=Paginator(people.select_related('user','world','faction_membership__rank_progress'),30).get_page(request.GET.get('page'))
    residents=list(page.object_list)
    from .bot_personalities import cycle_state
    for resident in residents:
        resident.session=cycle_state(resident,now)
        resident.in_population=resident.pk in configured
        resident.scheduler_active = bool(resident.in_population and resident.session["online"] and resident.bot_last_tick and now-resident.bot_last_tick < timedelta(seconds=max(180,resident.session["cadence"]*2)))
    from django.db.models import Count, Q
    from .barrier import region_ids
    population = PlayerProfile.objects.filter(
        world_id__in=region_ids(world.pk), is_draft=False, user__is_active=True,
    )
    bands = ((0, 9), (10, 19), (20, 29), (30, 39), (40, 49), (50, None))
    counters = {}
    for low, high in bands:
        bounds = Q(level__gte=low) if high is None else Q(level__range=(low, high))
        counters[f'human_{low}'] = Count('pk', filter=bounds & Q(is_bot=False))
        counters[f'bot_{low}'] = Count('pk', filter=bounds & Q(is_bot=True))
    totals = population.aggregate(**counters)
    distribution = [
        (f'{low}+' if high is None else f'{low}–{high}', totals[f'human_{low}'], totals[f'bot_{low}'])
        for low, high in bands
    ]
    return render(request, 'characters/colony_life.html', {'residents': residents,'resident_page':page,'configured_count':len(configured), 'activity': activity_rows(), 'active_count': sum(r.scheduler_active for r in residents), 'distribution': distribution})


@login_required
def story_view(request):
    from .models import StoryQuest, StoryRun
    from django.utils import timezone
    from .gothic_campaign import CHAPTERS
    from .story_quests import (accept_story, activate_story, claim_story, choose_story,
                              travel_story, available, progress_for, ready)
    profile = request.user.playerprofile
    refresh_player(profile)
    if request.method == 'POST':
        target = positive_id(request.POST.get('target'))
        action = request.POST.get('action')
        services = {'accept': accept_story, 'start': activate_story, 'claim': claim_story}
        if action in services:
            success = services[action](profile, target)
        elif action == 'talk':
            success = choose_story(profile, target, request.POST.get('goal'), request.POST.get('option'))
        elif action == 'travel':
            success = travel_story(profile, target, request.POST.get('goal'))
        else:
            success = False
        report_action(request, bool(success))
        return redirect('story_page')
    run = profile.story_runs.exclude(status='claimed').first()
    goals = []
    if run:
        for goal in run.snapshot['objectives']:
            done = progress_for(profile, run, goal)
            total = 1 if goal['kind'] == 'wait' else goal.get('count', 1)
            ends_at = run.activated_at + timezone.timedelta(seconds=goal['seconds']) if goal['kind'] == 'wait' and run.activated_at else None
            goals.append({'goal': goal, 'done': done, 'total': total, 'complete': done >= total,
                          'choice': goal.get('options', {}).get(run.choices.get(goal['id'])), 'ends_at': ends_at})
    accepted_ids = profile.story_runs.values_list('quest_id', flat=True)
    from .expedition_ranks import EXPEDITIONS, rank_allowed, requirement_label
    quests = []
    locked_quests = []
    if not run:
        for quest in StoryQuest.objects.filter(enabled=True).exclude(pk__in=accepted_ids):
            if not available(profile, quest, check_rank=False):
                continue
            if quest.key in EXPEDITIONS and not rank_allowed(profile, quest.key):
                locked_quests.append((quest.title, requirement_label(profile, quest.key)))
            else:
                quests.append(quest)
    history = list(profile.story_runs.filter(status='claimed')[:50])
    for entry in history:
        entry.decision_labels = [g.get('options', {}).get(entry.choices[g['id']], entry.choices[g['id']]) for g in entry.snapshot['objectives'] if g['id'] in entry.choices]
    chapter = run.snapshot['chapter'] if run else max((r.snapshot['chapter'] for r in history), default=1)
    if profile.world.universe=='GOTHIC_II':
        from .khorinis import CHAPTERS
    if joined(profile.world_id):
        from .gothic2_world import JOINED_CHAPTERS
        CHAPTERS=(*CHAPTERS,*JOINED_CHAPTERS)
    chapter_rows = [{'number': number, 'name': name, 'art': art, 'current': number == chapter} for number, name, art in CHAPTERS]
    return render(request, 'characters/story.html', {'profile': profile, 'run': run, 'goals': goals, 'ready': bool(run and ready(profile, run)), 'quests': quests, 'locked_quests': locked_quests, 'history': history, 'chapters': chapter_rows, 'chapter_art': next((c['art'] for c in chapter_rows if c['current']), 'exchange'), 'finale_ready': any(r.snapshot['key'] == 'ritual-ready' for r in history)})


@login_required
def item_catalog_view(request):
    from django.core.paginator import Paginator
    from django.db.models import Q
    from .models import ContentPack
    profile=request.user.playerprofile
    allowed_games=[g for g in source_games(profile) if g!='adaptation']
    game=request.GET.get('game',region(profile).universe)
    if game not in allowed_games:raise PermissionDenied('Ten katalog należy do innego świata.')
    section=request.GET.get('section','items')
    if section in {'creatures','npcs','waypoints'}:
        if game!='GOTHIC_II':raise PermissionDenied('Ten indeks dotyczy G2 NK.')
        from .gothic2_content import source_index
        index=source_index();query=request.GET.get('q','').strip()[:100]
        rows=index[section]
        if query:rows=[r for r in rows if query.casefold() in (r['name']+' '+r['code']).casefold()]
        if section=='creatures':rows=[{**row,'art_key':'g2nk_'+row['code'].lower()} for row in rows]
        return render(request,'characters/source_catalog.html',{'rows':Paginator(rows,24).get_page(request.GET.get('page')),'source_index':index,'section':section,'query':query,'catalog_game':game})
    items=ItemBluePrint.objects.filter(source_game=game).exclude(catalog_key__in=['g1-bab-armor-bikini','g1-bab-armor-nude','g1-fonttestbook','g1-altesschwertaltesschwertvm','g1-itkekey1itkekey2itkekey3itkekey4']).order_by('kind','name','catalog_key')
    query=request.GET.get('q','').strip()[:100]
    kind=request.GET.get('kind','')
    if query:items=items.filter(Q(name__iregex=literal_pattern(query))|Q(catalog_key__iregex=literal_pattern(query)))
    if kind in {c[0] for c in ItemBluePrint._meta.get_field('kind').choices}:items=items.filter(kind=kind)
    if request.GET.get('verified')=='1':items=items.filter(original_stats__verified=True)
    return render(request,'characters/item_catalog.html',{'items':Paginator(items,24).get_page(request.GET.get('page')),'query':query,'kind':kind,'verified':request.GET.get('verified')=='1','catalog_is_khorinis':game=='GOTHIC_II','catalog_game':game,'catalog_games':allowed_games,'packs':ContentPack.objects.filter(game='GOTHIC_II_NK' if game=='GOTHIC_II' else game).order_by('-version')[:1],'kinds':[(k,ItemBluePrint(kind=k).kind_name) for k,_ in ItemBluePrint._meta.get_field('kind').choices]})


@login_required
@user_passes_test(lambda user:user.is_active and user.is_superuser)
def economy_balance_view(request):
    from .economic_ledger import summary
    from .economy_simulation import rates
    data=summary()
    return render(request,'characters/economy_balance.html',{'balance':data,'rates':rates()})


@login_required
def world_monitor_view(request):
    if not request.user.is_superuser:raise PermissionDenied('Raport świata wymaga administratora.')
    from .world_monitor import world_report
    from .bot_telemetry import replay_decision
    from .models import BotDecision
    import json
    try:days=int(request.GET.get('days',7))
    except (TypeError,ValueError):days=7
    report=world_report(days)
    if request.GET.get('format')=='json':
        response=HttpResponse(json.dumps(report,default=str,ensure_ascii=False),content_type='application/json')
        response['Content-Disposition']='attachment; filename="world-report-schema-1.json"'
        return response
    replay=None
    if request.GET.get('decision'):
        fact=get_object_or_404(BotDecision,profile__world=current_world(),pk=positive_id(request.GET.get('decision')))
        replay={'id':fact.pk,**replay_decision(fact)}
    return render(request,'characters/world_monitor.html',{'report':report,'replay':replay})


@login_required
def magic_view(request):
    from .magic import SCHOOLS,BY_CODE,offers,combat_plan,learn_circle,prepare_magic,purchase_magic,circle_cap,school_for
    profile=request.user.playerprofile
    refresh_player(profile)
    if request.method=='POST':
        action=request.POST.get('action')
        if action=='learn':result=learn_circle(profile)
        elif action=='buy':result=purchase_magic(profile,positive_id(request.POST.get('blueprint')))
        elif action=='prepare':result=prepare_magic(profile,positive_id(request.POST.get('item')))
        elif action=='clear':result=prepare_magic(profile,None)
        else:result=False
        (messages.success if result else messages.error)(request,'Wiedza i wyposażenie zapisane.' if result else 'Nie spełniasz wymagań: sprawdź krąg, szkołę, poziom, zasoby i trwające zadania.')
        return redirect('magic_page')
    inventory=[{'item':item,'spell':BY_CODE[item.blueprint.catalog_key][0]} for item in profile.inventory.filter(is_market_listed=False,blueprint__catalog_key__in=BY_CODE).select_related('blueprint')]
    next_circle=profile.magic_skill+1
    return render(request,'characters/magic.html',{'profile':profile,'school':(school_for(profile) or ('','Bez szkoły — dostępne zwoje'))[1],'plan':combat_plan(profile),'circle_cap':circle_cap(profile),'next_circle':next_circle,'circle_lp':5*next_circle,'circle_ore':50*next_circle,'circle_level':next_circle*2,'can_learn':not profile.is_busy and next_circle<=circle_cap(profile) and profile.level>=next_circle*2 and profile.skill_points>=5*next_circle and profile.ore_balance>=50*next_circle,'inventory':inventory,'offers':offers(profile)})


@login_required
def camp_guild_view(request):
    from .camp_guilds import guild_cards,donate_to_camp,upgrade_camp
    from .camp_raids import rally_camp_raid,strike_camp_raid,claim_camp_raid,raid_card,rally_manual_raid,can_rally_manual,manual_region
    profile=request.user.playerprofile
    refresh_player(profile)
    if request.method=='POST':
        try:amount=int(request.POST.get('amount',0));expected=int(request.POST.get('expected_level',-1))
        except (TypeError,ValueError):amount=0;expected=-1
        action=request.POST.get('action')
        if action=='resupply':
            from .camp_privileges import claim_resupply
            result=claim_resupply(profile,request.POST.get('request_key'))
        elif action=='alliance_promote':
            from .barrier import promote_alliance
            result=promote_alliance(profile,positive_id(request.POST.get('expected_rank')))
        elif action in {'sleeper_rally','sleeper_strike','sleeper_claim'}:
            from .sleeper import rally,strike,claim_reward
            result=rally(profile) if action=='sleeper_rally' else strike(profile,positive_id(request.POST.get('siege')),request.POST.get('request_key')) if action=='sleeper_strike' else claim_reward(profile)
        elif action=='rally':result=rally_camp_raid(profile)
        elif action=='manual_rally':result=rally_manual_raid(profile,request.POST.get('request_key'))
        elif action=='weekly_rally':result=rally_camp_raid(profile,'weekly')
        elif action=='strike':result=strike_camp_raid(profile,positive_id(request.POST.get('raid')),request.POST.get('request_key'))
        elif action=='claim_raid':result=claim_camp_raid(profile,positive_id(request.POST.get('raid')))
        else:result=donate_to_camp(profile,amount,request.POST.get('request_key')) if action=='donate' else upgrade_camp(profile,request.POST.get('upgrade'),expected) if action=='upgrade' else False
        if action=='sleeper_rally':
            (messages.success if result else messages.error)(request,'Oblężenie Śniącego rozpoczęte. Wykonaj teraz pierwszy wypad w panelu Śniącego u góry strony.' if result else 'Nie rozpoczęto oblężenia. Panel Śniącego pokazuje niespełnione wymagania lub stan wyścigu.')
        elif action=='sleeper_strike' and not result:
            messages.error(request,'Wypad nie został wykonany. Sprawdź komunikaty o zasobach, odczekaniu i pieczęci w panelu Śniącego.')
        elif action=='manual_rally':
            (messages.success if result else messages.error)(request,'Wyprawa na rozkaz jest zapisana.' if result else 'Nie ogłoszono kolejnej wyprawy. Potrzebujesz najwyższej rangi Kolonii, wspólnoty poniżej poziomu 10 i braku innej aktywnej wyprawy na rozkaz. Opcja jest dla graczy przed połączeniem światów.')
        else:
            (messages.success if result else messages.error)(request,'Wspólnota zapisała twój wkład.' if result else 'Nie udało się wykonać działania. Sprawdź rudę, poziom obozu i stan ulepszenia.')
        return redirect('camp_guild')
    from .sleeper import card as sleeper_card
    from .barrier import alliance_card
    from .regional_endgame import unlocked as endgame_unlocked
    weekly_eligible=endgame_unlocked(profile)
    manual_card=raid_card(profile,'manual',with_number=True)
    return render(request,'characters/camp_guild.html',{'manual_card':manual_card,'manual_region':manual_region(profile),'can_rally_manual':can_rally_manual(profile),'weekly_eligible':weekly_eligible,'weekly_raid':raid_card(profile,'weekly') if weekly_eligible else None,'alliance':alliance_card(profile),'sleeper':sleeper_card(profile,explain=True),'profile':profile,'card':guild_cards(profile),'raid_card':raid_card(profile,with_number=True),'request_key':uuid4()})


@sensitive_post_parameters("password")
def world_setup_view(request):
    from django.conf import settings
    if settings.PRODUCTION:
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden('Pierwszą inicjalizację produkcyjną wykonaj przez konsolę operatora.')

    from django.contrib.auth.models import User
    from .world_management import WorldSetupForm,initialize_world
    from django.core.exceptions import ValidationError
    if request.META.get('REMOTE_ADDR') not in {'127.0.0.1','::1'}:raise PermissionDenied('Pierwszą inicjalizację uruchom lokalnie.')
    if User.objects.filter(is_superuser=True).exists():
        if request.user.is_authenticated and request.user.is_superuser:return redirect('world_control')
        return redirect('login')
    form=WorldSetupForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        try:admin=initialize_world(**form.cleaned_data)
        except ValidationError as exc:form.add_error(None,exc)
        else:login(request,admin);return redirect('world_control')
    return render(request,'characters/world_setup.html',{'form':form})


@login_required
@sensitive_post_parameters("password")
def world_control_view(request):
    if not request.user.is_active or not request.user.is_superuser:raise PermissionDenied('Tylko administrator może zarządzać światem.')
    from .world_management import WorldResetForm,WorldSettingsForm,reset_world
    from django.core.exceptions import ValidationError
    from django.contrib.auth import logout
    world=current_world()
    if request.method=='POST' and request.POST.get('action')=='open_khorinis':
        from django.core.management import call_command
        from django.core.management.base import CommandError
        from io import StringIO
        try:call_command('open_khorinis',stdout=StringIO())
        except CommandError as exc:messages.error(request,str(exc))
        else:messages.success(request,'Khorinis otwarte jako odrębny serwer. Jarkendar pozostaje zamknięty.')
        return redirect('world_control')
    configuring=request.method=='POST' and request.POST.get('action')=='configure'
    config_form=WorldSettingsForm(request.POST if configuring else None,auto_id='config_%s',initial={'name':world.name,'bot_count':world.bot_count,'bot_personality_cycles':world.bot_personality_cycles,'bot_simulated_purchases':world.bot_simulated_purchases})
    if configuring and config_form.is_valid():
        from django.core.management import call_command
        from io import StringIO
        with transaction.atomic():
            world.name=config_form.cleaned_data['name'];world.bot_count=config_form.cleaned_data['bot_count'];world.bot_personality_cycles=config_form.cleaned_data['bot_personality_cycles'];world.bot_simulated_purchases=config_form.cleaned_data['bot_simulated_purchases'];world.configured=True;world.save()
            from .bot_arrivals import base_bot_target
            target = base_bot_target(world)
            if target:
                call_command('run_bots', create=target, create_only=True, limit=target, stdout=StringIO())
        messages.success(request,'Zapisano nazwę i liczbę aktywnych botów bez resetu.');return redirect('/zarzadca/swiat/reset/?server='+str(world.pk))
    form=WorldResetForm(request.POST if request.method=='POST' and not configuring else None,auto_id='reset_%s',initial={'name':world.name,'bot_count':world.bot_count,'expected_world':world.pk})
    if request.method=='POST' and not configuring and form.is_valid():
        values=dict(form.cleaned_data);values.pop('acknowledge')
        try:fresh,backup=reset_world(request.user,**values)
        except (ValidationError,PermissionDenied) as exc:form.add_error(None,str(exc))
        except OSError:form.add_error(None,'Nie udało się utworzyć kopii. Świat nie został wyczyszczony.')
        else:
            logout(request);messages.success(request,'Nowy świat utworzony. Zaloguj się tym samym kontem administratora.');return redirect('login')
    return render(request,'characters/world_control.html',{'world':world,'open_servers':open_worlds(),'form':form,'config_form':config_form})


@login_required
def characters_view(request):
    from .character_selection import CharacterForm,create_character,select_character
    from django.core.exceptions import ValidationError
    from django.db import IntegrityError
    form=CharacterForm(request.POST if request.method=='POST' and request.POST.get('action')=='create' else None)
    if request.method=='POST':
        try:
            if request.POST.get('action')=='create':
                if form.is_valid():
                    selected=create_character(request.user,form.cleaned_data['name'],form.cleaned_data['world'].pk,start_region=form.cleaned_data['start_region'].pk if form.cleaned_data.get('start_region') else None)
                    select_character(request,selected)
                    return redirect('locations_page')
            else:
                selected=get_object_or_404(PlayerProfile.objects.select_related('world'),pk=positive_id(request.POST.get('profile')),user=request.user,is_draft=False,world__in=open_worlds())
                select_character(request,selected)
                return redirect('locations_page')
        except ValidationError as error:form.add_error(None,error)
        except IntegrityError:form.add_error(None,'Imię lub slot zajęto przed chwilą. Odśwież listę i spróbuj ponownie.')
    characters=request.user.characters.filter(is_draft=False).select_related('world','faction_membership__rank_progress').order_by('slot')
    return render(request,'characters/characters.html',{'form':form,'characters':characters,'character_count':characters.count(),'active_id':request.session.get('active_character')})


@login_required
def challenges_view(request):
    from .challenges import cards,accept_challenge,claim_challenge,claim_achievement
    profile=request.user.playerprofile;refresh_player(profile)
    if request.method=='POST':
        action=request.POST.get('action')
        result=accept_challenge(profile,request.POST.get('cadence')) if action=='accept' else claim_challenge(profile,positive_id(request.POST.get('challenge'))) if action=='claim' else claim_achievement(profile,request.POST.get('key')) if action=='achievement' else False
        report_action(request,bool(result));return redirect('challenges_page')
    return render(request,'characters/challenges.html',{'profile':profile,**cards(profile)})


@login_required
def crafting_view(request):
    from .crafting import recipe_cards,learn_craft,buy_craft_material,craft_item
    profile=request.user.playerprofile;refresh_player(profile)
    if request.method=='POST':
        action=request.POST.get('action')
        result=learn_craft(profile,request.POST.get('discipline')) if action=='learn' else buy_craft_material(profile,positive_id(request.POST.get('blueprint'))) if action=='material' else craft_item(profile,positive_id(request.POST.get('recipe')),request.POST.get('request_key')) if action=='craft' else False
        report_action(request,bool(result));return redirect('crafting_page')
    return render(request,'characters/crafting.html',{'profile':profile,'cards':recipe_cards(profile),'request_key':uuid4(),'history':profile.crafts.select_related('recipe').order_by('-pk')[:20]})


@login_required
def journal_view(request):
    from django.core.paginator import Paginator
    from .models import JournalNotice, BattleRecord, EconomicEntry
    from .journal import sync_notices
    profile = request.user.playerprofile
    sync_notices(profile)
    if request.method == "POST":
        from django.utils import timezone
        JournalNotice.objects.filter(profile=profile, read_at__isnull=True).update(read_at=timezone.now())
        return redirect("journal_page")
    kind = request.GET.get("kind", "battles")
    if kind not in ("battles", "rewards", "notices"):
        kind = "battles"
    sources = {"battles": BattleRecord.objects.filter(profile=profile),
               "rewards": EconomicEntry.objects.filter(profile=profile).order_by("-created_at", "-pk"),
               "notices": JournalNotice.objects.filter(profile=profile)}
    page = Paginator(sources[kind], 20).get_page(request.GET.get("page"))
    return render(request, "characters/journal.html", {"profile":profile,"page":page,"kind":kind})


@login_required
def battle_detail_view(request, battle_id):
    from django.shortcuts import get_object_or_404
    from .models import BattleRecord
    battle = get_object_or_404(BattleRecord,pk=battle_id,profile=request.user.playerprofile)
    return render(request,"characters/battle_detail.html",{"battle":battle})


@login_required
def hall_view(request):
    from .models import CampaignCompletion, EditionConclusion
    from .finale import conclude_edition
    from django.core.exceptions import ValidationError
    world = current_world()
    if request.method == "POST":
        if not request.user.is_superuser:raise PermissionDenied
        try:
            conclude_edition(request.user,positive_id(request.POST.get("world")),request.POST.get("confirmation"))
            messages.success(request,"Zapisano podsumowanie edycji. Gra pozostaje otwarta.")
        except ValidationError as exc:messages.error(request," ".join(exc.messages))
        return redirect("hall_page")
    return render(request,"characters/hall.html",{"finishers":CampaignCompletion.objects.filter(profile__world_id__in=region_ids(world)).order_by("created_at","pk"),"conclusion":EditionConclusion.objects.filter(world=world).first()})


@login_required
def frontier_view(request):
    from .frontier import patrol,board,season_key,enemy,COOLDOWN,frontier_unlocked,presentation
    from .rank_benefits import patrol_permit, playable_patrol_depth, rank_label, required_patrol_tier
    from .models import FrontierProgress,RegionalFrontierProgress
    from .regional_endgame import TRACKS,accessible,unlocked,fee,rewarded_today,DAILY_REWARDS
    from urllib.parse import urlencode
    from django.urls import reverse
    from django.utils import timezone
    profile=request.user.playerprofile;refresh_player(profile)
    track=request.POST.get('track','legacy') if request.method=='POST' else request.GET.get('track','legacy')
    if track not in {'legacy',*TRACKS}:raise PermissionDenied('Nieznany szlak warty.')
    if request.method=='POST':
        report_action(request,patrol(profile,positive_id(request.POST.get('depth')),request.POST.get('request_key'),track))
        return redirect(reverse('frontier_page')+'?'+urlencode({'track':track}))
    common=FrontierProgress.objects.filter(profile=profile).first()
    regional={p.track:p for p in RegionalFrontierProgress.objects.filter(profile=profile)}
    progress = common if track == 'legacy' else regional.get(track)
    depth = playable_patrol_depth(profile, progress)
    permit = patrol_permit(profile, progress)
    next_tier = required_patrol_tier(permit + 1)
    next_rank = rank_label(profile, next_tier) if next_tier is not None else None
    rank_after_barrier = next_tier is not None and next_tier >= 4 and not joined(profile.world_id)
    can_enter=unlocked(profile);cards=[{'key':t.key,'name':t.name,'art':t.art,'unlocked':can_enter,'accessible':accessible(profile,t.key) if can_enter else False,'depth':playable_patrol_depth(profile, regional.get(t.key)),'universe':t.universe} for t in TRACKS.values()]
    ranking=request.GET.get('ranking','all')
    if ranking not in {'all','legacy',*TRACKS}:ranking='all'
    rows=list(board(profile.world,None if ranking=='all' else ranking))
    names={p.pk:p.display_name for p in PlayerProfile.objects.filter(pk__in=[r['profile_id'] for r in rows]).select_related('user')}
    for row in rows:row['name']=names[row['profile_id']]
    theme=presentation(profile)
    if track!='legacy':theme={'title':TRACKS[track].name,'label':'Regionalny endgame NK','art':TRACKS[track].art,'description':'Osiągnij poziom 45, odbierz finał NK i udaj się do właściwego regionu. Postęp tego szlaku jest niezależny od dawnych wart.'}
    ready=frontier_unlocked(profile) if track=='legacy' else accessible(profile,track)
    cooldown_ready=not common or not common.last_attempt_at or timezone.now()>=common.last_attempt_at+COOLDOWN
    entry_fee = fee(depth, profile) if track != 'legacy' else 0
    minimum_fee = fee(1, profile) if track != 'legacy' else 0
    default_depth = depth if profile.ore_balance >= entry_fee else 1
    can_attempt = (ready and cooldown_ready and not profile.is_busy and profile.current_energy >= 20
                   and profile.current_health >= 10 and profile.ore_balance >= minimum_fee)
    return render(request,'characters/frontier.html',{'profile':profile,'ready':ready,'can_attempt':can_attempt,'progress':progress,'depth':depth,'enemy':enemy(depth,track),'season':season_key(),'rows':rows,'history':profile.patrols.all()[:10],'request_key':uuid4(),'next_attempt':common.last_attempt_at+COOLDOWN if common and common.last_attempt_at else None,'frontier_theme':theme,'track':track,'tracks':cards,'regional':track!='legacy','regional_unlocked':can_enter,'entry_fee':entry_fee,
        'minimum_fee':minimum_fee,'default_depth':default_depth,
        'permit':permit,'next_rank':next_rank,'rank_after_barrier':rank_after_barrier,
        'rank_blocked':bool(progress and progress.unlocked > depth),'rewards_left':max(0,DAILY_REWARDS-rewarded_today(profile)) if can_enter else 0,'ranking':ranking,'ranking_name':'Wszystkie szlaki' if ranking=='all' else 'Dawne warty' if ranking=='legacy' else TRACKS[ranking].name})


@login_required
def barrier_view(request):
    from .models import SleeperRace,World
    from django.db.models import Q
    from .barrier import travel
    from django.middleware.csrf import rotate_token
    profile=request.user.playerprofile
    if request.method=='POST':
        success=travel(profile,positive_id(request.POST.get('destination')))
        if success:rotate_token(request)
        (messages.success if success else messages.error)(request,'Podróż zakończona.' if success else 'Podróż wymaga połączenia światów i zakończenia aktywnej czynności.')
        return redirect('barrier_page')
    race=SleeperRace.objects.filter(Q(colony_id=profile.world_id)|Q(khorinis_id=profile.world_id)).select_related('winner').first()
    return render(request,'characters/barrier.html',{'race':race,'regions':World.objects.filter(pk__in=region_ids(profile.world_id)),'profile':profile,'joined':joined(profile.world_id),'visited':region(profile)})


@login_required
def barrier_admin_view(request):
    from .barrier_admin import projection,set_paused,authorize
    from .models import SleeperRace
    from django.core.exceptions import ValidationError
    authorize(request.user)
    if request.method=='POST':
        action=request.POST.get('action')
        if action not in {'pause','unpause'}:raise PermissionDenied('Nieznana operacja panelu.')
        try:set_paused(request.user,positive_id(request.POST.get('race')),action=='pause',request.POST.get('expected_state'))
        except (ValidationError,SleeperRace.DoesNotExist):messages.error(request,'Nie zapisano zmiany. Odśwież panel i sprawdź stan oraz dzierżawę.')
        else:messages.success(request,'Zapisano pauzę.' if action=='pause' else 'Wznowiono. Oczekujące przejście podejmie worker.')
        return redirect('barrier_admin')
    return render(request,'characters/barrier_admin.html',projection(request.user))
