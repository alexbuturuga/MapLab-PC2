# Independent map diagnostics for the isolated K700 reference build.
simple_triggers.append((0.1, [
    (multiplayer_is_campaign,),
    (multiplayer_is_server,),
    (get_campaign_time, reg50),
    (try_for_players, ":peer", 1),
        (player_get_party_id, ":army", ":peer"),
        (ge, ":army", 0),
        (party_is_active, ":army"),
        (party_get_player_id, reg53, ":army"),
        (assign, reg51, ":peer"),
        (assign, reg52, ":army"),
        (party_get_position, pos55, ":army"),
        (position_get_x, reg54, pos55),
        (position_get_y, reg55, pos55),
        (server_add_message_to_log, "@MAP2 t={reg50} peer={reg51} party={reg52} owner={reg53} x={reg54} y={reg55}"),
    (try_end,),
]))
