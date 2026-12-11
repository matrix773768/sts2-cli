"""Consume the native CardFact indices before expanding audit evidence."""
import struct

import orjson


ZONES = ("hand", "discard", "exhaust", "play", "top", "bottom")


def native_rows(query):
    # host_cards replaces these arrays in place on the expanded dictionaries.
    # The referenced arrays only store the original indices and multiplicities.
    return (query["fast1_cards"], [row["end"].copy() for row in query["c_menu"]])


def prepare(context, ends, deck, cards):
    deck_key = orjson.dumps(deck)
    ids = [context.card(card) for card in deck]
    native_ids = [context.card(card) for card in cards]
    rows = []
    for end in ends:
        board = end.copy()
        for zone in ZONES:
            board[zone] = [native_ids[index] for index in end[zone]]
        board["bag"] = [(native_ids[index], count) for index, count in end["bag"]]
        key = ("native", deck_key, orjson.dumps(board))
        if key in context.boards:
            context.boards.move_to_end(key)
        else:
            context.boards[key] = context.board(board, ids, context.cards)
            if len(context.boards) > 256:
                context.boards.popitem(last=False)
        rows.append(context.boards[key])
    return rows


def same_score_bits(a, b):
    return len(a) == len(b) and struct.pack(f"<{len(a)}d", *a) == struct.pack(f"<{len(b)}d", *b)
