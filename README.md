# NEAT-Mech-Dash

A side-scrolling runner built with Pygame, plus an AI that learns to play it using NEAT (NeuroEvolution of Augmenting Topologies).

Jump over the ground mechs and stay down to let the flying enemies pass overhead. The longer you survive, the faster the game gets. The game is intentionally difficult at the beginning to get the AI to require more generations.

## Setup

Requires Python 3. Run all commands from the project folder.

1: Create a virtual environment

```bash
python3 -m venv .venv
```

On Windows, use `py -m venv .venv`.

2: Activate it

```bash
# macOS / Linux
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

3: Install the requirements

```bash
pip install -r requirements.txt
```

Activate the environment again each time you open a new terminal. Type `deactivate` to leave it.

## Play the game

```bash
python game.py
```

Press **SPACE** to start and to jump. You score one point for every second you survive.

## Train the AI

A trained player is included in `best_genome.pkl`, so you can run `python train.py watch` without training first.

| Command | What it does |
| --- | --- |
| `python train.py` | Train while watching. Press **F** to toggle fast mode |
| `python train.py instant` | Train with no window or drawing. Press **Ctrl+C** to stop |
| `python train.py watch` | Watch the best saved player and print its network connections |

The best genome is saved to `best_genome.pkl`, and each new training run overwrites it. Only load pickle files you created or trust.

## How the AI works

Each generation, every genome controls its own player, and all of them face the same obstacles. Fitness is the number of seconds survived.

Inputs

| Node | Input |
| --- | --- |
| `-1` | Distance to the next obstacle |
| `-2` | Whether that obstacle is flying |
| `-3` | Current game speed |

Output

| Node | Output |
| --- | --- |
| `0` | Jump if above 0.5 (only works on the ground) |

## Project structure

```text
game.py            Playable game and shared game rules
train.py           NEAT training and replay
config-neat.ini    NEAT settings
requirements.txt   Python packages to install
best_genome.pkl    Saved best AI player
images/            Sprites and backgrounds
font/              Game font
```

## Changing the difficulty

The speed and spawn settings are at the top of `game.py`, and `train.py` reads them from there.

The jump strength, spawning logic and physics are written separately in both files. If you change them in `game.py`, change `train.py` to match, then retrain.

## References

1. PyGame Documentation: <https://www.pygame.org/docs/>
2. PyGame YouTube Tutorial: <https://www.youtube.com/watch?v=AY9MnQ4x3zk>
3. NEAT Python Documentation: <https://neat-python.readthedocs.io/en/latest/quickstart.html#minimal-example>
4. NEAT Example Walkthrough: <https://neat-python.readthedocs.io/en/latest/xor_example.html>
5. NEAT Configuration Essentials: <https://neat-python.readthedocs.io/en/latest/config_essentials.html>
