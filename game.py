import pygame
from sys import exit
from random import randint

HEIGHT = 720
WIDTH = 1280
GROUND_HEIGHT = 600
GAME_NAME = "NEAT Mech Dash"
FPS = 60

START_SPEED = 10 # Pixels an obstacle moves per frame at the start of a run
MAX_SPEED = 40 # Speed stops increasing here
SPEED_UP_EVERY = 6 * FPS # Gain 1 speed every 6 seconds (top speed after 3 minutes)
START_SPAWN_INTERVAL = 90 # Frames between obstacles at the start (1.5 seconds)
MIN_SPAWN_INTERVAL = 60 # Never shorter than this, since a jump lasts about 50 frames
PLAYER_GRAVITY = -23 # This is the intial jump velocity, this is extremely difficult on purpose to make the game extremely challenging

# How many frames each enemy animation frame stays on screen
MECH_ANIMATION_INTERVAL = 24 # 0.4 seconds
FLYING_ANIMATION_INTERVAL = 21 # 0.35 seconds

# Draws the score in the top-left corner and returns it
def display_score(screen: pygame.Surface, font: pygame.font.Font, frame_count: int) -> int:
    score = frame_count // FPS # One point per second at 60 FPS
    score_surface = font.render(f"Score: {score}", False, (64, 64, 64))
    score_rectangle = score_surface.get_rect(topleft = (10, 10))
    screen.blit(score_surface, score_rectangle)
    return score

# Moves every obstacle left, draws it, and drops the ones that are off screen
# Each obstacle is a (kind, rectangle) pair, where kind is "mech" or "flying"
def obstacle_movement(obstacle_list: list[tuple[str, pygame.Rect]], screen: pygame.Surface, obstacle_images: dict[str, pygame.Surface], speed: int) -> list[tuple[str, pygame.Rect]]:
    for kind, obstacle_rectangle in obstacle_list:
        obstacle_rectangle.x -= speed # Move the obstacles to the left
        screen.blit(obstacle_images[kind], obstacle_rectangle)

    return [(kind, rect) for kind, rect in obstacle_list if rect.x > -300] # Remove obstacles that have moved off the screen

# Hitbox modification for collision accuracy
def get_mech_hitbox(rect: pygame.Rect) -> pygame.Rect:
    top = rect.centery - 72
    return pygame.Rect(rect.x + 30, top, rect.width - 60, rect.bottom - 60 - top)

def get_flying_hitbox(rect: pygame.Rect) -> pygame.Rect:
    return rect.inflate(-40, -40)

# Returns False if the player hit anything (game over), True if still alive
def collisions(player_hitbox: pygame.Rect, obstacle_list: list[tuple[str, pygame.Rect]]) -> bool:
    for kind, obstacle_rectangle in obstacle_list:
        if kind == "mech":
            obstacle_hitbox = get_mech_hitbox(obstacle_rectangle)
        else:
            obstacle_hitbox = get_flying_hitbox(obstacle_rectangle)

        if player_hitbox.colliderect(obstacle_hitbox):
            return False
    return True

# Chooses which player image to show. player_index counts up slowly, and its whole-number part (0 or 1) picks the walking frame
def player_animation(player_rectangle: pygame.Rect, player_index: float, player_walk: list[pygame.Surface], player_scaled_jump: pygame.Surface) -> tuple[pygame.Surface, float]:
    if player_rectangle.bottom < GROUND_HEIGHT: # Jumping
        player = player_scaled_jump
    else: # Walking
        player_index += 0.075 # Increment the index by a fraction to slow down the animation speed
        if player_index >= len(player_walk):
            player_index = 0
        player = player_walk[int(player_index)]
    return player, player_index
       
# Sets up the game, then runs the main loop until the window is closed
def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption(GAME_NAME)
    clock = pygame.time.Clock()
    font = pygame.font.Font("font/Pixeltype.ttf", 50)
    game_active = False # False on the title and game over screens
    frame_count = 0 # Frames survived in the current run
    next_spawn_frame = START_SPAWN_INTERVAL # Frame when the next obstacle appears
    score = 0
   
    # Background images, convert() makes them faster to draw
    sky = pygame.image.load("images/Sky.jpeg").convert()
    ground = pygame.image.load("images/Ground.jpeg").convert()

    # Obstacles: load each animation frame and shrink it to a quarter size, convert_alpha() keeps the transparent background
    mech_enemy_1 = pygame.image.load("images/mech_enemy/mech_enemy2.png").convert_alpha()
    mech_enemy_scaled_1 = pygame.transform.scale(mech_enemy_1, (mech_enemy_1.get_width() // 4, mech_enemy_1.get_height() // 4))
    mech_enemy_2 = pygame.image.load("images/mech_enemy/mech_enemy1.png").convert_alpha()
    mech_enemy_scaled_2 = pygame.transform.scale(mech_enemy_2, (mech_enemy_2.get_width() // 4, mech_enemy_2.get_height() // 4))
    mech_enemy_frames = [mech_enemy_scaled_1, mech_enemy_scaled_2]

    flying_enemy_1 = pygame.image.load("images/flying_enemy/flying_enemy1.png").convert_alpha()
    flying_enemy_scaled_1 = pygame.transform.scale(flying_enemy_1, (flying_enemy_1.get_width() // 4, flying_enemy_1.get_height() // 4))
    flying_enemy_2 = pygame.image.load("images/flying_enemy/flying_enemy2.png").convert_alpha()
    flying_enemy_scaled_2 = pygame.transform.scale(flying_enemy_2, (flying_enemy_2.get_width() // 4, flying_enemy_2.get_height() // 4))
    flying_enemy_frames = [flying_enemy_scaled_1, flying_enemy_scaled_2]
   
    # All obstacles currently in play
    obstacle_rect_list = []

    # Player images: two walking frames and one jumping frame
    player_index = 0
    player_walk_1 = pygame.image.load("images/player/player_walk1.png").convert_alpha()
    player_scaled_1 = pygame.transform.scale(player_walk_1, (player_walk_1.get_width() // 7, player_walk_1.get_height() // 7))
    player_walk_2 = pygame.image.load("images/player/player_walk2.png").convert_alpha()
    player_scaled_2 = pygame.transform.scale(player_walk_2, (player_walk_2.get_width() // 7, player_walk_2.get_height() // 7))
    player_jump = pygame.image.load("images/player/player_jump.png").convert_alpha()
    player_scaled_jump = pygame.transform.scale(player_jump, (player_jump.get_width() // 5, player_jump.get_height() // 5))
   
    player_walk = [player_scaled_1, player_scaled_2]

    # player_rectangle tracks where the player is and is used for jumping.
    player = player_walk[player_index]
    player_rectangle = player.get_rect(topleft = (100, GROUND_HEIGHT - player.get_height() + 10))
    player_rectangle.width -= 10

    player_gravity = 0 # Vertical velocity: negative = rising, positive = falling

    # Intro / Game over screen
    player_stand = pygame.image.load("images/player/player_stand.png").convert_alpha()
    player_stand_scaled = pygame.transform.scale(player_stand, (player_stand.get_width() // 5, player_stand.get_height() // 5))
    player_stand_scaled = pygame.transform.rotozoom(player_stand_scaled, 0, 1.5) # Scale up the player stand image by 1.5 times
    player_stand_rectangle = player_stand_scaled.get_rect(center = (WIDTH/2, HEIGHT/2))

    # Text for the title and game over screens
    game_name = font.render(GAME_NAME, False, (111, 196, 169))
    game_name_rectangle = game_name.get_rect(center = (WIDTH/2, HEIGHT/2 - 200))

    game_message = font.render("Press SPACE to run", False, (111, 196, 169))
    game_message_rectangle = game_message.get_rect(center = (WIDTH/2, HEIGHT/2 + 250))

    # The hitbox keeps one size for every pose, so animation can't change collisions
    body = player_scaled_1.get_bounding_rect(min_alpha = 128) # Ignore faint pixels
    player_hitbox = pygame.Rect(0, 0, body.width - 20, body.height - 6)

    # Main loop: one pass per frame
    while True:
        # --- Input ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT: # Close the window
                pygame.quit()
                exit()
            if game_active:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE: # Jump on space bar
                        if player_rectangle.bottom >= GROUND_HEIGHT: # Only jump on the ground
                            player_gravity = PLAYER_GRAVITY 
            else:
                # Reset the game when the player presses space after a collision
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    game_active = True
                    player_rectangle.bottom = GROUND_HEIGHT
                    player_gravity = 0
                    frame_count = 0
                    next_spawn_frame = START_SPAWN_INTERVAL

        # Playing
        if game_active:
            screen.blit(sky, (0,0)) # Block image transfer (blit)
            screen.blit(ground, (0,GROUND_HEIGHT))
            # Count this frame and show the score
            frame_count += 1
            score = display_score(screen, font, frame_count)

            # Pick the current animation frame for each enemy
            mech_enemy = mech_enemy_frames[(frame_count // MECH_ANIMATION_INTERVAL) % len(mech_enemy_frames)]
            flying_enemy = flying_enemy_frames[(frame_count // FLYING_ANIMATION_INTERVAL) % len(flying_enemy_frames)]

            # Speed rises in whole steps as the run goes on, up to MAX_SPEED
            speed = min(START_SPEED + frame_count // SPEED_UP_EVERY, MAX_SPEED)

            # Spawn a new obstacle just around the right edge of the screen
            if frame_count >= next_spawn_frame:
                # Each speed step shortens the wait for the next obstacle by 2 frames
                next_spawn_frame = frame_count + max(START_SPAWN_INTERVAL - (speed - START_SPEED) * 2, MIN_SPAWN_INTERVAL) + randint(0, 40)
                x = randint(WIDTH - 100, WIDTH + 100)
                if randint(0, 2): # Randomly choose between mech enemy and flying enemy
                    obstacle_rect_list.append(("mech", mech_enemy.get_rect(topleft = (x, GROUND_HEIGHT - mech_enemy.get_height() + 60))))
                else:
                    obstacle_rect_list.append(("flying", flying_enemy.get_rect(topleft = (x, GROUND_HEIGHT - flying_enemy.get_height() - 150))))

            # Jump physics: gravity adds 1 to the velocity each frame
            player_gravity += 1
            player_rectangle.y += player_gravity
            if player_rectangle.bottom >= GROUND_HEIGHT: # Keep player on the ground
                player_rectangle.bottom = GROUND_HEIGHT
                player_gravity = 0
            # Draw the player
            player_scaled, player_index = player_animation(player_rectangle, player_index, player_walk, player_scaled_jump)
            sprite_rectangle = player_scaled.get_rect(midbottom = player_rectangle.midbottom) # Line up the feet
            screen.blit(player_scaled, sprite_rectangle)

            # Move the hitbox to the feet of the visible (non-transparent) pixels
            visible = player_scaled.get_bounding_rect(min_alpha = 128).move(sprite_rectangle.topleft)
            player_hitbox.midbottom = visible.midbottom

            # Move and draw obstacles, then check for a hit
            obstacle_rect_list = obstacle_movement(obstacle_rect_list, screen, {"mech": mech_enemy, "flying": flying_enemy}, speed)

            game_active = collisions(player_hitbox, obstacle_rect_list)

        # Title / game over screen
        else:
            screen.fill((94, 129, 162))
            screen.blit(player_stand_scaled, player_stand_rectangle)
            obstacle_rect_list.clear() # Clear the obstacle list when the game is over
            player_rectangle.midbottom = (100, GROUND_HEIGHT) # Reset the player position when the game is over
            player_gravity = 0

            score_message = font.render(f"Your score: {score}", False, (111, 196, 169))
            score_message_rectangle = score_message.get_rect(center = (WIDTH/2, HEIGHT/2 + 250))
            screen.blit(game_name, game_name_rectangle)

            # Before the first run show the instructions, afterwards show the score
            if score == 0:
                screen.blit(game_message, game_message_rectangle)
            else:
                screen.blit(score_message, score_message_rectangle)

        # Show the finished frame, then wait so the game runs at FPS
        pygame.display.update()
        clock.tick(FPS)

if __name__ == "__main__":
    main()