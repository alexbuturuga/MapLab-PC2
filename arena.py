"""Dedicated two-human skirmish. WSE2 dictionaries stay on the host."""
from header_common import *
from header_operations import *
from header_mission_templates import *
from module_constants import *
import hero

ORDER = '@ml3order'
REPORT = '@ml3report'
HEART = '@ml3arena'
LIMIT = 64
CONTINGENT = 16
ROSTER_SLOT = 40
DEAD, WOUNDED = 1, 2
VICTORY, DEFEAT, CANCEL = 1, 2, 3


def connect(campaign=0):
    # This file is local to each client. The campaign cannot supply a redirect.
    return [
        (dict_create, ':cfg'),
        (dict_load_file, ':cfg', '@ml3local', 0, 1),
        (dict_get_str, s48, ':cfg', '@campaign' if campaign else '@address'),
        (dict_get_str, s49, ':cfg', '@password'),
        (dict_free, ':cfg'),
        (try_begin,),
            (neg | str_is_empty, s48), (neg | str_is_empty, s49),
            (multiplayer_connect_to_server, s48, s49, campaign),
        (else_try,),
            (display_message, '@Run Configure.cmd first.'),
        (try_end,),
        (str_clear, s49),
    ]


FIELD_SYNC = 126
FIELD_READY = slot_player_coop_opened_chests_end + 4


def travel_events():
    # Server challenges the two named clients. Only a loaded mission answers.
    return [
        (try_begin,),
            (eq, ':event_type', FIELD_SYNC), (neg | multiplayer_is_campaign,),
            (store_script_param, ':round', 3), (gt, ':round', 0),
            (store_script_param, ':state', 4),
            (try_begin,),
                (multiplayer_is_server,),
                (eq, ':state', -1), (eq, '$arena_phase', 1),
                (eq, ':round', '$arena_id'), (player_is_active, ':player_no'),
                (player_set_slot, ':player_no', FIELD_READY, ':round'),
            (else_try,),
                (neg | multiplayer_is_server,), (eq, ':player_no', 0),
                (eq, '$travel_back', 0),
                (try_begin,),
                    (eq, ':state', 0),
                    (assign, '$travel_round', ':round'),
                    (multiplayer_send_2_int_to_server, FIELD_SYNC, ':round', -1),
                (else_try,),
                    (eq, '$travel_round', ':round'),
                    (is_between, ':state', VICTORY, CANCEL + 1),
                    (store_mission_timer_a, '$travel_back'),
                    (val_add, '$travel_back', 3),
                (try_end,),
            (try_end,),
        (try_end,),
    ]


def signal(state):
    ops = []
    for peer in (':a', ':b'):
        ops += [(try_begin,), (gt, peer, 0), (player_is_active, peer),
                (multiplayer_send_2_int_to_player, peer, FIELD_SYNC, '$arena_id', state),
                (try_end,)]
    return ops


def broadcast(message):
    return [(try_for_players, ':recipient', 1),
            (multiplayer_send_string_to_player, ':recipient',
             multiplayer_event_show_server_message, message),
            (try_end,), (display_message, message)]


def initialize():
    return [
        (multiplayer_is_server,),
        (dict_create, '$arena_order'),
        (dict_create, '$arena_report'),
        (dict_create, '$arena_clock'),
        (assign, '$arena_phase', 0),
        (assign, '$arena_started', 0),
        (assign, '$arena_last', 0),
        (team_set_relation, 0, 1, -1),
        (team_set_relation, 1, 0, -1),
        (display_message, '@LAB3 arena initialized'),
    ]


def check_players():
    # Only the two invited profiles may spawn.
    return [
        (assign, ':a', -1), (assign, ':b', -1),
        (dict_get_str, s40, '$arena_order', '@leader'),
        (dict_get_str, s41, '$arena_order', '@partner'),
        (try_for_players, ':peer', 1),
            (str_store_player_username, s42, ':peer'),
            (try_begin,),
                (str_equals, s40, s42), (assign, ':a', ':peer'),
            (else_try,),
                (str_equals, s41, s42), (assign, ':b', ':peer'),
            (try_end,),
        (try_end,),
    ]


def ready(peer):
    return [(gt, peer, 0), (player_slot_eq, peer, FIELD_READY, '$arena_id')]


def spawn(peer, entry):
    # Each player has an isolated troop record in the dedicated arena process.
    unit = 'trp_player_%04d' % (entry + 1)
    ops = [(assign, reg56, entry)]
    for key, count, setter, default in [('attr', 4, troop_set_attribute, 4),
                                        ('wp', 6, troop_set_proficiency, 15)]:
        ops += [(try_for_range, reg57, 0, count),
                (dict_get_int, ':value', '$arena_order', '@' + key + '{reg56}x{reg57}', default),
                (setter, unit, reg57, ':value'), (try_end,)]
    for i, (name, attr) in enumerate(hero.SKILLS):
        ops += [(dict_get_int, ':value', '$arena_order', '@skill{reg56}x%d' % i, 0),
                (troop_set_skill, unit, 'skl_' + name, ':value')]
    return ops + [(player_set_team_no, peer, 0), (player_set_troop_id, peer, unit),
                  (try_for_range, reg57, 0, 9),
                      (dict_get_int, ':item', '$arena_order', '@gear{reg56}x{reg57}', -1),
                      (is_between, ':item', 0, all_items_end),
                      (player_add_spawn_item, peer, reg57, ':item'),
                  (try_end,),
                  (player_spawn_new_agent, peer, entry)]


def tick():
    return [
        (multiplayer_is_server,),
        (get_time, ':now'),
        (try_begin,),
            (ge, ':now', '$arena_next_heartbeat'),
            (store_add, '$arena_next_heartbeat', ':now', 3),
            (dict_set_int, '$arena_clock', '@time', ':now'),
            (dict_save, '$arena_clock', HEART, 1),
        (try_end,),
        (try_begin,),
            (eq, '$arena_phase', 0),
            (ge, ':now', '$arena_poll'),
            (store_add, '$arena_poll', ':now', 1),
            (dict_clear, '$arena_order'),
            (dict_load_file, '$arena_order', ORDER, 0, 1),
            (dict_get_int, ':id', '$arena_order', '@id', 0),
            (gt, ':id', 0), (neq, ':id', '$arena_last'),
            (dict_get_int, ':until', '$arena_order', '@expiry', 0),
            (gt, ':until', ':now'),
            (dict_get_int, ':count', '$arena_order', '@count', 0),
            (is_between, ':count', 1, LIMIT + 1),
            (dict_clear, '$arena_report'),
            (dict_load_file, '$arena_report', REPORT, 0, 1),
            (dict_get_int, ':done', '$arena_report', '@id', 0),
            (neq, ':done', ':id'),
            (assign, '$arena_id', ':id'),
            (assign, '$arena_expected', ':count'),
            (dict_get_int, '$army_total', '$arena_order', '@allies', 0),
            (is_between, '$army_total', 0, CONTINGENT * 2 + 1),
            (assign, '$arena_deadline', ':until'),
            (assign, '$arena_phase', 1),
            (store_add, '$travel_wait', ':now', 120),
            (assign, '$travel_ping', 0),
            (assign, '$arena_killed', 0),
            (dict_clear, '$arena_report'),
            (assign, reg50, ':id'), (assign, reg51, ':count'),
            (display_message, '@LAB3 accepted {reg50} enemies {reg51}'),
        (try_end,),
        (gt, '$arena_phase', 0),
        (assign, ':result', 0),
        (try_begin,),
            (ge, ':now', '$arena_check'),
            (store_add, '$arena_check', ':now', 2),
            (dict_clear, '$arena_clock'),
            (dict_load_file, '$arena_clock', ORDER, 0, 1),
            (dict_get_int, ':active', '$arena_clock', '@id', 0),
            (dict_clear, '$arena_clock'),
            (neq, ':active', '$arena_id'),
            (assign, '$arena_deadline', 0),
        (try_end,),
        (try_begin,),
            (eq, '$arena_phase', 3),
            (assign, ':result', '$travel_result'),
        (else_try,),
            (eq, '$arena_phase', 1), (ge, ':now', '$travel_wait'),
            (assign, ':result', CANCEL),
        (else_try,),
            (ge, ':now', '$arena_deadline'),
            (assign, ':result', CANCEL),
        (else_try,),
            (eq, '$arena_phase', 1),
    ] + check_players() + [
            (try_begin,), (ge, ':now', '$travel_ping'),
                (store_add, '$travel_ping', ':now', 1),
    ] + signal(0) + [
            (try_end,),
    ] + ready(':a') + ready(':b') + [
            (neq, ':a', ':b'),
            (assign, '$arena_phase', 2),
            (assign, '$arena_created', 0),
            (assign, '$arena_killed', 0),
            (assign, '$arena_sent', 0),
            (assign, '$army_sent', 0), (assign, '$army_spawned', 0),
            (dict_clear, '$arena_report'),
            (store_add, '$arena_spawn_deadline', ':now', 90),
    ] + spawn(':a', 0) + spawn(':b', 1) + broadcast('@Both players ready. Defeat the bandits!') + [
        (else_try,),
            (eq, '$arena_phase', 2),
            (assign, ':alive', 0),
            (try_for_agents, ':agent'),
                (agent_is_alive, ':agent'), (agent_is_human, ':agent'),
                (this_or_next | eq, '$arena_started', 1),
                (neg | agent_is_non_player, ':agent'),
                (agent_get_team, ':side', ':agent'), (eq, ':side', 0),
                (val_add, ':alive', 1),
            (try_end,),
            (try_begin,),
                (eq, '$arena_started', 0),
                (eq, ':alive', 2),
                (assign, '$arena_started', 1),
            (try_end,),
            (try_begin,),
                (eq, '$arena_started', 1),
                (eq, '$arena_killed', '$arena_expected'),
                (eq, '$arena_created', '$arena_expected'),
                (assign, ':result', VICTORY),
            (else_try,),
                (eq, '$arena_started', 1),
                (eq, '$army_spawned', '$army_total'),
                (eq, ':alive', 0),
                (assign, ':result', DEFEAT),
            (else_try,),
                (ge, ':now', '$arena_spawn_deadline'),
                (this_or_next | eq, '$arena_started', 0),
                (lt, '$arena_created', '$arena_expected'),
                (assign, ':result', CANCEL),
            (else_try,),
                (eq, '$arena_started', 1),
                (lt, '$army_spawned', '$army_total'),
                (eq, '$army_sent', '$army_spawned'),
                (assign, reg50, '$army_sent'),
                (dict_get_int, ':type', '$arena_order', '@ally{reg50}', -1),
                (ge, ':type', 0),
                (store_current_scene, ':scene'), (modify_visitors_at_site, ':scene'),
                (val_add, '$army_sent', 1),
                (add_visitors_to_current_scene, 0, ':type', 1, 0, -1),
            (else_try,),
                (eq, '$arena_started', 1), (eq, '$army_spawned', '$army_total'),
                (lt, '$arena_sent', '$arena_expected'),
                (eq, '$arena_sent', '$arena_created'),
                (assign, reg50, '$arena_sent'),
                (dict_get_int, ':type', '$arena_order', '@unit{reg50}', -1),
                (ge, ':type', 0),
                (store_mod, ':entry', '$arena_sent', 8),
                (val_add, ':entry', 32),
                (store_current_scene, ':scene'),
                (modify_visitors_at_site, ':scene'),
                (val_add, '$arena_sent', 1),
                (add_visitors_to_current_scene, ':entry', ':type', 1, 1, -1),
            (try_end,),
        (try_end,),
        (gt, ':result', 0),
        (assign, '$travel_result', ':result'),
        (assign, '$arena_phase', 3),
        (dict_set_int, '$arena_report', '@id', '$arena_id'),
        (dict_set_int, '$arena_report', '@result', ':result'),
        (dict_set_int, '$arena_report', '@kills', '$arena_killed'),
        (dict_save, '$arena_report', REPORT, 1),
        (dict_clear, '$arena_clock'),
        (dict_load_file, '$arena_clock', REPORT, 0, 1),
        (dict_get_int, ':saved', '$arena_clock', '@id', 0),
        (dict_get_int, ':outcome', '$arena_clock', '@result', 0),
        (dict_get_int, ':losses', '$arena_clock', '@kills', -1),
        (dict_clear, '$arena_clock'),
        (eq, ':saved', '$arena_id'), (eq, ':outcome', ':result'),
        (eq, ':losses', '$arena_killed'),
        (assign, '$arena_last', '$arena_id'),
        (assign, '$arena_phase', 0),
        (assign, '$arena_started', 0),
    ] + check_players() + signal(':result') + [
        (assign, reg50, '$arena_id'), (assign, reg51, ':result'),
        (assign, reg52, '$arena_killed'),
        (display_message, '@LAB3 report {reg50} result {reg51} kills {reg52}'),
        (try_begin,),
            (eq, ':result', VICTORY),
    ] + broadcast('@Victory! Returning to campaign...') + [
        (else_try,), (eq, ':result', DEFEAT),
    ] + broadcast('@Defeat. Returning to campaign...') + [
        (else_try,),
    ] + broadcast('@Battle cancelled. Returning to campaign...') + [
        (try_end,),
        (try_for_agents, ':agent'),
            (agent_is_alive, ':agent'), (agent_fade_out, ':agent'),
        (try_end,),
    ]


def observe(killed):
    ops = [(multiplayer_is_server,), (eq, '$arena_phase', 2),
           (store_trigger_param_1, ':unit'), (agent_is_human, ':unit'),
           (agent_is_non_player, ':unit'), (agent_get_team, ':side', ':unit'),
           (agent_get_troop_id, ':troop', ':unit')]
    if not killed:
        return ops + [
            (try_begin,), (eq, ':side', 1),
                (val_add, '$arena_created', 1),
            (else_try,),
                (eq, ':side', 0), (lt, '$army_spawned', '$army_sent'),
                (assign, reg50, '$army_spawned'),
                (dict_get_int, ':expected', '$arena_order', '@ally{reg50}', -1),
                (eq, ':expected', ':troop'),
                (val_add, '$army_spawned', 1),
                (agent_set_slot, ':unit', ROSTER_SLOT, '$army_spawned'),
                (dict_set_int, '$arena_report', '@status{reg50}', 0),
            (try_end,),
            (agent_set_is_alarmed, ':unit'), (agent_force_rethink, ':unit')]
    return ops + [
        (store_trigger_param_3, ':wounded'),
        (assign, ':status', DEAD),
        (try_begin,), (eq, ':wounded', 1), (assign, ':status', WOUNDED), (try_end,),
        (try_begin,), (eq, ':side', 1),
            (assign, reg50, '$arena_killed'),
            (dict_set_int, '$arena_report', '@lost{reg50}', ':troop'),
            (dict_set_int, '$arena_report', '@enemy{reg50}', ':status'),
            (agent_get_item_slot, ':armor', ':unit', 5),
            (try_begin,), (is_between, ':armor', 1, all_items_end),
                (dict_get_int, reg51, '$arena_report', '@drops', 0),
                (lt, reg51, 2),
                (dict_set_int, '$arena_report', '@armor{reg51}', ':armor'),
                (val_add, reg51, 1), (dict_set_int, '$arena_report', '@drops', reg51),
            (try_end,),
            (val_add, '$arena_killed', 1),
        (else_try,), (eq, ':side', 0),
            (agent_get_slot, reg50, ':unit', ROSTER_SLOT), (gt, reg50, 0),
            (val_sub, reg50, 1),
            (dict_set_int, '$arena_report', '@status{reg50}', ':status'),
        (try_end,)]


def install(templates):
    (tdm,) = [row for row in templates if row[0] == 'multiplayer_tdm']
    triggers = tdm[5]
    # Retain Native join, equipment, escape, scoreboard and initialization.
    # Suppress the default respawn, team balancing, map timer and bot loops.
    triggers[:] = [t for t in triggers if (t[0] < 0 or t[2] == ti_once)
                   and (start_presentation, 'prsnt_multiplayer_welcome_message') not in t[4]]
    triggers.extend([
        (ti_after_mission_start, 0, 0, [], initialize()),
        (ti_after_mission_start, 0, 0, [], [
            (neg | multiplayer_is_server,), (assign, '$travel_round', 0),
            (assign, '$travel_back', 0)]),
        (0.25, 0, 0, [], [
            (neg | multiplayer_is_server,), (gt, '$travel_back', 0),
            (store_mission_timer_a, ':time'), (ge, ':time', '$travel_back'),
            (assign, '$travel_back', -1)] + connect(1)),
        (ti_on_agent_spawn, 0, 0, [], observe(False)),
        (ti_on_agent_killed_or_wounded, 0, 0, [], observe(True)),
        (0.1, 0, 0, [], tick()),
    ])
