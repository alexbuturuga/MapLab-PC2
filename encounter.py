# Python 2.7 Module System extension, evaluated by the two module exporters.
from header_common import *
from header_operations import *
from module_constants import *
import bridge
import persistence
import hero
import hero_ui
import company
import market

server_channel = multiplayer_event_multiplayer_campaign_server_events
client_channel = multiplayer_event_multiplayer_campaign_client_events
offer, result = 9, 10
fight, withdraw = 1, 2
ticket = slot_player_coop_opened_chests_end + 1
opponent = ticket + 1
bandits = ('looters', 'forest_bandits', 'mountain_bandits', 'steppe_bandits',
           'taiga_bandits', 'desert_bandits', 'sea_raiders', 'deserters')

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

    # K700 54c3601 closes the window switch before its character branch.
    windows = body('wse_window_opened')
    character = unique(windows, lambda row: isinstance(row, tuple) and
                       row == (eq, ':window_no', window_character))
    if windows[character - 1] not in (try_end, (try_end,)):
        raise ValueError('Window branch changed upstream')
    windows[character - 1] = (else_try,)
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
        body(name)[1:1] = [(player_set_slot, ':player_no', ticket, 0),
                           (player_set_slot, ':player_no', opponent + 1, 0)]
    joined = body('multiplayer_campaign_player_joined')
    index = unique(joined, lambda row: isinstance(row, tuple) and row[0] == player_set_troop_id)
    joined.insert(index + 1, (call_script, 'script_ml_init_hero', ':troop_no'))
    enabled = unique(joined, lambda row: isinstance(row, tuple) and row[0] == enable_party)
    joined[enabled + 1:enabled + 1] = bridge.starter()
    for key in (':troop_no', ':party_no'):
        index = unique(joined, lambda row: isinstance(row, tuple) and row[:2] == (store_add, key))
        joined[index] = joined[index][:-1] + (':identity',)
    joined[3:3] = [(try_begin,)] + bridge.bind_profile() + bridge.settle()
    joined.extend([
        (try_begin,), (gt, '$field_result', 0),
            (assign, reg50, ':identity'),
            (dict_get_int, ':reserved', '$field_profiles', '@reserved{reg50}', 0),
            (eq, ':reserved', '$field_round'),
            (dict_get_int, ':seen', '$field_profiles', '@seen{reg50}', 0),
            (neq, ':seen', '$field_round'),
            (dict_set_int, '$field_profiles', '@seen{reg50}', '$field_round'),
            (try_begin,), (eq, '$field_result', 6),
                (call_script, 'script_multiplayer_campaign_player_party_defeated', ':party_no'),
            (try_end,),
            bridge.send(':player_no', '$field_result'),
            (ge, '$field_result', 5),
            (troop_get_slot, ':dead', ':troop_no', bridge.STARTER_SLOT + 1),
            (troop_get_slot, ':hurt', ':troop_no', bridge.STARTER_SLOT + 2),
            (troop_get_slot, ':taken', ':troop_no', bridge.STARTER_SLOT + 3),
            (multiplayer_send_4_int_to_player, ':player_no', bridge.CHANNEL,
             bridge.SUMMARY, ':dead', ':hurt', ':taken'),
        (try_end,),
        (call_script, 'script_ml_checkpoint'),
        (else_try,),
            (display_message, '@LAB3 profile unavailable or checkpoint locked'),
        (try_end,),
    ])

    # A client submits only the decision and the ticket. Recover both parties
    # from server state and recalculate readiness at the time of resolution.
    commands = body('multiplayer_campaign_client_events')
    commands[2:] = [
        (store_script_param, ':request', 3),
        (try_begin,),
        (multiplayer_is_server,), (player_is_active, ':player_no'),
        (try_begin,),
            (is_between, ':event_type', market.VISIT, market.RANSOM + 1),
            (store_script_param, ':arg2', 4), (store_script_param, ':revision', 5),
            (call_script, 'script_ml_market', ':player_no', ':event_type', ':request', ':arg2', ':revision'),
        (else_try,),
            (is_between, ':event_type', company.VIEW, company.RELEASE + 1),
            (store_script_param, ':arg2', 4), (store_script_param, ':revision', 5),
            (call_script, 'script_ml_company', ':player_no', ':event_type', ':request', ':arg2', ':revision'),
        (else_try,),
            (is_between, ':event_type', hero.READ, hero.WEAPON + 1),
            (store_script_param, ':arg2', 4), (store_script_param, ':revision', 5),
            (call_script, 'script_ml_handle', ':player_no', ':event_type', ':request', ':arg2', ':revision'),
        (else_try,),
            (is_between, ':event_type', bridge.ACCEPT, bridge.DECLINE + 1),
    ] + bridge.invitation_answer() + [
        (else_try,),
            (gt, ':request', 0),
            (player_slot_eq, ':player_no', ticket, ':request'),
            (is_between, ':event_type', fight, bridge.CHALLENGE + 1),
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
                    (neq, ':event_type', withdraw),
                    (party_is_non_player, ':enemy'),
                    (party_get_template_id, ':kind', ':enemy'),
                    (assign, reg50, ':kind'),
                    (party_get_battle_opponent, ':other', ':enemy'),
                    (assign, reg51, ':other'),
                    (assign, reg52, ':army'),
                    (display_message, '@LAB target template {reg50} opponent {reg51} expected {reg52}'),
                    (eq, ':other', ':army'),
                    (party_get_num_attached_parties, ':attached', ':enemy'),
                    (eq, ':attached', 0),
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
                    (try_begin,),
                        (eq, ':event_type', bridge.CHALLENGE),
                        (assign, ':outcome', -1),
    ] + bridge.request() + [
                    (else_try,),
    ] + fit(':army', ':ours') + fit(':enemy', ':theirs') + [
                    (store_add, ':total', ':ours', ':theirs'),
                    (gt, ':total', 0),
                    (store_random_in_range, ':roll', 0, ':total'),
                    (party_leave_cur_battle, ':army'),
                    (try_begin,),
                        (lt, ':roll', ':ours'),
                        (assign, ':outcome', 1),
                        (try_begin,), (party_slot_eq, ':enemy', hero.SIM_PAID, 0),
                            (party_set_slot, ':enemy', hero.SIM_PAID, 1),
                            (player_get_troop_id, ':winner', ':player_no'),
                            (val_add, '$ml_award', 1),
                            (call_script, 'script_ml_reward', ':winner', '$ml_award', ':theirs'),
                        (try_end,),
                        (party_get_position, pos1, ':enemy'),
                        (map_get_random_position_around_position, pos2, pos1, 10),
                        (party_set_position, ':enemy', pos2),
                    (else_try,),
                        (assign, ':outcome', 2),
                        (call_script, 'script_multiplayer_campaign_player_party_defeated', ':army'),
                    (try_end,),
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
            (ge, ':outcome', 0),
            (assign, reg50, ':request'),
            (assign, reg51, ':player_no'),
            (assign, reg52, ':outcome'),
            (display_message, '@LAB fight {reg50} peer {reg51} result {reg52}'),
            (multiplayer_send_3_int_to_player, ':player_no', server_channel,
             result, ':request', ':outcome'),
        (try_end,),
        (try_end,),
    ]
    receive = body('multiplayer_campaign_server_events')
    body('game_receive_network_message').extend(bridge.travel_events())
    persistence.install(rows)
    hero.install(rows)
    rows.append(('ml_company', company.handle()))
    rows.append(('ml_market', market.handle()))
    receive[-1:] = hero_ui.receive() + market.receive() + company.receive() + bridge.receive() + [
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
                (display_message, '@Simulation requires one bandit or deserter party fighting only you. Choose Leave.'),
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
        '3D requires two players and one band. Simulation only forces a retreat.',
        mesh, ops + [(assign, reg10, '$lab_ours'), (assign, reg11, '$lab_theirs')],
        [choice('encounter_3d', 'Invite ally to a 3D battle.', bridge.CHALLENGE),
         choice('encounter_attack', 'Simulate skirmish against bandits or deserters.', fight),
         choice('encounter_leave', 'Leave.', withdraw)])
    bridge.menus(rows)
