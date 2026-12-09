
bxi_ros2_pkg/lib/hardware_elf3/hardware_elf3:     file format elf64-x86-64


Disassembly of section .init:

Disassembly of section .plt:

Disassembly of section .plt.got:

Disassembly of section .plt.sec:

Disassembly of section .text:

0000000000096810 <motor_cmd_encode>:
   96810:	f3 0f 1e fa          	endbr64 
   96814:	41 57                	push   r15
   96816:	45 31 ff             	xor    r15d,r15d
   96819:	41 56                	push   r14
   9681b:	4c 8d 77 10          	lea    r14,[rdi+0x10]
   9681f:	41 55                	push   r13
   96821:	41 54                	push   r12
   96823:	55                   	push   rbp
   96824:	48 8d af f0 0a 00 00 	lea    rbp,[rdi+0xaf0]
   9682b:	53                   	push   rbx
   9682c:	48 83 ec 38          	sub    rsp,0x38
   96830:	48 8d 1d 69 3d 03 00 	lea    rbx,[rip+0x33d69]        # ca5a0 <motor_info>
   96837:	64 48 8b 04 25 28 00 	mov    rax,QWORD PTR fs:0x28
   9683e:	00 00 
   96840:	48 89 44 24 28       	mov    QWORD PTR [rsp+0x28],rax
   96845:	31 c0                	xor    eax,eax
   96847:	c7 44 24 0c 00 00 00 	mov    DWORD PTR [rsp+0xc],0x0
   9684e:	00 
   9684f:	4c 8d 6c 24 0c       	lea    r13,[rsp+0xc]
   96854:	4c 8d 64 24 10       	lea    r12,[rsp+0x10]
   96859:	0f 1f 80 00 00 00 00 	nop    DWORD PTR [rax+0x0]
   96860:	44 89 ff             	mov    edi,r15d
   96863:	4c 89 ee             	mov    rsi,r13
   96866:	41 83 c7 01          	add    r15d,0x1
   9686a:	49 83 c6 58          	add    r14,0x58
   9686e:	e8 7d fb ff ff       	call   963f0 <index2sign>
   96873:	66 0f ef c0          	pxor   xmm0,xmm0
   96877:	41 8b 46 b8          	mov    eax,DWORD PTR [r14-0x48]
   9687b:	48 89 ef             	mov    rdi,rbp
   9687e:	f3 41 0f 6f 76 a8    	movdqu xmm6,XMMWORD PTR [r14-0x58]
   96884:	f3 0f 2a 44 24 0c    	cvtsi2ss xmm0,DWORD PTR [rsp+0xc]
   9688a:	4c 89 e6             	mov    rsi,r12
   9688d:	48 83 c3 38          	add    rbx,0x38
   96891:	89 44 24 20          	mov    DWORD PTR [rsp+0x20],eax
   96895:	8b 43 cc             	mov    eax,DWORD PTR [rbx-0x34]
   96898:	48 83 c5 50          	add    rbp,0x50
   9689c:	0f 29 74 24 10       	movaps XMMWORD PTR [rsp+0x10],xmm6
   968a1:	f3 0f 10 4c 24 10    	movss  xmm1,DWORD PTR [rsp+0x10]
   968a7:	f3 0f 10 25 a1 58 01 	movss  xmm4,DWORD PTR [rip+0x158a1]        # ac150 <_ZTSSt23_Sp_counted_ptr_inplaceIN7robothw21RobotHwMessageHandlerESaIS1_ELN9__gnu_cxx12_Lock_policyE2EE+0x430>
   968ae:	00 
   968af:	f3 0f 59 c8          	mulss  xmm1,xmm0
   968b3:	f3 41 0f 58 4e bc    	addss  xmm1,DWORD PTR [r14-0x44]
   968b9:	c6 45 ac 08          	mov    BYTE PTR [rbp-0x54],0x8
   968bd:	f3 0f 10 6b f8       	movss  xmm5,DWORD PTR [rbx-0x8]
   968c2:	f3 0f 10 5b e4       	movss  xmm3,DWORD PTR [rbx-0x1c]
   968c7:	89 45 a8             	mov    DWORD PTR [rbp-0x58],eax
   968ca:	8b 43 c8             	mov    eax,DWORD PTR [rbx-0x38]
   968cd:	f3 0f 10 53 e0       	movss  xmm2,DWORD PTR [rbx-0x20]
   968d2:	f3 0f 11 4c 24 10    	movss  DWORD PTR [rsp+0x10],xmm1
   968d8:	f3 0f 10 4c 24 14    	movss  xmm1,DWORD PTR [rsp+0x14]
   968de:	89 45 a0             	mov    DWORD PTR [rbp-0x60],eax
   968e1:	f3 0f 59 c8          	mulss  xmm1,xmm0
   968e5:	f3 0f 59 44 24 20    	mulss  xmm0,DWORD PTR [rsp+0x20]
   968eb:	f3 0f 11 4c 24 14    	movss  DWORD PTR [rsp+0x14],xmm1
   968f1:	f3 0f 10 4b dc       	movss  xmm1,DWORD PTR [rbx-0x24]
   968f6:	f3 0f 11 44 24 20    	movss  DWORD PTR [rsp+0x20],xmm0
   968fc:	f3 0f 10 43 d8       	movss  xmm0,DWORD PTR [rbx-0x28]
   96901:	e8 6a 1c 00 00       	call   98570 <pack_cmd>
   96906:	41 83 ff 1f          	cmp    r15d,0x1f
   9690a:	0f 85 50 ff ff ff    	jne    96860 <motor_cmd_encode+0x50>
   96910:	48 8b 44 24 28       	mov    rax,QWORD PTR [rsp+0x28]
   96915:	64 48 2b 04 25 28 00 	sub    rax,QWORD PTR fs:0x28
   9691c:	00 00 
   9691e:	75 11                	jne    96931 <motor_cmd_encode+0x121>
   96920:	48 83 c4 38          	add    rsp,0x38
   96924:	31 c0                	xor    eax,eax
   96926:	5b                   	pop    rbx
   96927:	5d                   	pop    rbp
   96928:	41 5c                	pop    r12
   9692a:	41 5d                	pop    r13
   9692c:	41 5e                	pop    r14
   9692e:	41 5f                	pop    r15
   96930:	c3                   	ret    
   96931:	e8 7a 51 f8 ff       	call   1bab0 <__stack_chk_fail@plt>

Disassembly of section .fini:
