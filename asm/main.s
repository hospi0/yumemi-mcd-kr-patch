| 메인 CPU (0xFF0156~0xFF0583, 원래 빈 명령 자리)
    .text
    bra.w start+0x42a               | 0xFF0584
start:
hook:                               | 0xFF08E6 의 원래 부름(FF0CAC) 대신
    cmp.w #0x5458,0xa1202c
    beq.s text
back:
    jmp 0xff0cac
text:
    movem.l %d0-%d4/%a0-%a3,-(%sp)
    lea 0xa12020,%a0
    lea var(%pc),%a3
    move.l #0x70000001,%d4          | 안 보이는 쪽 타일 0x380 (VRAM 7000)
    move.l #0x65c00003,%d3          | 보이는 배치표 23째 줄 (VRAM E5C0)
    move.w #0xe380,%d2
    tst.w 0xff1334
    beq.s 1f
    move.l #0x60000000,%d4          | 타일 0x100 (VRAM 2000)
    move.l #0x6dc00003,%d3          | VRAM EDC0
    move.w #0xe100,%d2
1:  move.w (%a0)+,%d0
    bpl.s tile
    cmp.w #0x8002,%d0
    beq.s names
    move.w %d0,-(%sp)               | 8001 시작 / 8003 지움: 줄부터 비움
    move.l %d3,(%a5)
    moveq #63,%d1
    moveq #0,%d0
2:  move.l %d0,(%a6)
    dbra %d1,2b
    cmp.w #0x8003,(%sp)+
    beq.s rest
    move.l %d4,(%a5)                | 타일 128장 비움
    move.w #1023,%d1
3:  move.l %d0,(%a6)
    dbra %d1,3b
    tst.w (%a3)
    bne.s 4f
    move.w #1,(%a3)
    move.l #0x007e0020,(%a5)        | 색 63 보관
    move.w (%a6),2(%a3)
4:  move.l #0xc07e0000,(%a5)
    move.w #0x0eee,(%a6)
    bra.s done
rest:
    tst.w (%a3)
    beq.s done
    clr.w (%a3)
    move.l #0xc07e0000,(%a5)
    move.w 2(%a3),(%a6)
    bra.s done
names:
    move.l %d3,(%a5)
    moveq #127,%d1
5:  move.w %d2,(%a6)
    addq.w #1,%d2
    dbra %d1,5b
    bra.s done
tile:                               | 타일 번호 d0 + 1점 1비트 8바이트
    and.w #127,%d0
    lsl.w #5,%d0
    swap %d0
    clr.w %d0
    add.l %d0,%d4
    move.l %d4,(%a5)
    moveq #7,%d1
6:  move.b (%a0)+,%d0
    moveq #7,%d3
    moveq #0,%d2
7:  lsl.l #4,%d2
    add.b %d0,%d0
    bcc.s 8f
    or.b #15,%d2
8:  dbra %d3,7b
    move.l %d2,(%a6)
    dbra %d1,6b
done:
    movem.l (%sp)+,%d0-%d4/%a0-%a3
    move.w #0x5458,0xa12010
9:  tst.w 0xa1202c
    bne.s 9b
    jmp 0xff0cac
var: .word 0,0
