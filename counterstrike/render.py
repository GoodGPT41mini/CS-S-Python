"""Actual OpenGL geometry renderer. All artwork is generated in code."""
import math
import pygame
from OpenGL.GL import *
from .game import GRID, WIDTH, HEIGHT, SITES, WEAPONS


def box(x1, y1, z1, x2, y2, z2, color):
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
        for v in vertices: glVertex3f(*v)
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
        glClearColor(.48, .65, .74, 1)
        self.world = glGenLists(1)
        glNewList(self.world, GL_COMPILE)
        self.build_world()
        glEndList()

    def build_world(self):
        # Tile geometry, not a billboard or a raycast. Walls have real height and depth.
        box(-10, -.22, -10, WIDTH + 10, -.02, HEIGHT + 10, (.48,.43,.34))
        for z in range(HEIGHT):
            for x in range(WIDTH):
                tile = GRID[z][x]
                if tile == 1:
                    variation = ((x * 17 + z * 11) % 7) * .006
                    box(x, 0, z, x+1, 3.4, z+1, (.60+variation,.53+variation,.41+variation))
                    # Top coping, and horizontal masonry bands.
                    box(x, 3.27, z, x+1, 3.4, z+1, (.42,.38,.32))
                    box(x, .62, z, x+1, .68, z+1, (.47,.42,.34))
                elif tile == 2:
                    box(x+.05, 0, z+.05, x+.95, 1.15, z+.95, (.36,.29,.20))
                    box(x+.03, .95, z+.03, x+.97, 1.04, z+.97, (.20,.17,.13))
                elif (x+z) % 2 == 0:
                    box(x, -.018, z, x+1, -.01, z+1, (.51,.46,.37))
        # Site paint consists of flat geometry on the floor.
        for sx, sz in SITES:
            box(sx-.75, .005, sz-.75, sx+.75, .014, sz+.75, (.65,.22,.15))
            box(sx-.58, .016, sz-.58, sx+.58, .02, sz+.58, (.51,.46,.37))
            box(sx-.07, .023, sz-.5, sx+.07, .027, sz+.5, (.7,.24,.16))
            box(sx-.5, .023, sz-.07, sx+.5, .027, sz+.07, (.7,.24,.16))

    def actor(self, a, now):
        glPushMatrix(); glTranslatef(a.x, 0, a.z); glRotatef(-math.degrees(a.yaw), 0, 1, 0)
        uniform = (.21,.31,.38) if a.team == 'CT' else (.40,.34,.23)
        trousers = (.16,.19,.21) if a.team == 'CT' else (.29,.27,.23)
        skin = (.67,.50,.37)
        box(-.18, 0, -.19, .18, .11, -.02, (.12,.12,.11))
        box(-.18, 0, .02, .18, .11, .19, (.12,.12,.11))
        box(-.14, .1, -.17, .14, .78, -.025, trousers)
        box(-.14, .1, .025, .14, .78, .17, trousers)
        box(-.20, .75, -.24, .20, 1.35, .24, uniform)
        box(.12, .86, -.22, .24, 1.22, .22, (.13,.15,.15))  # vest
        box(-.13, 1.35, -.16, .13, 1.63, .16, skin)
        box(-.16, 1.57, -.19, .16, 1.72, .19, uniform)
        box(-.12, .89, -.33, .14, 1.29, -.21, uniform)
        box(-.12, .89, .21, .14, 1.29, .33, uniform)
        box(.10, .99, -.25, .48, 1.08, -.15, (.12,.12,.11))
        glPopMatrix()

    def draw(self, game, yaw, pitch, eye_height, paused, buy_menu, scoreboard, elapsed, muzzle):
        w,h = self.width,self.height
        glViewport(0,0,w,h); glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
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
