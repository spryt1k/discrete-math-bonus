# Python 3.9+. Output order: RegWrite, MemRead, MemWrite, ALUSrc, Branch.
def control(op):
    a, b, c = [(op >> k) & 1 for k in (6, 5, 4)]
    return tuple(map(int, (not b or c, not b and not c,
                           not a and b and not c,
                           not a and not (b and c), a)))
rows = [('ADD',0x33,0,0,'10000'), ('SUB',0x33,0,32,'10000'),
        ('AND',0x33,7,0,'10000'), ('OR',0x33,6,0,'10000'),
        ('ADDI',0x13,0,None,'10010'), ('LW',0x03,2,None,'11010'),
        ('SW',0x23,2,None,'00110'), ('BEQ',0x63,0,None,'00001')]
for name, op, f3, f7, expected in rows:
    got = ''.join(map(str, control(op)))
    assert got == expected
    print(name, format(op,'07b'), got)
w = 0x00832283
op, rd, f3, rs1, imm = w&127, (w>>7)&31, (w>>12)&7, (w>>15)&31, w>>20
if imm >= 2048: imm -= 4096
assert (op,rd,f3,rs1,imm)==(3,5,2,6,8)
print(format(w,'032b'),op,rd,f3,rs1,imm,control(op))
