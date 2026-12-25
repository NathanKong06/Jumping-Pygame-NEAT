import pygame
from sys import exit

HEIGHT = 720
WIDTH = 1280
GROUND_HEIGHT = 600

def display_score(screen: pygame.Surface, font: pygame.font.Font, start_time: int) -> None:
    current_time = pygame.time.get_ticks() // 1000 - start_time
    score_surface = font.render(f"Score: {current_time}", False, (64, 64, 64))
    score_rectangle = score_surface.get_rect(topleft = (10, 10))
    screen.blit(score_surface, score_rectangle)

def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("NEAT Runner")
    clock = pygame.time.Clock()
    font = pygame.font.Font("font/Pixeltype.ttf", 50)
    game_active = True
    start_time = 0
    
    sky = pygame.image.load("images/Sky.jpeg").convert()
    ground = pygame.image.load("images/Ground.jpeg").convert()

    mech_enemy = pygame.image.load("images/mech_enemy/mech_enemy2.png").convert_alpha()
    mech_enemy_scaled = pygame.transform.scale(mech_enemy, (mech_enemy.get_width() // 4, mech_enemy.get_height() // 4))
    mech_enemy_rectangle = mech_enemy_scaled.get_rect(topleft = (WIDTH/2, GROUND_HEIGHT - mech_enemy_scaled.get_height() + 60))

    player = pygame.image.load("images/player/player_walk1.png").convert_alpha()
    player_scaled = pygame.transform.scale(player, (player.get_width() // 7, player.get_height() // 7))
    player_rectangle = player_scaled.get_rect(topleft = (100, GROUND_HEIGHT - player_scaled.get_height() + 10))
    player_rectangle.width -= 10
    player_gravity = 0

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
                    mech_enemy_rectangle.left = WIDTH
                    player_rectangle.bottom = GROUND_HEIGHT
                    player_gravity = 0
                    start_time = pygame.time.get_ticks() // 1000

        if game_active: 
            screen.blit(sky, (0,0)) # Block image transfer (blit)
            screen.blit(ground, (0,GROUND_HEIGHT)) 
            display_score(screen, font, start_time)

            mech_enemy_rectangle.x -= 10
            if mech_enemy_rectangle.right <= 0:
                mech_enemy_rectangle.left = WIDTH

            screen.blit(mech_enemy_scaled, mech_enemy_rectangle)

            player_gravity += 1
            player_rectangle.y += player_gravity
            if player_rectangle.bottom >= GROUND_HEIGHT: # Keep player on the ground
                player_rectangle.bottom = GROUND_HEIGHT
            screen.blit(player_scaled, player_rectangle)

            # Modify rectangles for more accurate collision detection
            left = player_rectangle.left + 15
            top = player_rectangle.top + 6
            right = player_rectangle.right - 2
            bottom = player_rectangle.bottom
            player_hitbox = pygame.Rect(left, top, right - left, bottom - top)

            mech_hitbox = pygame.Rect(
                mech_enemy_rectangle.x + 30,
                mech_enemy_rectangle.centery - 72,
                mech_enemy_rectangle.width - 60,
                (mech_enemy_rectangle.bottom - (mech_enemy_rectangle.centery - 72)) - 60,
            )

            if player_hitbox.colliderect(mech_hitbox):
                game_active = False
        else:
            # Game over screen
            screen.fill("Yellow")

        pygame.display.update()
        clock.tick(60)

if __name__ == "__main__":
    main()