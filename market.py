"""Server-owned town markets. Prices stay fixed while either player shops."""
from hero import *

VISIT, BUY, SELL, HEAL, RANSOM = range(40, 45)
OPEN, GOODS, BAG, DONE = range(39, 43)
CASH, NEXT_DAY, SHELF = 340, 341, 342
RADIUS, BASE_CASH, RESTOCK = 2, 1500, 8
FEE, BOUNTY = 15, 30
CATALOG = [('bread', 15), ('smoked_fish', 22), ('grain', 32), ('wool', 60),
           ('salt', 85), ('iron', 120), ('tools', 165), ('oil', 230), ('velvet', 400),
           ('falchion', 95), ('sword_medieval_a', 230), ('wooden_shield', 55),
           ('crossbow', 190), ('bolts', 45), ('nomad_cap', 40),
           ('mail_shirt', 520), ('leather_boots', 65), ('courser', 600)]


def locate():
    return [
        (assign, ':town', -1), (assign, ':cash', 0), (assign, ':nearest', RADIUS + 1),
        (try_for_range, ':center', towns_begin, towns_end),
            (party_is_active, ':center'),
            (store_distance_to_party_from_party, ':distance', ':party', ':center'),
            (lt, ':distance', ':nearest'),
            (party_get_slot, ':siege', ':center', slot_center_is_besieged_by),
            (le, ':siege', 0),
            (assign, ':town', ':center'), (assign, ':nearest', ':distance'),
        (try_end,),
        (try_begin,), (ge, ':town', 0),
            (store_current_hours, ':hour'), (party_get_slot, ':due', ':town', NEXT_DAY),
            (try_begin,), (ge, ':hour', ':due'),
                (store_add, ':due', ':hour', 24), (party_set_slot, ':town', NEXT_DAY, ':due'),
                (party_set_slot, ':town', CASH, BASE_CASH),
                (try_for_range, ':shelf', SHELF, SHELF + len(CATALOG)),
                    (party_set_slot, ':town', ':shelf', RESTOCK),
                (try_end,),
            (try_end,),
            (party_get_slot, ':cash', ':town', CASH),
        (try_end,),
        (store_troop_gold, ':gold', ':hero'),
        (troop_get_inventory_capacity, ':cap', ':hero'),
        (troop_get_slot, ':rev', ':hero', VERSION)]


def quote():
    # The same operation list computes all displayed and settled prices.
    ops = [(assign, ':price', 0), (assign, ':item', -1), (try_begin,)]
    for i, (name, value) in enumerate(CATALOG):
        if i:
            ops.append((else_try,))
        ops += [(eq, ':index', i), (assign, ':item', 'itm_' + name),
                (assign, ':price', value)]
    return ops + [
        (try_end,),
        (store_sub, ':region', ':town', towns_begin), (val_mul, ':region', 3),
        (store_mul, ':offset', ':index', 2), (val_add, ':region', ':offset'),
        (val_mod, ':region', 5), (val_mul, ':region', 15), (val_add, ':region', 70),
        (val_mul, ':price', ':region'), (val_div, ':price', 100),
        (store_add, ':shelf', SHELF, ':index'),
        (party_get_slot, ':stock', ':town', ':shelf')]


def appraisal():
    ops = [(assign, ':index', -1), (assign, ':price', 0), (try_begin,)]
    for i, (name, unused) in enumerate(CATALOG):
        if i:
            ops.append((else_try,))
        ops += [(eq, ':goods', 'itm_' + name), (assign, ':index', i)]
    return ops + [
        (try_end,),
        (try_begin,), (ge, ':index', 0),
    ] + quote() + [
            (val_mul, ':price', 80), (val_div, ':price', 100),
        (else_try,),
            (item_has_property, ':goods', itp_merchandise),
            (item_get_value, ':price', ':goods'), (val_div, ':price', 3),
        (try_end,),
        (troop_inventory_slot_get_item_max_amount, ':maximum', ':hero', ':slot'),
        (try_begin,), (gt, ':maximum', 1),
            (troop_inventory_slot_get_item_amount, ':amount', ':hero', ':slot'),
            (val_min, ':amount', ':maximum'), (val_mul, ':price', ':amount'),
            (val_div, ':price', ':maximum'),
        (try_end,)]


def purchase():
    return [
        (assign, ':status', 4), (is_between, ':arg', 0, len(CATALOG)),
        (assign, ':index', ':arg'),
    ] + quote() + [
        (gt, ':stock', 0), (assign, ':status', 5), (ge, ':gold', ':price'),
        (assign, ':status', 6), (assign, ':free', -1),
        (try_for_range, ':slot', 10, ':cap'),
            (lt, ':free', 0), (troop_get_inventory_slot, ':old', ':hero', ':slot'),
            (lt, ':old', 0), (assign, ':free', ':slot'),
        (try_end,),
        (ge, ':free', 10), (troop_set_inventory_slot, ':hero', ':free', ':item'),
        (troop_get_inventory_slot, ':added', ':hero', ':free'), (eq, ':added', ':item'),
        (troop_set_inventory_slot_modifier, ':hero', ':free', 0),
        (val_sub, ':stock', 1), (party_set_slot, ':town', ':shelf', ':stock'),
        (assign, ':charge', ':price'), (assign, ':status', 0)]


def sale():
    return [
        (assign, ':status', 7), (is_between, ':arg', 10, ':cap'),
        (assign, ':slot', ':arg'), (troop_get_inventory_slot, ':goods', ':hero', ':slot'),
        (is_between, ':goods', 1, all_items_end),
    ] + appraisal() + [
        (gt, ':price', 0), (assign, ':status', 8), (ge, ':cash', ':price'),
        (assign, ':status', 7), (troop_set_inventory_slot, ':hero', ':slot', -1),
        (troop_get_inventory_slot, ':check', ':hero', ':slot'), (lt, ':check', 0),
        (try_begin,), (ge, ':index', 0),
            (val_add, ':stock', 1), (party_set_slot, ':town', ':shelf', ':stock'),
        (try_end,),
        (store_sub, ':charge', 0, ':price'), (assign, ':status', 0)]


def services():
    return [
        (else_try,), (eq, ':op', HEAL),
            (assign, ':status', 5), (ge, ':gold', FEE), (assign, ':status', 9),
            (party_get_num_companion_stacks, ':n', ':party'),
            (try_for_range, ':i', 1, ':n'),
                (party_stack_get_num_wounded, ':hurt', ':party', ':i'), (gt, ':hurt', 0),
                (party_stack_get_troop_id, ':type', ':party', ':i'), (neg | troop_is_hero, ':type'),
                (party_heal_members, ':party', ':type', 1),
                (party_stack_get_num_wounded, ':after', ':party', ':i'), (lt, ':after', ':hurt'),
                (assign, ':charge', FEE), (assign, ':status', 0), (assign, ':n', 0),
            (try_end,),
        (else_try,), (eq, ':op', RANSOM),
            (assign, ':status', 8), (ge, ':cash', BOUNTY), (assign, ':status', 10),
            (party_get_num_prisoner_stacks, ':n', ':party'),
            (try_for_range, ':i', 0, ':n'),
                (party_prisoner_stack_get_troop_id, ':type', ':party', ':i'),
                (neg | troop_is_hero, ':type'),
                (party_get_num_prisoners, ':before', ':party'),
                (party_remove_prisoners, ':party', ':type', 1),
                (party_get_num_prisoners, ':after', ':party'), (lt, ':after', ':before'),
                (assign, ':charge', -BOUNTY), (assign, ':status', 0), (assign, ':n', 0),
            (try_end,)]


def transact():
    return [
        (assign, ':status', 3),
        (try_begin,), (ge, ':town', 0),
            (assign, ':status', 0), (neq, ':op', VISIT),
            (assign, ':status', 1), (eq, ':target', ':town'), (eq, ':revision', ':rev'),
            (assign, ':status', 2), (eq, '$field_pending', 0),
            (party_get_battle_opponent, ':opponent', ':party'), (le, ':opponent', 0),
            (assign, ':charge', 0),
            (try_begin,), (eq, ':op', BUY),
    ] + purchase() + [
            (else_try,), (eq, ':op', SELL),
    ] + sale() + services() + [
            (try_end,),
            (eq, ':status', 0),
            (try_begin,), (gt, ':charge', 0),
                (troop_remove_gold, ':hero', ':charge'),
            (else_try,),
                (store_sub, ':credit', 0, ':charge'), (troop_add_gold, ':hero', ':credit'),
            (try_end,),
            (val_add, ':cash', ':charge'), (party_set_slot, ':town', CASH, ':cash'),
            (store_troop_gold, ':gold', ':hero'),
            (val_add, ':rev', 1), (troop_set_slot, ':hero', VERSION, ':rev'),
        (try_end,)]


def snapshot():
    return [
        send(OPEN, ':town', ':gold', ':cash'),
        (try_begin,), (ge, ':town', 0),
            (try_for_range, ':index', 0, len(CATALOG)),
    ] + quote() + [
                send(GOODS, ':index', ':stock', ':price'),
            (try_end,),
            (try_for_range, ':slot', 10, ':cap'),
                (troop_get_inventory_slot, ':goods', ':hero', ':slot'),
                (is_between, ':goods', 1, all_items_end),
    ] + appraisal() + [
                send(BAG, ':slot', ':goods', ':price'),
            (try_end,),
        (try_end,), send(DONE, ':rev', ':cap', ':status')]


def handle():
    return [
        (store_script_param, ':peer', 1), (store_script_param, ':op', 2),
        (store_script_param, ':target', 3), (store_script_param, ':arg', 4),
        (store_script_param, ':revision', 5),
        (try_begin,), (multiplayer_is_server,), (multiplayer_is_campaign,),
            (player_is_active, ':peer'), (eq, '$ml_locked', 0),
            (player_get_slot, ':id', ':peer', slot_player_coop_opened_chests_end + 3),
            (is_between, ':id', 1, players_number),
            (player_get_troop_id, ':hero', ':peer'), (player_get_party_id, ':party', ':peer'),
            (store_add, ':expected', multiplayer_campaign_player_troops_begin, ':id'),
            (eq, ':hero', ':expected'),
            (store_add, ':expected', multiplayer_campaign_player_parties_begin, ':id'),
            (eq, ':party', ':expected'), (party_is_active, ':party'),
    ] + locate() + [
            (try_begin,), (player_slot_eq, ':peer', slot_player_coop_opened_chests_end + 1, 0),
    ] + transact() + [
            (else_try,), (assign, ':status', 2), (try_end,),
    ] + snapshot() + [(try_end,)]


def receive():
    return [
        (else_try,), (is_between, ':event_type', OPEN, DONE + 1),
            (neg | multiplayer_is_server,), (eq, '$sheet_open', 1), (eq, '$market_mode', 1),
            (store_script_param, reg51, 2), (store_script_param, ':x', 3),
            (store_script_param, ':y', 4),
            (try_begin,), (eq, ':event_type', OPEN),
                (dict_clear, '$sheet_data'), (assign, '$market_center', reg51),
                (assign, '$sheet_gold', ':x'), (assign, '$market_cash', ':y'),
            (else_try,), (eq, ':event_type', GOODS),
                (dict_set_int, '$sheet_data', '@stock{reg51}', ':x'),
                (dict_set_int, '$sheet_data', '@ask{reg51}', ':y'),
            (else_try,), (eq, ':event_type', BAG),
                (dict_set_int, '$sheet_data', '@item{reg51}', ':x'),
                (dict_set_int, '$sheet_data', '@price{reg51}', ':y'),
            (else_try,),
                (assign, '$sheet_version', reg51), (assign, '$sheet_capacity', ':x'),
                (assign, '$sheet_status', ':y'), (assign, '$sheet_selected', -1),
                (assign, '$sheet_ready', 1), (assign, '$sheet_redraw', 1),
            (try_end,)]


def ask(action, arg=0):
    return [(assign, '$sheet_ready', 0), (assign, '$sheet_redraw', 0),
            (assign, '$sheet_selected', -1),
            (overlay_set_text, '$sheet_notice', '@Checking town market...'),
            (multiplayer_send_4_int_to_server, REQUEST, action, '$market_center', arg, '$sheet_version')]


def controls(label):
    ops = label('$market_toggle', 'Town', 800, 681, 1080, True)
    for name, title, x in [('heal', 'Heal one soldier (-15)', 62), ('ransom', 'Ransom one prisoner (+30)', 523)]:
        key = '$market_' + name
        ops += label(key, title, x, 156, 850, True)
        ops.append((overlay_set_display, key, 0))
    ops += label('$market_category', 'Equipment', 535, 681, 960, True)
    return ops + [(assign, '$market_center', -1), (assign, '$market_offset', 0),
                  (overlay_set_display, '$market_category', 0)]


def actions():
    return [
        (else_try,), (eq, ':button', '$market_toggle'),
            (assign, '$sheet_page', 0), (assign, '$sheet_selected', -1),
            (try_begin,), (eq, '$market_mode', 0),
                (assign, '$market_mode', 1),
    ] + ask(VISIT) + [
            (else_try,), (assign, '$market_mode', 0),
                (assign, '$sheet_ready', 0),
                (multiplayer_send_4_int_to_server, REQUEST, READ, 0, 0, 0),
            (try_end,),
        (else_try,), (eq, ':button', '$market_category'), (eq, '$market_mode', 1),
            (eq, '$sheet_ready', 1),
            (store_sub, '$market_offset', PAGE, '$market_offset'),
            (assign, '$sheet_selected', -1), (assign, '$sheet_status', 0),
            (assign, '$sheet_redraw', 1),
        (else_try,), (eq, ':button', '$sheet_refresh'), (eq, '$market_mode', 1),
    ] + ask(VISIT) + [
        (else_try,), (eq, '$market_mode', 1), (eq, '$sheet_ready', 1),
            (this_or_next | eq, ':button', '$market_heal'), (eq, ':button', '$market_ransom'),
            (try_begin,), (eq, ':button', '$market_heal'),
    ] + ask(HEAL) + [
            (else_try,),
    ] + ask(RANSOM) + [(try_end,)]


def click(left):
    checks = [
        (store_add, reg52, reg51, '$market_offset'),
        (dict_get_int, ':stock', '$sheet_data', '@stock{reg52}', 0), (gt, ':stock', 0),
    ] if left else [
        (dict_get_int, ':price', '$sheet_data', '@price{reg51}', 0), (gt, ':price', 0)]
    return [
        (try_begin,), (eq, '$market_mode', 1),
            (ge, '$market_center', 0),
    ] + checks + [
            (try_begin,), (eq, '$sheet_selected', reg51),
    ] + ask(BUY if left else SELL, reg52 if left else reg51) + [
            (else_try,), (assign, '$sheet_selected', reg51),
                (assign, '$sheet_redraw', 1), (assign, '$sheet_status', 11),
            (try_end,),
        (else_try,), (eq, '$market_mode', 0)]


def draw():
    ops = [
        (overlay_set_text, '$market_toggle', '@Inventory'),
        (overlay_set_display, '$market_category', 1),
        (try_begin,), (eq, '$market_offset', 0),
            (overlay_set_text, '$market_title', '@Goods'),
            (overlay_set_text, '$market_category', '@Equipment'),
        (else_try,),
            (overlay_set_text, '$market_title', '@Equipment'),
            (overlay_set_text, '$market_category', '@Goods'),
        (try_end,),
        (overlay_set_text, '$market_heading', '@Buy     /     stock     /     price'),
        (overlay_set_display, '$sheet_loot', 0),
        (overlay_set_text, '$sheet_summary', '@Move near an open town and press Refresh.'),
        (overlay_set_display, '$market_heal', 0), (overlay_set_display, '$market_ransom', 0),
        (store_add, reg52, '$sheet_page', 1),
        (overlay_set_text, '$sheet_pack', '@Sell from backpack     /     Page {reg52}'),
        (try_begin,), (ge, '$market_center', 0),
            (str_store_party_name, s51, '$market_center'), (assign, reg52, '$sheet_gold'),
            (assign, reg53, '$market_cash'),
            (overlay_set_text, '$sheet_summary', '@{s51}      Your denars: {reg52}      Merchant: {reg53}'),
            (overlay_set_display, '$market_heal', 1), (overlay_set_display, '$market_ransom', 1),
        (try_end,)]
    for i in range(PAGE * 2):
        key = '$sheet_row%d' % i
        ops += [(overlay_set_display, key, 0), (try_begin,), (ge, '$market_center', 0)]
        if i < PAGE:
            ops += [(assign, reg51, i), (store_add, reg54, reg51, '$market_offset'),
                    (try_begin,), (eq, '$market_offset', 0),
                        (str_store_item_name, s51, 'itm_' + CATALOG[i][0]),
                    (else_try,),
                        (str_store_item_name, s51, 'itm_' + CATALOG[i + PAGE][0]),
                    (try_end,),
                    (dict_get_int, reg52, '$sheet_data', '@stock{reg54}', 0),
                    (dict_get_int, reg53, '$sheet_data', '@ask{reg54}', 0),
                    (overlay_set_text, key, '@{s51}     x{reg52}     {reg53} d')]
        else:
            ops += [(store_mul, reg51, '$sheet_page', PAGE), (val_add, reg51, 10 + i - PAGE),
                    (dict_get_int, ':item', '$sheet_data', '@item{reg51}', -1), (gt, ':item', 0),
                    (str_store_item_name, s51, ':item'),
                    (dict_get_int, reg53, '$sheet_data', '@price{reg51}', 0),
                    (overlay_set_text, key, '@{s51}     {reg53} d')]
        ops += [(overlay_set_display, key, 1), (overlay_set_color, key, 0x302318),
                (eq, '$sheet_selected', reg51), (overlay_set_color, key, 0x842811), (try_end,)]
    messages = ['Choose an item, then click it again to trade. Refresh for current stock.',
                'Inventory or town changed. Check the new offer.', 'Finish the encounter first.',
                'No open town nearby.', 'Sold out. Try another town or wait for restocking.',
                'Not enough denars.', 'Backpack full.', 'This item cannot be sold.',
                'Merchant has insufficient funds.', 'No wounded soldiers to heal.',
                'No regular prisoners to ransom.', 'Click the highlighted item again to confirm this trade.']
    for code, text in enumerate(messages):
        ops += [(try_begin,), (eq, '$sheet_status', code),
                (overlay_set_text, '$sheet_notice', '@' + text), (try_end,)]
    return ops


def reset():
    return [(overlay_set_display, '$market_category', 0),
            (overlay_set_text, '$market_title', '@Inventory'),
            (overlay_set_text, '$market_heading', '@Equipment'),
            (overlay_set_text, '$market_toggle', '@Town'),
            (overlay_set_display, '$market_heal', 0), (overlay_set_display, '$market_ransom', 0),
            (overlay_set_display, '$sheet_loot', 1)]
