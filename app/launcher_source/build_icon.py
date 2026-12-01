"""Build ICO and COFF resource from the existing approved PNG (Pillow, clang)."""
from pathlib import Path
from PIL import Image
import struct, subprocess
from io import BytesIO
base=Path(__file__).resolve().parent
im=Image.open(base.parent/'khonshu_icon.png').convert('RGBA')
sizes=[16,24,32,48,64,128,256]; images=[]
for sz in sizes:
 b=BytesIO(); im.resize((sz,sz),Image.Resampling.NEAREST).save(b,format='PNG'); images.append(b.getvalue())
hdr=struct.pack('<HHH',0,1,len(images)); offset=6+16*len(images); entries=[]
for sz,png in zip(sizes,images):
 entries.append(struct.pack('<BBBBHHII',sz%256,sz%256,0,0,1,32,len(png),offset)); offset+=len(png)
(base.parent/'khonshu_app.ico').write_bytes(hdr+b''.join(entries)+b''.join(images))
group=hdr+b''.join(struct.pack('<BBBBHHIH',sz%256,sz%256,0,0,1,32,len(png),i+1) for i,(sz,png) in enumerate(zip(sizes,images)))
lines=['.section .rsrc,"dr"','.balign 4','resource_base:']
def directory(label,children):
 if label: lines.append(label+':')
 lines.extend(['.long 0,0','.short 0,0,0,'+str(len(children))])
 for id,target,leaf in children: lines.extend([f'.long {id}',f'.long {target}-resource_base'+('' if leaf else '+0x80000000')])
directory('',[(3,'icons',False),(14,'groups',False)])
directory('icons',[(i+1,f'lang{i}',False) for i in range(len(images))]);directory('groups',[(1,'grouplang',False)])
for i in range(len(images)): directory(f'lang{i}',[(1033,f'entry{i}',True)])
directory('grouplang',[(1033,'entrygroup',True)])
resources=[(str(i),v) for i,v in enumerate(images)]+[('group',group)]
# Go's PE linker uses the COFF relocation addend, not the symbol's value.
# Use the resource section base plus a known payload offset.
offset=32+(16+8*len(images))+24+24*len(resources)+16*len(resources)
for n,data in resources:
 offset=(offset+3)&~3
 lines.extend([f'entry{n}:',f'.rva resource_base + {offset}',f'.long {len(data)},0,0'])
 offset+=len(data)
for n,data in resources:
 lines.extend(['.balign 4',f'payload{n}:']);lines.extend('.byte '+','.join(str(x) for x in data[j:j+32]) for j in range(0,len(data),32))
s=base/'icon_resource.asm.txt';s.write_text('\n'.join(lines)+'\n')
subprocess.run(['clang','--target=x86_64-w64-windows-gnu','-x','assembler','-c',str(s),'-o',str(base/'icon_windows_amd64.syso')],check=True)
