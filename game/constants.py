"""Central tuning values. Everything gameplay related lives here."""

TITLE = "REUINION GCETTB"

# --- window -------------------------------------------------------------
WIDTH = 960
HEIGHT = 600
GROUND_HEIGHT = 96
FPS = 60

PLAY_TOP = 0
PLAY_BOTTOM = HEIGHT - GROUND_HEIGHT

# --- bird ---------------------------------------------------------------
BIRD_WIDTH = 68
BIRD_HEIGHT = 56
BIRD_X = 260
GRAVITY = 2000.0            # px / s^2
FLAP_VELOCITY = -620.0      # px / s, applied on every click
MAX_FALL_SPEED = 1000.0
BIRD_HITBOX_INSET = 8       # forgiving collision box

# Optional face overlay. Drop an image named "bird_face" into assets/ and it
# is pasted onto the bird's face. Position and size are fractions of the
# bird sprite, so they stay correct at any sprite resolution.
BIRD_FACE_ASSET = "bird_face"
BIRD_FACE_POS = (0.60, 0.20)   # x, y of the face centre (0..1 of the sprite)
BIRD_FACE_SCALE = 0.34          # face width as a fraction of the sprite width
BIRD_FACE_TINT = None           # optional (r, g, b) to recolour the face

# Where the bird's own eye sits in the generated art, as a fraction of the
# sprite (0..1). A custom face that ships with an anchor - see
# assets/bird_face.json - is lined up on this point, so the eyes of a photo
# land on the eye of the bird instead of on a guessed spot.
BIRD_EYE_POS = (0.613, 0.300)

# Same thing for the plain bird that is drawn when the art is missing.
FALLBACK_EYE_POS = (0.66, 0.38)

# --- background ----------------------------------------------------------
# A photo named "background_custom" in assets/ replaces the painted sky.
# The generated art stays untouched, so you can switch back any time.
BACKGROUND_CUSTOM_ASSET = "background_custom"
BACKGROUND_DIM = 0.18            # 0..1 darkening applied over a custom photo

# --- pipes --------------------------------------------------------------
PIPE_WIDTH = 100
PIPE_SPACING = 420
PIPE_CAP_HEIGHT = 28
PIPE_CAP_OVERHANG = 9

BASE_GAP = 210              # opening height at score 0
MIN_GAP = 140               # opening height at max difficulty
GAP_SHRINK_PER_POINT = 3.0

BASE_SPEED = 250.0          # px / s at score 0
MAX_SPEED = 430.0
SPEED_PER_POINT = 5.0

GAP_MARGIN_TOP = 70         # keep openings away from ceiling / ground
GAP_MARGIN_BOTTOM = 60

# --- boss ---------------------------------------------------------------
# Approachable values for a fair first boss encounter.
BOSS_LEVEL_SCORE = 20
BOSS_NAME = "ALUMINI"
BOSS_MAX_HEALTH = 3
BOSS_WIDTH = 190
BOSS_HEIGHT = 170
BOSS_START_X = 450
BOSS_BASE_X = 450
BOSS_BASE_Y = 265
BOSS_MOVE_RANGE_X = 120
BOSS_MOVE_RANGE_Y = 105
BOSS_MOVE_SPEED_X = 0.9
BOSS_MOVE_SPEED_Y = 1.7
BOSS_INTRO_DURATION = 2.0
BOSS_FIRST_SHOT_DELAY = 2.2
BOSS_SHOT_INTERVAL = 2.1
BOSS_PROJECTILE_SPEED = 245
BOSS_PROJECTILE_SIZE = 16
BOSS_HIT_COOLDOWN = 0.55
BOSS_VICTORY_BONUS = 100

# --- flow ---------------------------------------------------------------
DEATH_DELAY = 0.7           # seconds of falling before the game over panel
FIRST_PIPE_DELAY = 1.1      # grace period before the first pipe appears

# --- colours ------------------------------------------------------------
SKY_TOP = (108, 190, 240)
SKY_BOTTOM = (196, 232, 252)
TEXT_COLOR = (255, 255, 255)
TEXT_OUTLINE = (28, 42, 58)
GOLD = (255, 209, 92)
PANEL_BG = (18, 28, 40, 218)
PANEL_EDGE = (255, 255, 255, 60)
