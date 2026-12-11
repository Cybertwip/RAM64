from ram64 import RAM,Config
import csv,random
profiles=[('baseline',4,10,12,2,2,.5),('8-bit',8,12,12,2,2,.5),('10-bit',10,16,16,2,2,.5),('10-bit lower noise',10,16,16,.1,.2,.15)]
with open('examples/benchmark.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['profile','storage_caps','bits_per_cap','adc_bits','dac_bits','noise_mV','leakage_nA','refresh_gap_s','trials','failed_words','bit_errors','bits_read'])
 for name,b,a,d,noise,leak,ref in profiles:
  errors=failed=0
  for s in range(100):
   r=RAM(Config(bits=b,adc_bits=a,dac_bits=d,noise_mv=noise,leakage_na=leak,refresh_s=ref,seed=s));target=random.Random(s).getrandbits(64);r.write_bits(0,64,target);r.advance(2);err=(target^r.word()).bit_count();errors+=err;failed+=bool(err)
  row=[name,(64+b-1)//b,b,a,d,noise,leak,ref,100,failed,errors,6400];w.writerow(row);print(row)
