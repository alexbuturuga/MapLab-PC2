"""Client-only inventory and character sheets. Never edit the local campaign hero."""
from hero import *
import market
from header_presentations import *
from header_triggers import *

EQUIPMENT = ['Weapon 1', 'Weapon 2', 'Weapon 3', 'Weapon 4',
             'Head', 'Body', 'Feet', 'Hands', 'Mount']
INK, RED, TEAL = 0x302318, 0x842811, 0x185645


def receive():
    return [
        (else_try,), (is_between, ':event_type', BEGIN, END + 1),
            (neg | multiplayer_is_server,), (eq, '$sheet_open', 1), (eq, '$market_mode', 0),
            (store_script_param, reg51, 2), (store_script_param, ':first', 3),
            (store_script_param, ':second', 4),
            (try_begin,), (eq, ':event_type', BEGIN),
                (dict_clear, '$sheet_data'),
                (assign, '$sheet_ready', 0),
                (assign, '$sheet_version', reg51),
                (assign, '$sheet_capacity', ':first'), (assign, '$sheet_gold', ':second'),
            (else_try,), (eq, ':event_type', ITEM),
                (dict_set_int, '$sheet_data', '@item{reg51}', ':first'),
                (dict_set_int, '$sheet_data', '@detail{reg51}', ':second'),
            (else_try,), (eq, ':event_type', STAT),
                (dict_set_int, '$sheet_data', '@stat{reg51}', ':first'),
                (val_add, reg51, 1),
                (dict_set_int, '$sheet_data', '@stat{reg51}', ':second'),
            (else_try,), (eq, ':event_type', END), (eq, reg51, '$sheet_version'),
                (assign, '$sheet_status', ':first'), (assign, '$sheet_redraw', 1),
                (assign, '$sheet_ready', 1), (assign, '$sheet_selected', -1),
            (try_end,),
    ]


def label(key, text, x, y, size=900, button=False, color=INK):
    kind = create_button_overlay if button else create_text_overlay
    ops = [(kind, key, '@' + text, tf_left_align | tf_single_line),
           (position_set_x, pos51, x), (position_set_y, pos51, y),
           (overlay_set_position, key, pos51),
           (position_set_x, pos51, size), (position_set_y, pos51, size),
           (overlay_set_size, key, pos51), (overlay_set_color, key, color)]
    if button:
        ops.append((overlay_set_hilight_color, key, RED))
    return ops


def submit(op, a=0, b=0):
    return [(assign, '$sheet_ready', 0),
            (overlay_set_text, '$sheet_notice', '@Waiting for campaign server...'),
            (multiplayer_send_4_int_to_server, REQUEST, op, a, b, '$sheet_version')]


def get(index, dest):
    return (dict_get_int, dest, '$sheet_data', '@stat%d' % index, 0)


def make(inventory):
    load = [
        (set_fixed_point_multiplier, 1000), (presentation_set_duration, 999999),
        (try_begin,), (eq, '$sheet_open', 1), (dict_free, '$sheet_data'), (try_end,),
        (dict_create, '$sheet_data'), (assign, '$sheet_open', 1),
        (assign, '$sheet_redraw', 0), (assign, '$sheet_version', 0), (assign, '$market_mode', 0),
        (assign, '$sheet_selected', -1), (assign, '$sheet_page', 0),
    ]
    load += label('$market_title' if inventory else ':title', 'Inventory' if inventory else 'Character', 62, 680, 1450, False, RED)
    load += label('$sheet_summary', 'Loading...', 62, 633, 910)
    load += label('$sheet_loot', 'No battle rewards yet.', 62, 156, 790, False, TEAL)
    load += label('$sheet_notice', 'Waiting...', 62, 111, 805, False, TEAL)
    load += label('$sheet_close', 'Close', 846, 52, 970, True)
    load += label('$sheet_refresh', 'Refresh', 62, 52, 900, True)
    draws = [get(0, reg52), get(1, reg53), get(2, reg54), get(3, reg55),
             (assign, reg56, '$sheet_gold'),
             (overlay_set_text, '$sheet_summary',
              '@Level {reg52}      XP {reg53} / {reg54}      Health {reg55}%      Denars {reg56}')]
    events = [(store_trigger_param_1, ':button'), (try_begin,),
              (eq, ':button', '$sheet_close'), (assign, '$sheet_closing', 1)]
    if inventory:
        events += market.actions()
    events += [
              (else_try,), (eq, ':button', '$sheet_refresh')] + submit(READ)
    if inventory:
        load += market.controls(label)
        load += label('$market_heading', 'Equipment', 62, 574, 1040, False, TEAL)
        load += label('$sheet_pack', 'Backpack', 523, 574, 1040, False, TEAL)
        load += label('$sheet_prev', 'Previous', 360, 52, 900, True)
        load += label('$sheet_next', 'Next', 558, 52, 900, True)
        draws += [(store_add, reg52, '$sheet_page', 1),
                  (store_sub, reg53, '$sheet_capacity', 10),
                  (val_add, reg53, PAGE - 1), (val_div, reg53, PAGE),
                  (overlay_set_text, '$sheet_pack', '@Backpack     {reg52} / {reg53}')]
        events += [(else_try,), (eq, ':button', '$sheet_prev'),
                   (val_sub, '$sheet_page', 1), (val_max, '$sheet_page', 0),
                   (assign, '$sheet_redraw', 1),
                   (else_try,), (eq, ':button', '$sheet_next'),
                   (store_add, ':page', '$sheet_page', 1),
                   (store_mul, ':start', ':page', PAGE), (val_add, ':start', 10),
                   (lt, ':start', '$sheet_capacity'), (assign, '$sheet_page', ':page'),
                   (assign, '$sheet_redraw', 1)]
        for i in range(18):
            key = '$sheet_row%d' % i
            left = i < 9
            prefix = EQUIPMENT[i] + '    ' if left else ''
            load += label(key, 'Empty', 62 if left else 523, 524 - (i % 9) * 44, 815, True)
            index = ([(assign, reg51, i)] if left else
                     [(store_mul, reg51, '$sheet_page', PAGE), (val_add, reg51, 10 + i - 9)])
            draws += index + [
                (overlay_set_display, key, 0),
                (try_begin,), (lt, reg51, '$sheet_capacity'),
                    (overlay_set_display, key, 1),
                    (dict_get_int, ':item', '$sheet_data', '@item{reg51}', -1),
                    (try_begin,), (is_between, ':item', 0, all_items_end),
                        (str_store_item_name, s51, ':item'),
                        (dict_get_int, ':info', '$sheet_data', '@detail{reg51}', 0),
                        (store_div, reg52, ':info', 256),
                        (try_begin,), (gt, reg52, 1),
                            (str_store_string, s52, '@{s51}  x{reg52}'),
                        (else_try,), (str_store_string, s52, s51), (try_end,),
                    (else_try,), (str_store_string, s52, '@[empty]'), (try_end,),
                    (overlay_set_text, key, '@' + prefix + '{s52}'),
                    (overlay_set_color, key, INK),
                    (eq, '$sheet_selected', reg51), (overlay_set_color, key, RED),
                (try_end,),
            ]
            events += [(else_try,), (eq, ':button', key), (eq, '$sheet_ready', 1)] + index + [
                (lt, reg51, '$sheet_capacity'),
            ] + market.click(left) + [
                (try_begin,), (eq, reg51, '$sheet_selected'),
                    (assign, '$sheet_selected', -1),
                (else_try,), (lt, '$sheet_selected', 0),
                    (dict_has_key, '$sheet_data', '@item{reg51}'),
                    (assign, '$sheet_selected', reg51),
                (else_try,),
            ] + submit(SWAP, '$sheet_selected', reg51) + [
                (try_end,), (assign, '$sheet_redraw', 1), (assign, '$sheet_status', 0), (try_end,)]
        hint = 'Select an item, then a destination. Select the same item to cancel.'
    else:
        offset = 8
        for col, (title, names, action) in enumerate([
                ('Attributes', ATTRS, ATTRIBUTE),
                ('Skills', [s.replace('_', ' ').title() for s, base in SKILLS], SKILL),
                ('Proficiencies', WEAPONS, WEAPON)]):
            x = [62, 335, 665][col]
            head = '$sheet_head%d' % col
            load += label(head, title, x, 574, 980, False, TEAL)
            draws += [get(4 + col, reg51),
                      (overlay_set_text, head, '@' + title + '    ({reg51})')]
            for i, name in enumerate(names):
                key = '$sheet_row%d' % offset
                load += label(key, name, x, 524 - i * 44, 835, True)
                draws += [get(offset, reg52),
                          (overlay_set_text, key, '@+   ' + name + '    {reg52}')]
                events += [(else_try,), (eq, ':button', key), (eq, '$sheet_ready', 1)] + submit(action, i)
                offset += 1
        hint = 'Click a stat to spend one point. Skill limit: one third of the related attribute.'
    load += [(assign, '$sheet_closing', 0)] + submit(READ)
    events += [(try_end,)]
    draws += [get(28, reg52), get(29, reg53), get(30, ':loot'),
              (try_begin,), (gt, reg52, 0),
                  (try_begin,), (is_between, ':loot', 1, all_items_end),
                      (str_store_item_name, s52, ':loot'),
                  (else_try,), (str_store_string, s52, '@Full backpack, 25 extra denars included'), (try_end,),
                  (overlay_set_text, '$sheet_loot', '@Last victory    +{reg52} XP     +{reg53} denars     {s52}'),
              (try_end,)]
    if inventory:
        draws = market.reset() + draws
    run = [(try_begin,), (this_or_next | key_clicked, key_escape), (eq, '$sheet_closing', 1),
               (assign, '$sheet_open', 0), (dict_free, '$sheet_data'),
               (presentation_set_duration, 0),
           (else_try,), (eq, '$sheet_ready', 1), (eq, '$sheet_redraw', 1),
               (assign, '$sheet_redraw', 0)]
    if inventory:
        run += [(try_begin,), (eq, '$market_mode', 1)] + market.draw() + [(else_try,)]
    run += draws
    run += [(overlay_set_text, '$sheet_notice', '@' + hint)]
    for status, msg in enumerate(['Inventory changed. Select again.', 'Incompatible slot or insufficient skill.',
                                  'No available points or limit reached.', 'Changes are locked during an encounter.'], 1):
        run += [(try_begin,), (eq, '$sheet_status', status),
                (overlay_set_text, '$sheet_notice', '@' + msg), (try_end,)]
    if inventory:
        run += [(try_end,)]
    run += [(try_end,)]
    return [(ti_on_presentation_load, load), (ti_on_presentation_run, run),
            (ti_on_presentation_event_state_change, events)]


def install(rows):
    for name in ('inventory', 'character'):
        (row,) = [p for p in rows if p[0] == 'multiplayer_campaign_' + name + '_window']
        row[3][:] = make(name == 'inventory')
