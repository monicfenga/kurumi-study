# -*- coding: utf-8 -*-
"""一键编译：python build.py（需先建好 .venv 并安装 pywebview pyinstaller）"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

pyi = os.path.join('.venv', 'Scripts', 'pyinstaller.exe')
if not os.path.exists(pyi):
    sys.exit('未找到 .venv，请先执行：\n'
             '  python -m venv .venv\n'
             '  .venv/Scripts/pip install pywebview pyinstaller')

subprocess.check_call([
    pyi, '--onefile', '--windowed', '--name', '胡桃的自习室',
    '--add-data', 'study/study.html;.',
    '--add-data', 'assets/stickers;assets/stickers',
    'study/kurumi_study.py',
])
print('\n完成：dist/胡桃的自习室.exe')
