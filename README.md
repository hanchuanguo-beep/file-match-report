# File Match Report · 文件查重报告

[![tests](https://github.com/hanchuanguo-beep/file-match-report/actions/workflows/test.yml/badge.svg)](https://github.com/hanchuanguo-beep/file-match-report/actions/workflows/test.yml)

找出一个目录里**内容完全相同**的文件：先按文件大小分组，只对大小相同的文件计算 SHA-256，速度快，也不会把"大小一样、内容不同"的文件误判为重复。

只用 Python 标准库，无需安装依赖。需要 Python 3.9 或更新版本。

## 用法

```sh
python3 duplicate_lens.py ~/Pictures          # 按组显示
python3 duplicate_lens.py ~/Pictures --json   # 输出 JSON，方便接其他脚本
```

输出示例（示例数据）：

```text
文件查重报告 · 2 组

  3 个文件 · 每个 2,481,032 字节
    '2024/IMG_0412.jpg'
    'backup/IMG_0412.jpg'
    'export/IMG_0412 copy.jpg'

  2 个文件 · 每个 18,204 字节
    'notes/todo.md'
    'old/todo.md'
```

## 规则

- **符号链接**跳过，不跟随。
- **硬链接**（同一份数据的多个文件名）只算一次：删掉其中一个腾不出空间，所以不报告为重复。
- **没有读取权限的文件**跳过，在标准错误输出里列出 `跳过 '路径'：原因`，不会中断整次扫描。
- 结果按单个文件大小从大到小排列，最值得清理的排在前面。
- 只报告，不删除任何文件。

## 测试

```sh
python3 -m unittest discover -s tests -v
```

每次推送都会自动运行测试：Python 3.13 在 Linux 和 macOS 上，最低支持的 Python 3.9 在 macOS 上。

独立实现。以 [MIT 许可证](LICENSE) 开源。
