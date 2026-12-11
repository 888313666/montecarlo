Round 1 · Bazaar

State
    Running
Started
    18:16
Ends
    in54:30
Weight
    0.2

Verify the deals

Bazaar

Everything in the plain rules still applies, except how you get your hole cards: you are dealt one, and you pick the second from three open cards.
The rule

    Each player is dealt 1 private hole card.
    Three more cards, the market, are dealt face up. Both players see them, in the same order.
    After the blinds are posted and before any betting, both players pick one market card at the same time, by its index 0, 1 or 2.
    Different picks: each player adds the card it picked to its hand. Each player therefore knows one of the opponent's two hole cards. The third market card is out of play.
    The same pick (a clash): nobody gets a market card and all three are out of play. Each player instead receives one private card from the deck, which the opponent does not see.
    Both picks are shown to both players before the betting starts.
    From then on the hand is plain hold'em with the two cards each player holds: betting before the flop (button first), flop, turn, river, showdown of the best five of seven.
    Market cards never come back: a market card that is out of play cannot appear on the board or in a hand.
    A missing or invalid pick is index 0.
    A player who is all-in on its blind still picks.

What your bot sees

The new method of this round, in short:
Method	Called	state adds	Return
pick(self, state)	Once per hand, after the blinds and before the first action	hand, hole (1 card), board (empty), market (3 cards), button, variant	The int index 0, 1 or 2 of a market card

    match_start has "variant": "bazaar".
    on_hand_start(hand) has hole with 1 card and market, the three open cards, for example ["5c", "7d", "4c"].
    pick(self, state) is called once per hand, before the first action. state has exactly hand, hole (your 1 card), board (empty), market, button and variant. It carries no history, no stacks, no legal and no clock_ms. Return the integer index 0, 1 or 2 of the market card you want.
        A bot without a pick method picks 0, and that is not a fault.
        A method that raises an exception, returns anything else (None, True, a string, a number outside 0..2) or answers too late also picks 0, and that is a fault, counted like an illegal action or a timeout.
        The answer is timed like an action: 100 ms, taken from your time bank.
    Every act(state) has hole with your 2 cards, market, and:

Field	Meaning
my_pick	The index you picked
opp_pick	The index the opponent picked
clash	True if both picked the same card; then hole[1] is the private card you received instead

Without a clash, the opponent holds market[opp_pick].

    on_hand_end(result) carries my_pick, opp_pick and clash. opp_hole has both of the opponent's cards after a showdown and is None otherwise, as in the plain rules.
    mcc.equity(hole, board, dead=...) assumes that every card you do not name is still in the deck. Market cards are not: pass the ones that are not in your hand as dead.
    market, my_pick, opp_pick and clash exist only in this round. Where a field is missing, state["market"] raises a KeyError, and an exception in act is a fault on every decision. Read them with state.get("market", []), as the example does, and your bot keeps working when the rules change.

Example

import mcc


class Bot:
    def pick(self, state):
        mine, market = state["hole"][0], state["market"]
        return max(
            range(3),
            key=lambda i: mcc.preflop_strength([mine, market[i]]),
        )

    def act(self, state):
        hole, board = state["hole"], state["board"]
        if board:
            market = state.get("market", [])  # empty without a market
            dead = [card for card in market if card not in hole]
            strength = mcc.equity(hole, board, sims=200, dead=dead)
        else:
            strength = mcc.preflop_strength(hole)
        if "raise" in state["legal"] and strength > 0.7:
            return {"action": "raise", "amount": state["min_raise"]}
        if state["to_call"] == 0:
            return {"action": "check"}
        if strength > mcc.pot_odds(state["to_call"], state["pot"]):
            return {"action": "call"}
        return {"action": "fold"}

Plain

Heads-up no-limit Texas hold'em between your bot and one opponent. Every hand is independent: both players start it with 100 chips, the small blind is 1 and the big blind (bb) is 2. Nothing carries over from one hand to the next except what your bot remembers.
A hand

    Cards are written rank then suit: ranks 23456789TJQKA, suits cdhs, for example As or Td. The ace is high and also plays low in the straight A-2-3-4-5.
    The two seats are the button and the big blind. The button posts the small blind (1) and acts first before the flop; the big blind posts 2 and acts first on the flop, turn and river.
    Each player gets 2 hole cards. Then come the flop (3 board cards), the turn (1) and the river (1), with a betting round before the flop and after each of them.
    A fold wins the pot for the other player at once; hole cards stay hidden.
    At showdown each player makes the best five-card hand from their 2 hole cards and the 5 board cards. The better hand wins the pot; equal hands split it. Both players then see each other's hole cards.
    Your result of a hand is chips at the end - 100. The two results add up to zero.

Actions
Action	Meaning	Legal
fold	Give up the hand	Only when you face a bet
check	Pass, putting in nothing	Only when you face no bet
call	Match the opponent's street bet	Only when you face a bet
raise	Bet, or raise a bet	When you have chips beyond the call and the opponent is not all-in

You face a bet when the opponent has put more chips in on this street than you have. fold is never legal when you could check, and check and call are never both legal. A first bet on a street is also a raise.

A raise carries amount, the total your street bet will be after the raise ("raise to"), not the chips you add.

    Minimum raise-to = opponent's street bet + max(last raise increment, 2). The last raise increment is how much the latest bet or raise on this street went up by. It starts at 2 before the flop and at 0 on every later street, so the smallest first bet after the flop is 2.
    Maximum raise-to = all your chips = your street bet + your stack.
    If your stack is smaller than the minimum raise, the only legal raise is all-in.
    There is no limit on the number of raises.

Example: before the flop the button may raise to between 4 and 100. After a raise to 6 the big blind has 4 to call and may raise to between 10 and 100.

When a player is all-in and the other calls, the remaining board cards are dealt and the hand goes to showdown.
What your bot sees

act(state) is called every time it is your turn. state has these fields:
Field	Meaning
hand	Number of the deal within this half, from 0
street	"preflop", "flop", "turn" or "river"
hole	Your hole cards
board	The board cards so far: 0, 3, 4 or 5
pot	All chips in the pot, both street bets included
to_call	Chips you add by calling; 0 if you may check
my_stack, opp_stack	Chips not yet in the pot
my_street_bet, opp_street_bet	Chips put in on this street
legal	The actions you may choose now
min_raise, max_raise	Smallest and largest legal raise amount; present only when raise is legal
history	Every action of this hand so far: [street, who, action, amount], who is "me" or "opp"
clock_ms	Your remaining time bank in this half
button	True if you are the button
variant	Name of the rule set being played

act returns {"action": "fold"}, {"action": "check"}, {"action": "call"} or {"action": "raise", "amount": 12}. The amount must be an int between min_raise and max_raise.

on_hand_start(hand) receives hand, button and hole. on_hand_end(result) receives hand, delta (chips won or lost), showdown, board and opp_hole (None unless the hand reached a showdown). Both are optional, and so is on_match_start(info).
Faults and time

An illegal, late or missing answer is replaced by the default action: check if that is legal, otherwise fold. So an illegal check while you face a bet becomes a fold. Every replacement is counted as a fault and shown on your dashboard.

    You have 100 ms per answer, and a time bank per half of 15 ms per deal plus 500 ms. A late answer costs the full 100 ms. A stall much longer than that can cost more than one decision: the clock of the next request starts while your bot is still busy.
    When the bank is empty, or your bot crashes or fails to start, default actions are played for the rest of the half.

Scoring

Matches are duplicates: your bot plays a set of deals against the opponent, then both bots start again with no memory and play the same deals with the seats and cards swapped. For each deal, d is the chips you won in the first half plus the chips you won in the second. Luck of the cards cancels: a bot that plays exactly like its opponent scores 0.

    Your result against one opponent over n deals is 25 / n * sum of d, in big blinds won per 100 hands (bb/100).
    When both players are all-in with board cards still to come, the score uses the average result over the possible remaining boards instead of the board that came. Your bot is always told the result of the real board.
    Each result is limited to the range -150 to +150 bb/100. Your round score is the average over all opponents: every other team and the four house bots.
    The live board is a preview from the latest laps. The round score comes from the settlement at the end of the round, which plays your live version against every opponent again on fresh deals. Promotions are open until the round ends: the version live at that moment is the one that counts.
    Your team plays once it has promoted a version of its own. The starter bot alone does not play and is not ranked.
    Places are never shared. Equal event scores go to the better last-round score, then the round before, then fewer faults, and last to a draw from the last round's seed, which is published with the results.
    Every deal is played twice with the seats swapped, so after a match your own two halves show you which cards your opponent held, also in hands it folded. This is part of the game: your opponent can read your cards the same way.

Example

import mcc


class Bot:
    def act(self, state):
        strength = mcc.equity(state["hole"], state["board"], sims=200)
        if "raise" in state["legal"] and strength > 0.7:
            return {"action": "raise", "amount": state["min_raise"]}
        if state["to_call"] == 0:
            return {"action": "check"}
        if strength > mcc.pot_odds(state["to_call"], state["pot"]):
            return {"action": "call"}
        return {"action": "fold"}