"""TODO: Implement card ranks, suits, cards, and a 52-card deck."""

import random

#the four suits in a standard deck
SUITS = ["Hearts", "Diamonds", "Clubs", "Spades"]

#the thirteen ranks in a standard deck
RANKS = [
    "Ace", "2", "3", "4", "5", "6", "7",
    "8", "9", "10", "Jack", "Queen", "King"
]


#this class represents one playing card
class Card:

    def __init__(self, suit, rank, face_up=False):

        self.suit = suit
        self.rank = rank
        self.face_up = face_up

        #hearts and diamons are red.
        #clubs and spades are black.
        if suit == "Hearts" or suit == "Diamonds":
            self.color = "red"
        else:
            self.color = "black"

        #convert the card rank into a number.
        if rank == "Ace":
            self.value = 1
        elif rank == "Jack":
            self.value = 11
        elif rank == "Queen":
            self.value = 12
        elif rank == "King":
            self.value = 13
        else:
            self.value = int(rank)

    #display the card in readable text
    def display(self):
        return self.rank + " of " + self.suit

    
    #check whether two cards are the same
    def __eq__(self, other):

        if not isinstance(other, Card):
            return False

        return self.suit == other.suit and self.rank == other.rank



#this class represents the entire deck
class Deck:

    #seed=None so we can optionally provide a seed
    def __init__(self, seed=None):

        self.cards = []

        #random number generator
        self.random = random.Random(seed)

        #create all 52 cards
        for suit in SUITS:
            for rank in RANKS:

                card = Card(suit, rank)
                self.cards.append(card)

    #shuffle the deck
    def shuffle(self):
        self.random.shuffle(self.cards)

    #remove and return the top card
    def deal(self):

        if len(self.cards) == 0:
            raise ValueError("The deck is empty!")

        return self.cards.pop()

    #return the number of remaining cards
    def remaining(self):
        return len(self.cards)
