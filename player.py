from models import db, Player, PlayerRoom, PlayerItem, PlayerInventory

class PlayerController:
    
    @staticmethod
    def report_inventory(player_id):
        """Prints the player's current database inventory and checks win condition."""
        # Query inventory items linked to this player
        inv_entries = PlayerInventory.query.filter_by(player_id=player_id).all()
        item_count = len(inv_entries)
        
        if item_count < 7:
            if item_count == 0:
                print('You have no items. Go forth and collect the mall artifacts so that you have the power to face your nemesis at the candy stand.')
            else:
                item_names = [entry.item.name for entry in inv_entries]
                print(f"The following items are in your inventory: {item_names}. You need {7 - item_count} more items.")
        else:
            print('You have found the 7 artifacts. You now have the strength to face your nemesis at the Candy Stand.')

    @staticmethod
    def get_item(player_id, command):
        """Handles the 'get <item_name>' command using database state."""
        if 'get ' not in command:
            print("Be sure to get items with the correct syntax: 'get item_name'")
            return

        item_name = command.replace('get ', '').strip().lower()
        
        # Get the player's current room
        player = Player.query.get(player_id)
        current_room = PlayerRoom.query.get(player.current_room_id)
        
        # Look for the item in the current room's items
        target_item = PlayerItem.query.filter(
            PlayerItem.player_id == player_id,
            PlayerItem.room_id == current_room.id,
            db.func.lower(PlayerItem.name) == item_name
        ).first()

        if target_item:
            # Move item from room to player inventory (set room_id to None)
            target_item.room_id = None
            
            # Add entry to player_inventory table
            inv_entry = PlayerInventory(
                player_id=player_id,
                player_item_id=target_item.id,
                quantity=1,
                is_equipped=False
            )
            db.session.add(inv_entry)
            db.session.commit()
            
            print(f"{target_item.name} has been added to your inventory.")
            
            # Check win condition
            total_items = PlayerInventory.query.filter_by(player_id=player_id).count()
            if total_items >= 7:
                print("You've done it! You have collected all 7 items! Now you have what it takes to face your candy stand nemesis.")
        else:
            print(f"Was '{item_name}' here? Check your spelling or use 'get item_name'.")

    @staticmethod
    def set_room(player_id, new_room_id):
        """Updates the player's current room in the database."""
        player = Player.query.get(player_id)
        if player:
            player.current_room_id = new_room_id
            db.session.commit()
            return True
        return False