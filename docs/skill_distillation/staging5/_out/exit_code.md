# 无头 Blender 的退出码与脚本异常

| 跑法 | 退出码 | 期望 | 看到 Traceback | 末行 |
|---|---|---|---|---|
| exception_no_flag `(none)` | 0 | 0 | yes | Blender quit |
| exception_flag_before `--python-exit-code 1 --python <script>` | 1 | 1 | yes | Blender quit |
| exception_flag_before_7 `--python-exit-code 7 --python <script>` | 7 | 7 | yes | Blender quit |
| exception_flag_after `--python <script> --python-exit-code 1` | 0 | 0 | yes | Blender quit |
| clean_flag_before `--python-exit-code 1 --python <script>` | 0 | 0 | no | Blender quit |