import unittest, os
from khonshu_wallet import shard_icon,format_balance,wallet_tk
class WalletTests(unittest.TestCase):
    def test_icon(self):
        self.assertEqual(shard_icon().size,(32,32))
        self.assertEqual(shard_icon().getpixel((0,0))[3],0)
    def test_amount(self):
        self.assertEqual(format_balance(1240),'1,240')
        self.assertEqual(format_balance(-2),'0')
        self.assertEqual(format_balance(None),'0')
    @unittest.skipUnless(os.name=='nt' or os.environ.get('DISPLAY'),'Tk display required')
    def test_live_wallet(self):
        import tkinter as tk
        root=tk.Tk()
        try:
            w=wallet_tk(root,10);w.pack();root.update()
            w.set_balance(1240);root.update()
            self.assertTrue(any(w.type(i)=='text' and w.itemcget(i,'text')=='1,240' for i in w.find_all()))
        finally:root.destroy()
