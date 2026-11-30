import sys
from flask import Blueprint, request, jsonify, session
from models import Item, Mob

movement_bp = Blueprint('movement', __name__)

DIRECTION_ALIASES = {
    'n': 'north',
    's': 'south',
    'e': 'east',
    'w': 'west',
    'ne': 'northeast',
    'nw': 'northwest',
    'se': 'southeast',
    'sw': 'southwest',
}


def get_rooms():
    """Fetches the in-memory ROOMS catalog from the running app module without re-importing app.py."""
    main_mod = sys.modules.get('__main__')
    if main_mod and hasattr(main_mod, 'ROOMS') and main_mod.ROOMS:
        return main_mod.ROOMS
    app_mod = sys.modules.get('app')
    if app_mod and hasattr(app_mod, 'ROOMS'):
        return app_mod.ROOMS
    from app import ROOMS, load_world_catalog
    if not ROOMS:
        load_world_catalog()
    return ROOMS

def describe_current_room():
    """Builds the current room dictionary (name, description, exits, items, mobs) for solo or multiplayer."""
    ROOMS = get_rooms()

    room_id = session.get('current_room_id')
    room = ROOMS.get(room_id)
    if not room:
        return None

    room_key = str(room_id)
    if session.get('is_single_player'):
        all_floor = session.get('floor_items') or {}
        floor_dict = all_floor.get(room_key) or all_floor.get(room_id) or {}
        items = [
            {'id': str(iid), 'name': data.get('name', 'Item'), 'item_type': data.get('item_type', 'misc')}
            for iid, data in floor_dict.items()
        ]
        all_mobs = session.get('mobs') or {}
        mob_dict = all_mobs.get(room_key) or all_mobs.get(room_id) or {}
        mobs = [
            {
                'id': str(mid),
                'name': data.get('name', 'Enemy'),
                'hp': data.get('hp', 1),
                'max_hp': data.get('max_hp', data.get('hp', 1)),
            }
            for mid, data in mob_dict.items() if data.get('hp', 0) > 0
        ]
    else:
        db_items = Item.query.filter_by(room_id=room_id, world_player_id=None, player_id=None, mob_id=None).all()
        items = [{'id': str(i.id), 'name': i.template.name, 'item_type': i.template.item_type} for i in db_items]
        db_mobs = Mob.query.filter_by(room_id=room_id, player_id=None, is_alive=True).all()
        mobs = [{'id': str(m.id), 'name': m.name, 'hp': m.hp, 'max_hp': m.max_hp} for m in db_mobs]

    room_corpses = (session.get('corpses') or {}).get(room_key, {})
    for cid, corpse in room_corpses.items():
        items.append({'id': f"corpse_{cid}", 'name': corpse['name'], 'item_type': 'corpse'})

    return {
        'id': room_id,
        'name': room['name'],
        'description': room['description'],
        'exits': list(room['exits'].keys()),
        'items': items,
        'mobs': mobs,
    }

@movement_bp.route('/game/room/look', methods=['GET'])
def look_room():
    """Returns the player's current room, exits, visible floor items, and living mobs."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    room_info = describe_current_room()
    if not room_info:
        return jsonify({'status': 'error', 'message': 'Current room not found'}), 404

    return jsonify({'status': 'success', 'room': room_info})


REQUIRED_ARTIFACTS = 7


@movement_bp.route('/game/room/move', methods=['POST'])
def move_room():
    """Moves the player using the in-memory room catalog and checks the Candy Stand win/loss endgame rule."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    data = request.get_json() or {}
    raw_direction = data.get('direction', '').lower().strip()
    direction = DIRECTION_ALIASES.get(raw_direction, raw_direction)

    ROOMS = get_rooms()
    current_room = ROOMS.get(session['current_room_id'])
    if not current_room:
        return jsonify({'status': 'error', 'message': 'Current room not found'}), 404

    next_room_id = current_room['exits'].get(direction)
    if next_room_id is None:
        return jsonify({'status': 'error', 'message': f"You cannot go '{raw_direction}' from here."}), 400

    session['current_room_id'] = next_room_id
    room_info = describe_current_room()

    # Check Candy Stand endgame condition (all 7 original artifacts required to win)
    if room_info and 'candy stand' in room_info['name'].lower():
        inventory = session.get('inventory') or {}
        artifact_count = sum(1 for item in inventory.values() if item.get('is_artifact'))

        if artifact_count >= REQUIRED_ARTIFACTS:
            session.modified = True
            return jsonify({
                'status': 'success',
                'game_over': 'victory',
                'artifact_count': artifact_count,
                'message': (
                    f"You traveled {direction} and arrived at the Candy Stand with all {REQUIRED_ARTIFACTS} artifacts! "
                    "Your nemesis has no chance against your full mall haul—congratulations, you escaped the mall and won!"
                ),
                'new_room': room_info
            })

        # Entered Candy Stand without all 7 artifacts -> defeat & respawn at Pretzel Stand
        pretzel_id = next(
            (rid for rid, r in ROOMS.items() if r['name'].lower() == 'pretzel stand'),
            session['current_room_id']
        )
        session['current_room_id'] = pretzel_id
        session['hp'] = session.get('max_hp', 50)
        session['mp'] = session.get('max_mp', 50)
        session.modified = True
        respawn_info = describe_current_room()
        return jsonify({
            'status': 'success',
            'game_over': 'defeat',
            'artifact_count': artifact_count,
            'message': (
                f"You marched into the Candy Stand with only {artifact_count}/{REQUIRED_ARTIFACTS} artifacts! "
                "Your nemesis easily overwhelmed you. You respawned at the Pretzel Stand—gather all 7 artifacts before returning!"
            ),
            'new_room': respawn_info
        })

    return jsonify({
        'status': 'success',
        'message': f"You traveled {direction} and arrived at the {room_info['name']}.",
        'new_room': room_info
    })