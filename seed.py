import json
import os
from flask import Flask
from werkzeug.security import generate_password_hash
from models import db, Spell, User, Player, Room, Exit, ItemTemplate, Item, MobTemplate, Mob

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'postgresql://user:pass@host/db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)


def seed_global_spells():
    """Populates global spells like Heal and Fireball."""
    spells_data = [
        {"name": "Heal", "spell_type": "heal", "mp_cost": 15, "base_power": 20},
        {"name": "Fireball", "spell_type": "damage", "mp_cost": 20, "base_power": 30}
    ]
    
    for s_data in spells_data:
        existing = Spell.query.filter_by(name=s_data["name"]).first()
        if not existing:
            spell = Spell(**s_data)
            db.session.add(spell)
    db.session.commit()
    print("✨ Global spells seeded successfully!")


def load_game_world_data(json_path="data/old_game_data.json"):
    """Loads master rooms, exits, and base item templates from old_game_data.json."""
    if not os.path.exists(json_path):
        print(f"❌ Error: '{json_path}' not found in {os.getcwd()}.")
        return {}, {}

    with open(json_path, 'r') as f:
        data = json.load(f)

    room_map = {}
    template_map = {}

    # 1. Create Master Rooms
    for room_name, room_info in data["rooms"].items():
        room = Room(
            name=room_name,
            description=room_info["description"]
        )
        db.session.add(room)
        db.session.flush()
        room_map[room_name] = room

    db.session.commit()

    # 2. Create Master Exits
    for room_name, room_info in data["rooms"].items():
        current_room = room_map[room_name]
        for direction, target_name in room_info["exits"].items():
            if target_name in room_map:
                exit_record = Exit(
                    room_id=current_room.id,
                    direction=direction,
                    destination_room_id=room_map[target_name].id
                )
                db.session.add(exit_record)

        # 3. Create Item Templates & Global Physical Floor Instances
    for item_name, item_data in data["items"].items():
        template = ItemTemplate.query.filter_by(name=item_name).first()
        if not template:
            template = ItemTemplate(
                name=item_name,
                description=item_data.get("description", "A standard mall item."),
                item_type=item_data.get("item_type", "artifact"),
                is_artifact=item_data.get("is_artifact", False),
                is_equippable=item_data.get("is_equippable", False),
                slot_type=item_data.get("slot_type"),
                attack_bonus=item_data.get("attack_bonus", 0),
                defense_bonus=item_data.get("defense_bonus", 0)
            )
            db.session.add(template)
            db.session.flush()

        template_map[item_name] = template

        # Spawn global floor item instance in multiplayer world
        room_obj = room_map.get(item_data["room"])
        if room_obj:
            physical_item = Item(
                template_id=template.id,
                room_id=room_obj.id,
                world_player_id=None,  # Global
                is_equipped=False
            )
            db.session.add(physical_item)

    db.session.commit()
    print("🗺️ Master rooms, exits, and base item templates loaded successfully!")
    return room_map, template_map


def load_expansion_data(json_path="data/rpg_expansion_data.json", template_map=None):
    """Loads expansion item templates and mob templates into the global catalog."""
    if template_map is None:
        template_map = {}

    if not os.path.exists(json_path):
        print(f"⚠️ Warning: Expansion file '{json_path}' not found.")
        return template_map

    with open(json_path, 'r') as f:
        data = json.load(f)

    # 1. Load Expansion Item Templates
    for item_data in data.get("item_templates", []):
        template = ItemTemplate.query.filter_by(name=item_data["name"]).first()
        if not template:
            template = ItemTemplate(
                name=item_data["name"],
                description=item_data.get("description", "An expansion item."),
                item_type=item_data.get("item_type", "artifact"),
                is_artifact=item_data.get("is_artifact", False),
                is_equippable=item_data.get("is_equippable", False),
                slot_type=item_data.get("slot_type"),
                attack_bonus=item_data.get("attack_bonus", 0),
                defense_bonus=item_data.get("defense_bonus", 0),
                heal_amount=item_data.get("heal_amount", 0)
            )
            db.session.add(template)
            db.session.flush()
        
        template_map[item_data["name"]] = template

    # 2. Load Mob Templates
    for mob_data in data.get("mobs", []):
        mob_template = MobTemplate.query.filter_by(name=mob_data["name"]).first()
        if not mob_template:
            mob_template = MobTemplate(
                name=mob_data["name"],
                description=mob_data.get("description", "A hostile entity."),
                strength=mob_data.get("strength", 5),
                endurance=mob_data.get("endurance", 5),
                intelligence=mob_data.get("intelligence", 5),
                constitution=mob_data.get("constitution", 5),
                experience_reward=mob_data.get("experience_reward", 25)
            )
            db.session.add(mob_template)
            db.session.flush()

    db.session.commit()
    print("⚔️ Expansion item templates and mob blueprints loaded successfully!")

    # 3. Load Spells
    for spell_name, spell_data in data.get("spells", {}).items():
        if not Spell.query.filter_by(name=spell_name).first():
            db.session.add(Spell(
                name=spell_name,
                spell_type=spell_data["spell_type"],
                mp_cost=spell_data["mp_cost"],
                base_power=spell_data["base_power"],
                level_required=spell_data.get("level_required", 1)
            ))

    return template_map


def spawn_multiplayer_mobs(room_map):
    """Spawns global shared mobs into the multiplayer world."""
    exp_path = "data/rpg_expansion_data.json"
    if not os.path.exists(exp_path):
        return

    with open(exp_path, 'r') as f:
        data = json.load(f)

    for mob_data in data.get("mobs", []):
        mob_template = MobTemplate.query.filter_by(name=mob_data["name"]).first()
        room_obj = room_map.get(mob_data["room"])
        
        if mob_template and room_obj:
            mob_instance = Mob(
                template=mob_template,
                room_id=room_obj.id,
                player_id=None # Global shared mob
            )
            db.session.add(mob_instance)
            db.session.flush()

            for item_entry in mob_data.get("inventory", []):
                item_template = ItemTemplate.query.filter_by(name=item_entry.get("name")).first()
                if item_template:
                    mob_item = Item(
                        template_id=item_template.id,
                        mob_id=mob_instance.id,
                        world_player_id=None,
                        is_equipped=item_entry.get("is_equipped", False)
                    )
                    db.session.add(mob_item)

    db.session.commit()
    print("🌐 Global multiplayer shared mobs spawned successfully!")


def initialize_single_player_world(player, room_map):
    """Clones a private, instanced set of floor items and mobs exclusively for a single player."""
    base_path = "data/old_game_data.json"
    exp_path = "data/rpg_expansion_data.json"

    if os.path.exists(base_path):
        with open(base_path, 'r') as f:
            base_data = json.load(f)
        for item_name, item_data in base_data.get("items", {}).items():
            template = ItemTemplate.query.filter_by(name=item_name).first()
            room_obj = room_map.get(item_data["room"])
            if template and room_obj:
                floor_item = Item(
                    template_id=template.id,
                    room_id=room_obj.id,
                    world_player_id=player.id,  # Private to player
                    is_equipped=False
                )
                db.session.add(floor_item)

    if os.path.exists(exp_path):
        with open(exp_path, 'r') as f:
            exp_data = json.load(f)
        for mob_data in exp_data.get("mobs", []):
            mob_template = MobTemplate.query.filter_by(name=mob_data["name"]).first()
            room_obj = room_map.get(mob_data["room"])
            if mob_template and room_obj:
                mob_instance = Mob(
                    template=mob_template,
                    room_id=room_obj.id,
                    player_id=player.id  # Private to player
                )
                db.session.add(mob_instance)
                db.session.flush()

                for item_entry in mob_data.get("inventory", []):
                    item_template = ItemTemplate.query.filter_by(name=item_entry.get("name")).first()
                    if item_template:
                        mob_item = Item(
                            template_id=item_template.id,
                            mob_id=mob_instance.id,
                            world_player_id=player.id,
                            is_equipped=item_entry.get("is_equipped", False)
                        )
                        db.session.add(mob_item)

    db.session.commit()
    print(f"✨ Private single-player world initialized for Player ID {player.id}!")

if __name__ == '__main__':
    with app.app_context():
        print("Dropping all existing database tables and legacy schemas...")
        db.session.execute(db.text("DROP SCHEMA public CASCADE;"))
        db.session.execute(db.text("CREATE SCHEMA public;"))
        db.session.commit()
        
        # 1. Recreate tables
        db.create_all()
        
        # 2. Load base rooms, exits, and global items
        room_map, template_map = load_game_world_data("data/old_game_data.json")
        
        if not room_map:
            print("Aborting seed process due to missing base world data file.")
            exit(1)
        
        # 3. Load expansion item templates and mob blueprints
        template_map = load_expansion_data("data/rpg_expansion_data.json", template_map)
        
        # 4. Spawn global shared multiplayer mobs
        spawn_multiplayer_mobs(room_map)
        
        # 5. Create test users and sample players (demonstrating both Multi and Solo modes)
        print("Creating test users and players...")
        
        # Multiplayer Test User
        mp_user = User(username="multi_hero", password_hash=generate_password_hash("password123"))
        db.session.add(mp_user)
        db.session.commit()
        
        pretzel_stand = room_map.get("Pretzel Stand")
        mp_player = Player(
            user_id=mp_user.id,
            is_single_player=False, # Shared world
            current_room_id=pretzel_stand.id if pretzel_stand else None
        )
        db.session.add(mp_player)
        
        # Single-Player Test User
        sp_user = User(username="solo_hero", password_hash=generate_password_hash("password123"))
        db.session.add(sp_user)
        db.session.commit()
        
        sp_player = Player(
            user_id=sp_user.id,
            is_single_player=True, # Private instanced world
            current_room_id=pretzel_stand.id if pretzel_stand else None
        )
        db.session.add(sp_player)
        db.session.commit()
        
        # Initialize private world for the single-player character
        initialize_single_player_world(sp_player, room_map)
        
        print("✅ Database reset, seeding, and dual-mode initialization complete!")