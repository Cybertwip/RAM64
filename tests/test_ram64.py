import unittest,io,random
from ram64 import RAM,Config,CPU,pipe
class Test(unittest.TestCase):
 def test_words(self):
  for bits in (1,2,3,4,5,6,7,8):
   with self.subTest(bits=bits):
    r=RAM(Config(bits=bits,adc_bits=16,dac_bits=16,noise_mv=0,refresh_s=1,leakage_na=.1))
    for w in (0,2**64-1,0xFEDCBA9876543210,0xA55AA55AA55AA55A):
     r.write_bits(0,64,w);self.assertEqual(r.word(),w)
 def test_cpu(self):
  r=RAM();c=CPU(r);c.load();c.run();self.assertEqual(r.read_bits(56,8),12)
 def test_mapping(self):
  r=RAM();w=0xFEDCBA9876543211;r.write_bits(0,64,w);r.remap(0,15,2);self.assertEqual(r.word(),w);r.write_bits(0,1,0);self.assertEqual(r.word(),w-1)
 def test_unused_slot(self):
  r=RAM(Config(bits=3));r.write_bits(0,64,1);r.remap(0,21,2);self.assertEqual(r.word(),1)
 def test_pipe(self):
  r=RAM();data=random.Random(3).randbytes(256);out=io.BytesIO();pipe(r,io.BytesIO(data),out);self.assertEqual(out.getvalue(),data)
 def test_refresh(self):
  r=RAM();r.write_bits(0,64,0xFEDCBA9876543210);r.advance(5);self.assertEqual(r.word(),0xFEDCBA9876543210);self.assertGreater(r.refresh_count,0)
 def test_leak_and_wrong_refresh(self):
  r=RAM(Config(refresh_s=0,leakage_na=100));r.write_bits(0,64,2**64-1);r.advance(20);self.assertNotEqual(r.word(),2**64-1);v=r.word();r.refresh();self.assertNotEqual(r.word(),2**64-1)
 def test_stack(self):
  r=RAM();r.push(5,3);r.push(2,2);self.assertEqual(r.pop(2),2);self.assertEqual(r.pop(3),5);self.assertRaises(ValueError,r.pop)
if __name__=='__main__':unittest.main()
