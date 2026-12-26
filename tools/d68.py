import sys;from capstone import *
b=open('work/sys.bin','rb').read();a,z,base=[int(x,16) for x in sys.argv[1:4]]   # base = 디스크 0 의 메모리 주소
m=Cs(CS_ARCH_M68K,CS_MODE_BIG_ENDIAN|CS_MODE_M68K_000);o=a
while o<z:
    i=next(m.disasm(b[o:o+12],o+base),None)
    if i: print('%05x %06x %-20s %s %s'%(o,i.address,b[o:o+i.size].hex(),i.mnemonic,i.op_str));o+=i.size
    else: print('%05x dc.w %s'%(o,b[o:o+2].hex()));o+=2
