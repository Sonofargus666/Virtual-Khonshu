"""Build icon and Argus version metadata without changing locked ICO bytes."""
from pathlib import Path
import struct, subprocess
base=Path(__file__).resolve().parent
ico=(base.parent/'khonshu_app.ico').read_bytes()
reserved,kind,count=struct.unpack_from('<HHH',ico);assert kind==1 and reserved==0
images=[];group=bytearray(ico[:6])
for i in range(count):
    w,h,c,z,planes,bpp,size,offset=struct.unpack_from('<BBBBHHII',ico,6+i*16)
    images.append(ico[offset:offset+size]);group.extend(struct.pack('<BBBBHHIH',w,h,c,z,planes,bpp,size,i+1))

def align4(data):return data+b'\0'*((-len(data))%4)
def u16(s):return (s+'\0').encode('utf-16le')
def block(key,value=b'',children=(),typ=0):
    body=align4(b'\0'*6+u16(key))+value
    for child in children:body=align4(body)+child
    length=len(value)//2 if typ else len(value)
    return struct.pack('<HHH',len(body),length,typ)+body[6:]
strings={'CompanyName':'Argus','FileDescription':'Virtual Khonshu launcher','FileVersion':'2.28.30','InternalName':'Virtual Khonshu','OriginalFilename':'Virtual Khonshu.exe','ProductName':'Virtual Khonshu — Thebes Protocol','ProductVersion':'2.28.30'}
string_table=block('040904B0',children=[block(k,u16(v),typ=1) for k,v in strings.items()],typ=1)
fixed=struct.pack('<13I',0xFEEF04BD,0x10000,(2<<16)|28,30<<16,(2<<16)|28,30<<16,0x3f,0,0x40004,1,0,0,0)
version=block('VS_VERSION_INFO',fixed,[block('StringFileInfo',children=[string_table],typ=1),block('VarFileInfo',children=[block('Translation',struct.pack('<HH',1033,1200))],typ=1)])
lines=['.section .rsrc,"dr"','.balign 4','resource_base:']
def directory(label,children):
    if label:lines.append(label+':')
    lines.extend(['.long 0,0','.short 0,0,0,'+str(len(children))])
    for ident,target,leaf in children:lines.extend([f'.long {ident}',f'.long {target}-resource_base'+('' if leaf else '+0x80000000')])
directory('',[(3,'icons',False),(14,'groups',False),(16,'versions',False)])
directory('icons',[(i+1,f'lang{i}',False) for i in range(count)])
directory('groups',[(1,'grouplang',False)])
directory('versions',[(1,'versionlang',False)])
for i in range(count):directory(f'lang{i}',[(1033,f'entry{i}',True)])
directory('grouplang',[(1033,'entrygroup',True)]);directory('versionlang',[(1033,'entryversion',True)])
resources=[(str(i),v) for i,v in enumerate(images)]+[('group',bytes(group)),('version',version)]
offset=40+(16+8*count)+24+24+24*len(resources)+16*len(resources)
for n,data in resources:
    offset=(offset+3)&~3
    lines.extend([f'entry{n}:',f'.rva resource_base + {offset}',f'.long {len(data)},0,0']);offset+=len(data)
for n,data in resources:
    lines.extend(['.balign 4',f'payload{n}:']);lines.extend('.byte '+','.join(str(x) for x in data[j:j+32]) for j in range(0,len(data),32))
s=base/'icon_resource.asm.txt';s.write_text('\n'.join(lines)+'\n')
subprocess.run(['clang','--target=x86_64-w64-windows-gnu','-x','assembler','-c',str(s),'-o',str(base/'icon_windows_amd64.syso')],check=True)
