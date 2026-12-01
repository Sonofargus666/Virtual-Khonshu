import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from khonshu_living import readable_font
class ReadableFontTests(unittest.TestCase):
    def test_native_size(self):
        pg=SimpleNamespace(font=SimpleNamespace(SysFont=Mock(),Font=Mock()))
        for family,size,bold in [('consolas',18,False),('segoeui',13,False),('segoeui',15,True),('consolas',40,True)]:
            self.assertIs(readable_font(pg,family,size,bold),pg.font.SysFont.return_value)
            pg.font.SysFont.assert_called_with(family,size,bold=bold)
        pg.font.Font.assert_not_called()
    def test_fallback(self):
        pg=SimpleNamespace(font=SimpleNamespace(SysFont=Mock(side_effect=RuntimeError()),Font=Mock()))
        result=readable_font(pg,'segoeui',15,True)
        pg.font.Font.assert_called_once_with(None,15)
        result.set_bold.assert_called_once_with(True)
