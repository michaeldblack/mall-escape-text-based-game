from flask import session


def xp_to_next_level(level):
    """Experience needed to climb from `level` to `level + 1`."""
    return int(100 * (level ** 1.5))


def award_experience(amount):
    """Adds XP to the session and handles one or more level-ups."""
    session['experience'] += amount
    levels_gained = 0
    while session['experience'] >= xp_to_next_level(session['level']):
        session['experience'] -= xp_to_next_level(session['level'])
        session['level'] += 1
        session['stat_points'] += 3
        levels_gained += 1
    session.modified = True
    return levels_gained


def player_attack():
    """Base strength plus attack bonuses from equipped items."""
    bonus = sum(item['attack_bonus'] for item in session['inventory'].values() if item['is_equipped'])
    return session['strength'] + bonus


def player_defense():
    """Base endurance plus defense bonuses from equipped items."""
    bonus = sum(item['defense_bonus'] for item in session['inventory'].values() if item['is_equipped'])
    return session['endurance'] + bonus


def format_inventory(inventory):
    """Returns separate equipped and carried item lists along with total gear bonuses."""
    equipped = []
    carried = []
    attack_bonus = 0
    defense_bonus = 0

    for item_id, item in inventory.items():
        entry = {
            'id': item_id,
            'name': item['name'],
            'item_type': item['item_type'],
            'slot_type': item['slot_type'],
            'is_artifact': item['is_artifact'],
            'attack_bonus': item['attack_bonus'],
            'defense_bonus': item['defense_bonus'],
        }
        if item['is_equipped']:
            equipped.append(entry)
            attack_bonus += item['attack_bonus']
            defense_bonus += item['defense_bonus']
        else:
            carried.append(entry)

    return {
        'equipped': equipped,
        'carried': carried,
        'attack_bonus': attack_bonus,
        'defense_bonus': defense_bonus,
    }


def apply_healing_potion(item):
    """Restores HP from the potion's template heal_amount and returns the amount healed."""
    heal_amount = item.get('heal_amount') or 0
    session['hp'] = min(session['max_hp'], session['hp'] + heal_amount)
    return heal_amount