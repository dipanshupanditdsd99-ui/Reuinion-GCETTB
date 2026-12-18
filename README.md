# Reuinion GCETTB

A Flappy Bird style game for PC, written in Python with pygame-ce.
All art and sound are generated procedurally - the game ships with no
external asset downloads.

## Running

```
pip install pygame-ce
python main.py
```

To skip the pipe stage and launch straight into the ALUMINI boss fight:

```
python main.py --boss
```

## Building a desktop app

```
pip install pyinstaller pillow
python build_app.py
```

The result is **`dist/ReuinionGCETTB.exe`** - a single file that runs on any
Windows machine without Python being installed. A portable
`dist/ReuinionGCETTB-win64.zip` is created as well. Copy either one wherever
you like and double click the executable to play.

| Where things are kept | Path                          |
| --------------------- | ----------------------------- |
| Best score            | `%APPDATA%/ReuinionGCETTB/save.json` |
| Generated sound files | `%APPDATA%/ReuinionGCETTB/sfx`     |

Both live in your user profile, so the game can be moved or deleted freely
and the high score survives.

| Option              | Effect                                     |
| ------------------- | ------------------------------------------ |
| `python build_app.py --onedir`  | Build a folder instead of one file (starts faster) |
| `python build_app.py --clean`   | Throw the old build away first             |

To check that a build works, run it with `--selftest`. It plays a few
head-less frames and writes a short report to the temp folder:

```
dist\ReuinionGCETTB.exe --selftest
```

The packaged game can also be opened directly in the boss fight:

```
dist\ReuinionGCETTB.exe --boss
```

## Controls

### Opening page (main menu)

| Input                    | Action                          |
| ------------------------ | ------------------------------- |
| `UP` / `DOWN`            | Move the selection              |
| `ENTER` / `SPACE`        | Choose the highlighted option   |
| Mouse click              | Choose the row under the cursor |
| `ESC`                    | Quit                            |

The **START** option blinks to draw the eye. **BOSS FIGHT** skips the pipe
stage and opens the ALUMINI encounter immediately. **HOW TO PLAY** opens a
short instructions panel, and **QUIT** closes the game.

### While playing

| Input                | Action                              |
| -------------------- | ----------------------------------- |
| Mouse click          | Flap                                |
| `SPACE` / `UP` / `W` | Flap                                |
| `P`                  | Open the pause menu                 |
| `M`                  | Mute / unmute sound                 |
| `R`                  | Restart the round                   |
| `ESC`                | Quit                                |

### Pause menu

Opened with `P` during play or on the game over screen. It contains:

| Option         | Action                                   |
| -------------- | ---------------------------------------- |
| **RESUME**     | Go back to the game                      |
| **RESTART**    | Start the round again from scratch      |
| **MAIN MENU**  | Return to the opening page               |
| **SOUND: ON/OFF** | Toggle the sound effects              |
| **QUIT**       | Close the game                           |

Navigate with `UP` / `DOWN`, confirm with `ENTER` / `SPACE`, or click a row
with the mouse. `P` or `ESC` closes the pause menu and returns to the game.

### Game over

Click or press `SPACE` to play again. `P` opens the pause menu, `R`
restarts, and `ESC` returns to the main menu.

## How it plays

- Flap to keep the bird airborne; pass through the gaps between the pipes.
- Every pipe cleared scores a point.
- Each point makes the world move a little faster and the gap a little
  narrower, up to a cap.
- At **20 points** the pipes disappear and the bird enters the boss level.
  Dodge **ALUMINI's** shots and ram the boss to reduce its health. Defeating
  it awards a 100-point bonus.
- The best score is stored in `%APPDATA%/ReuinionGCETTB/save.json` and survives
  restarts.

## Project layout

```
main.py               Entry point
build_app.py          Builds the standalone Windows executable
game/
  app.py              Main loop and state machine
  menu.py             Menu items, selection, blinking and hit testing
  bird.py             Bird physics, rotation and drawing
  boss.py             Alumini boss, health, movement and projectiles
  pipes.py            Pipe obstacles, spawning and collisions
  world.py            Scrolling background layers
  ui.py               Font loading and text/panel drawing helpers
  assets.py           Image loading, scaling and cropping
  audio.py            Procedurally synthesised sound effects
  save.py             Persistent high score storage
  constants.py        All gameplay tuning values
assets/
  *.png               Generated game art
  sfx/*.wav           Generated sound effects (cached)
tools/
  make_art.py           Regenerates the art with Pillow
  prepare_user_assets.py Cuts your own photos into game assets
  make_icon.py          Turns the bird sprite into a Windows icon
  face_preview.py       Previews a custom bird face
  screenshot.py         Renders frames to PNG for visual checks
```

## Custom bird face

You can put your own image on the bird's face. Save it as **`assets/bird_face.png`**
and it is picked up automatically the next time you start the game - no
regeneration or code changes needed.

- The image should have a transparent background (PNG works best).
- It keeps its own aspect ratio.
- It is pasted over the bird's existing face, so it hides the default eye.

### Tuning the placement

Three settings in `game/constants.py` control where and how big the face is:

```python
BIRD_FACE_ASSET = "bird_face"   # file name inside assets/, without extension
BIRD_FACE_POS = (0.60, 0.20)    # x, y of the face centre (0..1 of the sprite)
BIRD_FACE_SCALE = 0.34          # face width as a fraction of the sprite width
BIRD_FACE_TINT = None           # optional (r, g, b) to recolour the face
```

`BIRD_FACE_POS` is the centre of the face as a fraction of the bird sprite.
`(0.0, 0.0)` is the top-left corner, `(1.0, 1.0)` is the bottom-right.

To preview your changes without launching the whole game:

```
python tools/face_preview.py
python tools/face_preview.py path/to/your/image.png
```

Delete `assets/bird_face.png` to go back to the default face.

### Eyes instead of guessing

A face that comes with an anchor file is lined up on the bird's eye instead
of on the fixed spot above. The anchor file sits next to the image and is
named after it, for example **`assets/bird_face.json`**:

```json
{"anchor": [0.4994, 0.48]}
```

The two numbers are the position of the eyes as a fraction of the face
image. The game moves the face so that this point lands exactly on the
bird's own eye (`BIRD_EYE_POS` in `game/constants.py`), which is where the
eyes of a photo belong. When there is no anchor file the face is centred on
`BIRD_FACE_POS` as before.

## Using your own photos

`tools/prepare_user_assets.py` turns two photos into game assets:

```
python tools/prepare_user_assets.py [background_photo] [portrait_photo]
```

- The **background photo** is cropped to the 960x600 screen and saved as
  `assets/background_custom.png`. When that file exists it replaces the
  painted sky. It is darkened slightly (`BACKGROUND_DIM`) so the pipes,
  the bird and the text stay readable. Delete the file to get the painted
  sky back.
- The **portrait photo** is cut out into an oval and saved as
  `assets/bird_face.png`, together with the `assets/bird_face.json` anchor
  that lines the eyes up with the bird's eye.

Without arguments the tool looks for `images.png` in your `Downloads` and
`Desktop` folders for the background and `OIC.webp` in the same folders for
the portrait.

## Regenerating the art

The PNGs in `assets/` are produced by Pillow and can be rebuilt at any time:

```
pip install pillow
python tools/make_art.py
```

Sound effects are synthesised on first launch and cached as WAV files in
`assets/sfx/`, so no separate step is needed.
