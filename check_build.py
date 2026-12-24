"""Fail before installation if a changed Warband script has unbalanced blocks."""
import os


def verify(folder):
    watched = set(['multiplayer_campaign_client_events', 'multiplayer_campaign_server_events',
                   'multiplayer_campaign_player_joined', 'multiplayer_campaign_player_exit',
                   'wse_window_opened', 'game_event_party_encounter',
                   'ml_checkpoint', 'wse_game_saved', 'wse_savegame_loaded',
                   'wse_console_command_received', 'ml_init_hero', 'ml_fits',
                   'ml_market', 'ml_company', 'ml_share', 'ml_change', 'ml_handle', 'ml_reward', 'ml_export', 'ml_snapshot'])
    with open(os.path.join(folder, 'scripts.txt')) as data:
        next(data)
        total = int(next(data))
        for unused in range(total):
            name = next(data).split()[0]
            row = next(data)
            if name not in watched:
                continue
            watched.remove(name)
            words = iter(map(int, row.split()))
            depth = 0
            for line in range(next(words)):
                op = next(words) & 0x3fffffff
                for arg in range(next(words)):
                    next(words)
                if op in (4, 6, 7, 11, 12, 16, 17, 18):
                    depth += 1
                if op in (3, 5) and not depth:
                    raise ValueError('%s unmatched block at %d' % (name, line))
                if op == 3:
                    depth -= 1
            if depth:
                raise ValueError('%s incomplete block' % name)
    if watched:
        raise ValueError('Missing scripts: %s' % sorted(watched))
