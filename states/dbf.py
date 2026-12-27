import struct
def dbf(path):
    b=open(path,'rb').read(); n,hl,rl=struct.unpack('<IHH',b[4:12]); f=[];i=32;o=1
    while b[i]!=13: f.append((b[i:i+11].split(b'\0')[0].decode(),chr(b[i+11]),o,b[i+16])); o+=b[i+16]; i+=32
    for k in range(n):
        r=b[hl+k*rl:hl+(k+1)*rl]
        yield {a:r[p:p+l].decode('utf-8','replace').strip() for a,_,p,l in f} if r[:1]!=b'*' else None
def points(path):
    b=open(path,'rb').read(); i=100; out=[]
    while i<len(b):
        ln=struct.unpack('>I',b[i+4:i+8])[0]*2; t=struct.unpack('<I',b[i+8:i+12])[0]
        if t in(1,11,21): out.append(struct.unpack('<dd',b[i+12:i+28]))
        elif t in(8,18,28): out.append(struct.unpack('<dd',b[i+48:i+64]))
        else: out.append(None)
        i+=8+ln
    return out
