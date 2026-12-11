"""Breach: an original small tactical FPS, using pygame and real OpenGL geometry."""
import math
import random
import sys
from array import array

import pygame
from pygame.locals import DOUBLEBUF, OPENGL
from counterstrike.game import Game


def make_sounds():
    """Generate simple effects at runtime; no external audio assets are used."""
    if not pygame.mixer.get_init(): return {}
    rate = pygame.mixer.get_init()[0]
    rng = random.Random(1234)
    sounds = {}
    for name, duration, freq, noise in [('shot',.11,85,.8),('hit',.08,650,.15),('buy',.12,720,.05),
                                       ('plant',.35,550,.02),('win',.45,580,.03),('lose',.45,180,.03),('round',.18,430,.03),('kill',.09,250,.1)]:
        samples = array('h')
        for i in range(int(rate*duration)):
            t=i/rate; envelope=(1-t/duration)**2
            value=(math.sin(2*math.pi*freq*t)*(1-noise)+rng.uniform(-1,1)*noise)*envelope
            sample=int(max(-1,min(1,value)) * 10000)
            samples.extend((sample,sample))
        sounds[name]=pygame.mixer.Sound(buffer=samples.tobytes())
    return sounds


def run():
    pygame.mixer.pre_init(22050,-16,2,512)
    pygame.init()
    pygame.display.gl_set_attribute(pygame.GL_DOUBLEBUFFER,1)
    pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE,24)
    pygame.display.set_mode((1100,700),DOUBLEBUF|OPENGL)
    pygame.display.set_caption('BREACH | OpenGL tactical shooter')
    from counterstrike.render import Renderer
    renderer=Renderer(1100,700); game=Game(); sounds=make_sounds()
    clock=pygame.time.Clock(); yaw=math.pi; pitch=0.; eye=1.55; vertical=0.
    paused=True; buy_menu=False; running=True; muzzle=0.; elapsed=0.
    pygame.event.set_grab(False); pygame.mouse.set_visible(True)
    while running:
        dt=min(clock.tick(90)/1000.0,.05); elapsed+=dt
        for event in pygame.event.get():
            if event.type==pygame.QUIT: running=False
            elif event.type==pygame.KEYDOWN:
                if event.key==pygame.K_ESCAPE:
                    if buy_menu: buy_menu=False
                    else:
                        paused=not paused
                        pygame.event.set_grab(not paused); pygame.mouse.set_visible(paused); pygame.mouse.get_rel()
                elif not paused:
                    if event.key==pygame.K_b: buy_menu=not buy_menu
                    elif buy_menu and event.key in (pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4):
                        game.buy({pygame.K_1:'rifle',pygame.K_2:'smg',pygame.K_3:'armor',pygame.K_4:'pistol'}[event.key]); buy_menu=False
                    elif not buy_menu and event.key==pygame.K_r: game.player.reload()
                    elif not buy_menu and event.key==pygame.K_SPACE and eye<=1.551 and game.player.alive: vertical=4.7
            elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1 and paused:
                paused=False; pygame.event.set_grab(True); pygame.mouse.set_visible(False); pygame.mouse.get_rel()
            elif event.type==pygame.WINDOWFOCUSLOST and not paused:
                paused=True; pygame.event.set_grab(False); pygame.mouse.set_visible(True)
        if not paused:
            keys=pygame.key.get_pressed(); dx,dy=pygame.mouse.get_rel()
            if not buy_menu and game.player.alive:
                yaw+=dx*.0025; pitch=max(-1.35,min(1.35,pitch-dy*.0025)); game.player.yaw=yaw
                forward=int(keys[pygame.K_w])-int(keys[pygame.K_s]); side=int(keys[pygame.K_d])-int(keys[pygame.K_a])
                norm=math.hypot(forward,side)
                if norm:
                    speed=1.6 if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] else 3.25
                    game.player.move((math.cos(yaw)*forward-math.sin(yaw)*side)*speed*dt/norm,
                                     (math.sin(yaw)*forward+math.cos(yaw)*side)*speed*dt/norm)
                if pygame.mouse.get_pressed()[0] and game.shoot(game.player,yaw,pitch): muzzle=.06
            vertical-=12*dt; eye+=vertical*dt
            if eye<1.55: eye=1.55; vertical=0
            game.update(dt,not buy_menu and keys[pygame.K_e])
            for event in game.events:
                if event in sounds: sounds[event].play()
            game.events.clear()
        else: pygame.mouse.get_rel()
        muzzle=max(0,muzzle-dt)
        scoreboard=not paused and pygame.key.get_pressed()[pygame.K_TAB]
        renderer.draw(game,yaw,pitch,eye,paused,buy_menu,scoreboard,elapsed,muzzle>0)
        pygame.display.flip()
    pygame.quit()
    return 0


if __name__=='__main__':
    try:
        sys.exit(run())
    except pygame.error as exc:
        print('Unable to start the OpenGL window:', exc, file=sys.stderr)
        sys.exit(1)
