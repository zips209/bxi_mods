
bxi_ros2_pkg/lib/hardware_elf3/hardware_elf3:     file format elf64-x86-64


Disassembly of section .text:

000000000002b810 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv>:
   2b810:	f3 0f 1e fa          	endbr64 
   2b814:	41 57                	push   r15
   2b816:	be e8 03 00 00       	mov    esi,0x3e8
   2b81b:	41 56                	push   r14
   2b81d:	41 55                	push   r13
   2b81f:	49 89 fd             	mov    r13,rdi
   2b822:	41 54                	push   r12
   2b824:	55                   	push   rbp
   2b825:	53                   	push   rbx
   2b826:	48 81 ec 68 02 00 00 	sub    rsp,0x268
   2b82d:	48 8b bf d8 09 00 00 	mov    rdi,QWORD PTR [rdi+0x9d8]
   2b834:	64 48 8b 04 25 28 00 	mov    rax,QWORD PTR fs:0x28
   2b83b:	00 00 
   2b83d:	48 89 84 24 58 02 00 	mov    QWORD PTR [rsp+0x258],rax
   2b844:	00 
   2b845:	31 c0                	xor    eax,eax
   2b847:	e8 94 b3 06 00       	call   96be0 <measure_motor_delay>
   2b84c:	48 85 c0             	test   rax,rax
   2b84f:	0f 8e 66 1c 00 00    	jle    2d4bb <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1cab>
   2b855:	48 8b 05 0c f8 09 00 	mov    rax,QWORD PTR [rip+0x9f80c]        # cb068 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE10loop_count>
   2b85c:	48 83 c0 01          	add    rax,0x1
   2b860:	48 89 05 01 f8 09 00 	mov    QWORD PTR [rip+0x9f801],rax        # cb068 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE10loop_count>
   2b867:	48 8d 84 24 b0 00 00 	lea    rax,[rsp+0xb0]
   2b86e:	00 
   2b86f:	45 31 e4             	xor    r12d,r12d
   2b872:	4c 8d 35 07 00 0a 00 	lea    r14,[rip+0xa0007]        # cb880 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE10motor_temp>
   2b879:	48 89 44 24 30       	mov    QWORD PTR [rsp+0x30],rax
   2b87e:	48 8d 84 24 a0 00 00 	lea    rax,[rsp+0xa0]
   2b885:	00 
   2b886:	48 8d 2d f3 03 0a 00 	lea    rbp,[rip+0xa03f3]        # cbc80 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE10q_pos_filt>
   2b88d:	48 89 44 24 38       	mov    QWORD PTR [rsp+0x38],rax
   2b892:	48 8d 84 24 90 00 00 	lea    rax,[rsp+0x90]
   2b899:	00 
   2b89a:	4c 8d 3d df 02 0a 00 	lea    r15,[rip+0xa02df]        # cbb80 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE10q_vel_filt>
   2b8a1:	48 89 44 24 40       	mov    QWORD PTR [rsp+0x40],rax
   2b8a6:	48 8d 1d d3 01 0a 00 	lea    rbx,[rip+0xa01d3]        # cba80 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE10q_tor_filt>
   2b8ad:	0f 1f 00             	nop    DWORD PTR [rax]
   2b8b0:	48 8d 05 c9 ff 09 00 	lea    rax,[rip+0x9ffc9]        # cb880 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE10motor_temp>
   2b8b7:	48 83 ec 08          	sub    rsp,0x8
   2b8bb:	4c 89 e6             	mov    rsi,r12
   2b8be:	49 8b bd d8 09 00 00 	mov    rdi,QWORD PTR [r13+0x9d8]
   2b8c5:	48 89 44 24 10       	mov    QWORD PTR [rsp+0x10],rax
   2b8ca:	48 8d 0d af 00 0a 00 	lea    rcx,[rip+0xa00af]        # cb980 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8drv_temp>
   2b8d1:	4a 8d 04 e5 00 00 00 	lea    rax,[r12*8+0x0]
   2b8d8:	00 
   2b8d9:	4a 8d 14 30          	lea    rdx,[rax+r14*1]
   2b8dd:	48 89 4c 24 18       	mov    QWORD PTR [rsp+0x18],rcx
   2b8e2:	4c 8d 0c 01          	lea    r9,[rcx+rax*1]
   2b8e6:	52                   	push   rdx
   2b8e7:	4c 8b 44 24 40       	mov    r8,QWORD PTR [rsp+0x40]
   2b8ec:	48 8b 4c 24 48       	mov    rcx,QWORD PTR [rsp+0x48]
   2b8f1:	48 8b 54 24 50       	mov    rdx,QWORD PTR [rsp+0x50]
   2b8f6:	e8 75 bf 06 00       	call   97870 <get_motor_info2>
   2b8fb:	48 8b 05 16 f7 07 00 	mov    rax,QWORD PTR [rip+0x7f716]        # ab018 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0xc8>
   2b902:	f2 0f 10 94 24 a0 00 	movsd  xmm2,QWORD PTR [rsp+0xa0]
   2b909:	00 00 
   2b90b:	f2 42 0f 10 44 e5 00 	movsd  xmm0,QWORD PTR [rbp+r12*8+0x0]
   2b912:	f2 42 0f 10 2c e3    	movsd  xmm5,QWORD PTR [rbx+r12*8]
   2b918:	f2 0f 10 8c 24 b0 00 	movsd  xmm1,QWORD PTR [rsp+0xb0]
   2b91f:	00 00 
   2b921:	66 48 0f 6e e0       	movq   xmm4,rax
   2b926:	48 8b 05 f3 f6 07 00 	mov    rax,QWORD PTR [rip+0x7f6f3]        # ab020 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0xd0>
   2b92d:	f2 0f 59 d4          	mulsd  xmm2,xmm4
   2b931:	f2 0f 59 cc          	mulsd  xmm1,xmm4
   2b935:	66 48 0f 6e d8       	movq   xmm3,rax
   2b93a:	48 8d 05 3f fe 09 00 	lea    rax,[rip+0x9fe3f]        # cb780 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin>
   2b941:	f2 0f 59 c3          	mulsd  xmm0,xmm3
   2b945:	f2 0f 59 eb          	mulsd  xmm5,xmm3
   2b949:	f2 0f 58 d0          	addsd  xmm2,xmm0
   2b94d:	f2 43 0f 10 04 e7    	movsd  xmm0,QWORD PTR [r15+r12*8]
   2b953:	f2 0f 59 c3          	mulsd  xmm0,xmm3
   2b957:	f2 42 0f 11 14 e0    	movsd  QWORD PTR [rax+r12*8],xmm2
   2b95d:	48 8d 05 1c fd 09 00 	lea    rax,[rip+0x9fd1c]        # cb680 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin>
   2b964:	f2 42 0f 11 54 e5 00 	movsd  QWORD PTR [rbp+r12*8+0x0],xmm2
   2b96b:	f2 0f 58 c8          	addsd  xmm1,xmm0
   2b96f:	f2 0f 10 84 24 c0 00 	movsd  xmm0,QWORD PTR [rsp+0xc0]
   2b976:	00 00 
   2b978:	f2 0f 59 c4          	mulsd  xmm0,xmm4
   2b97c:	f2 42 0f 11 0c e0    	movsd  QWORD PTR [rax+r12*8],xmm1
   2b982:	48 8d 05 f7 fb 09 00 	lea    rax,[rip+0x9fbf7]        # cb580 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin>
   2b989:	f2 43 0f 11 0c e7    	movsd  QWORD PTR [r15+r12*8],xmm1
   2b98f:	f2 0f 58 c5          	addsd  xmm0,xmm5
   2b993:	f2 42 0f 11 04 e3    	movsd  QWORD PTR [rbx+r12*8],xmm0
   2b999:	f2 42 0f 11 04 e0    	movsd  QWORD PTR [rax+r12*8],xmm0
   2b99f:	49 83 c4 01          	add    r12,0x1
   2b9a3:	58                   	pop    rax
   2b9a4:	5a                   	pop    rdx
   2b9a5:	49 83 fc 1f          	cmp    r12,0x1f
   2b9a9:	0f 85 01 ff ff ff    	jne    2b8b0 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xa0>
   2b9af:	41 80 bd 7f 0b 00 00 	cmp    BYTE PTR [r13+0xb7f],0x0
   2b9b6:	00 
   2b9b7:	0f 84 4f 03 00 00    	je     2bd0c <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x4fc>
   2b9bd:	48 c7 44 24 60 00 00 	mov    QWORD PTR [rsp+0x60],0x0
   2b9c4:	00 00 
   2b9c6:	bf 30 00 00 00       	mov    edi,0x30
   2b9cb:	48 c7 44 24 68 00 00 	mov    QWORD PTR [rsp+0x68],0x0
   2b9d2:	00 00 
   2b9d4:	e8 87 02 ff ff       	call   1bc60 <malloc@plt>
   2b9d9:	48 85 c0             	test   rax,rax
   2b9dc:	0f 84 d4 46 ff ff    	je     200b6 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x43a>
   2b9e2:	bf 30 00 00 00       	mov    edi,0x30
   2b9e7:	48 89 44 24 60       	mov    QWORD PTR [rsp+0x60],rax
   2b9ec:	48 c7 44 24 68 06 00 	mov    QWORD PTR [rsp+0x68],0x6
   2b9f3:	00 00 
   2b9f5:	48 c7 44 24 70 00 00 	mov    QWORD PTR [rsp+0x70],0x0
   2b9fc:	00 00 
   2b9fe:	48 c7 44 24 78 00 00 	mov    QWORD PTR [rsp+0x78],0x0
   2ba05:	00 00 
   2ba07:	e8 54 02 ff ff       	call   1bc60 <malloc@plt>
   2ba0c:	48 85 c0             	test   rax,rax
   2ba0f:	0f 84 22 1d 00 00    	je     2d737 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1f27>
   2ba15:	4c 8d a4 24 80 00 00 	lea    r12,[rsp+0x80]
   2ba1c:	00 
   2ba1d:	48 8b 74 24 30       	mov    rsi,QWORD PTR [rsp+0x30]
   2ba22:	48 89 44 24 70       	mov    QWORD PTR [rsp+0x70],rax
   2ba27:	48 c7 44 24 78 06 00 	mov    QWORD PTR [rsp+0x78],0x6
   2ba2e:	00 00 
   2ba30:	4c 89 e7             	mov    rdi,r12
   2ba33:	c7 84 24 b0 00 00 00 	mov    DWORD PTR [rsp+0xb0],0x6
   2ba3a:	06 00 00 00 
   2ba3e:	e8 5d 44 01 00       	call   3fea0 <_ZN5Eigen6MatrixIdLin1ELi1ELi0ELin1ELi1EEC1IiEERKT_>
   2ba43:	48 8b 74 24 30       	mov    rsi,QWORD PTR [rsp+0x30]
   2ba48:	48 8b 7c 24 40       	mov    rdi,QWORD PTR [rsp+0x40]
   2ba4d:	c7 84 24 b0 00 00 00 	mov    DWORD PTR [rsp+0xb0],0x6
   2ba54:	06 00 00 00 
   2ba58:	e8 43 44 01 00       	call   3fea0 <_ZN5Eigen6MatrixIdLin1ELi1ELi0ELin1ELi1EEC1IiEERKT_>
   2ba5d:	bf 30 00 00 00       	mov    edi,0x30
   2ba62:	48 c7 84 24 a0 00 00 	mov    QWORD PTR [rsp+0xa0],0x0
   2ba69:	00 00 00 00 00 
   2ba6e:	48 c7 84 24 a8 00 00 	mov    QWORD PTR [rsp+0xa8],0x0
   2ba75:	00 00 00 00 00 
   2ba7a:	e8 e1 01 ff ff       	call   1bc60 <malloc@plt>
   2ba7f:	48 85 c0             	test   rax,rax
   2ba82:	0f 84 06 45 ff ff    	je     1ff8e <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x312>
   2ba88:	48 8b 7c 24 30       	mov    rdi,QWORD PTR [rsp+0x30]
   2ba8d:	48 8d 74 24 5c       	lea    rsi,[rsp+0x5c]
   2ba92:	48 89 84 24 a0 00 00 	mov    QWORD PTR [rsp+0xa0],rax
   2ba99:	00 
   2ba9a:	48 c7 84 24 a8 00 00 	mov    QWORD PTR [rsp+0xa8],0x6
   2baa1:	00 06 00 00 00 
   2baa6:	c7 44 24 5c 06 00 00 	mov    DWORD PTR [rsp+0x5c],0x6
   2baad:	00 
   2baae:	e8 ed 43 01 00       	call   3fea0 <_ZN5Eigen6MatrixIdLin1ELi1ELi0ELin1ELi1EEC1IiEERKT_>
   2bab3:	48 8b 44 24 60       	mov    rax,QWORD PTR [rsp+0x60]
   2bab8:	f2 0f 10 05 f8 fc 09 	movsd  xmm0,QWORD PTR [rip+0x9fcf8]        # cb7b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x38>
   2babf:	00 
   2bac0:	48 8d 74 24 70       	lea    rsi,[rsp+0x70]
   2bac5:	4c 89 e2             	mov    rdx,r12
   2bac8:	48 8d 7c 24 60       	lea    rdi,[rsp+0x60]
   2bacd:	f2 0f 11 00          	movsd  QWORD PTR [rax],xmm0
   2bad1:	f2 0f 10 05 e7 fc 09 	movsd  xmm0,QWORD PTR [rip+0x9fce7]        # cb7c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x40>
   2bad8:	00 
   2bad9:	f2 0f 11 40 08       	movsd  QWORD PTR [rax+0x8],xmm0
   2bade:	f2 0f 10 05 02 fd 09 	movsd  xmm0,QWORD PTR [rip+0x9fd02]        # cb7e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x68>
   2bae5:	00 
   2bae6:	f2 0f 11 40 10       	movsd  QWORD PTR [rax+0x10],xmm0
   2baeb:	f2 0f 10 05 fd fc 09 	movsd  xmm0,QWORD PTR [rip+0x9fcfd]        # cb7f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x70>
   2baf2:	00 
   2baf3:	f2 0f 11 40 18       	movsd  QWORD PTR [rax+0x18],xmm0
   2baf8:	f2 0f 10 05 80 fc 09 	movsd  xmm0,QWORD PTR [rip+0x9fc80]        # cb780 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin>
   2baff:	00 
   2bb00:	f2 0f 11 40 20       	movsd  QWORD PTR [rax+0x20],xmm0
   2bb05:	f2 0f 10 05 7b fc 09 	movsd  xmm0,QWORD PTR [rip+0x9fc7b]        # cb788 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x8>
   2bb0c:	00 
   2bb0d:	f2 0f 11 40 28       	movsd  QWORD PTR [rax+0x28],xmm0
   2bb12:	48 8b 44 24 70       	mov    rax,QWORD PTR [rsp+0x70]
   2bb17:	f2 0f 10 05 99 fb 09 	movsd  xmm0,QWORD PTR [rip+0x9fb99]        # cb6b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x38>
   2bb1e:	00 
   2bb1f:	f2 0f 11 00          	movsd  QWORD PTR [rax],xmm0
   2bb23:	f2 0f 10 05 95 fb 09 	movsd  xmm0,QWORD PTR [rip+0x9fb95]        # cb6c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x40>
   2bb2a:	00 
   2bb2b:	f2 0f 11 40 08       	movsd  QWORD PTR [rax+0x8],xmm0
   2bb30:	f2 0f 10 05 b0 fb 09 	movsd  xmm0,QWORD PTR [rip+0x9fbb0]        # cb6e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x68>
   2bb37:	00 
   2bb38:	f2 0f 11 40 10       	movsd  QWORD PTR [rax+0x10],xmm0
   2bb3d:	f2 0f 10 05 ab fb 09 	movsd  xmm0,QWORD PTR [rip+0x9fbab]        # cb6f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x70>
   2bb44:	00 
   2bb45:	f2 0f 11 40 18       	movsd  QWORD PTR [rax+0x18],xmm0
   2bb4a:	f2 0f 10 05 2e fb 09 	movsd  xmm0,QWORD PTR [rip+0x9fb2e]        # cb680 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin>
   2bb51:	00 
   2bb52:	f2 0f 11 40 20       	movsd  QWORD PTR [rax+0x20],xmm0
   2bb57:	f2 0f 10 05 29 fb 09 	movsd  xmm0,QWORD PTR [rip+0x9fb29]        # cb688 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x8>
   2bb5e:	00 
   2bb5f:	f2 0f 11 40 28       	movsd  QWORD PTR [rax+0x28],xmm0
   2bb64:	48 8b 84 24 80 00 00 	mov    rax,QWORD PTR [rsp+0x80]
   2bb6b:	00 
   2bb6c:	f2 0f 10 05 44 fa 09 	movsd  xmm0,QWORD PTR [rip+0x9fa44]        # cb5b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin+0x38>
   2bb73:	00 
   2bb74:	f2 0f 11 00          	movsd  QWORD PTR [rax],xmm0
   2bb78:	f2 0f 10 05 40 fa 09 	movsd  xmm0,QWORD PTR [rip+0x9fa40]        # cb5c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin+0x40>
   2bb7f:	00 
   2bb80:	f2 0f 11 40 08       	movsd  QWORD PTR [rax+0x8],xmm0
   2bb85:	f2 0f 10 05 5b fa 09 	movsd  xmm0,QWORD PTR [rip+0x9fa5b]        # cb5e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin+0x68>
   2bb8c:	00 
   2bb8d:	f2 0f 11 40 10       	movsd  QWORD PTR [rax+0x10],xmm0
   2bb92:	4c 8b 4c 24 30       	mov    r9,QWORD PTR [rsp+0x30]
   2bb97:	4c 8b 44 24 38       	mov    r8,QWORD PTR [rsp+0x38]
   2bb9c:	f2 0f 10 05 4c fa 09 	movsd  xmm0,QWORD PTR [rip+0x9fa4c]        # cb5f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin+0x70>
   2bba3:	00 
   2bba4:	48 8b 4c 24 40       	mov    rcx,QWORD PTR [rsp+0x40]
   2bba9:	f2 0f 11 40 18       	movsd  QWORD PTR [rax+0x18],xmm0
   2bbae:	f2 0f 10 05 ca f9 09 	movsd  xmm0,QWORD PTR [rip+0x9f9ca]        # cb580 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin>
   2bbb5:	00 
   2bbb6:	f2 0f 11 40 20       	movsd  QWORD PTR [rax+0x20],xmm0
   2bbbb:	f2 0f 10 05 c5 f9 09 	movsd  xmm0,QWORD PTR [rip+0x9f9c5]        # cb588 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin+0x8>
   2bbc2:	00 
   2bbc3:	f2 0f 11 40 28       	movsd  QWORD PTR [rax+0x28],xmm0
   2bbc8:	e8 03 51 05 00       	call   80cd0 <_Z12forkin_solveRKN5Eigen6MatrixIdLin1ELi1ELi0ELin1ELi1EEES3_S3_RS1_S4_S4_>
   2bbcd:	48 8b 84 24 90 00 00 	mov    rax,QWORD PTR [rsp+0x90]
   2bbd4:	00 
   2bbd5:	48 8b bc 24 b0 00 00 	mov    rdi,QWORD PTR [rsp+0xb0]
   2bbdc:	00 
   2bbdd:	f2 0f 10 00          	movsd  xmm0,QWORD PTR [rax]
   2bbe1:	f2 0f 11 05 cf fb 09 	movsd  QWORD PTR [rip+0x9fbcf],xmm0        # cb7b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x38>
   2bbe8:	00 
   2bbe9:	f2 0f 10 40 08       	movsd  xmm0,QWORD PTR [rax+0x8]
   2bbee:	f2 0f 11 05 ca fb 09 	movsd  QWORD PTR [rip+0x9fbca],xmm0        # cb7c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x40>
   2bbf5:	00 
   2bbf6:	f2 0f 10 40 10       	movsd  xmm0,QWORD PTR [rax+0x10]
   2bbfb:	f2 0f 11 05 e5 fb 09 	movsd  QWORD PTR [rip+0x9fbe5],xmm0        # cb7e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x68>
   2bc02:	00 
   2bc03:	f2 0f 10 40 18       	movsd  xmm0,QWORD PTR [rax+0x18]
   2bc08:	f2 0f 11 05 e0 fb 09 	movsd  QWORD PTR [rip+0x9fbe0],xmm0        # cb7f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x70>
   2bc0f:	00 
   2bc10:	f2 0f 10 40 20       	movsd  xmm0,QWORD PTR [rax+0x20]
   2bc15:	f2 0f 11 05 63 fb 09 	movsd  QWORD PTR [rip+0x9fb63],xmm0        # cb780 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin>
   2bc1c:	00 
   2bc1d:	f2 0f 10 40 28       	movsd  xmm0,QWORD PTR [rax+0x28]
   2bc22:	48 8b 84 24 a0 00 00 	mov    rax,QWORD PTR [rsp+0xa0]
   2bc29:	00 
   2bc2a:	f2 0f 11 05 56 fb 09 	movsd  QWORD PTR [rip+0x9fb56],xmm0        # cb788 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x8>
   2bc31:	00 
   2bc32:	f2 0f 10 00          	movsd  xmm0,QWORD PTR [rax]
   2bc36:	f2 0f 11 05 7a fa 09 	movsd  QWORD PTR [rip+0x9fa7a],xmm0        # cb6b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x38>
   2bc3d:	00 
   2bc3e:	f2 0f 10 40 08       	movsd  xmm0,QWORD PTR [rax+0x8]
   2bc43:	f2 0f 11 05 75 fa 09 	movsd  QWORD PTR [rip+0x9fa75],xmm0        # cb6c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x40>
   2bc4a:	00 
   2bc4b:	f2 0f 10 40 10       	movsd  xmm0,QWORD PTR [rax+0x10]
   2bc50:	f2 0f 11 05 90 fa 09 	movsd  QWORD PTR [rip+0x9fa90],xmm0        # cb6e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x68>
   2bc57:	00 
   2bc58:	f2 0f 10 40 18       	movsd  xmm0,QWORD PTR [rax+0x18]
   2bc5d:	f2 0f 11 05 8b fa 09 	movsd  QWORD PTR [rip+0x9fa8b],xmm0        # cb6f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x70>
   2bc64:	00 
   2bc65:	f2 0f 10 40 20       	movsd  xmm0,QWORD PTR [rax+0x20]
   2bc6a:	f2 0f 11 05 0e fa 09 	movsd  QWORD PTR [rip+0x9fa0e],xmm0        # cb680 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin>
   2bc71:	00 
   2bc72:	f2 0f 10 40 28       	movsd  xmm0,QWORD PTR [rax+0x28]
   2bc77:	f2 0f 11 05 09 fa 09 	movsd  QWORD PTR [rip+0x9fa09],xmm0        # cb688 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x8>
   2bc7e:	00 
   2bc7f:	f2 0f 10 07          	movsd  xmm0,QWORD PTR [rdi]
   2bc83:	f2 0f 11 05 2d f9 09 	movsd  QWORD PTR [rip+0x9f92d],xmm0        # cb5b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin+0x38>
   2bc8a:	00 
   2bc8b:	f2 0f 10 47 08       	movsd  xmm0,QWORD PTR [rdi+0x8]
   2bc90:	f2 0f 11 05 28 f9 09 	movsd  QWORD PTR [rip+0x9f928],xmm0        # cb5c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin+0x40>
   2bc97:	00 
   2bc98:	f2 0f 10 47 10       	movsd  xmm0,QWORD PTR [rdi+0x10]
   2bc9d:	f2 0f 11 05 43 f9 09 	movsd  QWORD PTR [rip+0x9f943],xmm0        # cb5e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin+0x68>
   2bca4:	00 
   2bca5:	f2 0f 10 47 18       	movsd  xmm0,QWORD PTR [rdi+0x18]
   2bcaa:	f2 0f 11 05 3e f9 09 	movsd  QWORD PTR [rip+0x9f93e],xmm0        # cb5f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin+0x70>
   2bcb1:	00 
   2bcb2:	f2 0f 10 47 20       	movsd  xmm0,QWORD PTR [rdi+0x20]
   2bcb7:	f2 0f 11 05 c1 f8 09 	movsd  QWORD PTR [rip+0x9f8c1],xmm0        # cb580 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin>
   2bcbe:	00 
   2bcbf:	f2 0f 10 47 28       	movsd  xmm0,QWORD PTR [rdi+0x28]
   2bcc4:	f2 0f 11 05 bc f8 09 	movsd  QWORD PTR [rip+0x9f8bc],xmm0        # cb588 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin+0x8>
   2bccb:	00 
   2bccc:	e8 af fe fe ff       	call   1bb80 <free@plt>
   2bcd1:	48 8b bc 24 a0 00 00 	mov    rdi,QWORD PTR [rsp+0xa0]
   2bcd8:	00 
   2bcd9:	e8 a2 fe fe ff       	call   1bb80 <free@plt>
   2bcde:	48 8b bc 24 90 00 00 	mov    rdi,QWORD PTR [rsp+0x90]
   2bce5:	00 
   2bce6:	e8 95 fe fe ff       	call   1bb80 <free@plt>
   2bceb:	48 8b bc 24 80 00 00 	mov    rdi,QWORD PTR [rsp+0x80]
   2bcf2:	00 
   2bcf3:	e8 88 fe fe ff       	call   1bb80 <free@plt>
   2bcf8:	48 8b 7c 24 70       	mov    rdi,QWORD PTR [rsp+0x70]
   2bcfd:	e8 7e fe fe ff       	call   1bb80 <free@plt>
   2bd02:	48 8b 7c 24 60       	mov    rdi,QWORD PTR [rsp+0x60]
   2bd07:	e8 74 fe fe ff       	call   1bb80 <free@plt>
   2bd0c:	48 8d ac 24 18 01 00 	lea    rbp,[rsp+0x118]
   2bd13:	00 
   2bd14:	45 31 c0             	xor    r8d,r8d
   2bd17:	31 d2                	xor    edx,edx
   2bd19:	31 f6                	xor    esi,esi
   2bd1b:	4c 8d 3d d3 f3 07 00 	lea    r15,[rip+0x7f3d3]        # ab0f5 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0x1a5>
   2bd22:	48 89 ef             	mov    rdi,rbp
   2bd25:	48 8d 9c 24 28 01 00 	lea    rbx,[rsp+0x128]
   2bd2c:	00 
   2bd2d:	48 c7 84 24 10 01 00 	mov    QWORD PTR [rsp+0x110],0x0
   2bd34:	00 00 00 00 00 
   2bd39:	4c 89 f9             	mov    rcx,r15
   2bd3c:	48 89 9c 24 18 01 00 	mov    QWORD PTR [rsp+0x118],rbx
   2bd43:	00 
   2bd44:	48 c7 84 24 20 01 00 	mov    QWORD PTR [rsp+0x120],0x0
   2bd4b:	00 00 00 00 00 
   2bd50:	c6 84 24 28 01 00 00 	mov    BYTE PTR [rsp+0x128],0x0
   2bd57:	00 
   2bd58:	e8 03 01 ff ff       	call   1be60 <_ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEE10_M_replaceEmmPKcm@plt>
   2bd5d:	4c 8d b4 24 d0 00 00 	lea    r14,[rsp+0xd0]
   2bd64:	00 
   2bd65:	4c 8d 25 99 46 07 00 	lea    r12,[rip+0x74699]        # a0405 <_IO_stdin_used+0x1405>
   2bd6c:	66 0f ef c0          	pxor   xmm0,xmm0
   2bd70:	4c 89 e6             	mov    rsi,r12
   2bd73:	4c 89 f7             	mov    rdi,r14
   2bd76:	0f 11 84 24 38 01 00 	movups XMMWORD PTR [rsp+0x138],xmm0
   2bd7d:	00 
   2bd7e:	0f 11 84 24 48 01 00 	movups XMMWORD PTR [rsp+0x148],xmm0
   2bd85:	00 
   2bd86:	0f 11 84 24 58 01 00 	movups XMMWORD PTR [rsp+0x158],xmm0
   2bd8d:	00 
   2bd8e:	0f 11 84 24 68 01 00 	movups XMMWORD PTR [rsp+0x168],xmm0
   2bd95:	00 
   2bd96:	0f 11 84 24 78 01 00 	movups XMMWORD PTR [rsp+0x178],xmm0
   2bd9d:	00 
   2bd9e:	0f 11 84 24 88 01 00 	movups XMMWORD PTR [rsp+0x188],xmm0
   2bda5:	00 
   2bda6:	e8 c5 5d ff ff       	call   21b70 <_ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEC2IS3_EEPKcRKS3_.constprop.0>
   2bdab:	48 89 ef             	mov    rdi,rbp
   2bdae:	4c 89 f6             	mov    rsi,r14
   2bdb1:	e8 ca 5b ff ff       	call   21980 <_ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEaSEOS4_.isra.0>
   2bdb6:	48 8b bc 24 d0 00 00 	mov    rdi,QWORD PTR [rsp+0xd0]
   2bdbd:	00 
   2bdbe:	48 8d 84 24 e0 00 00 	lea    rax,[rsp+0xe0]
   2bdc5:	00 
   2bdc6:	48 39 c7             	cmp    rdi,rax
   2bdc9:	74 11                	je     2bddc <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x5cc>
   2bdcb:	48 8b 84 24 e0 00 00 	mov    rax,QWORD PTR [rsp+0xe0]
   2bdd2:	00 
   2bdd3:	48 8d 70 01          	lea    rsi,[rax+0x1]
   2bdd7:	e8 54 fc fe ff       	call   1ba30 <_ZdlPvm@plt>
   2bddc:	4c 8b 74 24 38       	mov    r14,QWORD PTR [rsp+0x38]
   2bde1:	be 02 00 00 00       	mov    esi,0x2
   2bde6:	4c 89 f7             	mov    rdi,r14
   2bde9:	e8 52 f7 fe ff       	call   1b540 <_ZN6rclcpp5ClockC1E16rcl_clock_type_e@plt>
   2bdee:	48 8b 5c 24 30       	mov    rbx,QWORD PTR [rsp+0x30]
   2bdf3:	4c 89 f6             	mov    rsi,r14
   2bdf6:	48 89 df             	mov    rdi,rbx
   2bdf9:	e8 c2 fa fe ff       	call   1b8c0 <_ZN6rclcpp5Clock3nowEv@plt>
   2bdfe:	48 89 df             	mov    rdi,rbx
   2be01:	e8 fa f7 fe ff       	call   1b600 <_ZNK6rclcpp4TimecvN18builtin_interfaces3msg5Time_ISaIvEEEEv@plt>
   2be06:	48 89 df             	mov    rdi,rbx
   2be09:	48 89 84 24 10 01 00 	mov    QWORD PTR [rsp+0x110],rax
   2be10:	00 
   2be11:	48 8d ac 24 a8 01 00 	lea    rbp,[rsp+0x1a8]
   2be18:	00 
   2be19:	48 8d 9c 24 b8 01 00 	lea    rbx,[rsp+0x1b8]
   2be20:	00 
   2be21:	e8 3a fc fe ff       	call   1ba60 <_ZN6rclcpp4TimeD1Ev@plt>
   2be26:	4c 89 f7             	mov    rdi,r14
   2be29:	e8 e2 f9 fe ff       	call   1b810 <_ZN6rclcpp5ClockD1Ev@plt>
   2be2e:	45 31 c0             	xor    r8d,r8d
   2be31:	4c 89 f9             	mov    rcx,r15
   2be34:	31 d2                	xor    edx,edx
   2be36:	31 f6                	xor    esi,esi
   2be38:	48 89 ef             	mov    rdi,rbp
   2be3b:	48 c7 84 24 a0 01 00 	mov    QWORD PTR [rsp+0x1a0],0x0
   2be42:	00 00 00 00 00 
   2be47:	48 89 9c 24 a8 01 00 	mov    QWORD PTR [rsp+0x1a8],rbx
   2be4e:	00 
   2be4f:	48 c7 84 24 b0 01 00 	mov    QWORD PTR [rsp+0x1b0],0x0
   2be56:	00 00 00 00 00 
   2be5b:	c6 84 24 b8 01 00 00 	mov    BYTE PTR [rsp+0x1b8],0x0
   2be62:	00 
   2be63:	e8 f8 ff fe ff       	call   1be60 <_ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEE10_M_replaceEmmPKcm@plt>
   2be68:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2be6f:	00 
   2be70:	4c 8d b4 24 f0 00 00 	lea    r14,[rsp+0xf0]
   2be77:	00 
   2be78:	66 0f ef c0          	pxor   xmm0,xmm0
   2be7c:	4c 89 e6             	mov    rsi,r12
   2be7f:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2be84:	4c 89 f7             	mov    rdi,r14
   2be87:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2be8e:	00 
   2be8f:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2be94:	0f 11 84 24 c8 01 00 	movups XMMWORD PTR [rsp+0x1c8],xmm0
   2be9b:	00 
   2be9c:	0f 11 84 24 d8 01 00 	movups XMMWORD PTR [rsp+0x1d8],xmm0
   2bea3:	00 
   2bea4:	0f 11 84 24 e8 01 00 	movups XMMWORD PTR [rsp+0x1e8],xmm0
   2beab:	00 
   2beac:	0f 11 84 24 f8 01 00 	movups XMMWORD PTR [rsp+0x1f8],xmm0
   2beb3:	00 
   2beb4:	0f 11 84 24 08 02 00 	movups XMMWORD PTR [rsp+0x208],xmm0
   2bebb:	00 
   2bebc:	0f 11 84 24 18 02 00 	movups XMMWORD PTR [rsp+0x218],xmm0
   2bec3:	00 
   2bec4:	0f 11 84 24 28 02 00 	movups XMMWORD PTR [rsp+0x228],xmm0
   2becb:	00 
   2becc:	0f 11 84 24 38 02 00 	movups XMMWORD PTR [rsp+0x238],xmm0
   2bed3:	00 
   2bed4:	0f 11 84 24 48 02 00 	movups XMMWORD PTR [rsp+0x248],xmm0
   2bedb:	00 
   2bedc:	e8 8f 5c ff ff       	call   21b70 <_ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEC2IS3_EEPKcRKS3_.constprop.0>
   2bee1:	48 89 ef             	mov    rdi,rbp
   2bee4:	4c 89 f6             	mov    rsi,r14
   2bee7:	e8 94 5a ff ff       	call   21980 <_ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEaSEOS4_.isra.0>
   2beec:	48 8b bc 24 f0 00 00 	mov    rdi,QWORD PTR [rsp+0xf0]
   2bef3:	00 
   2bef4:	48 8d 84 24 00 01 00 	lea    rax,[rsp+0x100]
   2befb:	00 
   2befc:	48 39 c7             	cmp    rdi,rax
   2beff:	74 11                	je     2bf12 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x702>
   2bf01:	48 8b 84 24 00 01 00 	mov    rax,QWORD PTR [rsp+0x100]
   2bf08:	00 
   2bf09:	48 8d 70 01          	lea    rsi,[rax+0x1]
   2bf0d:	e8 1e fb fe ff       	call   1ba30 <_ZdlPvm@plt>
   2bf12:	4c 8b 74 24 38       	mov    r14,QWORD PTR [rsp+0x38]
   2bf17:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2bf1e:	00 
   2bf1f:	be 02 00 00 00       	mov    esi,0x2
   2bf24:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2bf29:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2bf30:	00 
   2bf31:	4c 89 f7             	mov    rdi,r14
   2bf34:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2bf39:	e8 02 f6 fe ff       	call   1b540 <_ZN6rclcpp5ClockC1E16rcl_clock_type_e@plt>
   2bf3e:	48 8b 5c 24 30       	mov    rbx,QWORD PTR [rsp+0x30]
   2bf43:	4c 89 f6             	mov    rsi,r14
   2bf46:	48 89 df             	mov    rdi,rbx
   2bf49:	e8 72 f9 fe ff       	call   1b8c0 <_ZN6rclcpp5Clock3nowEv@plt>
   2bf4e:	48 89 df             	mov    rdi,rbx
   2bf51:	e8 aa f6 fe ff       	call   1b600 <_ZNK6rclcpp4TimecvN18builtin_interfaces3msg5Time_ISaIvEEEEv@plt>
   2bf56:	48 89 df             	mov    rdi,rbx
   2bf59:	4c 8d 25 20 f7 09 00 	lea    r12,[rip+0x9f720]        # cb680 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin>
   2bf60:	31 db                	xor    ebx,ebx
   2bf62:	48 89 84 24 a0 01 00 	mov    QWORD PTR [rsp+0x1a0],rax
   2bf69:	00 
   2bf6a:	e8 f1 fa fe ff       	call   1ba60 <_ZN6rclcpp4TimeD1Ev@plt>
   2bf6f:	4c 89 f7             	mov    rdi,r14
   2bf72:	48 8d 2d 07 f8 09 00 	lea    rbp,[rip+0x9f807]        # cb780 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin>
   2bf79:	4c 8d 35 00 f6 09 00 	lea    r14,[rip+0x9f600]        # cb580 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_kin>
   2bf80:	e8 8b f8 fe ff       	call   1b810 <_ZN6rclcpp5ClockD1Ev@plt>
   2bf85:	48 8d 05 f4 fd 09 00 	lea    rax,[rip+0x9fdf4]        # cbd80 <_ZL19g_joint_name_single>
   2bf8c:	4c 8d 3d cd 01 0a 00 	lea    r15,[rip+0xa01cd]        # cc160 <_ZL12g_joint_name>
   2bf93:	48 89 44 24 28       	mov    QWORD PTR [rsp+0x28],rax
   2bf98:	48 8d 84 24 40 02 00 	lea    rax,[rsp+0x240]
   2bf9f:	00 
   2bfa0:	48 89 44 24 48       	mov    QWORD PTR [rsp+0x48],rax
   2bfa5:	e9 2f 02 00 00       	jmp    2c1d9 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x9c9>
   2bfaa:	66 0f 1f 44 00 00    	nop    WORD PTR [rax+rax*1+0x0]
   2bfb0:	48 39 fe             	cmp    rsi,rdi
   2bfb3:	0f 84 ff 04 00 00    	je     2c4b8 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xca8>
   2bfb9:	48 8d 47 10          	lea    rax,[rdi+0x10]
   2bfbd:	48 89 07             	mov    QWORD PTR [rdi],rax
   2bfc0:	49 8b 37             	mov    rsi,QWORD PTR [r15]
   2bfc3:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2bfca:	00 
   2bfcb:	49 8b 57 08          	mov    rdx,QWORD PTR [r15+0x8]
   2bfcf:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2bfd4:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2bfdb:	00 
   2bfdc:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2bfe1:	48 01 f2             	add    rdx,rsi
   2bfe4:	e8 67 5a ff ff       	call   21a50 <_ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEE12_M_constructIPcEEvT_S7_St20forward_iterator_tag.constprop.0>
   2bfe9:	48 83 84 24 40 01 00 	add    QWORD PTR [rsp+0x140],0x20
   2bff0:	00 20 
   2bff2:	48 8b bc 24 d0 01 00 	mov    rdi,QWORD PTR [rsp+0x1d0]
   2bff9:	00 
   2bffa:	48 3b bc 24 d8 01 00 	cmp    rdi,QWORD PTR [rsp+0x1d8]
   2c001:	00 
   2c002:	0f 84 08 04 00 00    	je     2c410 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xc00>
   2c008:	48 8d 47 10          	lea    rax,[rdi+0x10]
   2c00c:	48 89 07             	mov    QWORD PTR [rdi],rax
   2c00f:	49 8b 37             	mov    rsi,QWORD PTR [r15]
   2c012:	49 8b 57 08          	mov    rdx,QWORD PTR [r15+0x8]
   2c016:	48 01 f2             	add    rdx,rsi
   2c019:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c020:	00 
   2c021:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c026:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c02d:	00 
   2c02e:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c033:	e8 18 5a ff ff       	call   21a50 <_ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEE12_M_constructIPcEEvT_S7_St20forward_iterator_tag.constprop.0>
   2c038:	48 83 84 24 d0 01 00 	add    QWORD PTR [rsp+0x1d0],0x20
   2c03f:	00 20 
   2c041:	48 8b b4 24 58 01 00 	mov    rsi,QWORD PTR [rsp+0x158]
   2c048:	00 
   2c049:	48 3b b4 24 60 01 00 	cmp    rsi,QWORD PTR [rsp+0x160]
   2c050:	00 
   2c051:	0f 84 89 03 00 00    	je     2c3e0 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xbd0>
   2c057:	f2 0f 10 45 00       	movsd  xmm0,QWORD PTR [rbp+0x0]
   2c05c:	48 83 c6 08          	add    rsi,0x8
   2c060:	f2 0f 11 46 f8       	movsd  QWORD PTR [rsi-0x8],xmm0
   2c065:	48 89 b4 24 58 01 00 	mov    QWORD PTR [rsp+0x158],rsi
   2c06c:	00 
   2c06d:	48 8b b4 24 70 01 00 	mov    rsi,QWORD PTR [rsp+0x170]
   2c074:	00 
   2c075:	48 3b b4 24 78 01 00 	cmp    rsi,QWORD PTR [rsp+0x178]
   2c07c:	00 
   2c07d:	0f 84 2d 03 00 00    	je     2c3b0 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xba0>
   2c083:	f2 41 0f 10 04 24    	movsd  xmm0,QWORD PTR [r12]
   2c089:	48 83 c6 08          	add    rsi,0x8
   2c08d:	f2 0f 11 46 f8       	movsd  QWORD PTR [rsi-0x8],xmm0
   2c092:	48 89 b4 24 70 01 00 	mov    QWORD PTR [rsp+0x170],rsi
   2c099:	00 
   2c09a:	48 8b b4 24 88 01 00 	mov    rsi,QWORD PTR [rsp+0x188]
   2c0a1:	00 
   2c0a2:	48 3b b4 24 90 01 00 	cmp    rsi,QWORD PTR [rsp+0x190]
   2c0a9:	00 
   2c0aa:	0f 84 d0 02 00 00    	je     2c380 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xb70>
   2c0b0:	f2 41 0f 10 06       	movsd  xmm0,QWORD PTR [r14]
   2c0b5:	48 83 c6 08          	add    rsi,0x8
   2c0b9:	f2 0f 11 46 f8       	movsd  QWORD PTR [rsi-0x8],xmm0
   2c0be:	48 89 b4 24 88 01 00 	mov    QWORD PTR [rsp+0x188],rsi
   2c0c5:	00 
   2c0c6:	48 8b b4 24 e8 01 00 	mov    rsi,QWORD PTR [rsp+0x1e8]
   2c0cd:	00 
   2c0ce:	48 3b b4 24 f0 01 00 	cmp    rsi,QWORD PTR [rsp+0x1f0]
   2c0d5:	00 
   2c0d6:	0f 84 74 02 00 00    	je     2c350 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xb40>
   2c0dc:	f2 0f 10 45 00       	movsd  xmm0,QWORD PTR [rbp+0x0]
   2c0e1:	48 83 c6 08          	add    rsi,0x8
   2c0e5:	f2 0f 11 46 f8       	movsd  QWORD PTR [rsi-0x8],xmm0
   2c0ea:	48 89 b4 24 e8 01 00 	mov    QWORD PTR [rsp+0x1e8],rsi
   2c0f1:	00 
   2c0f2:	48 8b b4 24 00 02 00 	mov    rsi,QWORD PTR [rsp+0x200]
   2c0f9:	00 
   2c0fa:	48 3b b4 24 08 02 00 	cmp    rsi,QWORD PTR [rsp+0x208]
   2c101:	00 
   2c102:	0f 84 18 02 00 00    	je     2c320 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xb10>
   2c108:	f2 41 0f 10 04 24    	movsd  xmm0,QWORD PTR [r12]
   2c10e:	48 83 c6 08          	add    rsi,0x8
   2c112:	f2 0f 11 46 f8       	movsd  QWORD PTR [rsi-0x8],xmm0
   2c117:	48 89 b4 24 00 02 00 	mov    QWORD PTR [rsp+0x200],rsi
   2c11e:	00 
   2c11f:	48 8b b4 24 18 02 00 	mov    rsi,QWORD PTR [rsp+0x218]
   2c126:	00 
   2c127:	48 3b b4 24 20 02 00 	cmp    rsi,QWORD PTR [rsp+0x220]
   2c12e:	00 
   2c12f:	0f 84 b3 01 00 00    	je     2c2e8 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xad8>
   2c135:	f2 41 0f 10 06       	movsd  xmm0,QWORD PTR [r14]
   2c13a:	48 83 c6 08          	add    rsi,0x8
   2c13e:	f2 0f 11 46 f8       	movsd  QWORD PTR [rsi-0x8],xmm0
   2c143:	48 89 b4 24 18 02 00 	mov    QWORD PTR [rsp+0x218],rsi
   2c14a:	00 
   2c14b:	48 8b b4 24 30 02 00 	mov    rsi,QWORD PTR [rsp+0x230]
   2c152:	00 
   2c153:	48 3b b4 24 38 02 00 	cmp    rsi,QWORD PTR [rsp+0x238]
   2c15a:	00 
   2c15b:	0f 84 4f 01 00 00    	je     2c2b0 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xaa0>
   2c161:	48 8b 44 24 10       	mov    rax,QWORD PTR [rsp+0x10]
   2c166:	48 83 c6 08          	add    rsi,0x8
   2c16a:	f2 0f 10 00          	movsd  xmm0,QWORD PTR [rax]
   2c16e:	f2 0f 11 46 f8       	movsd  QWORD PTR [rsi-0x8],xmm0
   2c173:	48 89 b4 24 30 02 00 	mov    QWORD PTR [rsp+0x230],rsi
   2c17a:	00 
   2c17b:	48 8b b4 24 48 02 00 	mov    rsi,QWORD PTR [rsp+0x248]
   2c182:	00 
   2c183:	48 3b b4 24 50 02 00 	cmp    rsi,QWORD PTR [rsp+0x250]
   2c18a:	00 
   2c18b:	0f 84 ef 00 00 00    	je     2c280 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xa70>
   2c191:	48 8b 44 24 08       	mov    rax,QWORD PTR [rsp+0x8]
   2c196:	48 83 c6 08          	add    rsi,0x8
   2c19a:	f2 0f 10 00          	movsd  xmm0,QWORD PTR [rax]
   2c19e:	f2 0f 11 46 f8       	movsd  QWORD PTR [rsi-0x8],xmm0
   2c1a3:	48 89 b4 24 48 02 00 	mov    QWORD PTR [rsp+0x248],rsi
   2c1aa:	00 
   2c1ab:	83 c3 01             	add    ebx,0x1
   2c1ae:	49 83 c6 08          	add    r14,0x8
   2c1b2:	49 83 c4 08          	add    r12,0x8
   2c1b6:	48 83 c5 08          	add    rbp,0x8
   2c1ba:	48 83 44 24 08 08    	add    QWORD PTR [rsp+0x8],0x8
   2c1c0:	49 83 c7 20          	add    r15,0x20
   2c1c4:	48 83 44 24 10 08    	add    QWORD PTR [rsp+0x10],0x8
   2c1ca:	48 83 44 24 28 20    	add    QWORD PTR [rsp+0x28],0x20
   2c1d0:	83 fb 1f             	cmp    ebx,0x1f
   2c1d3:	0f 84 17 03 00 00    	je     2c4f0 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xce0>
   2c1d9:	49 8b 85 88 0b 00 00 	mov    rax,QWORD PTR [r13+0xb88]
   2c1e0:	48 0f a3 d8          	bt     rax,rbx
   2c1e4:	73 c5                	jae    2c1ab <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x99b>
   2c1e6:	41 80 bd 7f 0b 00 00 	cmp    BYTE PTR [r13+0xb7f],0x0
   2c1ed:	00 
   2c1ee:	48 8b bc 24 40 01 00 	mov    rdi,QWORD PTR [rsp+0x140]
   2c1f5:	00 
   2c1f6:	48 8b b4 24 48 01 00 	mov    rsi,QWORD PTR [rsp+0x148]
   2c1fd:	00 
   2c1fe:	0f 85 ac fd ff ff    	jne    2bfb0 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x7a0>
   2c204:	48 39 fe             	cmp    rsi,rdi
   2c207:	0f 84 73 02 00 00    	je     2c480 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xc70>
   2c20d:	48 8d 47 10          	lea    rax,[rdi+0x10]
   2c211:	48 89 07             	mov    QWORD PTR [rdi],rax
   2c214:	48 8b 44 24 28       	mov    rax,QWORD PTR [rsp+0x28]
   2c219:	48 8b 30             	mov    rsi,QWORD PTR [rax]
   2c21c:	48 8b 50 08          	mov    rdx,QWORD PTR [rax+0x8]
   2c220:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c227:	00 
   2c228:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c22d:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c234:	00 
   2c235:	48 01 f2             	add    rdx,rsi
   2c238:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c23d:	e8 0e 58 ff ff       	call   21a50 <_ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEE12_M_constructIPcEEvT_S7_St20forward_iterator_tag.constprop.0>
   2c242:	48 83 84 24 40 01 00 	add    QWORD PTR [rsp+0x140],0x20
   2c249:	00 20 
   2c24b:	48 8b bc 24 d0 01 00 	mov    rdi,QWORD PTR [rsp+0x1d0]
   2c252:	00 
   2c253:	48 3b bc 24 d8 01 00 	cmp    rdi,QWORD PTR [rsp+0x1d8]
   2c25a:	00 
   2c25b:	0f 84 e7 01 00 00    	je     2c448 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xc38>
   2c261:	48 8d 47 10          	lea    rax,[rdi+0x10]
   2c265:	48 89 07             	mov    QWORD PTR [rdi],rax
   2c268:	48 8b 44 24 28       	mov    rax,QWORD PTR [rsp+0x28]
   2c26d:	48 8b 30             	mov    rsi,QWORD PTR [rax]
   2c270:	48 8b 50 08          	mov    rdx,QWORD PTR [rax+0x8]
   2c274:	48 01 f2             	add    rdx,rsi
   2c277:	e9 9d fd ff ff       	jmp    2c019 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x809>
   2c27c:	0f 1f 40 00          	nop    DWORD PTR [rax+0x0]
   2c280:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c287:	00 
   2c288:	48 8b 54 24 08       	mov    rdx,QWORD PTR [rsp+0x8]
   2c28d:	48 8b 7c 24 48       	mov    rdi,QWORD PTR [rsp+0x48]
   2c292:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c297:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c29e:	00 
   2c29f:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c2a4:	e8 97 14 02 00       	call   4d740 <_ZNSt6vectorIdSaIdEE17_M_realloc_insertIJRKdEEEvN9__gnu_cxx17__normal_iteratorIPdS1_EEDpOT_>
   2c2a9:	e9 fd fe ff ff       	jmp    2c1ab <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x99b>
   2c2ae:	66 90                	xchg   ax,ax
   2c2b0:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c2b7:	00 
   2c2b8:	48 8b 54 24 10       	mov    rdx,QWORD PTR [rsp+0x10]
   2c2bd:	48 8d bc 24 28 02 00 	lea    rdi,[rsp+0x228]
   2c2c4:	00 
   2c2c5:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c2ca:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c2d1:	00 
   2c2d2:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c2d7:	e8 64 14 02 00       	call   4d740 <_ZNSt6vectorIdSaIdEE17_M_realloc_insertIJRKdEEEvN9__gnu_cxx17__normal_iteratorIPdS1_EEDpOT_>
   2c2dc:	e9 9a fe ff ff       	jmp    2c17b <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x96b>
   2c2e1:	0f 1f 80 00 00 00 00 	nop    DWORD PTR [rax+0x0]
   2c2e8:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c2ef:	00 
   2c2f0:	48 8d bc 24 10 02 00 	lea    rdi,[rsp+0x210]
   2c2f7:	00 
   2c2f8:	4c 89 f2             	mov    rdx,r14
   2c2fb:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c300:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c307:	00 
   2c308:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c30d:	e8 2e 14 02 00       	call   4d740 <_ZNSt6vectorIdSaIdEE17_M_realloc_insertIJRKdEEEvN9__gnu_cxx17__normal_iteratorIPdS1_EEDpOT_>
   2c312:	e9 34 fe ff ff       	jmp    2c14b <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x93b>
   2c317:	66 0f 1f 84 00 00 00 	nop    WORD PTR [rax+rax*1+0x0]
   2c31e:	00 00 
   2c320:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c327:	00 
   2c328:	48 8d bc 24 f8 01 00 	lea    rdi,[rsp+0x1f8]
   2c32f:	00 
   2c330:	4c 89 e2             	mov    rdx,r12
   2c333:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c338:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c33f:	00 
   2c340:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c345:	e8 f6 13 02 00       	call   4d740 <_ZNSt6vectorIdSaIdEE17_M_realloc_insertIJRKdEEEvN9__gnu_cxx17__normal_iteratorIPdS1_EEDpOT_>
   2c34a:	e9 d0 fd ff ff       	jmp    2c11f <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x90f>
   2c34f:	90                   	nop
   2c350:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c357:	00 
   2c358:	48 8d bc 24 e0 01 00 	lea    rdi,[rsp+0x1e0]
   2c35f:	00 
   2c360:	48 89 ea             	mov    rdx,rbp
   2c363:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c368:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c36f:	00 
   2c370:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c375:	e8 c6 13 02 00       	call   4d740 <_ZNSt6vectorIdSaIdEE17_M_realloc_insertIJRKdEEEvN9__gnu_cxx17__normal_iteratorIPdS1_EEDpOT_>
   2c37a:	e9 73 fd ff ff       	jmp    2c0f2 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x8e2>
   2c37f:	90                   	nop
   2c380:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c387:	00 
   2c388:	48 8d bc 24 80 01 00 	lea    rdi,[rsp+0x180]
   2c38f:	00 
   2c390:	4c 89 f2             	mov    rdx,r14
   2c393:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c398:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c39f:	00 
   2c3a0:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c3a5:	e8 96 13 02 00       	call   4d740 <_ZNSt6vectorIdSaIdEE17_M_realloc_insertIJRKdEEEvN9__gnu_cxx17__normal_iteratorIPdS1_EEDpOT_>
   2c3aa:	e9 17 fd ff ff       	jmp    2c0c6 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x8b6>
   2c3af:	90                   	nop
   2c3b0:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c3b7:	00 
   2c3b8:	48 8d bc 24 68 01 00 	lea    rdi,[rsp+0x168]
   2c3bf:	00 
   2c3c0:	4c 89 e2             	mov    rdx,r12
   2c3c3:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c3c8:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c3cf:	00 
   2c3d0:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c3d5:	e8 66 13 02 00       	call   4d740 <_ZNSt6vectorIdSaIdEE17_M_realloc_insertIJRKdEEEvN9__gnu_cxx17__normal_iteratorIPdS1_EEDpOT_>
   2c3da:	e9 bb fc ff ff       	jmp    2c09a <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x88a>
   2c3df:	90                   	nop
   2c3e0:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c3e7:	00 
   2c3e8:	48 8d bc 24 50 01 00 	lea    rdi,[rsp+0x150]
   2c3ef:	00 
   2c3f0:	48 89 ea             	mov    rdx,rbp
   2c3f3:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c3f8:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c3ff:	00 
   2c400:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c405:	e8 36 13 02 00       	call   4d740 <_ZNSt6vectorIdSaIdEE17_M_realloc_insertIJRKdEEEvN9__gnu_cxx17__normal_iteratorIPdS1_EEDpOT_>
   2c40a:	e9 5e fc ff ff       	jmp    2c06d <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x85d>
   2c40f:	90                   	nop
   2c410:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c417:	00 
   2c418:	4c 8d 84 24 c8 01 00 	lea    r8,[rsp+0x1c8]
   2c41f:	00 
   2c420:	48 89 fe             	mov    rsi,rdi
   2c423:	4c 89 fa             	mov    rdx,r15
   2c426:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c42b:	4c 89 c7             	mov    rdi,r8
   2c42e:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c435:	00 
   2c436:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c43b:	e8 e0 18 02 00       	call   4dd20 <_ZNSt6vectorINSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEESaIS5_EE17_M_realloc_insertIJRKS5_EEEvN9__gnu_cxx17__normal_iteratorIPS5_S7_EEDpOT_>
   2c440:	e9 fc fb ff ff       	jmp    2c041 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x831>
   2c445:	0f 1f 00             	nop    DWORD PTR [rax]
   2c448:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c44f:	00 
   2c450:	4c 8d 84 24 c8 01 00 	lea    r8,[rsp+0x1c8]
   2c457:	00 
   2c458:	48 8b 54 24 28       	mov    rdx,QWORD PTR [rsp+0x28]
   2c45d:	48 89 fe             	mov    rsi,rdi
   2c460:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c465:	4c 89 c7             	mov    rdi,r8
   2c468:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c46f:	00 
   2c470:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c475:	e8 a6 18 02 00       	call   4dd20 <_ZNSt6vectorINSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEESaIS5_EE17_M_realloc_insertIJRKS5_EEEvN9__gnu_cxx17__normal_iteratorIPS5_S7_EEDpOT_>
   2c47a:	e9 c2 fb ff ff       	jmp    2c041 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x831>
   2c47f:	90                   	nop
   2c480:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c487:	00 
   2c488:	48 8b 54 24 28       	mov    rdx,QWORD PTR [rsp+0x28]
   2c48d:	48 8d bc 24 38 01 00 	lea    rdi,[rsp+0x138]
   2c494:	00 
   2c495:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c49a:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c4a1:	00 
   2c4a2:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c4a7:	e8 74 18 02 00       	call   4dd20 <_ZNSt6vectorINSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEESaIS5_EE17_M_realloc_insertIJRKS5_EEEvN9__gnu_cxx17__normal_iteratorIPS5_S7_EEDpOT_>
   2c4ac:	e9 9a fd ff ff       	jmp    2c24b <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xa3b>
   2c4b1:	0f 1f 80 00 00 00 00 	nop    DWORD PTR [rax+0x0]
   2c4b8:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c4bf:	00 
   2c4c0:	48 8d bc 24 38 01 00 	lea    rdi,[rsp+0x138]
   2c4c7:	00 
   2c4c8:	4c 89 fa             	mov    rdx,r15
   2c4cb:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c4d0:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c4d7:	00 
   2c4d8:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c4dd:	e8 3e 18 02 00       	call   4dd20 <_ZNSt6vectorINSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEESaIS5_EE17_M_realloc_insertIJRKS5_EEEvN9__gnu_cxx17__normal_iteratorIPS5_S7_EEDpOT_>
   2c4e2:	e9 0b fb ff ff       	jmp    2bff2 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x7e2>
   2c4e7:	66 0f 1f 84 00 00 00 	nop    WORD PTR [rax+rax*1+0x0]
   2c4ee:	00 00 
   2c4f0:	49 8b ad 40 0a 00 00 	mov    rbp,QWORD PTR [r13+0xa40]
   2c4f7:	80 7d 70 00          	cmp    BYTE PTR [rbp+0x70],0x0
   2c4fb:	0f 84 b7 02 00 00    	je     2c7b8 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xfa8>
   2c501:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2c508:	00 
   2c509:	bf 88 00 00 00       	mov    edi,0x88
   2c50e:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2c513:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c51a:	00 
   2c51b:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c520:	e8 cb f4 fe ff       	call   1b9f0 <_Znwm@plt>
   2c525:	49 89 c4             	mov    r12,rax
   2c528:	48 8d b4 24 10 01 00 	lea    rsi,[rsp+0x110]
   2c52f:	00 
   2c530:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c537:	00 
   2c538:	4c 89 e7             	mov    rdi,r12
   2c53b:	48 89 74 24 20       	mov    QWORD PTR [rsp+0x20],rsi
   2c540:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c545:	e8 86 1a 02 00       	call   4dfd0 <_ZN11sensor_msgs3msg11JointState_ISaIvEEC1ERKS3_>
   2c54a:	80 7d 70 00          	cmp    BYTE PTR [rbp+0x70],0x0
   2c54e:	4c 89 64 24 70       	mov    QWORD PTR [rsp+0x70],r12
   2c553:	48 c7 44 24 60 00 00 	mov    QWORD PTR [rsp+0x60],0x0
   2c55a:	00 00 
   2c55c:	0f 84 e7 00 00 00    	je     2c649 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xe39>
   2c562:	48 89 ef             	mov    rdi,rbp
   2c565:	e8 16 f5 fe ff       	call   1ba80 <_ZNK6rclcpp13PublisherBase22get_subscription_countEv@plt>
   2c56a:	48 89 ef             	mov    rdi,rbp
   2c56d:	48 89 c3             	mov    rbx,rax
   2c570:	e8 9b ef fe ff       	call   1b510 <_ZNK6rclcpp13PublisherBase36get_intra_process_subscription_countEv@plt>
   2c575:	48 39 c3             	cmp    rbx,rax
   2c578:	48 8d 75 78          	lea    rsi,[rbp+0x78]
   2c57c:	48 8b 44 24 70       	mov    rax,QWORD PTR [rsp+0x70]
   2c581:	0f 86 f6 0f 00 00    	jbe    2d57d <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d6d>
   2c587:	48 8b 7c 24 30       	mov    rdi,QWORD PTR [rsp+0x30]
   2c58c:	48 89 84 24 80 00 00 	mov    QWORD PTR [rsp+0x80],rax
   2c593:	00 
   2c594:	48 c7 44 24 70 00 00 	mov    QWORD PTR [rsp+0x70],0x0
   2c59b:	00 00 
   2c59d:	e8 6e 55 ff ff       	call   21b10 <_ZNSt12__shared_ptrIN6rclcpp12experimental19IntraProcessManagerELN9__gnu_cxx12_Lock_policyE2EEC2ERKSt10__weak_ptrIS2_LS4_2EESt9nothrow_t.constprop.0>
   2c5a2:	48 8b b4 24 b0 00 00 	mov    rsi,QWORD PTR [rsp+0xb0]
   2c5a9:	00 
   2c5aa:	48 85 f6             	test   rsi,rsi
   2c5ad:	0f 84 28 39 ff ff    	je     1fedb <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x25f>
   2c5b3:	48 83 bc 24 80 00 00 	cmp    QWORD PTR [rsp+0x80],0x0
   2c5ba:	00 00 
   2c5bc:	0f 84 9a 38 ff ff    	je     1fe5c <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x1e0>
   2c5c2:	48 8b 5c 24 40       	mov    rbx,QWORD PTR [rsp+0x40]
   2c5c7:	48 8b 84 24 80 00 00 	mov    rax,QWORD PTR [rsp+0x80]
   2c5ce:	00 
   2c5cf:	4c 8d 85 e2 01 00 00 	lea    r8,[rbp+0x1e2]
   2c5d6:	48 c7 84 24 80 00 00 	mov    QWORD PTR [rsp+0x80],0x0
   2c5dd:	00 00 00 00 00 
   2c5e2:	48 8b 95 88 00 00 00 	mov    rdx,QWORD PTR [rbp+0x88]
   2c5e9:	48 8b 7c 24 38       	mov    rdi,QWORD PTR [rsp+0x38]
   2c5ee:	48 89 d9             	mov    rcx,rbx
   2c5f1:	48 89 84 24 90 00 00 	mov    QWORD PTR [rsp+0x90],rax
   2c5f8:	00 
   2c5f9:	e8 c2 eb 02 00       	call   5b1c0 <_ZN6rclcpp12experimental19IntraProcessManager42do_intra_process_publish_and_return_sharedIN11sensor_msgs3msg11JointState_ISaIvEEES7_S6_St14default_deleteIS7_EEESt10shared_ptrIKT_EmSt10unique_ptrISB_T2_ERNS_9allocator11AllocRebindISB_E14allocator_typeE>
   2c5fe:	48 89 df             	mov    rdi,rbx
   2c601:	e8 8a 13 02 00       	call   4d990 <_ZNSt10unique_ptrIN11sensor_msgs3msg11JointState_ISaIvEEESt14default_deleteIS4_EED1Ev>
   2c606:	48 8b bc 24 b8 00 00 	mov    rdi,QWORD PTR [rsp+0xb8]
   2c60d:	00 
   2c60e:	48 85 ff             	test   rdi,rdi
   2c611:	74 05                	je     2c618 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xe08>
   2c613:	e8 f8 38 01 00       	call   3ff10 <_ZNSt16_Sp_counted_baseILN9__gnu_cxx12_Lock_policyE2EE10_M_releaseEv>
   2c618:	48 8d bc 24 80 00 00 	lea    rdi,[rsp+0x80]
   2c61f:	00 
   2c620:	e8 6b 13 02 00       	call   4d990 <_ZNSt10unique_ptrIN11sensor_msgs3msg11JointState_ISaIvEEESt14default_deleteIS4_EED1Ev>
   2c625:	48 8b b4 24 a0 00 00 	mov    rsi,QWORD PTR [rsp+0xa0]
   2c62c:	00 
   2c62d:	48 89 ef             	mov    rdi,rbp
   2c630:	e8 6b 12 02 00       	call   4d8a0 <_ZN6rclcpp9PublisherIN11sensor_msgs3msg11JointState_ISaIvEEES4_E24do_inter_process_publishERKS5_>
   2c635:	48 8b bc 24 a8 00 00 	mov    rdi,QWORD PTR [rsp+0xa8]
   2c63c:	00 
   2c63d:	48 85 ff             	test   rdi,rdi
   2c640:	74 12                	je     2c654 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xe44>
   2c642:	e8 c9 38 01 00       	call   3ff10 <_ZNSt16_Sp_counted_baseILN9__gnu_cxx12_Lock_policyE2EE10_M_releaseEv>
   2c647:	eb 0b                	jmp    2c654 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xe44>
   2c649:	4c 89 e6             	mov    rsi,r12
   2c64c:	48 89 ef             	mov    rdi,rbp
   2c64f:	e8 4c 12 02 00       	call   4d8a0 <_ZN6rclcpp9PublisherIN11sensor_msgs3msg11JointState_ISaIvEEES4_E24do_inter_process_publishERKS5_>
   2c654:	48 8d 7c 24 70       	lea    rdi,[rsp+0x70]
   2c659:	e8 32 13 02 00       	call   4d990 <_ZNSt10unique_ptrIN11sensor_msgs3msg11JointState_ISaIvEEESt14default_deleteIS4_EED1Ev>
   2c65e:	48 8d 7c 24 60       	lea    rdi,[rsp+0x60]
   2c663:	e8 28 13 02 00       	call   4d990 <_ZNSt10unique_ptrIN11sensor_msgs3msg11JointState_ISaIvEEESt14default_deleteIS4_EED1Ev>
   2c668:	49 8b ad 50 0a 00 00 	mov    rbp,QWORD PTR [r13+0xa50]
   2c66f:	80 7d 70 00          	cmp    BYTE PTR [rbp+0x70],0x0
   2c673:	0f 84 72 01 00 00    	je     2c7eb <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xfdb>
   2c679:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c680:	00 
   2c681:	bf b8 00 00 00       	mov    edi,0xb8
   2c686:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c68b:	e8 60 f3 fe ff       	call   1b9f0 <_Znwm@plt>
   2c690:	49 89 c4             	mov    r12,rax
   2c693:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c69a:	00 
   2c69b:	48 89 c6             	mov    rsi,rax
   2c69e:	4c 89 e7             	mov    rdi,r12
   2c6a1:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c6a6:	e8 c5 23 02 00       	call   4ea70 <_ZN13communication3msg15ActuatorStates_ISaIvEEC1ERKS3_>
   2c6ab:	80 7d 70 00          	cmp    BYTE PTR [rbp+0x70],0x0
   2c6af:	4c 89 64 24 70       	mov    QWORD PTR [rsp+0x70],r12
   2c6b4:	48 c7 44 24 60 00 00 	mov    QWORD PTR [rsp+0x60],0x0
   2c6bb:	00 00 
   2c6bd:	0f 84 1a 10 00 00    	je     2d6dd <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1ecd>
   2c6c3:	48 89 ef             	mov    rdi,rbp
   2c6c6:	e8 b5 f3 fe ff       	call   1ba80 <_ZNK6rclcpp13PublisherBase22get_subscription_countEv@plt>
   2c6cb:	48 89 ef             	mov    rdi,rbp
   2c6ce:	48 89 c3             	mov    rbx,rax
   2c6d1:	e8 3a ee fe ff       	call   1b510 <_ZNK6rclcpp13PublisherBase36get_intra_process_subscription_countEv@plt>
   2c6d6:	48 39 c3             	cmp    rbx,rax
   2c6d9:	48 8d 75 78          	lea    rsi,[rbp+0x78]
   2c6dd:	48 8b 44 24 70       	mov    rax,QWORD PTR [rsp+0x70]
   2c6e2:	0f 86 30 0f 00 00    	jbe    2d618 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1e08>
   2c6e8:	48 8b 7c 24 30       	mov    rdi,QWORD PTR [rsp+0x30]
   2c6ed:	48 89 84 24 80 00 00 	mov    QWORD PTR [rsp+0x80],rax
   2c6f4:	00 
   2c6f5:	48 c7 44 24 70 00 00 	mov    QWORD PTR [rsp+0x70],0x0
   2c6fc:	00 00 
   2c6fe:	e8 0d 54 ff ff       	call   21b10 <_ZNSt12__shared_ptrIN6rclcpp12experimental19IntraProcessManagerELN9__gnu_cxx12_Lock_policyE2EEC2ERKSt10__weak_ptrIS2_LS4_2EESt9nothrow_t.constprop.0>
   2c703:	48 8b b4 24 b0 00 00 	mov    rsi,QWORD PTR [rsp+0xb0]
   2c70a:	00 
   2c70b:	48 85 f6             	test   rsi,rsi
   2c70e:	0f 84 09 36 ff ff    	je     1fd1d <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0xa1>
   2c714:	48 83 bc 24 80 00 00 	cmp    QWORD PTR [rsp+0x80],0x0
   2c71b:	00 00 
   2c71d:	0f 84 c8 35 ff ff    	je     1fceb <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x6f>
   2c723:	48 8b 5c 24 40       	mov    rbx,QWORD PTR [rsp+0x40]
   2c728:	48 8b 84 24 80 00 00 	mov    rax,QWORD PTR [rsp+0x80]
   2c72f:	00 
   2c730:	4c 8d 85 e2 01 00 00 	lea    r8,[rbp+0x1e2]
   2c737:	48 c7 84 24 80 00 00 	mov    QWORD PTR [rsp+0x80],0x0
   2c73e:	00 00 00 00 00 
   2c743:	48 8b 95 88 00 00 00 	mov    rdx,QWORD PTR [rbp+0x88]
   2c74a:	48 8b 7c 24 38       	mov    rdi,QWORD PTR [rsp+0x38]
   2c74f:	48 89 d9             	mov    rcx,rbx
   2c752:	48 89 84 24 90 00 00 	mov    QWORD PTR [rsp+0x90],rax
   2c759:	00 
   2c75a:	e8 21 d7 02 00       	call   59e80 <_ZN6rclcpp12experimental19IntraProcessManager42do_intra_process_publish_and_return_sharedIN13communication3msg15ActuatorStates_ISaIvEEES7_S6_St14default_deleteIS7_EEESt10shared_ptrIKT_EmSt10unique_ptrISB_T2_ERNS_9allocator11AllocRebindISB_E14allocator_typeE>
   2c75f:	48 89 df             	mov    rdi,rbx
   2c762:	e8 19 14 02 00       	call   4db80 <_ZNSt10unique_ptrIN13communication3msg15ActuatorStates_ISaIvEEESt14default_deleteIS4_EED1Ev>
   2c767:	48 8b bc 24 b8 00 00 	mov    rdi,QWORD PTR [rsp+0xb8]
   2c76e:	00 
   2c76f:	48 85 ff             	test   rdi,rdi
   2c772:	74 05                	je     2c779 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xf69>
   2c774:	e8 97 37 01 00       	call   3ff10 <_ZNSt16_Sp_counted_baseILN9__gnu_cxx12_Lock_policyE2EE10_M_releaseEv>
   2c779:	48 8d bc 24 80 00 00 	lea    rdi,[rsp+0x80]
   2c780:	00 
   2c781:	e8 fa 13 02 00       	call   4db80 <_ZNSt10unique_ptrIN13communication3msg15ActuatorStates_ISaIvEEESt14default_deleteIS4_EED1Ev>
   2c786:	48 8b b4 24 a0 00 00 	mov    rsi,QWORD PTR [rsp+0xa0]
   2c78d:	00 
   2c78e:	48 89 ef             	mov    rdi,rbp
   2c791:	e8 fa 12 02 00       	call   4da90 <_ZN6rclcpp9PublisherIN13communication3msg15ActuatorStates_ISaIvEEES4_E24do_inter_process_publishERKS5_>
   2c796:	48 8b bc 24 a8 00 00 	mov    rdi,QWORD PTR [rsp+0xa8]
   2c79d:	00 
   2c79e:	48 85 ff             	test   rdi,rdi
   2c7a1:	0f 84 07 0f 00 00    	je     2d6ae <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1e9e>
   2c7a7:	e8 64 37 01 00       	call   3ff10 <_ZNSt16_Sp_counted_baseILN9__gnu_cxx12_Lock_policyE2EE10_M_releaseEv>
   2c7ac:	e9 fd 0e 00 00       	jmp    2d6ae <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1e9e>
   2c7b1:	0f 1f 80 00 00 00 00 	nop    DWORD PTR [rax+0x0]
   2c7b8:	48 8d b4 24 10 01 00 	lea    rsi,[rsp+0x110]
   2c7bf:	00 
   2c7c0:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c7c7:	00 
   2c7c8:	48 89 ef             	mov    rdi,rbp
   2c7cb:	48 89 74 24 20       	mov    QWORD PTR [rsp+0x20],rsi
   2c7d0:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c7d5:	e8 c6 10 02 00       	call   4d8a0 <_ZN6rclcpp9PublisherIN11sensor_msgs3msg11JointState_ISaIvEEES4_E24do_inter_process_publishERKS5_>
   2c7da:	49 8b ad 50 0a 00 00 	mov    rbp,QWORD PTR [r13+0xa50]
   2c7e1:	80 7d 70 00          	cmp    BYTE PTR [rbp+0x70],0x0
   2c7e5:	0f 85 8e fe ff ff    	jne    2c679 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xe69>
   2c7eb:	48 8d 84 24 a0 01 00 	lea    rax,[rsp+0x1a0]
   2c7f2:	00 
   2c7f3:	48 89 ef             	mov    rdi,rbp
   2c7f6:	48 89 c6             	mov    rsi,rax
   2c7f9:	48 89 44 24 18       	mov    QWORD PTR [rsp+0x18],rax
   2c7fe:	e8 8d 12 02 00       	call   4da90 <_ZN6rclcpp9PublisherIN13communication3msg15ActuatorStates_ISaIvEEES4_E24do_inter_process_publishERKS5_>
   2c803:	49 8d ad 78 0b 00 00 	lea    rbp,[r13+0xb78]
   2c80a:	48 89 ef             	mov    rdi,rbp
   2c80d:	e8 7e f0 fe ff       	call   1b890 <pthread_spin_lock@plt>
   2c812:	49 8b b5 b0 0a 00 00 	mov    rsi,QWORD PTR [r13+0xab0]
   2c819:	48 8b 4e 38          	mov    rcx,QWORD PTR [rsi+0x38]
   2c81d:	48 8b 56 68          	mov    rdx,QWORD PTR [rsi+0x68]
   2c821:	48 8b 86 80 00 00 00 	mov    rax,QWORD PTR [rsi+0x80]
   2c828:	48 8b 7e 20          	mov    rdi,QWORD PTR [rsi+0x20]
   2c82c:	0f 10 09             	movups xmm1,XMMWORD PTR [rcx]
   2c82f:	48 8b 76 50          	mov    rsi,QWORD PTR [rsi+0x50]
   2c833:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c836:	0f 29 05 43 ec 09 00 	movaps XMMWORD PTR [rip+0x9ec43],xmm0        # cb480 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd>
   2c83d:	66 0f ef c0          	pxor   xmm0,xmm0
   2c841:	0f 12 c1             	movhlps xmm0,xmm1
   2c844:	0f 10 0a             	movups xmm1,XMMWORD PTR [rdx]
   2c847:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c84a:	0f 29 05 3f ec 09 00 	movaps XMMWORD PTR [rip+0x9ec3f],xmm0        # cb490 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x10>
   2c851:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c854:	0f 29 05 25 eb 09 00 	movaps XMMWORD PTR [rip+0x9eb25],xmm0        # cb380 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd>
   2c85b:	66 0f ef c0          	pxor   xmm0,xmm0
   2c85f:	0f 12 c1             	movhlps xmm0,xmm1
   2c862:	0f 10 08             	movups xmm1,XMMWORD PTR [rax]
   2c865:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c868:	0f 29 05 21 eb 09 00 	movaps XMMWORD PTR [rip+0x9eb21],xmm0        # cb390 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x10>
   2c86f:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c872:	0f 29 05 07 ea 09 00 	movaps XMMWORD PTR [rip+0x9ea07],xmm0        # cb280 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd>
   2c879:	66 0f ef c0          	pxor   xmm0,xmm0
   2c87d:	0f 12 c1             	movhlps xmm0,xmm1
   2c880:	0f 10 49 10          	movups xmm1,XMMWORD PTR [rcx+0x10]
   2c884:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c887:	0f 29 05 02 ea 09 00 	movaps XMMWORD PTR [rip+0x9ea02],xmm0        # cb290 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x10>
   2c88e:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c891:	0f 29 05 08 ec 09 00 	movaps XMMWORD PTR [rip+0x9ec08],xmm0        # cb4a0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x20>
   2c898:	66 0f ef c0          	pxor   xmm0,xmm0
   2c89c:	0f 12 c1             	movhlps xmm0,xmm1
   2c89f:	0f 10 4a 10          	movups xmm1,XMMWORD PTR [rdx+0x10]
   2c8a3:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c8a6:	0f 29 05 03 ec 09 00 	movaps XMMWORD PTR [rip+0x9ec03],xmm0        # cb4b0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x30>
   2c8ad:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c8b0:	0f 29 05 e9 ea 09 00 	movaps XMMWORD PTR [rip+0x9eae9],xmm0        # cb3a0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x20>
   2c8b7:	66 0f ef c0          	pxor   xmm0,xmm0
   2c8bb:	0f 12 c1             	movhlps xmm0,xmm1
   2c8be:	0f 10 48 10          	movups xmm1,XMMWORD PTR [rax+0x10]
   2c8c2:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c8c5:	0f 29 05 e4 ea 09 00 	movaps XMMWORD PTR [rip+0x9eae4],xmm0        # cb3b0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x30>
   2c8cc:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c8cf:	0f 29 05 ca e9 09 00 	movaps XMMWORD PTR [rip+0x9e9ca],xmm0        # cb2a0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x20>
   2c8d6:	66 0f ef c0          	pxor   xmm0,xmm0
   2c8da:	0f 12 c1             	movhlps xmm0,xmm1
   2c8dd:	0f 10 49 20          	movups xmm1,XMMWORD PTR [rcx+0x20]
   2c8e1:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c8e4:	0f 29 05 c5 e9 09 00 	movaps XMMWORD PTR [rip+0x9e9c5],xmm0        # cb2b0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x30>
   2c8eb:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c8ee:	0f 29 05 cb eb 09 00 	movaps XMMWORD PTR [rip+0x9ebcb],xmm0        # cb4c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x40>
   2c8f5:	66 0f ef c0          	pxor   xmm0,xmm0
   2c8f9:	0f 12 c1             	movhlps xmm0,xmm1
   2c8fc:	0f 10 4a 20          	movups xmm1,XMMWORD PTR [rdx+0x20]
   2c900:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c903:	0f 29 05 c6 eb 09 00 	movaps XMMWORD PTR [rip+0x9ebc6],xmm0        # cb4d0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x50>
   2c90a:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c90d:	0f 29 05 ac ea 09 00 	movaps XMMWORD PTR [rip+0x9eaac],xmm0        # cb3c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x40>
   2c914:	66 0f ef c0          	pxor   xmm0,xmm0
   2c918:	0f 12 c1             	movhlps xmm0,xmm1
   2c91b:	0f 10 48 20          	movups xmm1,XMMWORD PTR [rax+0x20]
   2c91f:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c922:	0f 29 05 a7 ea 09 00 	movaps XMMWORD PTR [rip+0x9eaa7],xmm0        # cb3d0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x50>
   2c929:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c92c:	0f 29 05 8d e9 09 00 	movaps XMMWORD PTR [rip+0x9e98d],xmm0        # cb2c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x40>
   2c933:	66 0f ef c0          	pxor   xmm0,xmm0
   2c937:	0f 12 c1             	movhlps xmm0,xmm1
   2c93a:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c93d:	0f 29 05 8c e9 09 00 	movaps XMMWORD PTR [rip+0x9e98c],xmm0        # cb2d0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x50>
   2c944:	0f 10 49 30          	movups xmm1,XMMWORD PTR [rcx+0x30]
   2c948:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c94b:	0f 29 05 8e eb 09 00 	movaps XMMWORD PTR [rip+0x9eb8e],xmm0        # cb4e0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x60>
   2c952:	66 0f ef c0          	pxor   xmm0,xmm0
   2c956:	0f 12 c1             	movhlps xmm0,xmm1
   2c959:	0f 10 4a 30          	movups xmm1,XMMWORD PTR [rdx+0x30]
   2c95d:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c960:	0f 29 05 89 eb 09 00 	movaps XMMWORD PTR [rip+0x9eb89],xmm0        # cb4f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x70>
   2c967:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c96a:	0f 29 05 6f ea 09 00 	movaps XMMWORD PTR [rip+0x9ea6f],xmm0        # cb3e0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x60>
   2c971:	66 0f ef c0          	pxor   xmm0,xmm0
   2c975:	0f 12 c1             	movhlps xmm0,xmm1
   2c978:	0f 10 48 30          	movups xmm1,XMMWORD PTR [rax+0x30]
   2c97c:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c97f:	0f 29 05 6a ea 09 00 	movaps XMMWORD PTR [rip+0x9ea6a],xmm0        # cb3f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x70>
   2c986:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c989:	0f 29 05 50 e9 09 00 	movaps XMMWORD PTR [rip+0x9e950],xmm0        # cb2e0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x60>
   2c990:	66 0f ef c0          	pxor   xmm0,xmm0
   2c994:	0f 12 c1             	movhlps xmm0,xmm1
   2c997:	0f 10 49 40          	movups xmm1,XMMWORD PTR [rcx+0x40]
   2c99b:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c99e:	0f 29 05 4b e9 09 00 	movaps XMMWORD PTR [rip+0x9e94b],xmm0        # cb2f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x70>
   2c9a5:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c9a8:	0f 29 05 51 eb 09 00 	movaps XMMWORD PTR [rip+0x9eb51],xmm0        # cb500 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x80>
   2c9af:	66 0f ef c0          	pxor   xmm0,xmm0
   2c9b3:	0f 12 c1             	movhlps xmm0,xmm1
   2c9b6:	0f 10 4a 40          	movups xmm1,XMMWORD PTR [rdx+0x40]
   2c9ba:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c9bd:	0f 29 05 4c eb 09 00 	movaps XMMWORD PTR [rip+0x9eb4c],xmm0        # cb510 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x90>
   2c9c4:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c9c7:	0f 29 05 32 ea 09 00 	movaps XMMWORD PTR [rip+0x9ea32],xmm0        # cb400 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x80>
   2c9ce:	66 0f ef c0          	pxor   xmm0,xmm0
   2c9d2:	0f 12 c1             	movhlps xmm0,xmm1
   2c9d5:	0f 10 48 40          	movups xmm1,XMMWORD PTR [rax+0x40]
   2c9d9:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c9dc:	0f 29 05 2d ea 09 00 	movaps XMMWORD PTR [rip+0x9ea2d],xmm0        # cb410 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x90>
   2c9e3:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2c9e6:	0f 29 05 13 e9 09 00 	movaps XMMWORD PTR [rip+0x9e913],xmm0        # cb300 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x80>
   2c9ed:	66 0f ef c0          	pxor   xmm0,xmm0
   2c9f1:	0f 12 c1             	movhlps xmm0,xmm1
   2c9f4:	0f 10 49 50          	movups xmm1,XMMWORD PTR [rcx+0x50]
   2c9f8:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2c9fb:	0f 29 05 0e e9 09 00 	movaps XMMWORD PTR [rip+0x9e90e],xmm0        # cb310 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x90>
   2ca02:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2ca05:	0f 29 05 14 eb 09 00 	movaps XMMWORD PTR [rip+0x9eb14],xmm0        # cb520 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0xa0>
   2ca0c:	66 0f ef c0          	pxor   xmm0,xmm0
   2ca10:	0f 12 c1             	movhlps xmm0,xmm1
   2ca13:	0f 10 4a 50          	movups xmm1,XMMWORD PTR [rdx+0x50]
   2ca17:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2ca1a:	0f 29 05 0f eb 09 00 	movaps XMMWORD PTR [rip+0x9eb0f],xmm0        # cb530 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0xb0>
   2ca21:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2ca24:	0f 29 05 f5 e9 09 00 	movaps XMMWORD PTR [rip+0x9e9f5],xmm0        # cb420 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0xa0>
   2ca2b:	66 0f ef c0          	pxor   xmm0,xmm0
   2ca2f:	0f 12 c1             	movhlps xmm0,xmm1
   2ca32:	0f 10 48 50          	movups xmm1,XMMWORD PTR [rax+0x50]
   2ca36:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2ca39:	0f 29 05 f0 e9 09 00 	movaps XMMWORD PTR [rip+0x9e9f0],xmm0        # cb430 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0xb0>
   2ca40:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2ca43:	0f 29 05 d6 e8 09 00 	movaps XMMWORD PTR [rip+0x9e8d6],xmm0        # cb320 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0xa0>
   2ca4a:	66 0f ef c0          	pxor   xmm0,xmm0
   2ca4e:	0f 12 c1             	movhlps xmm0,xmm1
   2ca51:	0f 10 49 60          	movups xmm1,XMMWORD PTR [rcx+0x60]
   2ca55:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2ca58:	0f 29 05 d1 e8 09 00 	movaps XMMWORD PTR [rip+0x9e8d1],xmm0        # cb330 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0xb0>
   2ca5f:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2ca62:	0f 29 05 d7 ea 09 00 	movaps XMMWORD PTR [rip+0x9ead7],xmm0        # cb540 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0xc0>
   2ca69:	66 0f ef c0          	pxor   xmm0,xmm0
   2ca6d:	0f 12 c1             	movhlps xmm0,xmm1
   2ca70:	0f 10 4a 60          	movups xmm1,XMMWORD PTR [rdx+0x60]
   2ca74:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2ca77:	0f 29 05 d2 ea 09 00 	movaps XMMWORD PTR [rip+0x9ead2],xmm0        # cb550 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0xd0>
   2ca7e:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2ca81:	0f 29 05 b8 e9 09 00 	movaps XMMWORD PTR [rip+0x9e9b8],xmm0        # cb440 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0xc0>
   2ca88:	66 0f ef c0          	pxor   xmm0,xmm0
   2ca8c:	0f 12 c1             	movhlps xmm0,xmm1
   2ca8f:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2ca92:	0f 29 05 b7 e9 09 00 	movaps XMMWORD PTR [rip+0x9e9b7],xmm0        # cb450 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0xd0>
   2ca99:	0f 10 48 60          	movups xmm1,XMMWORD PTR [rax+0x60]
   2ca9d:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2caa0:	0f 29 05 99 e8 09 00 	movaps XMMWORD PTR [rip+0x9e899],xmm0        # cb340 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0xc0>
   2caa7:	66 0f ef c0          	pxor   xmm0,xmm0
   2caab:	0f 12 c1             	movhlps xmm0,xmm1
   2caae:	0f 10 0f             	movups xmm1,XMMWORD PTR [rdi]
   2cab1:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cab4:	0f 29 05 95 e8 09 00 	movaps XMMWORD PTR [rip+0x9e895],xmm0        # cb350 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0xd0>
   2cabb:	66 0f ef c0          	pxor   xmm0,xmm0
   2cabf:	f3 0f 5a 41 70       	cvtss2sd xmm0,DWORD PTR [rcx+0x70]
   2cac4:	f2 0f 11 05 94 ea 09 	movsd  QWORD PTR [rip+0x9ea94],xmm0        # cb560 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0xe0>
   2cacb:	00 
   2cacc:	66 0f ef c0          	pxor   xmm0,xmm0
   2cad0:	f3 0f 5a 42 70       	cvtss2sd xmm0,DWORD PTR [rdx+0x70]
   2cad5:	f2 0f 11 05 83 e9 09 	movsd  QWORD PTR [rip+0x9e983],xmm0        # cb460 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0xe0>
   2cadc:	00 
   2cadd:	66 0f ef c0          	pxor   xmm0,xmm0
   2cae1:	f3 0f 5a 40 70       	cvtss2sd xmm0,DWORD PTR [rax+0x70]
   2cae6:	f2 0f 11 05 72 e8 09 	movsd  QWORD PTR [rip+0x9e872],xmm0        # cb360 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0xe0>
   2caed:	00 
   2caee:	66 0f ef c0          	pxor   xmm0,xmm0
   2caf2:	f3 0f 5a 41 74       	cvtss2sd xmm0,DWORD PTR [rcx+0x74]
   2caf7:	f2 0f 11 05 69 ea 09 	movsd  QWORD PTR [rip+0x9ea69],xmm0        # cb568 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0xe8>
   2cafe:	00 
   2caff:	66 0f ef c0          	pxor   xmm0,xmm0
   2cb03:	f3 0f 5a 42 74       	cvtss2sd xmm0,DWORD PTR [rdx+0x74]
   2cb08:	f2 0f 11 05 58 e9 09 	movsd  QWORD PTR [rip+0x9e958],xmm0        # cb468 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0xe8>
   2cb0f:	00 
   2cb10:	66 0f ef c0          	pxor   xmm0,xmm0
   2cb14:	f3 0f 5a 40 74       	cvtss2sd xmm0,DWORD PTR [rax+0x74]
   2cb19:	f2 0f 11 05 47 e8 09 	movsd  QWORD PTR [rip+0x9e847],xmm0        # cb368 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0xe8>
   2cb20:	00 
   2cb21:	66 0f ef c0          	pxor   xmm0,xmm0
   2cb25:	f3 0f 5a 41 78       	cvtss2sd xmm0,DWORD PTR [rcx+0x78]
   2cb2a:	f2 0f 11 05 3e ea 09 	movsd  QWORD PTR [rip+0x9ea3e],xmm0        # cb570 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0xf0>
   2cb31:	00 
   2cb32:	66 0f ef c0          	pxor   xmm0,xmm0
   2cb36:	f3 0f 5a 42 78       	cvtss2sd xmm0,DWORD PTR [rdx+0x78]
   2cb3b:	f2 0f 11 05 2d e9 09 	movsd  QWORD PTR [rip+0x9e92d],xmm0        # cb470 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0xf0>
   2cb42:	00 
   2cb43:	66 0f ef c0          	pxor   xmm0,xmm0
   2cb47:	f3 0f 5a 40 78       	cvtss2sd xmm0,DWORD PTR [rax+0x78]
   2cb4c:	f2 0f 11 05 1c e8 09 	movsd  QWORD PTR [rip+0x9e81c],xmm0        # cb370 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0xf0>
   2cb53:	00 
   2cb54:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2cb57:	0f 29 05 22 e6 09 00 	movaps XMMWORD PTR [rip+0x9e622],xmm0        # cb180 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd>
   2cb5e:	66 0f ef c0          	pxor   xmm0,xmm0
   2cb62:	0f 12 c1             	movhlps xmm0,xmm1
   2cb65:	0f 10 4f 10          	movups xmm1,XMMWORD PTR [rdi+0x10]
   2cb69:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cb6c:	0f 29 05 1d e6 09 00 	movaps XMMWORD PTR [rip+0x9e61d],xmm0        # cb190 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x10>
   2cb73:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2cb76:	0f 29 05 23 e6 09 00 	movaps XMMWORD PTR [rip+0x9e623],xmm0        # cb1a0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x20>
   2cb7d:	66 0f ef c0          	pxor   xmm0,xmm0
   2cb81:	0f 12 c1             	movhlps xmm0,xmm1
   2cb84:	0f 10 4f 20          	movups xmm1,XMMWORD PTR [rdi+0x20]
   2cb88:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cb8b:	0f 29 05 1e e6 09 00 	movaps XMMWORD PTR [rip+0x9e61e],xmm0        # cb1b0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x30>
   2cb92:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2cb95:	0f 29 05 24 e6 09 00 	movaps XMMWORD PTR [rip+0x9e624],xmm0        # cb1c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x40>
   2cb9c:	66 0f ef c0          	pxor   xmm0,xmm0
   2cba0:	0f 12 c1             	movhlps xmm0,xmm1
   2cba3:	0f 10 4f 30          	movups xmm1,XMMWORD PTR [rdi+0x30]
   2cba7:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cbaa:	0f 29 05 1f e6 09 00 	movaps XMMWORD PTR [rip+0x9e61f],xmm0        # cb1d0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x50>
   2cbb1:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2cbb4:	0f 29 05 25 e6 09 00 	movaps XMMWORD PTR [rip+0x9e625],xmm0        # cb1e0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x60>
   2cbbb:	66 0f ef c0          	pxor   xmm0,xmm0
   2cbbf:	0f 12 c1             	movhlps xmm0,xmm1
   2cbc2:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cbc5:	0f 29 05 24 e6 09 00 	movaps XMMWORD PTR [rip+0x9e624],xmm0        # cb1f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x70>
   2cbcc:	0f 10 4f 40          	movups xmm1,XMMWORD PTR [rdi+0x40]
   2cbd0:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2cbd3:	0f 29 05 26 e6 09 00 	movaps XMMWORD PTR [rip+0x9e626],xmm0        # cb200 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x80>
   2cbda:	66 0f ef c0          	pxor   xmm0,xmm0
   2cbde:	0f 12 c1             	movhlps xmm0,xmm1
   2cbe1:	0f 10 4f 50          	movups xmm1,XMMWORD PTR [rdi+0x50]
   2cbe5:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cbe8:	0f 29 05 21 e6 09 00 	movaps XMMWORD PTR [rip+0x9e621],xmm0        # cb210 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x90>
   2cbef:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2cbf2:	0f 29 05 27 e6 09 00 	movaps XMMWORD PTR [rip+0x9e627],xmm0        # cb220 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0xa0>
   2cbf9:	66 0f ef c0          	pxor   xmm0,xmm0
   2cbfd:	0f 12 c1             	movhlps xmm0,xmm1
   2cc00:	0f 10 4f 60          	movups xmm1,XMMWORD PTR [rdi+0x60]
   2cc04:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cc07:	0f 29 05 22 e6 09 00 	movaps XMMWORD PTR [rip+0x9e622],xmm0        # cb230 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0xb0>
   2cc0e:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2cc11:	0f 29 05 28 e6 09 00 	movaps XMMWORD PTR [rip+0x9e628],xmm0        # cb240 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0xc0>
   2cc18:	66 0f ef c0          	pxor   xmm0,xmm0
   2cc1c:	0f 12 c1             	movhlps xmm0,xmm1
   2cc1f:	0f 10 0e             	movups xmm1,XMMWORD PTR [rsi]
   2cc22:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cc25:	0f 29 05 24 e6 09 00 	movaps XMMWORD PTR [rip+0x9e624],xmm0        # cb250 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0xd0>
   2cc2c:	f3 0f 7e 47 70       	movq   xmm0,QWORD PTR [rdi+0x70]
   2cc31:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cc34:	0f 29 05 25 e6 09 00 	movaps XMMWORD PTR [rip+0x9e625],xmm0        # cb260 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0xe0>
   2cc3b:	66 0f ef c0          	pxor   xmm0,xmm0
   2cc3f:	f3 0f 5a 47 78       	cvtss2sd xmm0,DWORD PTR [rdi+0x78]
   2cc44:	f2 0f 11 05 24 e6 09 	movsd  QWORD PTR [rip+0x9e624],xmm0        # cb270 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0xf0>
   2cc4b:	00 
   2cc4c:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2cc4f:	48 89 ef             	mov    rdi,rbp
   2cc52:	0f 29 05 27 e4 09 00 	movaps XMMWORD PTR [rip+0x9e427],xmm0        # cb080 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd>
   2cc59:	66 0f ef c0          	pxor   xmm0,xmm0
   2cc5d:	0f 12 c1             	movhlps xmm0,xmm1
   2cc60:	0f 10 4e 10          	movups xmm1,XMMWORD PTR [rsi+0x10]
   2cc64:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cc67:	0f 29 05 22 e4 09 00 	movaps XMMWORD PTR [rip+0x9e422],xmm0        # cb090 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x10>
   2cc6e:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2cc71:	0f 29 05 28 e4 09 00 	movaps XMMWORD PTR [rip+0x9e428],xmm0        # cb0a0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x20>
   2cc78:	66 0f ef c0          	pxor   xmm0,xmm0
   2cc7c:	0f 12 c1             	movhlps xmm0,xmm1
   2cc7f:	0f 10 4e 20          	movups xmm1,XMMWORD PTR [rsi+0x20]
   2cc83:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cc86:	0f 29 05 23 e4 09 00 	movaps XMMWORD PTR [rip+0x9e423],xmm0        # cb0b0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x30>
   2cc8d:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2cc90:	0f 29 05 29 e4 09 00 	movaps XMMWORD PTR [rip+0x9e429],xmm0        # cb0c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x40>
   2cc97:	66 0f ef c0          	pxor   xmm0,xmm0
   2cc9b:	0f 12 c1             	movhlps xmm0,xmm1
   2cc9e:	0f 10 4e 30          	movups xmm1,XMMWORD PTR [rsi+0x30]
   2cca2:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cca5:	0f 29 05 24 e4 09 00 	movaps XMMWORD PTR [rip+0x9e424],xmm0        # cb0d0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x50>
   2ccac:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2ccaf:	0f 29 05 2a e4 09 00 	movaps XMMWORD PTR [rip+0x9e42a],xmm0        # cb0e0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x60>
   2ccb6:	66 0f ef c0          	pxor   xmm0,xmm0
   2ccba:	0f 12 c1             	movhlps xmm0,xmm1
   2ccbd:	0f 10 4e 40          	movups xmm1,XMMWORD PTR [rsi+0x40]
   2ccc1:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2ccc4:	0f 29 05 25 e4 09 00 	movaps XMMWORD PTR [rip+0x9e425],xmm0        # cb0f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x70>
   2cccb:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2ccce:	0f 29 05 2b e4 09 00 	movaps XMMWORD PTR [rip+0x9e42b],xmm0        # cb100 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x80>
   2ccd5:	66 0f ef c0          	pxor   xmm0,xmm0
   2ccd9:	0f 12 c1             	movhlps xmm0,xmm1
   2ccdc:	0f 10 4e 50          	movups xmm1,XMMWORD PTR [rsi+0x50]
   2cce0:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cce3:	0f 29 05 26 e4 09 00 	movaps XMMWORD PTR [rip+0x9e426],xmm0        # cb110 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x90>
   2ccea:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2cced:	0f 29 05 2c e4 09 00 	movaps XMMWORD PTR [rip+0x9e42c],xmm0        # cb120 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0xa0>
   2ccf4:	66 0f ef c0          	pxor   xmm0,xmm0
   2ccf8:	0f 12 c1             	movhlps xmm0,xmm1
   2ccfb:	0f 10 4e 60          	movups xmm1,XMMWORD PTR [rsi+0x60]
   2ccff:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cd02:	0f 29 05 27 e4 09 00 	movaps XMMWORD PTR [rip+0x9e427],xmm0        # cb130 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0xb0>
   2cd09:	0f 5a c1             	cvtps2pd xmm0,xmm1
   2cd0c:	0f 29 05 2d e4 09 00 	movaps XMMWORD PTR [rip+0x9e42d],xmm0        # cb140 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0xc0>
   2cd13:	66 0f ef c0          	pxor   xmm0,xmm0
   2cd17:	0f 12 c1             	movhlps xmm0,xmm1
   2cd1a:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cd1d:	0f 29 05 2c e4 09 00 	movaps XMMWORD PTR [rip+0x9e42c],xmm0        # cb150 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0xd0>
   2cd24:	f3 0f 7e 46 70       	movq   xmm0,QWORD PTR [rsi+0x70]
   2cd29:	0f 5a c0             	cvtps2pd xmm0,xmm0
   2cd2c:	0f 29 05 2d e4 09 00 	movaps XMMWORD PTR [rip+0x9e42d],xmm0        # cb160 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0xe0>
   2cd33:	66 0f ef c0          	pxor   xmm0,xmm0
   2cd37:	f3 0f 5a 46 78       	cvtss2sd xmm0,DWORD PTR [rsi+0x78]
   2cd3c:	f2 0f 11 05 2c e4 09 	movsd  QWORD PTR [rip+0x9e42c],xmm0        # cb170 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0xf0>
   2cd43:	00 
   2cd44:	e8 37 e5 fe ff       	call   1b280 <pthread_spin_unlock@plt>
   2cd49:	41 80 bd 7f 0b 00 00 	cmp    BYTE PTR [r13+0xb7f],0x0
   2cd50:	00 
   2cd51:	0f 84 a7 06 00 00    	je     2d3fe <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1bee>
   2cd57:	f2 0f 10 35 59 e6 09 	movsd  xmm6,QWORD PTR [rip+0x9e659]        # cb3b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x38>
   2cd5e:	00 
   2cd5f:	f2 0f 10 05 51 e7 09 	movsd  xmm0,QWORD PTR [rip+0x9e751]        # cb4b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x38>
   2cd66:	00 
   2cd67:	f2 0f 5c 35 49 e9 09 	subsd  xmm6,QWORD PTR [rip+0x9e949]        # cb6b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x38>
   2cd6e:	00 
   2cd6f:	f2 0f 5c 05 41 ea 09 	subsd  xmm0,QWORD PTR [rip+0x9ea41]        # cb7b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x38>
   2cd76:	00 
   2cd77:	f2 0f 59 35 39 e3 09 	mulsd  xmm6,QWORD PTR [rip+0x9e339]        # cb0b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x38>
   2cd7e:	00 
   2cd7f:	f2 0f 10 25 61 e6 09 	movsd  xmm4,QWORD PTR [rip+0x9e661]        # cb3e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x68>
   2cd86:	00 
   2cd87:	f2 0f 59 05 29 e4 09 	mulsd  xmm0,QWORD PTR [rip+0x9e429]        # cb1b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x38>
   2cd8e:	00 
   2cd8f:	f2 0f 5c 25 51 e9 09 	subsd  xmm4,QWORD PTR [rip+0x9e951]        # cb6e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x68>
   2cd96:	00 
   2cd97:	f2 0f 10 0d 49 e7 09 	movsd  xmm1,QWORD PTR [rip+0x9e749]        # cb4e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x68>
   2cd9e:	00 
   2cd9f:	f2 0f 59 25 41 e3 09 	mulsd  xmm4,QWORD PTR [rip+0x9e341]        # cb0e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x68>
   2cda6:	00 
   2cda7:	f2 0f 5c 0d 39 ea 09 	subsd  xmm1,QWORD PTR [rip+0x9ea39]        # cb7e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x68>
   2cdae:	00 
   2cdaf:	f2 0f 59 0d 31 e4 09 	mulsd  xmm1,QWORD PTR [rip+0x9e431]        # cb1e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x68>
   2cdb6:	00 
   2cdb7:	f2 0f 10 2d 01 e6 09 	movsd  xmm5,QWORD PTR [rip+0x9e601]        # cb3c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x40>
   2cdbe:	00 
   2cdbf:	f2 0f 5c 2d f9 e8 09 	subsd  xmm5,QWORD PTR [rip+0x9e8f9]        # cb6c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x40>
   2cdc6:	00 
   2cdc7:	f2 0f 59 2d f1 e2 09 	mulsd  xmm5,QWORD PTR [rip+0x9e2f1]        # cb0c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x40>
   2cdce:	00 
   2cdcf:	f2 0f 10 1d 19 e6 09 	movsd  xmm3,QWORD PTR [rip+0x9e619]        # cb3f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x70>
   2cdd6:	00 
   2cdd7:	f2 0f 58 f0          	addsd  xmm6,xmm0
   2cddb:	f2 0f 10 05 dd e6 09 	movsd  xmm0,QWORD PTR [rip+0x9e6dd]        # cb4c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x40>
   2cde2:	00 
   2cde3:	f2 0f 5c 05 d5 e9 09 	subsd  xmm0,QWORD PTR [rip+0x9e9d5]        # cb7c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x40>
   2cdea:	00 
   2cdeb:	f2 0f 59 05 cd e3 09 	mulsd  xmm0,QWORD PTR [rip+0x9e3cd]        # cb1c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x40>
   2cdf2:	00 
   2cdf3:	f2 0f 5c 1d f5 e8 09 	subsd  xmm3,QWORD PTR [rip+0x9e8f5]        # cb6f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x70>
   2cdfa:	00 
   2cdfb:	f2 0f 58 e1          	addsd  xmm4,xmm1
   2cdff:	f2 0f 59 1d e9 e2 09 	mulsd  xmm3,QWORD PTR [rip+0x9e2e9]        # cb0f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x70>
   2ce06:	00 
   2ce07:	f2 0f 10 0d e1 e6 09 	movsd  xmm1,QWORD PTR [rip+0x9e6e1]        # cb4f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x70>
   2ce0e:	00 
   2ce0f:	f2 0f 5c 0d d9 e9 09 	subsd  xmm1,QWORD PTR [rip+0x9e9d9]        # cb7f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x70>
   2ce16:	00 
   2ce17:	f2 0f 59 0d d1 e3 09 	mulsd  xmm1,QWORD PTR [rip+0x9e3d1]        # cb1f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x70>
   2ce1e:	00 
   2ce1f:	f2 0f 58 35 91 e4 09 	addsd  xmm6,QWORD PTR [rip+0x9e491]        # cb2b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x38>
   2ce26:	00 
   2ce27:	f2 0f 58 25 b9 e4 09 	addsd  xmm4,QWORD PTR [rip+0x9e4b9]        # cb2e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x68>
   2ce2e:	00 
   2ce2f:	f2 0f 58 e8          	addsd  xmm5,xmm0
   2ce33:	66 0f ef c0          	pxor   xmm0,xmm0
   2ce37:	f2 0f 58 2d 81 e4 09 	addsd  xmm5,QWORD PTR [rip+0x9e481]        # cb2c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x40>
   2ce3e:	00 
   2ce3f:	0f 11 05 72 e3 09 00 	movups XMMWORD PTR [rip+0x9e372],xmm0        # cb1b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x38>
   2ce46:	f2 0f 58 d9          	addsd  xmm3,xmm1
   2ce4a:	0f 11 05 67 e2 09 00 	movups XMMWORD PTR [rip+0x9e267],xmm0        # cb0b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x38>
   2ce51:	f2 0f 58 1d 97 e4 09 	addsd  xmm3,QWORD PTR [rip+0x9e497]        # cb2f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x70>
   2ce58:	00 
   2ce59:	0f 11 05 58 e6 09 00 	movups XMMWORD PTR [rip+0x9e658],xmm0        # cb4b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x38>
   2ce60:	0f 11 05 51 e5 09 00 	movups XMMWORD PTR [rip+0x9e551],xmm0        # cb3b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x38>
   2ce67:	0f 11 05 7a e3 09 00 	movups XMMWORD PTR [rip+0x9e37a],xmm0        # cb1e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x68>
   2ce6e:	f2 0f 10 15 0a e6 09 	movsd  xmm2,QWORD PTR [rip+0x9e60a]        # cb480 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd>
   2ce75:	00 
   2ce76:	f2 0f 10 0d 02 e5 09 	movsd  xmm1,QWORD PTR [rip+0x9e502]        # cb380 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd>
   2ce7d:	00 
   2ce7e:	f2 0f 5c 15 fa e8 09 	subsd  xmm2,QWORD PTR [rip+0x9e8fa]        # cb780 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin>
   2ce85:	00 
   2ce86:	f2 0f 5c 0d f2 e7 09 	subsd  xmm1,QWORD PTR [rip+0x9e7f2]        # cb680 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin>
   2ce8d:	00 
   2ce8e:	0f 11 05 53 e2 09 00 	movups XMMWORD PTR [rip+0x9e253],xmm0        # cb0e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x68>
   2ce95:	f2 0f 59 0d e3 e1 09 	mulsd  xmm1,QWORD PTR [rip+0x9e1e3]        # cb080 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd>
   2ce9c:	00 
   2ce9d:	f2 0f 10 3d e3 e4 09 	movsd  xmm7,QWORD PTR [rip+0x9e4e3]        # cb388 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x8>
   2cea4:	00 
   2cea5:	0f 11 05 3c e6 09 00 	movups XMMWORD PTR [rip+0x9e63c],xmm0        # cb4e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x68>
   2ceac:	f2 0f 59 15 cc e2 09 	mulsd  xmm2,QWORD PTR [rip+0x9e2cc]        # cb180 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd>
   2ceb3:	00 
   2ceb4:	f2 0f 5c 3d cc e7 09 	subsd  xmm7,QWORD PTR [rip+0x9e7cc]        # cb688 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_kin+0x8>
   2cebb:	00 
   2cebc:	0f 11 05 25 e5 09 00 	movups XMMWORD PTR [rip+0x9e525],xmm0        # cb3e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x68>
   2cec3:	f2 0f 59 3d bd e1 09 	mulsd  xmm7,QWORD PTR [rip+0x9e1bd]        # cb088 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd+0x8>
   2ceca:	00 
   2cecb:	0f 29 05 ae e4 09 00 	movaps XMMWORD PTR [rip+0x9e4ae],xmm0        # cb380 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd>
   2ced2:	0f 29 05 a7 e1 09 00 	movaps XMMWORD PTR [rip+0x9e1a7],xmm0        # cb080 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd>
   2ced9:	f2 0f 58 d1          	addsd  xmm2,xmm1
   2cedd:	f2 0f 10 0d a3 e5 09 	movsd  xmm1,QWORD PTR [rip+0x9e5a3]        # cb488 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x8>
   2cee4:	00 
   2cee5:	f2 0f 5c 0d 9b e8 09 	subsd  xmm1,QWORD PTR [rip+0x9e89b]        # cb788 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_kin+0x8>
   2ceec:	00 
   2ceed:	0f 29 05 8c e5 09 00 	movaps XMMWORD PTR [rip+0x9e58c],xmm0        # cb480 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd>
   2cef4:	f2 0f 59 0d 8c e2 09 	mulsd  xmm1,QWORD PTR [rip+0x9e28c]        # cb188 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd+0x8>
   2cefb:	00 
   2cefc:	f2 0f 58 15 7c e3 09 	addsd  xmm2,QWORD PTR [rip+0x9e37c]        # cb280 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd>
   2cf03:	00 
   2cf04:	0f 29 05 75 e2 09 00 	movaps XMMWORD PTR [rip+0x9e275],xmm0        # cb180 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd>
   2cf0b:	f2 0f 58 cf          	addsd  xmm1,xmm7
   2cf0f:	f2 0f 10 3d a1 e0 07 	movsd  xmm7,QWORD PTR [rip+0x7e0a1]        # aafb8 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0x68>
   2cf16:	00 
   2cf17:	f2 0f 58 0d 69 e3 09 	addsd  xmm1,QWORD PTR [rip+0x9e369]        # cb288 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x8>
   2cf1e:	00 
   2cf1f:	66 0f 2f fe          	comisd xmm7,xmm6
   2cf23:	0f 87 27 06 00 00    	ja     2d550 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d40>
   2cf29:	f2 0f 10 05 8f e0 07 	movsd  xmm0,QWORD PTR [rip+0x7e08f]        # aafc0 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0x70>
   2cf30:	00 
   2cf31:	f2 0f 5d c6          	minsd  xmm0,xmm6
   2cf35:	66 0f 28 f0          	movapd xmm6,xmm0
   2cf39:	f2 0f 10 05 87 e0 07 	movsd  xmm0,QWORD PTR [rip+0x7e087]        # aafc8 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0x78>
   2cf40:	00 
   2cf41:	f2 0f 11 35 6f e3 09 	movsd  QWORD PTR [rip+0x9e36f],xmm6        # cb2b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x38>
   2cf48:	00 
   2cf49:	66 0f 2f c5          	comisd xmm0,xmm5
   2cf4d:	0f 87 f4 05 00 00    	ja     2d547 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d37>
   2cf53:	f2 0f 10 35 75 e0 07 	movsd  xmm6,QWORD PTR [rip+0x7e075]        # aafd0 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0x80>
   2cf5a:	00 
   2cf5b:	f2 0f 5d f5          	minsd  xmm6,xmm5
   2cf5f:	66 0f 28 ee          	movapd xmm5,xmm6
   2cf63:	66 0f 2f fc          	comisd xmm7,xmm4
   2cf67:	f2 0f 11 2d 51 e3 09 	movsd  QWORD PTR [rip+0x9e351],xmm5        # cb2c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x40>
   2cf6e:	00 
   2cf6f:	0f 87 c9 05 00 00    	ja     2d53e <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d2e>
   2cf75:	f2 0f 10 2d 43 e0 07 	movsd  xmm5,QWORD PTR [rip+0x7e043]        # aafc0 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0x70>
   2cf7c:	00 
   2cf7d:	f2 0f 5d ec          	minsd  xmm5,xmm4
   2cf81:	66 0f 28 e5          	movapd xmm4,xmm5
   2cf85:	66 0f 2f c3          	comisd xmm0,xmm3
   2cf89:	f2 0f 11 25 57 e3 09 	movsd  QWORD PTR [rip+0x9e357],xmm4        # cb2e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x68>
   2cf90:	00 
   2cf91:	0f 87 9e 05 00 00    	ja     2d535 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d25>
   2cf97:	f2 0f 10 05 31 e0 07 	movsd  xmm0,QWORD PTR [rip+0x7e031]        # aafd0 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0x80>
   2cf9e:	00 
   2cf9f:	f2 0f 5d c3          	minsd  xmm0,xmm3
   2cfa3:	66 0f 28 d8          	movapd xmm3,xmm0
   2cfa7:	f2 0f 10 05 29 e0 07 	movsd  xmm0,QWORD PTR [rip+0x7e029]        # aafd8 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0x88>
   2cfae:	00 
   2cfaf:	f2 0f 11 1d 39 e3 09 	movsd  QWORD PTR [rip+0x9e339],xmm3        # cb2f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x70>
   2cfb6:	00 
   2cfb7:	66 0f 2f c2          	comisd xmm0,xmm2
   2cfbb:	0f 87 6b 05 00 00    	ja     2d52c <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d1c>
   2cfc1:	f2 0f 10 05 17 e0 07 	movsd  xmm0,QWORD PTR [rip+0x7e017]        # aafe0 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0x90>
   2cfc8:	00 
   2cfc9:	f2 0f 5d c2          	minsd  xmm0,xmm2
   2cfcd:	66 0f 28 d0          	movapd xmm2,xmm0
   2cfd1:	f2 0f 10 05 0f e0 07 	movsd  xmm0,QWORD PTR [rip+0x7e00f]        # aafe8 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0x98>
   2cfd8:	00 
   2cfd9:	f2 0f 11 15 9f e2 09 	movsd  QWORD PTR [rip+0x9e29f],xmm2        # cb280 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd>
   2cfe0:	00 
   2cfe1:	66 0f 2f c1          	comisd xmm0,xmm1
   2cfe5:	0f 87 38 05 00 00    	ja     2d523 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d13>
   2cfeb:	f2 0f 10 05 fd df 07 	movsd  xmm0,QWORD PTR [rip+0x7dffd]        # aaff0 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0xa0>
   2cff2:	00 
   2cff3:	f2 0f 5d c1          	minsd  xmm0,xmm1
   2cff7:	66 0f 28 c8          	movapd xmm1,xmm0
   2cffb:	bf 30 00 00 00       	mov    edi,0x30
   2d000:	f2 0f 11 0d 80 e2 09 	movsd  QWORD PTR [rip+0x9e280],xmm1        # cb288 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x8>
   2d007:	00 
   2d008:	48 c7 44 24 60 00 00 	mov    QWORD PTR [rsp+0x60],0x0
   2d00f:	00 00 
   2d011:	48 c7 44 24 68 00 00 	mov    QWORD PTR [rsp+0x68],0x0
   2d018:	00 00 
   2d01a:	e8 41 ec fe ff       	call   1bc60 <malloc@plt>
   2d01f:	48 85 c0             	test   rax,rax
   2d022:	0f 84 ae 2e ff ff    	je     1fed6 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x25a>
   2d028:	bf 30 00 00 00       	mov    edi,0x30
   2d02d:	48 89 44 24 60       	mov    QWORD PTR [rsp+0x60],rax
   2d032:	48 c7 44 24 68 06 00 	mov    QWORD PTR [rsp+0x68],0x6
   2d039:	00 00 
   2d03b:	48 c7 44 24 70 00 00 	mov    QWORD PTR [rsp+0x70],0x0
   2d042:	00 00 
   2d044:	48 c7 44 24 78 00 00 	mov    QWORD PTR [rsp+0x78],0x0
   2d04b:	00 00 
   2d04d:	e8 0e ec fe ff       	call   1bc60 <malloc@plt>
   2d052:	48 85 c0             	test   rax,rax
   2d055:	0f 84 a2 07 00 00    	je     2d7fd <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1fed>
   2d05b:	4c 8d a4 24 80 00 00 	lea    r12,[rsp+0x80]
   2d062:	00 
   2d063:	48 8b 74 24 30       	mov    rsi,QWORD PTR [rsp+0x30]
   2d068:	48 89 44 24 70       	mov    QWORD PTR [rsp+0x70],rax
   2d06d:	48 c7 44 24 78 06 00 	mov    QWORD PTR [rsp+0x78],0x6
   2d074:	00 00 
   2d076:	4c 89 e7             	mov    rdi,r12
   2d079:	c7 84 24 b0 00 00 00 	mov    DWORD PTR [rsp+0xb0],0x6
   2d080:	06 00 00 00 
   2d084:	e8 17 2e 01 00       	call   3fea0 <_ZN5Eigen6MatrixIdLin1ELi1ELi0ELin1ELi1EEC1IiEERKT_>
   2d089:	48 8b 74 24 30       	mov    rsi,QWORD PTR [rsp+0x30]
   2d08e:	48 8b 7c 24 40       	mov    rdi,QWORD PTR [rsp+0x40]
   2d093:	c7 84 24 b0 00 00 00 	mov    DWORD PTR [rsp+0xb0],0x6
   2d09a:	06 00 00 00 
   2d09e:	e8 fd 2d 01 00       	call   3fea0 <_ZN5Eigen6MatrixIdLin1ELi1ELi0ELin1ELi1EEC1IiEERKT_>
   2d0a3:	bf 30 00 00 00       	mov    edi,0x30
   2d0a8:	48 c7 84 24 a0 00 00 	mov    QWORD PTR [rsp+0xa0],0x0
   2d0af:	00 00 00 00 00 
   2d0b4:	48 c7 84 24 a8 00 00 	mov    QWORD PTR [rsp+0xa8],0x0
   2d0bb:	00 00 00 00 00 
   2d0c0:	e8 9b eb fe ff       	call   1bc60 <malloc@plt>
   2d0c5:	48 85 c0             	test   rax,rax
   2d0c8:	0f 84 3f 2e ff ff    	je     1ff0d <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x291>
   2d0ce:	48 8b 7c 24 30       	mov    rdi,QWORD PTR [rsp+0x30]
   2d0d3:	48 8d 74 24 5c       	lea    rsi,[rsp+0x5c]
   2d0d8:	48 89 84 24 a0 00 00 	mov    QWORD PTR [rsp+0xa0],rax
   2d0df:	00 
   2d0e0:	48 c7 84 24 a8 00 00 	mov    QWORD PTR [rsp+0xa8],0x6
   2d0e7:	00 06 00 00 00 
   2d0ec:	c7 44 24 5c 06 00 00 	mov    DWORD PTR [rsp+0x5c],0x6
   2d0f3:	00 
   2d0f4:	e8 a7 2d 01 00       	call   3fea0 <_ZN5Eigen6MatrixIdLin1ELi1ELi0ELin1ELi1EEC1IiEERKT_>
   2d0f9:	48 8b 44 24 60       	mov    rax,QWORD PTR [rsp+0x60]
   2d0fe:	f2 0f 10 05 b2 e3 09 	movsd  xmm0,QWORD PTR [rip+0x9e3b2]        # cb4b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x38>
   2d105:	00 
   2d106:	48 8d 74 24 70       	lea    rsi,[rsp+0x70]
   2d10b:	4c 89 e2             	mov    rdx,r12
   2d10e:	48 8d 7c 24 60       	lea    rdi,[rsp+0x60]
   2d113:	f2 0f 11 00          	movsd  QWORD PTR [rax],xmm0
   2d117:	f2 0f 10 05 a1 e3 09 	movsd  xmm0,QWORD PTR [rip+0x9e3a1]        # cb4c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x40>
   2d11e:	00 
   2d11f:	f2 0f 11 40 08       	movsd  QWORD PTR [rax+0x8],xmm0
   2d124:	f2 0f 10 05 bc e3 09 	movsd  xmm0,QWORD PTR [rip+0x9e3bc]        # cb4e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x68>
   2d12b:	00 
   2d12c:	f2 0f 11 40 10       	movsd  QWORD PTR [rax+0x10],xmm0
   2d131:	f2 0f 10 05 b7 e3 09 	movsd  xmm0,QWORD PTR [rip+0x9e3b7]        # cb4f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x70>
   2d138:	00 
   2d139:	f2 0f 11 40 18       	movsd  QWORD PTR [rax+0x18],xmm0
   2d13e:	f2 0f 10 05 3a e3 09 	movsd  xmm0,QWORD PTR [rip+0x9e33a]        # cb480 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd>
   2d145:	00 
   2d146:	f2 0f 11 40 20       	movsd  QWORD PTR [rax+0x20],xmm0
   2d14b:	f2 0f 10 05 35 e3 09 	movsd  xmm0,QWORD PTR [rip+0x9e335]        # cb488 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x8>
   2d152:	00 
   2d153:	f2 0f 11 40 28       	movsd  QWORD PTR [rax+0x28],xmm0
   2d158:	48 8b 44 24 70       	mov    rax,QWORD PTR [rsp+0x70]
   2d15d:	f2 0f 10 05 53 e2 09 	movsd  xmm0,QWORD PTR [rip+0x9e253]        # cb3b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x38>
   2d164:	00 
   2d165:	f2 0f 11 00          	movsd  QWORD PTR [rax],xmm0
   2d169:	f2 0f 10 05 4f e2 09 	movsd  xmm0,QWORD PTR [rip+0x9e24f]        # cb3c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x40>
   2d170:	00 
   2d171:	f2 0f 11 40 08       	movsd  QWORD PTR [rax+0x8],xmm0
   2d176:	f2 0f 10 05 6a e2 09 	movsd  xmm0,QWORD PTR [rip+0x9e26a]        # cb3e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x68>
   2d17d:	00 
   2d17e:	f2 0f 11 40 10       	movsd  QWORD PTR [rax+0x10],xmm0
   2d183:	f2 0f 10 05 65 e2 09 	movsd  xmm0,QWORD PTR [rip+0x9e265]        # cb3f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x70>
   2d18a:	00 
   2d18b:	f2 0f 11 40 18       	movsd  QWORD PTR [rax+0x18],xmm0
   2d190:	f2 0f 10 05 e8 e1 09 	movsd  xmm0,QWORD PTR [rip+0x9e1e8]        # cb380 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd>
   2d197:	00 
   2d198:	f2 0f 11 40 20       	movsd  QWORD PTR [rax+0x20],xmm0
   2d19d:	f2 0f 10 05 e3 e1 09 	movsd  xmm0,QWORD PTR [rip+0x9e1e3]        # cb388 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x8>
   2d1a4:	00 
   2d1a5:	f2 0f 11 40 28       	movsd  QWORD PTR [rax+0x28],xmm0
   2d1aa:	48 8b 84 24 80 00 00 	mov    rax,QWORD PTR [rsp+0x80]
   2d1b1:	00 
   2d1b2:	f2 0f 10 05 fe e0 09 	movsd  xmm0,QWORD PTR [rip+0x9e0fe]        # cb2b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x38>
   2d1b9:	00 
   2d1ba:	f2 0f 11 00          	movsd  QWORD PTR [rax],xmm0
   2d1be:	f2 0f 10 05 fa e0 09 	movsd  xmm0,QWORD PTR [rip+0x9e0fa]        # cb2c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x40>
   2d1c5:	00 
   2d1c6:	f2 0f 11 40 08       	movsd  QWORD PTR [rax+0x8],xmm0
   2d1cb:	f2 0f 10 05 15 e1 09 	movsd  xmm0,QWORD PTR [rip+0x9e115]        # cb2e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x68>
   2d1d2:	00 
   2d1d3:	f2 0f 11 40 10       	movsd  QWORD PTR [rax+0x10],xmm0
   2d1d8:	4c 8b 4c 24 30       	mov    r9,QWORD PTR [rsp+0x30]
   2d1dd:	4c 8b 44 24 38       	mov    r8,QWORD PTR [rsp+0x38]
   2d1e2:	f2 0f 10 05 06 e1 09 	movsd  xmm0,QWORD PTR [rip+0x9e106]        # cb2f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x70>
   2d1e9:	00 
   2d1ea:	48 8b 4c 24 40       	mov    rcx,QWORD PTR [rsp+0x40]
   2d1ef:	f2 0f 11 40 18       	movsd  QWORD PTR [rax+0x18],xmm0
   2d1f4:	f2 0f 10 05 84 e0 09 	movsd  xmm0,QWORD PTR [rip+0x9e084]        # cb280 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd>
   2d1fb:	00 
   2d1fc:	f2 0f 11 40 20       	movsd  QWORD PTR [rax+0x20],xmm0
   2d201:	f2 0f 10 05 7f e0 09 	movsd  xmm0,QWORD PTR [rip+0x9e07f]        # cb288 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x8>
   2d208:	00 
   2d209:	f2 0f 11 40 28       	movsd  QWORD PTR [rax+0x28],xmm0
   2d20e:	e8 7d 47 05 00       	call   81990 <_Z12invkin_solveRKN5Eigen6MatrixIdLin1ELi1ELi0ELin1ELi1EEES3_S3_RS1_S4_S4_>
   2d213:	48 8b 84 24 90 00 00 	mov    rax,QWORD PTR [rsp+0x90]
   2d21a:	00 
   2d21b:	48 8b bc 24 b0 00 00 	mov    rdi,QWORD PTR [rsp+0xb0]
   2d222:	00 
   2d223:	f2 0f 10 00          	movsd  xmm0,QWORD PTR [rax]
   2d227:	f2 0f 11 05 89 e2 09 	movsd  QWORD PTR [rip+0x9e289],xmm0        # cb4b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x38>
   2d22e:	00 
   2d22f:	f2 0f 10 40 08       	movsd  xmm0,QWORD PTR [rax+0x8]
   2d234:	f2 0f 11 05 84 e2 09 	movsd  QWORD PTR [rip+0x9e284],xmm0        # cb4c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x40>
   2d23b:	00 
   2d23c:	f2 0f 10 40 10       	movsd  xmm0,QWORD PTR [rax+0x10]
   2d241:	f2 0f 11 05 9f e2 09 	movsd  QWORD PTR [rip+0x9e29f],xmm0        # cb4e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x68>
   2d248:	00 
   2d249:	f2 0f 10 40 18       	movsd  xmm0,QWORD PTR [rax+0x18]
   2d24e:	f2 0f 11 05 9a e2 09 	movsd  QWORD PTR [rip+0x9e29a],xmm0        # cb4f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x70>
   2d255:	00 
   2d256:	f2 0f 10 40 20       	movsd  xmm0,QWORD PTR [rax+0x20]
   2d25b:	f2 0f 11 05 1d e2 09 	movsd  QWORD PTR [rip+0x9e21d],xmm0        # cb480 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd>
   2d262:	00 
   2d263:	f2 0f 10 40 28       	movsd  xmm0,QWORD PTR [rax+0x28]
   2d268:	48 8b 84 24 a0 00 00 	mov    rax,QWORD PTR [rsp+0xa0]
   2d26f:	00 
   2d270:	f2 0f 11 05 10 e2 09 	movsd  QWORD PTR [rip+0x9e210],xmm0        # cb488 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd+0x8>
   2d277:	00 
   2d278:	f2 0f 10 00          	movsd  xmm0,QWORD PTR [rax]
   2d27c:	f2 0f 11 05 34 e1 09 	movsd  QWORD PTR [rip+0x9e134],xmm0        # cb3b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x38>
   2d283:	00 
   2d284:	f2 0f 10 40 08       	movsd  xmm0,QWORD PTR [rax+0x8]
   2d289:	f2 0f 11 05 2f e1 09 	movsd  QWORD PTR [rip+0x9e12f],xmm0        # cb3c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x40>
   2d290:	00 
   2d291:	f2 0f 10 40 10       	movsd  xmm0,QWORD PTR [rax+0x10]
   2d296:	f2 0f 11 05 4a e1 09 	movsd  QWORD PTR [rip+0x9e14a],xmm0        # cb3e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x68>
   2d29d:	00 
   2d29e:	f2 0f 10 40 18       	movsd  xmm0,QWORD PTR [rax+0x18]
   2d2a3:	f2 0f 11 05 45 e1 09 	movsd  QWORD PTR [rip+0x9e145],xmm0        # cb3f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x70>
   2d2aa:	00 
   2d2ab:	f2 0f 10 40 20       	movsd  xmm0,QWORD PTR [rax+0x20]
   2d2b0:	f2 0f 11 05 c8 e0 09 	movsd  QWORD PTR [rip+0x9e0c8],xmm0        # cb380 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd>
   2d2b7:	00 
   2d2b8:	f2 0f 10 40 28       	movsd  xmm0,QWORD PTR [rax+0x28]
   2d2bd:	f2 0f 11 05 c3 e0 09 	movsd  QWORD PTR [rip+0x9e0c3],xmm0        # cb388 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd+0x8>
   2d2c4:	00 
   2d2c5:	f2 0f 10 05 2b dd 07 	movsd  xmm0,QWORD PTR [rip+0x7dd2b]        # aaff8 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0xa8>
   2d2cc:	00 
   2d2cd:	f2 0f 10 0f          	movsd  xmm1,QWORD PTR [rdi]
   2d2d1:	66 0f 2f c1          	comisd xmm0,xmm1
   2d2d5:	0f 87 3f 02 00 00    	ja     2d51a <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d0a>
   2d2db:	f2 0f 10 15 1d dd 07 	movsd  xmm2,QWORD PTR [rip+0x7dd1d]        # ab000 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0xb0>
   2d2e2:	00 
   2d2e3:	f2 0f 5d d1          	minsd  xmm2,xmm1
   2d2e7:	66 0f 28 ca          	movapd xmm1,xmm2
   2d2eb:	f2 0f 11 0d c5 df 09 	movsd  QWORD PTR [rip+0x9dfc5],xmm1        # cb2b8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x38>
   2d2f2:	00 
   2d2f3:	f2 0f 10 4f 08       	movsd  xmm1,QWORD PTR [rdi+0x8]
   2d2f8:	66 0f 2f c1          	comisd xmm0,xmm1
   2d2fc:	0f 87 0f 02 00 00    	ja     2d511 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d01>
   2d302:	f2 0f 10 15 f6 dc 07 	movsd  xmm2,QWORD PTR [rip+0x7dcf6]        # ab000 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0xb0>
   2d309:	00 
   2d30a:	f2 0f 5d d1          	minsd  xmm2,xmm1
   2d30e:	66 0f 28 ca          	movapd xmm1,xmm2
   2d312:	f2 0f 11 0d a6 df 09 	movsd  QWORD PTR [rip+0x9dfa6],xmm1        # cb2c0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x40>
   2d319:	00 
   2d31a:	f2 0f 10 4f 10       	movsd  xmm1,QWORD PTR [rdi+0x10]
   2d31f:	66 0f 2f c1          	comisd xmm0,xmm1
   2d323:	0f 87 4b 02 00 00    	ja     2d574 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d64>
   2d329:	f2 0f 10 15 cf dc 07 	movsd  xmm2,QWORD PTR [rip+0x7dccf]        # ab000 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0xb0>
   2d330:	00 
   2d331:	f2 0f 5d d1          	minsd  xmm2,xmm1
   2d335:	66 0f 28 ca          	movapd xmm1,xmm2
   2d339:	f2 0f 11 0d a7 df 09 	movsd  QWORD PTR [rip+0x9dfa7],xmm1        # cb2e8 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x68>
   2d340:	00 
   2d341:	f2 0f 10 4f 18       	movsd  xmm1,QWORD PTR [rdi+0x18]
   2d346:	66 0f 2f c1          	comisd xmm0,xmm1
   2d34a:	0f 87 1b 02 00 00    	ja     2d56b <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d5b>
   2d350:	f2 0f 10 05 a8 dc 07 	movsd  xmm0,QWORD PTR [rip+0x7dca8]        # ab000 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0xb0>
   2d357:	00 
   2d358:	f2 0f 5d c1          	minsd  xmm0,xmm1
   2d35c:	66 0f 28 c8          	movapd xmm1,xmm0
   2d360:	f2 0f 11 0d 88 df 09 	movsd  QWORD PTR [rip+0x9df88],xmm1        # cb2f0 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x70>
   2d367:	00 
   2d368:	f2 0f 10 0d 98 dc 07 	movsd  xmm1,QWORD PTR [rip+0x7dc98]        # ab008 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0xb8>
   2d36f:	00 
   2d370:	f2 0f 10 47 20       	movsd  xmm0,QWORD PTR [rdi+0x20]
   2d375:	66 0f 2f c8          	comisd xmm1,xmm0
   2d379:	0f 87 e3 01 00 00    	ja     2d562 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d52>
   2d37f:	f2 0f 10 15 89 dc 07 	movsd  xmm2,QWORD PTR [rip+0x7dc89]        # ab010 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0xc0>
   2d386:	00 
   2d387:	f2 0f 5d d0          	minsd  xmm2,xmm0
   2d38b:	66 0f 28 c2          	movapd xmm0,xmm2
   2d38f:	f2 0f 11 05 e9 de 09 	movsd  QWORD PTR [rip+0x9dee9],xmm0        # cb280 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd>
   2d396:	00 
   2d397:	f2 0f 10 47 28       	movsd  xmm0,QWORD PTR [rdi+0x28]
   2d39c:	66 0f 2f c8          	comisd xmm1,xmm0
   2d3a0:	0f 87 b3 01 00 00    	ja     2d559 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1d49>
   2d3a6:	f2 0f 10 0d 62 dc 07 	movsd  xmm1,QWORD PTR [rip+0x7dc62]        # ab010 <_ZZNSt19_Sp_make_shared_tag5_S_tiEvE5__tag+0xc0>
   2d3ad:	00 
   2d3ae:	f2 0f 5d c8          	minsd  xmm1,xmm0
   2d3b2:	66 0f 28 c1          	movapd xmm0,xmm1
   2d3b6:	f2 0f 11 05 ca de 09 	movsd  QWORD PTR [rip+0x9deca],xmm0        # cb288 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd+0x8>
   2d3bd:	00 
   2d3be:	e8 bd e7 fe ff       	call   1bb80 <free@plt>
   2d3c3:	48 8b bc 24 a0 00 00 	mov    rdi,QWORD PTR [rsp+0xa0]
   2d3ca:	00 
   2d3cb:	e8 b0 e7 fe ff       	call   1bb80 <free@plt>
   2d3d0:	48 8b bc 24 90 00 00 	mov    rdi,QWORD PTR [rsp+0x90]
   2d3d7:	00 
   2d3d8:	e8 a3 e7 fe ff       	call   1bb80 <free@plt>
   2d3dd:	48 8b bc 24 80 00 00 	mov    rdi,QWORD PTR [rsp+0x80]
   2d3e4:	00 
   2d3e5:	e8 96 e7 fe ff       	call   1bb80 <free@plt>
   2d3ea:	48 8b 7c 24 70       	mov    rdi,QWORD PTR [rsp+0x70]
   2d3ef:	e8 8c e7 fe ff       	call   1bb80 <free@plt>
   2d3f4:	48 8b 7c 24 60       	mov    rdi,QWORD PTR [rsp+0x60]
   2d3f9:	e8 82 e7 fe ff       	call   1bb80 <free@plt>
   2d3fe:	31 db                	xor    ebx,ebx
   2d400:	48 8d 2d 79 de 09 00 	lea    rbp,[rip+0x9de79]        # cb280 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_tor_cmd>
   2d407:	4c 8d 25 72 dc 09 00 	lea    r12,[rip+0x9dc72]        # cb080 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kd_cmd>
   2d40e:	4c 8d 3d 6b dd 09 00 	lea    r15,[rip+0x9dd6b]        # cb180 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE8q_kp_cmd>
   2d415:	4c 8d 35 64 e0 09 00 	lea    r14,[rip+0x9e064]        # cb480 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_pos_cmd>
   2d41c:	0f 1f 40 00          	nop    DWORD PTR [rax+0x0]
   2d420:	48 8d 05 59 df 09 00 	lea    rax,[rip+0x9df59]        # cb380 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE9q_vel_cmd>
   2d427:	f2 41 0f 10 04 de    	movsd  xmm0,QWORD PTR [r14+rbx*8]
   2d42d:	48 89 de             	mov    rsi,rbx
   2d430:	49 8b bd d8 09 00 00 	mov    rdi,QWORD PTR [r13+0x9d8]
   2d437:	f2 0f 10 64 dd 00    	movsd  xmm4,QWORD PTR [rbp+rbx*8+0x0]
   2d43d:	f2 41 0f 10 1c dc    	movsd  xmm3,QWORD PTR [r12+rbx*8]
   2d443:	f2 41 0f 10 14 df    	movsd  xmm2,QWORD PTR [r15+rbx*8]
   2d449:	f2 0f 10 0c d8       	movsd  xmm1,QWORD PTR [rax+rbx*8]
   2d44e:	e8 4d 92 06 00       	call   966a0 <set_motor_cmd>
   2d453:	48 83 c3 01          	add    rbx,0x1
   2d457:	48 83 fb 1f          	cmp    rbx,0x1f
   2d45b:	75 c3                	jne    2d420 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1c10>
   2d45d:	49 8b bd d8 09 00 00 	mov    rdi,QWORD PTR [r13+0x9d8]
   2d464:	be 01 00 00 00       	mov    esi,0x1
   2d469:	e8 f2 99 06 00       	call   96e60 <motor_cmd_trans>
   2d46e:	85 c0                	test   eax,eax
   2d470:	0f 88 8c 00 00 00    	js     2d502 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1cf2>
   2d476:	4c 89 ef             	mov    rdi,r13
   2d479:	e8 a2 d4 ff ff       	call   2a920 <_ZN7robothw21RobotHwMessageHandler16process_canfd_ioEv>
   2d47e:	48 8b 7c 24 18       	mov    rdi,QWORD PTR [rsp+0x18]
   2d483:	e8 68 1a 01 00       	call   3eef0 <_ZN13communication3msg15ActuatorStates_ISaIvEED1Ev>
   2d488:	48 8b 7c 24 20       	mov    rdi,QWORD PTR [rsp+0x20]
   2d48d:	e8 6e 18 01 00       	call   3ed00 <_ZN11sensor_msgs3msg11JointState_ISaIvEED1Ev>
   2d492:	48 8b 84 24 58 02 00 	mov    rax,QWORD PTR [rsp+0x258]
   2d499:	00 
   2d49a:	64 48 2b 04 25 28 00 	sub    rax,QWORD PTR fs:0x28
   2d4a1:	00 00 
   2d4a3:	0f 85 41 02 00 00    	jne    2d6ea <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1eda>
   2d4a9:	48 81 c4 68 02 00 00 	add    rsp,0x268
   2d4b0:	5b                   	pop    rbx
   2d4b1:	5d                   	pop    rbp
   2d4b2:	41 5c                	pop    r12
   2d4b4:	41 5d                	pop    r13
   2d4b6:	41 5e                	pop    r14
   2d4b8:	41 5f                	pop    r15
   2d4ba:	c3                   	ret    
   2d4bb:	48 f7 d8             	neg    rax
   2d4be:	48 8d 35 22 2f 07 00 	lea    rsi,[rip+0x72f22]        # a03e7 <_IO_stdin_used+0x13e7>
   2d4c5:	bf 01 00 00 00       	mov    edi,0x1
   2d4ca:	48 89 c2             	mov    rdx,rax
   2d4cd:	48 89 c5             	mov    rbp,rax
   2d4d0:	31 c0                	xor    eax,eax
   2d4d2:	e8 89 dc fe ff       	call   1b160 <__printf_chk@plt>
   2d4d7:	49 8b bd d8 09 00 00 	mov    rdi,QWORD PTR [r13+0x9d8]
   2d4de:	48 89 ee             	mov    rsi,rbp
   2d4e1:	e8 2a 9b 06 00       	call   97010 <set_motor_loss>
   2d4e6:	48 8b 05 7b db 09 00 	mov    rax,QWORD PTR [rip+0x9db7b]        # cb068 <_ZZN7robothw21RobotHwMessageHandler14joint_callbackEvE10loop_count>
   2d4ed:	48 3d 88 13 00 00    	cmp    rax,0x1388
   2d4f3:	0f 87 ce 01 00 00    	ja     2d6c7 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1eb7>
   2d4f9:	48 83 c0 01          	add    rax,0x1
   2d4fd:	e9 5e e3 ff ff       	jmp    2b860 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x50>
   2d502:	bf 02 00 00 00       	mov    edi,0x2
   2d507:	e8 14 e5 fe ff       	call   1ba20 <raise@plt>
   2d50c:	e9 65 ff ff ff       	jmp    2d476 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1c66>
   2d511:	66 0f 28 c8          	movapd xmm1,xmm0
   2d515:	e9 f8 fd ff ff       	jmp    2d312 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1b02>
   2d51a:	66 0f 28 c8          	movapd xmm1,xmm0
   2d51e:	e9 c8 fd ff ff       	jmp    2d2eb <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1adb>
   2d523:	66 0f 28 c8          	movapd xmm1,xmm0
   2d527:	e9 cf fa ff ff       	jmp    2cffb <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x17eb>
   2d52c:	66 0f 28 d0          	movapd xmm2,xmm0
   2d530:	e9 9c fa ff ff       	jmp    2cfd1 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x17c1>
   2d535:	66 0f 28 d8          	movapd xmm3,xmm0
   2d539:	e9 69 fa ff ff       	jmp    2cfa7 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1797>
   2d53e:	66 0f 28 e7          	movapd xmm4,xmm7
   2d542:	e9 3e fa ff ff       	jmp    2cf85 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1775>
   2d547:	66 0f 28 e8          	movapd xmm5,xmm0
   2d54b:	e9 13 fa ff ff       	jmp    2cf63 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1753>
   2d550:	66 0f 28 f7          	movapd xmm6,xmm7
   2d554:	e9 e0 f9 ff ff       	jmp    2cf39 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1729>
   2d559:	66 0f 28 c1          	movapd xmm0,xmm1
   2d55d:	e9 54 fe ff ff       	jmp    2d3b6 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1ba6>
   2d562:	66 0f 28 c1          	movapd xmm0,xmm1
   2d566:	e9 24 fe ff ff       	jmp    2d38f <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1b7f>
   2d56b:	66 0f 28 c8          	movapd xmm1,xmm0
   2d56f:	e9 ec fd ff ff       	jmp    2d360 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1b50>
   2d574:	66 0f 28 c8          	movapd xmm1,xmm0
   2d578:	e9 bc fd ff ff       	jmp    2d339 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1b29>
   2d57d:	48 8b 7c 24 30       	mov    rdi,QWORD PTR [rsp+0x30]
   2d582:	48 89 84 24 90 00 00 	mov    QWORD PTR [rsp+0x90],rax
   2d589:	00 
   2d58a:	48 c7 44 24 70 00 00 	mov    QWORD PTR [rsp+0x70],0x0
   2d591:	00 00 
   2d593:	e8 78 45 ff ff       	call   21b10 <_ZNSt12__shared_ptrIN6rclcpp12experimental19IntraProcessManagerELN9__gnu_cxx12_Lock_policyE2EEC2ERKSt10__weak_ptrIS2_LS4_2EESt9nothrow_t.constprop.0>
   2d598:	48 8b bc 24 b0 00 00 	mov    rdi,QWORD PTR [rsp+0xb0]
   2d59f:	00 
   2d5a0:	48 85 ff             	test   rdi,rdi
   2d5a3:	0f 84 76 2b ff ff    	je     2011f <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x4a3>
   2d5a9:	48 83 bc 24 90 00 00 	cmp    QWORD PTR [rsp+0x90],0x0
   2d5b0:	00 00 
   2d5b2:	0f 84 35 2b ff ff    	je     200ed <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x471>
   2d5b8:	48 8b 5c 24 38       	mov    rbx,QWORD PTR [rsp+0x38]
   2d5bd:	48 8b 84 24 90 00 00 	mov    rax,QWORD PTR [rsp+0x90]
   2d5c4:	00 
   2d5c5:	48 8d 8d e2 01 00 00 	lea    rcx,[rbp+0x1e2]
   2d5cc:	48 c7 84 24 90 00 00 	mov    QWORD PTR [rsp+0x90],0x0
   2d5d3:	00 00 00 00 00 
   2d5d8:	48 8b b5 88 00 00 00 	mov    rsi,QWORD PTR [rbp+0x88]
   2d5df:	48 89 da             	mov    rdx,rbx
   2d5e2:	48 89 84 24 a0 00 00 	mov    QWORD PTR [rsp+0xa0],rax
   2d5e9:	00 
   2d5ea:	e8 c1 e1 02 00       	call   5b7b0 <_ZN6rclcpp12experimental19IntraProcessManager24do_intra_process_publishIN11sensor_msgs3msg11JointState_ISaIvEEES7_S6_St14default_deleteIS7_EEEvmSt10unique_ptrIT_T2_ERNS_9allocator11AllocRebindISB_E14allocator_typeE>
   2d5ef:	48 89 df             	mov    rdi,rbx
   2d5f2:	e8 99 03 02 00       	call   4d990 <_ZNSt10unique_ptrIN11sensor_msgs3msg11JointState_ISaIvEEESt14default_deleteIS4_EED1Ev>
   2d5f7:	48 8b bc 24 b8 00 00 	mov    rdi,QWORD PTR [rsp+0xb8]
   2d5fe:	00 
   2d5ff:	48 85 ff             	test   rdi,rdi
   2d602:	74 05                	je     2d609 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1df9>
   2d604:	e8 07 29 01 00       	call   3ff10 <_ZNSt16_Sp_counted_baseILN9__gnu_cxx12_Lock_policyE2EE10_M_releaseEv>
   2d609:	48 8b 7c 24 40       	mov    rdi,QWORD PTR [rsp+0x40]
   2d60e:	e8 7d 03 02 00       	call   4d990 <_ZNSt10unique_ptrIN11sensor_msgs3msg11JointState_ISaIvEEESt14default_deleteIS4_EED1Ev>
   2d613:	e9 3c f0 ff ff       	jmp    2c654 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xe44>
   2d618:	48 8b 7c 24 30       	mov    rdi,QWORD PTR [rsp+0x30]
   2d61d:	48 89 84 24 90 00 00 	mov    QWORD PTR [rsp+0x90],rax
   2d624:	00 
   2d625:	48 c7 44 24 70 00 00 	mov    QWORD PTR [rsp+0x70],0x0
   2d62c:	00 00 
   2d62e:	e8 dd 44 ff ff       	call   21b10 <_ZNSt12__shared_ptrIN6rclcpp12experimental19IntraProcessManagerELN9__gnu_cxx12_Lock_policyE2EEC2ERKSt10__weak_ptrIS2_LS4_2EESt9nothrow_t.constprop.0>
   2d633:	48 8b bc 24 b0 00 00 	mov    rdi,QWORD PTR [rsp+0xb0]
   2d63a:	00 
   2d63b:	48 85 ff             	test   rdi,rdi
   2d63e:	0f 84 a8 27 ff ff    	je     1fdec <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x170>
   2d644:	48 83 bc 24 90 00 00 	cmp    QWORD PTR [rsp+0x90],0x0
   2d64b:	00 00 
   2d64d:	0f 84 08 27 ff ff    	je     1fd5b <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0xdf>
   2d653:	48 8b 5c 24 38       	mov    rbx,QWORD PTR [rsp+0x38]
   2d658:	48 8b 84 24 90 00 00 	mov    rax,QWORD PTR [rsp+0x90]
   2d65f:	00 
   2d660:	48 8d 8d e2 01 00 00 	lea    rcx,[rbp+0x1e2]
   2d667:	48 c7 84 24 90 00 00 	mov    QWORD PTR [rsp+0x90],0x0
   2d66e:	00 00 00 00 00 
   2d673:	48 8b b5 88 00 00 00 	mov    rsi,QWORD PTR [rbp+0x88]
   2d67a:	48 89 da             	mov    rdx,rbx
   2d67d:	48 89 84 24 a0 00 00 	mov    QWORD PTR [rsp+0xa0],rax
   2d684:	00 
   2d685:	e8 f6 cd 02 00       	call   5a480 <_ZN6rclcpp12experimental19IntraProcessManager24do_intra_process_publishIN13communication3msg15ActuatorStates_ISaIvEEES7_S6_St14default_deleteIS7_EEEvmSt10unique_ptrIT_T2_ERNS_9allocator11AllocRebindISB_E14allocator_typeE>
   2d68a:	48 89 df             	mov    rdi,rbx
   2d68d:	e8 ee 04 02 00       	call   4db80 <_ZNSt10unique_ptrIN13communication3msg15ActuatorStates_ISaIvEEESt14default_deleteIS4_EED1Ev>
   2d692:	48 8b bc 24 b8 00 00 	mov    rdi,QWORD PTR [rsp+0xb8]
   2d699:	00 
   2d69a:	48 85 ff             	test   rdi,rdi
   2d69d:	74 05                	je     2d6a4 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1e94>
   2d69f:	e8 6c 28 01 00       	call   3ff10 <_ZNSt16_Sp_counted_baseILN9__gnu_cxx12_Lock_policyE2EE10_M_releaseEv>
   2d6a4:	48 8b 7c 24 40       	mov    rdi,QWORD PTR [rsp+0x40]
   2d6a9:	e8 d2 04 02 00       	call   4db80 <_ZNSt10unique_ptrIN13communication3msg15ActuatorStates_ISaIvEEESt14default_deleteIS4_EED1Ev>
   2d6ae:	48 8d 7c 24 70       	lea    rdi,[rsp+0x70]
   2d6b3:	e8 c8 04 02 00       	call   4db80 <_ZNSt10unique_ptrIN13communication3msg15ActuatorStates_ISaIvEEESt14default_deleteIS4_EED1Ev>
   2d6b8:	48 8d 7c 24 60       	lea    rdi,[rsp+0x60]
   2d6bd:	e8 be 04 02 00       	call   4db80 <_ZNSt10unique_ptrIN13communication3msg15ActuatorStates_ISaIvEEESt14default_deleteIS4_EED1Ev>
   2d6c2:	e9 3c f1 ff ff       	jmp    2c803 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0xff3>
   2d6c7:	49 8b bd d8 09 00 00 	mov    rdi,QWORD PTR [r13+0x9d8]
   2d6ce:	e8 3d 9a 06 00       	call   97110 <print_motor_loss>
   2d6d3:	b8 01 00 00 00       	mov    eax,0x1
   2d6d8:	e9 83 e1 ff ff       	jmp    2b860 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x50>
   2d6dd:	4c 89 e6             	mov    rsi,r12
   2d6e0:	48 89 ef             	mov    rdi,rbp
   2d6e3:	e8 a8 03 02 00       	call   4da90 <_ZN6rclcpp9PublisherIN13communication3msg15ActuatorStates_ISaIvEEES4_E24do_inter_process_publishERKS5_>
   2d6e8:	eb c4                	jmp    2d6ae <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv+0x1e9e>
   2d6ea:	e8 c1 e3 fe ff       	call   1bab0 <__stack_chk_fail@plt>
   2d6ef:	f3 0f 1e fa          	endbr64 
   2d6f3:	48 89 c3             	mov    rbx,rax
   2d6f6:	e9 81 25 ff ff       	jmp    1fc7c <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold>
   2d6fb:	f3 0f 1e fa          	endbr64 
   2d6ff:	48 89 c3             	mov    rbx,rax
   2d702:	e9 b2 25 ff ff       	jmp    1fcb9 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x3d>
   2d707:	f3 0f 1e fa          	endbr64 
   2d70b:	48 89 c3             	mov    rbx,rax
   2d70e:	e9 7a 26 ff ff       	jmp    1fd8d <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x111>
   2d713:	f3 0f 1e fa          	endbr64 
   2d717:	48 89 c3             	mov    rbx,rax
   2d71a:	e9 05 27 ff ff       	jmp    1fe24 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x1a8>
   2d71f:	f3 0f 1e fa          	endbr64 
   2d723:	48 89 c3             	mov    rbx,rax
   2d726:	e9 63 27 ff ff       	jmp    1fe8e <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x212>
   2d72b:	f3 0f 1e fa          	endbr64 
   2d72f:	48 89 c5             	mov    rbp,rax
   2d732:	e9 31 29 ff ff       	jmp    20068 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x3ec>
   2d737:	e9 3d 2a ff ff       	jmp    20179 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x4fd>
   2d73c:	f3 0f 1e fa          	endbr64 
   2d740:	48 89 c5             	mov    rbp,rax
   2d743:	e9 fa 28 ff ff       	jmp    20042 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x3c6>
   2d748:	f3 0f 1e fa          	endbr64 
   2d74c:	48 89 c5             	mov    rbp,rax
   2d74f:	e9 66 28 ff ff       	jmp    1ffba <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x33e>
   2d754:	f3 0f 1e fa          	endbr64 
   2d758:	48 89 c3             	mov    rbx,rax
   2d75b:	e9 bc 27 ff ff       	jmp    1ff1c <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x2a0>
   2d760:	f3 0f 1e fa          	endbr64 
   2d764:	48 89 c3             	mov    rbx,rax
   2d767:	48 8d 84 24 10 01 00 	lea    rax,[rsp+0x110]
   2d76e:	00 
   2d76f:	48 89 44 24 20       	mov    QWORD PTR [rsp+0x20],rax
   2d774:	e9 2e 25 ff ff       	jmp    1fca7 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x2b>
   2d779:	f3 0f 1e fa          	endbr64 
   2d77d:	48 89 c3             	mov    rbx,rax
   2d780:	e9 8d 27 ff ff       	jmp    1ff12 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x296>
   2d785:	f3 0f 1e fa          	endbr64 
   2d789:	48 89 c3             	mov    rbx,rax
   2d78c:	e9 a7 27 ff ff       	jmp    1ff38 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x2bc>
   2d791:	f3 0f 1e fa          	endbr64 
   2d795:	48 89 c3             	mov    rbx,rax
   2d798:	e9 ec 24 ff ff       	jmp    1fc89 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0xd>
   2d79d:	f3 0f 1e fa          	endbr64 
   2d7a1:	48 89 c3             	mov    rbx,rax
   2d7a4:	e9 9c 27 ff ff       	jmp    1ff45 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x2c9>
   2d7a9:	f3 0f 1e fa          	endbr64 
   2d7ad:	48 89 c5             	mov    rbp,rax
   2d7b0:	e9 eb 27 ff ff       	jmp    1ffa0 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x324>
   2d7b5:	f3 0f 1e fa          	endbr64 
   2d7b9:	48 89 c5             	mov    rbp,rax
   2d7bc:	e9 d2 27 ff ff       	jmp    1ff93 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x317>
   2d7c1:	f3 0f 1e fa          	endbr64 
   2d7c5:	48 89 c3             	mov    rbx,rax
   2d7c8:	e9 4c 28 ff ff       	jmp    20019 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x39d>
   2d7cd:	f3 0f 1e fa          	endbr64 
   2d7d1:	48 89 c3             	mov    rbx,rax
   2d7d4:	e9 c4 24 ff ff       	jmp    1fc9d <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x21>
   2d7d9:	f3 0f 1e fa          	endbr64 
   2d7dd:	48 89 c3             	mov    rbx,rax
   2d7e0:	e9 2a 28 ff ff       	jmp    2000f <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x393>
   2d7e5:	f3 0f 1e fa          	endbr64 
   2d7e9:	48 89 c3             	mov    rbx,rax
   2d7ec:	e9 7b 27 ff ff       	jmp    1ff6c <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x2f0>
   2d7f1:	f3 0f 1e fa          	endbr64 
   2d7f5:	48 89 c3             	mov    rbx,rax
   2d7f8:	e9 62 27 ff ff       	jmp    1ff5f <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x2e3>
   2d7fd:	e9 99 28 ff ff       	jmp    2009b <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x41f>
   2d802:	f3 0f 1e fa          	endbr64 
   2d806:	48 89 c5             	mov    rbp,rax
   2d809:	e9 b9 27 ff ff       	jmp    1ffc7 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x34b>
   2d80e:	f3 0f 1e fa          	endbr64 
   2d812:	48 89 c3             	mov    rbx,rax
   2d815:	e9 1c 26 ff ff       	jmp    1fe36 <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x1ba>
   2d81a:	f3 0f 1e fa          	endbr64 
   2d81e:	48 89 c3             	mov    rbx,rax
   2d821:	e9 58 29 ff ff       	jmp    2017e <_ZN7robothw21RobotHwMessageHandler14joint_callbackEv.cold+0x502>
   2d826:	66 2e 0f 1f 84 00 00 	cs nop WORD PTR [rax+rax*1+0x0]
   2d82d:	00 00 00 
