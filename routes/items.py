from flask import Blueprint, request, jsonify, session
from models import db, Item
from controllers.session_controller import item_to_dict
from controllers.player_controller import format_inventory, apply_healing_potion
from controllers.combat_controller import SPELLS

items_bp = Blueprint('items', __name__)


@items_bp.route('/game/item/pickup', methods=['POST'])
def pickup_item():
    """Picks up a floor item. Single player uses only the session; multiplayer claims the shared item in the database."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401
    data = request.get_json()
    item_id = str(data.get('item_instance_id'))
    room_key = str(session['current_room_id'])
    if session['is_single_player']:
        # Private world: move the item from the room's floor to the inventory, all in the session
        room_items = session['floor_items'].get(room_key, {})
        item_data = room_items.pop(item_id, None)
        if not item_data:
            return jsonify({'status': 'error', 'message': 'That item is not in this room'}), 400
        session['inventory'][item_id] = item_data
        session.modified = True
        return jsonify({'status': 'success', 'message': f"You picked up the {item_data['name']}!"})
    # Shared world: claim it in the database so nobody else can take it
    claimed = Item.query.filter_by(
        id=int(item_id),
        room_id=session['current_room_id'],
        world_player_id=None,
        player_id=None
    ).update({'player_id': session['player_id'], 'room_id': None})
    db.session.commit()
    if not claimed:
        return jsonify({'status': 'error', 'message': 'That item is gone or not in this room'}), 400
    item = db.session.get(Item, int(item_id))
    session['inventory'][item_id] = item_to_dict(item, is_equipped=False)
    session.modified = True
    return jsonify({'status': 'success', 'message': f"You picked up the {item.template.name}!"})


@items_bp.route('/game/item/equip', methods=['POST'])
def equip_item():
    """Equips an inventory item into its slot, using only the session."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    item_id = str(request.get_json().get('item_instance_id'))
    inventory = session['inventory']
    item = inventory.get(item_id)

    if not item:
        return jsonify({'status': 'error', 'message': 'Item is not in your inventory'}), 400
    if not item['slot_type']:
        return jsonify({'status': 'error', 'message': f"The {item['name']} cannot be equipped."}), 400

    # Unequip anything already in that slot
    for other_id, other in inventory.items():
        if other_id != item_id and other['is_equipped'] and other['slot_type'] == item['slot_type']:
            other['is_equipped'] = False

    item['is_equipped'] = True
    session.modified = True
    return jsonify({'status': 'success', 'message': f"You equipped the {item['name']} in your {item['slot_type']} slot!"})


@items_bp.route('/game/item/unequip', methods=['POST'])
def unequip_item():
    """Unequips an item, using only the session."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    item_id = str(request.get_json().get('item_instance_id'))
    item = session['inventory'].get(item_id)

    if not item:
        return jsonify({'status': 'error', 'message': 'Item is not in your inventory'}), 400
    if not item['is_equipped']:
        return jsonify({'status': 'error', 'message': 'Item is not currently equipped'}), 400

    item['is_equipped'] = False
    session.modified = True
    return jsonify({'status': 'success', 'message': f"You unequipped the {item['name']}."})

def _use_potion(item_id: str, item: dict):
    """Applies a potion's heal amount from the item and queues deletion for next save."""
    if 'apply_healing_potion' in globals() and callable(globals()['apply_healing_potion']):
        healed = apply_healing_potion(item)
    else:
        heal_amt = int(item.get('heal_amount') or 0)
        max_hp = int(session.get('max_hp') or 1)
        current_hp = int(session.get('hp') or 0)
        new_hp = min(max_hp, current_hp + heal_amt)
        healed = max(0, new_hp - current_hp)
        session['hp'] = new_hp

    session['inventory'].pop(item_id, None)
    session.setdefault('consumed_items', []).append(item_id)
    session.modified = True

    return jsonify({
        'status': 'success',
        'message': (
            f"You consumed the {item.get('name', 'potion')} and restored {healed} HP! "
            f"Current HP: {session.get('hp')}/{session.get('max_hp')}"
        )
    }), 200


def _use_spellbook(item_id: str, item: dict):
    """Teaches a spell from a spellbook if eligible and consumes the book in session."""
    spell_name = (item.get('spell_name') or '').strip().lower()
    if not spell_name:
        return jsonify({'status': 'error', 'message': f"The {item.get('name', 'spellbook')} is blank."}), 400

    spells_catalog = globals().get('SPELLS') or {}
    spell = spells_catalog.get(spell_name)
    if not spell:
        return jsonify({'status': 'error', 'message': f"Unknown spell '{spell_name}'."}), 400

    req_level = int(spell.get('level_required', 1) or 1)
    if int(session.get('level', 1) or 1) < req_level:
        return jsonify({
            'status': 'error',
            'message': f"You need to reach level {req_level} before you can understand the {item.get('name', 'spellbook')}."
        }), 400

    known = session.setdefault('known_spells', [])
    known_lower = {str(s).strip().lower() for s in known}
    if spell_name in known_lower:
        return jsonify({'status': 'error', 'message': f"You already know {spell_name}."}), 400

    known.append(spell_name)
    session['known_spells'] = known
    session['inventory'].pop(item_id, None)
    session.setdefault('consumed_items', []).append(item_id)
    session.modified = True

    return jsonify({
        'status': 'success',
        'message': f"You studied the {item.get('name', 'spellbook')} and learned {spell_name}!"
    }), 200


@items_bp.route('/game/item/use', methods=['POST'])
def use_consumable():
    """Uses a consumable item (potion or spellbook) from the session; marks it for deletion at the next save."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    payload = request.get_json(silent=True) or {}
    raw_item_id = payload.get('item_instance_id')
    if raw_item_id is None or str(raw_item_id).strip() == '':
        return jsonify({'status': 'error', 'message': 'Missing item_instance_id'}), 400

    item_id = str(raw_item_id)
    inventory = session.get('inventory') or {}
    item = inventory.get(item_id)

    if not item:
        return jsonify({'status': 'error', 'message': 'Item is not in your inventory'}), 400

    item_type = (item.get('item_type') or '').strip().lower()
    if item_type == 'potion':
        return _use_potion(item_id, item)
    if item_type == 'spellbook':
        return _use_spellbook(item_id, item)

    return jsonify({'status': 'error', 'message': f"You cannot use or consume a {item.get('name', 'that item')}."}), 400

@items_bp.route('/game/inventory', methods=['GET'])
def view_inventory():
    """Returns the player's formatted inventory and artifact count from the session."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    inventory = session.get('inventory', {})
    formatted = format_inventory(inventory)
    artifact_count = sum(1 for item in inventory.values() if item.get('is_artifact'))
    return jsonify({
        'status': 'success',
        'equipped': formatted['equipped'],
        'carried': formatted['carried'],
        'attack_bonus': formatted['attack_bonus'],
        'defense_bonus': formatted['defense_bonus'],
        'artifact_count': artifact_count
    })

@items_bp.route('/game/item/examine', methods=['POST'])
def examine_item():
    """Inspects an item on the floor or in the player's inventory and returns its details."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    data = request.get_json(silent=True) or {}
    target = (data.get('target') or '').strip().lower()
    if not target:
        return jsonify({'status': 'error', 'message': 'Examine what?'}), 400

    # 1. Check the player's inventory first
    found = None
    location = 'in your inventory'
    for item_data in (session.get('inventory') or {}).values():
        if target in item_data.get('name', '').lower():
            found = item_data
            break

    # 2. Otherwise check items on the current room's floor
    if not found:
        room_id = session.get('current_room_id')
        room_key = str(room_id)
        if session.get('is_single_player'):
            all_floor = session.get('floor_items') or {}
            floor_dict = all_floor.get(room_key) or all_floor.get(room_id) or {}
            for item_data in floor_dict.values():
                if target in item_data.get('name', '').lower():
                    found = item_data
                    location = 'on the floor'
                    break
        else:
            db_items = Item.query.filter_by(room_id=room_id, world_player_id=None, player_id=None, mob_id=None).all()
            for i in db_items:
                if target in i.template.name.lower():
                    found = item_to_dict(i, is_equipped=False)
                    location = 'on the floor'
                    break

    if not found:
        return jsonify({'status': 'error', 'message': f"You don't see '{target}' here or in your inventory."}), 404

    details = [f"{found['name']} ({location}) — type: {found.get('item_type', 'misc')}"]
    if found.get('slot_type'):
        details.append(f"slot: {found['slot_type']}")
    if found.get('attack_bonus'):
        details.append(f"+{found['attack_bonus']} ATK")
    if found.get('defense_bonus'):
        details.append(f"+{found['defense_bonus']} DEF")
    if found.get('heal_amount'):
        details.append(f"heals {found['heal_amount']} HP")
    if found.get('spell_name'):
        details.append(f"teaches '{found['spell_name']}'")
    if found.get('is_artifact'):
        details.append("Artifact")

    return jsonify({'status': 'success', 'message': ', '.join(details) + '.', 'item': found})