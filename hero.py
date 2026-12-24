"""MapLab individual heroes. All mutations execute on the campaign server."""
from header_common import *
from header_operations import *
from header_items import *
from header_troops import *
from module_constants import *

READ, SWAP, ATTRIBUTE, SKILL, WEAPON = range(20, 25)
BEGIN, ITEM, STAT, END = range(30, 34)
VERSION, LAST_WIN, LAST_XP, LAST_GOLD, LAST_LOOT = range(320, 325)
SIM_PAID = 320                 # Only dynamic bandit parties.
CHANNEL = multiplayer_event_multiplayer_campaign_server_events
REQUEST = multiplayer_event_multiplayer_campaign_client_events
PAGE = 9
ATTRS = ['Strength', 'Agility', 'Intelligence', 'Charisma']
SKILLS = [('ironflesh', 0), ('power_strike', 0), ('power_draw', 0),
          ('power_throw', 0), ('riding', 1), ('shield', 1), ('athletics', 1),
          ('inventory_management', 2), ('leadership', 3)]
WEAPONS = ['One handed', 'Two handed', 'Polearms', 'Archery', 'Crossbows', 'Throwing']
KIT = [(0, 'falchion'), (1, 'wooden_shield'), (4, 'nomad_cap'),
       (5, 'leather_jerkin'), (6, 'leather_boots'), (10, 'hunting_bow'),
       (11, 'arrows'), (12, 'staff'), (13, 'bread'), (14, 'saddle_horse')]


def init():
    ops = [(store_script_param, ':hero', 1), (try_begin,),
           (troop_slot_eq, ':hero', VERSION, 0),
           (troop_set_slot, ':hero', VERSION, 1),
           (troop_get_inventory_capacity, ':cap', ':hero'),
           (assign, ':empty', 1),
           (try_for_range, ':i', 0, ':cap'),
               (troop_get_inventory_slot, ':item', ':hero', ':i'),
               (ge, ':item', 0), (assign, ':empty', 0),
           (try_end,),
           (eq, ':empty', 1), (gt, ':cap', 14)]
    for slot, item in KIT:
        ops.append((troop_set_inventory_slot, ':hero', slot, 'itm_' + item))
    return ops + [(troop_add_gold, ':hero', 100),
                  (troop_get_attribute_points, ':ap', ':hero'), (val_add, ':ap', 2),
                  (troop_set_attribute_points, ':hero', ':ap'),
                  (troop_get_skill_points, ':sp', ':hero'), (val_add, ':sp', 1),
                  (troop_set_skill_points, ':hero', ':sp'),
                  (try_end,)]


def eligible():
    # reg0 is true for empty slots, backpacks or compatible usable gear.
    return [
        (store_script_param, ':hero', 1), (store_script_param, ':item', 2),
        (store_script_param, ':dest', 3), (assign, reg0, 0),
        (try_begin,),
            (this_or_next | lt, ':item', 0), (ge, ':dest', 10),
            (assign, reg0, 1),
        (else_try,),
            (item_get_type, ':kind', ':item'), (item_get_difficulty, ':need', ':item'),
            (assign, ':fits', 0),
            (try_begin,), (lt, ':dest', 4),
                (this_or_next | is_between, ':kind', itp_type_one_handed_wpn, itp_type_goods),
                (is_between, ':kind', itp_type_pistol, itp_type_animal),
                (assign, ':fits', 1),
            (else_try,), (is_between, ':dest', 4, 8),
                (store_add, ':armor', ':dest', itp_type_head_armor - 4),
                (eq, ':kind', ':armor'), (assign, ':fits', 1),
            (else_try,), (eq, ':dest', ek_horse), (eq, ':kind', itp_type_horse),
                (assign, ':fits', 1),
            (try_end,),
            (eq, ':fits', 1),
            (try_begin,), (eq, ':kind', itp_type_horse),
                (store_skill_level, ':ability', 'skl_riding', ':hero'),
            (else_try,), (eq, ':kind', itp_type_shield),
                (store_skill_level, ':ability', 'skl_shield', ':hero'),
            (else_try,), (eq, ':kind', itp_type_bow),
                (store_skill_level, ':ability', 'skl_power_draw', ':hero'),
            (else_try,), (eq, ':kind', itp_type_thrown),
                (store_skill_level, ':ability', 'skl_power_throw', ':hero'),
            (else_try,),
                (store_attribute_level, ':ability', ':hero', ca_strength),
            (try_end,),
            (ge, ':ability', ':need'), (assign, reg0, 1),
        (try_end,),
    ]


def read_slot(slot, prefix):
    return [
        (troop_get_inventory_slot, ':' + prefix, ':hero', slot),
        (assign, ':' + prefix + 'mod', 0), (assign, ':' + prefix + 'qty', 0),
        (try_begin,), (ge, ':' + prefix, 0),
            (troop_get_inventory_slot_modifier, ':' + prefix + 'mod', ':hero', slot),
            (troop_inventory_slot_get_item_amount, ':' + prefix + 'qty', ':hero', slot),
        (try_end,),
    ]


def write_slot(slot, prefix):
    return [
        (troop_set_inventory_slot, ':hero', slot, ':' + prefix),
        (try_begin,), (ge, ':' + prefix, 0),
            (troop_set_inventory_slot_modifier, ':hero', slot, ':' + prefix + 'mod'),
            (gt, ':' + prefix + 'qty', 0),
            (troop_inventory_slot_set_item_amount, ':hero', slot, ':' + prefix + 'qty'),
        (try_end,),
    ]


def change():
    # Parameters: server-derived troop, operation, two arguments, expected revision.
    # reg0: 0 success, 1 stale, 2 incompatible gear, 3 no points or cap reached.
    ops = [(store_script_param, key, i + 1)
           for i, key in enumerate((':hero', ':op', ':a', ':b', ':version'))]
    ops += [
        (assign, ':status', 1),
        (try_begin,),
            (gt, ':version', 0), (troop_slot_eq, ':hero', VERSION, ':version'),
            (assign, ':status', 2),
            (try_begin,), (eq, ':op', SWAP),
                (troop_get_inventory_capacity, ':cap', ':hero'),
                (is_between, ':a', 0, ':cap'), (is_between, ':b', 0, ':cap'),
                (neq, ':a', ':b'), (neq, ':a', ek_food), (neq, ':b', ek_food),
    ] + read_slot(':a', 'src') + read_slot(':b', 'dst') + [
                (ge, ':src', 0),
                (call_script, 'script_ml_fits', ':hero', ':src', ':b'), (eq, reg0, 1),
                (call_script, 'script_ml_fits', ':hero', ':dst', ':a'), (eq, reg0, 1),
    ] + write_slot(':b', 'src') + write_slot(':a', 'dst') + [
                (assign, ':status', 0),
            (else_try,), (eq, ':op', ATTRIBUTE), (is_between, ':a', 0, 4),
                (assign, ':status', 3),
                (troop_get_attribute_points, ':points', ':hero'), (gt, ':points', 0),
                (store_attribute_level, ':value', ':hero', ':a'), (lt, ':value', 63),
                (troop_raise_attribute, ':hero', ':a', 1),
                (val_sub, ':points', 1), (troop_set_attribute_points, ':hero', ':points'),
                (assign, ':status', 0),
            (else_try,), (eq, ':op', SKILL), (is_between, ':a', 0, len(SKILLS)),
                (assign, ':status', 3),
                (troop_get_skill_points, ':points', ':hero'), (gt, ':points', 0),
    ]
    for i, (name, attr) in enumerate(SKILLS):
        ops += [(try_begin,), (eq, ':a', i),
                (store_attribute_level, ':cap', ':hero', attr), (val_div, ':cap', 3),
                (store_skill_level, ':value', 'skl_' + name, ':hero'),
                (lt, ':value', 10), (lt, ':value', ':cap'),
                (troop_raise_skill, ':hero', 'skl_' + name, 1),
                (val_sub, ':points', 1), (troop_set_skill_points, ':hero', ':points'),
                (assign, ':status', 0), (try_end,)]
    return ops + [
            (else_try,), (eq, ':op', WEAPON), (is_between, ':a', 0, len(WEAPONS)),
                (assign, ':status', 3),
                (troop_get_proficiency_points, ':points', ':hero'), (gt, ':points', 0),
                (store_proficiency_level, ':value', ':hero', ':a'), (lt, ':value', 300),
                (troop_raise_proficiency_linear, ':hero', ':a', 1),
                (val_sub, ':points', 1), (troop_set_proficiency_points, ':hero', ':points'),
                (assign, ':status', 0),
            (try_end,),
            (eq, ':status', 0), (val_add, ':version', 1),
            (troop_set_slot, ':hero', VERSION, ':version'),
        (try_end,), (assign, reg0, ':status'),
    ]


def reward(shared=False):
    # The battle report and target are validated before calling this script.
    return [
        (store_script_param, ':hero', 1), (store_script_param, ':round', 2),
        (store_script_param, ':size', 3),
        (try_begin,), (gt, ':round', 0),
            (troop_get_slot, ':last', ':hero', LAST_WIN), (gt, ':round', ':last'),
            (troop_set_slot, ':hero', LAST_WIN, ':round'),
            (val_clamp, ':size', 1, 65),
            (store_mul, ':xp', ':size', 30), (val_add, ':xp', 100),
            (store_mul, ':gold', ':size', 5), (val_add, ':gold', 20),
    ] + ([
            (store_script_param, ':share', 4),
            (val_add, ':gold', ':share'), (val_div, ':gold', 2),
    ] if shared else []) + [
            (assign, ':loot', 'itm_smoked_fish'),
            (try_begin,), (ge, ':size', 20), (assign, ':loot', 'itm_tools'),
            (else_try,), (ge, ':size', 8), (assign, ':loot', 'itm_wool'), (try_end,),
    ] + ([
            (store_script_param, ':pool', 5),
            (assign, reg51, ':share'),
            (dict_get_int, ':drop', ':pool', '@armor{reg51}', -1),
            (try_begin,), (is_between, ':drop', 1, all_items_end),
                (item_get_type, ':kind', ':drop'), (eq, ':kind', itp_type_body_armor),
                (assign, ':loot', ':drop'),
            (try_end,),
    ] if shared else []) + [
            (troop_get_inventory_capacity, ':cap', ':hero'),
            (assign, ':free', -1),
            (try_for_range, ':i', 10, ':cap'),
                (troop_get_inventory_slot, ':item', ':hero', ':i'), (lt, ':item', 0),
                (assign, ':free', ':i'), (assign, ':cap', 0),
            (try_end,),
            (try_begin,), (ge, ':free', 10),
                (troop_set_inventory_slot, ':hero', ':free', ':loot'),
            (else_try,),
                (assign, ':loot', -1), (val_add, ':gold', 25),
            (try_end,),
            (troop_set_slot, ':hero', LAST_LOOT, ':loot'),
            (troop_set_slot, ':hero', LAST_GOLD, ':gold'),
            (troop_set_slot, ':hero', LAST_XP, ':xp'),
            (add_xp_to_troop, ':xp', ':hero'), (troop_add_gold, ':hero', ':gold'),
            (troop_get_slot, ':rev', ':hero', VERSION), (val_add, ':rev', 1),
            (troop_set_slot, ':hero', VERSION, ':rev'),
        (try_end,),
    ]


def send(kind, a, b, c):
    return (multiplayer_send_4_int_to_player, ':peer', CHANNEL, kind, a, b, c)


def snapshot():
    ops = [
        (store_script_param, ':peer', 1), (store_script_param, ':hero', 2),
        (store_script_param, ':status', 3),
        (troop_get_slot, ':rev', ':hero', VERSION),
        (troop_get_inventory_capacity, ':cap', ':hero'),
        (store_troop_gold, ':gold', ':hero'),
        send(BEGIN, ':rev', ':cap', ':gold'),
        (try_for_range, ':slot', 0, ':cap'),
    ] + read_slot(':slot', 'row') + [
            (ge, ':row', 0),
            (store_mul, ':data', ':rowqty', 256), (val_add, ':data', ':rowmod'),
            send(ITEM, ':slot', ':row', ':data'),
        (try_end,),
        (store_character_level, ':level', ':hero'),
        (troop_get_xp, ':xp', ':hero'),
        send(STAT, 0, ':level', ':xp'),
        (store_add, ':next', ':level', 1), (get_level_boundary, ':need', ':next'),
        (store_troop_health, ':hp', ':hero'),
        send(STAT, 2, ':need', ':hp'),
        (troop_get_attribute_points, ':ap', ':hero'), (troop_get_skill_points, ':sp', ':hero'),
        send(STAT, 4, ':ap', ':sp'),
        (troop_get_proficiency_points, ':wp', ':hero'),
        send(STAT, 6, ':wp', 0),
        (troop_get_slot, ':lastxp', ':hero', LAST_XP),
        (troop_get_slot, ':lastgold', ':hero', LAST_GOLD),
        (troop_get_slot, ':loot', ':hero', LAST_LOOT),
        send(STAT, 28, ':lastxp', ':lastgold'),
        send(STAT, 30, ':loot', 0),
    ]
    stats = ([(store_attribute_level, ':hero', i) for i in range(4)] +
             [(store_skill_level, 'skl_' + key, ':hero') for key, base in SKILLS] +
             [(store_proficiency_level, ':hero', i) for i in range(len(WEAPONS))])
    for i in range(0, len(stats), 2):
        for offset, dest in enumerate((':v1', ':v2')):
            if i + offset < len(stats):
                row = stats[i + offset]
                ops.append((row[0], dest) + row[1:])
            else:
                ops.append((assign, dest, 0))
        ops.append(send(STAT, 8 + i, ':v1', ':v2'))
    return ops + [send(END, ':rev', ':status', 0)]


def handle():
    return [
        (store_script_param, ':peer', 1), (store_script_param, ':op', 2),
        (store_script_param, ':a', 3), (store_script_param, ':b', 4),
        (store_script_param, ':revision', 5),
        (try_begin,),
            (multiplayer_is_server,), (multiplayer_is_campaign,), (player_is_active, ':peer'),
            (player_get_troop_id, ':hero', ':peer'),
            (player_get_slot, ':identity', ':peer', slot_player_coop_opened_chests_end + 3),
            (is_between, ':identity', 1, players_number),
            (store_add, ':expected', multiplayer_campaign_player_troops_begin, ':identity'),
            (eq, ':expected', ':hero'),
            (assign, ':status', 0),
            (try_begin,), (neq, ':op', READ),
                (assign, ':status', 4),
                (eq, '$ml_locked', 0), (eq, '$field_pending', 0),
                (player_slot_eq, ':peer', slot_player_coop_opened_chests_end + 1, 0),
                (call_script, 'script_ml_change', ':hero', ':op', ':a', ':b', ':revision'),
                (assign, ':status', reg0),
            (try_end,),
            (call_script, 'script_ml_snapshot', ':peer', ':hero', ':status'),
        (try_end,),
    ]


def export():
    ops = [(store_script_param, ':table', 1), (store_script_param, ':hero', 2),
           (store_script_param, reg56, 3)]
    for key, count, getter in [('gear', 9, troop_get_inventory_slot),
                               ('attr', 4, store_attribute_level),
                               ('wp', 6, store_proficiency_level)]:
        ops += [(try_for_range, reg57, 0, count),
                (getter, ':value', ':hero', reg57),
                (dict_set_int, ':table', '@' + key + '{reg56}x{reg57}', ':value'),
                (try_end,)]
    for i, (name, attr) in enumerate(SKILLS):
        ops += [(store_skill_level, ':value', 'skl_' + name, ':hero'),
                (dict_set_int, ':table', '@skill{reg56}x%d' % i, ':value')]
    return ops


def install(scripts):
    scripts.extend([('ml_init_hero', init()), ('ml_fits', eligible()), ('ml_change', change()),
                    ('ml_reward', reward()), ('ml_snapshot', snapshot()), ('ml_handle', handle()),
                    ('ml_export', export()), ('ml_share', reward(True))])
