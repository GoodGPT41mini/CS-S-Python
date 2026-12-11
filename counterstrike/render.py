"""Actual OpenGL geometry renderer. All artwork is generated in code."""
import math
import random
import pygame
from OpenGL.GL import *
from .game import GRID, WIDTH, HEIGHT, SITES, WEAPONS


def box(x1, y1, z1, x2, y2, z2, color, textured=False):
    # Independently shaded faces give a readable, deliberately stylised 3D world.
    faces = [((0, 1, 0), 1.08, ((x1,y2,z1),(x1,y2,z2),(x2,y2,z2),(x2,y2,z1))),
             ((0, 0, 1), .82, ((x1,y1,z2),(x2,y1,z2),(x2,y2,z2),(x1,y2,z2))),
             ((0, 0,-1), .72, ((x2,y1,z1),(x1,y1,z1),(x1,y2,z1),(x2,y2,z1))),
             ((1, 0, 0), .92, ((x2,y1,z2),(x2,y1,z1),(x2,y2,z1),(x2,y2,z2))),
             ((-1,0, 0), .78, ((x1,y1,z1),(x1,y1,z2),(x1,y2,z2),(x1,y2,z1))),
             ((0,-1, 0), .55, ((x1,y1,z1),(x2,y1,z1),(x2,y1,z2),(x1,y1,z2)))]
    glBegin(GL_QUADS)
    for normal, shade, vertices in faces:
        glColor3f(*(min(1, c * shade) for c in color)); glNormal3f(*normal)
        for uv, v in zip(((0,0), (1,0), (1,1), (0,1)), vertices):
            if textured: glTexCoord2f(*uv)
            glVertex3f(*v)
    glEnd()


def perspective(fov, aspect, near, far):
    top = near * math.tan(math.radians(fov) / 2)
    glFrustum(-top * aspect, top * aspect, -top, top, near, far)


class Renderer:
    def __init__(self, width, height):
        self.width = width; self.height = height
        self.font = pygame.font.SysFont('dejavusans', 18, bold=True)
        self.small = pygame.font.SysFont('dejavusans', 14, bold=True)
        self.big = pygame.font.SysFont('dejavusans', 29, bold=True)
        self.hud = pygame.Surface((width, height), pygame.SRCALPHA)
        self.hud_texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.hud_texture)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glEnable(GL_DEPTH_TEST); glEnable(GL_CULL_FACE)
        glClearColor(.56, .68, .73, 1)
        self.wall_texture = self.make_texture('wall')
        self.ground_texture = self.make_texture('ground')
        self.wood_texture = self.make_texture('wood')
        self.world = glGenLists(1)
        glNewList(self.world, GL_COMPILE)
        self.build_world()
        glEndList()

    def make_texture(self, kind):
        # Original materials drawn locally; no game resources are loaded.
        rng = random.Random({'wall': 14, 'ground': 32, 'wood': 78}[kind])
        surface = pygame.Surface((128, 128))
        base = {'wall': 204, 'ground': 192, 'wood': 190}[kind]
        surface.fill((base, base, base))
        for _ in range(3500):
            x, y = rng.randrange(128), rng.randrange(128)
            v = max(100, min(255, base + rng.randrange(-30, 26)))
            surface.set_at((x, y), (v, v, v))
        if kind == 'wall':
            for y in range(0, 128, 32):
                pygame.draw.line(surface, (149,149,149), (0,y), (127,y), 2)
                for x in range(-32 if y % 64 else 0, 128, 64):
                    pygame.draw.line(surface, (157,157,157), (x,y), (x,y+31), 2)
        elif kind == 'ground':
            for y in (0, 64): pygame.draw.line(surface,(160,160,160),(0,y),(127,y),2)
            for x in (0, 64): pygame.draw.line(surface,(160,160,160),(x,0),(x,127),2)
            for _ in range(40):
                x,y=rng.randrange(128),rng.randrange(128)
                pygame.draw.line(surface,(175,175,175),(x,y),(x+rng.randrange(2,7),y+1),1)
        else:
            for y in range(0,128,26):
                pygame.draw.line(surface,(115,115,115),(0,y),(127,y),3)
            for _ in range(35):
                y=rng.randrange(128); x=rng.randrange(110)
                pygame.draw.line(surface,(153,153,153),(x,y),(x+rng.randrange(5,19),y),1)
        tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, 128, 128, 0, GL_RGB, GL_UNSIGNED_BYTE,
                     pygame.image.tostring(surface, 'RGB', True))
        return tex

    def build_world(self):
        box(-10, -.24, -10, WIDTH+10, -.03, HEIGHT+10, (.43,.42,.37))
        glEnable(GL_TEXTURE_2D); glBindTexture(GL_TEXTURE_2D, self.ground_texture)
        for z in range(HEIGHT):
            for x in range(WIDTH):
                v = ((x * 7 + z * 13) % 6) * .009
                box(x,-.025,z,x+1,-.015,z+1,(.70+v,.67+v,.59+v),True)
        glBindTexture(GL_TEXTURE_2D, self.wall_texture)
        for z in range(HEIGHT):
            for x in range(WIDTH):
                if GRID[z][x] != 1: continue
                boundary = x in (0, WIDTH-1) or z in (0, HEIGHT-1)
                color = (.63,.59,.51) if boundary else (.72,.67,.56)
                box(x,0,z,x+1,3.4,z+1,color,True)
        glDisable(GL_TEXTURE_2D)
        for z in range(1, HEIGHT-1):
            for x in range(1, WIDTH-1):
                if GRID[z][x] == 1:
                    # Windows appear only on exterior faces, never on touching blocks.
                    if GRID[z+1][x] == 0: self.window(x,z,'south')
                    if GRID[z-1][x] == 0: self.window(x,z,'north')
                    if GRID[z][x+1] == 0: self.window(x,z,'east')
                    if GRID[z][x-1] == 0: self.window(x,z,'west')
                    box(x,3.30,z,x+1,3.43,z+1,(.46,.43,.37))
                elif GRID[z][x] == 2:
                    self.crate(x,z)
        # Site markings: broad rings, visible from the air and as ground paint.
        for sx, sz in SITES:
            glColor3f(.65,.22,.15)
            glBegin(GL_QUAD_STRIP)
            for i in range(33):
                angle = i * math.tau / 32
                for radius in (.83,.72):
                    glVertex3f(sx+math.cos(angle)*radius,.005,sz+math.sin(angle)*radius)
            glEnd()
            box(sx-.07,.006,sz-.48,sx+.07,.011,sz+.48,(.67,.23,.16))
            box(sx-.48,.006,sz-.07,sx+.48,.011,sz+.07,(.67,.23,.16))

    def window(self, x, z, side):
        # Flush glass panels and lintels are decoration on collision-solid buildings.
        frame=(.29,.28,.25); glass=(.25,.34,.36); shine=(.40,.48,.47)
        if side in ('north','south'):
            edge = z-.014 if side == 'north' else z+1+.014
            box(x+.15,1.65,edge-.012,x+.85,2.58,edge+.012,frame)
            box(x+.20,1.71,edge-.023,x+.80,2.52,edge+.023,glass)
            box(x+.48,1.70,edge-.03,x+.52,2.53,edge+.03,frame)
            box(x+.22,2.36,edge-.032,x+.34,2.39,edge+.032,shine)
            box(x+.09,2.62,edge-.045,x+.91,2.69,edge+.045,(.53,.50,.43))
        else:
            edge = x-.014 if side == 'west' else x+1+.014
            box(edge-.012,1.65,z+.15,edge+.012,2.58,z+.85,frame)
            box(edge-.023,1.71,z+.20,edge+.023,2.52,z+.80,glass)
            box(edge-.03,1.70,z+.48,edge+.03,2.53,z+.52,frame)
            box(edge-.032,2.36,z+.22,edge+.032,2.39,z+.34,shine)
            box(edge-.045,2.62,z+.09,edge+.045,2.69,z+.91,(.53,.50,.43))

    def crate(self, x, z):
        glEnable(GL_TEXTURE_2D); glBindTexture(GL_TEXTURE_2D,self.wood_texture)
        box(x+.05,0,z+.05,x+.95,1.13,z+.95,(.55,.40,.25),True)
        glDisable(GL_TEXTURE_2D)
        for y in (.16,.91):
            box(x+.03,y,z+.03,x+.97,y+.08,z+.97,(.30,.23,.17))
        for xx in (.16,.78):
            box(x+xx,.02,z+.025,x+xx+.06,1.12,z+.975,(.37,.27,.18))
        for zz in (.16,.78):
            box(x+.025,.02,z+zz,x+.975,1.12,z+zz+.06,(.37,.27,.18))

    def actor(self, a, now):
        glPushMatrix(); glTranslatef(a.x, 0, a.z); glRotatef(-math.degrees(a.yaw), 0, 1, 0)
        uniform = (.22,.31,.35) if a.team == 'CT' else (.43,.37,.28)
        trousers = (.17,.21,.22) if a.team == 'CT' else (.31,.29,.25)
        skin = (.67,.50,.37); dark=(.12,.14,.14)
        # Jointed legs swing around the hips while moving.
        stride = math.sin(a.walk_phase) * 21 if a.moving else 0
        for side, swing in ((-1,stride),(1,-stride)):
            glPushMatrix(); glTranslatef(0,.76,side*.105); glRotatef(swing,0,0,1)
            box(-.105,-.68,-.075,.105,0,.075,trousers)
            box(-.12,-.75,-.085,.20,-.64,.085,(.12,.12,.11))
            box(.08,-.42,-.08,.13,-.27,.08,(.27,.28,.26))
            glPopMatrix()
        box(-.20,.72,-.23,.20,1.34,.23,uniform)
        box(-.22,.82,-.24,.23,1.23,.24,(.17,.20,.19))
        box(-.25,.91,-.20,-.20,1.27,.20,(.23,.26,.24))  # pack
        for zz in (-.15, -.03, .09):
            box(.22,.85,zz,.27,1.05,zz+.09,(.31,.32,.27))
        box(-.13,1.34,-.14,.13,1.60,.14,skin)
        box(-.16,1.53,-.18,.16,1.72,.18,uniform)
        box(.12,1.47,-.145,.17,1.55,.145,dark)  # visor
        # Arms extend toward the weapon instead of hanging as vertical blocks.
        for side in (-1,1):
            glPushMatrix(); glTranslatef(.0,1.25,side*.27); glRotatef(-38,0,0,1)
            box(-.10,-.36,-.08,.10,0,.08,uniform)
            box(-.10,-.39,-.085,.10,-.30,.085,(.20,.22,.20))
            glPopMatrix()
        box(.06,1.02,-.09,.57,1.11,.09,dark)
        box(.36,1.07,-.045,.68,1.12,.045,(.17,.18,.17))
        box(.18,.90,-.06,.28,1.03,.06,dark)
        glPopMatrix()

    def sky(self):
        glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity(); glOrtho(0,1,0,1,-1,1)
        glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
        glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE)
        glBegin(GL_QUADS)
        glColor3f(.72,.78,.76); glVertex2f(0,0); glVertex2f(1,0)
        glColor3f(.36,.53,.63); glVertex2f(1,1); glVertex2f(0,1)
        glEnd()
        glEnable(GL_CULL_FACE); glEnable(GL_DEPTH_TEST)
        glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)

    def draw(self, game, yaw, pitch, eye_height, paused, buy_menu, scoreboard, elapsed, muzzle):
        w,h = self.width,self.height
        glViewport(0,0,w,h); glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.sky()
        glEnable(GL_FOG); glFogi(GL_FOG_MODE, GL_LINEAR)
        glFogfv(GL_FOG_COLOR, (.72,.78,.76,1)); glFogf(GL_FOG_START, 22); glFogf(GL_FOG_END, 55)
        glMatrixMode(GL_PROJECTION); glLoadIdentity(); perspective(75, w/h, .05, 90)
        glMatrixMode(GL_MODELVIEW); glLoadIdentity()
        p = game.player
        camera = p
        if not p.alive:
            camera = next((a for a in game.actors if a.team == 'CT' and a.alive), p)
            yaw = camera.yaw; pitch = 0; eye_height = 1.55
        glRotatef(-math.degrees(pitch), 1, 0, 0)
        glRotatef(90 + math.degrees(yaw), 0, 1, 0)
        glTranslatef(-camera.x, -eye_height, -camera.z)
        glCallList(self.world)
        for a in game.actors:
            if a.alive and a is not camera: self.actor(a, elapsed)
        if game.bomb:
            x,z = game.bomb
            box(x-.16,.03,z-.12,x+.16,.17,z+.12,(.13,.13,.12))
            color = (1,.05,.02) if int(elapsed*4)%2 else (.3,.02,.01)
            box(x-.04,.17,z-.04,x+.04,.20,z+.04,color)
        glDisable(GL_FOG)
        if p.alive: self.weapon(p.weapon, muzzle)
        self.draw_hud(game, paused, buy_menu, scoreboard, elapsed)

    def weapon(self, kind, muzzle):
        # Model is genuinely 3D, rendered in camera space with a fresh depth buffer.
        glClear(GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        glPushMatrix(); glTranslatef(.38,-.34,-.72); glRotatef(-5,1,0,0); glRotatef(-5,0,1,0)
        metal=(.17,.18,.17); dark=(.09,.10,.10); hand=(.43,.34,.27)
        box(.02,-.16,.08,.18,-.02,.29,hand)
        box(-.14,-.13,-.36,-.02,-.02,-.13,hand)
        box(-.10,-.02,-.42,.12,.12,.12,metal)
        box(-.07,.12,-.30,.09,.16,.08,dark)
        box(-.07,-.20,-.03,.08,-.02,.08,dark)
        box(-.03,-.22,-.18,.08,-.02,-.08,dark)
        if kind != 'pistol':
            box(-.045,.02,-.75,.045,.09,-.40,dark)
            box(-.07,-.08,-.47,.09,.02,-.18, (.22,.20,.17))
            box(-.08,-.08,.12,.09,.04,.39,(.23,.21,.18))
        else: box(-.06,.02,-.55,.06,.10,-.40,dark)
        if muzzle:
            box(-.09,-.01,-.86,.09,.16,-.70,(1,.75,.18))
        glPopMatrix()

    def text(self, text, x, y, color=(235,235,220), font=None, center=False):
        img = (font or self.font).render(str(text), True, color)
        if center: x -= img.get_width()//2
        self.hud.blit(img,(int(x),int(y)))

    def draw_hud(self, game, paused, buy_menu, scoreboard, elapsed):
        h = self.hud; h.fill((0,0,0,0)); w, ht = self.width, self.height
        p = game.player
        pygame.draw.rect(h,(10,15,18,180),(w//2-140,12,280,48),border_radius=4)
        time_left = game.bomb_timer if game.bomb else game.time_left
        self.text('CT  %d' % game.score['CT'],w//2-125,24,(139,190,217))
        self.text('%02d:%02d' % (int(time_left)//60,int(time_left)%60),w//2,24,(255,110,80) if game.bomb else (240,235,212),center=True)
        self.text('%d  T' % game.score['T'],w//2+76,24,(222,188,116))
        if game.message_time: self.text(game.message,w//2,75,(255,220,140),self.font,True)
        if game.bomb and game.defuse_progress:
            self.text('DEFUSING %.1f / 5.0' % game.defuse_progress,w//2,ht//2+45,(130,220,235),self.small,True)
        if not p.alive: self.text('ELIMINATED  -  SPECTATING TEAMMATE',w//2,ht-125,(255,150,130),self.font,True)
        pygame.draw.rect(h,(12,17,20,180),(14,ht-74,280,60),border_radius=5)
        self.text('HP %d' % p.health,27,ht-62,(230,230,220),self.big)
        self.text('ARMOR %d' % p.armor,150,ht-48,(170,195,203),self.small)
        pygame.draw.rect(h,(12,17,20,180),(w-270,ht-74,256,60),border_radius=5)
        self.text(WEAPONS[p.weapon]['name'],w-257,ht-61,(220,220,205))
        self.text('%d / %d' % (p.ammo,p.reserve),w-139,ht-62,(240,230,190),self.big)
        if p.reload_left: self.text('RELOADING',w//2,ht//2+30,(245,210,150),self.small,True)
        self.text('$%d' % game.money,18,150,(160,215,130))
        if game.buy_time: self.text('B  BUY  %ds' % game.buy_time,18,174,(210,215,195),self.small)
        # Crosshair is rendered in screen coordinates, independently of world geometry.
        cx,cy=w//2,ht//2
        for x1,y1,x2,y2 in [(cx-10,cy,cx-4,cy),(cx+4,cy,cx+10,cy),(cx,cy-10,cx,cy-4),(cx,cy+4,cx,cy+10)]:
            pygame.draw.line(h,(145,255,130),(x1,y1),(x2,y2),1)
        self.minimap(game)
        if paused or buy_menu or scoreboard:
            pygame.draw.rect(h,(7,12,15,225),(w//2-275,ht//2-170,550,340),border_radius=8)
            if paused:
                self.text('BREACH // OPENGL',w//2,ht//2-145,(235,220,178),self.big,True)
                for i,line in enumerate(['CLICK TO PLAY / RESUME', 'WASD move   |   MOUSE aim & fire', 'R reload   |   SPACE jump   |   SHIFT walk', 'E defuse   |   B buy   |   TAB scoreboard', 'ESC pause   |   Defend A and B']):
                    self.text(line,w//2,ht//2-75+i*33,(220,225,220),self.font if i==0 else self.small,True)
            elif buy_menu:
                self.text('BUY EQUIPMENT',w//2,ht//2-145,(235,220,178),self.big,True)
                for i,line in enumerate(['1   AR-4 rifle                $2700','2   SM-9 submachine gun      $1500','3   Armor                         $650','4   P9 pistol                          $0','B / ESC  CLOSE']):
                    self.text(line,w//2,ht//2-72+i*34,(225,225,210),self.font,True)
            else:
                self.text('SCOREBOARD',w//2,ht//2-150,(235,220,178),self.big,True)
                self.text('COUNTER-TERRORISTS          K / D                 TERRORISTS',w//2,ht//2-110,(180,200,200),self.small,True)
                for i in range(5):
                    a,b=game.actors[i],game.actors[i+5]
                    self.text('%-8s  %2d / %2d' % (a.name,a.kills,a.deaths),w//2-240,ht//2-78+i*32,(150,195,220),self.small)
                    self.text('%-8s  %2d / %2d' % (b.name,b.kills,b.deaths),w//2+45,ht//2-78+i*32,(220,190,125),self.small)
        glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity(); glOrtho(0,w,ht,0,-1,1)
        glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
        glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE); glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_TEXTURE_2D); glBindTexture(GL_TEXTURE_2D,self.hud_texture)
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,w,ht,0,GL_RGBA,GL_UNSIGNED_BYTE,pygame.image.tostring(h,'RGBA',False))
        glColor4f(1,1,1,1); glBegin(GL_QUADS)
        for u,v,x,y in [(0,0,0,0),(1,0,w,0),(1,1,w,ht),(0,1,0,ht)]: glTexCoord2f(u,v); glVertex2f(x,y)
        glEnd(); glDisable(GL_TEXTURE_2D); glDisable(GL_BLEND); glEnable(GL_DEPTH_TEST); glEnable(GL_CULL_FACE)
        glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)

    def minimap(self, game):
        s=4; ox=15; oy=12
        pygame.draw.rect(self.hud,(10,15,16,190),(ox-3,oy-3,WIDTH*s+6,HEIGHT*s+6))
        for z,row in enumerate(GRID):
            for x,tile in enumerate(row):
                if tile: pygame.draw.rect(self.hud,(125,125,110,200),(ox+x*s,oy+z*s,s,s))
        for i,(x,z) in enumerate(SITES): self.text('AB'[i],ox+x*s-3,oy+z*s-7,(250,140,85),self.small)
        for a in game.actors:
            if a.alive and a.team == 'CT':
                pygame.draw.circle(self.hud,(255,255,255) if a.player else (95,190,240),(int(ox+a.x*s),int(oy+a.z*s)),2)
        if game.bomb: pygame.draw.circle(self.hud,(255,60,45),(int(ox+game.bomb[0]*s),int(oy+game.bomb[1]*s)),3)
