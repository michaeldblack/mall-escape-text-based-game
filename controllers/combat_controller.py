import random
from flask import session
from models import db, Spell, Mob, Item, Room
from controllers.player_controller import (
    award_experience,
    player_defense,
)
from controllers.session_controller import item_to_dict

# In-memory spell catalog loaded from the Spell table once at startup
SPELLS = {}

# Mobs below 25% HP try to heal themselves if they have a heal spell and enough MP
MOB_HEAL_THRESHOLD = 0.25


def load_spell_catalog():
    """Loads all spells from the Spell table into SPELLS keyed by lowercase spell name."""
    SPELLS.clear()
    for spell in Spell.query.all():
        SPELLS[spell.name.lower()] = {
            'name': spell.name,
            'mp_cost': spell.mp_cost,
            'effect': spell.spell_type,
            'power': spell.base_power,
            'level_required': spell.level_required
        }


def spells_known(level=None):
    """Returns starter spells (level_required <= 2) plus any spells learned from spellbooks in the session."""
    learned = {s.lower() for s in session.get('known_spells', [])}
    return {
        name: s for name, s in SPELLS.items()
        if s['level_required'] <= 2 or name in learned
    }


def calculate_damage(attack, defense, attacker_luck, defender_luck=0):
    """Shared damage formula for players and mobs: stats, luck roll, at least 1."""
    total = attack + random.randint(-2, 2)
    # Luck gives a small chance for a critical strike (+50% attack)
    if random.randint(1, 100) <= max(0, attacker_luck - defender_luck) * 2:
        total = int(total * 1.5)
    return max(1, total - defense)


def mob_action(mob_data, target_defense):
    """Chooses a spell or basic attack for a mob and returns (damage, message)."""
    available = [s for s in SPELLS.values() if s['mp_cost'] <= mob_data['mp']]
    # 1. Heal when below 25% HP if we know a heal spell we can afford
    if mob_data['hp'] < mob_data['max_hp'] * MOB_HEAL_THRESHOLD:
        heals = [s for s in available if s['effect'] == 'heal']
        if heals:
            spell = max(heals, key=lambda s: s['power'])
            mob_data['mp'] -= spell['mp_cost']
            healed = min(mob_data['max_hp'] - mob_data['hp'], spell['power'])
            mob_data['hp'] += healed
            return 0, f"The {mob_data['name']} casts {spell['name']} and heals {healed} HP!"
    # 2. Otherwise cast the strongest damage spell we can afford
    damages = [s for s in available if s['effect'] == 'damage']
    if damages:
        spell = max(damages, key=lambda s: s['power'])
        mob_data['mp'] -= spell['mp_cost']
        dmg = calculate_damage(mob_data['strength'] + spell['power'], target_defense, 0)
        return dmg, f"The {mob_data['name']} casts {spell['name']} for {dmg} damage!"
    # 3. Otherwise fall back to a basic attack
    dmg = calculate_damage(mob_data['strength'], target_defense, 0)
    return dmg, f"The {mob_data['name']} strikes you for {dmg} damage!"


def find_target_mob(mob_id):
    """Looks up a living mob in the current room, returning (mob_data, db_mob) or (None, None)."""
    room_id = session['current_room_id']
    if session.get('is_single_player'):
        mob_data = session['mobs'].get(str(room_id), {}).get(str(mob_id))
        if not mob_data or mob_data['hp'] <= 0:
            return None, None
        return mob_data, None
    mob = Mob.query.filter_by(id=int(mob_id), player_id=None, is_alive=True).first()
    if not mob or mob.room_id != room_id:
        return None, None
    mob_data = {
        'name': mob.name, 'hp': mob.hp, 'mp': mob.mp,
        'max_hp': mob.max_hp, 'strength': mob.strength,
        'experience_reward': mob.experience_reward
    }
    return mob_data, mob


def finish_round(mob_id, mob_data, db_mob, log):
    """Handles mob defeat (XP + corpse/loot) or mob counterattack (including player death/respawn)."""
    room_id = session['current_room_id']
    room_key = str(room_id)
    is_solo = session.get('is_single_player')

    # Did the mob die?
    if mob_data['hp'] <= 0:
        levels_gained = award_experience(mob_data['experience_reward'])
        log.append(f"You defeated the {mob_data['name']}! (+{mob_data['experience_reward']} XP)")
        if levels_gained:
            log.append(f"Level up! You are now level {session['level']} (+{levels_gained * 3} stat points).")

        # Leave a corpse in the room even if the mob carried no loot
        corpses = session.setdefault('corpses', {}).setdefault(room_key, {})
        corpse_loot = {}

        if is_solo:
            session['defeated_mobs'].append(int(mob_id))
            loot = mob_data.get('loot', {})
            corpse_loot.update(loot)
            session['lootable'].update(loot)
            del session['mobs'][room_key][str(mob_id)]
        else:
            db_mob.hp = 0
            db_mob.is_alive = False
            for item in Item.query.filter_by(mob_id=db_mob.id).all():
                item.mob_id = None
                item.room_id = room_id
                item_dict = item_to_dict(item, is_equipped=False)
                corpse_loot[str(item.id)] = item_dict
                session['lootable'][str(item.id)] = item_dict
            db.session.commit()

        corpses[str(mob_id)] = {
            'name': f"corpse of {mob_data['name']}",
            'mob_name': mob_data['name'],
            'items': corpse_loot,
        }
        session.modified = True
        return {
            'status': 'victory',
            'combat_log': log,
            'lootable': list(session['lootable'].values())
        }, 200

    # Otherwise the mob takes its turn
    mob_dmg, mob_msg = mob_action(mob_data, player_defense())
    session['hp'] = max(0, session['hp'] - mob_dmg)
    log.append(mob_msg)
    if not is_solo:
        db_mob.hp = mob_data['hp']
        db_mob.mp = mob_data['mp']
        db.session.commit()

    # Turn-ending defeat condition: player reaches 0 HP -> respawn at Pretzel Stand
    if session['hp'] <= 0:
        respawn_room = Room.query.filter_by(name='Pretzel Stand').first()
        if respawn_room:
            session['current_room_id'] = respawn_room.id
        session['hp'] = session.get('max_hp', 50)
        session['mp'] = session.get('max_mp', 50)
        log.append("You were defeated and respawned at the Pretzel Stand with full HP and MP!")
        session.modified = True
        from routes.movement import describe_current_room
        return {
            'status': 'defeat',
            'combat_log': log,
            'player_health': session['hp'],
            'player_max_health': session['max_hp'],
            'player_mp': session['mp'],
            'new_room': describe_current_room(),
        }, 200

    session.modified = True
    return {
        'status': 'ongoing',
        'combat_log': log,
        'player_health': session['hp'],
        'player_max_health': session['max_hp'],
        'player_mp': session['mp'],
        'mob_hp': mob_data['hp'],
        'mob_max_hp': mob_data['max_hp']
    }, 200