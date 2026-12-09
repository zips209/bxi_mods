
bxi_ros2_pkg/lib/hardware_elf3/hardware_elf3:     file format elf64-x86-64


Disassembly of section .init:

Disassembly of section .plt:

Disassembly of section .plt.got:

Disassembly of section .plt.sec:

Disassembly of section .text:

0000000000098570 <pack_cmd>:
   98570:	f3 0f 1e fa          	endbr64 
   98574:	41 56                	push   r14
   98576:	0f 28 f1             	movaps xmm6,xmm1
   98579:	41 55                	push   r13
   9857b:	41 54                	push   r12
   9857d:	66 41 0f 7e d4       	movd   r12d,xmm2
   98582:	55                   	push   rbp
   98583:	48 89 f5             	mov    rbp,rsi
   98586:	53                   	push   rbx
   98587:	48 89 fb             	mov    rbx,rdi
   9858a:	48 83 ec 30          	sub    rsp,0x30
   9858e:	f3 0f 10 0e          	movss  xmm1,DWORD PTR [rsi]
   98592:	f3 0f 11 44 24 0c    	movss  DWORD PTR [rsp+0xc],xmm0
   98598:	0f 28 c6             	movaps xmm0,xmm6
   9859b:	f3 0f 11 74 24 2c    	movss  DWORD PTR [rsp+0x2c],xmm6
   985a1:	f3 0f 11 6c 24 04    	movss  DWORD PTR [rsp+0x4],xmm5
   985a7:	f3 0f 11 64 24 08    	movss  DWORD PTR [rsp+0x8],xmm4
   985ad:	f3 0f 11 1c 24       	movss  DWORD PTR [rsp],xmm3
   985b2:	e8 89 fd ff ff       	call   98340 <fmaxf>
   985b7:	f3 0f 10 7c 24 0c    	movss  xmm7,DWORD PTR [rsp+0xc]
   985bd:	0f 28 cf             	movaps xmm1,xmm7
   985c0:	f3 0f 11 7c 24 28    	movss  DWORD PTR [rsp+0x28],xmm7
   985c6:	e8 85 fd ff ff       	call   98350 <fminf>
   985cb:	66 45 0f 6e ec       	movd   xmm13,r12d
   985d0:	f3 0f 10 4d 04       	movss  xmm1,DWORD PTR [rbp+0x4]
   985d5:	f3 0f 10 1d 53 3b 01 	movss  xmm3,DWORD PTR [rip+0x13b53]        # ac130 <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x410>
   985dc:	00 
   985dd:	44 0f 57 eb          	xorps  xmm13,xmm3
   985e1:	f3 0f 11 44 24 24    	movss  DWORD PTR [rsp+0x24],xmm0
   985e7:	41 0f 28 c5          	movaps xmm0,xmm13
   985eb:	f3 44 0f 11 6c 24 20 	movss  DWORD PTR [rsp+0x20],xmm13
   985f2:	e8 49 fd ff ff       	call   98340 <fmaxf>
   985f7:	66 41 0f 6e cc       	movd   xmm1,r12d
   985fc:	e8 4f fd ff ff       	call   98350 <fminf>
   98601:	f3 0f 10 4d 08       	movss  xmm1,DWORD PTR [rbp+0x8]
   98606:	f3 0f 11 44 24 1c    	movss  DWORD PTR [rsp+0x1c],xmm0
   9860c:	66 0f ef c0          	pxor   xmm0,xmm0
   98610:	e8 2b fd ff ff       	call   98340 <fmaxf>
   98615:	f3 0f 10 64 24 08    	movss  xmm4,DWORD PTR [rsp+0x8]
   9861b:	0f 28 cc             	movaps xmm1,xmm4
   9861e:	f3 0f 11 64 24 18    	movss  DWORD PTR [rsp+0x18],xmm4
   98624:	e8 27 fd ff ff       	call   98350 <fminf>
   98629:	f3 0f 10 4d 0c       	movss  xmm1,DWORD PTR [rbp+0xc]
   9862e:	f3 0f 11 44 24 14    	movss  DWORD PTR [rsp+0x14],xmm0
   98634:	66 0f ef c0          	pxor   xmm0,xmm0
   98638:	e8 03 fd ff ff       	call   98340 <fmaxf>
   9863d:	f3 0f 10 6c 24 04    	movss  xmm5,DWORD PTR [rsp+0x4]
   98643:	0f 28 cd             	movaps xmm1,xmm5
   98646:	f3 0f 11 6c 24 10    	movss  DWORD PTR [rsp+0x10],xmm5
   9864c:	e8 ff fc ff ff       	call   98350 <fminf>
   98651:	f3 0f 10 34 24       	movss  xmm6,DWORD PTR [rsp]
   98656:	f3 0f 10 4d 10       	movss  xmm1,DWORD PTR [rbp+0x10]
   9865b:	f3 0f 10 1d cd 3a 01 	movss  xmm3,DWORD PTR [rip+0x13acd]        # ac130 <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x410>
   98662:	00 
   98663:	f3 0f 11 44 24 0c    	movss  DWORD PTR [rsp+0xc],xmm0
   98669:	0f 57 de             	xorps  xmm3,xmm6
   9866c:	0f 28 c3             	movaps xmm0,xmm3
   9866f:	f3 0f 11 5c 24 08    	movss  DWORD PTR [rsp+0x8],xmm3
   98675:	e8 c6 fc ff ff       	call   98340 <fmaxf>
   9867a:	f3 0f 10 0c 24       	movss  xmm1,DWORD PTR [rsp]
   9867f:	e8 cc fc ff ff       	call   98350 <fminf>
   98684:	f3 0f 10 7c 24 28    	movss  xmm7,DWORD PTR [rsp+0x28]
   9868a:	f3 0f 10 74 24 2c    	movss  xmm6,DWORD PTR [rsp+0x2c]
   98690:	bf 10 00 00 00       	mov    edi,0x10
   98695:	f3 44 0f 10 64 24 24 	movss  xmm12,DWORD PTR [rsp+0x24]
   9869c:	f3 0f 11 44 24 04    	movss  DWORD PTR [rsp+0x4],xmm0
   986a2:	0f 28 d7             	movaps xmm2,xmm7
   986a5:	0f 28 ce             	movaps xmm1,xmm6
   986a8:	41 0f 28 c4          	movaps xmm0,xmm12
   986ac:	e8 9f fd ff ff       	call   98450 <float_to_uint>
   986b1:	66 41 0f 6e d4       	movd   xmm2,r12d
   986b6:	bf 0c 00 00 00       	mov    edi,0xc
   986bb:	f3 44 0f 10 6c 24 20 	movss  xmm13,DWORD PTR [rsp+0x20]
   986c2:	f3 44 0f 10 5c 24 1c 	movss  xmm11,DWORD PTR [rsp+0x1c]
   986c9:	41 89 c5             	mov    r13d,eax
   986cc:	41 0f 28 cd          	movaps xmm1,xmm13
   986d0:	66 41 c1 c5 08       	rol    r13w,0x8
   986d5:	41 0f 28 c3          	movaps xmm0,xmm11
   986d9:	e8 72 fd ff ff       	call   98450 <float_to_uint>
   986de:	f3 0f 10 64 24 18    	movss  xmm4,DWORD PTR [rsp+0x18]
   986e4:	f3 44 0f 10 54 24 14 	movss  xmm10,DWORD PTR [rsp+0x14]
   986eb:	bf 0c 00 00 00       	mov    edi,0xc
   986f0:	66 0f ef c9          	pxor   xmm1,xmm1
   986f4:	41 89 c4             	mov    r12d,eax
   986f7:	0f 28 d4             	movaps xmm2,xmm4
   986fa:	41 0f 28 c2          	movaps xmm0,xmm10
   986fe:	e8 4d fd ff ff       	call   98450 <float_to_uint>
   98703:	f3 0f 10 6c 24 10    	movss  xmm5,DWORD PTR [rsp+0x10]
   98709:	f3 44 0f 10 4c 24 0c 	movss  xmm9,DWORD PTR [rsp+0xc]
   98710:	bf 0c 00 00 00       	mov    edi,0xc
   98715:	66 0f ef c9          	pxor   xmm1,xmm1
   98719:	41 89 c6             	mov    r14d,eax
   9871c:	0f 28 d5             	movaps xmm2,xmm5
   9871f:	41 0f 28 c1          	movaps xmm0,xmm9
   98723:	e8 28 fd ff ff       	call   98450 <float_to_uint>
   98728:	f3 0f 10 5c 24 08    	movss  xmm3,DWORD PTR [rsp+0x8]
   9872e:	f3 0f 10 14 24       	movss  xmm2,DWORD PTR [rsp]
   98733:	bf 0c 00 00 00       	mov    edi,0xc
   98738:	f3 44 0f 10 44 24 04 	movss  xmm8,DWORD PTR [rsp+0x4]
   9873f:	89 c5                	mov    ebp,eax
   98741:	0f 28 cb             	movaps xmm1,xmm3
   98744:	41 0f 28 c0          	movaps xmm0,xmm8
   98748:	e8 03 fd ff ff       	call   98450 <float_to_uint>
   9874d:	44 89 e2             	mov    edx,r12d
   98750:	41 c1 e4 04          	shl    r12d,0x4
   98754:	66 44 89 2b          	mov    WORD PTR [rbx],r13w
   98758:	66 c1 ea 04          	shr    dx,0x4
   9875c:	44 88 73 04          	mov    BYTE PTR [rbx+0x4],r14b
   98760:	88 53 02             	mov    BYTE PTR [rbx+0x2],dl
   98763:	44 89 f2             	mov    edx,r14d
   98766:	66 c1 ea 08          	shr    dx,0x8
   9876a:	88 43 07             	mov    BYTE PTR [rbx+0x7],al
   9876d:	41 09 d4             	or     r12d,edx
   98770:	89 ea                	mov    edx,ebp
   98772:	c1 e5 04             	shl    ebp,0x4
   98775:	66 c1 ea 04          	shr    dx,0x4
   98779:	44 88 63 03          	mov    BYTE PTR [rbx+0x3],r12b
   9877d:	88 53 05             	mov    BYTE PTR [rbx+0x5],dl
   98780:	89 c2                	mov    edx,eax
   98782:	66 c1 ea 08          	shr    dx,0x8
   98786:	09 d5                	or     ebp,edx
   98788:	40 88 6b 06          	mov    BYTE PTR [rbx+0x6],bpl
   9878c:	48 83 c4 30          	add    rsp,0x30
   98790:	5b                   	pop    rbx
   98791:	5d                   	pop    rbp
   98792:	41 5c                	pop    r12
   98794:	41 5d                	pop    r13
   98796:	41 5e                	pop    r14
   98798:	c3                   	ret    

Disassembly of section .fini:
