"""Main game loop and state machine."""

import math

import pygame

from . import assets, constants as C
from .audio import AudioManager
from .bird import Bird, build_sprite
from .boss import Boss, build_boss_image
from .menu import Menu, MenuItem
from .pipes import PipeManager
from .save import load_best, save_best
from .ui import draw_panel, draw_text, get_font
from .world import Scroller

STATE_MENU = "menu"
STATE_PLAY = "play"
STATE_BOSS = "boss"
STATE_DYING = "dying"
STATE_OVER = "over"
STATE_VICTORY = "victory"
STATE_PAUSED = "paused"


class Game:
    def __init__(self, start_in_boss=False):
        try:
            pygame.mixer.pre_init(44100, -16, 2, 512)
        except pygame.error:
            pass
        pygame.init()

        self.audio = AudioManager(assets.SFX_DIR)
        flags = getattr(pygame, "SCALED", 0)
        try:
            self.screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT), flags)
        except pygame.error:
            self.screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT))
        pygame.display.set_caption(C.TITLE)
        self._set_window_icon()
        self.clock = pygame.time.Clock()

        self.running = True
        self.state = STATE_MENU
        self.score = 0
        self.best = load_best()
        self.speed = C.BASE_SPEED
        self.gap = C.BASE_GAP
        self.death_timer = 0.0
        self.clock_time = 0.0
        self.new_best = False
        self.bird_landed = False
        self.boss_started = False

        self.fonts = {
            "title": get_font(78, "black"),
            "subtitle": get_font(30, "bold"),
            "score": get_font(52, "black"),
            "panel_title": get_font(46, "black"),
            "panel_body": get_font(28, "bold"),
            "boss_name": get_font(42, "black"),
            "hint": get_font(22, "bold"),
            "menu": get_font(40, "black"),
        }

        self.main_menu = Menu(
            [
                MenuItem("START", "start", blink=True),
                MenuItem("BOSS FIGHT", "boss"),
                MenuItem("HOW TO PLAY", "help"),
                MenuItem("QUIT", "quit"),
            ],
            center=(C.WIDTH // 2, C.HEIGHT // 2 + 46),
        )

        self.pause_menu = Menu(
            [
                MenuItem("RESUME", "resume"),
                MenuItem("RESTART", "restart"),
                MenuItem("MAIN MENU", "main_menu"),
                MenuItem("SOUND: ON", "sound"),
                MenuItem("QUIT", "quit"),
            ],
            center=(C.WIDTH // 2, C.HEIGHT // 2 + 26),
            row_height=46,
        )

        self.help_open = False
        self.pause_return_state = STATE_PLAY
        self._load_assets()
        self._reset_round()
        if start_in_boss:
            self._start_boss_fight()

    # ------------------------------------------------------------------
    # setup
    # ------------------------------------------------------------------
    def _set_window_icon(self):
        """Use the bird art as the icon of the game window."""
        icon = assets.load_image("bird")
        if icon is None:
            return
        try:
            pygame.display.set_icon(icon)
        except pygame.error:
            pass

    def _fallback_pipe_body(self):
        surface = pygame.Surface((C.PIPE_WIDTH, 160), pygame.SRCALPHA)
        pygame.draw.rect(surface, (70, 150, 80), surface.get_rect())
        return surface

    def _fallback_pipe_cap(self):
        surface = pygame.Surface((C.PIPE_WIDTH + C.PIPE_CAP_OVERHANG * 2, C.PIPE_CAP_HEIGHT), pygame.SRCALPHA)
        pygame.draw.rect(surface, (58, 132, 68), surface.get_rect(), border_radius=6)
        return surface

    def _load_assets(self):
        self.background = self._load_background()

        clouds = assets.load_image("clouds")
        self.cloud_layer = None
        if clouds is not None:
            self.cloud_layer = Scroller(assets.to_rgba(clouds), 0.22)

        ground = assets.load_image("ground")
        if ground is not None:
            ground = assets.cover(assets.to_rgba(ground), (C.WIDTH, C.GROUND_HEIGHT))
        else:
            ground = pygame.Surface((C.WIDTH, C.GROUND_HEIGHT))
            ground.fill((90, 150, 70))
        self.ground = Scroller(ground, 1.0)

        bird_image = build_sprite()
        self.bird = Bird(bird_image)
        self.boss = Boss(build_boss_image())

        body = assets.load_image("pipe_body")
        if body is not None:
            body = assets.scale_to_fit(assets.to_rgba(body), (C.PIPE_WIDTH, 420))
        else:
            body = self._fallback_pipe_body()

        cap = assets.load_image("pipe_cap")
        if cap is not None:
            cap = pygame.transform.smoothscale(
                assets.to_rgba(cap),
                (C.PIPE_WIDTH + C.PIPE_CAP_OVERHANG * 2, C.PIPE_CAP_HEIGHT),
            )
        else:
            cap = self._fallback_pipe_cap()

        self.pipes = PipeManager(body, cap)

    def _load_background(self):
        """Build the background, preferring a custom photo when one exists."""
        custom = assets.load_image(C.BACKGROUND_CUSTOM_ASSET)
        source = custom if custom is not None else assets.load_image("background")

        if source is None:
            surface = pygame.Surface((C.WIDTH, C.HEIGHT))
            surface.fill(C.SKY_TOP)
            return surface

        surface = assets.cover(assets.to_rgba(source), (C.WIDTH, C.HEIGHT))

        if custom is not None and C.BACKGROUND_DIM > 0:
            surface = self._dim_surface(surface, C.BACKGROUND_DIM)
        return surface

    def _dim_surface(self, surface, amount):
        """Darken a surface so game elements stay readable on top."""
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill((8, 14, 24, int(255 * max(0.0, min(1.0, amount)))))
        shade.blit(surface, (0, 0))
        return shade

    def _reset_round(self):
        self.score = 0
        self.speed = C.BASE_SPEED
        self.gap = C.BASE_GAP
        self.death_timer = 0.0
        self.new_best = False
        self.bird_landed = False
        self.boss_started = False
        self.bird.reset()
        self.pipes.reset()
        self.boss.reset()

    # ------------------------------------------------------------------
    # input
    # ------------------------------------------------------------------
    def _handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            self._handle_key(event.key)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_click()
        elif event.type == pygame.MOUSEMOTION:
            self._handle_mouse_move(event.pos)

    def _handle_key(self, key):
        if self.help_open:
            if key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                self.help_open = False
            return

        menu = self._active_menu()
        if menu is not None:
            self._handle_menu_key(menu, key)
            return

        if key == pygame.K_ESCAPE:
            if self.state in (STATE_OVER, STATE_VICTORY):
                self._go_to_main_menu()
            else:
                self.running = False
        elif key == pygame.K_p:
            self._toggle_pause()
        elif key == pygame.K_m:
            self._toggle_sound()
        elif key == pygame.K_r and self.state in (
            STATE_PLAY,
            STATE_BOSS,
            STATE_OVER,
            STATE_VICTORY,
        ):
            self._start_round()
        elif key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
            self._handle_press()

    def _handle_menu_key(self, menu, key):
        """Arrow keys move the selection, Enter or Space confirms it."""
        if key == pygame.K_UP:
            menu.move(-1)
        elif key == pygame.K_DOWN:
            menu.move(1)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._run_action(menu.activate())
        elif key == pygame.K_p and self.state == STATE_PAUSED:
            self.state = self.pause_return_state
        elif key == pygame.K_ESCAPE:
            if self.state == STATE_PAUSED:
                self.state = self.pause_return_state
            else:
                self.running = False
        elif key == pygame.K_m:
            self._toggle_sound()
        elif key == pygame.K_r:
            self._start_round()

    def _toggle_pause(self):
        if self.state == STATE_PLAY:
            self._pause(STATE_PLAY)
        elif self.state == STATE_BOSS:
            self._pause(STATE_BOSS)
        elif self.state == STATE_PAUSED:
            self.state = self.pause_return_state
        elif self.state == STATE_OVER:
            self._pause(STATE_OVER)

    def _pause(self, return_state):
        """Open the pause menu, remembering where to go back to."""
        self.pause_return_state = return_state
        self.state = STATE_PAUSED
        self.pause_menu.index = 0

    def _toggle_sound(self):
        muted = self.audio.toggle_mute()
        item = self.pause_menu.find("sound")
        if item is not None:
            item.label = "SOUND: OFF" if muted else "SOUND: ON"

    def _handle_mouse_move(self, pos):
        """Highlight the menu row under the cursor."""
        menu = self._active_menu()
        if menu is None:
            return
        index = menu.hit_test(pos)
        if index is not None:
            menu.select(index)

    def _active_menu(self):
        """The menu that currently owns the pointer, if any."""
        if self.state == STATE_MENU and not self.help_open:
            return self.main_menu
        if self.state == STATE_PAUSED:
            return self.pause_menu
        return None

    def _handle_click(self):
        # Clicks on the help panel are ignored rather than leaking through to
        # the gameplay controls behind the overlay.
        if self.help_open:
            return

        menu = self._active_menu()
        if menu is not None:
            index = menu.hit_test(pygame.mouse.get_pos())
            if index is not None:
                menu.select(index)
                self._run_action(menu.activate())
            return
        self._handle_press()

    def _handle_press(self):
        """Space/click starts, flaps, resumes and restarts depending on the state."""
        if self.state == STATE_PAUSED:
            self.state = self.pause_return_state
        elif self.state == STATE_MENU:
            self._start_round()
            self._flap()
        elif self.state == STATE_PLAY:
            self._flap()
        elif self.state == STATE_BOSS:
            self._flap()
        elif self.state == STATE_OVER and self.death_timer >= C.DEATH_DELAY:
            self._start_round()
            self._flap()
        elif self.state == STATE_VICTORY:
            self._start_round()
            self._flap()

    def _run_action(self, action):
        """Carry out a menu action."""
        if action == "start":
            self._start_round()
            self._flap()
        elif action == "boss":
            self._start_boss_fight()
        elif action == "help":
            self.help_open = True
        elif action == "resume":
            self.state = self.pause_return_state
        elif action == "restart":
            self._start_round()
        elif action == "main_menu":
            self._go_to_main_menu()
        elif action == "sound":
            self._toggle_sound()
        elif action == "quit":
            self.running = False

    def _go_to_main_menu(self):
        self._reset_round()
        self.state = STATE_MENU
        self.main_menu.index = 0
        self.help_open = False

    def _flap(self):
        self.bird.flap()
        self.audio.play("flap", 0.7)

    def _start_round(self):
        self._reset_round()
        self.state = STATE_PLAY

    def _start_boss_fight(self):
        """Skip the pipe stage and open the Alumini fight immediately."""
        self._reset_round()
        self._enter_boss_level()
        self._flap()

    # ------------------------------------------------------------------
    # update
    # ------------------------------------------------------------------
    def _update(self, dt):
        self.clock_time += dt

        if self.state == STATE_PAUSED:
            self.pause_menu.update(dt)
            return

        if self.state == STATE_MENU:
            self.main_menu.update(dt)
            self.bird.y = C.HEIGHT * 0.42 + math.sin(self.clock_time * 2.4) * 14
            self.ground.update(dt, C.BASE_SPEED * 0.55)
            if self.cloud_layer:
                self.cloud_layer.update(dt, C.BASE_SPEED * 0.55)
            return

        if self.state == STATE_PLAY:
            self._update_play(dt)
        elif self.state == STATE_BOSS:
            self._update_boss(dt)
        elif self.state == STATE_DYING:
            self.death_timer += dt
            self.bird.update(dt)
            if self.bird.bottom > C.PLAY_BOTTOM:
                if not self.bird_landed:
                    self.bird_landed = True
                    self.audio.play("die", 0.7)
                self.bird.y = C.PLAY_BOTTOM - self.bird.height / 2
                self.bird.velocity = 0
            self.ground.update(dt, self.speed)
            if self.cloud_layer:
                self.cloud_layer.update(dt, self.speed)
            if self.death_timer >= C.DEATH_DELAY:
                self.state = STATE_OVER
                if self.score > self.best:
                    self.best = self.score
                    self.new_best = True
                    save_best(self.best)

    def _update_play(self, dt):
        self.bird.update(dt)

        self.speed = min(C.BASE_SPEED + self.score * C.SPEED_PER_POINT, C.MAX_SPEED)
        self.gap = max(C.BASE_GAP - self.score * C.GAP_SHRINK_PER_POINT, C.MIN_GAP)

        self.pipes.update(dt, self.speed, self.gap)
        self.ground.update(dt, self.speed)
        if self.cloud_layer:
            self.cloud_layer.update(dt, self.speed)

        gained = self.pipes.passed_bird(self.bird.x)
        if gained:
            self.score += gained
            self.audio.play("score", 0.6)

        # Resolve a same-frame crash before changing levels so the bird cannot
        # escape a pipe or the ground by reaching the boss threshold.
        if self.bird.bottom >= C.PLAY_BOTTOM:
            self._die()
        elif self.pipes.collides(self.bird.hitbox):
            self._die()
        elif gained and self.score >= C.BOSS_LEVEL_SCORE:
            self._enter_boss_level()

    def _enter_boss_level(self):
        """Move the bird from the pipe stage into the Alumini boss fight."""
        self.score = C.BOSS_LEVEL_SCORE
        self.pipes.reset()
        self.bird.reset()
        self.bird.y = C.HEIGHT * 0.43
        self.bird.velocity = 0.0
        self.boss.reset()
        self.boss_started = True
        self.state = STATE_BOSS
        self.audio.play("score", 0.8)

    def _update_boss(self, dt):
        """Run the Alumini encounter."""
        self.bird.update(dt)

        projectile_count = len(self.boss.projectiles)
        self.boss.update(dt)
        if len(self.boss.projectiles) > projectile_count:
            self.audio.play("hit", 0.25)

        self.ground.update(dt, C.BASE_SPEED)
        if self.cloud_layer:
            self.cloud_layer.update(dt, C.BASE_SPEED)

        if self.bird.bottom >= C.PLAY_BOTTOM:
            self._die()
            return

        if self.boss.projectile_collides(self.bird.hitbox):
            self._die()
            return

        if self.boss.collides(self.bird.hitbox) and self.boss.damage():
            self.audio.play("hit", 0.85)
            if not self.boss.alive:
                self._win_boss()

    def _win_boss(self):
        """Finish the round after Alumini has been defeated."""
        self.score += C.BOSS_VICTORY_BONUS
        self.boss.projectiles.clear()
        self.state = STATE_VICTORY
        self.audio.play("score", 1.0)
        if self.score > self.best:
            self.best = self.score
            self.new_best = True
            save_best(self.best)

    def _die(self):
        self.state = STATE_DYING
        self.death_timer = 0.0
        self.audio.play("hit", 0.9)

    # ------------------------------------------------------------------
    # draw
    # ------------------------------------------------------------------
    def _draw(self):
        screen = self.screen
        screen.blit(self.background, (0, 0))

        if self.cloud_layer:
            self.cloud_layer.draw(screen, 0)

        self.pipes.draw(screen)
        self.ground.draw(screen, C.PLAY_BOTTOM)
        if self.boss_started:
            self.boss.draw(screen)
        self.bird.draw(screen)

        if self.state in (
            STATE_PLAY,
            STATE_BOSS,
            STATE_DYING,
            STATE_PAUSED,
            STATE_VICTORY,
        ):
            self._draw_score()
        if self.help_open:
            self._draw_help()
        elif self.state == STATE_MENU:
            self._draw_menu()
        elif self.state == STATE_BOSS:
            self._draw_boss_hud()
            if self.boss.intro_timer > 0:
                self._draw_boss_intro()
        elif self.state == STATE_OVER:
            self._draw_game_over()
        elif self.state == STATE_VICTORY:
            self._draw_victory()
        elif self.state == STATE_PAUSED:
            self._draw_paused()

    def _draw_score(self):
        draw_text(
            self.screen,
            str(self.score),
            self.fonts["score"],
            C.TEXT_COLOR,
            center=(C.WIDTH // 2, 44),
            outline_color=C.TEXT_OUTLINE,
            outline_width=4,
        )

    def _draw_boss_hud(self):
        """Show the boss name, health bar and instructions."""
        screen = self.screen
        draw_text(
            screen,
            "BOSS LEVEL",
            self.fonts["panel_body"],
            C.GOLD,
            center=(145, 42),
            outline_color=C.TEXT_OUTLINE,
            outline_width=3,
        )
        draw_text(
            screen,
            C.BOSS_NAME,
            self.fonts["boss_name"],
            (255, 112, 92),
            center=(C.WIDTH - 150, 40),
            outline_color=C.TEXT_OUTLINE,
            outline_width=4,
        )

        bar_width = 240
        bar = pygame.Rect(0, 0, bar_width, 20)
        bar.midtop = (C.WIDTH - 150, 72)
        pygame.draw.rect(screen, (38, 31, 58), bar, border_radius=10)
        health_width = int(bar.width * self.boss.health / self.boss.max_health)
        if health_width > 0:
            health = pygame.Rect(bar.left, bar.top, health_width, bar.height)
            pygame.draw.rect(screen, (232, 76, 72), health, border_radius=10)
        pygame.draw.rect(screen, C.TEXT_COLOR, bar, width=2, border_radius=10)

        draw_text(
            screen,
            "Dodge the shots - ram ALUMINI to weaken him",
            self.fonts["hint"],
            (225, 235, 245),
            center=(C.WIDTH // 2, C.PLAY_BOTTOM - 18),
            outline_color=C.TEXT_OUTLINE,
            outline_width=2,
        )

    def _draw_boss_intro(self):
        """Announce the boss encounter when score 20 is reached."""
        screen = self.screen
        shade = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
        shade.fill((16, 12, 30, 95))
        screen.blit(shade, (0, 0))

        draw_text(
            screen,
            "BOSS LEVEL",
            self.fonts["panel_title"],
            C.GOLD,
            center=(C.WIDTH // 2, 210),
            outline_color=C.TEXT_OUTLINE,
            outline_width=5,
        )
        draw_text(
            screen,
            C.BOSS_NAME,
            self.fonts["boss_name"],
            (255, 112, 92),
            center=(C.WIDTH // 2, 268),
            outline_color=C.TEXT_OUTLINE,
            outline_width=5,
        )
        draw_text(
            screen,
            "The reunion boss has arrived!",
            self.fonts["panel_body"],
            C.TEXT_COLOR,
            center=(C.WIDTH // 2, 320),
            outline_color=C.TEXT_OUTLINE,
            outline_width=3,
        )

    def _draw_victory(self):
        """Show the boss victory screen."""
        screen = self.screen
        panel_rect = pygame.Rect(0, 0, 520, 320)
        panel_rect.center = (C.WIDTH // 2, C.HEIGHT // 2)
        draw_panel(screen, panel_rect)

        draw_text(
            screen,
            "ALUMINI DEFEATED!",
            self.fonts["panel_title"],
            C.GOLD,
            center=(panel_rect.centerx, panel_rect.top + 62),
            outline_color=C.TEXT_OUTLINE,
            outline_width=4,
        )
        draw_text(
            screen,
            f"boss bonus  +{C.BOSS_VICTORY_BONUS}",
            self.fonts["panel_body"],
            (150, 235, 150),
            center=(panel_rect.centerx, panel_rect.top + 108),
            outline_color=C.TEXT_OUTLINE,
            outline_width=3,
        )
        draw_text(
            screen,
            f"score  {self.score}",
            self.fonts["panel_body"],
            C.TEXT_COLOR,
            center=(panel_rect.centerx, panel_rect.top + 154),
            outline_color=C.TEXT_OUTLINE,
            outline_width=3,
        )
        if self.new_best:
            draw_text(
                screen,
                "NEW BEST!",
                self.fonts["panel_body"],
                (150, 235, 150),
                center=(panel_rect.centerx, panel_rect.top + 196),
                outline_color=C.TEXT_OUTLINE,
                outline_width=3,
            )

        if int(self.clock_time * 2) % 2 == 0:
            draw_text(
                screen,
                "click or press SPACE to play again",
                self.fonts["panel_body"],
                C.GOLD,
                center=(panel_rect.centerx, panel_rect.bottom - 64),
                outline_color=C.TEXT_OUTLINE,
                outline_width=3,
            )

    def _draw_menu(self):
        screen = self.screen
        shade = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
        shade.fill((10, 18, 30, 110))
        screen.blit(shade, (0, 0))

        draw_text(
            screen, C.TITLE, self.fonts["title"], C.GOLD,
            center=(C.WIDTH // 2, 138),
            outline_color=C.TEXT_OUTLINE, outline_width=6,
        )
        draw_text(
            screen, "a flappy bird style adventure", self.fonts["subtitle"], C.TEXT_COLOR,
            center=(C.WIDTH // 2, 190),
            outline_color=C.TEXT_OUTLINE, outline_width=3,
        )
        draw_text(
            screen, f"best score  {self.best}", self.fonts["panel_body"], C.GOLD,
            center=(C.WIDTH // 2, 226),
            outline_color=C.TEXT_OUTLINE, outline_width=3,
        )

        self.main_menu.draw(screen, self.fonts["menu"])

        draw_text(
            screen, "UP / DOWN to move    ENTER to select    ESC to quit",
            self.fonts["hint"], (225, 235, 245),
            center=(C.WIDTH // 2, C.HEIGHT - 36),
            outline_color=C.TEXT_OUTLINE, outline_width=2,
        )

    def _draw_help(self):
        screen = self.screen
        shade = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
        shade.fill((8, 14, 24, 190))
        screen.blit(shade, (0, 0))

        panel = pygame.Rect(0, 0, 540, 350)
        panel.center = (C.WIDTH // 2, C.HEIGHT // 2)
        draw_panel(screen, panel)

        draw_text(
            screen, "HOW TO PLAY", self.fonts["panel_title"], C.GOLD,
            center=(panel.centerx, panel.top + 52),
            outline_color=C.TEXT_OUTLINE, outline_width=4,
        )

        lines = [
            "Flap to keep the bird in the air",
            "Pass through every gap to score a point",
            "Each point speeds the world up",
            "Reach 20 points to face ALUMINI",
            "Dodge the shots and ram the boss",
        ]
        for i, line in enumerate(lines):
            draw_text(
                screen, line, self.fonts["panel_body"], C.TEXT_COLOR,
                center=(panel.centerx, panel.top + 108 + i * 34),
                outline_color=C.TEXT_OUTLINE, outline_width=3,
            )

        draw_text(
            screen, "SPACE / CLICK  flap", self.fonts["hint"], C.GOLD,
            center=(panel.centerx, panel.top + 286),
            outline_color=C.TEXT_OUTLINE, outline_width=2,
        )
        draw_text(
            screen, "P pause    M sound    R restart", self.fonts["hint"], (215, 228, 240),
            center=(panel.centerx, panel.bottom - 26),
            outline_color=C.TEXT_OUTLINE, outline_width=2,
        )

    def _draw_paused(self):
        screen = self.screen
        shade = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
        shade.fill((10, 18, 30, 165))
        screen.blit(shade, (0, 0))

        draw_text(
            screen, "PAUSED", self.fonts["panel_title"], C.GOLD,
            center=(C.WIDTH // 2, 116),
            outline_color=C.TEXT_OUTLINE, outline_width=5,
        )

        self.pause_menu.draw(screen, self.fonts["menu"])

        draw_text(
            screen, "UP / DOWN to move    ENTER to select    P to resume",
            self.fonts["hint"], (225, 235, 245),
            center=(C.WIDTH // 2, C.HEIGHT - 36),
            outline_color=C.TEXT_OUTLINE, outline_width=2,
        )

    def _draw_game_over(self):
        screen = self.screen
        panel_rect = pygame.Rect(0, 0, 460, 320)
        panel_rect.center = (C.WIDTH // 2, C.HEIGHT // 2)
        draw_panel(screen, panel_rect)

        draw_text(
            screen, "GAME OVER", self.fonts["panel_title"], C.GOLD,
            center=(panel_rect.centerx, panel_rect.top + 58),
            outline_color=C.TEXT_OUTLINE, outline_width=4,
        )

        if self.new_best:
            draw_text(
                screen, "NEW BEST!", self.fonts["panel_body"], (150, 235, 150),
                center=(panel_rect.centerx, panel_rect.top + 100),
                outline_color=C.TEXT_OUTLINE, outline_width=3,
            )
        else:
            draw_text(
                screen, f"best  {self.best}", self.fonts["hint"], (215, 228, 240),
                center=(panel_rect.centerx, panel_rect.top + 100),
                outline_color=C.TEXT_OUTLINE, outline_width=2,
            )

        draw_text(
            screen, f"score  {self.score}", self.fonts["panel_body"], C.TEXT_COLOR,
            center=(panel_rect.centerx, panel_rect.top + 148),
            outline_color=C.TEXT_OUTLINE, outline_width=3,
        )

        if int(self.clock_time * 2) % 2 == 0:
            draw_text(
                screen, "click or press SPACE to play again", self.fonts["panel_body"], C.GOLD,
                center=(panel_rect.centerx, panel_rect.bottom - 64),
                outline_color=C.TEXT_OUTLINE, outline_width=3,
            )

        draw_text(
            screen, "P pause menu    R restart    ESC main menu", self.fonts["hint"],
            (215, 228, 240),
            center=(panel_rect.centerx, panel_rect.bottom - 26),
            outline_color=C.TEXT_OUTLINE, outline_width=2,
        )

    # ------------------------------------------------------------------
    def main_loop(self):
        while self.running:
            dt = self.clock.tick(C.FPS) / 1000.0
            dt = min(dt, 1.0 / 30.0)

            for event in pygame.event.get():
                self._handle_event(event)

            self._update(dt)
            self._draw()
            pygame.display.flip()

        pygame.quit()


def run(start_in_boss=False):
    Game(start_in_boss=start_in_boss).main_loop()
