"""TODO: Implement legal move generation and applying moves to a state."""


from solitaire.cards import Card


#check whether a card can be placed on another tableau card
def can_place_on_tableau(card, destination):
    if not card.face_up:
        return False
    if destination is not None and not destination.face_up:
        return False

    # ann empty column can only accept a King
    if destination is None:
        return card.rank == "King"

    #not same color
    if card.color == destination.color:
        return False

    #moving card has to be lower rank -1
    return card.value == destination.value - 1


#check whether a card can be placed in a foundation
def can_place_on_foundation(card, foundation):
    if not card.face_up:
        return False

    #an empty foundation can only accept an Ace
    if len(foundation) == 0:
        return card.rank == "Ace"

    top_card = foundation[-1]

    #cards must belong to the same suit
    if card.suit != top_card.suit:
        return False

    #moving card rank must be +1
    return card.value == top_card.value + 1


#check whether a card can be moved from one tableau column to another
def can_move_tableau_to_tableau(state, source, destination):

    if source == destination:
        return False

    if source < 0 or source >= 7:
        return False

    if destination < 0 or destination >= 7:
        return False

    source_column = state.tableau[source]
    destination_column = state.tableau[destination]

    if len(source_column) == 0:
        return False

    moving_card = source_column[-1]

    if not moving_card.face_up:
        return False

    if len(destination_column) == 0:
        return can_place_on_tableau(moving_card, None)

    destination_card = destination_column[-1]

    return can_place_on_tableau(moving_card, destination_card)


#move the top card between tableau columns
def move_tableau_to_tableau(state, source, destination):

    if not can_move_tableau_to_tableau(state, source, destination):
        return False

    card = state.tableau[source].pop()

    state.tableau[destination].append(card)

    #revealing the newly exposed card
    if len(state.tableau[source]) > 0:
        state.tableau[source][-1].face_up = True

    return True


#check whether the waste card can move to a foundation
def can_move_waste_to_foundation(state):

    if len(state.waste) == 0:
        return False

    card = state.waste[-1]

    foundation = state.foundations[card.suit]

    return can_place_on_foundation(card, foundation)


#move the waste card to its foundation
def move_waste_to_foundation(state):

    if not can_move_waste_to_foundation(state):
        return False

    card = state.waste.pop()

    state.foundations[card.suit].append(card)

    return True


#check whether the waste card can move to a tableau column
def can_move_waste_to_tableau(state, destination):

    if len(state.waste) == 0:
        return False

    if destination < 0 or destination >= 7:
        return False

    card = state.waste[-1]

    column = state.tableau[destination]

    if len(column) == 0:
        return can_place_on_tableau(card, None)

    return can_place_on_tableau(card, column[-1])


#move the waste card to a tableau column
def move_waste_to_tableau(state, destination):

    if not can_move_waste_to_tableau(state, destination):
        return False

    card = state.waste.pop()

    state.tableau[destination].append(card)

    return True


#check whether the top tableau card can move to its foundation
def can_move_tableau_to_foundation(state, source):

    if source < 0 or source >= 7:
        return False

    column = state.tableau[source]

    if len(column) == 0:
        return False

    card = column[-1]

    if not card.face_up:
        return False

    foundation = state.foundations[card.suit]

    return can_place_on_foundation(card, foundation)


#move the top tableau card to its foundation
def move_tableau_to_foundation(state, source):

    if not can_move_tableau_to_foundation(state, source):
        return False

    card = state.tableau[source].pop()

    state.foundations[card.suit].append(card)

    # Reveal the newly exposed card
    if len(state.tableau[source]) > 0:
        state.tableau[source][-1].face_up = True

    return True


# Check whether a group of cards forms a valid sequence
def is_valid_sequence(cards):

    if len(cards) == 0:
        return False

    # Every card in the sequence must be face up
    for card in cards:
        if not card.face_up:
            return False

    # Check every pair of neighboring cards
    for index in range(len(cards) - 1):

        top_card = cards[index]
        next_card = cards[index + 1]

        # Colors must alternate
        if top_card.color == next_card.color:
            return False

        # Each next card must be one rank lower
        if top_card.value != next_card.value + 1:
            return False

    return True


# Check whether a sequence can move to another tableau column
def can_move_tableau_sequence(state, source, start_index, destination):

    if source < 0 or source >= 7:
        return False

    if destination < 0 or destination >= 7:
        return False

    if source == destination:
        return False

    source_column = state.tableau[source]
    destination_column = state.tableau[destination]

    if start_index < 0 or start_index >= len(source_column):
        return False

    # Get the selected sequence
    cards = source_column[start_index:]

    if not is_valid_sequence(cards):
        return False

    # Check the first card against the destination
    first_card = cards[0]

    if len(destination_column) == 0:
        return first_card.rank == "King"

    destination_card = destination_column[-1]

    return can_place_on_tableau(first_card, destination_card)


# Move a complete sequence between tableau columns
def move_tableau_sequence(state, source, start_index, destination):

    if not can_move_tableau_sequence(
        state, source, start_index, destination
    ):
        return False

    source_column = state.tableau[source]

    destination_column = state.tableau[destination]

    # Separate the selected cards from the source column
    moving_cards = source_column[start_index:]

    state.tableau[source] = source_column[:start_index]

    # Add the cards to the destination column
    destination_column.extend(moving_cards)

    # Reveal the newly exposed card
    if len(state.tableau[source]) > 0:
        state.tableau[source][-1].face_up = True

    return True


# Check whether a foundation card can move to a tableau column
def can_move_foundation_to_tableau(state, suit, destination):

    if suit not in state.foundations:
        return False

    if destination < 0 or destination >= 7:
        return False

    foundation = state.foundations[suit]

    if len(foundation) == 0:
        return False

    card = foundation[-1]

    if not card.face_up:
        return False

    column = state.tableau[destination]

    if len(column) == 0:
        return card.rank == "King"

    return can_place_on_tableau(card, column[-1])


# Move a foundation card back to the tableau
def move_foundation_to_tableau(state, suit, destination):

    if not can_move_foundation_to_tableau(
        state, suit, destination
    ):
        return False

    card = state.foundations[suit].pop()

    state.tableau[destination].append(card)

    return True


# Find every legal move available in the current game
def get_legal_moves(state):

    legal_moves = []

    # ------------------------------------------------
    # 1. Stock and waste moves
    # ------------------------------------------------

    if len(state.stock) > 0:

        legal_moves.append({
            "type": "draw_stock"
        })

    elif len(state.waste) > 0:

        legal_moves.append({
            "type": "recycle_stock"
        })

    # ------------------------------------------------
    # 2. Waste card moves
    # ------------------------------------------------

    if len(state.waste) > 0:

        waste_card = state.waste[-1]

        # Waste to foundation
        foundation = state.foundations[waste_card.suit]

        if can_place_on_foundation(waste_card, foundation):

            legal_moves.append({
                "type": "waste_to_foundation"
            })

        # Waste to tableau
        for destination in range(7):

            if can_move_waste_to_tableau(state, destination):

                legal_moves.append({
                    "type": "waste_to_tableau",
                    "destination": destination
                })

    # ------------------------------------------------
    # 3. Tableau moves
    # ------------------------------------------------

    for source in range(7):

        column = state.tableau[source]

        if len(column) == 0:
            continue

        # Check every possible face-up sequence
        for start_index in range(len(column)):

            if not column[start_index].face_up:
                continue

            # Check whether this sequence is valid
            cards = column[start_index:]

            if not is_valid_sequence(cards):
                continue

            # Check possible destination columns
            for destination in range(7):

                if can_move_tableau_sequence(
                    state,
                    source,
                    start_index,
                    destination
                ):

                    legal_moves.append({
                        "type": "tableau_to_tableau",
                        "source": source,
                        "start_index": start_index,
                        "destination": destination
                    })

        # Only the top card can move to a foundation
        top_card = column[-1]

        if top_card.face_up:

            foundation = state.foundations[top_card.suit]

            if can_place_on_foundation(top_card, foundation):

                legal_moves.append({
                    "type": "tableau_to_foundation",
                    "source": source
                })

    # ------------------------------------------------
    # 4. Foundation to tableau moves
    # ------------------------------------------------

    for suit in SUITS_FOR_MOVES:

        if len(state.foundations[suit]) == 0:
            continue

        for destination in range(7):

            if can_move_foundation_to_tableau(
                state,
                suit,
                destination
            ):

                legal_moves.append({
                    "type": "foundation_to_tableau",
                    "suit": suit,
                    "destination": destination
                })

    return legal_moves


# Suits used when checking foundation moves
SUITS_FOR_MOVES = [
    "Hearts",
    "Diamonds",
    "Clubs",
    "Spades"
]


# Apply a move and return a new game state
def apply_move(state, move):

    # Make a copy so the original state is not changed
    new_state = state.copy()

    move_type = move["type"]

    # ------------------------------------------------
    # 1. Draw from stock
    # ------------------------------------------------

    if move_type == "draw_stock":

        if len(new_state.stock) == 0:
            raise ValueError("The stock is empty.")

        card = new_state.stock.pop()

        card.face_up = True

        new_state.waste.append(card)

    # ------------------------------------------------
    # 2. Recycle waste into stock
    # ------------------------------------------------

    elif move_type == "recycle_stock":

        if len(new_state.stock) > 0:
            raise ValueError("The stock is not empty.")

        if len(new_state.waste) == 0:
            raise ValueError("The waste is empty.")

        while len(new_state.waste) > 0:

            card = new_state.waste.pop()

            card.face_up = False

            new_state.stock.append(card)

    # ------------------------------------------------
    # 3. Waste to tableau
    # ------------------------------------------------

    elif move_type == "waste_to_tableau":

        if not move_waste_to_tableau(
            new_state,
            move["destination"]
        ):
            raise ValueError("Illegal waste-to-tableau move.")

    # ------------------------------------------------
    # 4. Waste to foundation
    # ------------------------------------------------

    elif move_type == "waste_to_foundation":

        if not move_waste_to_foundation(new_state):
            raise ValueError("Illegal waste-to-foundation move.")

    # ------------------------------------------------
    # 5. Tableau sequence to tableau
    # ------------------------------------------------

    elif move_type == "tableau_to_tableau":

        if not move_tableau_sequence(
            new_state,
            move["source"],
            move["start_index"],
            move["destination"]
        ):
            raise ValueError("Illegal tableau move.")

    # ------------------------------------------------
    # 6. Tableau to foundation
    # ------------------------------------------------

    elif move_type == "tableau_to_foundation":

        if not move_tableau_to_foundation(
            new_state,
            move["source"]
        ):
            raise ValueError("Illegal tableau-to-foundation move.")

    # ------------------------------------------------
    # 7. Foundation to tableau
    # ------------------------------------------------

    elif move_type == "foundation_to_tableau":

        if not move_foundation_to_tableau(
            new_state,
            move["suit"],
            move["destination"]
        ):
            raise ValueError("Illegal foundation-to-tableau move.")

    else:

        raise ValueError("Unknown move type.")

    return new_state
