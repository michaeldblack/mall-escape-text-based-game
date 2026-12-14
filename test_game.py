from app import app, load_world_catalog

def setup_client():
    app.config['TESTING'] = True
    with app.app_context():
        load_world_catalog()
    return app.test_client()

def test_login():
    client = setup_client()
    res = client.post('/game/login', json={'username': 'solo_hero2', 'password': 'password123'})
    print("Login:", res.status_code, res.get_json())
    assert res.status_code == 200, f"❌ Login test failed: got {res.status_code}"
    print("✅ Login test passed")

def test_move():
    client = setup_client()
    client.post('/game/login', json={'username': 'solo_hero2', 'password': 'password123'})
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
    client.post('/game/login', json={'username': 'solo_hero2', 'password': 'password123'})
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
    client.post('/game/login', json={'username': 'solo_hero2', 'password': 'password123'})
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
    from controllers.player_controller import award_experience, xp_to_next_level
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
    client.post('/game/login', json={'username': 'solo_hero2', 'password': 'password123'})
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

def test_cast_spell():
    client = setup_client()
    client.post('/game/login', json={'username': 'solo_hero2', 'password': 'password123'})
    with client.session_transaction() as sess:
        sess['level'] = 2
        sess['hp'] = 1
        sess['mp'] = 20

    # 1. Starter spell (heal) works and scales with intelligence
    res = client.post('/game/combat/cast', json={'spell': 'heal'})
    print("Cast:", res.status_code, res.get_json())
    assert res.status_code == 200, f"❌ Cast test failed: got {res.status_code}"
    with client.session_transaction() as sess:
        assert sess['hp'] > 1, "❌ Cast test failed: heal didn't restore HP"
        sess['mp'] = 0

    # 2. Casting without enough MP fails
    bad = client.post('/game/combat/cast', json={'spell': 'heal'})
    assert bad.status_code == 400, "❌ Cast test failed: cast without enough MP"

    # 3. Unknown spell (blast) fails before reading its spellbook
    with client.session_transaction() as sess:
        sess['mp'] = 40
        # Find a room with a mob so we have a valid target for blast
        mob_room_id = next(r_id for r_id, mobs in sess['mobs'].items() if mobs)
        sess['current_room_id'] = int(mob_room_id)
        mob_id = next(iter(sess['mobs'][mob_room_id].keys()))
        # Place a Blast Spellbook in the player's session inventory
        sess['inventory']['99999'] = {
            'name': 'Blast Spellbook',
            'item_type': 'spellbook',
            'slot_type': None,
            'is_artifact': False,
            'is_equipped': False,
            'attack_bonus': 0,
            'defense_bonus': 0,
            'heal_amount': 0,
            'spell_name': 'blast'
        }

    unlearned = client.post('/game/combat/cast', json={'spell': 'blast', 'mob_instance_id': mob_id})
    assert unlearned.status_code == 400, "❌ Cast test failed: cast unlearned spell should fail"

    # 4. Reading the Blast Spellbook while below level 4 is rejected and keeps the book
    too_low = client.post('/game/item/use', json={'item_instance_id': '99999'})
    print("Too low level for spellbook:", too_low.status_code, too_low.get_json())
    assert too_low.status_code == 400, "❌ Cast test failed: reading spellbook below required level should fail"
    with client.session_transaction() as sess:
        assert 'blast' not in sess.get('known_spells', []), "❌ Cast test failed: blast learned despite low level"
        assert '99999' in sess['inventory'], "❌ Cast test failed: spellbook was consumed on failed read"
        sess['level'] = 4

    # 5. Reading the Blast Spellbook at level 4 teaches 'blast' and consumes the book
    learn = client.post('/game/item/use', json={'item_instance_id': '99999'})
    print("Learn spell:", learn.status_code, learn.get_json())
    assert learn.status_code == 200, f"❌ Cast test failed: failed to read spellbook ({learn.status_code})"
    with client.session_transaction() as sess:
        assert 'blast' in sess['known_spells'], "❌ Cast test failed: blast not added to known_spells"
        assert '99999' not in sess['inventory'], "❌ Cast test failed: spellbook was not consumed"

    # 6. Casting 'blast' now succeeds
    blast = client.post('/game/combat/cast', json={'spell': 'blast', 'mob_instance_id': mob_id})
    print("Cast blast:", blast.status_code, blast.get_json())
    assert blast.status_code == 200, f"❌ Cast test failed: blast failed after learning ({blast.status_code})"
    print("✅ Cast & spellbook test passed")

def test_bad_input():
    client = setup_client()
    # Not logged in
    res = client.post('/game/combat/attack', json={'mob_instance_id': 1})
    print("Not logged in:", res.status_code, res.get_json())
    assert res.status_code == 401, f"❌ Bad input test failed: not-logged-in got {res.status_code}"

    client.post('/game/login', json={'username': 'solo_hero2', 'password': 'password123'})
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
    from models import db, Item
    client = setup_client()
    client.post('/game/login', json={'username': 'solo_hero2', 'password': 'password123'})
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
        item = db.session.get(Item, int(item_id))
        assert item.player_id == player_id, "❌ Pickup test failed: database owner is wrong"
        assert item.room_id is None, "❌ Pickup test failed: item still on the floor"
        # Reset the item back to the floor so repeated test runs always have an item to pick up
        item.player_id = None
        item.room_id = int(room_key)
        db.session.commit()
    print("✅ Pickup test passed")

def test_potions_and_spellbooks():
    client = setup_client()
    client.post('/game/login', json={'username': 'solo_hero2', 'password': 'password123'})

    # Find the rooms holding the seeded Standard Potion and Spark Spellbook
    with client.session_transaction() as sess:
        sess['hp'] = 10
        sess['max_hp'] = 50
        potion_room, potion_id = next(
            (r_id, k)
            for r_id, items in sess['floor_items'].items()
            for k, v in items.items()
            if v['name'] == 'Standard Potion'
        )
        book_room, book_id = next(
            (r_id, k)
            for r_id, items in sess['floor_items'].items()
            for k, v in items.items()
            if v['name'] == 'Spark Spellbook'
        )
        sess['current_room_id'] = int(potion_room)

    # 1. Pick up and drink Standard Potion (heals 25 HP from template)
    assert client.post('/game/item/pickup', json={'item_instance_id': potion_id}).status_code == 200
    drink = client.post('/game/item/use', json={'item_instance_id': potion_id})
    print("Use potion:", drink.status_code, drink.get_json())
    assert drink.status_code == 200, f"❌ Potion test failed: got {drink.status_code}"
    with client.session_transaction() as sess:
        assert sess['hp'] == 35, f"❌ Potion test failed: expected 35 HP, got {sess['hp']}"
        assert potion_id not in sess['inventory'], "❌ Potion test failed: potion was not consumed"
        sess['current_room_id'] = int(book_room)

    # 2. Pick up and study Spark Spellbook, then verify duplicate learn is rejected
    assert client.post('/game/item/pickup', json={'item_instance_id': book_id}).status_code == 200
    study = client.post('/game/item/use', json={'item_instance_id': book_id})
    print("Use spellbook:", study.status_code, study.get_json())
    assert study.status_code == 200, f"❌ Spellbook test failed: got {study.status_code}"
    with client.session_transaction() as sess:
        assert 'spark' in sess['known_spells'], "❌ Spellbook test failed: spark not in known_spells"
        assert book_id not in sess['inventory'], "❌ Spellbook test failed: spellbook was not consumed"
        sess['inventory']['99998'] = {'name': 'Spark Spellbook', 'item_type': 'spellbook', 'spell_name': 'spark'}

    dup = client.post('/game/item/use', json={'item_instance_id': '99998'})
    assert dup.status_code == 400, "❌ Spellbook test failed: duplicate spellbook should return 400"
    print("✅ Potion & spellbook test passed")

if __name__ == '__main__':
    test_login()
    test_move()
    test_attack()
    test_save()
    test_level_up()
    test_spend_stats()
    test_cast_spell()
    test_bad_input()
    test_pickup()
    test_potions_and_spellbooks()
    print("✅ All tests completed.")