# Purpose: This script defines a Mall class which instantiates the rooms that the user/player
# interacts with in the game. It also establishes the valid directions and items
# that may be used in the main method.


from room import Room


class Mall:

    #Current rooms in the mall
    BargainBooks = Room('Bargain Books','You have entered Bargain Books.\nThis is your typical chain book store that drove all the little bookstores out of business.\nYou feel a sense of irony by being glad it\'s still here and hasn\'t been driven out by an even bigger online bookseller. ',
                        ['Northeast', 'Southeast', 'Hallway'], 'ukelele')
    JadesClips = Room('Jade\'s Clips','You are in Jade\'s Clips.\nThe first time you saw it, you thought it was independent and you might meet Jade.\nThen you went to California and found out that they\'re everywhere. Then you wonder if there ever was a Jade.\nIn any case, you see several chairs filled and realize that the people who work here are real and they must get repeat business for a reason.',
                      ['Southwest', 'East' 'South', 'Hallway'], 'mousse')
    PretzelStand = Room('Pretzel Stand','You are at the Pretzel Stand.\nThis is your base of operations and, for better or worse, you get free pretzels.\nYou are within shouting distance of your nemesis at the Candy Stand (to the South) (don\'t go there until you\'ve collected everything).  ',
                        ['West', 'East', 'South', 'Hallway'], '')
    GamingStop = Room('Gaming Stop','You are in the Gaming Stop.\nIt was much more crowded here before people started buying and downloading their games off the internet.\nYou would feel sad about it, but then remembered that they have always overcharged and given you next to nothing for your trade-ins.',
                      ['West', 'Southeast', 'South', 'Hallway'], 'handheld console')
    CentralAtrium = Room('Central Atrium','You are in the Central Atrium.\nThis is the central point of the mall, but unfortunately the end of your road right now.\nYou can\'t stray too far from your Pretzel Stand or someone *cough* Candy Stand Nemesis *cough* might sabotage it.\nAlthough there is a nice fountain here.',
                         ['Northwest', 'Southwest', 'Hallway'], 'penny')
    AnimeHeaven = Room('Anime Heaven','You are in Anime Heaven.\nThey sell dolls for your home and swords for your ops.',
                       ['Northeast', 'North', 'West' 'Hallway'], 'sword')
    CandyStand = Room('Candy Stand', 'You are in the Candy Stand.\nHope you came prepared!', ['East', 'North', 'West', 'Hallway'], '')
    CoolKidClothes = Room('Cool Kid Clothes','You are at Cool Kid Clothes.\nThey sell shirts with skulls on them, skateboards, and chokers. They can help you show the world that you\'re a rebel -- if you can afford it. ',
                          ['East', 'North', 'Northwest' 'Hallway'], 'hoodie')
    Hallway = Room('Hallway','You are in the Hallway.\nYou see old people walking here, getting their exercise. Will you become one of them someday? ',
                   ['BargainBooks', 'JadesClips', 'PretzelStand' 'GamingStop', 'CentralAtrium', 'AnimeHeaven',
                    'CandyStand', 'CoolKidClothes'], 'hat')

    #A dictionary of rooms and where their exits lead
    rooms = {
        BargainBooks: {'Northeast': JadesClips, 'Southeast': CoolKidClothes, 'Hallway': Hallway},
        JadesClips: {'Southwest': BargainBooks, 'East': PretzelStand, 'South': CoolKidClothes, 'Hallway': Hallway},
        PretzelStand: {'West': JadesClips, 'East': GamingStop, 'South': CandyStand, 'Hallway': Hallway},
        GamingStop: {'West': PretzelStand, 'Southeast': CentralAtrium, 'South': AnimeHeaven, 'Hallway': Hallway},
        CentralAtrium: {'Northwest': GamingStop, 'Southwest': AnimeHeaven, 'Hallway': Hallway},
        AnimeHeaven: {'Northeast': CentralAtrium, 'North': GamingStop, 'West': CandyStand, 'Hallway': Hallway},
        CandyStand: {'East': AnimeHeaven, 'North': PretzelStand, 'West': CoolKidClothes, 'Hallway': Hallway},  # villain
        CoolKidClothes: {'East': CandyStand, 'North': JadesClips, 'Northwest': BargainBooks, 'Hallway': Hallway},
        Hallway: {'Bargain Books': BargainBooks, 'Jade\'s Clips': JadesClips, 'Pretzel Stand': PretzelStand,
                  'Gaming Stop': GamingStop, 'Central Atrium': CentralAtrium, 'Anime Heaven': AnimeHeaven,
                  'Candy Stand': CandyStand, 'Cool Kid Clothes': CoolKidClothes}
    }

    # A tuple of valid directions
    valid_mall_directions = (
        'North', 'Northeast', 'East', 'Southeast', 'South', 'Southwest', 'West', 'Northwest', 'exit',
        'Bargain Books', 'Jade\'s Clips', 'Pretzel Stand', 'Gaming Stop', 'Central Atrium',
        'Anime Heaven', 'Candy Stand', 'Cool Kid Clothes', 'Hallway'
    )

    # A tuple of valid items
    valid_mall_items = (
        'ukelele', 'mousse', 'handheld console', 'penny', 'sword', 'hoodie', 'hat'
    )