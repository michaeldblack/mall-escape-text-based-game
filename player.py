# Purpose: This script defines a Player class which defines the qualities and behavior of the user/player


class Player:

    #
    # __init__ This constructor function allows for a player to be created by indicating
    # the room they start in. It also starts the instance of player with no inventory.
    #
    # Parameters:
    # room - A string. It should be the room that the player starts in.
    #
    # Constraints:
    # The room should be one that has been created in the Mall class
    #
    def __init__(self, room):
        self.inventory = []
        self.current_room = room


    #
    # get_status - This function prints to the console the inventory the player has and how many
    # more items they need to find to have enough to win the game.
    #
    def report_inventory(self):
        if len(self.inventory) < 7:
            if len(self.inventory) == 0:
                print(
                    'You have no items. Go forth and collect the mall artifacts so that you have the power to face your nemesis at the candy stand.')
            else:
                print('The following items are in your inventory: ', self.inventory, '. You need ',
                      (7 - len(self.inventory)), ' more items.', sep='')
        else:
            print('You have found the 7 artifacts. You now have the strength to face your nemesis at the Candy Stand.')


    #
    # get_item - This function adds an item to the player's inventory if that item exists in the room
    # it is called when the player uses the 'get' command.
    #
    def get_item(self, command):
        if 'get ' in command:
            itemName = command.replace('get ', '')
            itemName.strip()
            if itemName == self.current_room.item:
                self.inventory.append(self.current_room.remove_item(itemName))
                print(itemName, 'has been added to your inventory.')
                if len(self.inventory) == 7:
                     print('You\'ve done it! You have collected all 7 items! Now you have what it takes to face your candy stand nemesis')
            else:
                print('Was \'' + itemName + '\' here? Be sure to get items with the correct syntax: \'get item_name\' (without quotes)')


    # def get_item(self, command, item_catalog):
    #     command = command.strip().lower()
    #     if not command.startswith('get '):
    #         return "To pick something up, type: get item_name"
    #
    #     item_name = command[4:].strip()
    #
    #     if item_name not in self.current_room.items:
    #         return f"There is no {item_name} here."
    #
    #     item = item_catalog.get(item_name)
    #     if item is None:
    #         return f"'{item_name}' isn't a known item."
    #
    #     self.current_room.items.remove(item_name)
    #     self.inventory[item_name] = self.inventory.get(item_name, 0) + 1
    #     return f"{item.name} has been added to your inventory."


    # def get_item(self, command, item_catalog):
    #     """Pick up an item in the current room and return a message for the page."""
    #     command = command.strip().lower()
    #     if not command.startswith('get '):
    #         return "To pick something up, type: get item_name"
    #
    #     item_name = command[4:].strip()
    #
    #     # Is the item actually in this room?
    #     if item_name not in self.current_room.items:
    #         return f"Was '{item_name}' here? Use: get item_name"
    #
    #     # Look up the item's details in the in-memory catalog
    #     item = item_catalog.get(item_name)
    #     if item is None:
    #         return f"'{item_name}' isn't a known item."
    #
    #     # Move it from the room to the player's inventory
    #     self.current_room.items.remove(item_name)
    #     self.inventory[item_name] = self.inventory.get(item_name, 0) + 1
    #
    #     message = f"{item.name} has been added to your inventory."
    #     if len(self.inventory) == REQUIRED_ITEMS:
    #         message += " You've collected every item! Now you can face your candy stand nemesis."
    #     return message

    #
    # set_room - This function set's the players room. It is called when
    # the player inputs a direction
    #
    def set_room(self, room):
        self.current_room = room