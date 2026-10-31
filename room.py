# Purpose: This script defines a Room class which defines the qualities and behavior of the rooms
# that the user/player interacts with.


class Room:
    def __init__(self, name, description, exits, item):
        self.name = name
        self.description = description
        self.exits = exits
        self.item = item


    #
    # remove_item - This function prints to the console text indicating that an item was removed
    # from a room. It sets the item name of the room to an empty string so that it can't be
    #collected by the player twice.
    #
    # Parameters:
    # item_name - A string. it should be the name of the item in the room.
    #
    # Returns: The string name of the item.
    #
    def remove_item(self, item_name):
        print(self.item, 'removed from', self.name + '.')
        self.item = ''
        return item_name