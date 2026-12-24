"""Party window, per-profile roster and shared village recruitment."""
from hero_ui import *
from header_parties import pf_limit_members

VIEW, HIRE, PROMOTE, SECONDARY, DISMISS, RELEASE = range(25, 31)
INFO, OFFER, LINE, DETAIL, FINISH = range(34, 39)
STOCK, REFILL = 330, 331
ROWS, PRICE, TRAINING = 6, 10, 20
BATCH, HOURS, RADIUS = 6, 24, 2


# WSE2 campaign saves drop the engine's stack XP. Key persistent training
# by troop type, since indexes change when other stacks disappear.
XP_BASE = 500


def threshold(unit, dest):
    return [(store_character_level, dest, unit),
            (val_mul, dest, 10), (val_add, dest, 50)]


def update_training(party, unit, bonus=0):
    return [
        (store_add, ':slot', XP_BASE, unit),
        (party_get_slot, ':points', party, ':slot'),
        (val_add, ':points', bonus),
        (party_count_members_of_type, ':remain', party, unit),
    ] + threshold(unit, ':cap') + [
        (val_mul, ':cap', ':remain'), (val_min, ':points', ':cap'),
        (party_set_slot, party, ':slot', ':points')]


def progress():
    return [
        (store_add, ':slot', XP_BASE, ':type'),
        (party_get_slot, ':xp', ':party', ':slot'),
    ] + threshold(':type', ':threshold') + [
        (store_div, ':ready', ':xp', ':threshold'),
        (store_sub, ':fit', ':count', ':hurt'), (val_min, ':ready', ':fit')]


def offer():
    return [
        (assign, ':village', -1), (assign, ':unit', -1), (assign, ':stock', 0),
        (assign, ':nearest', RADIUS + 1),
        (try_for_range, ':center', villages_begin, villages_end),
            (party_is_active, ':center'),
            (store_distance_to_party_from_party, ':distance', ':party', ':center'),
            (lt, ':distance', ':nearest'),
            (party_slot_eq, ':center', slot_village_state, svs_normal),
            (party_get_slot, ':culture', ':center', slot_center_culture),
            (ge, ':culture', 'fac_culture_1'), (le, ':culture', 'fac_culture_6'),
            (faction_get_slot, ':candidate', ':culture', slot_faction_tier_1_troop),
            (gt, ':candidate', 0), (neg | troop_is_hero, ':candidate'),
            (assign, ':village', ':center'), (assign, ':nearest', ':distance'),
            (assign, ':unit', ':candidate'),
        (try_end,),
        (try_begin,), (ge, ':village', 0),
            (store_current_hours, ':hour'),
            (party_get_slot, ':due', ':village', REFILL),
            (try_begin,), (ge, ':hour', ':due'),
                (store_add, ':due', ':hour', HOURS),
                (party_set_slot, ':village', REFILL, ':due'),
                (party_set_slot, ':village', STOCK, BATCH),
            (try_end,),
            (party_get_slot, ':stock', ':village', STOCK),
        (try_end,),
        (store_skill_level, ':limit', 'skl_leadership', ':hero'),
        (val_mul, ':limit', 5), (val_add, ':limit', 20),
        (party_get_num_companions, ':size', ':party'), (val_sub, ':size', 1),
        (store_troop_gold, ':gold', ':hero'),
        (troop_get_slot, ':version', ':hero', VERSION)]


def change():
    # The caller binds the peer to a hero and party. Never accept either from the wire.
    return [
        (assign, ':status', 1),
        (eq, ':version', ':revision'),
        (assign, ':status', 2),
        (party_get_battle_opponent, ':opponent', ':party'), (le, ':opponent', 0),
        (assign, ':status', 3), (assign, ':cost', 0),
        (try_begin,), (eq, ':op', HIRE),
            (ge, ':village', 0), (eq, ':target', ':village'), (gt, ':stock', 0),
            (assign, ':status', 4), (lt, ':size', ':limit'),
            (assign, ':status', 5), (ge, ':gold', PRICE),
            (assign, ':status', 6),
            (party_count_members_of_type, ':before', ':party', ':unit'),
            (party_set_flags, ':party', pf_limit_members, 0),
            (party_add_members, ':party', ':unit', 1),
            (party_set_flags, ':party', pf_limit_members, 1),
            (party_count_members_of_type, ':after', ':party', ':unit'),
            (gt, ':after', ':before'),
            (val_sub, ':stock', 1), (party_set_slot, ':village', STOCK, ':stock'),
            (val_add, ':size', 1), (assign, ':cost', PRICE), (assign, ':status', 0),
        (else_try,), (eq, ':op', RELEASE),
            (assign, ':status', 6),
            (party_get_num_prisoner_stacks, ':n', ':party'),
            (is_between, ':target', 0, ':n'),
            (party_prisoner_stack_get_troop_id, ':type', ':party', ':target'),
            (neg | troop_is_hero, ':type'),
            (party_remove_prisoners, ':party', ':type', 1), (assign, ':status', 0),
        (else_try,), (is_between, ':op', PROMOTE, RELEASE),
            (assign, ':status', 6),
            (party_get_num_companion_stacks, ':n', ':party'),
            (is_between, ':target', 1, ':n'),
            (party_stack_get_troop_id, ':type', ':party', ':target'),
            (neq, ':type', ':hero'), (neg | troop_is_hero, ':type'),
            (party_stack_get_size, ':count', ':party', ':target'),
            (party_stack_get_num_wounded, ':hurt', ':party', ':target'),
            (gt, ':count', ':hurt'),
    ] + progress() + [
            (try_begin,), (eq, ':op', DISMISS),
                (party_remove_members, ':party', ':type', 1),
                (val_sub, ':size', 1), (assign, ':status', 0),
            (else_try,),
                (assign, ':status', 7),
                (store_sub, ':path', ':op', PROMOTE),
                (troop_get_upgrade_troop, ':next', ':type', ':path'), (gt, ':next', 0),
                (gt, ':ready', 0),
                (assign, ':status', 5), (ge, ':gold', TRAINING),
                (assign, ':status', 6),
                (party_count_members_of_type, ':before', ':party', ':next'),
                (party_set_flags, ':party', pf_limit_members, 0),
                (party_add_members, ':party', ':next', 1),
                (party_set_flags, ':party', pf_limit_members, 1),
                (party_count_members_of_type, ':after', ':party', ':next'),
                (gt, ':after', ':before'),
                (party_remove_members, ':party', ':type', 1),
                (val_sub, ':xp', ':threshold'),
                (assign, ':cost', TRAINING), (assign, ':status', 0),
            (try_end,),
            (eq, ':status', 0),
            (val_sub, ':count', 1), (val_mul, ':count', ':threshold'),
            (val_min, ':xp', ':count'), (party_set_slot, ':party', ':slot', ':xp'),
        (try_end,),
        (eq, ':status', 0),
        (try_begin,), (gt, ':cost', 0), (troop_remove_gold, ':hero', ':cost'), (try_end,),
        (store_troop_gold, ':gold', ':hero'),
        (val_add, ':version', 1), (troop_set_slot, ':hero', VERSION, ':version')]


def snapshot():
    return [
        (party_get_num_companion_stacks, ':regular', ':party'), (val_sub, ':regular', 1),
        (party_get_num_prisoner_stacks, ':captives', ':party'),
        (store_add, ':lines', ':regular', ':captives'),
        (store_sub, ':last', ':lines', 1), (val_max, ':last', 0), (val_div, ':last', ROWS),
        (val_max, ':page', 0), (val_min, ':page', ':last'),
        send(INFO, ':version', ':size', ':limit'),
        send(OFFER, ':village', ':unit', ':stock'),
        (store_mul, ':start', ':page', ROWS), (store_add, ':end', ':start', ROWS),
        (val_min, ':end', ':lines'),
        (try_for_range, ':idx', ':start', ':end'),
            (store_sub, ':row', ':idx', ':start'),
            (try_begin,), (lt, ':idx', ':regular'),
                (store_add, ':stack', ':idx', 1),
                (party_stack_get_troop_id, ':type', ':party', ':stack'),
                (party_stack_get_size, ':count', ':party', ':stack'),
                (party_stack_get_num_wounded, ':hurt', ':party', ':stack'),
    ] + progress() + [
                (troop_get_upgrade_troop, ':path', ':type', 0),
                (try_begin,), (le, ':path', 0), (assign, ':ready', 0), (try_end,),
            (else_try,),
                (store_sub, ':stack', ':idx', ':regular'),
                (party_prisoner_stack_get_troop_id, ':type', ':party', ':stack'),
                (party_prisoner_stack_get_size, ':count', ':party', ':stack'),
                (assign, ':hurt', -1), (assign, ':ready', 0),
            (try_end,),
            send(LINE, ':row', ':type', ':stack'),
            send(DETAIL, ':count', ':hurt', ':ready'),
        (try_end,),
        send(FINISH, ':page', ':gold', ':status')]


def handle():
    return [
        (store_script_param, ':peer', 1), (store_script_param, ':op', 2),
        (store_script_param, ':target', 3), (store_script_param, ':page', 4),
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
    ] + offer() + [
            (assign, ':status', 0),
            (try_begin,), (neq, ':op', VIEW),
                (assign, ':status', 2), (eq, '$field_pending', 0),
                (player_slot_eq, ':peer', slot_player_coop_opened_chests_end + 1, 0),
    ] + change() + [
            (try_end,),
    ] + snapshot() + [(try_end,)]


def receive():
    return [
        (else_try,), (is_between, ':event_type', INFO, FINISH + 1),
            (neg | multiplayer_is_server,), (eq, '$roster_open', 1),
            (store_script_param, ':x', 2), (store_script_param, ':y', 3),
            (store_script_param, ':z', 4),
            (try_begin,), (eq, ':event_type', INFO),
                (dict_clear, '$roster_data'), (assign, '$roster_ready', 0),
                (assign, '$roster_version', ':x'), (assign, '$roster_size', ':y'),
                (assign, '$roster_limit', ':z'),
            (else_try,), (eq, ':event_type', OFFER),
                (assign, '$roster_village', ':x'), (assign, '$roster_unit', ':y'),
                (assign, '$roster_stock', ':z'),
            (else_try,), (eq, ':event_type', LINE),
                (assign, '$roster_row', ':x'), (assign, reg51, ':x'),
                (dict_set_int, '$roster_data', '@type{reg51}', ':y'),
                (dict_set_int, '$roster_data', '@stack{reg51}', ':z'),
            (else_try,), (eq, ':event_type', DETAIL),
                (assign, reg51, '$roster_row'),
                (dict_set_int, '$roster_data', '@count{reg51}', ':x'),
                (dict_set_int, '$roster_data', '@hurt{reg51}', ':y'),
                (dict_set_int, '$roster_data', '@ready{reg51}', ':z'),
            (else_try,), (eq, ':event_type', FINISH),
                (assign, '$roster_page', ':x'), (assign, '$roster_gold', ':y'),
                (assign, '$roster_status', ':z'), (assign, '$roster_dirty', 1),
            (try_end,)]


def ask(action, target=0, page='$roster_page'):
    return [(assign, '$roster_confirm', -1), (assign, '$roster_ready', 0), (assign, '$roster_dirty', 0),
            (overlay_set_text, '$roster_hint', '@Waiting for campaign server...'),
            (multiplayer_send_4_int_to_server, REQUEST, action, target, page, '$roster_version')]


def window():
    load = [(set_fixed_point_multiplier, 1000), (presentation_set_duration, 999999),
            (try_begin,), (eq, '$roster_open', 1), (dict_free, '$roster_data'), (try_end,),
            (dict_create, '$roster_data'), (assign, '$roster_open', 1),
            (assign, '$roster_close', 0), (assign, '$roster_version', 0),
            (assign, '$roster_page', 0)]
    for key, text, x, y, size, button in [
            ('heading', 'Party', 55, 675, 1250, False),
            ('offer', 'Checking villages...', 55, 612, 920, False),
            ('hire', 'Recruit one (10)', 730, 612, 890, True),
            ('columns', 'Troops / prisoners', 55, 547, 805, False),
            ('total', 'Total', 305, 547, 760, False), ('hurt', 'Hurt', 375, 547, 760, False),
            ('ready', 'Ready', 440, 547, 760, False), ('promote', 'Promote one (20 denars)', 510, 547, 805, False),
            ('hint', 'Loading...', 55, 130, 800, False),
            ('refresh', 'Refresh', 55, 60, 920, True),
            ('prev', 'Previous', 290, 60, 890, True), ('next', 'Next', 510, 60, 890, True),
            ('exit', 'Close', 842, 60, 920, True)]:
        load += label('$roster_' + key, text, x, y, size, button, RED if button else INK)
    events = [(store_trigger_param_1, ':button'), (try_begin,),
              (eq, ':button', '$roster_exit'), (assign, '$roster_close', 1),
              (else_try,), (eq, ':button', '$roster_refresh')] + ask(VIEW)
    for button, delta in [('prev', -1), ('next', 1)]:
        events += [(else_try,), (eq, ':button', '$roster_' + button), (eq, '$roster_ready', 1),
                   (store_add, ':page', '$roster_page', delta)] + ask(VIEW, 0, ':page')
    events += [(else_try,), (eq, ':button', '$roster_hire'), (eq, '$roster_ready', 1)] + ask(HIRE, '$roster_village')
    draw = [(assign, reg51, '$roster_size'), (assign, reg52, '$roster_limit'),
            (assign, reg53, '$roster_gold'), (store_add, reg54, '$roster_page', 1),
            (overlay_set_text, '$roster_heading', '@Party    {reg51}/{reg52} soldiers      {reg53} denars       Page {reg54}'),
            (overlay_set_display, '$roster_hire', 0),
            (overlay_set_text, '$roster_offer', '@Move near a village and press Refresh to recruit.'),
            (try_begin,), (is_between, '$roster_village', villages_begin, villages_end),
                (str_store_party_name, s51, '$roster_village'), (str_store_troop_name, s52, '$roster_unit'),
                (assign, reg51, '$roster_stock'),
                (overlay_set_text, '$roster_offer', '@{s51}     {s52}     Available: {reg51}'),
                (gt, reg51, 0), (overlay_set_display, '$roster_hire', 1),
            (try_end,)]
    for i in range(ROWS):
        base = '$roster_%d_' % i
        keys = [('name',55), ('size',305), ('hurt',375), ('ready',440),
                ('a',510), ('b',680), ('remove',862)]
        for field, x in keys:
            button = field in ('a','b','remove')
            load += label(base + field, 'Party row', x, 490 - 55*i, 670 if button else 780, button, RED if button else INK)
            load.append((overlay_set_display, base + field, 0))
            draw.append((overlay_set_display, base + field, 0))
        draw += [(assign, reg51, i), (try_begin,),
                 (dict_get_int, ':type', '$roster_data', '@type{reg51}', -1), (gt, ':type', 0),
                 (dict_get_int, reg52, '$roster_data', '@count{reg51}', 0),
                 (dict_get_int, reg53, '$roster_data', '@hurt{reg51}', 0),
                 (dict_get_int, reg54, '$roster_data', '@ready{reg51}', 0),
                 (str_store_troop_name, s51, ':type'),
                 (overlay_set_display, base+'name', 1), (overlay_set_display, base+'size', 1),
                 (overlay_set_display, base+'remove', 1), (overlay_set_text, base+'size', '@{reg52}'),
                 (try_begin,), (lt, reg53, 0),
                     (overlay_set_text, base+'name', '@Captive: {s51}'),
                     (overlay_set_text, base+'remove', '@Release'),
                 (else_try,),
                     (overlay_set_text, base+'name', s51), (overlay_set_text, base+'remove', '@Dismiss'),
                     (overlay_set_display, base+'hurt', 1), (overlay_set_text, base+'hurt', '@{reg53}'),
                     (overlay_set_display, base+'ready', 1), (overlay_set_text, base+'ready', '@{reg54}')]
        for path, field in enumerate(('a','b')):
            draw += [(try_begin,), (troop_get_upgrade_troop, ':upgrade', ':type', path),
                     (gt, ':upgrade', 0), (str_store_troop_name, s52, ':upgrade'),
                     (overlay_set_display, base+field, 1), (overlay_set_text, base+field, s52), (try_end,)]
        draw += [(try_end,), (try_end,)]
        for field, action in [('a',PROMOTE),('b',SECONDARY),('remove',DISMISS)]:
            events += [(else_try,), (eq, ':button', base+field), (eq, '$roster_ready', 1),
                       (assign, reg51, i), (dict_get_int, ':idx', '$roster_data', '@stack{reg51}', -1),
                       (assign, ':action', action)]
            if action == DISMISS:
                events += [(dict_get_int, ':hurt', '$roster_data', '@hurt{reg51}', 0),
                           (try_begin,), (lt, ':hurt', 0), (assign, ':action', RELEASE), (try_end,)]
                events += [(try_begin,), (neq, '$roster_confirm', ':button'),
                           (assign, '$roster_confirm', ':button'),
                           (dict_get_int, ':type', '$roster_data', '@type{reg51}', -1),
                           (str_store_troop_name, s51, ':type'),
                           (overlay_set_text, '$roster_hint', '@Click the same button again to remove one {s51}.'),
                           (else_try,)] + ask(':action', ':idx') + [(try_end,)]
            else:
                events += ask(':action', ':idx')
    messages = ['Actions affect one soldier. Dismiss and Release are permanent.',
                'Roster changed. Check the updated list.', 'Finish the encounter first.',
                'Move closer or wait for fresh volunteers.', 'Party full. Increase Leadership.',
                'Not enough denars.', 'No eligible soldier. Refresh your party.',
                'Win battles to earn promotion XP or choose another path.']
    for code, text in enumerate(messages):
        draw += [(try_begin,), (eq, '$roster_status', code),
                 (overlay_set_text, '$roster_hint', '@' + text), (try_end,)]
    run = [(try_begin,), (this_or_next | key_clicked, key_escape), (eq, '$roster_close', 1),
               (assign, '$roster_open', 0), (dict_free, '$roster_data'), (presentation_set_duration, 0),
           (else_try,), (eq, '$roster_dirty', 1), (assign, '$roster_dirty', 0),
               (assign, '$roster_ready', 1)] + draw + [(try_end,)]
    return [(ti_on_presentation_load, load + ask(VIEW)), (ti_on_presentation_run, run),
            (ti_on_presentation_event_state_change, events + [(try_end,)])]


def install(rows):
    (row,) = [p for p in rows if p[0] == 'multiplayer_campaign_party_window']
    row[3][:] = window()
