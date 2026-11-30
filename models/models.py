from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=False, nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_confirmed = db.Column(db.Boolean, nullable=False, default=True)

    # Relationship to player character(s)
    players = db.relationship('Player', backref='user', cascade="all, delete-orphan")


class Player(db.Model):
    __tablename__ = 'players'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    current_room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=True) # false by default, set when player enters the game
    
    # Dual-Mode Flag: False = Shared Multiplayer World, True = Private Single-Player Instance
    is_single_player = db.Column(db.Boolean, default=False)
    
    # Core attributes
    strength = db.Column(db.Integer, default=5)
    endurance = db.Column(db.Integer, default=5)
    intelligence = db.Column(db.Integer, default=5)
    constitution = db.Column(db.Integer, default=5)
    level = db.Column(db.Integer, default=1)
    experience = db.Column(db.Integer, default=0)
    stat_points = db.Column(db.Integer, default=0)
    luck = db.Column(db.Integer, default=5)
    known_spells = db.Column(db.JSON, default=list)
    
    current_room = db.relationship('Room', foreign_keys=[current_room_id])
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.constitution is None:
            self.constitution = 5
        if self.endurance is None:
            self.endurance = 5
        if self.intelligence is None:
            self.intelligence = 5
        if 'hp' not in kwargs:
            self.hp = self.max_hp
        if 'mp' not in kwargs:
            self.mp = self.max_mp
        if 'is_alive' not in kwargs:
            self.is_alive = True
        if self.level is None: 
            self.level = 1
        if self.experience is None: 
            self.experience = 0
        if self.stat_points is None: 
            self.stat_points = 0
        if self.luck is None: 
            self.luck = 5
        if self.known_spells is None:
            self.known_spells = []  

    @property
    def max_hp(self):
        """Derived max HP based on constitution."""
        return (self.constitution * 10)

    @property
    def max_mp(self):
        """Derived max MP based on intelligence."""
        return self.intelligence * 10


class Room(db.Model):
    __tablename__ = 'rooms'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    
    exits = db.relationship('Exit', foreign_keys='Exit.room_id', backref='room', cascade="all, delete-orphan")


class Exit(db.Model):
    __tablename__ = 'exits'
    
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False)
    direction = db.Column(db.String(20), nullable=False)
    destination_room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False)
    
    destination_room = db.relationship('Room', foreign_keys=[destination_room_id])


class ItemTemplate(db.Model):
    __tablename__ = 'item_templates'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    item_type = db.Column(db.String(50), nullable=False, default="artifact") # weapon, armor, potion, artifact, etc.
    is_artifact = db.Column(db.Boolean, default=False)
    is_equippable = db.Column(db.Boolean, default=False)
    slot_type = db.Column(db.String(50), nullable=True) # head, body, hands, feet, necklace, ring, weapon, etc
    attack_bonus = db.Column(db.Integer, default=0)
    defense_bonus = db.Column(db.Integer, default=0)
    heal_amount = db.Column(db.Integer, default=0)
    spell_name = db.Column(db.String(100), nullable=True)  # For spellbooks: lowercase name of spell taught


class Item(db.Model):
    __tablename__ = 'items'
    
    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('item_templates.id'), nullable=False)
    
    # Mutually exclusive location pointers
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=True)
    player_id = db.Column(db.Integer, db.ForeignKey('players.id'), nullable=True)
    mob_id = db.Column(db.Integer, db.ForeignKey('mobs.id'), nullable=True)
    
    # Nullable world scoping: If set, this floor/mob item belongs exclusively to this player's solo instance
    world_player_id = db.Column(db.Integer, db.ForeignKey('players.id'), nullable=True)
    
    is_equipped = db.Column(db.Boolean, default=False)
    
    template = db.relationship('ItemTemplate')
    room = db.relationship('Room')
    owner = db.relationship('Player', foreign_keys=[player_id], backref='inventory_items')
    mob = db.relationship('Mob', foreign_keys=[mob_id], backref='inventory_items')
    world_player = db.relationship('Player', foreign_keys=[world_player_id])


class MobTemplate(db.Model):
    __tablename__ = 'mob_templates'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    
    strength = db.Column(db.Integer, default=5)
    endurance = db.Column(db.Integer, default=5)
    intelligence = db.Column(db.Integer, default=5)
    constitution = db.Column(db.Integer, default=5)
    experience_reward = db.Column(db.Integer, default=25)


class Mob(db.Model):
    __tablename__ = 'mobs'
    
    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('mob_templates.id'), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False)
    
    # Nullable player ownership: If NULL, it's a global multiplayer mob. If set, it's a solo instance mob.
    player_id = db.Column(db.Integer, db.ForeignKey('players.id'), nullable=True)
    
    hp = db.Column(db.Integer, nullable=False)
    mp = db.Column(db.Integer, nullable=False)
    
    # 🌟 NEW: Respawn & State Tracking Fields for Shared Multiplayer & Solo Worlds
    is_alive = db.Column(db.Boolean, default=True)
    respawn_at = db.Column(db.Float, nullable=True) # Stores Unix timestamp when global mobs revive
    
    template = db.relationship('MobTemplate')
    room = db.relationship('Room')
    player_owner = db.relationship('Player', foreign_keys=[player_id], backref='instanced_mobs')
    spells = db.relationship('MobSpell', backref='mob', cascade="all, delete-orphan")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if 'hp' not in kwargs:
            self.hp = self.max_hp
        if 'mp' not in kwargs:
            self.mp = self.max_mp
        if 'is_alive' not in kwargs:
            self.is_alive = True

    @property
    def name(self):
        return self.template.name

    @property
    def description(self):
        return self.template.description

    @property
    def strength(self):
        return self.template.strength

    @property
    def endurance(self):
        return self.template.endurance

    @property
    def intelligence(self):
        return self.template.intelligence

    @property
    def constitution(self):
        return self.template.constitution

    @property
    def experience_reward(self):
        return self.template.experience_reward

    @property
    def max_hp(self):
        return (self.constitution * 10) + (self.endurance * 5)

    @property
    def max_mp(self):
        return self.intelligence * 10

class Spell(db.Model):
    __tablename__ = 'spells'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    spell_type = db.Column(db.String(20), nullable=False) # 'heal' or 'damage'
    mp_cost = db.Column(db.Integer, nullable=False)
    base_power = db.Column(db.Integer, nullable=False)
    level_required = db.Column(db.Integer, default=1)


class MobSpell(db.Model):
    __tablename__ = 'mob_spells'
    
    id = db.Column(db.Integer, primary_key=True)
    mob_id = db.Column(db.Integer, db.ForeignKey('mobs.id'), nullable=False)
    spell_id = db.Column(db.Integer, db.ForeignKey('spells.id'), nullable=False)
    
    spell = db.relationship('Spell')