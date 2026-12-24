"""Campaign-owned reservation, roster transfer and one-time settlement."""
from arena import *
from company import update_training
from header_parties import pf_limit_members

CHANNEL = multiplayer_event_multiplayer_campaign_server_events
REQUEST = multiplayer_event_multiplayer_campaign_client_events
CHALLENGE, ACCEPT, DECLINE = 3, 4, 5
INVITE, TRAVEL, NOTICE = 11, 12, 13
TICKET = slot_player_coop_opened_chests_end + 1
TARGET = TICKET + 1


def menus(rows):
    rows[0][5].insert(0, ('field_retry', [], 'Reconnect to the 3D battlefield.', connect()))
    rows[0][5].insert(0, ('field_campaign', [], 'Join MapLab3D campaign.', connect(1)))
    rows.extend([
        ('lab_invite', 0, 'Your ally requests a joint battle. Both players will change server.',
         'none', [], [
             ('accept', [], 'Fight together.', [
                 (multiplayer_send_2_int_to_server, REQUEST, ACCEPT, '$lab_invitation')]),
             ('decline', [], 'Decline.', [
                 (multiplayer_send_2_int_to_server, REQUEST, DECLINE, '$lab_invitation'),
                 (change_screen_return,)])]),
        ('lab_travel', 0, 'Connecting to the battlefield. Retry if the transfer fails.',
         'none', [(try_begin,), (gt, '$travel_request', 0),
                  (assign, '$travel_request', 0)] + connect() + [(try_end,)],
         [('travel', [], 'Retry battlefield connection.', connect())]),
    ])


def receive():
    return [
        (else_try,), (eq, ':event_type', INVITE),
            (store_script_param, '$lab_invitation', 2),
            (jump_to_menu, 'mnu_lab_invite'),
        (else_try,), (eq, ':event_type', TRAVEL),
            (neg | multiplayer_is_server,), (multiplayer_is_campaign,),
            (store_script_param, ':round', 2), (gt, ':round', 0),
            (neq, ':round', '$travel_previous'),
            (assign, '$travel_previous', ':round'),
            (assign, '$travel_request', ':round'),
            (assign, '$lab_ticket', 0),
            (jump_to_menu, 'mnu_lab_travel'),
        (else_try,), (eq, ':event_type', SUMMARY),
            (store_script_param, reg50, 2), (store_script_param, reg51, 3),
            (store_script_param, reg52, 4),
            (display_message, '@Your army: {reg50} dead, {reg51} wounded, {reg52} prisoners taken.'),
        (else_try,), (eq, ':event_type', NOTICE),
            (store_script_param, ':code', 2),
            (try_begin,), (eq, ':code', 1),
                (display_message, '@Invitation sent. Wait for your ally or choose Leave.'),
            (else_try,), (eq, ':code', 2),
                (display_message, '@Need one free partner, one band and an available arena.'),
            (else_try,), (eq, ':code', 3),
                (change_screen_return,),
                (display_message, '@Invitation expired.'),
            (else_try,), (eq, ':code', 4),
                (display_message, '@Battle cancelled or declined.'),
            (else_try,), (eq, ':code', 5),
                (display_message, '@3D victory. Band defeated.'),
            (else_try,), (eq, ':code', 6),
                (display_message, '@3D defeat. The survivors have returned to the map.'),
            (else_try,),
                (display_message, '@The arena is offline or the band exceeds 64 fit troops.'),
            (try_end,),
    ]


def send(peer, code):
    return (multiplayer_send_2_int_to_player, peer, CHANNEL, NOTICE, code)


def request():
    return [
        (assign, ':partner', -1),
        (try_for_players, ':peer', 1),
            (neq, ':peer', ':player_no'),
            (player_slot_eq, ':peer', TICKET, 0),
            (player_get_party_id, ':friend', ':peer'),
            (ge, ':friend', 0), (party_is_active, ':friend'),
            (assign, ':partner', ':peer'),
        (try_end,),
        (try_begin,),
            (eq, '$field_pending', 0), (ge, ':partner', 0),
            (get_time, '$field_offered'),
            (assign, '$field_invite', ':request'),
            (assign, '$field_host', ':player_no'),
            (assign, '$field_guest', ':partner'),
            (player_set_slot, ':player_no', TICKET, ':request'),
            (multiplayer_send_2_int_to_player, ':partner', CHANNEL, INVITE, ':request'),
            send(':player_no', 1),
        (else_try,),
            (player_set_slot, ':player_no', TICKET, ':request'),
            send(':player_no', 2),
        (try_end,),
    ]


STARTER_SLOT = 325
SUMMARY = 14
PRISON_LIMIT = 5


def starter():
    return [
        (try_begin,), (troop_slot_eq, ':troop_no', STARTER_SLOT, 0),
            (troop_set_slot, ':troop_no', STARTER_SLOT, 1),
            (party_get_num_companions, ':members', ':party_no'),
            (eq, ':members', 1),
            (party_add_members, ':party_no', 'trp_swadian_recruit', 6),
        (try_end,)]


def export_armies():
    ops = [(assign, ':total', 0)]
    for owner, party in enumerate((':army', ':friend')):
        ops += [
            (assign, ':sent', 0),
            (party_get_num_companion_stacks, ':stacks', party),
            (try_for_range, ':i', 0, ':stacks'),
                (party_stack_get_troop_id, ':type', party, ':i'),
                (neg | troop_is_hero, ':type'),
                (neq, ':type', '$ml_leader'), (neq, ':type', '$ml_partner'),
                (party_stack_get_size, ':fit', party, ':i'),
                (party_stack_get_num_wounded, ':wounded', party, ':i'),
                (val_sub, ':fit', ':wounded'),
                (store_sub, ':room', CONTINGENT, ':sent'), (val_min, ':fit', ':room'),
                (try_for_range, ':unused', 0, ':fit'),
                    (assign, reg50, ':total'),
                    (dict_set_int, ':data', '@ally{reg50}', ':type'),
                    (val_add, ':total', 1), (val_add, ':sent', 1),
                (try_end,),
            (try_end,)]
        if owner == 0:
            ops.append((assign, '$army_split', ':total'))
    return ops + [(dict_set_int, ':data', '@allies', ':total'),
                  (assign, '$army_first', ':army'), (assign, '$army_second', ':friend')]


def reserve():
    # Serialize just fit non-hero combatants. The campaign keeps the true party.
    return [
        (dict_create, ':data'),
        (dict_load_file, ':data', HEART, 0, 1),
        (dict_get_int, ':heartbeat', ':data', '@time', 0),
        (store_sub, ':age', ':now', ':heartbeat'),
        (dict_clear, ':data'),
        (assign, ':count', 0),
        (party_get_num_companion_stacks, ':stacks', ':enemy'),
        (try_for_range, ':i', 0, ':stacks'),
            (party_stack_get_troop_id, ':type', ':enemy', ':i'),
            (neg | troop_is_hero, ':type'),
            (party_stack_get_size, ':fit', ':enemy', ':i'),
            (party_stack_get_num_wounded, ':wounded', ':enemy', ':i'),
            (val_sub, ':fit', ':wounded'),
            (try_for_range, ':unused', 0, ':fit'),
                (le, ':count', LIMIT),
                (assign, reg50, ':count'),
                (dict_set_int, ':data', '@unit{reg50}', ':type'),
                (val_add, ':count', 1),
            (try_end,),
        (try_end,),
        (try_begin,),
            # Empty WSE2 scenes run at a reduced tick rate.
            (is_between, ':age', 0, 65),
            (is_between, ':count', 1, LIMIT + 1),
            (eq, ':count', ':fit_enemy'),
            (str_store_player_username, s40, '$field_host'),
            (str_store_player_username, s41, '$field_guest'),
            (neg | str_equals, s40, s41),
            # Last recoverable state before detaching the combatants.
            (call_script, 'script_ml_checkpoint'),
            (eq, '$ml_locked', 0),
            (eq, '$ml_confirmed', 1),
            (str_store_player_username, s40, '$field_host'),
            (str_store_player_username, s41, '$field_guest'),
            (dict_set_str, ':data', '@leader', s40),
            (dict_set_str, ':data', '@partner', s41),
            (player_get_troop_id, '$ml_leader', '$field_host'),
            (player_get_troop_id, '$ml_partner', '$field_guest'),
            (call_script, 'script_ml_export', ':data', '$ml_leader', 0),
            (call_script, 'script_ml_export', ':data', '$ml_partner', 1),
    ] + export_armies() + [
            (dict_set_int, ':data', '@count', ':count'),
            (store_add, ':expiry', ':now', 1200),
            (dict_set_int, ':data', '@expiry', ':expiry'),
            (dict_set_int, ':data', '@id', ':now'),
            (dict_save, ':data', ORDER, 1),
            (assign, '$field_pending', ':now'),
            (assign, '$field_round', ':now'),
            (player_get_slot, reg50, '$field_host', TARGET + 1),
            (dict_set_int, '$field_profiles', '@reserved{reg50}', ':now'),
            (player_get_slot, reg50, '$field_guest', TARGET + 1),
            (dict_set_int, '$field_profiles', '@reserved{reg50}', ':now'),
            (assign, '$field_enemy', ':enemy'),
            (assign, '$field_count', ':count'),
            (assign, '$field_result', 0),
            (player_set_slot, '$field_host', TICKET, 0),
            (party_leave_cur_battle, ':army'),
            (disable_party, ':enemy'),
            (multiplayer_send_2_int_to_player, '$field_host', CHANNEL, TRAVEL, ':now'),
            (multiplayer_send_2_int_to_player, '$field_guest', CHANNEL, TRAVEL, ':now'),
            (assign, reg50, ':now'), (assign, reg51, ':count'),
            (display_message, '@LAB3 reserved {reg50} with {reg51} opponents'),
        (else_try,),
            send('$field_host', 7), send('$field_guest', 3),
        (try_end,),
        (dict_free, ':data'),
    ]


def invitation_answer():
    return [
        (try_begin,),
            (eq, ':player_no', '$field_guest'),
            (eq, ':request', '$field_invite'), (gt, ':request', 0),
            (assign, '$field_invite', 0),
            (get_time, ':now'),
            (store_sub, ':elapsed', ':now', '$field_offered'),
            (try_begin,),
                (eq, ':event_type', ACCEPT),
                (lt, ':elapsed', 90),
                (eq, '$field_pending', 0),
                (player_is_active, '$field_host'),
                (player_slot_eq, '$field_host', TICKET, ':request'),
                (player_slot_eq, '$field_guest', TICKET, 0),
                (player_get_party_id, ':army', '$field_host'),
                (player_get_party_id, ':friend', '$field_guest'),
                (neq, ':army', ':friend'), (party_is_active, ':friend'),
                (party_get_battle_opponent, ':busy', ':friend'), (le, ':busy', 0),
                (player_get_slot, ':enemy', '$field_host', TARGET),
                (party_is_active, ':army'), (party_is_active, ':enemy'),
                (party_get_battle_opponent, ':other', ':army'), (eq, ':other', ':enemy'),
                (party_get_battle_opponent, ':other', ':enemy'), (eq, ':other', ':army'),
                (party_is_non_player, ':enemy'),
                (call_script, 'script_party_count_fit_for_battle', ':enemy'),
                (assign, ':fit_enemy', reg0),
    ] + reserve() + [
            (else_try,),
                (try_begin,), (player_is_active, '$field_host'), send('$field_host', 4), (try_end,),
                (try_begin,), (eq, ':event_type', ACCEPT), send(':player_no', 3), (try_end,),
            (try_end,),
        (else_try,),
            (eq, ':event_type', ACCEPT), send(':player_no', 3),
        (try_end,),
    ]


def bind_profile():
    # WSE may allocate another peer number after a round-trip. Keep both
    # campaign army indices stable for the life of this private LAN session.
    return [
        (eq, '$ml_locked', 0),
        (try_begin,), (eq, '$field_initialized', 0),
            (dict_create, '$field_profiles'),
            (assign, '$field_initialized', 1),
        (try_end,),
        (str_store_player_username, s40, ':player_no'),
        (player_get_unique_id, reg50, ':player_no'),
        (str_store_string, s41, '@p{reg50}-{s40}'),
        (dict_get_int, ':identity', '$field_profiles', s41, 0),
        (try_begin,), (eq, ':identity', 0),
            (lt, '$field_next', players_number - 1),
            (eq, '$field_pending', 0),
            (val_add, '$field_next', 1),
            (assign, ':identity', '$field_next'),
            (dict_set_int, '$field_profiles', s41, ':identity'),
            (assign, reg54, ':identity'),
            (dict_set_str, '$field_profiles', '@owner{reg54}', s41),
        (try_end,),
        (is_between, ':identity', 1, players_number),
        (assign, ':claimed', 0),
        (try_for_players, ':connected', 1),
            (neq, ':connected', ':player_no'),
            (player_slot_eq, ':connected', TARGET + 1, ':identity'),
            (assign, ':claimed', 1),
        (try_end,),
        (eq, ':claimed', 0),
        (player_set_slot, ':player_no', TARGET + 1, ':identity'),
    ]


def settle():
    # Returning before a complete report explicitly cancels the reservation.
    # No result from a client is accepted and a second arrival cannot replay it.
    return [
        (try_begin,),
            (gt, '$field_pending', 0),
            (assign, reg50, ':identity'),
            (dict_get_int, ':reserved', '$field_profiles', '@reserved{reg50}', 0),
            (eq, ':reserved', '$field_pending'),
            (dict_create, ':report'),
            (dict_load_file, ':report', REPORT, 0, 1),
            (dict_get_int, ':serial', ':report', '@id', 0),
            (dict_get_int, ':result', ':report', '@result', CANCEL),
            (dict_get_int, ':kills', ':report', '@kills', 0),
            (dict_create, ':order'), (dict_load_file, ':order', ORDER, 0, 1),
            (dict_create, ':closed'), (dict_set_int, ':closed', '@id', 0),
            (dict_save, ':closed', ORDER, 1), (dict_free, ':closed'),
            (assign, '$field_result', 4),
            (enable_party, '$field_enemy'),
            (try_begin,),
                (eq, ':serial', '$field_pending'),
                (dict_get_int, ':ticket', ':order', '@id', 0), (eq, ':ticket', ':serial'),
                (dict_get_int, ':total', ':order', '@allies', -1),
                (is_between, ':total', '$army_split', CONTINGENT * 2 + 1),
                (is_between, ':kills', 0, LIMIT + 1), (le, ':kills', '$field_count'),
                (is_between, ':result', VICTORY, CANCEL),
                (this_or_next | eq, ':result', DEFEAT), (eq, ':kills', '$field_count'),
    ] + validate_losses() + apply_losses() + [
                (try_begin,), (eq, ':result', VICTORY),
                    (remove_party, '$field_enemy'),
                    (val_add, '$ml_award', 1),
                    (store_mod, ':first', '$ml_award', 2), (store_sub, ':second', 1, ':first'),
                    (call_script, 'script_ml_share', '$ml_leader', '$ml_award', '$field_count', ':first', ':report'),
                    (call_script, 'script_ml_share', '$ml_partner', '$ml_award', '$field_count', ':second', ':report'),
    ] + train_survivors() + [
                    (assign, '$field_result', 5),
                (else_try,),
                    (assign, '$field_result', 6),
                (try_end,),
            (try_end,),
            (dict_free, ':order'),
            (assign, reg50, '$field_pending'), (assign, reg51, '$field_result'),
            (display_message, '@LAB3 settled {reg50} outcome {reg51}'),
            (assign, '$field_pending', 0),
            (dict_free, ':report'),
        (try_end,),
    ]


def validate_losses():
    # Consume a multiset of authorized enemy types before changing either army.
    return [
        (assign, ':valid', 0),
        (try_for_range, reg50, 0, ':total'),
            (dict_get_int, ':type', ':order', '@ally{reg50}', -1), (ge, ':type', 0),
            (dict_get_int, ':state', ':report', '@status{reg50}', -1),
            (is_between, ':state', 0, WOUNDED + 1), (val_add, ':valid', 1),
        (try_end,),
        (eq, ':valid', ':total'),
        (try_for_range, reg50, 0, '$field_count'),
            (dict_get_int, reg51, ':order', '@unit{reg50}', -1),
            (ge, reg51, 0),
            (dict_get_int, ':quota', ':order', '@quota{reg51}', 0),
            (val_add, ':quota', 1), (dict_set_int, ':order', '@quota{reg51}', ':quota'),
        (try_end,),
        (assign, ':valid', 0),
        (try_for_range, reg50, 0, ':kills'),
            (dict_get_int, reg51, ':report', '@lost{reg50}', -1),
            (dict_get_int, ':quota', ':order', '@quota{reg51}', 0), (gt, ':quota', 0),
            (val_sub, ':quota', 1), (dict_set_int, ':order', '@quota{reg51}', ':quota'),
            (dict_get_int, ':state', ':report', '@enemy{reg50}', -1),
            (is_between, ':state', DEAD, WOUNDED + 1), (val_add, ':valid', 1),
        (try_end,),
        (eq, ':valid', ':kills')]


def apply_losses():
    ops = []
    for hero_id, party, start, end in [
            ('$ml_leader', '$army_first', 0, '$army_split'),
            ('$ml_partner', '$army_second', '$army_split', ':total')]:
        ops += [(troop_set_slot, hero_id, STARTER_SLOT + 3, 0)]
        for state in (DEAD, WOUNDED):
            action = party_remove_members if state == DEAD else party_wound_members
            ops += [
                (assign, ':loss', 0),
                (try_for_range, reg50, start, end),
                    (dict_get_int, ':state', ':report', '@status{reg50}', 0),
                    (eq, ':state', state),
                    (dict_get_int, ':type', ':order', '@ally{reg50}', -1),
                    (action, party, ':type', 1), (val_add, ':loss', 1),
                    (try_begin,), (eq, state, DEAD),
                ] + update_training(party, ':type') + [
                    (try_end,),
                (try_end,),
                (troop_set_slot, hero_id, STARTER_SLOT + state, ':loss')]
    return ops + [
        (store_mod, ':turn', '$ml_award', 2),
        (try_for_range, reg50, 0, ':kills'),
            (dict_get_int, ':type', ':report', '@lost{reg50}', -1),
            (dict_get_int, ':state', ':report', '@enemy{reg50}', -1),
            (try_begin,), (eq, ':result', DEFEAT),
                (try_begin,), (eq, ':state', DEAD),
                    (party_remove_members, '$field_enemy', ':type', 1),
                (else_try,),
                    (party_wound_members, '$field_enemy', ':type', 1),
                (try_end,),
            (else_try,), (eq, ':state', WOUNDED),
                (assign, ':attempts', 2),
                (try_for_range, ':unused', 0, ':attempts'),
                    (try_begin,), (eq, ':turn', 0),
                        (assign, ':recipient', '$army_first'), (assign, ':owner', '$ml_leader'),
                    (else_try,),
                        (assign, ':recipient', '$army_second'), (assign, ':owner', '$ml_partner'),
                    (try_end,),
                    (store_sub, ':turn', 1, ':turn'),
                    (party_get_num_prisoners, ':held', ':recipient'), (lt, ':held', PRISON_LIMIT),
                    (party_set_flags, ':recipient', pf_limit_members, 0),
                    (party_add_prisoners, ':recipient', ':type', 1),
                    (party_set_flags, ':recipient', pf_limit_members, 1),
                    (party_get_num_prisoners, ':after', ':recipient'), (gt, ':after', ':held'),
                    (troop_get_slot, ':taken', ':owner', STARTER_SLOT + 3),
                    (val_add, ':taken', 1), (troop_set_slot, ':owner', STARTER_SLOT + 3, ':taken'),
                    (assign, ':attempts', 0),
                (try_end,),
            (try_end,),
        (try_end,)]


def train_survivors():
    # Only deployed survivors earn stack XP. No party-wide automatic upgrades.
    ops = [(store_mul, ':xp', '$field_count', 10), (val_add, ':xp', 40)]
    for party, start, end in [('$army_first', 0, '$army_split'),
                              ('$army_second', '$army_split', ':total')]:
        ops += [
            (try_for_range, reg50, start, end),
                (dict_get_int, ':state', ':report', '@status{reg50}', -1), (eq, ':state', 0),
                (dict_get_int, ':unit', ':order', '@ally{reg50}', -1),
        ] + update_training(party, ':unit', ':xp') + [
            (try_end,)]
    return ops
