from models import db, PlayerRoom, PlayerItem

class RoomController:

    @staticmethod
    def get_room_details(room_id):
        """Fetches room info, available items, and exits from the database."""
        room = PlayerRoom.query.get(room_id)
        if not room:
            return None

        # Filter items currently in this room (room_id matches this room)
        items_in_room = [item.name for item in room.items if item.room_id == room.id]
        
        # Format exits
        exits = {ex.direction: ex.destination_template_id for ex in room.exits}

        return {
            'name': room.name,
            'description': room.description,
            'items': items_in_room,
            'exits': exits
        }

    @staticmethod
    def describe_room(room_id):
        """Prints the room description, items on the floor, and visible exits to the console."""
        room_data = RoomController.get_room_details(room_id)
        if not room_data:
            print("Error: Room not found.")
            return

        print(f"\n--- {room_data['name']} ---")
        print(room_data['description'])
        
        if room_data['items']:
            print(f"You see items on the floor: {', '.join(room_data['items'])}")
        
        exits_list = list(room_data['exits'].keys())
        print(f"Exits: {', '.join(exits_list)}")