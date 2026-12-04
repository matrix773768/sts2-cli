# 每策略的互斥计时

四个共同分片合计 16 个完整世界。原生和 Python 的墙钟分别沿本语言的调用栈排除嵌套时间。跨进程等待可能同时出现在两侧。线程 CPU 秒由 Windows 或 Python 的线程时钟读取，子进程重放的 CPU 另列。

## U

| 端 | 计时区间 | 调用数 | 累计墙钟秒 | 线程 CPU 秒 | 墙钟 µs/次 |
| --- | --- | --- | --- | --- | --- |
| native | map | 48 | 0.15274 | 0.12500 | 3182.2 |
| native | legal | 4461 | 0.01001 | 0.03125 | 2.2 |
| native | mechanism | 2548 | 0.04877 | 0.03125 | 19.1 |
| native | frame | 2491 | 0.06006 | 0.06250 | 24.1 |
| native | board | 2040 | 0.05069 | 0.04688 | 24.8 |
| native | encoding | 2475 | 0.04632 | 0.07812 | 18.7 |
| native | actor_forward | 2475 | 0.67194 | 0.46875 | 271.5 |
| native | graph | 2475 | 0.00087 | 0.00000 | 0.4 |
| native | copy_sites | 399 | 0.00178 | 0.00000 | 4.5 |
| native | native_load | 16 | 0.25687 | 0.18750 | 16054.3 |
| native | python_wait | 97 | 0.61401 | 0.03125 | 6330.0 |
| native | native_write | 4 | 0.00856 | 0.01562 | 2140.4 |
| native | all_native_other | 4 | 0.41110 | 0.32812 | 102774.6 |
| native | init_run | 16 | 0.00865 | 0.00000 | 540.7 |
| native | boundary_project | 340 | 0.00040 | 0.00000 | 1.2 |
| native | probe_start | 451 | 0.03557 | 0.01562 | 78.9 |
| native | actor_prepare | 2475 | 0.03708 | 0.06250 | 15.0 |
| native | rpc_render_write | 97 | 0.04126 | 0.06250 | 425.4 |
| native | preview | 2475 | 0.00365 | 0.01562 | 1.5 |
| python | python_models_load | 4 | 0.31764 | 0.25000 | 79409.9 |
| python | copy_models_write_jobs | 4 | 0.05791 | 0.07812 | 14476.4 |
| python | process_start | 4 | 0.05504 | 0.00000 | 13761.0 |
| python | wait_native_and_read_pipe | 101 | 1.89945 | 0.10938 | 18806.4 |
| python | decode_rpc | 97 | 0.01451 | 0.00000 | 149.6 |
| python | outside_policy | 97 | 0.56620 | 0.56250 | 5837.1 |
| python | verification_digest | 101 | 0.01046 | 0.03125 | 103.6 |
| python | encode_write_reply | 97 | 0.00483 | 0.00000 | 49.8 |
| python | read_episodes | 4 | 0.02330 | 0.01562 | 5823.9 |
| python | decode_episodes | 4 | 0.04213 | 0.01562 | 10533.6 |
| python | compact_physical_tape | 4 | 0.02046 | 0.01562 | 5114.4 |
| python | independent_native_audit | 4 | 0.84537 | 0.10938 | 211342.1 |
| python | compress_write_log | 4 | 0.02868 | 0.01562 | 7171.1 |

含子进程的独立重放用去 0.656 作业 CPU 秒。

## A

| 端 | 计时区间 | 调用数 | 累计墙钟秒 | 线程 CPU 秒 | 墙钟 µs/次 |
| --- | --- | --- | --- | --- | --- |
| native | map | 48 | 0.13598 | 0.14062 | 2832.9 |
| native | legal | 71297 | 0.07502 | 0.09375 | 1.1 |
| native | mechanism | 23841 | 0.30234 | 0.28125 | 12.7 |
| native | frame | 35844 | 0.71708 | 0.75000 | 20.0 |
| native | board | 38971 | 0.84742 | 0.85938 | 21.7 |
| native | encoding | 14297 | 0.41325 | 0.50000 | 28.9 |
| native | actor_forward | 14297 | 3.21329 | 2.96875 | 224.8 |
| native | graph | 14297 | 0.00494 | 0.01562 | 0.3 |
| native | copy_sites | 9130 | 0.21746 | 0.15625 | 23.8 |
| native | actor_scoring_other | 11597 | 0.15203 | 0.07812 | 13.1 |
| native | native_load | 16 | 0.29427 | 0.23438 | 18391.9 |
| native | python_wait | 637 | 3.68938 | 0.35938 | 5791.8 |
| native | native_write | 4 | 0.11812 | 0.12500 | 29530.2 |
| native | all_native_other | 4 | 3.43151 | 3.04688 | 857878.5 |
| native | init_run | 16 | 0.00739 | 0.01562 | 461.8 |
| native | boundary_project | 4071 | 0.00539 | 0.00000 | 1.3 |
| native | probe_start | 4190 | 0.13798 | 0.14062 | 32.9 |
| native | actor_prepare | 14297 | 0.17642 | 0.20312 | 12.3 |
| native | rpc_render_write | 637 | 0.93551 | 0.89062 | 1468.6 |
| native | forecast | 11597 | 0.06504 | 0.03125 | 5.6 |
| native | preview | 14297 | 0.01907 | 0.07812 | 1.3 |
| python | python_models_load | 4 | 0.25431 | 0.25000 | 63578.4 |
| python | copy_models_write_jobs | 4 | 0.05928 | 0.04688 | 14820.0 |
| python | process_start | 4 | 1.30160 | 0.06250 | 325400.8 |
| python | wait_native_and_read_pipe | 641 | 11.13165 | 0.60938 | 17366.1 |
| python | decode_rpc | 637 | 0.27225 | 0.03125 | 427.4 |
| python | base_C_batch_pack_unpack | 532 | 0.30116 | 0.21875 | 566.1 |
| python | C_judge | 532 | 0.10957 | 0.10938 | 206.0 |
| python | verification_digest | 641 | 0.30332 | 0.25000 | 473.2 |
| python | encode_write_reply | 637 | 0.10771 | 0.17188 | 169.1 |
| python | outside_policy | 105 | 0.58353 | 0.50000 | 5557.4 |
| python | base_C_public_rows | 3573 | 0.67865 | 0.57812 | 189.9 |
| python | base_C_forward | 474 | 1.58886 | 0.98438 | 3352.0 |
| python | read_episodes | 4 | 0.01679 | 0.01562 | 4198.4 |
| python | decode_episodes | 4 | 0.92532 | 0.78125 | 231329.0 |
| python | compact_physical_tape | 4 | 0.02031 | 0.03125 | 5077.1 |
| python | independent_native_audit | 4 | 0.84861 | 0.12500 | 212153.4 |
| python | compress_write_log | 4 | 0.05927 | 0.06250 | 14818.1 |

含子进程的独立重放用去 0.641 作业 CPU 秒。

## K1

| 端 | 计时区间 | 调用数 | 累计墙钟秒 | 线程 CPU 秒 | 墙钟 µs/次 |
| --- | --- | --- | --- | --- | --- |
| native | map | 48 | 0.15127 | 0.17188 | 3151.6 |
| native | legal | 134893 | 0.18278 | 0.10938 | 1.4 |
| native | mechanism | 20702 | 0.40728 | 0.40625 | 19.7 |
| native | frame | 67699 | 1.85745 | 1.70312 | 27.4 |
| native | board | 72180 | 1.95002 | 1.92188 | 27.0 |
| native | encoding | 9796 | 0.40777 | 0.37500 | 41.6 |
| native | actor_forward | 9796 | 2.96470 | 2.26562 | 302.6 |
| native | graph | 9796 | 0.00487 | 0.00000 | 0.5 |
| native | copy_sites | 38978 | 1.12776 | 1.07812 | 28.9 |
| native | actor_scoring_other | 7192 | 0.13472 | 0.10938 | 18.7 |
| native | native_load | 16 | 0.29135 | 0.21875 | 18209.1 |
| native | python_wait | 1490 | 7.41979 | 0.98438 | 4979.7 |
| native | native_write | 4 | 0.22920 | 0.21875 | 57300.6 |
| native | all_native_other | 4 | 6.80631 | 5.64062 | 1701576.8 |
| native | init_run | 16 | 0.00808 | 0.03125 | 505.0 |
| native | boundary_project | 5451 | 0.00889 | 0.00000 | 1.6 |
| native | probe_start | 5567 | 0.23016 | 0.21875 | 41.3 |
| native | actor_prepare | 9796 | 0.16593 | 0.12500 | 16.9 |
| native | rpc_render_write | 1490 | 2.19558 | 1.57812 | 1473.5 |
| native | forecast | 7192 | 0.06276 | 0.06250 | 8.7 |
| native | preview | 9796 | 0.01956 | 0.00000 | 2.0 |
| python | python_models_load | 4 | 0.51278 | 0.50000 | 128195.2 |
| python | copy_models_write_jobs | 4 | 0.05031 | 0.06250 | 12578.0 |
| python | process_start | 4 | 1.31942 | 0.03125 | 329854.4 |
| python | wait_native_and_read_pipe | 1494 | 17.89193 | 1.17188 | 11975.9 |
| python | decode_rpc | 1490 | 0.54950 | 0.32812 | 368.8 |
| python | combo_forward | 827 | 1.76110 | 1.06250 | 2129.5 |
| python | combo_tensors | 827 | 0.25140 | 0.07812 | 304.0 |
| python | combo_organize | 827 | 0.69550 | 0.68750 | 841.0 |
| python | verification_digest | 1494 | 0.48177 | 0.48438 | 322.5 |
| python | encode_write_reply | 1490 | 0.73445 | 0.45312 | 492.9 |
| python | base_C_batch_pack_unpack | 561 | 0.37847 | 0.26562 | 674.6 |
| python | C_judge | 561 | 0.11227 | 0.06250 | 200.1 |
| python | outside_policy | 102 | 0.60756 | 0.39062 | 5956.4 |
| python | base_C_public_rows | 5089 | 0.98018 | 0.98438 | 192.6 |
| python | base_C_forward | 487 | 2.24903 | 1.51562 | 4618.1 |
| python | read_episodes | 4 | 0.02204 | 0.03125 | 5510.9 |
| python | decode_episodes | 4 | 1.72982 | 1.51562 | 432454.0 |
| python | compact_physical_tape | 4 | 0.02201 | 0.01562 | 5502.3 |
| python | independent_native_audit | 4 | 0.84054 | 0.10938 | 210134.4 |
| python | compress_write_log | 4 | 0.54115 | 0.51562 | 135287.7 |

含子进程的独立重放用去 0.625 作业 CPU 秒。

## B

| 端 | 计时区间 | 调用数 | 累计墙钟秒 | 线程 CPU 秒 | 墙钟 µs/次 |
| --- | --- | --- | --- | --- | --- |
| native | map | 48 | 0.17229 | 0.15625 | 3589.3 |
| native | legal | 84435 | 0.13395 | 0.12500 | 1.6 |
| native | mechanism | 53781 | 0.84754 | 0.64062 | 15.8 |
| native | frame | 35737 | 0.98633 | 0.92188 | 27.6 |
| native | board | 57069 | 1.68828 | 1.51562 | 29.6 |
| native | encoding | 14308 | 0.59466 | 0.57812 | 41.6 |
| native | actor_forward | 14308 | 4.44330 | 3.93750 | 310.5 |
| native | graph | 14308 | 0.00657 | 0.01562 | 0.5 |
| native | copy_sites | 72878 | 0.50158 | 0.37500 | 6.9 |
| native | probe_other | 3558 | 5.88248 | 5.62500 | 1653.3 |
| native | actor_scoring_other | 11580 | 0.22184 | 0.12500 | 19.2 |
| native | native_load | 16 | 0.33144 | 0.26562 | 20714.8 |
| native | python_wait | 666 | 12.22317 | 0.48438 | 18353.1 |
| native | native_write | 4 | 0.15459 | 0.15625 | 38646.4 |
| native | all_native_other | 4 | 4.78392 | 4.17188 | 1195979.0 |
| native | init_run | 16 | 0.00843 | 0.01562 | 527.1 |
| native | boundary_project | 22275 | 0.03887 | 0.06250 | 1.7 |
| native | probe_start | 21603 | 0.62816 | 0.70312 | 29.1 |
| native | actor_prepare | 14308 | 0.23670 | 0.15625 | 16.5 |
| native | rpc_render_write | 666 | 3.96713 | 3.53125 | 5956.7 |
| native | forecast | 11580 | 0.09085 | 0.10938 | 7.8 |
| native | preview | 14308 | 0.02645 | 0.04688 | 1.8 |
| python | python_models_load | 4 | 0.21228 | 0.18750 | 53068.9 |
| python | copy_models_write_jobs | 4 | 0.05223 | 0.06250 | 13056.6 |
| python | process_start | 4 | 0.06816 | 0.03125 | 17041.0 |
| python | wait_native_and_read_pipe | 670 | 24.70463 | 1.17188 | 36872.6 |
| python | decode_rpc | 666 | 2.34619 | 1.59375 | 3522.8 |
| python | base_C_batch_pack_unpack | 559 | 0.32342 | 0.23438 | 578.6 |
| python | C_judge | 559 | 0.85478 | 0.73438 | 1529.1 |
| python | verification_digest | 670 | 0.61563 | 0.71875 | 918.8 |
| python | encode_write_reply | 666 | 0.31438 | 0.12500 | 472.0 |
| python | outside_policy | 107 | 0.60223 | 0.54688 | 5628.4 |
| python | base_C_public_rows | 3558 | 0.77730 | 0.62500 | 218.5 |
| python | base_C_forward | 492 | 1.66643 | 1.62500 | 3387.1 |
| python | probe_C_public_rows | 11985 | 2.40774 | 2.06250 | 200.9 |
| python | probe_C_forward | 466 | 2.90281 | 2.29688 | 6229.2 |
| python | probe_C_batch_pack_unpack | 466 | 0.48639 | 0.35938 | 1043.7 |
| python | probability_best_single | 3478 | 0.04136 | 0.06250 | 11.9 |
| python | read_episodes | 4 | 0.01476 | 0.01562 | 3691.1 |
| python | decode_episodes | 4 | 0.76640 | 0.59375 | 191600.6 |
| python | compact_physical_tape | 4 | 0.01817 | 0.01562 | 4542.1 |
| python | independent_native_audit | 4 | 0.99231 | 0.26562 | 248076.9 |
| python | compress_write_log | 4 | 0.06426 | 0.04688 | 16063.8 |

含子进程的独立重放用去 0.812 作业 CPU 秒。
