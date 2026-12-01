import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from khonshu_wallet import shard_icon, draw_shard_amount

class CurrencyTests(unittest.TestCase):
    def test_icon_sizes_and_alpha(self):
        for size in (18,22,32,36,64):
            icon=shard_icon(size)
            self.assertEqual(icon.size,(size,size))
            self.assertEqual(icon.mode,'RGBA')
            self.assertEqual(icon.getpixel((0,0))[3],0)
            self.assertGreater(max(icon.getchannel('A').getdata()),200)
    def test_currency_alignment(self):
        # Use a hashable fake pygame namespace for the cached surface loader.
        class PG:
            image=SimpleNamespace(fromstring=Mock(return_value='icon'))
        pg=PG(); screen=SimpleNamespace(blit=Mock())
        label=SimpleNamespace(get_width=lambda:30,get_height=lambda:14)
        draw_shard_amount(pg,screen,label,100,50,size=18,center=True)
        self.assertEqual(screen.blit.call_args_list[0].args,('icon',(74,41)))
        self.assertEqual(screen.blit.call_args_list[1].args,(label,(97,43)))
    def test_active_ui_currency(self):
        main=Path('virtual_khonshu_v225.py').read_text()
        panels=Path('khonshu_inline_panels.py').read_text()
        self.assertIn('"Settings (F3)"',main)
        self.assertIn('draw_shard_amount(pygame,screen,reward_text',main)
        self.assertNotIn("+' MS'",panels)
        self.assertIn('draw_shard_amount(p,screen,render(tiny,format_balance',panels)
