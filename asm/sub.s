| 서브 CPU (0x96B0~0x9791): 소리만 재생할 때 읽어 온 자막 묶음을 메인 CPU 로 보냄
    .text
block:                              | 0x7F86 에서 넘어옴(한 묶음 = 0.5초마다)
    movem.l %d0-%d2/%a0-%a1,-(%sp)
    tst.w 0x7fa6
    bne.s 1f
    lea 0xc0800,%a0
    cmp.l #0x54585331,(%a0)+
    bne.s 1f
    move.w (%a0)+,%d2
    beq.s 1f
    bsr.s send
1:  movem.l (%sp)+,%d0-%d2/%a0-%a1
    moveq #0,%d0
    rts
finish:                             | 재생 끝(정상) - 원래 부르던 5F10 으로
    bsr.s erase
    jmp 0x5f10.w
abort:                              | 재생 중단(오류) - 원래 부르던 7E4A 로
    bsr.s erase
    jmp 0x7e4a.w
erase:
    movem.l %d0-%d2/%a0-%a1,-(%sp)
    lea flag(%pc),%a0
    tst.w (%a0)
    beq.s 1f
    clr.w (%a0)
    lea epkt(%pc),%a0
    moveq #1,%d2
    bsr.s send
    lea flag(%pc),%a0
    clr.w (%a0)
1:  movem.l (%sp)+,%d0-%d2/%a0-%a1
    rts
send:                               | a0 = 12바이트 묶음들, d2 = 개수
    lea 0xff8020,%a1
    move.l (%a1),-(%sp)
    move.l 4(%a1),-(%sp)
    move.l 8(%a1),-(%sp)
1:  cmp.w #0x3275,-4(%a1)
    bne.s 1b
2:  tst.w -16(%a1)
    bne.s 2b
    move.l (%a0)+,(%a1)
    move.l (%a0)+,4(%a1)
    move.l (%a0)+,8(%a1)
    move.w #0x5458,12(%a1)
3:  cmp.w #0x5458,-16(%a1)
    bne.s 3b
    clr.w 12(%a1)
    subq.w #1,%d2
    bne.s 2b
4:  tst.w -16(%a1)
    bne.s 4b
    move.l (%sp)+,8(%a1)
    move.l (%sp)+,4(%a1)
    move.l (%sp)+,(%a1)
    lea flag(%pc),%a1
    move.w #1,(%a1)
    rts
flag: .word 0
epkt: .word 0x8003,0,0,0,0,0
