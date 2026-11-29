from app import app, load_world_catalog

def setup_client():
    with app.app_context():
        load_world_catalog()
    return app.test_client()

def test_login():
    client = setup_client()
    res = client.post('/game/login', json={'username': 'solo_hero', 'password': 'password123'})
    print("Login:", res.status_code, res.get_json())
    assert res.status_code == 200, f"❌ Login test failed: got {res.status_code}"
    print("✅ Login test passed")

def test_move():
    client = setup_client()
    client.post('/game/login', json={'username': 'solo_hero', 'password': 'password123'})
    with client.session_transaction() as sess:
        room_id = sess['current_room_id']
    from app import ROOMS
    direction = next(iter(ROOMS[room_id]['exits']))
    res = client.post('/game/room/move', json={'direction': direction})
    print("Move:", res.status_code, res.get_json())
    assert res.status_code == 200, f"❌ Move test failed: got {res.status_code}"
    print("✅ Move test passed")

def test_attack():
    client = setup_client()
    client.post('/game/login', json={'username': 'solo_hero', 'password': 'password123'})
    with client.session_transaction() as sess:
        room_key, room_mobs = next((r, m) for r, m in sess['mobs'].items() if m)
        mob_id = next(iter(room_mobs))
        sess['current_room_id'] = int(room_key)
    res = client.post('/game/combat/attack', json={'mob_instance_id': mob_id})
    print("Attack:", res.status_code, res.get_json())
    assert res.status_code == 200, f"❌ Attack test failed: got {res.status_code}"
    assert res.get_json()['status'] in ('ongoing', 'victory', 'defeat')
    print("✅ Attack test passed")

def test_save():
    from models import Player
    client = setup_client()
    client.post('/game/login', json={'username': 'solo_hero', 'password': 'password123'})
    with client.session_transaction() as sess:
        sess['experience'] = 42
        player_id = sess['player_id']
    res = client.post('/game/save')
    print("Save:", res.status_code, res.get_json())
    assert res.status_code == 200, f"❌ Save test failed: got {res.status_code}"
    with app.app_context():
        player = Player.query.get(player_id)
        assert player.experience == 42, f"❌ Save test failed: experience is {player.experience}"
    print("✅ Save test passed")

def test_level_up():
    from app import award_experience, xp_to_next_level
    with app.test_request_context():
        from flask import session
        session.update({'experience': 0, 'level': 1, 'stat_points': 0})
        big_xp = xp_to_next_level(1) + xp_to_next_level(2)
        levels = award_experience(big_xp)
        print("Level up:", levels, "levels, now level", session['level'], "with", session['stat_points'], "points")
        assert levels == 2, f"❌ Level test failed: gained {levels} levels"
        assert session['stat_points'] == 6, f"❌ Level test failed: {session['stat_points']} points"
    print("✅ Level-up test passed")

def test_spend_stats():
    client = setup_client()
    client.post('/game/login', json={'username': 'solo_hero', 'password': 'password123'})
    with client.session_transaction() as sess:
        sess['stat_points'] = 3
        start_con = sess['constitution']
    res = client.post('/game/stats/spend', json={'stat': 'constitution', 'amount': 2})
    print("Spend:", res.status_code, res.get_json())
    assert res.status_code == 200, f"❌ Spend test failed: got {res.status_code}"
    with client.session_transaction() as sess:
        assert sess['constitution'] == start_con + 2, "❌ Spend test failed: constitution didn't go up"
        assert sess['max_hp'] == sess['constitution'] * 10, "❌ Spend test failed: max HP is wrong"
    bad = client.post('/game/stats/spend', json={'stat': 'constitution', 'amount': 5})
    assert bad.status_code == 400, "❌ Spend test failed: allowed spending too many points"
    print("✅ Stat spend test passed")

def test_cast():
    client = setup_client()
    client.post('/game/login', json={'username': 'solo_hero', 'password': 'password123'})
    with client.session_transaction() as sess:
        sess['level'] = 2
        sess['hp'] = 1
        sess['mp'] = 20
    res = client.post('/game/combat/cast', json={'spell': 'heal'})
    print("Cast:", res.status_code, res.get_json())
    assert res.status_code == 200, f"❌ Cast test failed: got {res.status_code}"
    with client.session_transaction() as sess:
        assert sess['hp'] > 1, "❌ Cast test failed: heal didn't restore HP"
        sess['mp'] = 0
    bad = client.post('/game/combat/cast', json={'spell': 'heal'})
    assert bad.status_code == 400, "❌ Cast test failed: cast without enough MP"
    print("✅ Cast test passed")

def test_bad_input():
    client = setup_client()
    # Not logged in
    res = client.post('/game/combat/attack', json={'mob_instance_id': 1})
    print("Not logged in:", res.status_code, res.get_json())
    assert res.status_code == 401, f"❌ Bad input test failed: not-logged-in got {res.status_code}"

    client.post('/game/login', json={'username': 'solo_hero', 'password': 'password123'})
    # Mob that isn't here
    res = client.post('/game/combat/attack', json={'mob_instance_id': 99999})
    print("Missing mob:", res.status_code, res.get_json())
    assert res.status_code == 400, f"❌ Bad input test failed: missing mob got {res.status_code}"

    # Direction with no exit
    res = client.post('/game/room/move', json={'direction': 'upside-down'})
    print("Bad direction:", res.status_code, res.get_json())
    assert res.status_code == 400, f"❌ Bad input test failed: bad direction got {res.status_code}"
    print("✅ Bad input test passed")

def test_pickup():
    from models import Item
    client = setup_client()
    client.post('/game/login', json={'username': 'solo_hero', 'password': 'password123'})
    with client.session_transaction() as sess:
        room_key, room_items = next((r, i) for r, i in sess['floor_items'].items() if i)
        item_id = next(iter(room_items))
        sess['current_room_id'] = int(room_key)
        player_id = sess['player_id']
    res = client.post('/game/item/pickup', json={'item_instance_id': item_id})
    print("Pickup:", res.status_code, res.get_json())
    assert res.status_code == 200, f"❌ Pickup test failed: got {res.status_code}"
    with client.session_transaction() as sess:
        assert item_id in sess['inventory'], "❌ Pickup test failed: item not in inventory"
    client.post('/game/save')
    with app.app_context():
        item = Item.query.get(int(item_id))
        assert item.player_id == player_id, "❌ Pickup test failed: database owner is wrong"
        assert item.room_id is None, "❌ Pickup test failed: item still on the floor"
    print("✅ Pickup test passed")

if __name__ == '__main__':
    test_login()
    test_move()
    test_attack()
    test_save()
    test_level_up()
    test_spend_stats()
    test_cast()
    test_bad_input()
    test_pickup()
    print("✅ All tests completed.")