import time
from flask import session
from models import db, Player, Item, Mob

# Stats copied between the Player row and the session, in both directions
PLAYER_STAT_KEYS = [
    'current_room_id', 'level', 'experience', 'stat_points', 'luck',
    'strength', 'endurance', 'intelligence', 'constitution'
]


def item_to_dict(item, is_equipped=None):
    """Turns an Item row into the dictionary we keep in the session."""
    return {
        'name': item.template.name,
        'item_type': item.template.item_type,
        'slot_type': item.template.slot_type,
        'is_artifact': item.template.is_artifact,
        'is_equipped': item.is_equipped if is_equipped is None else is_equipped,
        'attack_bonus': item.template.attack_bonus,
        'defense_bonus': item.template.defense_bonus,
        'heal_amount': item.template.heal_amount or 0,
        'spell_name': item.template.spell_name
    }


def reset_change_lists():
    """Clears the pending changes and stamps the save time."""
    session['last_saved'] = time.time()
    session['consumed_items'] = []
    session['defeated_mobs'] = []
    session.modified = True


def load_player_into_session(player):
    """Reads the player's data from the database once and stores it in the session."""
    session['player_id'] = player.id
    session['is_single_player'] = player.is_single_player
    for key in PLAYER_STAT_KEYS:
        session[key] = getattr(player, key)
    session['known_spells'] = list(player.known_spells or [])
    session['max_hp'] = player.max_hp
    session['max_mp'] = player.max_mp
    # HP and MP aren't stored, so every login starts at full health and magic
    session['hp'] = session['max_hp']
    session['mp'] = session['max_mp']

    # Inventory as a dictionary keyed by item id for quick lookup
    items = Item.query.filter_by(player_id=player.id).all()
    session['inventory'] = {str(item.id): item_to_dict(item) for item in items}
    session['floor_items'] = {}
    session['mobs'] = {}

    if player.is_single_player:
        # Private world: floor items grouped by room
        floor = Item.query.filter_by(world_player_id=player.id, player_id=None, mob_id=None).all()
        for item in floor:
            session['floor_items'].setdefault(str(item.room_id), {})[str(item.id)] = item_to_dict(item, is_equipped=False)
        # Private world: living mobs grouped by room, each carrying its loot
        mobs = Mob.query.filter_by(player_id=player.id, is_alive=True).all()
        for mob in mobs:
            loot = Item.query.filter_by(mob_id=mob.id).all()
            session['mobs'].setdefault(str(mob.room_id), {})[str(mob.id)] = {
                'name': mob.name,
                'hp': mob.hp,
                'mp': mob.mp,
                'max_hp': mob.max_hp,
                'strength': mob.strength,
                'experience_reward': mob.experience_reward,
                'loot': {str(i.id): item_to_dict(i, is_equipped=False) for i in loot}
            }

    session['lootable'] = {}
    reset_change_lists()


def save_session_to_db():
    """Writes the player's session data back to the database in one transaction."""
    player = Player.query.get(session.get('player_id'))
    if not player:
        return False
    try:
        # 1. Player stats, location, and learned spells
        for key in PLAYER_STAT_KEYS:
            if key in session:
                setattr(player, key, session[key])
        if 'known_spells' in session:
            player.known_spells = list(session['known_spells'])
        # 2. Inventory: every item in the session belongs to this player
        for item_id, item_data in session.get('inventory', {}).items():
            item = Item.query.get(int(item_id))
            if item:
                item.player_id = player.id
                item.room_id = None
                item.mob_id = None
                item.is_equipped = item_data['is_equipped']
        # 3. Delete potions and spellbooks used since the last save
        for item_id in session.get('consumed_items', []):
            item = Item.query.get(int(item_id))
            if item:
                db.session.delete(item)
        # 4. Solo mode only: save mob health and mark defeated mobs as dead
        if session.get('is_single_player'):
            for room_mobs in session.get('mobs', {}).values():
                for mob_id, mob_data in room_mobs.items():
                    mob = Mob.query.get(int(mob_id))
                    if mob:
                        mob.hp = mob_data['hp']
                        mob.mp = mob_data.get('mp', mob.mp)
            for mob_id in session.get('defeated_mobs', []):
                mob = Mob.query.get(int(mob_id))
                if mob:
                    mob.hp = 0
                    mob.is_alive = False
        db.session.commit()
        reset_change_lists()
        return True
    except Exception:
        db.session.rollback()
        return False