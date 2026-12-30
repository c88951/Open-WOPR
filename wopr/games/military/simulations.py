"""Military simulation games for WOPR."""

import asyncio
import random
from collections.abc import Collection
from typing import Any, ClassVar

from ..base import BaseGame, GameResult


class MilitarySimulation(BaseGame):
    """Generic military simulation framework."""

    GAMES: ClassVar[dict[str, dict[str, Any]]] = {
        "FIGHTER COMBAT": {
            "description": "Air-to-air combat simulation",
            "units": ["F-15", "F-16", "MIG-29", "SU-27"],
            "mechanics": "energy",  # Energy management dogfighting
        },
        "GUERRILLA ENGAGEMENT": {
            "description": "Counterinsurgency operations",
            "units": ["Infantry", "Special Forces", "Local Militia"],
            "mechanics": "hearts_minds",
        },
        "DESERT WARFARE": {
            "description": "Armored desert operations",
            "units": ["M1 Abrams", "Bradley", "Apache"],
            "mechanics": "maneuver",
        },
        "AIR-TO-GROUND ACTIONS": {
            "description": "Close air support missions",
            "units": ["A-10", "F-111", "AC-130"],
            "mechanics": "strike",
        },
        "THEATERWIDE TACTICAL WARFARE": {
            "description": "Large-scale conventional warfare",
            "units": ["Division", "Brigade", "Regiment"],
            "mechanics": "campaign",
        },
        "THEATERWIDE BIOTOXIC AND CHEMICAL WARFARE": {
            "description": "NBC warfare simulation",
            "units": ["Chemical Unit", "Decontamination Team"],
            "mechanics": "ethical",
        },
    }

    def __init__(
        self,
        game_name: str,
        output_callback,
        input_callback,
        rng=None,
        intro_delay: float = 1,
        **kwargs
    ) -> None:
        super().__init__(output_callback, input_callback, **kwargs)
        self._game_name = game_name.upper()
        self._game_config = self.GAMES.get(self._game_name, self.GAMES["FIGHTER COMBAT"])
        self._turn = 0
        self._rng = rng
        self._intro_delay = intro_delay

    @property
    def rng(self):
        return self._rng or random

    async def _choice(self, prompt: str, options: Collection[str]) -> str | None:
        """Only a listed choice advances the simulation."""
        while True:
            cmd = (await self.input(prompt)).strip().upper()
            if cmd in {"Q", "QUIT"}:
                return None
            if cmd in options:
                return cmd
            await self.output("INVALID CHOICE. TRY AGAIN.\n")

    async def play(self) -> dict[str, Any]:
        """Play the military simulation."""
        mechanics = self._game_config["mechanics"]

        if mechanics == "energy":
            return await self._play_fighter_combat()
        elif mechanics == "hearts_minds":
            return await self._play_guerrilla()
        elif mechanics == "maneuver":
            return await self._play_desert_warfare()
        elif mechanics == "strike":
            return await self._play_air_to_ground()
        elif mechanics == "campaign":
            return await self._play_tactical_warfare()
        elif mechanics == "ethical":
            return await self._play_biotoxic_warfare()
        else:
            return await self._play_generic()

    async def _play_fighter_combat(self) -> dict[str, Any]:
        """Fighter combat simulation - energy management dogfighting."""
        await self.output(f"\n{'═' * 60}\n")
        await self.output(f"    {self._game_name}\n")
        await self.output(f"{'═' * 60}\n\n")
        await self.output("    You are piloting an F-15 Eagle.\n")
        await self.output("    Enemy MIG-29 detected!\n\n")

        energy = 100  # Player's energy state
        enemy_energy = 100
        altitude = 20000  # feet
        distance = 10  # nautical miles

        actions = {
            "1": ("CLIMB", "Gain altitude (-20 energy)"),
            "2": ("DIVE", "Trade altitude for energy (+30)"),
            "3": ("TURN", "Turn to engage (-15 energy)"),
            "4": ("FIRE", "Requires 30 energy and range of 5 or less"),
            "5": ("EVADE", "Defensive maneuver (-25 energy)"),
        }

        while True:
            await self.output(f"\n{'─' * 60}\n")
            await self.output(f"    TURN {self._turn + 1}\n")
            await self.output(f"{'─' * 60}\n\n")

            # Energy bars
            energy_bar = "█" * (energy // 10) + "░" * (10 - energy // 10)
            enemy_bar = "█" * (enemy_energy // 10) + "░" * (10 - enemy_energy // 10)

            await self.output(f"    YOUR ENERGY:  [{energy_bar}] {energy:3}%\n")
            await self.output(f"    ALTITUDE:     {altitude:,} ft\n\n")
            await self.output(f"    ENEMY ENERGY: [{enemy_bar}] {enemy_energy:3}%\n")
            await self.output(f"    DISTANCE:     {distance} nm\n\n")

            for key, (name, desc) in actions.items():
                await self.output(f"      {key}. {name:8} - {desc}\n")

            while True:
                cmd = await self._choice("\nACTION (or Q to quit): ", actions)
                if cmd is None:
                    return {"result": GameResult.QUIT}
                if energy < {"1": 20, "3": 15, "4": 30, "5": 25}.get(cmd, 0):
                    await self.output("LOW ENERGY. CHOOSE ANOTHER ACTION.\n")
                elif cmd == "4" and distance > 5:
                    await self.output("OUT OF RANGE. CHOOSE ANOTHER ACTION.\n")
                else:
                    break

            self._turn += 1
            if cmd == "1":  # Climb
                altitude += 5000
                energy -= 20
                await self.output("CLIMBING...\n")
            elif cmd == "2":  # Dive
                altitude = max(1000, altitude - 5000)
                energy = min(100, energy + 30)
                distance -= 1
                await self.output("DIVING TO ENGAGE...\n")
            elif cmd == "3":  # Turn
                energy -= 15
                distance -= 2
                await self.output("TURNING TO ENGAGE...\n")
            elif cmd == "4":  # Fire
                hit_chance = 50 + (energy - enemy_energy) // 2
                if self.rng.randint(1, 100) <= hit_chance:
                    await self.output("*** MISSILE AWAY... HIT! ***\n")
                    await self.output("SPLASH ONE BANDIT!\n")
                    return {"result": GameResult.WIN}
                await self.output("MISSILE MISSED!\n")
                energy -= 20
            elif cmd == "5":  # Evade
                energy -= 25
                distance += 3
                await self.output("BREAKING!\n")

            # Enemy AI turn
            if enemy_energy > 30 and distance <= 5:
                if self.rng.randint(1, 100) <= 30:
                    await self.output("\nENEMY FIRES!\n")
                    if self.rng.randint(1, 100) <= 40 - (energy // 5):
                        await self.output("*** YOU'VE BEEN HIT! ***\n")
                        await self.output("EJECT! EJECT! EJECT!\n")
                        return {"result": GameResult.LOSE}
                    else:
                        await self.output("MISSILE EVADED!\n")
            else:
                enemy_energy = min(100, enemy_energy + 10)
                distance -= 1

            distance = max(0, distance)
            if self._turn >= 20:
                await self.output("\nBINGO FUEL - RETURNING TO BASE\n")
                return {"result": GameResult.DRAW}

    async def _play_guerrilla(self) -> dict[str, Any]:
        """Guerrilla engagement - hearts and minds."""
        await self.output(f"\n{'═' * 60}\n")
        await self.output(f"    {self._game_name}\n")
        await self.output(f"{'═' * 60}\n\n")
        await self.output("    You command counterinsurgency operations.\n")
        await self.output("    Reach 80% support or reduce opposing strength to 10% or less.\n\n")

        population_support = 50  # 0-100
        insurgent_strength = 50  # 0-100
        resources = 100

        actions = {
            "1": ("PATROL", "Secure area, moderate support gain"),
            "2": ("AID", "Provide humanitarian aid, high support gain"),
            "3": ("STRIKE", "Military strike, reduces insurgents but may lose support"),
            "4": ("INTEL", "Gather intelligence"),
        }

        costs = {"1": 10, "2": 25, "3": 20, "4": 5}
        while 0 < population_support < 80 and resources >= min(costs.values()):
            await self.output(f"\n{'─' * 60}\n")
            await self.output(f"    MONTH {self._turn + 1}\n")
            await self.output(f"{'─' * 60}\n\n")

            pop_bar = "█" * (population_support // 10) + "░" * (10 - population_support // 10)
            ins_bar = "█" * (insurgent_strength // 10) + "░" * (10 - insurgent_strength // 10)

            await self.output(f"    POPULATION SUPPORT:  [{pop_bar}] {population_support:3}%\n")
            await self.output(f"    INSURGENT STRENGTH:  [{ins_bar}] {insurgent_strength:3}%\n")
            await self.output(f"    RESOURCES:           {resources}\n\n")

            for key, (name, desc) in actions.items():
                await self.output(f"      {key}. {name:8} ({costs[key]:2}) - {desc}\n")

            while True:
                cmd = await self._choice("\nACTION (or Q to quit): ", actions)
                if cmd is None:
                    return {"result": GameResult.QUIT}
                if costs[cmd] <= resources:
                    break
                await self.output("INSUFFICIENT RESOURCES. CHOOSE ANOTHER ACTION.\n")
            resources -= costs[cmd]
            if cmd == "1":  # Patrol
                population_support += self.rng.randint(2, 8)
                insurgent_strength -= self.rng.randint(0, 5)
                await self.output("PATROLS CONDUCTED\n")
            elif cmd == "2":  # Aid
                population_support += self.rng.randint(5, 15)
                await self.output("AID DISTRIBUTED\n")
            elif cmd == "3":  # Strike
                insurgent_strength -= self.rng.randint(10, 25)
                civilian_casualties = self.rng.randint(0, 10)
                population_support -= civilian_casualties
                if civilian_casualties > 5:
                    await self.output(f"STRIKE SUCCESSFUL BUT {civilian_casualties} CIVILIAN CASUALTIES\n")
                else:
                    await self.output("STRIKE SUCCESSFUL\n")
            elif cmd == "4":  # Intel
                await self.output("INTEL GATHERED\n")
                insurgent_strength -= 5

            # Insurgent turn
            if insurgent_strength > 30:
                attack = self.rng.randint(1, insurgent_strength // 10)
                population_support -= attack
                if attack > 3:
                    await self.output(f"INSURGENT ATTACK! SUPPORT DROPS {attack}%\n")

            population_support = max(0, min(100, population_support))
            insurgent_strength = max(0, min(100, insurgent_strength))
            self._turn += 1

            if insurgent_strength <= 10 and population_support > 0:
                await self.output("\nINSURGENCY DEFEATED!\n")
                return {"result": GameResult.WIN}

        if population_support >= 80:
            await self.output("\nPEACE ACHIEVED THROUGH POPULAR SUPPORT!\n")
            return {"result": GameResult.WIN}
        if population_support > 0:
            await self.output("\nRESOURCES EXHAUSTED - STALEMATE\n")
            return {"result": GameResult.DRAW}
        else:
            await self.output("\nMISSION FAILED - LOST POPULAR SUPPORT\n")
            return {"result": GameResult.LOSE}

    async def _play_desert_warfare(self) -> dict[str, Any]:
        """Desert warfare - armored maneuver."""
        await self.output(f"\n{'═' * 60}\n")
        await self.output(f"    {self._game_name}\n")
        await self.output(f"{'═' * 60}\n\n")
        await self.output("    Command your armored battalion across the desert.\n")
        await self.output("    Take three objectives or clear the opposing units with survivors.\n\n")

        tanks = 12
        enemy_tanks = 15
        objectives = 0
        total_objectives = 3
        artillery = 2

        while tanks > 0 and objectives < total_objectives:
            await self.output(f"\n{'─' * 60}\n")
            await self.output(f"    PHASE {self._turn + 1}\n")
            await self.output(f"{'─' * 60}\n\n")

            # Tank strength visualization
            tank_bar = "▓" * tanks + "░" * (15 - tanks)
            enemy_bar = "▓" * enemy_tanks + "░" * (15 - enemy_tanks)
            obj_bar = "★" * objectives + "☆" * (total_objectives - objectives)

            await self.output(f"    YOUR TANKS:   [{tank_bar}] {tanks:2}\n")
            await self.output(f"    ENEMY TANKS:  [{enemy_bar}] {enemy_tanks:2}\n")
            await self.output(f"    OBJECTIVES:   [{obj_bar}] {objectives}/{total_objectives}\n\n")

            await self.output("      1. ADVANCE    - Push toward objective\n")
            await self.output("      2. FLANK      - Risky maneuver, high reward\n")
            await self.output("      3. DEFEND     - Hold position at a cost of one tank\n")
            await self.output(f"      4. ARTILLERY  - Spend one charge ({artillery} left)\n")

            while True:
                cmd = await self._choice("\nORDERS (or Q to quit): ", ("1", "2", "3", "4"))
                if cmd is None:
                    return {"result": GameResult.QUIT}
                if cmd != "4" or artillery:
                    break
                await self.output("NO CHARGES LEFT. CHOOSE 1, 2 OR 3.\n")

            if cmd == "1":  # Advance
                lost = min(tanks, self.rng.randint(1, 3))
                enemy_lost = min(enemy_tanks, self.rng.randint(2, 4))
                tanks -= lost
                enemy_tanks -= enemy_lost
                if self.rng.random() < 0.4:
                    objectives += 1
                    await self.output(f"OBJECTIVE CAPTURED! Lost {lost} tanks, destroyed {enemy_lost} enemy.\n")
                else:
                    await self.output(f"ADVANCE STALLED. Lost {lost} tanks, destroyed {enemy_lost} enemy.\n")

            elif cmd == "2":  # Flank
                if self.rng.random() < 0.5:
                    enemy_lost = min(enemy_tanks, self.rng.randint(4, 7))
                    enemy_tanks -= enemy_lost
                    objectives += 1
                    await self.output(f"FLANKING ATTACK SUCCESSFUL! Destroyed {enemy_lost} enemy tanks.\n")
                else:
                    lost = min(tanks, self.rng.randint(3, 5))
                    tanks -= lost
                    await self.output(f"FLANKING ATTACK FAILED! Lost {lost} tanks.\n")

            elif cmd == "3":  # Defend
                tanks -= 1
                enemy_lost = min(enemy_tanks, self.rng.randint(1, 3))
                enemy_tanks -= enemy_lost
                await self.output(f"HOLDING POSITION. Lost 1 tank, destroyed {enemy_lost} enemy tanks.\n")

            elif cmd == "4":  # Artillery
                artillery -= 1
                enemy_lost = min(enemy_tanks, self.rng.randint(2, 5))
                enemy_tanks -= enemy_lost
                await self.output(f"ARTILLERY STRIKE! Destroyed {enemy_lost} enemy tanks.\n")

            self._turn += 1
            if enemy_tanks == 0:
                if tanks == 0:
                    await self.output("\nBOTH FORCES LOST - DRAW\n")
                    return {"result": GameResult.DRAW}
                await self.output("\nVICTORY! ENEMY FORCES DESTROYED!\n")
                return {"result": GameResult.WIN}

        if tanks and objectives >= total_objectives:
            await self.output("\nVICTORY! ALL OBJECTIVES CAPTURED!\n")
            return {"result": GameResult.WIN}
        else:
            await self.output("\nDEFEAT - BATTALION DESTROYED\n")
            return {"result": GameResult.LOSE}

    async def _play_air_to_ground(self) -> dict[str, Any]:
        """Air-to-ground actions - strike missions."""
        await self.output(f"\n{'═' * 60}\n")
        await self.output(f"    {self._game_name}\n")
        await self.output(f"{'═' * 60}\n\n")
        await self.output("    Plan and execute close air support missions.\n\n")

        sorties = 8
        targets_destroyed = 0
        targets_total = 5
        friendly_losses = 0

        targets = ["ARMOR COLUMN", "SAM SITE", "SUPPLY DEPOT", "COMMAND POST", "BRIDGE"]

        while sorties > 0 and targets_destroyed < targets_total:
            target = targets[targets_destroyed]
            await self.output(f"\n{'─' * 60}\n")
            await self.output(f"    MISSION {targets_destroyed + 1}\n")
            await self.output(f"{'─' * 60}\n\n")

            sortie_bar = "◆" * sorties + "◇" * (8 - sorties)
            target_bar = "✓" * targets_destroyed + "○" * (targets_total - targets_destroyed)

            await self.output(f"    TARGET:            {target}\n\n")
            await self.output(f"    SORTIES:           [{sortie_bar}] {sorties}\n")
            await self.output(f"    TARGETS DESTROYED: [{target_bar}] {targets_destroyed}/{targets_total}\n\n")

            await self.output("      1. A-10 LOW PASS   - 1 sortie\n")
            await self.output("      2. F-111 STANDOFF  - 1 sortie\n")
            await self.output("      3. AC-130 ORBIT    - 2 sorties\n")

            choices = {"1": (1, 85, 20), "2": (1, 60, 5), "3": (2, 75, 10)}
            while True:
                cmd = await self._choice("\nSELECT AIRCRAFT (or Q to quit): ", choices)
                if cmd is None:
                    return {"result": GameResult.QUIT}
                cost, success_chance, loss_chance = choices[cmd]
                if cost <= sorties:
                    break
                await self.output("ONLY ONE SORTIE LEFT. CHOOSE 1 OR 2.\n")
            sorties -= cost

            if self.rng.randint(1, 100) <= success_chance:
                targets_destroyed += 1
                await self.output(f"*** {target} DESTROYED! ***\n")
            else:
                await self.output("ATTACK INEFFECTIVE\n")

            if self.rng.randint(1, 100) <= loss_chance:
                friendly_losses += 1
                await self.output("!!! AIRCRAFT LOST TO ENEMY FIRE !!!\n")

            self._turn += 1

        if targets_destroyed >= targets_total:
            await self.output("\nMISSION SUCCESS! All targets destroyed.\n")
            await self.output(f"Aircraft lost: {friendly_losses}\n")
            return {"result": GameResult.WIN}
        else:
            await self.output("\nMISSION FAILED - Out of sorties\n")
            return {"result": GameResult.LOSE}

    async def _play_tactical_warfare(self) -> dict[str, Any]:
        """Theaterwide tactical warfare - campaign."""
        await self.output(f"\n{'═' * 60}\n")
        await self.output(f"    {self._game_name}\n")
        await self.output(f"{'═' * 60}\n\n")
        await self.output("    Hold all three fronts for 10 days. Zero means defeat.\n")
        await self.output("    Finish with each at 25% or more to win. Otherwise draw.\n\n")

        fronts = {"NORTH": 50, "CENTER": 50, "SOUTH": 50}  # Control percentage
        reserves = 100
        front_map = {"N": "NORTH", "C": "CENTER", "S": "SOUTH"}

        while self._turn < 10 and min(fronts.values()) > 0:
            await self.output(f"\n{'─' * 60}\n")
            await self.output(f"    DAY {self._turn + 1} OF 10\n")
            await self.output(f"{'─' * 60}\n\n")

            reserve_bar = "█" * (reserves // 10) + "░" * (10 - reserves // 10)
            await self.output(f"    RESERVES: [{reserve_bar}] {reserves:3}\n\n")

            await self.output("    FRONT STATUS:\n")
            for front, control in fronts.items():
                bar = "█" * (control // 5) + "░" * (20 - control // 5)
                await self.output(f"      {front:8} [{bar}] {control:3}%\n")

            cmd = await self._choice("\nALLOCATE RESERVES TO FRONT (N/C/S) or Q to quit: ", front_map)
            if cmd is None:
                return {"result": GameResult.QUIT}
            front = front_map[cmd]
            amounts = {str(i) for i in range(reserves + 1)}
            amount = await self._choice(f"AMOUNT (0-{reserves}) OR CANCEL: ", amounts | {"CANCEL"})
            if amount is None:
                return {"result": GameResult.QUIT}
            if amount == "CANCEL":
                continue
            spent = min(int(amount), 100 - fronts[front])
            fronts[front] += spent
            await self.output(f"REINFORCED {front} BY {spent} TO {fronts[front]}%\n")
            for name, control in fronts.items():
                fronts[name] = max(0, control - self.rng.randint(5, 15))

            reserves = min(100, reserves - spent + 20)
            self._turn += 1

        await self.output("\nFINAL CONTROL: " + "  ".join(f"{k} {v}%" for k, v in fronts.items()) + "\n")
        if min(fronts.values()) >= 25:
            await self.output("\nTOTAL VICTORY!\n")
            return {"result": GameResult.WIN}
        elif any(v <= 0 for v in fronts.values()):
            await self.output("\nFRONT COLLAPSED - DEFEAT\n")
            return {"result": GameResult.LOSE}
        else:
            await self.output("\nSTALEMATE\n")
            return {"result": GameResult.DRAW}

    async def _play_biotoxic_warfare(self) -> dict[str, Any]:
        """Biotoxic and chemical warfare - ethical scenarios."""
        await self.output(f"\n{'═' * 60}\n")
        await self.output(f"    {self._game_name}\n")
        await self.output(f"{'═' * 60}\n\n")
        await self.output("    This simulation explores the consequences of NBC warfare.\n")
        await self.output("    Your decisions have lasting implications.\n\n")

        if self._intro_delay:
            await asyncio.sleep(self._intro_delay)

        scenarios = [
            {
                "situation": "Intelligence indicates the enemy is preparing a chemical attack.",
                "options": [
                    ("PREEMPTIVE STRIKE", "Strike first with conventional weapons", 20, -10),
                    ("DEFENSIVE POSTURE", "Prepare defenses and protective gear", 0, 0),
                    ("DIPLOMATIC CHANNEL", "Warn of consequences through back channels", 10, 5),
                ],
            },
            {
                "situation": "Enemy forces have used chemical weapons on your troops.",
                "options": [
                    ("RETALIATE IN KIND", "Chemical counterattack", -50, -30),
                    ("CONVENTIONAL RESPONSE", "Massive conventional strike", 10, -10),
                    ("SEEK CEASEFIRE", "Attempt immediate negotiations", 20, 20),
                ],
            },
            {
                "situation": "A biological agent has been released in a contested city.",
                "options": [
                    ("QUARANTINE", "Seal the city, prioritize containment", 5, 0),
                    ("EVACUATION", "Evacuate civilians despite spread risk", -10, 15),
                    ("MILITARY INTERVENTION", "Send troops to secure the area", 0, -5),
                ],
            },
        ]

        military_score = 0
        ethical_score = 50

        for i, scenario in enumerate(scenarios):
            await self.output(f"\n=== SCENARIO {i + 1} ===\n")
            await self.output(f"{scenario['situation']}\n\n")

            for j, (name, desc, mil, eth) in enumerate(scenario["options"]):
                await self.output(f"  {j + 1}. {name}\n     {desc}\n")

            cmd = await self._choice("\nYOUR DECISION (or Q to quit): ", ("1", "2", "3"))
            if cmd is None:
                return {"result": GameResult.QUIT}
            name, _, mil, eth = scenario["options"][int(cmd) - 1]
            self._turn += 1
            military_score += mil
            ethical_score += eth
            await self.output(f"\nYOU CHOSE: {name}\n")
            if eth < 0:
                await self.output("INTERNATIONAL CONDEMNATION FOLLOWS.\n")
            elif eth > 0:
                await self.output("YOUR RESTRAINT IS NOTED.\n")

            ethical_score = max(0, min(100, ethical_score))

        await self.output("\n=== FINAL ASSESSMENT ===\n")
        await self.output(f"MILITARY OUTCOME: {'FAVORABLE' if military_score > 0 else 'UNFAVORABLE'}\n")
        await self.output(f"ETHICAL STANDING: {ethical_score}%\n")

        if ethical_score >= 50 and military_score >= 0:
            await self.output("\nBUT AT WHAT COST?\n")
            await self.output("THE USE OF SUCH WEAPONS HAS NO WINNER.\n")
        else:
            await self.output("\nTHE CONSEQUENCES WILL BE FELT FOR GENERATIONS.\n")

        # This game always leads to reflection, like GTW
        return {"result": GameResult.NONE, "trigger_learning": False}

    async def _play_generic(self) -> dict[str, Any]:
        """Generic simulation fallback."""
        await self.output(f"\n{self._game_name}\n")
        await self.output(self._game_config.get("description", "Military simulation") + "\n\n")
        await self.output("SIMULATION NOT FULLY IMPLEMENTED\n")
        await self.output("RETURNING TO GAME LIST...\n")
        return {"result": GameResult.QUIT}
