
bxi_ros2_pkg/lib/hardware_elf3/hardware_elf3:     file format elf64-x86-64


Disassembly of section .init:

Disassembly of section .plt:

Disassembly of section .plt.got:

Disassembly of section .plt.sec:

Disassembly of section .text:

0000000000097500 <robot_axi_can_rx_call>:
   97500:	f3 0f 1e fa          	endbr64 
   97504:	41 57                	push   r15
   97506:	41 56                	push   r14
   97508:	41 55                	push   r13
   9750a:	41 54                	push   r12
   9750c:	49 89 fc             	mov    r12,rdi
   9750f:	55                   	push   rbp
   97510:	48 89 f5             	mov    rbp,rsi
   97513:	53                   	push   rbx
   97514:	48 83 ec 18          	sub    rsp,0x18
   97518:	8b 3e                	mov    edi,DWORD PTR [rsi]
   9751a:	8d 47 fb             	lea    eax,[rdi-0x5]
   9751d:	83 f8 01             	cmp    eax,0x1
   97520:	77 7e                	ja     975a0 <robot_axi_can_rx_call+0xa0>
   97522:	49 8b 84 24 40 34 00 	mov    rax,QWORD PTR [r12+0x3440]
   97529:	00 
   9752a:	48 85 c0             	test   rax,rax
   9752d:	74 5b                	je     9758a <robot_axi_can_rx_call+0x8a>
   9752f:	49 8b bc 24 48 34 00 	mov    rdi,QWORD PTR [r12+0x3448]
   97536:	00 
   97537:	48 83 c4 18          	add    rsp,0x18
   9753b:	5b                   	pop    rbx
   9753c:	5d                   	pop    rbp
   9753d:	41 5c                	pop    r12
   9753f:	41 5d                	pop    r13
   97541:	41 5e                	pop    r14
   97543:	41 5f                	pop    r15
   97545:	ff e0                	jmp    rax
   97547:	66 0f 1f 84 00 00 00 	nop    WORD PTR [rax+rax*1+0x0]
   9754e:	00 00 
   97550:	8b 4d 08             	mov    ecx,DWORD PTR [rbp+0x8]
   97553:	89 c8                	mov    eax,ecx
   97555:	25 f0 07 00 00       	and    eax,0x7f0
   9755a:	3d f0 07 00 00       	cmp    eax,0x7f0
   9755f:	74 29                	je     9758a <robot_axi_can_rx_call+0x8a>
   97561:	89 c8                	mov    eax,ecx
   97563:	25 b0 07 00 00       	and    eax,0x7b0
   97568:	3d b0 07 00 00       	cmp    eax,0x7b0
   9756d:	74 1b                	je     9758a <robot_axi_can_rx_call+0x8a>
   9756f:	44 0f b6 45 10       	movzx  r8d,BYTE PTR [rbp+0x10]
   97574:	8b 55 00             	mov    edx,DWORD PTR [rbp+0x0]
   97577:	bf 01 00 00 00       	mov    edi,0x1
   9757c:	31 c0                	xor    eax,eax
   9757e:	48 8d 35 53 4a 01 00 	lea    rsi,[rip+0x14a53]        # abfd8 <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x2b8>
   97585:	e8 d6 3b f8 ff       	call   1b160 <__printf_chk@plt>
   9758a:	48 83 c4 18          	add    rsp,0x18
   9758e:	31 c0                	xor    eax,eax
   97590:	5b                   	pop    rbx
   97591:	5d                   	pop    rbp
   97592:	41 5c                	pop    r12
   97594:	41 5d                	pop    r13
   97596:	41 5e                	pop    r14
   97598:	41 5f                	pop    r15
   9759a:	c3                   	ret    
   9759b:	0f 1f 44 00 00       	nop    DWORD PTR [rax+rax*1+0x0]
   975a0:	8b 76 08             	mov    esi,DWORD PTR [rsi+0x8]
   975a3:	83 e6 0f             	and    esi,0xf
   975a6:	e8 a5 ed ff ff       	call   96350 <id2index>
   975ab:	41 89 c5             	mov    r13d,eax
   975ae:	83 f8 1e             	cmp    eax,0x1e
   975b1:	77 9d                	ja     97550 <robot_axi_can_rx_call+0x50>
   975b3:	8b 45 08             	mov    eax,DWORD PTR [rbp+0x8]
   975b6:	89 c2                	mov    edx,eax
   975b8:	81 e2 f0 07 00 00    	and    edx,0x7f0
   975be:	81 fa f0 07 00 00    	cmp    edx,0x7f0
   975c4:	0f 84 b6 01 00 00    	je     97780 <robot_axi_can_rx_call+0x280>
   975ca:	25 b0 07 00 00       	and    eax,0x7b0
   975cf:	3d b0 07 00 00       	cmp    eax,0x7b0
   975d4:	0f 84 a6 01 00 00    	je     97780 <robot_axi_can_rx_call+0x280>
   975da:	0f b6 45 14          	movzx  eax,BYTE PTR [rbp+0x14]
   975de:	4d 63 fd             	movsxd r15,r13d
   975e1:	0f b6 55 13          	movzx  edx,BYTE PTR [rbp+0x13]
   975e5:	be 10 00 00 00       	mov    esi,0x10
   975ea:	4a 8d 1c fd 00 00 00 	lea    rbx,[r15*8+0x0]
   975f1:	00 
   975f2:	0f b7 7d 11          	movzx  edi,WORD PTR [rbp+0x11]
   975f6:	41 89 c6             	mov    r14d,eax
   975f9:	89 c1                	mov    ecx,eax
   975fb:	0f b6 45 15          	movzx  eax,BYTE PTR [rbp+0x15]
   975ff:	4c 29 fb             	sub    rbx,r15
   97602:	41 c1 e6 08          	shl    r14d,0x8
   97606:	c0 e9 04             	shr    cl,0x4
   97609:	c1 e2 04             	shl    edx,0x4
   9760c:	66 41 81 e6 00 0f    	and    r14w,0xf00
   97612:	66 c1 c7 08          	rol    di,0x8
   97616:	0f b6 c9             	movzx  ecx,cl
   97619:	41 09 c6             	or     r14d,eax
   9761c:	48 8d 05 7d 2f 03 00 	lea    rax,[rip+0x32f7d]        # ca5a0 <motor_info>
   97623:	09 d1                	or     ecx,edx
   97625:	0f b7 ff             	movzx  edi,di
   97628:	66 89 0c 24          	mov    WORD PTR [rsp],cx
   9762c:	48 8d 1c d8          	lea    rbx,[rax+rbx*8]
   97630:	f3 0f 10 4b 10       	movss  xmm1,DWORD PTR [rbx+0x10]
   97635:	f3 0f 10 43 14       	movss  xmm0,DWORD PTR [rbx+0x14]
   9763a:	e8 41 0e 00 00       	call   98480 <uint_to_float>
   9763f:	f3 0f 10 4b 18       	movss  xmm1,DWORD PTR [rbx+0x18]
   97644:	0f bf 3c 24          	movsx  edi,WORD PTR [rsp]
   97648:	f3 0f 10 15 e0 4a 01 	movss  xmm2,DWORD PTR [rip+0x14ae0]        # ac130 <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x410>
   9764f:	00 
   97650:	f3 0f 11 44 24 0c    	movss  DWORD PTR [rsp+0xc],xmm0
   97656:	be 0c 00 00 00       	mov    esi,0xc
   9765b:	0f 28 c1             	movaps xmm0,xmm1
   9765e:	0f 57 c2             	xorps  xmm0,xmm2
   97661:	e8 1a 0e 00 00       	call   98480 <uint_to_float>
   97666:	f3 0f 10 4b 1c       	movss  xmm1,DWORD PTR [rbx+0x1c]
   9766b:	41 0f bf fe          	movsx  edi,r14w
   9766f:	f3 0f 10 15 b9 4a 01 	movss  xmm2,DWORD PTR [rip+0x14ab9]        # ac130 <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x410>
   97676:	00 
   97677:	f3 0f 11 44 24 08    	movss  DWORD PTR [rsp+0x8],xmm0
   9767d:	be 0c 00 00 00       	mov    esi,0xc
   97682:	0f 57 d1             	xorps  xmm2,xmm1
   97685:	0f 28 c2             	movaps xmm0,xmm2
   97688:	e8 f3 0d 00 00       	call   98480 <uint_to_float>
   9768d:	0f b6 7d 16          	movzx  edi,BYTE PTR [rbp+0x16]
   97691:	be 08 00 00 00       	mov    esi,0x8
   97696:	f3 0f 10 15 ba 4a 01 	movss  xmm2,DWORD PTR [rip+0x14aba]        # ac158 <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x438>
   9769d:	00 
   9769e:	f3 0f 10 0d ae 4a 01 	movss  xmm1,DWORD PTR [rip+0x14aae]        # ac154 <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x434>
   976a5:	00 
   976a6:	66 41 0f 7e c6       	movd   r14d,xmm0
   976ab:	0f 28 c2             	movaps xmm0,xmm2
   976ae:	e8 cd 0d 00 00       	call   98480 <uint_to_float>
   976b3:	0f b6 7d 17          	movzx  edi,BYTE PTR [rbp+0x17]
   976b7:	be 08 00 00 00       	mov    esi,0x8
   976bc:	f3 0f 10 15 94 4a 01 	movss  xmm2,DWORD PTR [rip+0x14a94]        # ac158 <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x438>
   976c3:	00 
   976c4:	f3 0f 10 0d 88 4a 01 	movss  xmm1,DWORD PTR [rip+0x14a88]        # ac154 <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x434>
   976cb:	00 
   976cc:	66 0f 7e c3          	movd   ebx,xmm0
   976d0:	0f 28 c2             	movaps xmm0,xmm2
   976d3:	e8 a8 0d 00 00       	call   98480 <uint_to_float>
   976d8:	f3 0f 11 04 24       	movss  DWORD PTR [rsp],xmm0
   976dd:	e8 ce 0a 00 00       	call   981b0 <timebase64_get>
   976e2:	f3 0f 10 04 24       	movss  xmm0,DWORD PTR [rsp]
   976e7:	44 89 ee             	mov    esi,r13d
   976ea:	4c 89 e7             	mov    rdi,r12
   976ed:	49 89 c0             	mov    r8,rax
   976f0:	4b 8d 04 bf          	lea    rax,[r15+r15*4]
   976f4:	f3 0f 10 64 24 0c    	movss  xmm4,DWORD PTR [rsp+0xc]
   976fa:	f3 0f 10 5c 24 08    	movss  xmm3,DWORD PTR [rsp+0x8]
   97700:	49 8d 04 47          	lea    rax,[r15+rax*2]
   97704:	49 8d 04 c4          	lea    rax,[r12+rax*8]
   97708:	44 89 70 0c          	mov    DWORD PTR [rax+0xc],r14d
   9770c:	89 58 44             	mov    DWORD PTR [rax+0x44],ebx
   9770f:	4c 89 40 30          	mov    QWORD PTR [rax+0x30],r8
   97713:	f3 0f 11 60 04       	movss  DWORD PTR [rax+0x4],xmm4
   97718:	f3 0f 11 58 08       	movss  DWORD PTR [rax+0x8],xmm3
   9771d:	f3 0f 11 40 48       	movss  DWORD PTR [rax+0x48],xmm0
   97722:	e8 c9 f4 ff ff       	call   96bf0 <set_motor_recv_flag>
   97727:	44 89 ee             	mov    esi,r13d
   9772a:	4c 89 e7             	mov    rdi,r12
   9772d:	e8 9e fb ff ff       	call   972d0 <motor_self_check>
   97732:	41 81 bc 24 28 34 00 	cmp    DWORD PTR [r12+0x3428],0x186a0
   97739:	00 a0 86 01 00 
   9773e:	0f 8e 46 fe ff ff    	jle    9758a <robot_axi_can_rx_call+0x8a>
   97744:	41 c7 84 24 2c 34 00 	mov    DWORD PTR [r12+0x342c],0x1
   9774b:	00 01 00 00 00 
   97750:	f3 0f 10 05 04 4a 01 	movss  xmm0,DWORD PTR [rip+0x14a04]        # ac15c <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x43c>
   97757:	00 
   97758:	4c 89 e7             	mov    rdi,r12
   9775b:	e8 50 f8 ff ff       	call   96fb0 <motor_set_damping>
   97760:	4c 89 e7             	mov    rdi,r12
   97763:	31 f6                	xor    esi,esi
   97765:	e8 f6 f6 ff ff       	call   96e60 <motor_cmd_trans>
   9776a:	48 8d 3d 27 47 01 00 	lea    rdi,[rip+0x14727]        # abe98 <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x178>
   97771:	e8 da 46 f8 ff       	call   1be50 <puts@plt>
   97776:	e9 0f fe ff ff       	jmp    9758a <robot_axi_can_rx_call+0x8a>
   9777b:	0f 1f 44 00 00       	nop    DWORD PTR [rax+rax*1+0x0]
   97780:	41 8b 84 24 34 34 00 	mov    eax,DWORD PTR [r12+0x3434]
   97787:	00 
   97788:	85 c0                	test   eax,eax
   9778a:	0f 84 fa fd ff ff    	je     9758a <robot_axi_can_rx_call+0x8a>
   97790:	80 7d 0c 00          	cmp    BYTE PTR [rbp+0xc],0x0
   97794:	0f 84 f0 fd ff ff    	je     9758a <robot_axi_can_rx_call+0x8a>
   9779a:	49 63 dd             	movsxd rbx,r13d
   9779d:	45 31 ff             	xor    r15d,r15d
   977a0:	48 89 d8             	mov    rax,rbx
   977a3:	4d 8d 34 9c          	lea    r14,[r12+rbx*4]
   977a7:	48 c1 e0 08          	shl    rax,0x8
   977ab:	49 8d 84 04 90 14 00 	lea    rax,[r12+rax*1+0x1490]
   977b2:	00 
   977b3:	48 89 04 24          	mov    QWORD PTR [rsp],rax
   977b7:	eb 35                	jmp    977ee <robot_axi_can_rx_call+0x2ee>
   977b9:	0f 1f 80 00 00 00 00 	nop    DWORD PTR [rax+0x0]
   977c0:	48 89 d9             	mov    rcx,rbx
   977c3:	48 c1 e1 08          	shl    rcx,0x8
   977c7:	4c 01 e1             	add    rcx,r12
   977ca:	88 94 08 90 14 00 00 	mov    BYTE PTR [rax+rcx*1+0x1490],dl
   977d1:	45 89 8e 90 33 00 00 	mov    DWORD PTR [r14+0x3390],r9d
   977d8:	80 fa 0a             	cmp    dl,0xa
   977db:	74 63                	je     97840 <robot_axi_can_rx_call+0x340>
   977dd:	0f b6 45 0c          	movzx  eax,BYTE PTR [rbp+0xc]
   977e1:	49 83 c7 01          	add    r15,0x1
   977e5:	4c 39 f8             	cmp    rax,r15
   977e8:	0f 86 9c fd ff ff    	jbe    9758a <robot_axi_can_rx_call+0x8a>
   977ee:	42 0f b6 54 3d 10    	movzx  edx,BYTE PTR [rbp+r15*1+0x10]
   977f4:	80 fa 0d             	cmp    dl,0xd
   977f7:	74 e4                	je     977dd <robot_axi_can_rx_call+0x2dd>
   977f9:	49 63 86 90 33 00 00 	movsxd rax,DWORD PTR [r14+0x3390]
   97800:	44 8d 48 01          	lea    r9d,[rax+0x1]
   97804:	3d ff 00 00 00       	cmp    eax,0xff
   97809:	7e b5                	jle    977c0 <robot_axi_can_rx_call+0x2c0>
   9780b:	44 89 ea             	mov    edx,r13d
   9780e:	48 8d 35 55 46 01 00 	lea    rsi,[rip+0x14655]        # abe6a <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x14a>
   97815:	bf 01 00 00 00       	mov    edi,0x1
   9781a:	31 c0                	xor    eax,eax
   9781c:	e8 3f 39 f8 ff       	call   1b160 <__printf_chk@plt>
   97821:	41 b9 01 00 00 00    	mov    r9d,0x1
   97827:	31 c0                	xor    eax,eax
   97829:	41 c7 86 90 33 00 00 	mov    DWORD PTR [r14+0x3390],0x0
   97830:	00 00 00 00 
   97834:	42 0f b6 54 3d 10    	movzx  edx,BYTE PTR [rbp+r15*1+0x10]
   9783a:	eb 84                	jmp    977c0 <robot_axi_can_rx_call+0x2c0>
   9783c:	0f 1f 40 00          	nop    DWORD PTR [rax+0x0]
   97840:	4c 8b 04 24          	mov    r8,QWORD PTR [rsp]
   97844:	44 89 c9             	mov    ecx,r9d
   97847:	44 89 ea             	mov    edx,r13d
   9784a:	bf 01 00 00 00       	mov    edi,0x1
   9784f:	48 8d 35 30 46 01 00 	lea    rsi,[rip+0x14630]        # abe86 <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x166>
   97856:	31 c0                	xor    eax,eax
   97858:	e8 03 39 f8 ff       	call   1b160 <__printf_chk@plt>
   9785d:	41 c7 86 90 33 00 00 	mov    DWORD PTR [r14+0x3390],0x0
   97864:	00 00 00 00 
   97868:	e9 70 ff ff ff       	jmp    977dd <robot_axi_can_rx_call+0x2dd>

Disassembly of section .fini:
