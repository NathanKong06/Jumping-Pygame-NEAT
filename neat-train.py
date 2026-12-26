# python neat-train.py          train while watching (press F to toggle fast mode)
# python neat-train.py instant  train with no window or drawing
# python neat-train.py watch    replay the best AI from the last training run
import os
import pickle
import sys
from random import randint

import neat
import pygame

import game

CONFIG_FILE = "config-neat.ini"
BEST_FILE = "best_genome.pkl"
MAX_GENERATIONS = 50
MAX_FRAMES = 300 * game.FPS # Matches game.py 
FAST_SPEED = 10

fast_mode = False # Fast mode draws every 10th frame, so it plays at 10x speed
instant_mode = False # Instantly train without drawing anything

class Runner:
    def __init__(self, genome, config, images):
        self.genome = genome
        # Create a neural network from this genome
        self.network = neat.nn.FeedForwardNetwork.create(genome, config)

        # Same starting position, physics values and hitbox as the player in game.py
        width, height = images["walk"][0].get_size()
        self.rect = pygame.Rect(0, 0, width - 10, height)
        self.rect.midbottom = (100, game.GROUND_HEIGHT)
        self.velocity = 0
        self.walk_index = 0 

        body = images["walk"][0].get_bounding_rect(min_alpha = 128)
        self.hitbox = pygame.Rect(0, 0, body.width - 20, body.height - 6)
        self.hitbox.midbottom = self.rect.midbottom

def load_images():
    # Settings match game.py for scaling and general settings
    def load(path, shrink):
        image = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(image, (image.get_width() // shrink, image.get_height() // shrink))

    images = {
        "sky": pygame.image.load("images/Sky.jpeg").convert(),
        "ground": pygame.image.load("images/Ground.jpeg").convert(),
        "mech": [load("images/mech_enemy/mech_enemy2.png", 4), load("images/mech_enemy/mech_enemy1.png", 4)],
        "flying": [load("images/flying_enemy/flying_enemy1.png", 4), load("images/flying_enemy/flying_enemy2.png", 4)],
        "walk": [load("images/player/player_walk1.png", 7), load("images/player/player_walk2.png", 7)],
        "jump": load("images/player/player_jump.png", 5),
    }
    images["bounds"] = {sprite: sprite.get_bounding_rect(min_alpha = 128) for sprite in images["walk"] + [images["jump"]]}
    return images

# Scaled inputs (0 to 1), -1 = distance, -2 = is_flying, -3 = speed  
def get_inputs(runner, obstacles, speed):
    distance = game.WIDTH # Used when there is nothing ahead
    is_flying = 0
    for kind, rect in obstacles:
        hitbox = game.get_mech_hitbox(rect) if kind == "mech" else game.get_flying_hitbox(rect)
        gap = hitbox.left - runner.hitbox.right # Pixels between player and obstacle
        if hitbox.right > runner.hitbox.left and gap < distance: # Skip obstacles already behind the player, keep the closest of the rest
            distance = gap
            is_flying = 1 if kind == "flying" else 0

    # Dividing keeps the values small, so no input dominates just for being large
    return (distance / game.WIDTH, is_flying, speed / game.MAX_SPEED)

def play(runners, images, title):
    global fast_mode
    screen = pygame.display.get_surface()
    hidden = pygame.Surface((1, 1))
    clock = pygame.time.Clock()
    font = pygame.font.Font("font/Pixeltype.ttf", 50)

    # State shared by all runners, so every genome faces the same course
    obstacles = []
    frame = 0 # Frames since this generation started
    speed = game.START_SPEED
    next_spawn = game.START_SPAWN_INTERVAL

    # One pass per frame, until everyone has failed or the time limit is reached
    while runners and frame < MAX_FRAMES:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_f: # F for toggling fast mode
                fast_mode = not fast_mode

        frame += 1
        show = not instant_mode and (not fast_mode or frame % FAST_SPEED == 0)
        target = screen if show else hidden
        if show:
            target.blit(images["sky"], (0, 0))
            target.blit(images["ground"], (0, game.GROUND_HEIGHT))

        # Current animation frame of each enemy
        mech = images["mech"][(frame // game.MECH_ANIMATION_INTERVAL) % 2]
        flying = images["flying"][(frame // game.FLYING_ANIMATION_INTERVAL) % 2]

        # Each network decides whether to jump. Output above 0.5 means "jump". activate() multiplies the inputs by the connection weights, adds each
        # node's bias and squashes the result to 0-1 (sigmoid). It returns a list with one value per output; we have one output, so we take item [0]
        for runner in runners:
            output = runner.network.activate(get_inputs(runner, obstacles, speed))[0]
            if output > 0.5 and runner.rect.bottom >= game.GROUND_HEIGHT:
                runner.velocity = -23 # Same as game.py

        # Same rules as game.py for speed and spawning
        speed = min(game.START_SPEED + frame // game.SPEED_UP_EVERY, game.MAX_SPEED)
        if frame >= next_spawn:
            next_spawn = frame + max(game.START_SPAWN_INTERVAL - (speed - game.START_SPEED) * 2, game.MIN_SPAWN_INTERVAL) + randint(0, 40)
            x = randint(game.WIDTH - 100, game.WIDTH + 100)
            if randint(0, 2):
                obstacles.append(("mech", mech.get_rect(topleft = (x, game.GROUND_HEIGHT - mech.get_height() + 60))))
            else:
                obstacles.append(("flying", flying.get_rect(topleft = (x, game.GROUND_HEIGHT - flying.get_height() - 150))))

        for runner in runners:
            runner.velocity += 1
            runner.rect.y += runner.velocity
            if runner.rect.bottom >= game.GROUND_HEIGHT:
                runner.rect.bottom = game.GROUND_HEIGHT
                runner.velocity = 0

            sprite, runner.walk_index = game.player_animation(runner.rect, runner.walk_index, images["walk"], images["jump"])
            sprite_rect = sprite.get_rect(midbottom = runner.rect.midbottom)
            target.blit(sprite, sprite_rect)
            runner.hitbox.midbottom = images["bounds"][sprite].move(sprite_rect.topleft).midbottom

        obstacles = game.obstacle_movement(obstacles, target, {"mech": mech, "flying": flying}, speed)

        for runner in runners:
            runner.genome.fitness = frame / game.FPS

        # Remove the players that crashed
        runners = [runner for runner in runners if game.collisions(runner.hitbox, obstacles)]

        if show:
            info = f"{title}   Alive: {len(runners)}   Score: {frame // game.FPS}   Speed: {speed}"
            if fast_mode:
                info += f"  FAST x{FAST_SPEED}"
            screen.blit(font.render(info, False, (111, 196, 169)), (10, 10))
            pygame.display.update()
            clock.tick(game.FPS)


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    global instant_mode
    instant_mode = len(sys.argv) > 1 and sys.argv[1] == "instant"
    if instant_mode:
        os.environ["SDL_VIDEODRIVER"] = "dummy" # pygame runs without opening a window
    config = neat.Config(neat.DefaultGenome, neat.DefaultReproduction, neat.DefaultSpeciesSet, neat.DefaultStagnation, CONFIG_FILE)

    pygame.init()
    pygame.display.set_mode((game.WIDTH, game.HEIGHT))
    pygame.display.set_caption(game.GAME_NAME + " - AI")
    images = load_images()

    # Watch mode: load the saved genome and let it play alone, without any training
    if len(sys.argv) > 1 and sys.argv[1] == "watch":
        with open(BEST_FILE, "rb") as file:
            best = pickle.load(file)
        # Print the winner's connections: from node -> to node, and the weight. Negative numbers are inputs, 0 is the output, others are hidden nodes
        for (source, target), connection in best.connections.items():
            if connection.enabled:
                print(source, "->", target, round(connection.weight, 2))
        play([Runner(best, config, images)], images, "Best AI")
        return

    # Training mode, a new population starts from random genomes every time
    population = neat.Population(config)
    population.add_reporter(neat.StdOutReporter(True))
    generation = 0
    best_so_far = 0

    # NEAT calls this every generation; its job is to set genome.fitness for all of them where "genomes" is a list of (id, genome) pairs
    def eval_genomes(genomes, config):
        # nonlocal lets this inner function update the two counters above
        nonlocal generation, best_so_far
        generation += 1
        runners = [Runner(genome, config, images) for _, genome in genomes]
        play(runners, images, f"Gen: {generation}")

        # Save the best AI so far
        best = max((genome for _, genome in genomes), key = lambda genome: genome.fitness)
        if best.fitness > best_so_far:
            best_so_far = best.fitness
            with open(BEST_FILE, "wb") as file:
                pickle.dump(best, file)

    # Hand control to NEAT. We pass the function itself, and NEAT calls it
    population.run(eval_genomes, MAX_GENERATIONS)

if __name__ == "__main__":
    main()
