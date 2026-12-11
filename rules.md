Info · the same in every round
Your bot

    One Python 3.12 file of at most 1 MB with a class Bot.
    You can import the standard library, numpy, phevaluator and the kit’s mcc helpers. Nothing else is installed: a bot that imports another package fails to start.
    No network, no other files, no access to other processes. print goes to your bot log.
    A team has up to 4 members and one live version.

Limits
Limit	Value
Per decision	100 ms
Time bank per half	15 ms per deal + 500 ms (20 deals: 800 ms)
Start-up	5 s for imports and Bot(), not charged to the bank
Memory	512 MB
CPU	One core, shared in turns with your opponent

    Every answer is charged to the bank, a late one with the full 100 ms. When the bank is empty your bot is stopped and checks or folds for the rest of the half.
    Above 512 MB your bot is stopped in the same way; that counts as a crash.
    Your bot runs only while it has a request to answer: it cannot think on the opponent’s time.
    What your bot remembers lasts for one half of a match. Every half and every match starts a new process and a new Bot().

Faults

    A wrong, late or missing answer is a fault: the platform plays check if that is legal, otherwise fold.
    After a crash or a failed start your bot checks or folds for the rest of the half.
    Your faults are on the Dashboard. The reason is in the bot log of the match, under Hands.

Test, submit, roll back

    Test: 100 deals against a house bot or an accepted version of your team. It counts for nothing. One running test per person.
    Submit: first a check of 50 deals against a house bot. The version is refused if it crashes, fails to start or runs out of time, or if more than 2 % of its decisions are faults. An accepted version plays from the next lap.
    After a submission goes live your team waits 180 s before the next one (20 s during the warm-up).
    Roll back to an accepted version under Submissions. It does not start the wait.
    If your live version crashes or fails to start in 3 lap matches in a row, the platform puts your previous version back.
    The version live when the round ends is the one that is scored.
    A version whose check finishes after the round has ended does not go live and does not count; submit it again or roll back to it in the next round.
    During a pause nothing can be tested or submitted; the round clock and the wait stand still.
    Your team plays once it has submitted a version. The starter bot alone is not ranked.

How you are scored

    Laps run all round long. In each lap your live version plays every other team and the 4 house bots, 20 deals each.
    Every deal is played twice with the seats and cards swapped, so the luck of the cards cancels.
    The live board is a preview from the last 5 laps.
    When the round ends, the settlement plays every pair again on fresh cards: 50 deals per pass, up to 3 passes. That is the round result.
    Your result against one opponent is in big blinds per 100 hands (bb/100) and counts at most ±150.
    Round score = the average over all opponents.
    Event score = 0.2 × round 1 + 0.3 × round 2 + 0.5 × round 3. Each round lasts 60 min.
    The top 4 by event score play a final. It decides places 1 to 4.
    Equal event scores: the better last round, then the round before, then fewer faults, then a draw.

Each round

    Every round has one new rule of its own. It appears in the round’s tab when the round starts, for every team at once.
    The warm-up before round 1 is the game of the kit, without any extra rule: 100 chips each in every hand, blinds 1 and 2.
    A bot that ignores a new rule keeps playing legally.
    Fields of state that belong to one round’s rule are gone in the next round: read them with state.get(...).

Fair play

    Your code stays inside your team. Do not use another team’s code.
    No attacks on the platform or on other teams.
    The organisers can disqualify a team.