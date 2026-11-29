from datetime import timedelta
from flask_session import Session

from flask import Flask, jsonify, request, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Player, Room, Exit, Item, Mob, Spell
import os, time, random, redis

app = Flask(__name__)

import redis

# Configuration
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'super-secret-capstone-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'postgresql://user:pass@host/db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Server-side sessions: Redis on AWS, SQLAlchemy locally
REDIS_URL = os.environ.get('REDIS_URL')
if REDIS_URL:
    import redis
    app.config['SESSION_TYPE'] = 'redis'
    app.config['SESSION_REDIS'] = redis.from_url(REDIS_URL)
else:
    app.config['SESSION_TYPE'] = 'sqlalchemy'
    app.config['SESSION_SQLALCHEMY'] = db
app.config['SESSION_PERMANENT'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=2)

# Initialize database with app
db.init_app(app)

Session(app)

# Autosave logic: If the player has been idle for more than AUTOSAVE_SECONDS, save their session to the database.
AUTOSAVE_SECONDS = 30 * 60
@app.before_request
def autosave_if_due():
    if 'player_id' in session:
        if time.time() - session.get('last_saved', 0) >= AUTOSAVE_SECONDS:
            save_session_to_db()

# Spell catalog: name -> cost and effect. Shared by players and mobs.
SPELLS = {}  # name -> {'mp_cost', 'effect', 'power', 'level_required'}
def load_spell_catalog():
    """Loads every spell from the database into memory once at startup."""
    for spell in Spell.query.all():
        SPELLS[spell.name.lower()] = {
            'mp_cost': spell.mp_cost,
            'effect': spell.spell_type,
            'power': spell.base_power,
            'level_required': spell.level_required or 1
        }

# Helper functions for game logic
def spells_known(level):
    """Every spell the player's level unlocks."""
    return [name for name, s in SPELLS.items() if s['level_required'] <= level]

# Load the world catalog into memory on startup
ROOMS = {}  # room_id -> {'name', 'description', 'exits': {direction: room_id}}
def load_world_catalog():
    load_spell_catalog()
    for room in Room.query.all():
        ROOMS[room.id] = {'name': room.name, 'description': room.description, 'exits': {}}
    for ex in Exit.query.all():
        ROOMS[ex.room_id]['exits'][ex.direction.lower()] = ex.destination_room_id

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
        'heal_amount': item.template.heal_amount or 0
    }

# Stats copied between the Player row and the session, in both directions
PLAYER_STAT_KEYS = ['current_room_id', 'level', 'experience', 'stat_points', 'luck',
                    'strength', 'endurance', 'intelligence', 'constitution']
def load_player_into_session(player):
    """Reads the player's data from the database once and stores it in the session."""
    session['player_id'] = player.id
    session['is_single_player'] = player.is_single_player
    for key in PLAYER_STAT_KEYS:
        session[key] = getattr(player, key)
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
    # Shared world: floor items and mobs stay in the database

    session['lootable'] = {}
    reset_change_lists()

def reset_change_lists():
    """Clears the pending changes and stamps the save time."""
    session['last_saved'] = time.time()
    session['consumed_items'] = []
    session['defeated_mobs'] = []
    session.modified = True

def save_session_to_db():
    """Writes the player's session data back to the database in one transaction."""
    player = Player.query.get(session.get('player_id'))
    if not player:
        return False
    try:
        # 1. Player stats and location
        for key in PLAYER_STAT_KEYS:
            if key in session:
                setattr(player, key, session[key])
        # 2. Inventory: every item in the session belongs to this player
        for item_id, item_data in session.get('inventory', {}).items():
            item = Item.query.get(int(item_id))
            if item:
                item.player_id = player.id
                item.room_id = None
                item.mob_id = None
                item.is_equipped = item_data['is_equipped']
        # 3. Delete potions used since the last save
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

def xp_to_next_level(level):
    """XP needed to go from this level to the next. It grows each level."""
    return int(100 * (level ** 1.5))


def award_experience(amount):
    """Adds XP to the session and levels up as many times as the XP allows."""
    session['experience'] += amount
    leveled_up = 0
    while session['experience'] >= xp_to_next_level(session['level']):
        session['experience'] -= xp_to_next_level(session['level'])
        session['level'] += 1
        session['stat_points'] += 3
        leveled_up += 1
    session.modified = True
    return leveled_up

def calculate_damage(attack, defense, attacker_luck=0, defender_luck=0):
    """Shared damage formula: luck rolls add a random swing to attack and defense."""
    attack_roll = attack + random.randint(0, attacker_luck)
    defense_roll = defense + random.randint(0, defender_luck // 2)
    damage = attack_roll - defense_roll
    # Critical hit: higher luck means a better chance to deal double damage
    if random.randint(1, 100) <= attacker_luck:
        damage *= 2
    return max(1, damage)

def player_attack():
    """Strength plus the attack bonus of every equipped item."""
    bonus = sum(i['attack_bonus'] or 0 for i in session['inventory'].values() if i['is_equipped'])
    return session['strength'] + bonus


def player_defense():
    """Endurance plus the defense bonus of every equipped item."""
    bonus = sum(i['defense_bonus'] or 0 for i in session['inventory'].values() if i['is_equipped'])
    return session['endurance'] + bonus

@app.route('/game/combat/cast', methods=['POST'])
def cast_spell():
    """Player casts a spell if they know it and have enough MP."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401
    data = request.get_json()
    spell_name = (data.get('spell') or '').lower()
    spell = SPELLS.get(spell_name)
    if not spell or spell_name not in spells_known(session['level']):
        return jsonify({'status': 'error', 'message': "You don't know that spell"}), 400
    if session['mp'] < spell['mp_cost']:
        return jsonify({'status': 'error', 'message': 'Not enough MP'}), 400
    if spell['effect'] == 'heal':
        session['mp'] -= spell['mp_cost']
        healed = min(spell['power'], session['max_hp'] - session['hp'])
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
    damage = calculate_damage(spell['power'], mob.get('defense', 0), session['luck'], mob.get('luck', 0))
    mob['hp'] = max(0, mob['hp'] - damage)
    return finish_round(mob_id, mob, db_mob, [f"You cast {spell_name} on the {mob['name']} for {damage} damage!"])

# Stats a player can raise with stat points
SPENDABLE_STATS = {'strength', 'endurance', 'intelligence', 'constitution', 'luck'}


@app.route('/game/stats/spend', methods=['POST'])
def spend_stat_point():
    """Moves stat points into a chosen stat and recalculates max HP and MP."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    data = request.get_json()
    stat = (data.get('stat') or '').lower()
    amount = int(data.get('amount', 1))

    if stat not in SPENDABLE_STATS:
        return jsonify({'status': 'error', 'message': 'You cannot raise that stat'}), 400
    if amount < 1 or amount > session['stat_points']:
        return jsonify({'status': 'error', 'message': 'Not enough stat points'}), 400

    session[stat] = session.get(stat, 5) + amount
    session['stat_points'] -= amount

    # Same formulas as the Player model
    session['max_hp'] = session['constitution'] * 10
    session['max_mp'] = session['intelligence'] * 10
    session.modified = True

    return jsonify({'status': 'success', 'stat': stat, 'value': session[stat],
                    'stat_points': session['stat_points']})

def find_target_mob(mob_id):
    """Returns (mob_dict, db_mob) for this mode, or (None, None) if the target isn't here."""
    room_key = str(session['current_room_id'])
    if session['is_single_player']:
        mob = session['mobs'].get(room_key, {}).get(mob_id)
        return (mob, None) if mob else (None, None)

    db_mob = Mob.query.get(int(mob_id))
    if not db_mob or not db_mob.is_alive or db_mob.room_id != session['current_room_id']:
        return None, None
    mob = {'name': db_mob.name, 'hp': db_mob.hp, 'mp': db_mob.mp, 'max_hp': db_mob.max_hp,
        'strength': db_mob.strength, 'experience_reward': db_mob.experience_reward}
    return mob, db_mob

MOB_HEAL_THRESHOLD = 0.25  # mob heals below 25% of max HP

def mob_action(mob):
    """Mob heals if badly hurt, else casts its best affordable damage spell, else attacks.
    Returns (damage, message)."""
    mp = mob.get('mp', 0)

    # 1. Heal if HP is low and an affordable heal spell exists
    if mob['hp'] < mob['max_hp'] * MOB_HEAL_THRESHOLD:
        heals = [(name, s) for name, s in SPELLS.items()
                 if s['effect'] == 'heal' and s['mp_cost'] <= mp]
        if heals:
            name, spell = max(heals, key=lambda pair: pair[1]['power'])
            mob['mp'] = mp - spell['mp_cost']
            healed = min(spell['power'], mob['max_hp'] - mob['hp'])
            mob['hp'] += healed
            return 0, f"The {mob['name']} casts {name} and recovers {healed} HP!"

    # 2. Cast the strongest affordable damage spell
    attacks = [(name, s) for name, s in SPELLS.items()
               if s['effect'] == 'damage' and s['mp_cost'] <= mp]
    if attacks:
        name, spell = max(attacks, key=lambda pair: pair[1]['power'])
        mob['mp'] = mp - spell['mp_cost']
        damage = calculate_damage(spell['power'], player_defense(), mob.get('luck', 0), session['luck'])
        return damage, f"The {mob['name']} casts {name} for {damage} damage!"

    # 3. Otherwise, a basic attack
    damage = calculate_damage(mob['strength'], player_defense(), mob.get('luck', 0), session['luck'])
    return damage, f"The {mob['name']} counterattacks for {damage} damage!"

def finish_round(mob_id, mob, db_mob, combat_log):
    """Handles victory, or the mob's counterattack, after the player hits."""
    room_key = str(session['current_room_id'])

    if mob['hp'] <= 0:
        if session['is_single_player']:
            dead_mob = session['mobs'][room_key].pop(mob_id)
            session['defeated_mobs'].append(mob_id)
            session['lootable'][mob_id] = dead_mob.get('loot', {})
        else:
            db_mob.hp = 0
            db_mob.is_alive = False
            db_mob.respawn_at = time.time() + 180
            db.session.commit()

        combat_log.append(f"✨ You defeated the {mob['name']}!")
        xp = mob.get('experience_reward') or 0
        levels = award_experience(xp)
        combat_log.append(f"You gained {xp} XP.")
        if levels:
            combat_log.append(f"⬆️ You reached level {session['level']}! You have {session['stat_points']} stat points to spend.")
        session.modified = True
        return jsonify({'status': 'victory', 'mob_instance_id': int(mob_id),
                        'combat_log': combat_log, 'player_health': session['hp']})

    damage_to_player, message = mob_action(mob)
    session['hp'] = max(0, session['hp'] - damage_to_player)
    combat_log.append(message)

    if not session['is_single_player']:
        db_mob.hp = mob['hp']
        db_mob.mp = mob['mp']
        db.session.commit()
    session.modified = True

    if session['hp'] <= 0:
        combat_log.append("💀 You have been knocked unconscious!")
        return jsonify({'status': 'defeat', 'combat_log': combat_log, 'player_health': 0})

    return jsonify({'status': 'ongoing', 'mob_hp': mob['hp'], 'mob_max_hp': mob['max_hp'],
                    'player_health': session['hp'], 'player_max_health': session['max_hp'],
                    'player_mp': session['mp'], 'combat_log': combat_log})

@app.route('/game/combat/attack', methods=['POST'])
def attack_mob():
    """One combat round with a weapon attack."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401
    mob_id = str(request.get_json().get('mob_instance_id'))
    mob, db_mob = find_target_mob(mob_id)
    if not mob:
        return jsonify({'status': 'error', 'message': 'Target is not here or already defeated'}), 400
    damage = calculate_damage(player_attack(), mob.get('defense', 0),
                              session['luck'], mob.get('luck', 0))
    mob['hp'] = max(0, mob['hp'] - damage)
    return finish_round(mob_id, mob, db_mob, [f"You attack the {mob['name']} for {damage} damage!"])

@app.route('/game/save', methods=['POST'])
def save_game():
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401
    if save_session_to_db():
        return jsonify({'status': 'success', 'message': 'Your game has been saved.'})
    return jsonify({'status': 'error', 'message': 'Save failed.'}), 500

@app.route('/game/item/pickup', methods=['POST'])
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
    item = Item.query.get(int(item_id))
    session['inventory'][item_id] = item_to_dict(item, is_equipped=False)
    session.modified = True
    return jsonify({'status': 'success', 'message': f"You picked up the {item.template.name}!"})

@app.route('/game/item/equip', methods=['POST'])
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


@app.route('/game/item/unequip', methods=['POST'])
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

def format_inventory(inventory):
    """Splits the session inventory into general items (with (E) if equipped) and artifacts."""
    items = []
    artifacts = []

    for item in inventory.values():
        label = f"{item['name']} (E)" if item.get('is_equipped') else item['name']
        if item.get('is_artifact'):
            artifacts.append(label)
        else:
            items.append(label)

    return {'items': items, 'artifacts': artifacts, 'artifact_count': len(artifacts)}


@app.route('/game/inventory', methods=['GET'])
def view_inventory():
    """Returns the player's formatted inventory and artifact count from the session."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    formatted = format_inventory(session.get('inventory', {}))
    return jsonify({
        'status': 'success',
        'items': formatted['items'],
        'artifacts': formatted['artifacts'],
        'artifact_count': formatted['artifact_count']
    })

@app.route('/game/stats', methods=['GET'])
def view_stats():
    """Returns the player's current stats, combat totals, and XP progress from the session."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    level = session.get('level', 1)
    return jsonify({
        'status': 'success',
        'level': level,
        'experience': session.get('experience', 0),
        'xp_to_next_level': xp_to_next_level(level),
        'stat_points': session.get('stat_points', 0),
        'hp': session.get('hp', 0),
        'max_hp': session.get('max_hp', 0),
        'mp': session.get('mp', 0),
        'max_mp': session.get('max_mp', 0),
        'attack': player_attack(),
        'defense': player_defense(),
        'strength': session.get('strength', 5),
        'endurance': session.get('endurance', 5),
        'intelligence': session.get('intelligence', 5),
        'constitution': session.get('constitution', 5),
        'luck': session.get('luck', 5)
    })

def apply_healing_potion(item):
    """Restores HP from the potion's template heal_amount and returns the amount healed."""
    heal_amount = item.get('heal_amount') or 0
    session['hp'] = min(session['max_hp'], session['hp'] + heal_amount)
    return heal_amount


@app.route('/game/item/use', methods=['POST'])
def use_consumable():
    """Drinks a potion using only the session; the item is deleted from the database at the next save."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    item_id = str(request.get_json().get('item_instance_id'))
    item = session['inventory'].get(item_id)

    if not item:
        return jsonify({'status': 'error', 'message': 'Item is not in your inventory'}), 400
    if item['item_type'] != 'potion':
        return jsonify({'status': 'error', 'message': f"You cannot drink or consume a {item['name']}."}), 400

    healed = apply_healing_potion(item)

    session['inventory'].pop(item_id)
    session.setdefault('consumed_items', []).append(item_id)
    session.modified = True

    return jsonify({
        'status': 'success',
        'message': f"You consumed the {item['name']} and restored {healed} HP! Current HP: {session['hp']}/{session['max_hp']}"
    })

@app.route('/game/combat/loot', methods=['POST'])
def loot_mob():
    """Moves a defeated mob's items into the player's inventory. Solo uses the session; shared uses the database."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401
    mob_id = str(request.get_json().get('mob_instance_id'))
    if session['is_single_player']:
        loot = session.get('lootable', {}).pop(mob_id, None)
        if loot is None:
            return jsonify({'status': 'error', 'message': 'Nothing to loot here'}), 400
        session['inventory'].update(loot)
        session.modified = True
        names = [i['name'] for i in loot.values()]
    else:
        mob = Mob.query.get(int(mob_id))
        if not mob or mob.is_alive:
            return jsonify({'status': 'error', 'message': 'Cannot loot a living mob!'}), 400
        names = []
        for item in Item.query.filter_by(mob_id=mob.id).all():
            item.mob_id = None
            item.player_id = session['player_id']
            item.is_equipped = False
            names.append(item.template.name)
            session['inventory'][str(item.id)] = item_to_dict(item, is_equipped=False)
        db.session.commit()
        session.modified = True
    return jsonify({'status': 'success',
                    'message': f"You obtained: {', '.join(names) if names else 'nothing of value'}.",
                    'looted_items': names})

@app.route('/game/room/move', methods=['POST'])
def move_room():
    """Moves the player using the in-memory room catalog and the session, with no database calls."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    data = request.get_json()
    direction = data.get('direction', '').lower().strip()

    current_room = ROOMS.get(session['current_room_id'])
    if not current_room:
        return jsonify({'status': 'error', 'message': 'Current room not found'}), 404

    next_room_id = current_room['exits'].get(direction)
    if next_room_id is None:
        return jsonify({'status': 'error', 'message': f"You cannot go '{direction}' from here."}), 400

    session['current_room_id'] = next_room_id
    new_room = ROOMS[next_room_id]

    return jsonify({
        'status': 'success',
        'message': f"You traveled {direction} and arrived at the {new_room['name']}.",
        'new_room': {
            'name': new_room['name'],
            'description': new_room['description'],
            'exits': list(new_room['exits'].keys())
        }
    })

@app.route('/game/register', methods=['POST'])
def register():
    """Registers a new user, creates their player character, and handles game mode selection."""
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    is_single_player = data.get('is_single_player', False) # True for solo, False for multiplayer

    if not username or not password:
        return jsonify({'status': 'error', 'message': 'Username and password are required.'}), 400

    # Check if username already exists
    existing_user = User.query.filter_by(username=username).first()
    if existing_user:
        return jsonify({'status': 'error', 'message': 'Username is already taken.'}), 409

    # 1. Create secure user account with hashed password
    hashed_pw = generate_password_hash(password)
    new_user = User(username=username, password_hash=hashed_pw)
    db.session.add(new_user)
    db.session.commit()

    # 2. Find starting room (e.g., Pretzel Stand)
    starting_room = Room.query.filter_by(name="Pretzel Stand").first()
    starting_room_id = starting_room.id if starting_room else None

    # 3. Create player character linked to the user
    new_player = Player(
        user_id=new_user.id,
        is_single_player=is_single_player,
        current_room_id=starting_room_id
    )
    db.session.add(new_player)
    db.session.commit()

    # 4. If single-player mode was chosen, initialize their private instanced world!
    if is_single_player:
        # Import the spawner function we defined in seed.py
        from seed import initialize_single_player_world
        room_map = {room.name: room for room in Room.query.all()}
        initialize_single_player_world(new_player, room_map)

    # Automatically log them into the session
    session['user_id'] = new_user.id
    load_player_into_session(new_player)

    return jsonify({
        'status': 'success',
        'message': f'Account created successfully! Welcome, {username}.',
        'player_id': new_player.id,
        'is_single_player': new_player.is_single_player
    }), 201


@app.route('/game/login', methods=['POST'])
def login():
    """Authenticates an existing user and loads their session."""
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    user = User.query.filter_by(username=username).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({'status': 'error', 'message': 'Invalid username or password.'}), 401

    # Fetch their primary player character
    player = Player.query.filter_by(user_id=user.id).first()
    if not player:
        return jsonify({'status': 'error', 'message': 'No player character found for this account.'}), 404

    # Store IDs in Flask session
    session['user_id'] = user.id
    load_player_into_session(player)

    return jsonify({
        'status': 'success',
        'message': f'Welcome back, {user.username}!',
        'player_id': player.id,
        'is_single_player': player.is_single_player
    }), 200

# Logout route to clear session and save player state
@app.route('/game/logout', methods=['POST'])
def logout():
    if 'player_id' in session:
        save_session_to_db()
    session.clear()
    return jsonify({'status': 'success', 'message': 'Logged out successfully.'}), 200

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        load_world_catalog()
    app.run(debug=True)