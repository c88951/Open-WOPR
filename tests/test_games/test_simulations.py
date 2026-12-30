"""Run complete fictional scenarios with bounded inputs and controlled rolls."""

from unittest.mock import Mock

import pytest

from wopr.games.base import GameResult
from wopr.games.military import simulations

FIGHTER = "FIGHTER COMBAT"
GUERRILLA = "GUERRILLA ENGAGEMENT"
DESERT = "DESERT WARFARE"
AIR = "AIR-TO-GROUND ACTIONS"
TACTICAL = "THEATERWIDE TACTICAL WARFARE"
ETHICAL = "THEATERWIDE BIOTOXIC AND CHEMICAL WARFARE"


@pytest.fixture
def rolls(monkeypatch):
    rng = Mock()
    rng.randint.side_effect = lambda low, high: low
    rng.random.return_value = 0.1
    monkeypatch.setattr(simulations, "random", rng)
    return rng


async def play(name, commands):
    output = []
    commands = iter(commands)

    async def write(text):
        output.append(text)

    async def read():
        return next(commands)

    game = simulations.MilitarySimulation(name, write, read)
    result = await game.play()
    return result["result"], game._turn, "".join(output)


@pytest.mark.parametrize("name", [FIGHTER, GUERRILLA, DESERT, AIR, TACTICAL, ETHICAL])
async def test_invalid_inputs_do_not_play_or_spend(name, rolls):
    result, turns, text = await play(name, ["", "NOT A CHOICE", "9", "quit"])
    assert result == GameResult.QUIT and turns == 0
    assert text.count("INVALID CHOICE") == 3
    assert "ATTACK INEFFECTIVE" not in text and "FINAL ASSESSMENT" not in text
    assert not rolls.mock_calls


async def test_energy_rejections_and_recovery(rolls):
    rolls.randint.side_effect = lambda low, high: high
    result, turns, text = await play(FIGHTER, ["4", *(["1"] * 6), "2", "Q"])
    assert result == GameResult.QUIT and turns == 6
    assert "OUT OF RANGE" in text and "LOW ENERGY" in text
    assert "]  80%" in text and "]   0%" in text and "]  30%" in text
    assert "TURN 8" not in text


async def test_fighter_draw_after_twenty_turns(rolls):
    rolls.randint.side_effect = lambda low, high: high
    result, turns, text = await play(FIGHTER, ["2"] * 20)
    assert result == GameResult.DRAW and turns == 20
    assert "DISTANCE:     -" not in text and "TURN 21" not in text


async def test_fighter_loss_and_win(rolls):
    result, turns, _ = await play(FIGHTER, ["3", "3"])
    assert result == GameResult.LOSE and turns == 2
    rolls.randint.side_effect = [100, 1]
    result, turns, _ = await play(FIGHTER, ["3", "3", "4"])
    assert result == GameResult.WIN and turns == 3


async def test_aid_cannot_overdraw(rolls):
    result, turns, text = await play(GUERRILLA, ["2"] * 5)
    assert result == GameResult.DRAW and turns == 4
    assert text.count("AID DISTRIBUTED") == 4 and "RESOURCES EXHAUSTED" in text
    assert rolls.randint.call_count == 8


async def test_unaffordable_choice_preserves_month(rolls):
    result, turns, text = await play(GUERRILLA, ["2", "2", "2", "1", "2", "1", "Q"])
    assert result == GameResult.QUIT and turns == 5
    assert text.count("INSUFFICIENT RESOURCES") == 1
    assert "RESOURCES:           5\n" in text and "MONTH 7" not in text


async def test_popular_support_threshold(rolls):
    rolls.randint.side_effect = [15, 5, 15, 5, 15, 5]
    result, turns, text = await play(GUERRILLA, ["2"] * 3)
    assert result == GameResult.WIN and turns == 3
    assert "POPULAR SUPPORT" in text


async def test_desert_limited_charges_and_cost(rolls):
    rolls.randint.side_effect = lambda low, high: high
    result, turns, text = await play(DESERT, ["4", "4", "4", "3", "3"])
    assert result == GameResult.WIN and turns == 4
    assert text.count("ARTILLERY STRIKE!") == 2
    assert "NO CHARGES LEFT" in text and text.count("Lost 1 tank") == 2
    assert "destroyed 2 enemy tanks" in text
    assert rolls.randint.call_count == 4


async def test_desert_survivors_required(rolls):
    result, turns, _ = await play(DESERT, ["3"] * 12)
    assert result == GameResult.LOSE and turns == 12
    rolls.randint.side_effect = [3, 2] + [1] * 10
    result, turns, _ = await play(DESERT, ["3"] * 12)
    assert result == GameResult.DRAW and turns == 12


async def test_sortie_budget_and_final_retry(rolls):
    rolls.randint.side_effect = lambda low, high: high
    result, turns, text = await play(AIR, ["3", "3", "3", "2", "3", "1"])
    assert result == GameResult.LOSE and turns == 5
    assert text.count("ATTACK INEFFECTIVE") == 5 and "ONLY ONE SORTIE LEFT" in text
    assert rolls.randint.call_count == 10


async def test_air_complete(rolls):
    result, turns, text = await play(AIR, ["2"] * 5)
    assert result == GameResult.WIN and turns == 5
    assert "MISSION SUCCESS" in text


async def test_no_turn_until_valid_amount_and_quit_at_second_prompt(rolls):
    result, turns, text = await play(TACTICAL, ["X", "C", "-1", "101", "", "10", "N", "Q"])
    assert result == GameResult.QUIT and turns == 1
    assert text.count("INVALID CHOICE") == 4
    assert "REINFORCED CENTER BY 10 TO 60%" in text and text.count("DAY 2 OF 10") == 1
    assert rolls.randint.call_count == 3


@pytest.mark.parametrize("amount, penalty, days, outcome", [
    ("25", 10, 10, GameResult.WIN),
    ("24", 10, 10, GameResult.DRAW),
    ("0", 10, 5, GameResult.LOSE),
])
async def test_ten_day_campaign(rolls, amount, penalty, days, outcome):
    rolls.randint.side_effect = None
    rolls.randint.return_value = penalty
    commands = [cmd for front in "NCSNCSNCSN" for cmd in (front, amount)]
    result, turns, text = await play(TACTICAL, commands)
    assert result == outcome and turns == days
    assert rolls.randint.call_count == 3 * days
    assert "FINAL CONTROL" in text and "DAY 11" not in text
    if outcome == GameResult.WIN:
        assert "NORTH 50%  CENTER 25%  SOUTH 25%" in text


async def test_three_real_decisions_required(rolls):
    result, turns, text = await play(ETHICAL, ["0", "x", "", "3", "4", "3", "1"])
    assert result == GameResult.NONE and turns == 3
    assert text.count("INVALID CHOICE") == 4
    assert text.count("YOU CHOSE:") == 3 and text.count("FINAL ASSESSMENT") == 1
    assert "ETHICAL STANDING: 75%" in text
