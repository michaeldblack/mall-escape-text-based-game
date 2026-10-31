#Mall Escape Text Adventure Game

# Purpose: This script creates a text-based game where the user/player
# interacts with the world via the console. In the different 'rooms'
# they 'get' different items and can win if they collect them all and go to the 'boss' room.
#
# Constraints: The user can only move to rooms based on the exits available in their current room.
# The user must use the 'get' command to get items. Eg they would type 'get hat' in the console
# without quotes
#
# Expected Results: The game is maintained in a while loop that ends when the player
#   1)enters the 'boss' room
#
#
# Version       Author           Date           Description
#    1       Michael Black     2021-Dec-11      Initial Code


from mall import Mall
from player import Player


#
# main - This function contains the while loop that the user/player
# operates within until they complete the game. They interact with the game using the console.
#
def main():
    player = Player(Mall.PretzelStand)

    loop = True
    while loop:
        current_room_item_description = ''
        if player.current_room.item != '':
            current_room_item_description = '\nYou see something: ' + player.current_room.item + '. '
        print(player.current_room.description, current_room_item_description, '\nThe available directions are: ', list(Mall.rooms[player.current_room].keys()), sep='')
        player_input = input("Enter your move:")
        player_input_direction_scrubber = []
        for word in player_input.split(" "):
            player_input_direction_scrubber.append(word.capitalize())
        capitalized_direction = ' '.join(map(str,player_input_direction_scrubber))
        if capitalized_direction not in Mall.valid_mall_directions and player_input.replace('get ', '') not in Mall.valid_mall_items and player_input != 'i':
            print('Invalid input.')
            continue
        if player_input == 'i':
            player.report_inventory()
            continue
        if capitalized_direction in Mall.rooms[player.current_room]:
            player.set_room(Mall.rooms[player.current_room][capitalized_direction])
            if player.current_room == Mall.CandyStand:
                if len(player.inventory) < 7:
                    print('Uh oh. You didn\'t find all the items you needed to survive the candy stand encounter.\nBy failing to recover the artifacts, you faint from seeing all the half chewed sweets in the mouth of your candy stand nemesis -- even before he says anything. Ouch.')
                    loop = False
                else:
                    print('You came prepared. Not with money (of course).\nBut what you do have are a very particular set of items. Items you have acquired over a very long career at the mall. Items that make you a nightmare for people like your candy stand nemesis.\nYour candy stand nemesis somehow recognizes this -- that you have changed. He looks at you in awe and a skittle falls out of his mouth as you look down on him and his prepackaged snacks.\nCongratulations, you won the game!')
                    loop = False
        elif player_input.replace('get ', '') in Mall.valid_mall_items:
            player.get_item(player_input)
        else:
            print('You can\'t go that way from this room.')


#
# show_instructions - This is a simple function that prints information to the player
# about how to play the game
#
# Output: Text to the console
#
def show_instructions():
    # print a main menu and the commands
    print("Mall Escape Text Adventure Game")
    print("Collect 7 items to win the game, or be mocked into oblivion by your candy stand nemesis. "
          "If you see an item in a room, you can add it with the: \'get\' command: e.g. get hat.")
    print("The following move commands are available depending on the room: South, North, East, West, Northeast, Southeast, Southwest, Northwest, Hallway. "
          "Each room besides the Hallway can exit to the Hallway. The Hallway can exit to all other rooms.")
    print("You may also see your inventory by entering the letter \'i\'.")


show_instructions()
main()
print('Thanks for playing!')