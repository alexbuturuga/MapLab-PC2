# Python 2.7 Module System extension, evaluated by the two module exporters.
from header_common import *
from header_operations import *
from module_constants import *

server_channel = multiplayer_event_multiplayer_campaign_server_events
client_channel = multiplayer_event_multiplayer_campaign_client_events
offer, result = 9, 10
fight, withdraw = 1, 2
ticket = slot_player_coop_opened_chests_end + 1
opponent = ticket + 1
bandits = ('looters', 'forest_bandits', 'mountain_bandits', 'steppe_bandits',
           'taiga_bandits', 'desert_bandits', 'sea_raiders')

def unique(rows, condition):
    indices = [i for i, row in enumerate(rows) if condition(row)]
    if len(indices) != 1:
        raise ValueError('Unexpected K700 reference layout: %r' % indices)
    return indices[0]

def fit(party, dest):
    return [(call_script, 'script_party_count_fit_for_battle', party),
            (assign, dest, reg0)]

def extend_scripts(rows):
    def body(name):
        return rows[unique(rows, lambda row: row[0] == name)][1]

    start = body('game_event_party_encounter')
    index = unique(start, lambda row: isinstance(row, tuple) and row[0] == multiplayer_send_4_int_to_player
                   and row[2:4] == (server_channel, multiplayer_event_multiplayer_campaign_server_event_player_start_encounter))
    start[index:index+1] = [
        (player_is_active, ':player_no'),
        (val_add, '$lab_sequence', 1),
        (player_set_slot, ':player_no', ticket, '$lab_sequence'),
        (player_set_slot, ':player_no', opponent, ':encountered_party'),
        (assign, ':their_fit', 0),
        (try_begin,),
            (ge, ':encountered_party', 0),
            (party_is_active, ':encountered_party'),
    ] + fit(':encountered_party', ':their_fit') + [
        (try_end,),
    ] + fit(':player_party', ':our_fit') + [
        (multiplayer_send_4_int_to_player, ':player_no', server_channel,
         offer, '$lab_sequence', ':our_fit', ':their_fit'),
    ]
    for name in ('multiplayer_campaign_player_joined', 'multiplayer_campaign_player_exit'):
        body(name)[1:1] = [(player_set_slot, ':player_no', ticket, 0)]

    # A client submits only the decision and the ticket. Recover both parties
    # from server state and recalculate readiness at the time of resolution.
    commands = body('multiplayer_campaign_client_events')
    commands[2:] = [
        (store_script_param, ':request', 3),
        (try_begin,),
            (multiplayer_is_server,),
            (player_is_active, ':player_no'),
            (gt, ':request', 0),
            (player_slot_eq, ':player_no', ticket, ':request'),
            (is_between, ':event_type', fight, withdraw + 1),
            (player_set_slot, ':player_no', ticket, 0),
            (player_get_party_id, ':army', ':player_no'),
            (player_get_slot, ':enemy', ':player_no', opponent),
            (assign, ':outcome', 0),
            (try_begin,),
                (ge, ':army', 0),
                (party_is_active, ':army'),
                (party_get_player_id, ':owner', ':army'),
                (eq, ':owner', ':player_no'),
                (party_get_battle_opponent, ':current', ':army'),
                (eq, ':current', ':enemy'),
                (ge, ':enemy', 0),
                (party_is_active, ':enemy'),
                (try_begin,),
                    (eq, ':event_type', fight),
                    (party_is_non_player, ':enemy'),
                    (party_get_battle_opponent, ':other', ':enemy'),
                    (eq, ':other', ':army'),
                    (party_get_num_attached_parties, ':attached', ':enemy'),
                    (eq, ':attached', 0),
                    (party_get_template_id, ':kind', ':enemy'),
    ] + [(this_or_next | eq, ':kind', 'pt_' + key) for key in bandits[:-1]] + [
                    (eq, ':kind', 'pt_' + bandits[-1]),
                    (assign, ':shared', 0),
                    (try_for_players, ':peer', 1),
                        (neq, ':peer', ':player_no'),
                        (player_get_party_id, ':ally', ':peer'),
                        (ge, ':ally', 0),
                        (party_is_active, ':ally'),
                        (party_get_battle_opponent, ':target', ':ally'),
                        (eq, ':target', ':enemy'),
                        (assign, ':shared', 1),
                    (try_end,),
                    (eq, ':shared', 0),
    ] + fit(':army', ':ours') + fit(':enemy', ':theirs') + [
                    (store_add, ':total', ':ours', ':theirs'),
                    (gt, ':total', 0),
                    (store_random_in_range, ':roll', 0, ':total'),
                    (party_leave_cur_battle, ':army'),
                    (try_begin,),
                        (lt, ':roll', ':ours'),
                        (assign, ':outcome', 1),
                        (party_get_position, pos1, ':enemy'),
                        (map_get_random_position_around_position, pos2, pos1, 10),
                        (party_set_position, ':enemy', pos2),
                    (else_try,),
                        (assign, ':outcome', 2),
                        (call_script, 'script_multiplayer_campaign_player_party_defeated', ':army'),
                    (try_end,),
                (else_try,),
                    (eq, ':event_type', withdraw),
                    (party_leave_cur_battle, ':army'),
                    (assign, ':outcome', 3),
                (else_try,),
                    # The target is not eligible. Leave the choice to the player.
                    (player_set_slot, ':player_no', ticket, ':request'),
                    (assign, ':outcome', 4),
                (try_end,),
            (try_end,),
            (assign, reg50, ':request'),
            (assign, reg51, ':player_no'),
            (assign, reg52, ':outcome'),
            (display_message, '@LAB fight {reg50} peer {reg51} result {reg52}'),
            (multiplayer_send_3_int_to_player, ':player_no', server_channel,
             result, ':request', ':outcome'),
        (try_end,),
    ]
    receive = body('multiplayer_campaign_server_events')
    receive[-1:-1] = [
        (else_try,),
            (eq, ':event_type', offer),
            (store_script_param, '$lab_ticket', 2),
            (store_script_param, '$lab_ours', 3),
            (store_script_param, '$lab_theirs', 4),
            (jump_to_menu, 'mnu_multiplayer_campaign_encounter'),
        (else_try,),
            (eq, ':event_type', result),
            (store_script_param, ':reply', 2),
            (eq, ':reply', '$lab_ticket'),
            (store_script_param, ':outcome', 3),
            (try_begin,),
                (eq, ':outcome', 4),
                (display_message, '@Only single bandit parties can be simulated. Choose Leave.'),
            (else_try,),
                (assign, '$lab_ticket', 0),
                (change_screen_return,),
                (try_begin,),
                    (eq, ':outcome', 1),
                    (display_message, '@Victory. The bandits scattered.'),
                (else_try,),
                    (eq, ':outcome', 2),
                    (display_message, '@Defeat. Your party escaped.'),
                (else_try,),
                    (eq, ':outcome', 0),
                    (display_message, '@Encounter expired.'),
                (try_end,),
            (try_end,),
        (try_end,),
    ]

def extend_menu(rows):
    i = unique(rows, lambda row: row[0] == 'multiplayer_campaign_encounter')
    name, flags, _, mesh, ops, _ = rows[i]
    def choice(key, label, action):
        return (key, [(gt, '$lab_ticket', 0)], label, [
            (multiplayer_send_2_int_to_server, client_channel, action, '$lab_ticket')])
    rows[i] = (name, flags,
        'Fit for battle at contact: {reg10} against {reg11}.^'
        'Test simulation only. The losing party retreats. No casualties or loot.',
        mesh, ops + [(assign, reg10, '$lab_ours'), (assign, reg11, '$lab_theirs')],
        [choice('encounter_attack', 'Simulate skirmish against bandits.', fight),
         choice('encounter_leave', 'Leave.', withdraw)])
