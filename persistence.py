"""Server-only checkpoints. WSE serializes the world, not runtime dict handles."""
from header_common import *
from header_operations import *
from module_constants import *

SCHEMA = 1
INTERVAL = 300


def transfer(table, save=False):
    # Alternate generations so a failed write preserves the last good pair.
    op = dict_save if save else dict_load_file
    return [
        (store_mod, ':bank', '$ml_generation', 2),
        (try_begin,), (eq, ':bank', 0),
            (op, table, '@ml3profilesA'),
        (else_try,),
            (op, table, '@ml3profilesB'),
        (try_end,),
    ]


def validate(table):
    return [
        (dict_get_int, ':schema', table, '@schema', -1),
        (dict_get_int, ':sequence', table, '@generation', -1),
        (dict_get_int, ':total', table, '@profiles', -1),
        (dict_get_int, ':world', table, '@world', -1),
        (eq, ':schema', SCHEMA), (eq, ':sequence', '$ml_generation'),
        (eq, ':total', '$field_next'), (eq, ':world', '$ml_world'),
        (is_between, ':total', 1, players_number),
        (try_for_range, ':idx', 0, ':total'),
            (store_add, reg54, ':idx', 1),
            (dict_get_str, s54, table, '@owner{reg54}'),
            (dict_get_int, ':reverse', table, s54, -1),
            (neq, ':reverse', reg54),
            (assign, ':total', -1),
        (try_end,),
        (eq, ':total', '$field_next'),
    ]


def checkpoint():
    return [
        (try_begin,),
            (multiplayer_is_server,), (multiplayer_is_campaign,),
            (eq, '$ml_locked', 0), (eq, '$field_initialized', 1),
            (gt, '$field_next', 0), (eq, '$field_pending', 0),
            (get_time, ':now'),
            (try_begin,), (eq, '$ml_world', 0),
                (assign, '$ml_world', ':now'),
            (try_end,),
            (store_add, '$ml_due', ':now', INTERVAL),
            (val_add, '$ml_generation', 1),
            (dict_set_int, '$field_profiles', '@schema', SCHEMA),
            (dict_set_int, '$field_profiles', '@world', '$ml_world'),
            (dict_set_int, '$field_profiles', '@generation', '$ml_generation'),
            (dict_set_int, '$field_profiles', '@profiles', '$field_next'),
    ] + transfer('$field_profiles', True) + [
            (dict_create, ':check'),
    ] + transfer(':check') + [
            (try_begin,),
    ] + validate(':check') + [
                (assign, '$ml_confirmed', 0),
                (auto_save,),
                (try_begin,), (eq, '$ml_confirmed', 0),
                    (assign, '$ml_locked', 1),
                    (display_message, '@LAB3 save unconfirmed. Writes suspended.'),
                (try_end,),
            (else_try,),
                (val_sub, '$ml_generation', 1),
                (assign, '$ml_locked', 1),
                (display_message, '@LAB3 invalid profile snapshot. Writes suspended.'),
            (try_end,),
            (dict_free, ':check'),
        (try_end,),
    ]


def restore():
    return [
        (try_begin,),
            (multiplayer_is_server,), (multiplayer_is_campaign,),
            (assign, '$ml_locked', 1),
            (assign, '$field_initialized', 0),
            (assign, '$field_invite', 0),
            (assign, '$field_host', -1), (assign, '$field_guest', -1),
            (dict_create, '$field_profiles'),
            (try_begin,),
                (gt, '$ml_generation', 0), (eq, '$field_pending', 0),
    ] + transfer('$field_profiles') + validate('$field_profiles') + [
                (assign, '$field_initialized', 1),
                (assign, '$ml_locked', 0),
                (get_time, '$ml_due'), (val_add, '$ml_due', INTERVAL),
                (store_add, ':end', '$field_next', 1),
                (try_for_range, ':index', 1, ':end'),
                    (store_add, ':army', multiplayer_campaign_player_parties_begin, ':index'),
                    (party_is_active, ':army'), (disable_party, ':army'),
                (try_end,),
                (assign, reg54, '$ml_generation'), (assign, reg55, '$field_next'),
                (display_message, '@LAB3 restored generation {reg54} profiles {reg55}'),
            (else_try,),
                (display_message, '@LAB3 restore blocked. Check world and profile backup.'),
            (try_end,),
        (try_end,),
    ]


def install(scripts):
    body = dict(scripts)
    scripts.append(('ml_checkpoint', checkpoint()))
    body['wse_game_saved'].extend([
        (assign, '$ml_confirmed', 1),
        (assign, reg54, '$ml_generation'),
        (display_message, '@LAB3 saved generation {reg54}'),
    ])
    body['wse_savegame_loaded'].extend(restore())
    body['multiplayer_campaign_player_exit'].append((call_script, 'script_ml_checkpoint'))
    # All manual campaign saves use the same paired checkpoint.
    console = body['wse_console_command_received']
    for i, op in enumerate(console):
        if op in (auto_save, (auto_save,)):
            console[i] = (call_script, 'script_ml_checkpoint')
            console[i + 1] = (set_result_string, '@Check LAB3 checkpoint status in server log.')


def periodic():
    return (0.1, [
        (multiplayer_is_server,), (multiplayer_is_campaign,),
        (eq, '$ml_locked', 0), (eq, '$field_pending', 0),
        (get_time, ':clock'), (ge, ':clock', '$ml_due'),
        (assign, ':online', 0),
        (try_for_players, ':peer', 1),
            (player_is_active, ':peer'), (assign, ':online', 1),
        (try_end,),
        (eq, ':online', 1), (call_script, 'script_ml_checkpoint'),
    ])
