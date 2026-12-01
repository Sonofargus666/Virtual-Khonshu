import importlib.util
import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from khonshu_pixel_scale import fit_pixel_width
from khonshu_wallet import draw_wallet_pygame

class FakeSurface:
    def __init__(self,w,h,depth=8):self.w=w;self.h=h;self.depth=depth
    def get_width(self):return self.w
    def get_height(self):return self.h
    def get_bitsize(self):return self.depth

def fake_pg():
    def smooth(s,sz):
        if s.get_bitsize() not in (24,32):raise ValueError('Only 24-bit or 32-bit surfaces can be smoothly scaled')
        return FakeSurface(*sz,s.depth)
    return SimpleNamespace(transform=SimpleNamespace(scale=Mock(side_effect=lambda s,sz:FakeSurface(*sz,s.depth)),smoothscale=Mock(side_effect=smooth)))

class PixelScaleTests(unittest.TestCase):
    def test_original_exception_reproduced(self):
        pg=fake_pg()
        with self.assertRaisesRegex(ValueError,'24-bit or 32-bit'):
            pg.transform.smoothscale(FakeSurface(160,18),(100,11))
    def test_palette_text_fits(self):
        pg=fake_pg();r=fit_pixel_width(pg,FakeSurface(160,18),100)
        self.assertEqual((r.w,r.h,r.depth),(100,11,8));pg.transform.smoothscale.assert_not_called()
    def test_no_upscaling_and_minimum(self):
        pg=fake_pg();s=FakeSurface(20,12,32)
        self.assertIs(fit_pixel_width(pg,s,30),s)
        self.assertEqual(fit_pixel_width(pg,s,0).w,1)
    def test_wallet_large_balance(self):
        pg=fake_pg();screen=Mock();font=Mock();font.render.return_value=FakeSurface(200,24)
        with patch('khonshu_wallet.shard_surface',return_value=object()):
            draw_wallet_pygame(pg,screen,(0,0,140,30),123456789012345,None,font)
        self.assertEqual(screen.blit.call_args.args[0].w,109);pg.transform.smoothscale.assert_not_called()
    @unittest.skipUnless(importlib.util.find_spec('pygame') is not None,'real Pygame not installed')
    def test_real_pygame_palette(self):
        os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ.setdefault('SDL_AUDIODRIVER','dummy')
        import pygame
        pygame.font.init()
        try:
            s=pygame.font.Font(None,28).render('Settings (F3)',False,(255,255,255))
            self.assertEqual(s.get_bitsize(),8)
            with self.assertRaises(ValueError):pygame.transform.smoothscale(s,(20,10))
            self.assertEqual(fit_pixel_width(pygame,s,20).get_width(),20)
        finally:pygame.font.quit()
