from flask import Blueprint, request, jsonify, session
from controllers.combat_controller import spells_known
from controllers.player_controller import xp_to_next_level, player_attack, player_defense

stats_bp = Blueprint('stats', __name__)

# Stats a player can raise with stat points
SPENDABLE_STATS = {'strength', 'endurance', 'intelligence', 'constitution', 'luck'}

# Short acronyms players can type (case-insensitive)
STAT_ALIASES = {
    'str': 'strength',
    'end': 'endurance',
    'int': 'intelligence',
    'con': 'constitution',
    'luk': 'luck',
    'luck': 'luck',
}


@stats_bp.route('/game/stats/spend', methods=['POST'])
def spend_stat_point():
    """Moves stat points into a chosen stat (full name or acronym) and recalculates max HP and MP."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    data = request.get_json() or {}
    raw_stat = (data.get('stat') or '').lower().strip()
    stat = STAT_ALIASES.get(raw_stat, raw_stat)
    try:
        amount = int(data.get('amount', 1))
    except (TypeError, ValueError):
        return jsonify({'status': 'error', 'message': 'Amount must be a whole number.'}), 400

    if stat not in SPENDABLE_STATS:
        return jsonify({'status': 'error', 'message': 'You cannot raise that stat.'}), 400
    if amount < 1 or amount > session.get('stat_points', 0):
        return jsonify({'status': 'error', 'message': 'Not enough stat points.'}), 400

    session[stat] = session.get(stat, 5) + amount
    session['stat_points'] -= amount

    # Same formulas as the Player model
    session['max_hp'] = session['constitution'] * 10
    session['max_mp'] = session['intelligence'] * 10
    session.modified = True

    return jsonify({
        'status': 'success',
        'message': f"Raised {stat} to {session[stat]}! ({session['stat_points']} points left)",
        'stat': stat,
        'value': session[stat],
        'stat_points': session['stat_points'],
    })


@stats_bp.route('/game/stats', methods=['GET'])
def view_stats():
    """Returns the player's current stats, combat totals, XP progress, and known spells."""
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401

    level = session.get('level', 1)
    known_map = spells_known(level)
    spells_list = [
        {
            'name': info['name'],
            'effect': info['effect'],
            'mp_cost': info['mp_cost'],
            'power': info['power'],
            'level_required': info['level_required']
        }
        for info in known_map.values()
    ]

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
        'luck': session.get('luck', 5),
        'spells': spells_list,
    })