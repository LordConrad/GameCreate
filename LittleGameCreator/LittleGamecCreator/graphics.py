import pygame

# Simple texture cache and loader used by several helpers.
_texture_cache = {}

def load_texture(path):
    """Load image from `path`, cache and return a pygame Surface or None."""
    try:
        if path in _texture_cache:
            return _texture_cache[path]
        surf = pygame.image.load(path)
        try:
            surf = surf.convert_alpha()
        except Exception:
            surf = surf.convert()
        _texture_cache[path] = surf
        return surf
    except Exception:
        return None

# key-down handlers registry: entries are dicts with keys: key, handler, args, kwargs
_key_down_handlers = []

def window(width=640, height=480, title="Moje hra", maximize=False, fullscreen=False, resizable=False):
    """Create a window and return the display Surface.

    Args:
        width (int): requested width in pixels (ignored when maximizing).
        height (int): requested height in pixels (ignored when maximizing).
        title (str): window title.
        maximize (bool): if True, create a window sized to the current
            display resolution (useful to emulate a maximized window).
        fullscreen (bool): if True, create a fullscreen window using
            `pygame.FULLSCREEN`.

    Note: `maximize` and `fullscreen` are mutually exclusive; `fullscreen`
    takes precedence when both are True.
    """
    pygame.init()

    flags = 0
    if fullscreen:
        flags |= pygame.FULLSCREEN
    if resizable:
        flags |= pygame.RESIZABLE

    if fullscreen:
        screen = pygame.display.set_mode((width, height), flags)
    elif maximize:
        # Try to size window to current display resolution to emulate maximize
        try:
            info = pygame.display.Info()
            screen = pygame.display.set_mode((info.current_w, info.current_h), flags)
        except Exception:
            # Fallback to requested size
            screen = pygame.display.set_mode((width, height), flags)
    else:
        screen = pygame.display.set_mode((width, height), flags)

    try:
        pygame.display.set_caption(title)
    except Exception:
        pass

    return screen

def refresh():
    """Refresh the display and pump events so the window stays responsive.

    Beginners can call `LittleGameCreator.refresh()` after drawing to update
    the screen. This keeps the API simple: create `screen = window()` and
    then draw to `screen` and call `refresh()`.
    """
    # Ensure events are processed so the OS doesn't mark the window as "not responding".
    try:
        pygame.display.flip()
        pygame.event.pump()
    except pygame.error:
        # If pygame wasn't initialized or the display was closed, ignore quietly.
        pass

def wait_loop(update_callback=None, fps=60):
    """Blocking main loop for beginners.

    Keeps the window open and responsive until the user closes it.

    - `update_callback(screen, dt)` is called each frame if provided.
    - `fps` caps the frame rate.
    """
    # Ensure pygame is initialized
    if not pygame.get_init():
        pygame.init()

    clock = pygame.time.Clock()
    running = True
    while running:
        dt = clock.tick(fps) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # handle registered key_down handlers (update state before drawing)
        try:
            keys = pygame.key.get_pressed()
            for h in list(_key_down_handlers):
                try:
                    if keys[h['key']]:
                        # try calling with dt kw first
                        try:
                            h['handler'](*h['args'], **h['kwargs'], dt=dt)
                        except TypeError:
                            h['handler'](*h['args'], **h['kwargs'])
                except Exception:
                    pass
        except Exception:
            pass

        # Compute camera offset if a player requested 'follow'
        cam_offset = (0, 0)
        try:
            target = _camera.get('target') if isinstance(_camera, dict) else None
            screen = pygame.display.get_surface()
            if target is not None and screen is not None:
                try:
                    sw, sh = screen.get_size()
                    # determine target center (use player's width/height if set,
                    # otherwise fallback to texture size if available)
                    try:
                        tw = target.width if getattr(target, 'width', None) is not None else (
                            target.surf.get_width() if getattr(target, 'surf', None) is not None else 0
                        )
                    except Exception:
                        tw = 0
                    try:
                        th = target.height if getattr(target, 'height', None) is not None else (
                            target.surf.get_height() if getattr(target, 'surf', None) is not None else 0
                        )
                    except Exception:
                        th = 0

                    tx = float(getattr(target, 'x', 0)) + tw / 2.0
                    ty = float(getattr(target, 'y', 0)) + th / 2.0

                    cam_x = tx - (sw / 2.0)
                    cam_y = ty - (sh / 2.0)
                    cam_offset = (int(cam_x), int(cam_y))
                except Exception:
                    cam_offset = (0, 0)
        except Exception:
            cam_offset = (0, 0)

        # clear the screen each frame so previous drawings (like old player
        # positions) are removed. This uses _fill_with_texture which will apply
        # a background texture if one is set, otherwise fills with the color.
        try:
            screen = pygame.display.get_surface()
            if screen is not None:
                try:
                    _fill_with_texture(screen, (0, 0, 0), cam_offset)
                except Exception:
                    # fallback to plain fill
                    try:
                        screen.fill((0, 0, 0))
                    except Exception:
                        pass
        except Exception:
            pass

        # call user update callback to draw scene-specific elements.
        # If the callback accepts a camera offset (3rd argument), try calling
        # with it; otherwise fall back to the 2-argument form.
        if update_callback is not None:
            try:
                screen = pygame.display.get_surface()
                try:
                    update_callback(screen, dt, cam_offset)
                except TypeError:
                    update_callback(screen, dt)
            except Exception:
                # Don't crash the helper loop for user code errors
                pass

        # update and draw registered entities (respect camera offset)
        try:
            for e in list(_entities):
                try:
                    e.update(dt)
                except Exception:
                    pass
        except Exception:
            pass

        # draw entities and players, entities first
        try:
            screen = pygame.display.get_surface()
            if screen is not None:
                # entities
                for e in sorted(list(_entities), key=lambda o: getattr(o, 'layer', 0)):
                    try:
                        e.draw(screen, cam_offset)
                    except Exception:
                        pass

                # players
                for p in list(_players):
                    try:
                        p.draw(screen, cam_offset)
                    except Exception:
                        pass
        except Exception:
            pass

        try:
            pygame.display.flip()
        except pygame.error:
            # If the display was closed unexpectedly, stop the loop
            running = False

    try:
        pygame.quit()
    except Exception:
        pass

def close():
    """Programmatically close the window and shut down pygame.

    - Posts a QUIT event so `wait_loop()` will notice and stop.
    - Attempts to quit the display and pygame safely.
    """
    try:
        # Post a QUIT event to signal any running loop
        pygame.event.post(pygame.event.Event(pygame.QUIT))
    except Exception:
        pass

    try:
        pygame.display.quit()
    except Exception:
        pass

    try:
        pygame.quit()
    except Exception:
        pass


def color_callback(colors=None, start_index=0):
    """Return an update callback that lets beginners switch background colors.

    Usage:
        cb = color_callback()
        wait_loop(cb)

    Keys handled:
      - R -> set to first color (red by default)
      - G -> set to second color (green by default)
      - B -> set to third color (blue by default)
      - SPACE -> cycle to next color

    `colors` should be an iterable of RGB tuples. If omitted, defaults to
    [red, green, blue, white, black]. `start_index` selects initial color.
    """
    if colors is None:
        colors = [
            (255, 0, 0),
            (0, 255, 0),
            (0, 0, 255),
            (255, 255, 255),
            (0, 0, 0),
        ]
    else:
        # make a list copy to be safe
        colors = list(colors)

    idx = int(start_index) % len(colors) if colors else 0

    prev = {"r": False, "g": False, "b": False, "space": False}

    def update(screen, dt, cam_offset=(0, 0)):
        nonlocal idx
        if screen is None:
            return

        keys = pygame.key.get_pressed()

        # single-press detection
        if keys[pygame.K_r] and not prev["r"]:
            idx = 0 if len(colors) > 0 else idx
        if keys[pygame.K_g] and not prev["g"]:
            idx = 1 if len(colors) > 1 else idx
        if keys[pygame.K_b] and not prev["b"]:
            idx = 2 if len(colors) > 2 else idx
        if keys[pygame.K_SPACE] and not prev["space"]:
            if len(colors) > 0:
                idx = (idx + 1) % len(colors)

        prev["r"] = keys[pygame.K_r]
        prev["g"] = keys[pygame.K_g]
        prev["b"] = keys[pygame.K_b]
        prev["space"] = keys[pygame.K_SPACE]

        # fill the surface and apply background texture if present
        try:
            _fill_with_texture(screen, colors[idx], cam_offset)
        except Exception:
            # be defensive: ignore if surface is invalid
            pass

    return update

# Player support (simple registry + draw-on-wait_loop)
_players = []
# Generic entities registry (cubes, objects, etc.)
_entities = []

# Simple camera state. If `target` is a Player, the camera will follow it.
_camera = {
    'target': None,
}

class Player:
    """Simple player object that knows its position and texture.

    camera: 'stay' or 'follow'
    """
    def __init__(self, x=0, y=0, texture=None, camera='stay', width=None, height=None, movement=None, speed=None):
        self.x = int(x)
        self.y = int(y)
        self.camera = camera
        self.surf = None
        # desired draw size (optional)
        self.width = int(width) if width is not None else None
        self.height = int(height) if height is not None else None
        if texture is not None:
            self.set_texture(texture)

        # optional automatic movement binding: `movement` may be a string like
        # "wsad" or "arrows". We look up the module-level `movement` helper
        # and call it to bind keys for this player.
        if movement is not None:
            try:
                mov_fn = globals().get('movement')
                if callable(mov_fn):
                    sp = speed if speed is not None else 200
                    try:
                        mov_fn(self, movement, sp)
                    except Exception:
                        pass
            except Exception:
                pass

        # If camera requested as 'follow', register this player as camera target
        try:
            if camera == 'follow':
                _camera['target'] = self
        except Exception:
            pass

    def set_texture(self, img_or_path):
        try:
            if isinstance(img_or_path, str):
                s = load_texture(img_or_path)
            else:
                s = img_or_path
            self.surf = s
        except Exception:
            self.surf = None

    def draw(self, screen, cam_offset=(0, 0)):
        """Draw the player to `screen`, applying camera offset (cam_offset).

        `cam_offset` is a tuple (cam_x, cam_y) that will be subtracted from
        the player's world coordinates so that the camera can move independently
        of world positions.
        """
        if screen is None:
            return
        try:
            ox, oy = cam_offset
            draw_x = int(self.x - ox)
            draw_y = int(self.y - oy)

            if self.surf is not None:
                if self.width is not None and self.height is not None:
                    try:
                        # Use nearest-neighbor scaling for a pixelated look
                        scaled = pygame.transform.scale(self.surf, (self.width, self.height))
                    except Exception:
                        try:
                            scaled = pygame.transform.scale(self.surf, (self.width, self.height))
                        except Exception:
                            scaled = self.surf
                    screen.blit(scaled, (draw_x, draw_y))
                else:
                    screen.blit(self.surf, (draw_x, draw_y))
            else:
                # fallback: draw a small magenta rectangle
                w = self.width if self.width is not None else 16
                h = self.height if self.height is not None else 16
                pygame.draw.rect(screen, (255, 0, 255), (draw_x, draw_y, w, h))
        except Exception:
            return

    def destroy(self):
        try:
            _players.remove(self)
        except Exception:
            pass
        try:
            if _camera.get('target') is self:
                _camera['target'] = None
        except Exception:
            pass


class Entity:
    """Generic world object.

    - `parallax` controls how much the entity is affected by camera movement
      (1.0 = moves with camera, 0.0 = fixed to screen).
    - `layer` controls draw order (lower drawn first).
    """
    def __init__(self, x=0, y=0, width=16, height=16, texture=None, parallax=1.0, layer=0, solid=False):
        self.x = float(x)
        self.y = float(y)
        self.width = int(width) if width is not None else None
        self.height = int(height) if height is not None else None
        self.parallax = float(parallax)
        self.layer = int(layer)
        self.solid = bool(solid)
        self.surf = None
        if texture is not None:
            try:
                if isinstance(texture, str):
                    self.surf = load_texture(texture)
                else:
                    self.surf = texture
            except Exception:
                self.surf = None

    def update(self, dt):
        """Override in subclasses for per-frame logic."""
        return

    def draw(self, screen, cam_offset=(0, 0)):
        if screen is None:
            return
        try:
            cx, cy = cam_offset
            # apply parallax: entity appears to move at fraction of camera
            draw_x = int(self.x - cx * self.parallax)
            draw_y = int(self.y - cy * self.parallax)

            if self.surf is not None:
                if self.width is not None and self.height is not None:
                    try:
                        # Use nearest-neighbor scaling for a pixelated look
                        scaled = pygame.transform.scale(self.surf, (self.width, self.height))
                    except Exception:
                        try:
                            scaled = pygame.transform.scale(self.surf, (self.width, self.height))
                        except Exception:
                            scaled = self.surf
                    screen.blit(scaled, (draw_x, draw_y))
                else:
                    screen.blit(self.surf, (draw_x, draw_y))
            else:
                w = self.width if self.width is not None else 16
                h = self.height if self.height is not None else 16
                pygame.draw.rect(screen, (200, 200, 200), (draw_x, draw_y, w, h))
        except Exception:
            return


def entity(x=0, y=0, width=16, height=16, texture=None, parallax=1.0, layer=0, solid=False):
    """Create a generic entity (cube/object) and register it for drawing.

    Returns the created `Entity` instance.
    """
    e = Entity(x=x, y=y, width=width, height=height, texture=texture, parallax=parallax, layer=layer, solid=solid)
    _entities.append(e)
    return e


def object(name_or_unused=None, x=0, y=0, width=16, height=16, texture=None, parallax=1.0, layer=0, solid=False):
    """Alias for `entity` to match `object(...)` usage. The first argument
    can be used as a semantic name (ignored by implementation).
    """
    return entity(x=x, y=y, width=width, height=height, texture=texture, parallax=parallax, layer=layer, solid=solid)


def player(camera='stay', x=0, y=0, texture=None, width=None, height=None, movement=None, speed=None):
    """Factory: create a Player, register it for automatic drawing, and return it.

    - `camera` currently supports only 'stay'.
    - `texture` may be a path or a Surface.
    """
    p = Player(x=x, y=y, texture=texture, camera=camera, width=width, height=height, movement=movement, speed=speed)
    _players.append(p)
    return p


def texture(img_or_path, x=64, y=64):
    try:
        # behave as blit helper when x,y provided
        if x is not None or y is not None:
            if isinstance(img_or_path, str):
                surf = load_texture(img_or_path)
            else:
                surf = img_or_path

            if surf is None:
                return None

            screen = pygame.display.get_surface()
            if screen is None:
                return None

            rect = screen.blit(surf, (x, y))
            return rect

        # if x and y omitted: just return Surface (convenience), no side-effects
        if isinstance(img_or_path, str):
            return load_texture(img_or_path)
        else:
            return img_or_path
    except Exception:
        return None


def _key_name_to_code(name):
    """Convert a key name (like 'a', 'left', 'space') to pygame key code.

    Uses `pygame.key.key_code` when available, falls back to ord for single
    characters.
    """
    try:
        return pygame.key.key_code(name)
    except Exception:
        try:
            if isinstance(name, str) and len(name) == 1:
                return ord(name.lower())
        except Exception:
            pass
    return None


def key_down(key, handler, *args, repeat=True, **kwargs):
    """Register `handler` to be called every frame while `key` is held down.

    - `key` can be a pygame key code (int) or a name string like 'a', 'left', 'space'.
    - `handler` is a callable. It will be called with `*args, **kwargs` each frame.
      If the callable accepts a `dt` keyword, the frame delta (seconds) will be
      passed as `dt`.
    - `repeat` currently unused (reserved).
    """
    code = key if isinstance(key, int) else _key_name_to_code(key)
    if code is None:
        return False
    _key_down_handlers.append({
        'key': code,
        'handler': handler,
        'args': args,
        'kwargs': kwargs,
        'repeat': repeat,
    })
    return True


def key_unbind(handler=None, key=None):
    """Unbind handlers by function or by key code/name."""
    to_remove = []
    for h in list(_key_down_handlers):
        if handler is not None and h['handler'] == handler:
            to_remove.append(h)
        elif key is not None:
            code = key if isinstance(key, int) else _key_name_to_code(key)
            if code == h['key']:
                to_remove.append(h)
    for h in to_remove:
        try:
            _key_down_handlers.remove(h)
        except Exception:
            pass
    return len(to_remove) > 0


def _move_player(player, dx, dy, speed, dt=None):
    if dt is None:
        return
    try:
        # distance to move
        dist_x = dx * speed * dt
        dist_y = dy * speed * dt
        _try_move(player, dist_x, dist_y)
    except Exception:
        pass


def _get_rect(obj):
    """Return pygame.Rect for an Entity or Player in world coordinates."""
    try:
        w = getattr(obj, 'width', None)
        h = getattr(obj, 'height', None)
        if w is None or h is None:
            # try surface size
            s = getattr(obj, 'surf', None)
            if s is not None:
                w = s.get_width()
                h = s.get_height()
            else:
                w = 16
                h = 16
        x = float(getattr(obj, 'x', 0))
        y = float(getattr(obj, 'y', 0))
        return pygame.Rect(int(x), int(y), int(w), int(h))
    except Exception:
        return pygame.Rect(0, 0, 0, 0)


def _entity_solid_collision(rect, ignore=None):
    """Return first solid entity colliding with rect, or None."""
    try:
        for e in _entities:
            if e is ignore:
                continue
            if not getattr(e, 'solid', False):
                continue
            er = _get_rect(e)
            if rect.colliderect(er):
                return e
    except Exception:
        pass
    return None


def _try_move(player, dx, dy):
    """Try to move `player` by dx,dy in world coords; block against solid entities.

    Simple axis-aligned collision: move X then Y and revert axis if collision.
    """
    try:
        # ensure player has numeric x,y
        px = float(getattr(player, 'x', 0))
        py = float(getattr(player, 'y', 0))

        # attempt X
        player.x = px + dx
        rect = _get_rect(player)
        col = _entity_solid_collision(rect, ignore=player)
        if col is not None:
            # revert X
            player.x = px

        # attempt Y
        player.y = py + dy
        rect = _get_rect(player)
        col = _entity_solid_collision(rect, ignore=player)
        if col is not None:
            # revert Y
            player.y = py
    except Exception:
        try:
            # best-effort fallback
            player.x = px
            player.y = py
        except Exception:
            pass


def key_bind_player_move(key, player, direction, speed):
    """Convenience: bind a key to move `player` in `direction` at `speed`.

    `direction` is one of: 'left','right','up','down'.
    """
    mapping = {
        'left': (-1, 0),
        'right': (1, 0),
        'up': (0, -1),
        'down': (0, 1),
    }
    if direction not in mapping:
        return False
    dx, dy = mapping[direction]
    return key_down(key, _move_player, player, dx, dy, speed)


def movement(player, keys, speed):
    """Bind movement keys to `player` using a short string.

    Examples:
      - `movement(p, "wsad", speed)` binds 'w'->up, 's'->down, 'a'->left, 'd'->right
      - The string may contain any subset of these letters; other characters are ignored.

    `player` should be a `Player` instance returned by `player(...)` and
    `speed` is pixels per second.
    """
    if player is None:
        return False
    if not isinstance(keys, str):
        return False

    # normalize
    ks = keys.lower()
    bound = False

    # map characters to directions
    for ch in ks:
        if ch == "w":
            key_bind_player_move("w", player, "up", speed)
            bound = True
        elif ch == "s":
            key_bind_player_move("s", player, "down", speed)
            bound = True
        elif ch == "a":
            key_bind_player_move("a", player, "left", speed)
            bound = True
        elif ch == "d":
            key_bind_player_move("d", player, "right", speed)
            bound = True
        # allow also arrow letters if user included words like 'arrows'
        elif ch == "l":
            # interpret 'l' as left if user typed 'left' shorthand
            key_bind_player_move("left", player, "left", speed)
            bound = True
        elif ch == "r":
            key_bind_player_move("right", player, "right", speed)
            bound = True
        elif ch == "u":
            key_bind_player_move("up", player, "up", speed)
            bound = True
        elif ch == "b":
            key_bind_player_move("down", player, "down", speed)
            bound = True

    return bound


# Background texture support
_background = {
    "surf": None,
    "mode": "tile",  # tile, stretch, center
    "alpha": 255,
}


def background(img_or_path, mode="tile", alpha=255):
    """Set a global background texture used by library helpers.

    - `img_or_path` may be a path (str) or a `pygame.Surface`.
    - `mode` controls how the texture is applied: `tile`, `stretch`, or `center`.
    - `alpha` (0-255) sets the overall alpha for the texture; 255 means opaque.
    """
    try:
        if isinstance(img_or_path, str):
            surf = load_texture(img_or_path)
        else:
            surf = img_or_path

        if surf is None:
            return False

        _background["surf"] = surf
        _background["mode"] = mode if mode in ("tile", "stretch", "center") else "tile"
        try:
            _background["alpha"] = int(alpha)
        except Exception:
            _background["alpha"] = 255
        # If a display surface exists, apply texture immediately so
        # calling `background(...)` takes effect without an extra fill.
        try:
            screen = pygame.display.get_surface()
            if screen is not None:
                try:
                    _apply_texture_on_surface(screen, None)
                    pygame.display.flip()
                except Exception:
                    pass
        except Exception:
            pass

        return True
    except Exception:
        return False


def clear_background_texture():
    """Clear any global background texture."""
    _background["surf"] = None


def _fill_with_texture(screen, color, cam_offset=(0, 0)):
    """Fill `screen` with `color` and apply the global background texture if set.

    This helper is used by `color_callback` and other library helpers so that
    beginners get a consistent background behavior.
    """
    try:
        screen.fill(color)
    except Exception:
        return

    surf = _background.get("surf")
    if surf is None:
        return

    mode = _background.get("mode", "tile")
    alpha = _background.get("alpha", 255)

    try:
        # Prepare surface to blit (respect alpha)
        if alpha != 255:
            try:
                blit_surf = surf.copy()
                blit_surf.set_alpha(alpha)
            except Exception:
                blit_surf = surf
        else:
            blit_surf = surf

        sw, sh = screen.get_size()
        tw, th = blit_surf.get_size()

        cx, cy = cam_offset if cam_offset is not None else (0, 0)

        if mode == "stretch":
            try:
                scaled = pygame.transform.smoothscale(blit_surf, (sw, sh))
            except Exception:
                scaled = pygame.transform.scale(blit_surf, (sw, sh))
            screen.blit(scaled, (0, 0))
        elif mode == "center":
            x = (sw - tw) // 2 - int(cx)
            y = (sh - th) // 2 - int(cy)
            screen.blit(blit_surf, (x, y))
        else:  # tile
            # tile the texture across the screen, offset by camera so the
            # texture appears to move with the world.
            try:
                start_x = - (int(cx) % tw)
            except Exception:
                start_x = 0
            try:
                start_y = - (int(cy) % th)
            except Exception:
                start_y = 0

            for y in range(start_y, sh, th):
                for x in range(start_x, sw, tw):
                    screen.blit(blit_surf, (x, y))
    except Exception:
        # defensive: don't raise for user convenience
        return


# Monkey-patch Surface.fill so that when beginners call `screen.fill(...)`
# the library will also apply the background texture automatically for the
# display surface. This makes the API more beginner-friendly.
_orig_surface_fill = pygame.Surface.fill


def _apply_texture_on_surface(surface, color):
    """Apply only the background texture blits to `surface` (without filling).

    This is used by the patched fill wrapper to avoid recursion.
    """
    surf = _background.get("surf")
    if surf is None:
        return

    mode = _background.get("mode", "tile")
    alpha = _background.get("alpha", 255)
    try:
        if alpha != 255:
            try:
                blit_surf = surf.copy()
                blit_surf.set_alpha(alpha)
            except Exception:
                blit_surf = surf
        else:
            blit_surf = surf

        sw, sh = surface.get_size()
        tw, th = blit_surf.get_size()

        if mode == "stretch":
            try:
                scaled = pygame.transform.smoothscale(blit_surf, (sw, sh))
            except Exception:
                scaled = pygame.transform.scale(blit_surf, (sw, sh))
            surface.blit(scaled, (0, 0))
        elif mode == "center":
            x = (sw - tw) // 2
            y = (sh - th) // 2
            surface.blit(blit_surf, (x, y))
        else:  # tile
            for y in range(0, sh, th):
                for x in range(0, sw, tw):
                    surface.blit(blit_surf, (x, y))
    except Exception:
        return


def _patched_fill(self, color, *args, **kwargs):
    # call original fill
    res = _orig_surface_fill(self, color, *args, **kwargs)

    try:
        # only apply texture to the display surface to avoid surprising behavior
        if pygame.display.get_surface() is self and _background.get("surf") is not None:
            _apply_texture_on_surface(self, color)
    except Exception:
        pass

    return res


try:
    pygame.Surface.fill = _patched_fill
except Exception:
    # If we can't monkey-patch for any reason, library still works without it.
    pass


def fill(screen, color):
    """Convenience wrapper to fill a surface while ensuring background texture
    behavior is applied. Accepts color as a name ("red") or RGB tuple.
    """
    # allow color as name
    if isinstance(color, str):
        name = color.lower()
        simple = {
            "red": (255, 0, 0),
            "green": (0, 255, 0),
            "blue": (0, 0, 255),
            "white": (255, 255, 255),
            "black": (0, 0, 0),
        }
        color_value = simple.get(name, (0, 0, 0))
    else:
        color_value = color

    try:
        screen.fill(color_value)
    except Exception:
        pass


def wait(seconds, fps=60, update_callback=None):
    """Wait for `seconds` while keeping the window responsive.

    This helper is useful for beginners who want to pause but don't want the
    window to become unresponsive. It processes events and optionally calls
    `update_callback(screen, dt)` each frame.

    Args:
        seconds (float): number of seconds to wait.
        fps (int): frame rate cap while waiting (default 60).
        update_callback (callable): optional callback called each frame with
            `(screen, dt)` where `dt` is seconds since last frame.
    """
    try:
        seconds = float(seconds)
    except Exception:
        return

    if seconds <= 0:
        return

    if not pygame.get_init():
        pygame.init()

    clock = pygame.time.Clock()
    elapsed = 0.0
    while elapsed < seconds:
        dt = clock.tick(fps) / 1000.0
        elapsed += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                # allow user to close window while waiting
                return

        if update_callback is not None:
            try:
                screen = pygame.display.get_surface()
                update_callback(screen, dt)
            except Exception:
                pass

        try:
            pygame.display.flip()
        except pygame.error:
            # if display closed unexpectedly, stop waiting
            return