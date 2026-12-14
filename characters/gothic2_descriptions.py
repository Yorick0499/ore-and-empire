"""Authored Polish item descriptions for G2:NK built strictly from factual metadata.

Never copies Gothicpedia prose or Nameless Hero dialogue; reflects an ordinary
resident's view of Khorinis, Jarkendar, and the joined world.
"""

FACTION_LABELS = {
    'CITY_WATCH': 'Straży Miejskiej i zakonu paladynów',
    'MERCENARIES': 'Najemników z farmy Onara i łowców smoków',
    'FIRE_ORDER': 'Klasztoru Magów Ognia',
    'WATER_CIRCLE': 'Kręgu Wody',
    'BANDITS': 'bandytów z Khorinis i Jarkendaru',
    'DARK_ORDER': 'Zakonu Mroku',
}

CURATED_DESCRIPTIONS = {
    'itmw_1h_pal_sword': 'Kuty na wzór królewskiego oręża z kontynentu; podstawowe ostrze rycerskie spotykane w garnizonie Khorinis.',
    'itmw_1h_blessed_01': 'Surowa klinga z magicznej rudy przed pełnym poświęceniem, ceniona za równe wyważenie w walce jednoręcznej.',
    'itmw_2h_blessed_01': 'Ciężkie ostrze z magicznej rudy o długim zasięgu, wymagające pewnej ręki i dużej siły.',
    'itmw_inquisitor': 'Długa, smukła broń jednoręczna z twardej stali, przeznaczona do przebijania pancerzy na późniejszych wyprawach.',
    'itmw_rabenschnabel': 'Ciężki młot bojowy o zakrzywionym dziobie, stworzony do kruszenia opancerzonych przeciwników.',
    'itmw_schwert2': 'Klasyczny długi miecz kuty przez doświadczonych płatnerzy wyspy, pewny w ręku na otwartych traktach.',
    'itmw_1h_mil_sword': 'Prosty, wysłużony szeroki miecz używany przez początkujących strażników miejskich na patrolach.',
    'itmw_1h_misc_sword': 'Stary, zardzewiały krótki miecz — tani oręż zapasowy, lepszy niż puste ręce poza murami.',
    'itmw_1h_vlk_dagger': 'Lekki sztylet codziennego użytku, łatwy do ukrycia przy pasie i niewymagający wielkiej krzepy.',
    'itmw_shortsword2': 'Krótki, prosto wykuty miecz treningowy i zapasowy, dobry na pierwsze wyprawy po upadku Bariery.',
    'itrw_bow_h_02': 'Ciężki łuk z sezonowanego dębu o potężnym naciągu, przeznaczony dla mistrzów łucznictwa na późne wyprawy.',
    'itmw_2h_bau_axe': 'Masywny topór drwala z okolicznych farm, który w potrzebie dobrze sprawdza się jako broń dwuręczna.',
    'itmw_1h_sld_sword': 'Solidny miecz kuty na farmie Onara, popularny wśród zaprawionych najemników na wyspie.',
    'itmw_2h_sld_sword': 'Dwuręczne ostrze z kuźni najemników, wymagające siły, lecz odpłacające mocnym cięciem.',
    'itmw_2h_orcaxe_03': 'Ciężki, toporny oręż orków z Górniczej Doliny; poza zwykłym handlem kupieckim na wyspie.',
    'itmw_2h_orcsword_02': 'Szeroka orkowa klinga wojenna, rzadko spotykana poza obozami najeźdźców w Dolinie.',
    'itmw_2h_special_02': 'Kunsztowne dwuręczne ostrze z magicznej rudy o wybitnej wytrzymałości; okaz spoza zwykłych straganów.',
    'itmw_2h_special_03': 'Potężne magiczne ostrze bojowe z dodatkową premią szermierczą, na razie odnotowane wyłącznie w encyklopedii.',
    'itrw_crossbow_l_01': 'Lekka kusza myśliwska z okolicznych lasów, poręczna na krótkim dystansie i niewymagająca wielkiej siły.',
    'itrw_mil_crossbow': 'Podstawowa kusza oddziałów porządkowych Khorinis, ceniona za celność przy obronie murów.',
    'itrw_crossbow_m_01': 'Wzmocniona kusza o ciężkim naciągu, skuteczna przeciw twardszym bestiom na dalszych wyprawach.',
    'itrw_arrow': 'Zwykłe strzały z lotkami, podstawowy zapas każdego łucznika wyruszającego na szlak.',
    'itrw_bolt': 'Krótkie, ciężkie bełty do kusz, niezbędne podczas polowań i obrony posterunków.',
    'itar_leather_l': 'Mocny skórzany pancerz myśliwych i wędrowców; z odpowiednim pasem daje dodatkową osłonę.',
    'itar_djg_crawler': 'Pancerz ze skorup pełzaczy łączący lekkość z dobrą ochroną przed ciosami i strzałami.',
    'itar_djg_h': 'Ciężka zbroja łowców smoków kuta z myślą o wyprawach w głąb Górniczej Doliny i na Irdorath.',
    'itar_pal_h': 'Pełna zbroja płytowa zakonu paladynów, zapewniająca znakomitą osłonę przed stalą i ogniem.',
    'itar_kdf_h': 'Ciężka szata mistrzów Klasztoru Ognia, chroniąca przed ogniem i magią podczas najtrudniejszych prób.',
    'itar_kdw_h': 'Dostojna szata arcykapłanów Kręgu Wody, noszona podczas wypraw za portal Jarkendaru.',
    'itar_ranger_addon': 'Wygodny strój zwiadowców i badaczy zapomnianych ruin za portalem.',
    'itar_corangar': 'Osobisty pancerz dawnego dowódcy strażników świątynnych; wpis archiwalny spoza oferty kupców.',
    'irar_orebaron_addon': 'Ozdobny pancerz dawnych magnatów kolonii — pamiątka historyczna spoza zwykłego obiegu.',
    'itri_dex_01': 'Subtelny pierścień rzemieślniczej roboty, wyostrzający refleks i pewność dłoni (+3 zręczności).',
    'itri_dex_02': 'Zdobiony pierścień łowców i zwiadowców, wyraźnie poprawiający zręczność w walce dystansowej (+5 zręczności).',
    'itri_str_01': 'Prosty, masywny pierścień dodający krzepy w zwarciu (+3 siły).',
    'itri_str_02': 'Kuty pierścień wojowników, ceniony za wyraźne wzmocnienie ciosów bronią białą (+5 siły).',
    'itri_dex_strg_01': 'Rzadki pierścień łączący siłę z gibkością, przydatny wszechstronnym wojownikom (+4 siły, +4 zręczności).',
    'itri_hp_02': 'Pierścień wzmacniający witalność wędrowca, pozwalający przetrwać dłuższe starcia (+40 zdrowia).',
    'itri_mana_02': 'Szlifowany pierścień ceniony przez adeptów magii za powiększenie zasobów ducha (+10 many).',
    'itri_prot_fire_02': 'Pierścień z odpornego kruszcu, łagodzący żar płomieni i ognistych zaklęć (+5 ochrony przed ogniem).',
    'itri_prot_mage_01': 'Skromny talizman na palec, rozpraszający część mocy wrogich zaklęć (+3 ochrony przed magią).',
    'itri_prot_total_01': 'Wszechstronny pierścień weteranów, podnoszący wszystkie cztery rodzaje ochrony w każdej wyprawie.',
    'itri_prot_total_02': 'Wyjątkowo ceniony pierścień obronny z Khorinis, zapewniający solidną tarczę przed bronią, pociskami, ogniem i magią.',
    'itri_valentinosring': 'Sygnet znanego mieszczanina z górnego miasta Khorinis, oferujący skromną ochronę przed bronią (+3).',
    'itam_hp_01': 'Amulet dodający wytrwałości na szlaku, często wybierany przez wojowników przed walką z bossami.',
    'itam_addon_str': 'Amulet dawnej kasty wojowników z Jarkendaru (+10 ochrony przed bronią); z innymi elementami kompletu wzmacnia osłonę do +40.',
    'itri_addon_str_01': 'Pierwszy pierścień kompletu wojownika z ruin Jarkendaru (+5 ochrony przed bronią); łączy się z drugim pierścieniem i amuletem.',
    'itri_addon_str_02': 'Drugi pierścień kompletu wojownika z ruin Jarkendaru (+5 ochrony przed bronią); łączy się z pierwszym pierścieniem i amuletem.',
    'itam_addon_mana': 'Amulet dawnej kasty kapłanów z Jarkendaru (+10 many); z pierścieniami kompletu powiększa zasób mocy do +40.',
    'itri_addon_mana_01': 'Pierwszy pierścień kompletu kapłana z ruin Jarkendaru (+5 many); w zestawie z pozostałymi elementami potęguje manę.',
    'itri_addon_mana_02': 'Drugi pierścień kompletu kapłana z ruin Jarkendaru (+5 many); w zestawie z pozostałymi elementami potęguje manę.',
    'itam_addon_health': 'Amulet dawnej kasty uzdrowicieli z Jarkendaru (+40 życia); komplet z dwoma pierścieniami daje łącznie +160 punktów życia.',
    'itri_addon_health_01': 'Pierwszy pierścień kompletu uzdrowiciela z Jarkendaru (+20 życia); łączy się z drugim pierścieniem i amuletem kasty.',
    'itri_addon_health_02': 'Drugi pierścień kompletu uzdrowiciela z Jarkendaru (+20 życia); łączy się z pierwszym pierścieniem i amuletem kasty.',
    'itpo_health_01': 'Podstawowa esencja lecznicza warzona przez alchemików Khorinis do szybkiego opatrzenia ran.',
    'itpo_health_02': 'Silniejszy ekstrakt leczniczy, polecany na polowania w głębi lasów i za portalem.',
    'itpo_health_03': 'Skoncentrowany eliksir leczniczy na najcięższe wyprawy przeciwko smokom i nieumarłym.',
    'itpo_mana_01': 'Podstawowa esencja magiczna pozwalająca szybko odzyskać część many między starciami.',
    'itpo_mana_02': 'Mocniejszy ekstrakt many warzony dla magów rzucających zaklęcia wyższych kręgów.',
    'itpo_mana_03': 'Silny eliksir duchowy odnawiający duży zapas many podczas długich walk z bossami.',
    'itpo_perm_str': 'Alchemiczny eliksir o trwałym działaniu w oryginale; pozostaje wpisem referencyjnym bez darmowych bonusów.',
    'itpo_perm_mana': 'Rzadka mikstura trwałego wzmocnienia ducha z oryginału; w katalogu wyłącznie jako zapis źródłowy.',
    'itmi_portalring_addon': 'Starożytny kamienny ornament Budowniczych służący do otwarcia przejścia w głąb Jarkendaru.',
    'itmi_ornament_addon': 'Fragment zdobionego pierścienia Budowniczych odnajdywany w ruinach wyspy.',
    'itmi_ornament_addon_vatras': 'Część ornamentu przekazana na badania Kręgowi Wody w mieście Khorinis.',
    'itmi_goldplate': 'Błyszczący złoty talerz z dawnych skarbów Budowniczych, ceniony przez kolekcjonerów i paserów.',
    'itmi_goldplate_mis': 'Złoty talerz ze znalezisk w Jarkendarze, wpisany w rejestrze jako pamiątka wyprawowa.',
}

SECTION_FALLBACKS = {
    'Broń jednoręczna': 'Jednoręczny oręż znany z wyspy Khorinis',
    'Broń dwuręczna': 'Dwuręczny oręż wymagający pewnego chwytu',
    'Łuki': 'Łuk myśliwski lub bojowy używany na szlakach wyspy',
    'Kusze': 'Kusza naciągowa spotykana w garnizonach i na polowaniach',
    'Pociski': 'Amunicja dystansowa na polowania i wyprawy',
    'Zbroje i ubrania': 'Okrycie lub pancerz noszony przez mieszkańców i gildie Khorinis',
    'Pasy': 'Pas wzmacniający ochronę i dopasowanie rynsztunku',
    'Amulety i pierścienie': 'Ozdoba lub talizman z warsztatów złotników i dawnych ruin',
    'Runy': 'Kamień runiczny zapisujący inkantację magiczną',
    'Zwoje': 'Jednorazowy zwój z zapisanym zaklęciem',
    'Mikstury': 'Mikstura alchemiczna znana z pracowni wyspy',
    'Jedzenie': 'Prowiant i napitki spotykane w karczmach oraz obozach',
    'Rośliny': 'Zioło zbierane na łąkach, w lasach i ruinach Khorinis',
    'Trofea': 'Trofeum łowieckie pozyskiwane z bestii wyspy',
    'Kamienne tablice': 'Starożytna kamienna tablica Budowniczych z zapomnianej doliny',
    'Pisma': 'List, księga lub zapisek krążący wśród mieszkańców wyspy',
    'Mapy': 'Mapa ułatwiająca orientację na traktach Khorinis i okolic',
    'Klucze': 'Klucz do zamkniętej skrzyni, bramy lub komnaty',
    'Pojemniki': 'Sakiewka lub skrzynka na zapasy i drobiazgi',
    'Przedmioty związane z zadaniami': 'Przedmiot zleceniowy związany ze sprawami mieszkańców wyspy',
    'Pozostałe': 'Przedmiot codziennego użytku lub osobliwość znaleziona na wyspie',
}


def describe(code, kind, section, facts, *, active=False, technical=False, gate='joined', faction='', set_label='', restore=None):
    key = code.lower()
    if key in CURATED_DESCRIPTIONS:
        return CURATED_DESCRIPTIONS[key]
    if key.startswith('itmw_beliarweapon_'):
        return 'Mroczne ostrze związane z kultem Beliara; jego zmienna moc pozostaje wyłącznie w zapisie encyklopedycznym.'
    if technical:
        return 'Techniczny wpis źródłowy zachowany wyłącznie dla kompletności katalogu kodów Gothic II: Noc Kruka.'

    base = SECTION_FALLBACKS.get(section, 'Przedmiot odnotowany w katalogu Gothic II: Noc Kruka')
    parts = [base]

    if set_label:
        parts.append(f'w parze z elementem „{set_label}” zapewnia dodatkową ochronę')
    elif faction and faction in FACTION_LABELS:
        parts.append(f'związany ze strukturami {FACTION_LABELS[faction]}')
    elif gate == 'jarkendar' and active:
        parts.append('dostępny po otwarciu portalu do Jarkendaru')

    if restore:
        rest_parts = []
        if restore.get('health'):
            rest_parts.append(f'{restore["health"]} zdrowia')
        if restore.get('health_percent'):
            rest_parts.append(f'{restore["health_percent"]}% zdrowia')
        if restore.get('mana'):
            rest_parts.append(f'{restore["mana"]} many')
        if restore.get('mana_percent'):
            rest_parts.append(f'{restore["mana_percent"]}% many')
        if rest_parts:
            parts.append('odnawia ' + ' i '.join(rest_parts))
    elif kind in {'rune', 'scroll'} and facts.get('source_circle'):
        parts.append(f'przypisany w oryginale do kręgu {facts["source_circle"]}')
    elif active:
        highlights = []
        if facts.get('damage'):
            highlights.append(f'obrażenia {facts["damage"]}')
        if facts.get('weapon_prot'):
            highlights.append(f'ochrona przed bronią {facts["weapon_prot"]}')
        for stat_key, label in (('strength_bonus', 'siła'), ('dexterity_bonus', 'zręczność'), ('mana_bonus', 'mana'), ('life_bonus', 'życie')):
            if facts.get(stat_key):
                highlights.append(f'+{facts[stat_key]} {label}')
        if highlights:
            parts.append(', '.join(highlights[:3]))
    else:
        if kind in {'weapon', 'armor', 'ring', 'amulet', 'belt', 'consumable'}:
            parts.append('obecnie wyłącznie jako zapis referencyjny poza zwykłym handlem')
        elif kind in {'rune', 'scroll'}:
            parts.append('zapis źródłowy katalogu magii poza aktywnym obrotem kupca')
        elif kind == 'quest':
            parts.append('wpis archiwalny z rejestru spraw wyspy')
        else:
            parts.append('pozycja referencyjna katalogu wyspy')

    sentence = '; '.join(parts) + '.'
    return sentence[:240]
