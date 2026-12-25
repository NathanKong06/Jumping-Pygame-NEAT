import pygame
from sys import exit
from random import randint

HEIGHT = 720
WIDTH = 1280
GROUND_HEIGHT = 600
GAME_NAME = "NEAT Mech Dash"

def display_score(screen: pygame.Surface, font: pygame.font.Font, start_time: int) -> int:
    current_time = pygame.time.get_ticks() // 1000 - start_time # Subtract start time to get the elapsed time
    score_surface = font.render(f"Score: {current_time}", False, (64, 64, 64))
    score_rectangle = score_surface.get_rect(topleft = (10, 10))
    screen.blit(score_surface, score_rectangle)
    return current_time

def obstacle_movement(obstacle_list: list[pygame.Rect], screen: pygame.Surface, mech_enemy_scaled: pygame.Surface, flying_enemy_scaled: pygame.Surface) -> list[pygame.Rect]:
    if obstacle_list:
        for obstacle_rectangle in obstacle_list:
            obstacle_rectangle.x -= 10 # Move the obstacles to the left
            if obstacle_rectangle.top == ( GROUND_HEIGHT - mech_enemy_scaled.get_height() + 60 ): # Check if the obstacle is a mech enemy
                screen.blit(mech_enemy_scaled, obstacle_rectangle)
            else: # The obstacle is a flying enemy
                screen.blit(flying_enemy_scaled, obstacle_rectangle)

        obstacle_list = [obstacle for obstacle in obstacle_list if obstacle.x > -300] # Remove obstacles that have moved off the screen
        return obstacle_list
    else:
        return []

def get_mech_hitbox(rect: pygame.Rect) -> pygame.Rect:
    top = rect.centery - 72
    return pygame.Rect(rect.x + 30, top, rect.width - 60, rect.bottom - 60 - top)

def get_flying_hitbox(rect: pygame.Rect) -> pygame.Rect:
    return rect.inflate(-40, -40)

def collisions(player_hitbox: pygame.Rect, obstacle_list: list[pygame.Rect], mech_enemy_height: int) -> bool:
    mech_top = GROUND_HEIGHT - mech_enemy_height + 60 # Same test obstacle_movement uses

    for obstacle_rectangle in obstacle_list:
        if obstacle_rectangle.top == mech_top:
            obstacle_hitbox = get_mech_hitbox(obstacle_rectangle)
        else:
            obstacle_hitbox = get_flying_hitbox(obstacle_rectangle)

        if player_hitbox.colliderect(obstacle_hitbox):
            return False
    return True

def player_animation(player_rectangle: pygame.Rect, player_index: float, player_walk: list[pygame.Surface], player_scaled_jump: pygame.Surface) -> tuple[pygame.Surface, float]:
    if player_rectangle.bottom < GROUND_HEIGHT: # Jumping
        player = player_scaled_jump
    else: # Walking
        player_index += 0.05 # Increment the index by a fraction to slow down the animation speed
        if player_index >= len(player_walk):
            player_index = 0
        player = player_walk[int(player_index)] 
    return player, player_index
        
def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption(GAME_NAME)
    clock = pygame.time.Clock()
    font = pygame.font.Font("font/Pixeltype.ttf", 50)
    game_active = False
    start_time = 0
    score = 0
    
    sky = pygame.image.load("images/Sky.jpeg").convert()
    ground = pygame.image.load("images/Ground.jpeg").convert()

    # Obstacles
    mech_enemy_1 = pygame.image.load("images/mech_enemy/mech_enemy2.png").convert_alpha()
    mech_enemy_scaled_1 = pygame.transform.scale(mech_enemy_1, (mech_enemy_1.get_width() // 4, mech_enemy_1.get_height() // 4))
    mech_enemy_2 = pygame.image.load("images/mech_enemy/mech_enemy1.png").convert_alpha()
    mech_enemy_scaled_2 = pygame.transform.scale(mech_enemy_2, (mech_enemy_2.get_width() // 4, mech_enemy_2.get_height() // 4))
    mech_enemy_frames = [mech_enemy_scaled_1, mech_enemy_scaled_2]
    mech_enemy_index = 0
    mech_enemy = mech_enemy_frames[mech_enemy_index]

    flying_enemy_1 = pygame.image.load("images/flying_enemy/flying_enemy1.png").convert_alpha()
    flying_enemy_scaled_1 = pygame.transform.scale(flying_enemy_1, (flying_enemy_1.get_width() // 4, flying_enemy_1.get_height() // 4))
    flying_enemy_2 = pygame.image.load("images/flying_enemy/flying_enemy2.png").convert_alpha()
    flying_enemy_scaled_2 = pygame.transform.scale(flying_enemy_2, (flying_enemy_2.get_width() // 4, flying_enemy_2.get_height() // 4))
    flying_enemy_frames = [flying_enemy_scaled_1, flying_enemy_scaled_2]
    flying_enemy_index = 0
    flying_enemy = flying_enemy_frames[flying_enemy_index]
    
    obstacle_rect_list = []

    player_index = 0
    player_walk_1 = pygame.image.load("images/player/player_walk1.png").convert_alpha()
    player_scaled_1 = pygame.transform.scale(player_walk_1, (player_walk_1.get_width() // 7, player_walk_1.get_height() // 7))
    player_walk_2 = pygame.image.load("images/player/player_walk2.png").convert_alpha()
    player_scaled_2 = pygame.transform.scale(player_walk_2, (player_walk_2.get_width() // 7, player_walk_2.get_height() // 7))
    player_jump = pygame.image.load("images/player/player_jump.png").convert_alpha()
    player_scaled_jump = pygame.transform.scale(player_jump, (player_jump.get_width() // 5, player_jump.get_height() // 5))
    
    player_walk = [player_scaled_1, player_scaled_2]

    player = player_walk[player_index]
    player_rectangle = player.get_rect(topleft = (100, GROUND_HEIGHT - player.get_height() + 10))
    player_rectangle.width -= 10

    player_gravity = 0

    # Intro / Game over screen
    player_stand = pygame.image.load("images/player/player_stand.png").convert_alpha()
    player_stand_scaled = pygame.transform.scale(player_stand, (player_stand.get_width() // 5, player_stand.get_height() // 5))
    player_stand_scaled = pygame.transform.rotozoom(player_stand_scaled, 0, 1.5) # Scale up the player stand image by 1.5 times
    player_stand_rectangle = player_stand_scaled.get_rect(center = (WIDTH/2, HEIGHT/2))

    game_name = font.render(GAME_NAME, False, (111, 196, 169))
    game_name_rectangle = game_name.get_rect(center = (WIDTH/2, HEIGHT/2 - 200))

    game_message = font.render("Press SPACE to run", False, (111, 196, 169))
    game_message_rectangle = game_message.get_rect(center = (WIDTH/2, HEIGHT/2 + 250))

    # Timer
    obstacle_timer = pygame.USEREVENT + 1
    pygame.time.set_timer(obstacle_timer, 1500)

    mech_enemy_animation_timer = pygame.USEREVENT + 2
    pygame.time.set_timer(mech_enemy_animation_timer, 400)
    flying_enemy_animation_timer = pygame.USEREVENT + 3
    pygame.time.set_timer(flying_enemy_animation_timer, 350)

    body = player_scaled_1.get_bounding_rect(min_alpha = 128) # Ignore faint pixels
    player_hitbox = pygame.Rect(0, 0, body.width - 20, body.height - 6)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: # Close the window
                pygame.quit()
                exit()
            if game_active:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE: # Jump on space bar
                        if player_rectangle.bottom >= GROUND_HEIGHT: # Only jump on the ground
                            player_gravity = -25 
            else:
                # Reset the game when the player presses space after a collision
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    game_active = True
                    player_rectangle.bottom = GROUND_HEIGHT
                    player_gravity = 0
                    start_time = pygame.time.get_ticks() // 1000

            if game_active:
                if event.type == obstacle_timer:
                    if randint(0, 2): # Randomly choose between mech enemy and flying enemy
                        obstacle_rect_list.append(mech_enemy.get_rect(topleft = (randint(WIDTH - 100, WIDTH + 100), GROUND_HEIGHT - mech_enemy.get_height() + 60)))
                    else:
                        obstacle_rect_list.append(flying_enemy.get_rect(topleft = (randint(WIDTH - 100, WIDTH + 100), GROUND_HEIGHT - flying_enemy.get_height() - 150)))
                if event.type == mech_enemy_animation_timer:
                    if mech_enemy_index == 0:
                        mech_enemy_index = 1
                    else:
                       mech_enemy_index = 0
                    mech_enemy = mech_enemy_frames[mech_enemy_index]
                if event.type == flying_enemy_animation_timer:
                    if flying_enemy_index == 0:
                        flying_enemy_index = 1
                    else:
                       flying_enemy_index = 0
                    flying_enemy = flying_enemy_frames[flying_enemy_index]
            
        if game_active: 
            screen.blit(sky, (0,0)) # Block image transfer (blit)
            screen.blit(ground, (0,GROUND_HEIGHT)) 
            score = display_score(screen, font, start_time)

            player_gravity += 1
            player_rectangle.y += player_gravity
            if player_rectangle.bottom >= GROUND_HEIGHT: # Keep player on the ground
                player_rectangle.bottom = GROUND_HEIGHT
            player_scaled, player_index = player_animation(player_rectangle, player_index, player_walk, player_scaled_jump)
            sprite_rectangle = player_scaled.get_rect(midbottom = player_rectangle.midbottom) # Line up the feet
            screen.blit(player_scaled, sprite_rectangle)

            # Fit the hitbox to the non-transparent pixels of the current frame
            visible = player_scaled.get_bounding_rect(min_alpha = 128).move(sprite_rectangle.topleft)
            player_hitbox.midbottom = visible.midbottom

            # Obstacle movement
            obstacle_rect_list = obstacle_movement(obstacle_rect_list, screen, mech_enemy, flying_enemy)

            game_active = collisions(player_hitbox, obstacle_rect_list, mech_enemy.get_height())

        else:
            # Game over screen
            screen.fill((94, 129, 162))
            screen.blit(player_stand_scaled, player_stand_rectangle)
            obstacle_rect_list.clear() # Clear the obstacle list when the game is over
            player_rectangle.midbottom = (100, GROUND_HEIGHT) # Reset the player position when the game is over
            player_gravity = 0

            score_message = font.render(f"Your score: {score}", False, (111, 196, 169))
            score_message_rectangle = score_message.get_rect(center = (WIDTH/2, HEIGHT/2 + 250))
            screen.blit(game_name, game_name_rectangle)

            if score == 0:
                screen.blit(game_message, game_message_rectangle)
            else:
                screen.blit(score_message, score_message_rectangle)

        pygame.display.update()
        clock.tick(60)

if __name__ == "__main__":
    main()