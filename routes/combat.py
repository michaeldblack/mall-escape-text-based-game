from flask import Blueprint, request, jsonify, session
from models import db, Item
from controllers.session_controller import item_to_dict
from controllers.player_controller import player_attack
from controllers.combat_controller import (
    SPELLS,
    spells_known,
    calculate_damage,
    find_target_mob,
    finish_round,
)

combat_bp = Blueprint('combat', __name__)


@combat_bp.route('/game/combat/attack', methods=['POST'])
def attack_mob():
    """Player performs a basic weapon/melee attack against a mob in the current room."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401
    data = request.get_json()
    mob_id = str(data.get('mob_instance_id'))
    mob, db_mob = find_target_mob(mob_id)
    if not mob:
        return jsonify({'status': 'error', 'message': 'Target is not here or already defeated'}), 400
    damage = calculate_damage(player_attack(), mob.get('defense', 0), session['luck'], mob.get('luck', 0))
    mob['hp'] = max(0, mob['hp'] - damage)
    return finish_round(mob_id, mob, db_mob, [f"You attack the {mob['name']} for {damage} damage!"])

@combat_bp.route('/game/combat/cast', methods=['POST'])
def cast_spell():
    """Player casts a spell if they know it and have enough MP; power scales with intelligence."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401
    data = request.get_json()
    spell_name = (data.get('spell') or '').lower()
    spell = SPELLS.get(spell_name)
    if not spell or spell_name not in spells_known(session['level']):
        return jsonify({'status': 'error', 'message': "You don't know that spell"}), 400
    if session['mp'] < spell['mp_cost']:
        return jsonify({'status': 'error', 'message': 'Not enough MP'}), 400

    scaled_power = int(spell['power'] + session.get('intelligence', 5) * 1.5)

    if spell['effect'] == 'heal':
        session['mp'] -= spell['mp_cost']
        healed = min(scaled_power, session['max_hp'] - session['hp'])
        session['hp'] += healed
        session.modified = True
        return jsonify({'status': 'success', 'combat_log': [f"You cast {spell_name} and heal {healed} HP."],
                        'player_health': session['hp'], 'player_mp': session['mp']})
    # Damage spell: check the target before spending MP
    mob_id = str(data.get('mob_instance_id'))
    mob, db_mob = find_target_mob(mob_id)
    if not mob:
        return jsonify({'status': 'error', 'message': 'Target is not here or already defeated'}), 400
    session['mp'] -= spell['mp_cost']
    damage = calculate_damage(scaled_power, mob.get('defense', 0), session['luck'], mob.get('luck', 0))
    mob['hp'] = max(0, mob['hp'] - damage)
    return finish_round(mob_id, mob, db_mob, [f"You cast {spell_name} on the {mob['name']} for {damage} damage!"])

@combat_bp.route('/game/combat/examine_corpse', methods=['POST'])
def examine_corpse():
    """Returns what items are on a corpse in the current room without picking them up."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    data = request.get_json(silent=True) or {}
    target = (data.get('target') or '').strip().lower()
    room_key = str(session['current_room_id'])
    room_corpses = (session.get('corpses') or {}).get(room_key, {})

    if not room_corpses:
        return jsonify({'status': 'error', 'message': 'There is no corpse here.'}), 400

    # Match a specific corpse if the player typed e.g. "look corpse of shoplifter", or default to the first corpse
    corpse = None
    if target and target != 'corpse':
        for c in room_corpses.values():
            if target in c['name'].lower() or target in c.get('mob_name', '').lower():
                corpse = c
                break
        if not corpse:
            return jsonify({'status': 'error', 'message': f"You don't see '{target}' here."}), 400
    else:
        corpse = next(iter(room_corpses.values()))

    items = list(corpse.get('items', {}).values())
    if not items:
        return jsonify({'status': 'success', 'message': f"The {corpse['name']} is empty.", 'items': []})

    item_names = ', '.join(i['name'] for i in items)
    return jsonify({
        'status': 'success',
        'message': f"On the {corpse['name']}, you see: {item_names}.",
        'items': items,
    })

@combat_bp.route('/game/combat/loot', methods=['POST'])
def loot_mob():
    """Loots either one specific item (by item_name) or all dropped loot from defeated mobs in the room."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    data = request.get_json(silent=True) or {}
    target_name = (data.get('item_name') or '').strip().lower()
    room_key = str(session['current_room_id'])
    room_corpses = (session.get('corpses') or {}).get(room_key, {})
    lootable = session.get('lootable', {})

    if not lootable:
        if room_corpses:
            first_corpse = next(iter(room_corpses.values()))
            return jsonify({'status': 'error', 'message': f"The {first_corpse['name']} is empty."}), 400
        return jsonify({'status': 'error', 'message': 'There is no corpse here to loot.'}), 400

    # Find matching item IDs (either one matching item_name, or all items in lootable)
    if target_name:
        matched_ids = [
            item_id for item_id, item_data in lootable.items()
            if item_data['name'].lower() == target_name
        ]
        if not matched_ids:
            return jsonify({'status': 'error', 'message': f"There is no '{target_name}' on the corpse."}), 400
        matched_ids = [matched_ids[0]]
    else:
        matched_ids = list(lootable.keys())

    names = []
    if session['is_single_player']:
        for item_id in matched_ids:
            item_data = lootable.pop(item_id)
            for corpse in room_corpses.values():
                corpse.get('items', {}).pop(item_id, None)
            session['inventory'][item_id] = item_data
            names.append(item_data['name'])
    else:
        for item_id in matched_ids:
            claimed = Item.query.filter_by(
                id=int(item_id),
                room_id=session['current_room_id'],
                world_player_id=None,
                player_id=None
            ).update({'player_id': session['player_id'], 'room_id': None})
            if claimed:
                db_item = db.session.get(Item, int(item_id))
                item_data = lootable.pop(item_id)
                for corpse in room_corpses.values():
                    corpse.get('items', {}).pop(item_id, None)
                session['inventory'][item_id] = item_to_dict(db_item, is_equipped=False)
                names.append(item_data['name'])
            else:
                lootable.pop(item_id, None)
        db.session.commit()
        if not names:
            return jsonify({'status': 'error', 'message': 'Someone else already grabbed that loot!'}), 400

    session.modified = True
    return jsonify({
        'status': 'success',
        'message': f"You looted: {', '.join(names)}.",
        'looted_items': names,
        'remaining_loot': list(lootable.values())
    })