.text
 movem.l %d2-%d7/%a2-%a6,-(%sp)
 move.l 4.w,%a6
 lea bsd(%pc),%a1
 moveq #0,%d0
 jsr -552(%a6)
 lea nolib(%pc),%a3
 tst.l %d0
 beq report
 move.l %d0,%a6
 moveq #2,%d0
 moveq #2,%d1
 moveq #0,%d2
 jsr -30(%a6)
 lea nosock(%pc),%a3
 move.l %d0,%d7
 bmi clib
 lea addr(%pc),%a0
 moveq #16,%d1
 jsr -54(%a6)
 lea noroute(%pc),%a3
 tst.l %d0
 bne close
 move.l %d7,%d0
 lea localaddr(%pc),%a0
 lea len(%pc),%a1
 jsr -102(%a6)
 lea unknown(%pc),%a3
 tst.l %d0
 bne close
 lea localaddr(%pc),%a2
 lea noroute(%pc),%a3
 tst.b 4(%a2)
 beq close
 cmp.b #127,4(%a2)
 beq close
 lea host(%pc),%a0
 jsr -210(%a6)
 lea nodns(%pc),%a3
 tst.l %d0
 beq close
 lea good(%pc),%a3
close:
 move.l %d7,%d0
 jsr -120(%a6)
clib:
 move.l %a6,%a1
 move.l 4.w,%a6
 jsr -414(%a6)
report:
 lea dos(%pc),%a1
 moveq #0,%d0
 jsr -552(%a6)
 tst.l %d0
 beq end
 move.l %d0,%a6
 jsr -60(%a6)
 move.l %d0,%d1
 move.l %a3,%d2
 moveq #0,%d3
loop:
 addq.l #1,%d3
 tst.b (%a3)+
 bne loop
 subq.l #1,%d3
 jsr -48(%a6)
 move.l %a6,%a1
 move.l 4.w,%a6
 jsr -414(%a6)
end:
 movem.l (%sp)+,%d2-%d7/%a2-%a6
 moveq #0,%d0
 rts
addr: .byte 16,2,0,53,192,0,2,1
 .space 8
localaddr: .space 16
len: .long 16
bsd: .asciz "bsdsocket.library"
dos: .asciz "dos.library"
host: .asciz "retrogames.biz"
nolib: .asciz "NO bsdsocket.library\n"
nosock: .asciz "BSD OK - socket failed\n"
noroute: .asciz "BSD OK - no usable IPv4 route\n"
unknown: .asciz "BSD OK - could not read local address\n"
nodns: .asciz "BSD + route OK - retrogames.biz lookup failed\n"
good: .asciz "BSD + route + retrogames.biz lookup OK\n"
